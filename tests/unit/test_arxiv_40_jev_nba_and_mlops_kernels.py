#!/usr/bin/env python3
"""Unit tests for the 40-paper net-new arXiv wave: JEV trust, NBA copula/role/BIMOS & MLOps guards."""

from __future__ import annotations

import math
from pathlib import Path
import sys

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.calibration.jev_policy_and_consistency_kernels import (
    apply_prior_shift_and_clipped_platt,
    audit_logical_consistency_arbitrage,
    coarse_to_fine_permutation_readout,
    compute_restricted_readout_diagnostics,
    debiased_prevalence_ppi,
    evaluate_snap_loop_and_evidence_gate,
    fit_and_eval_policy_aware_calibrator,
)
from intelligence.nba.nba_role_copula_and_tactics import (
    allocate_minutes_role_inverse_opt,
    build_role_conditioned_sgp_corr_matrix,
    compute_25cell_teammate_crowding_lineup_value,
    compute_bimos_pbcf_offball_field,
    compute_exact_hermite_copula_pearson,
    compute_reference_rotation_and_role_similarity,
    evaluate_role_coverage_with_cuts_lp,
    grade_possession_execution_vs_outcome,
    optimize_risk_averse_cvar_dfs_portfolio,
    score_bimos_with_rim_contest,
    score_possession_timeline_cutoff_qa,
)
from intelligence.ops.autonomous_mlops_reliability_guards import (
    check_harness_intent_and_non_inferiority,
    evaluate_esrl_tta_stability_guard,
    evaluate_evidence_gated_transition_and_exposure_rate,
    score_dare_linucb_retrain_trigger,
    verify_embedded_provenance_dag_and_config,
)
from scripts.ops.gse_sniper_card import SniperCandidate, evaluate_sniper_candidate
from scripts.ops.verify_and_wire_all_layers_before_sim import verify_layer_4_equations_and_operators


def test_jev_restricted_readout_prior_shift_and_policy_certification() -> None:
    ro = compute_restricted_readout_diagnostics(
        [0.64, 0.16],
        ["PASS", "RUN"],
        {"model_id": "jev-1.14", "template_hash": "abc"},
        total_vocab_allowed_mass=0.80,
    )
    assert math.isclose(ro["allowed_mass_Z"] + ro["leakage_mass_L"], 1.0, abs_tol=1e-9)
    assert ro["predicted_key"] == "PASS"
    assert abs(ro["recomputed_confidence"] - 0.80) < 1e-4

    # 2611.31875: 0.5 prior under 1:1 -> 0.0038 rare-event prevalence
    ps = apply_prior_shift_and_clipped_platt(0.50, train_sample_prior=0.50, target_prior=0.0038)
    assert math.isclose(ps["calibrated_probs"], 0.0038, abs_tol=1e-4)
    assert ps["naive_half_cutoff_warning"] is True

    # Extremes clipped strictly away from 0/1 infinities
    extreme = apply_prior_shift_and_clipped_platt([0.0, 1.0], train_sample_prior=0.5, target_prior=0.5)
    assert 0.0 < extreme["calibrated_probs"][0] < 1e-4
    assert 1.0 - 1e-4 < extreme["calibrated_probs"][1] < 1.0

    # 2610.17309: route-specific Clopper-Pearson certification
    rng = np.random.default_rng(7)
    raw = np.concatenate([rng.uniform(0.88, 0.99, 60), rng.uniform(0.55, 0.90, 40)])
    y_route_ok = np.ones(60, dtype=int)
    y_route_ok[0] = 0  # 1/60 error -> CP UB ~ 0.077 overall, high slice <= 0.05
    y_route_noisy = np.zeros(40, dtype=int)
    y_route_noisy[:20] = 1
    pol = fit_and_eval_policy_aware_calibrator(
        np.concatenate([raw[:60], raw[60:]]),
        np.concatenate([y_route_ok, y_route_noisy]),
        ["consensus"] * 60 + ["solo"] * 40,
        alpha=0.10,
    )
    assert pol["route_summaries"]["consensus"]["route_certified"] is True
    assert pol["route_summaries"]["solo"]["route_certified"] is False


