#!/usr/bin/env python3
"""Unit and integration verification tests for the 35-paper mathematical stack and live gates."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.calibration.fair_gamble_kelly_credal_evaluator import (
    BIB35_ARXIV_IDS,
    compute_trace_conjugate_shrinkage,
    evaluate_beuoy_bayesian_kelly_consensus,
    evaluate_credal_ambiguity_and_compendium_gate,
    evaluate_fair_gamble_regret_and_calibration,
    evaluate_worldcuparena_multi_task_forecast,
    score_mciver_tournament_matchup_and_bracket,
)
from intelligence.dfs.dfs_and_fantasy_accuracy_engine import (
    optimize_3_archetype_classic_portfolio,
)
from scripts.ops.dfs_stochastic_milp_optimizer import (
    build_sample_week9_dfs_slate_pool,
    evaluate_dfs_portfolio_clark_and_overlay,
)
from scripts.ops.gse_sniper_card import (
    SniperCandidate,
    build_sniper_card,
    evaluate_sniper_candidate,
)
from scripts.ops.verify_and_wire_all_layers_before_sim import (
    verify_layer_4_equations_and_operators,
)


def test_derr_williamson_fair_gamble_clairvoyance_and_duality() -> None:
    perfect = evaluate_fair_gamble_regret_and_calibration(
        probs=[0.0, 1.0, 0.0, 1.0, 1.0],
        outcomes=[0.0, 1.0, 0.0, 1.0, 1.0],
        n_bins=2,
    )
    assert perfect["clairvoyant_zero_profit"] is True
    assert perfect["calibration_gamble_l1"] == 0.0
    assert perfect["swap_regret_brier_capital"] == 0.0

    # Constant shift duality: L2 calibration gamble capital equals shift swap-regret gain
    rng = np.random.default_rng(7)
    probs = np.clip(rng.uniform(0.25, 0.80, size=100), 0.05, 0.95)
    y = (rng.uniform(0.0, 1.0, size=100) < np.clip(probs + 0.12, 0.0, 1.0)).astype(float)
    res = evaluate_fair_gamble_regret_and_calibration(probs, y, n_bins=5, max_swap_regret=0.01)
    assert res["shift_swap_l2_duality_gap"] < 1e-10
    assert res["calibration_gamble_l2"] > 0.01
    assert res["certificate_passed"] is False


def test_beuoy_table2_and_phi_sea_conservation() -> None:
    # Exact reproduction of Beuoy (2602.09982v1) Table 2 Q1->Q4 Bob vs Alice sequence:
    # Final credibilities converge strictly to ~0.41 / ~0.59 with conservation sum_b=1, sum_w=0
    seq = [
        [0.80, 0.50],
        [0.50, 0.50],
        [0.50, 0.80],
        [0.80, 0.80],
    ]
    res = evaluate_beuoy_bayesian_kelly_consensus(
        seq,
        model_names=["Bob", "Alice"],
        settled_outcome=1,
    )
    assert abs(res["steps"][0]["market_consensus_prob"] - 0.65) < 1e-5
    assert abs(res["steps"][1]["credibility_weights"]["Bob"] - 0.450549) < 1e-4
    assert abs(res["steps"][1]["credibility_weights"]["Alice"] - 0.549451) < 1e-4
    assert res["pre_settlement_credibility"]["Alice"] > 0.58
    assert res["pre_settlement_credibility"]["Bob"] < 0.42
    assert abs(res["bankroll_sum"] - 1.0) < 1e-7
    assert abs(res["win_share_sum"]) < 1e-7
    assert abs(res["post_settlement_wealth_sum"] - 1.0) < 1e-7

    # PHI @ SEA 12/18/23 Table 16-17 direction check (Open Source Football vs ESPN):
    phi_sea = [
        [0.183, 0.095],
        [0.161, 0.073],
        [0.366, 0.283],
        [0.337, 0.226],
        [0.294, 0.188],
        [0.800, 0.913],
    ]
    nfl_res = evaluate_beuoy_bayesian_kelly_consensus(phi_sea, model_names=["OSF", "ESPN"])
    assert nfl_res["pre_settlement_credibility"]["OSF"] > nfl_res["pre_settlement_credibility"]["ESPN"]


def test_mciver_trace_worldcuparena_and_compendium_causality() -> None:
    mc = score_mciver_tournament_matchup_and_bracket(
        team_a_features=[118.5, 92.0, 0.88, 0.44],
        team_b_features=[110.0, 99.5, 0.72, 0.49],
        beta_weights=[0.08, -0.09, 1.5, -4.0],
        actual_ranks=[1, 2, 3, 4],
        predicted_ranks=[1, 2, 4, 3],
    )
    assert mc["p_team_a_win"] > 0.80
    assert abs((mc["p_team_a_win"] + mc["p_team_b_symmetric"]) - 1.0) < 1e-5
    assert abs(mc["spearman_bracket_rho"] - 0.8) < 1e-6

    tr = compute_trace_conjugate_shrinkage(60.0, 100.0, prior_prob=0.5, kappa=100.0)
    assert tr["shrunk_prob"] == pytest.approx(0.55, abs=1e-6)

    wca_exact = evaluate_worldcuparena_multi_task_forecast([0.65, 0.20, 0.15], 0, 2, 1, 2, 1)
    wca_miss = evaluate_worldcuparena_multi_task_forecast([0.65, 0.20, 0.15], 0, 1, 0, 4, 0)
    assert wca_exact["exact_score_hit"] is True
    assert wca_exact["scoreline_closeness"] == pytest.approx(1.0)
    assert 0.20 < wca_miss["scoreline_closeness"] < 0.25

    w10 = evaluate_credal_ambiguity_and_compendium_gate(
        family_probs=[0.57, 0.59, 0.56],
        breakeven_prob=0.5238,
        team="BUF",
        opp_team="KC",
        target_week=10,
    )
    w11 = evaluate_credal_ambiguity_and_compendium_gate(
        family_probs=[0.57, 0.59, 0.56],
        breakeven_prob=0.5238,
        team="BUF",
        opp_team="KC",
        target_week=11,
    )
    assert w10["compendium_context"]["causal_eligible"] is False
    assert w11["compendium_context"]["causal_eligible"] is True
    assert w11["compendium_context"]["matchup_mult"] > 0.0


def test_sniper_card_credal_and_fair_gamble_quarantines(tmp_path: Path) -> None:
    strong = SniperCandidate(
        game_id="2026_15_BUF_KC",
        matchup="BUF @ KC",
        market="spread",
        selection="BUF +2.5",
        american_odds=-110,
        p_mean=0.65,
        p_low_90=0.59,
        p_high_90=0.71,
        market_fair_prob=0.59,
        independent_confirmed_signals=2,
        rush_scheme_stress_tested=True,
        model_family_probs=(0.64, 0.65, 0.66),
        fair_gamble_cert_passed=True,
    )
    res_ok = evaluate_sniper_candidate(strong)
    assert res_ok["approved"] is True
    assert res_ok["credal_gate"] is not None
    assert res_ok["credal_gate"]["credal_lower"] > 0.5238

    # Even with p_mean=0.59, limited pseudo_n=45 relative-likelihood interval straddles -110 vig (0.495 < 0.5238)
    borderline = SniperCandidate(
        game_id="2026_15_BUF_KC",
        matchup="BUF @ KC",
        market="spread",
        selection="BUF +2.5",
        american_odds=-110,
        p_mean=0.59,
        p_low_90=0.555,
        p_high_90=0.63,
        market_fair_prob=0.555,
        model_family_probs=(0.59, 0.60, 0.585),
        fair_gamble_cert_passed=True,
    )
    res_border = evaluate_sniper_candidate(borderline)
    assert res_border["approved"] is False
    assert any(r.startswith("QUARANTINE_CREDAL_AMBIGUITY") for r in res_border["reasons"])

    # Disagreement across models pushes credal_lower below -110 breakeven (0.5238) -> QUARANTINE
    ambiguous = SniperCandidate(
        game_id="2026_15_BUF_KC",
        matchup="BUF @ KC",
        market="spread",
        selection="BUF +2.5",
        american_odds=-110,
        p_mean=0.56,
        p_low_90=0.55,
        p_high_90=0.62,
        market_fair_prob=0.54,
        model_family_probs=(0.45, 0.65),
        fair_gamble_cert_passed=False,
    )
    res_bad = evaluate_sniper_candidate(ambiguous)
    assert res_bad["approved"] is False
    assert any(r.startswith("QUARANTINE_CREDAL_AMBIGUITY") for r in res_bad["reasons"])
    assert "QUARANTINE_FAIR_GAMBLE_REGRET" in res_bad["reasons"]

    card = build_sniper_card(
        candidates=[strong],
        walkforward_verified=True,
        walkforward_summary={"record": "14-7-0"},
        beuoy_ensemble_seq=[[0.62, 0.54], [0.60, 0.58]],
        fair_gamble_history=([0.5, 0.8, 0.2], [1.0, 1.0, 0.0]),
        output_path=tmp_path / "sniper.json",
    )
    assert card["beuoy_consensus"] is not None
    assert card["fair_gamble_audit"] is not None
    assert len(card["plays"]) == 1


def test_dfs_clark_expected_max_and_presim_layer4_hook() -> None:
    pool = build_sample_week9_dfs_slate_pool()
    pool["game_id"] = pool["team"] + "@" + pool["opponent"]
    pool["is_sub_floor_trap"] = False
    rng = np.random.default_rng(123)
    mu = pool["projection"].to_numpy(dtype=np.float64)
    fpts = np.maximum(0.0, mu[None, :] * (1.0 + 0.28 * rng.standard_normal(size=(250, len(pool)))))

    lineups = optimize_3_archetype_classic_portfolio(pool, fpts, num_lineups=2)
    assert len(lineups) == 2
    audit = lineups[0].attrs.get("clark_and_overlay_audit")
    assert audit is not None
    assert audit["lineups_evaluated"] == 2
    assert any(m.get("pair") == "0-1" and m["max_lift_over_best_single_mean"] > 0.0 for m in audit["clark_pair_metrics"])

    overlay_eval = evaluate_dfs_portfolio_clark_and_overlay(
        lineups=lineups,
        scenario_points=fpts,
        player_pool_order=pool["player"].tolist(),
        contest_meta={
            "prize_pool": 10000.0,
            "entry_fee": 20.0,
            "current_entries": 320,
            "max_entries": 500,
            "minutes_to_lock": 12.0,
            "fill_velocity_per_min": 4.0,
        },
    )
    assert overlay_eval["contest_overlay"]["expected_overlay_roi"] > 0.0

    layer4 = verify_layer_4_equations_and_operators()
    assert layer4["fair_gamble_beuoy_credal_compendium_verified"] is True
    assert layer4["bib35_verified_count"] == 35


def test_receipt_and_mind_feed_35_complete_and_ascii_clean() -> None:
    receipt_p = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-12-08" / "bib35_arxiv_compendium_verified_receipt.json"
    feed_p = REPO_ROOT / "brain" / "feeds" / "2026-12-08" / "bib35_arxiv_and_compendium_2026_12_08.jsonl"
    receipt = json.loads(receipt_p.read_text(encoding="utf-8"))
    assert receipt["total_entries"] == 35
    assert receipt["arxiv_pdfs_verified"] == 34
    assert receipt["retracted_count"] == 0
    assert len(BIB35_ARXIV_IDS) == 34

    feed_lines = [l for l in feed_p.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(feed_lines) == 35
    for line in feed_lines:
        assert "\u2014" not in line
        obj = json.loads(line)
        assert obj["retracted"] is False
