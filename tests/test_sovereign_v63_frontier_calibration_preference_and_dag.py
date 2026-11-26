#!/usr/bin/env python3
"""Tests for Sovereign V63 Frontier Calibration, Fail-Closed Decision DAG,
Crupi-Tentori News Shrinkage, EVPI Evidence Planner, Saerens EM + Mondrian Conformal,
Non-Transitive Skew-Symmetric Preference, Joint Kalman + QB Familiarity & Governance.
"""
from __future__ import annotations

import numpy as np
import pytest

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.sovereign_v63_frontier_calibration_preference_and_dag import (
    bk563_execute_fail_closed_decision_dag_and_cascade,
    bk564_crupi_tentori_z_and_logodds_news_shrinkage,
    bk565_evpi_pre_decision_evidence_planner,
    bk566_saerens_em_label_shift_and_mondrian_conformal,
    bk567_non_transitive_skew_symmetric_matchup_preference,
    bk568_joint_team_hfa_kalman_and_qb_familiarity,
    bk569_superior_scoring_wilson_beta_trust_and_gmo_pool,
    bk570_audit_fifty_two_repo_frontier_wave_governance,
    fit_optimal_logodds_news_scale,
    run_v63_frontier_calibration_preference_and_dag_showcase,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer


def test_bk563_dag_propagates_upstream_abstain_halt() -> None:
    res = bk563_execute_fail_closed_decision_dag_and_cascade(
        nodes=[
            {"id": "stage0", "status": "CRITICAL_BLOCK", "probs": [0.9, 0.1]},
            {"id": "stage1", "status": "READY", "probs": [0.8, 0.2]},
            {"id": "stage2", "status": "READY", "probs": [0.7, 0.3]},
            {"id": "independent_branch", "status": "READY", "probs": [0.55, 0.45]},
        ],
        edges=[("stage0", "stage1"), ("stage1", "stage2")],
        escalation_threshold=0.75,
    )
    by_id = {n["id"]: n for n in res["nodes"]}
    assert by_id["stage1"]["effective_status"] == "HALTED_UPSTREAM_ABSTAIN"
    assert by_id["stage2"]["effective_status"] == "HALTED_UPSTREAM_ABSTAIN"
    assert by_id["independent_branch"]["effective_status"] == "READY"
    assert by_id["independent_branch"]["escalate_system2"] is True
    assert res["any_halted"] is True


def test_bk564_crupi_tentori_and_logodds_news_shrinkage() -> None:
    out = bk564_crupi_tentori_z_and_logodds_news_shrinkage(0.55, 0.80, c_star=0.50)
    assert out["crupi_tentori_z"] > 0.5
    assert 0.55 < out["shrunk_posterior_prob"] < 0.80

    rng = np.random.default_rng(7)
    pri = rng.uniform(0.35, 0.65, size=150)
    shk = np.clip(pri + rng.normal(0.0, 0.25, size=150), 0.05, 0.95)
    y = rng.binomial(1, np.clip(0.5 * pri + 0.5 * shk, 0.05, 0.95))
    fit = fit_optimal_logodds_news_scale(pri, shk, y)
    assert fit["improves_over_unshrunk"] is True
    assert 0.05 <= fit["c_star"] <= 1.0


def test_bk565_evpi_planner_ranks_high_leverage_cheap_check_first() -> None:
    plan = bk565_evpi_pre_decision_evidence_planner(
        base_prob=0.54,
        candidate_checks=[
            {"id": "noise", "label": "Low Info", "cost": 1.0, "prob_positive": 0.5, "prob_if_positive": 0.545, "prob_if_negative": 0.535},
            {"id": "qb_active", "label": "QB1 Active Check", "cost": 0.2, "prob_positive": 0.4, "prob_if_positive": 0.72, "prob_if_negative": 0.42},
        ],
    )
    assert plan["top_check_id"] == "qb_active"
    assert plan["ranked_checks"][0]["flips_decision_boundary"] is True


def test_bk566_saerens_em_tracks_prior_shift_and_mondrian_quantiles() -> None:
    rng = np.random.default_rng(42)
    src_p = rng.uniform(0.2, 0.8, size=200)
    src_y = rng.binomial(1, src_p)
    tgt_p = np.clip(src_p + 0.12, 0.05, 0.95)
    res = bk566_saerens_em_label_shift_and_mondrian_conformal(src_p, src_y, tgt_p, alpha=0.10)
    assert res["estimated_target_prior_pi"] > res["source_prior_pi"]
    assert 0.0 < res["mondrian_q0_neg"] < 1.0
    assert 0.0 < res["mondrian_q1_pos"] < 1.0


def test_bk567_non_transitive_rock_paper_scissors_cycle_and_antisymmetry() -> None:
    u_a = np.array([1.0, 0.2, 0.1, 0.0, 0.1, -0.1])
    u_b = np.array([-0.5, 0.2, 0.1, -0.866, 0.1, -0.1])
    u_c = np.array([-0.5, 0.2, 0.1, 0.866, 0.1, -0.1])
    ab = bk567_non_transitive_skew_symmetric_matchup_preference(u_a, u_b)
    bc = bk567_non_transitive_skew_symmetric_matchup_preference(u_b, u_c)
    ca = bk567_non_transitive_skew_symmetric_matchup_preference(u_c, u_a)
    assert ab["antisymmetry_residual"] < 1e-10
    assert ab["prob_home_beats_away"] > 0.65
    assert bc["prob_home_beats_away"] > 0.65
    assert ca["prob_home_beats_away"] > 0.65


def test_bk568_kalman_hfa_and_bk569_superior_scoring_trust_and_bk570_governance() -> None:
    kal = bk568_joint_team_hfa_kalman_and_qb_familiarity(
        prior_ratings=[0.0, 0.0],
        prior_vars=[8.0, 8.0],
        hfa_mean=1.5,
        hfa_var=0.5,
        game_obs=[{"home_idx": 0, "away_idx": 1, "home_margin": 14.0}],
        qb_starts_with_team=8,
        team_games_played=4,
    )
    assert kal["updated_ratings"][0] > kal["updated_ratings"][1]
    assert kal["qb_familiarity"] == pytest.approx(0.5)
    assert kal["early_season_sample_discount"] < 1.0

    sup = bk569_superior_scoring_wilson_beta_trust_and_gmo_pool(
        model_probs=[0.60, 0.65, 0.55],
        settled_wins=40,
        settled_total=56,
        probs_matrix=[[0.7, 0.3], [0.4, 0.6]],
        y_true=[0, 0],
        lambda_penalty=0.25,
    )
    assert sup["gmo_pooled_prob"] > 0.58
    assert sup["small_sample_trust_passed"] is True
    assert sup["superior_score_s_lambda"] > sup["brier_score"]

    gov = bk570_audit_fifty_two_repo_frontier_wave_governance()
    assert gov["zero_offensive_code_vendored"] is True
    assert gov["zero_agpl_gpl_code_vendored"] is True


def test_v63_unified_engine_and_mcp_server_wired() -> None:
    showcase = run_v63_frontier_calibration_preference_and_dag_showcase()
    assert showcase["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V63"

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot_v63()
    assert snap["active_kernels_through_v63"] == 570
    assert snap["v63_kernel_module_present"] is True

    mcp = GSEIntelligenceMCPServer()
    tools = mcp.list_tools(include_v63_extensions=True)
    assert any(t["name"] == "gse_evaluate_v63_frontier_calibration_preference_and_dag" for t in tools)