def test_logical_arbitrage_snap_guards_ppi_and_jams_readout() -> None:
    arb_bad = audit_logical_consistency_arbitrage({"p": 0.65, "not_p": 0.65, "q_given_p": 0.80, "p_and_q": 0.15})
    assert arb_bad["arbitrage_pass"] is False
    assert "Negation" in arb_bad["lmsr_violations"]
    assert "Cond" in arb_bad["lmsr_violations"]

    arb_ok = audit_logical_consistency_arbitrage(
        {"p": 0.60, "not_p": 0.40, "q": 0.50, "q_given_p": 0.50, "p_and_q": 0.30, "p_given_q": 0.60, "p_given_not_q": 0.60}
    )
    assert arb_ok["arbitrage_pass"] is True

    gate_loop = evaluate_snap_loop_and_evidence_gate(
        ["pass", "run"], "h2", state_hash_history=["h1", "h2", "h2"], max_repeat=2
    )
    assert not gate_loop["allow_continue"] and gate_loop["action"] == "BREAK"

    gate_insuff = evaluate_snap_loop_and_evidence_gate(
        ["pass"], "h3", evidence_noul_p_insufficient=0.72, insufficiency_cutoff=0.5
    )
    assert not gate_insuff["allow_continue"] and gate_insuff["action"] == "INSUFFICIENT_EVIDENCE"

    ppi = debiased_prevalence_ppi([0.6, 0.7], labeled_preds=[0.8, 0.7], labeled_outcomes=[1.0, 0.0], pvalues=[0.005, 0.08])
    assert math.isclose(ppi["ppi_debiased_prevalence"], 0.40, abs_tol=1e-6)
    assert ppi["bh_rejected"] == [True, False]

    # JAMS coarse-to-fine permutation readout recovers strongest deterministic option across K=25
    opts = [f"OPT_{i:02d}" for i in range(25)]
    def _mock_scorer(_state, ordered_opts):
        scores = [10.0 if o == "OPT_17" else (5.0 if o == "OPT_03" else 1.0) for o in ordered_opts]
        s = sum(scores)
        return [v / s for v in scores]

    res_jams = coarse_to_fine_permutation_readout(_mock_scorer, None, opts, shortlist_k=10)
    assert res_jams["mode"] == "coarse_to_fine_permutation"
    assert res_jams["best_option"] == "OPT_17"

    # Sniper candidate quarantines logical arbitrage & missing-evidence Noul without relaxing gates
    cand_bad = SniperCandidate(
        game_id="g1", matchup="A@B", market="SPREAD", selection="A -2.5",
        american_odds=-110, p_mean=0.58, p_low_90=0.55, p_high_90=0.61, market_fair_prob=0.52,
        logical_consistency_events={"p": 0.70, "not_p": 0.70},
        evidence_noul_p_insufficient=0.65,
    )
    ev = evaluate_sniper_candidate(cand_bad)
    assert ev["approved"] is False
    assert any("QUARANTINE_LOGICAL_ARBITRAGE" in r for r in ev["reasons"])
    assert any("QUARANTINE_INSUFFICIENT_EVIDENCE_PASS" in r for r in ev["reasons"])


