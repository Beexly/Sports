"""Wave R tests: deep-repo algorithms, Glicko-2/Colley/RAPM/ST causality, SuperLearner v2, Prop v2, & artifact hygiene."""
from __future__ import annotations

import json
from pathlib import Path
import re

import numpy as np
import pandas as pd
import polars as pl
import torch

from intelligence.features.deep_repo_algorithms_wave_r import (
    GraphAttentionPlayEncoder,
    compute_arb_margin,
    compute_play_kinematics_drive_plus,
    compute_punt_muff_and_hidden_yardage_score,
    compute_sharp_anchored_consensus,
    deduplicate_mirror_books,
    detect_engaged_passpro_reps_polars,
    detect_regime_shift_activation_cluster,
    devig_power,
    devig_proportional,
    devig_shin,
    encode_nfl_play_graph,
    pareto_frontier_dfs_portfolio,
    simulate_drive_clock_possession_events,
    verify_core_identities_sympy,
    verify_point_in_time_feature_causality,
)
from intelligence.features.glicko2_colley_rapm_and_st_engine import (
    compute_causal_colley_and_rapm,
    compute_causal_glicko2_ratings,
    compute_causal_state_space_momentum,
    glicko2_single_period_update,
)
from intelligence.features.wave_q_venue_clock_scheme_odds import summarize_sportsbook_vig_and_dispersion
from intelligence.models.continuous_margin_superlearner_v2 import (
    compute_statistical_power_and_hac_audit,
    dixon_coles_tau,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_devig_power_shin_and_kirkins_real_overround() -> None:
    qa, qb = devig_power(0.55, 0.50)
    sa, sb = devig_shin(0.55, 0.50)
    pa, pb = devig_proportional(0.55, 0.50)
    assert abs((qa + qb) - 1.0) < 1e-6
    assert abs((sa + sb) - 1.0) < 1e-6
    assert abs((pa + pb) - 1.0) < 1e-6
    assert compute_arb_margin(2.10, 2.10) > 0.0

    kirkins_csv = REPO_ROOT / "data" / "nflverse" / "pbp" / "kaggle_wave_q" / "kirkins_odds" / "data.csv"
    if kirkins_csv.is_file():
        kd = pd.read_csv(kirkins_csv, low_memory=False)
        dedup = deduplicate_mirror_books(kd)
        assert len(dedup) <= len(kd)
        vig = summarize_sportsbook_vig_and_dispersion(kd)
        assert vig["comparable_quotes"] > 0
        assert len(vig["overround_by_league_market"]) >= 4
        cons = compute_sharp_anchored_consensus(kd)
        assert not cons.empty and "consensus_fair_a" in cons.columns


def test_jopared_polars_engaged_reps_and_drive_plus_kinematics() -> None:
    rows = []
    for f in range(2, 12):
        rows.append({"game_id": 1, "play_id": 10, "frame_id": f, "frames_since_snap": f, "nfl_id": 100, "role_side": "blocker", "x": 40.0, "y": 25.0, "s": 1.8, "pressure_allowed": 0})
        rows.append({"game_id": 1, "play_id": 10, "frame_id": f, "frames_since_snap": f, "nfl_id": 200, "role_side": "rusher", "x": 41.0, "y": 25.3, "s": 2.9, "pressure_allowed": None})
    out = detect_engaged_passpro_reps_polars(pl.DataFrame(rows))
    assert out["features"]["engaged_primary"][0] is True
    assert out["features"]["engaged_d125"][0] is True
    assert "pressure_allowed" not in out["features"].columns
    assert "pressure_allowed" in out["outcomes_sealed"].columns

    t = np.linspace(0.0, 2.0, 21)
    kin = compute_play_kinematics_drive_plus(t * 4.0, t * 0.5, np.full_like(t, 4.0), np.ones_like(t), np.full_like(t, 82.0), np.full_like(t, 80.0))
    assert kin["mean_cos_od"] > 0.99
    assert kin["post_snap_path_ratio"] >= 0.99


def test_pytorch_gatv2_encoder_and_bdb22_muff_and_math_tools() -> None:
    rng = np.random.default_rng(7)
    n_x = rng.normal(0.0, 1.0, size=(23, 20)).astype(np.float32)
    src = [i for i in range(23) for j in range(23) if i != j][:120]
    dst = [j for i in range(23) for j in range(23) if i != j][:120]
    e_idx = np.array([src, dst], dtype=np.int64)
    e_f = rng.normal(0.0, 0.5, size=(len(src), 9)).astype(np.float32)

    enc = encode_nfl_play_graph(n_x, e_idx, e_f)
    assert enc["embedding_dim"] == 16
    assert enc["node_out_shape"] == [23, 32]
    assert enc["embedding_norm"] > 0.0

    # Verify gradient flow in GraphAttentionPlayEncoder
    m = GraphAttentionPlayEncoder()
    tx = torch.tensor(n_x, requires_grad=True)
    emb, _ = m(tx, torch.tensor(e_idx), torch.tensor(e_f))
    emb.sum().backward()
    assert tx.grad is not None and float(tx.grad.abs().sum().item()) > 0.0

    calm = compute_punt_muff_and_hidden_yardage_score(45.0, 2.0, 400.0, 45.0, 7.0)
    windy = compute_punt_muff_and_hidden_yardage_score(52.0, 22.0, 35.0, 45.0, 1.8)
    assert windy["muff_hazard_prob"] > calm["muff_hazard_prob"]

    sym = verify_core_identities_sympy()
    assert sym["all_verified"] is True
    assert 0.5 < dixon_coles_tau(0, 0, 1.8, 1.5, -0.05) <= 1.2
    front = pareto_frontier_dfs_portfolio(np.array([150.0, 130.0, 160.0]), np.array([210.0, 190.0, 220.0]), np.array([1.2, 1.5, 0.9]))
    assert 2 in front
    clk = simulate_drive_clock_possession_events()
    assert clk["mean_total_snaps"] > 50.0


def test_glicko2_glickman_canonical_colley_rapm_causality_and_power() -> None:
    r_p, rd_p, sig_p = glicko2_single_period_update(
        1500.0, 200.0, 0.06, [(1400.0, 30.0, 1.0), (1550.0, 100.0, 0.0), (1700.0, 300.0, 0.0)], tau=0.5
    )
    assert abs(r_p - 1464.05) < 0.05
    assert abs(rd_p - 151.52) < 0.05
    assert abs(sig_p - 0.06) < 0.002

    # Build tiny synthetic schedule confirming week-1 prior causality (unmodified when week-1 scores flip)
    rows = []
    teams = ["KC", "BUF", "BAL", "PHI", "DET", "SF"]
    gid = 1
    for szn in (2024, 2025):
        for wk in range(1, 7):
            for i in range(0, 6, 2):
                hm, aw = teams[(i + wk) % 6], teams[(i + wk + 1) % 6]
                rows.append({"game_id": f"{szn}_{wk}_{gid}", "season": szn, "week": wk, "home_team": hm, "away_team": aw, "home_score": 24 + (i % 3) * 3, "away_score": 17, "margin_vs_spread": 2.0, "total_vs_line": -1.0})
                gid += 1
    g_a = pd.DataFrame(rows)
    g_b = g_a.copy()
    # Mutate LAST week scores -> all earlier week predictions must remain bit-identical!
    g_b.loc[g_b["season"] == 2025, "home_score"] = 55
    g2_a, g2_b = compute_causal_glicko2_ratings(g_a), compute_causal_glicko2_ratings(g_b)
    cr_a, cr_b = compute_causal_colley_and_rapm(g_a), compute_causal_colley_and_rapm(g_b)
    ss_a, ss_b = compute_causal_state_space_momentum(g_a), compute_causal_state_space_momentum(g_b)
    m24 = g_a["season"].to_numpy() == 2024
    assert np.allclose(g2_a.loc[m24].to_numpy(), g2_b.loc[m24].to_numpy())
    assert np.allclose(cr_a.loc[m24].to_numpy(), cr_b.loc[m24].to_numpy())
    assert np.allclose(ss_a.loc[m24].to_numpy(), ss_b.loc[m24].to_numpy())

    rng = np.random.default_rng(1)
    y = rng.integers(0, 2, size=200).astype(float)
    p = np.where(y == 1.0, 0.56, 0.44)
    hac = compute_statistical_power_and_hac_audit(y, p)
    assert hac["accuracy"] == 1.0 and hac["hac_z_vs_5238"] > 3.0
    pit = verify_point_in_time_feature_causality(g_a.assign(margin=g_a["home_score"] - g_a["away_score"], f_safe=g2_a["g2_diff"]), ["f_safe"])
    assert pit["ok"] is True
    ood = detect_regime_shift_activation_cluster(rng.normal(size=(80, 4)), rng.normal(size=(20, 4)))
    assert 0.0 <= ood["eval_ood_fraction"] <= 1.0


def test_wave_r_benchmark_outputs_and_hygiene() -> None:
    eval_p = REPO_ROOT / "data" / "eval" / "wave_r_engine_v2_10yr_26yr_and_props_benchmark_2026_11_23.json"
    cat_p = REPO_ROOT / "data" / "engine" / "wave_r_all_repos_gap_closure_catalog_2026_11_23.json"
    shard_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_r_deep_repos_and_engine_v2.jsonl"
    assert eval_p.is_file() and cat_p.is_file() and shard_p.is_file()
    for p in (eval_p, cat_p, shard_p):
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt)
        assert not re.search(r"C:\\Users|C:/Users", txt, re.I)

    ev = json.loads(eval_p.read_text(encoding="utf-8"))
    assert ev["deep_repo_proofs"]["kirkins_overround_fixed"]["overround_keys"]
    assert ev["causality_and_ood_audits"]["point_in_time_causality"]["ok"] is True
    assert ev["engine_v2_10season_2018_2026"]["spread_ats_v2_none"]["overall"]["brier"] < 0.255
    assert ev["engine_v2_26season_2001_2026"]["totals_ou_v2_26season"]["overall"]["n"] >= 6000
    assert len(ev["player_props_v2_11markets"]["continuous_cqr_7markets"]) == 7
    assert len(ev["player_props_v2_11markets"]["discrete_poisson_4markets"]) == 4
