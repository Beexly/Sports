"""TDD tests for PyG Heterogeneous Matchup & Opportunity Redistribution GNN.

Tests:
1. HeteroData construction (player, team, game_context; forward + reverse edges) + validate(raise_on_error=True).
2. HeteroMatchupRedistributionGNN architecture (HeteroConv, explicit Linear(-1, ...) skips, L2 weight decay).
3. Strict causal temporal leak prevention (train_weeks < eval_week, train-only scaler/prior fit).
4. Multi-seed walk-forward comparison (seeds=(7, 17, 29)) vs Empirical Bayes on synthetic + real 2026 nflverse.
5. OOS gate hook wired with verify_out_of_sample_calibration enforcing production_weight == 0.0 when not strictly better.
6. Citations for Fey & Lenssen (arXiv:1903.02428) and Kassis et al. (arXiv:2609.00065) + 7-bit ASCII check.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch
from torch_geometric.data import HeteroData
from torch_geometric.nn import HeteroConv
from torch_geometric.nn import Linear as PyGLinear

from intelligence.models.pyg_hetero_matchup_redistribution_gnn import (
    CITATIONS,
    EDGE_TYPES,
    NODE_TYPES,
    OOS_GATE_REQUIRED,
    PRODUCTION_WEIGHT,
    CausalHeteroFeatureScaler,
    EmpiricalBayesShrinkageBaseline,
    HeteroGNNConfig,
    HeteroMatchupRedistributionGNN,
    build_weekly_hetero_graph,
    evaluate_gnn_oos_promotion_gate,
    load_real_nflverse_player_week_frame,
    run_walkforward_gnn_vs_eb,
    validate_causal_split,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
STATS_2026_PATH = REPO_ROOT / "data" / "nflverse" / "stats_player_week_2026.parquet"
SNAPS_2026_PATH = REPO_ROOT / "data" / "nflverse" / "snap_counts_2026.parquet"
RESEARCH_DOC_PATH = (
    REPO_ROOT
    / "docs"
    / "engine"
    / "research"
    / "2026-12-07"
    / "pyg-hetero-matchup-redistribution-gnn-2026-12-07.md"
)
MODULE_PATH = (
    REPO_ROOT / "intelligence" / "models" / "pyg_hetero_matchup_redistribution_gnn.py"
)


def _make_synthetic_matchup_df(n_weeks: int = 6, seed: int = 42) -> pd.DataFrame:
    """Create deterministic synthetic multi-week NFL player-team-game data with redistribution signal."""
    rng = np.random.default_rng(seed)
    teams = ["BUF", "KC", "DET", "SF", "BAL", "PHI", "CIN", "LA"]
    # Team defensive softness vs pass/rush creates matchup signal
    team_def_soft = {t: float(i - 3.5) * 0.9 for i, t in enumerate(teams)}
    roster_spec = [
        ("QB", 18.0, 33.0, 2.0, 0.98),
        ("RB", 13.5, 3.0, 15.0, 0.68),
        ("WR", 14.0, 8.5, 0.2, 0.85),
        ("WR", 9.5, 5.5, 0.1, 0.72),
        ("TE", 8.5, 5.0, 0.0, 0.66),
    ]
    rows: list[dict[str, object]] = []
    for wk in range(1, n_weeks + 1):
        rotated = teams[wk % len(teams) :] + teams[: wk % len(teams)]
        pairs = [(rotated[i], rotated[i + 1]) for i in range(0, len(teams), 2)]
        for g_idx, (away_t, home_t) in enumerate(pairs):
            game_id = f"2026_{wk:02d}_{away_t}_{home_t}"
            for tm, opp in ((away_t, home_t), (home_t, away_t)):
                # Simulate WR1 sitting out in weeks 4 and 5 on BUF/DET to induce teammate redistribution
                wr1_out = (wk in (4, 5)) and (tm in ("BUF", "DET"))
                vacated_boost = 4.2 if wr1_out else 0.0
                for slot_idx, (pos, base_ppr, base_tgt, base_car, base_snap) in enumerate(roster_spec):
                    if wr1_out and slot_idx == 2:
                        continue
                    pid = f"{tm}_{pos}_{slot_idx}"
                    p_name = f"{tm} {pos} {slot_idx}"
                    matchup_delta = team_def_soft[opp]
                    redist = vacated_boost if (pos in ("WR", "TE") and slot_idx != 2) else 0.0
                    noise = float(rng.normal(0.0, 2.2))
                    ppr = max(0.0, base_ppr + matchup_delta + redist + noise)
                    tgts = max(0.0, base_tgt + (1.8 if redist > 0 else 0.0) + float(rng.normal(0.0, 1.0)))
                    cars = max(0.0, base_car + float(rng.normal(0.0, 1.2)))
                    att = max(0.0, 32.0 + float(rng.normal(0.0, 3.0))) if pos == "QB" else 0.0
                    rec = min(tgts, max(0.0, tgts * 0.68))
                    rec_yds = rec * 11.5
                    rush_yds = cars * 4.3
                    pass_yds = att * 7.2 if pos == "QB" else 0.0
                    rows.append(
                        {
                            "player_id": pid,
                            "player_display_name": p_name,
                            "position": pos,
                            "season": 2026,
                            "week": wk,
                            "season_type": "REG",
                            "game_id": game_id,
                            "team": tm,
                            "opponent_team": opp,
                            "attempts": att,
                            "passing_yards": pass_yds,
                            "carries": cars,
                            "rushing_yards": rush_yds,
                            "targets": tgts,
                            "receptions": rec,
                            "receiving_yards": rec_yds,
                            "target_share": tgts / 32.0 if pos in ("WR", "TE", "RB") else 0.0,
                            "air_yards_share": (tgts / 32.0) * 1.1 if pos in ("WR", "TE") else 0.0,
                            "wopr": (tgts / 32.0) * 1.8 if pos in ("WR", "TE") else 0.0,
                            "fantasy_points_ppr": ppr,
                            "offense_pct": min(1.0, max(0.05, base_snap + float(rng.normal(0.0, 0.03)))),
                        }
                    )
    return pd.DataFrame(rows)


def test_heterodata_construction_node_edge_types_and_validate() -> None:
    df = _make_synthetic_matchup_df(n_weeks=4, seed=7)
    eb = EmpiricalBayesShrinkageBaseline().fit(df[df["week"] < 4])
    graph = build_weekly_hetero_graph(
        df[df["week"] < 4],
        df[df["week"] == 4],
        eval_week=4,
        eb_baseline=eb,
    )
    assert isinstance(graph, HeteroData)
    assert graph.validate(raise_on_error=True)
    for ntype in ("player", "team", "game_context"):
        assert ntype in graph.node_types
        assert graph[ntype].x.ndim == 2
        assert graph[ntype].x.shape[0] > 0
        assert torch.isfinite(graph[ntype].x).all()
    for etype in EDGE_TYPES:
        assert etype in graph.edge_types
        ei = graph[etype].edge_index
        assert ei.ndim == 2 and ei.shape[0] == 2
        assert ei.dtype == torch.long
    # Verify forward + reverse edge symmetry counts on bipartite relations
    assert graph["player", "plays_for", "team"].edge_index.shape[1] == graph["team", "rev_plays_for", "player"].edge_index.shape[1]
    assert graph["player", "faces_defense", "team"].edge_index.shape[1] == graph["team", "rev_faces_defense", "player"].edge_index.shape[1]
    assert graph["team", "plays_in", "game_context"].edge_index.shape[1] == graph["game_context", "rev_plays_in", "team"].edge_index.shape[1]
    assert graph["player", "in_game", "game_context"].edge_index.shape[1] == graph["game_context", "rev_in_game", "player"].edge_index.shape[1]

    # Edge-free / isolated-node minimal graph also passes validate(raise_on_error=True)
    df_single = df[(df["week"] == 4) & (df["team"] == "KC")].iloc[:1].copy()
    hist_single = df[(df["week"] < 4) & (df["team"] == "KC")].copy()
    graph_min = build_weekly_hetero_graph(hist_single, df_single, eval_week=4, eb_baseline=eb)
    assert graph_min.validate(raise_on_error=True)
    assert graph_min["player", "competes_with", "player"].edge_index.shape == (2, 0)


def test_gnn_architecture_heteroconv_lazy_skip_linear_and_l2_weight_decay() -> None:
    df = _make_synthetic_matchup_df(n_weeks=4, seed=11)
    eb = EmpiricalBayesShrinkageBaseline().fit(df[df["week"] < 4])
    graph = build_weekly_hetero_graph(df[df["week"] < 4], df[df["week"] == 4], eval_week=4, eb_baseline=eb)

    cfg = HeteroGNNConfig(hidden_channels=24, num_layers=2, dropout=0.2, lr=3e-3, weight_decay=2.5e-3, epochs=5)
    model = HeteroMatchupRedistributionGNN(config=cfg)

    hetero_convs = [m for m in model.modules() if isinstance(m, HeteroConv)]
    assert len(hetero_convs) == 2

    # Explicit Linear(-1, ...) skip connections per node type before lazy materialization
    assert len(model.skip_lins) == 2
    for layer_skips in model.skip_lins:
        for ntype in NODE_TYPES:
            assert ntype in layer_skips
            lin = layer_skips[ntype]
            assert isinstance(lin, PyGLinear)
            assert lin.in_channels == -1
            assert lin.out_channels == 24

    # Materialize lazy parameters via torch.no_grad() forward pass before optimizer setup
    with torch.no_grad():
        preds, logits = model(graph.x_dict, graph.edge_index_dict, eb_prior=graph["player"].eb_pred)
    assert preds.shape == (graph["player"].num_nodes,)
    assert logits.shape == (graph["player"].num_nodes,)
    assert torch.isfinite(preds).all() and torch.isfinite(logits).all()

    opt = model.build_optimizer()
    assert opt.defaults["weight_decay"] == pytest.approx(2.5e-3)

    # Single backward pass confirms finite gradients across skip connections and HeteroConv
    model.train()
    opt.zero_grad()
    preds_tr, _ = model(graph.x_dict, graph.edge_index_dict, eb_prior=graph["player"].eb_pred)
    loss = torch.nn.functional.mse_loss(preds_tr, graph["player"].y)
    loss.backward()
    grad_norms = [p.grad.abs().sum().item() for p in model.parameters() if p.grad is not None]
    assert len(grad_norms) > 0
    assert any(g > 0.0 for g in grad_norms)


def test_strict_causal_temporal_leak_prevention() -> None:
    assert validate_causal_split([1, 2, 3], eval_week=4) == [1, 2, 3]
    with pytest.raises(ValueError):
        validate_causal_split([1, 2, 3, 4], eval_week=4)
    with pytest.raises(ValueError):
        validate_causal_split([1, 2, 5], eval_week=4)
    with pytest.raises(ValueError):
        validate_causal_split([], eval_week=4)

    df = _make_synthetic_matchup_df(n_weeks=5, seed=19)
    # Contaminate eval_week=4 targets and future week=5 with extreme values
    df_clean = df[df["week"] <= 4].copy()
    df_leaked = df.copy()
    df_leaked.loc[df_leaked["week"] == 4, "fantasy_points_ppr"] = 999.0
    df_leaked.loc[df_leaked["week"] == 4, "targets"] = 99.0
    df_leaked.loc[df_leaked["week"] == 5, "fantasy_points_ppr"] = 888.0

    with pytest.raises(ValueError):
        build_weekly_hetero_graph(df_leaked[df_leaked["week"] <= 4], df_leaked[df_leaked["week"] == 4], eval_week=4)

    # Priors, scalers, and week-4 input features must be bit-for-bit identical regardless of week>=4 outcomes
    eb_clean = EmpiricalBayesShrinkageBaseline().fit(df_clean[df_clean["week"] < 4])
    eb_tampered = EmpiricalBayesShrinkageBaseline().fit(df_leaked[df_leaked["week"] < 4])
    assert eb_clean.pos_means == eb_tampered.pos_means
    assert eb_clean.pos_stds == eb_tampered.pos_stds

    g_train_clean = [
        build_weekly_hetero_graph(df_clean[df_clean["week"] < w], df_clean[df_clean["week"] == w], eval_week=w, eb_baseline=eb_clean)
        for w in (2, 3)
    ]
    g_eval_clean = build_weekly_hetero_graph(df_clean[df_clean["week"] < 4], df_clean[df_clean["week"] == 4], eval_week=4, eb_baseline=eb_clean)
    g_eval_tampered = build_weekly_hetero_graph(df_leaked[df_leaked["week"] < 4], df_leaked[df_leaked["week"] == 4], eval_week=4, eb_baseline=eb_tampered)

    for nt in NODE_TYPES:
        assert torch.allclose(g_eval_clean[nt].x, g_eval_tampered[nt].x)

    scaler = CausalHeteroFeatureScaler().fit(g_train_clean)
    scaled_clean = scaler.transform(g_eval_clean)
    scaled_tampered = scaler.transform(g_eval_tampered)
    for nt in NODE_TYPES:
        assert torch.allclose(scaled_clean[nt].x, scaled_tampered[nt].x)
        # Verify scaler did NOT fit on eval_week=4 (mean of eval features != exactly 0 in general)
        assert not torch.allclose(scaler.means[nt], g_eval_clean[nt].x.mean(dim=0))


def test_multi_seed_walkforward_synthetic_and_oos_gate_enforcement() -> None:
    df = _make_synthetic_matchup_df(n_weeks=6, seed=101)
    cfg = HeteroGNNConfig(hidden_channels=24, num_layers=2, dropout=0.15, lr=4e-3, weight_decay=1e-3, epochs=18)
    res = run_walkforward_gnn_vs_eb(
        df,
        eval_weeks=(4, 5, 6),
        seeds=(7, 17, 29),
        config=cfg,
        is_verified_real_oos=False,
    )
    assert res["seeds"] == [7, 17, 29]
    assert set(res["per_seed"].keys()) == {"7", "17", "29"}
    assert res["n_eval_obs"] > 0
    assert math.isfinite(res["eb_baseline"]["rmse"])
    assert math.isfinite(res["gnn_ensemble"]["rmse"])
    # Unverified synthetic run MUST keep production_weight == 0.0
    assert res["oos_gate"]["production_weight"] == 0.0
    assert PRODUCTION_WEIGHT == 0.0
    assert OOS_GATE_REQUIRED is True


def test_oos_gate_hook_wired_with_verify_out_of_sample_calibration() -> None:
    rng = np.random.default_rng(7)
    n = 120
    y_cont = rng.normal(12.0, 4.0, size=n)
    line = np.full(n, 12.0)
    y_bin = (y_cont > line).astype(int)
    eb_pred = 12.0 + 0.5 * (y_cont - 12.0) + rng.normal(0.0, 1.5, size=n)
    eb_prob = np.clip(0.5 + 0.08 * (eb_pred - line), 0.05, 0.95)

    # Case 1: Worse / noisy GNN must be REJECTED and locked at production_weight == 0.0
    bad_gnn_pred = eb_pred + rng.normal(0.0, 3.0, size=n)
    bad_gnn_prob = np.clip(eb_prob + rng.normal(0.0, 0.22, size=n), 0.02, 0.98)
    gate_bad = evaluate_gnn_oos_promotion_gate(
        y_binary=y_bin,
        y_cont=y_cont,
        eb_pred_cont=eb_pred,
        eb_probs=eb_prob,
        gnn_pred_cont=bad_gnn_pred,
        gnn_probs=bad_gnn_prob,
        is_verified_real_oos=True,
    )
    assert gate_bad["backtest"]["PROMOTION_GATE_STATUS"] == "REJECTED"
    assert gate_bad["production_weight"] == 0.0
    assert gate_bad["promoted"] is False

    # Case 2: Identical (tied) GNN must ALSO be REJECTED and locked at production_weight == 0.0
    gate_tie = evaluate_gnn_oos_promotion_gate(
        y_binary=y_bin,
        y_cont=y_cont,
        eb_pred_cont=eb_pred,
        eb_probs=eb_prob,
        gnn_pred_cont=eb_pred.copy(),
        gnn_probs=eb_prob.copy(),
        is_verified_real_oos=True,
    )
    assert gate_tie["backtest"]["PROMOTION_GATE_STATUS"] == "REJECTED"
    assert gate_tie["production_weight"] == 0.0
    assert gate_tie["promoted"] is False

    # Case 3: Even if candidate strictly beats EB, unverified (is_verified_real_oos=False) stays 0.0
    good_gnn_pred = 0.7 * y_cont + 0.3 * eb_pred
    good_gnn_prob = np.clip(np.where(y_bin == 1, 0.78, 0.22), 0.02, 0.98)
    gate_unverified = evaluate_gnn_oos_promotion_gate(
        y_binary=y_bin,
        y_cont=y_cont,
        eb_pred_cont=eb_pred,
        eb_probs=eb_prob,
        gnn_pred_cont=good_gnn_pred,
        gnn_probs=good_gnn_prob,
        is_verified_real_oos=False,
    )
    assert gate_unverified["backtest"]["PROMOTION_GATE_STATUS"] == "APPROVED"
    assert gate_unverified["production_weight"] == 0.0
    assert gate_unverified["promoted"] is False


@pytest.mark.skipif(
    not (STATS_2026_PATH.is_file() and SNAPS_2026_PATH.is_file()),
    reason="Read-only 2026 nflverse parquets not present on disk",
)
def test_real_nflverse_2026_multi_seed_walkforward_comparison() -> None:
    df = load_real_nflverse_player_week_frame(REPO_ROOT)
    assert not df.empty
    assert set(df["week"].unique().tolist()).issuperset({1, 2, 3, 4, 5, 6, 7, 8, 9, 10})

    cfg = HeteroGNNConfig(hidden_channels=32, num_layers=2, dropout=0.25, lr=3e-3, weight_decay=2e-3, epochs=22)
    res = run_walkforward_gnn_vs_eb(
        df,
        eval_weeks=(4, 5, 6, 7, 8, 9, 10),
        seeds=(7, 17, 29),
        config=cfg,
        is_verified_real_oos=True,
    )
    assert res["seeds"] == [7, 17, 29]
    assert res["n_eval_obs"] >= 1000
    for seed_key in ("7", "17", "29"):
        s = res["per_seed"][seed_key]
        assert math.isfinite(s["rmse"])
        assert math.isfinite(s["brier"])
        assert math.isfinite(s["log_loss"])
    # Enforce hard invariant: if GNN fails strict dominance over EB, production_weight MUST be 0.0
    gate = res["oos_gate"]
    if not gate["strictly_beats_eb"]:
        assert gate["production_weight"] == 0.0
        assert gate["promoted"] is False


def test_citations_and_pure_ascii() -> None:
    assert "1903.02428" in CITATIONS["pyg"]
    assert "Fey" in CITATIONS["pyg"]
    assert "2609.00065" in CITATIONS["scientific_agent_skills"]
    assert "Kassis" in CITATIONS["scientific_agent_skills"]

    for p in (MODULE_PATH, RESEARCH_DOC_PATH, Path(__file__)):
        assert p.is_file(), f"Missing artifact: {p}"
        text = p.read_text(encoding="utf-8")
        assert text.isascii(), f"Non-ASCII byte detected in {p}"
        assert "1903.02428" in text and "Fey" in text
        assert "2609.00065" in text and "Kassis" in text