def test_nba_role_similarity_hermite_copula_crowding_and_bimos() -> None:
    roster = [
        {"player_id": "STAR_PG", "recent_minutes": [35, 36, 34, 37, 36], "fg3a_per_min": 0.25, "ast_per_min": 0.28, "reb_per_min": 0.12},
        {"player_id": "BACKUP_PG", "recent_minutes": [22, 24, 21, 34, 33], "fg3a_per_min": 0.22, "ast_per_min": 0.25, "reb_per_min": 0.10},
        {"player_id": "WING_3D", "recent_minutes": [32, 31, 33, 38, 37], "fg3a_per_min": 0.21, "ast_per_min": 0.08, "reb_per_min": 0.16},
        {"player_id": "STAR_F", "recent_minutes": [34, 34, 35, 38, 39], "fg3a_per_min": 0.15, "ast_per_min": 0.14, "reb_per_min": 0.24},
        {"player_id": "BIG_C", "recent_minutes": [30, 32, 29, 36, 35], "fg3a_per_min": 0.03, "ast_per_min": 0.08, "reb_per_min": 0.36},
        {"player_id": "BENCH_G", "recent_minutes": [20, 22, 21, 32, 30], "fg3a_per_min": 0.19, "ast_per_min": 0.20, "reb_per_min": 0.11},
        {"player_id": "BENCH_F", "recent_minutes": [21, 20, 22, 33, 32], "fg3a_per_min": 0.14, "ast_per_min": 0.07, "reb_per_min": 0.21},
        {"player_id": "BENCH_W", "recent_minutes": [18, 19, 17, 29, 28], "fg3a_per_min": 0.18, "ast_per_min": 0.09, "reb_per_min": 0.14},
        {"player_id": "BENCH_C", "recent_minutes": [16, 17, 15, 28, 27], "fg3a_per_min": 0.04, "ast_per_min": 0.06, "reb_per_min": 0.32},
    ]
    rot = compute_reference_rotation_and_role_similarity(roster, out_player_ids=["STAR_PG"])
    assert math.isclose(sum(rot["b_minutes"].values()), 240.0, abs_tol=1e-2)
    assert rot["role_sim"]["BACKUP_PG"] > rot["role_sim"]["BIG_C"]

    with pytest.raises(ValueError):
        evaluate_role_coverage_with_cuts_lp(
            rot["b_minutes"], rot["u_cap"], rot["eb_rates"], ["STAR_PG"], margin_adjustment_enabled=True
        )
    cov_0 = evaluate_role_coverage_with_cuts_lp(rot["b_minutes"], rot["u_cap"], rot["eb_rates"], ["STAR_PG"], cut_budget_rho=0.0)
    cov_cut = evaluate_role_coverage_with_cuts_lp(rot["b_minutes"], rot["u_cap"], rot["eb_rates"], ["STAR_PG"], cut_budget_rho=10.0)
    assert cov_cut["joint_coverage"] >= cov_0["joint_coverage"] - 1e-6
    assert cov_0["margin_adjustment"] == 0.0

    alloc = allocate_minutes_role_inverse_opt(rot["b_minutes"], rot["u_cap"], rot["eb_rates"], ["STAR_PG"])
    assert math.isclose(sum(alloc.values()), 240.0, abs_tol=0.1)

    # Prop 4.1 exact Hermite vs 200k MC bivariate normal floor(exp(...)) validation
    r_lat, mu_g, sg, mu_h, sh = 0.55, 1.4, 0.45, 1.1, 0.40
    herm = compute_exact_hermite_copula_pearson(r_lat, mu_g, sg, mu_h, sh, tol=1e-12)
    rng = np.random.default_rng(123)
    z1 = rng.standard_normal(200_000)
    z2 = r_lat * z1 + math.sqrt(1.0 - r_lat ** 2) * rng.standard_normal(200_000)
    c1 = np.floor(np.exp(mu_g + sg * z1))
    c2 = np.floor(np.exp(mu_h + sh * z2))
    mc_rho = float(np.corrcoef(c1, c2)[0, 1])
    assert abs(herm["rho_pearson"] - mc_rho) < 0.01

    corr = build_role_conditioned_sgp_corr_matrix([
        {"player_id": "p1", "team": "BOS", "market": "fg3a", "role": "wing"},
        {"player_id": "p1", "team": "BOS", "market": "fta", "role": "wing"},
        {"player_id": "p2", "team": "BOS", "market": "ast", "role": "skilled_big"},
        {"player_id": "p2", "team": "BOS", "market": "tov", "role": "skilled_big"},
    ])
    assert corr.shape == (4, 4) and np.min(np.linalg.eigvalsh(corr)) > 0.0
    assert corr[0, 1] < -0.5 and corr[2, 3] > 0.35

    # 25-cell crowding + CVaR + BasketTactics + BIMOS
    att = [np.full(25, 0.8) for _ in range(5)]
    eff = [np.full(25, 1.1) for _ in range(5)]
    crowd = compute_25cell_teammate_crowding_lineup_value(att, eff)
    assert crowd["crowding_drag_pts"] > 0.0 and crowd["capped_pts_per_100"] > 0.0

    scen = np.array([[50.0, 62.0], [55.0, 20.0], [54.0, 60.0], [53.0, 59.0]])
    cvar = optimize_risk_averse_cvar_dfs_portfolio(scen, cvar_weight_rho=0.8, cvar_alpha=0.25)
    assert cvar["lineup_weights"][0] > cvar["lineup_weights"][1]

    with pytest.raises(ValueError):
        score_possession_timeline_cutoff_qa([{"ts_s": 12.5}], 10.0, {}, {})
    ex = grade_possession_execution_vs_outcome([
        {"coord_advantage": True, "outcome": "no_score"},
        {"coord_advantage": False, "outcome": "score"},
    ])
    assert ex["outcome_process_divergence_rate"] == 1.0

    pbcf = compute_bimos_pbcf_offball_field((5.0, 10.0), (22.0, 14.0), [{"player_id": "r1", "x_ft": 20.0, "y_ft": 14.0}], [{"x_ft": 15.0, "y_ft": 12.0}])
    rim_open = score_bimos_with_rim_contest(pbcf, nearest_defender_dist_ft=8.0, dwight_rim_penalty_logit=0.0)
    rim_guard = score_bimos_with_rim_contest(pbcf, nearest_defender_dist_ft=2.0, dwight_rim_penalty_logit=0.8)
    assert rim_open["bimos_contested_expected_pts"] > rim_guard["bimos_contested_expected_pts"]


def test_autonomous_mlops_guards_and_layer4_wiring() -> None:
    dare_delay = score_dare_linucb_retrain_trigger({"features": {"a": {"psi": 0.4}}}, 0.02, 0.02, 0.40, 120.0)
    assert dare_delay["action"] == "defer" and dare_delay["reason"] == "DELAYED_LABELS_BELOW_MIN_SETTLED_FRAC"

    dare_fire = score_dare_linucb_retrain_trigger({"features": {"a": {"psi": 0.45}}}, 0.05, 0.03, 0.90, 60.0)
    assert dare_fire["action"] == "fine_tune"

    esrl_fail = evaluate_esrl_tta_stability_guard(["A", "A", "B", "C"], [0.02] * 4, 0.18, 0.17, p_max=0.65)
    assert not esrl_fail["update_allowed"] and any("LOW_CONSENSUS" in r for r in esrl_fail["reasons"])
    esrl_pass = evaluate_esrl_tta_stability_guard(["A", "A", "A", "B"], [0.02] * 4, 0.18, 0.179, p_max=0.65)
    assert esrl_pass["update_allowed"] is True

    valid_cfg = {"k_commit": "abc", "d_snapshot": "d1", "f_features": "f1", "theta_weights": "w1", "p_prompt": "p1", "e_env": "py312"}
    dag_ok = verify_embedded_provenance_dag_and_config([
        {"uuid": "u1", "inputs": [], "application": "prep", "execution_command": "prep", "sha256": "11", "timestamp": "2026-12-08", "config_tuple": valid_cfg, "decision_context": "pre"},
        {"uuid": "u2", "inputs": ["u1"], "application": "train", "execution_command": "train", "sha256": "22", "timestamp": "2026-12-08", "config_tuple": valid_cfg, "decision_context": "fit"},
    ])
    assert dag_ok["ok"] and dag_ok["topological_order"] == ["u1", "u2"]

    dag_cycle = verify_embedded_provenance_dag_and_config([
        {"uuid": "u1", "inputs": ["u2"], "application": "a", "execution_command": "c", "sha256": "1", "timestamp": "t", "config_tuple": valid_cfg, "decision_context": "d"},
        {"uuid": "u2", "inputs": ["u1"], "application": "a", "execution_command": "c", "sha256": "2", "timestamp": "t", "config_tuple": valid_cfg, "decision_context": "d"},
    ])
    assert not dag_cycle["ok"] and not dag_cycle["dag_acyclic"]

    rel = evaluate_evidence_gated_transition_and_exposure_rate(
        {"phi_repo": True, "phi_release": False}, retry_budget_remaining=2, incident_counts=[4, 0, 5, 1], exposures=[100, 100, 100, 100],
        max_sla_makespan_sec=30.0, observed_makespan_sec=20.0,
    )
    assert rel["transition"] == "BOUNDED_CORRECTION_OR_ADAPTATION" and rel["retry_budget_next"] == 1
    assert rel["pearson_overdispersion_phi"] > 1.0 and rel["se_quasi_poisson"] > 0.0

    har = check_harness_intent_and_non_inferiority(["c1", "c2", "c3"], 0.890, 0.888, lambda_supp=3, eps_ni=0.005)
    assert har["ready_for_edit"] and har["non_inferiority_passed"] and har["selected_harness"] == "H_cons"

    layer4 = verify_layer_4_equations_and_operators()
    assert layer4["arxiv_40_jev_nba_mlops_verified"] is True


def test_arxiv_40_artifacts_pure_7bit_ascii() -> None:
    paths = [
        REPO_ROOT / "intelligence" / "calibration" / "jev_policy_and_consistency_kernels.py",
        REPO_ROOT / "intelligence" / "nba" / "nba_role_copula_and_tactics.py",
        REPO_ROOT / "intelligence" / "ops" / "autonomous_mlops_reliability_guards.py",
        REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-12-08" / "arxiv_40_paper_batch_receipt_2026_12_08.json",
        REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-12-08" / "ARXIV-40-PAPER-JEV-NBA-AND-MLOPS-SYNTHESIS.md",
        REPO_ROOT / "docs" / "engine" / "research" / "2026-12-08" / "JEV-CALIBRATION-TRUST-AND-AUTONOMOUS-MLOPS-SPEC.md",
        REPO_ROOT / "docs" / "props" / "research" / "2026-12-08" / "NBA-ROLE-MINUTES-COPULA-AND-BIMOS-SPEC.md",
        REPO_ROOT / "brain" / "feeds" / "2026-12-08" / "arxiv_42_jev_nba_and_autonomous_mlops_2026_12_08.jsonl",
    ]
    for p in paths:
        assert p.is_file(), f"Missing artifact {p}"
        raw = p.read_bytes()
        assert all(b < 128 for b in raw), f"Non-ASCII byte in {p}"
