"""Wave AB tests: All 26 alphaXiv/arXiv paper mathematical kernels, live Foundry/ACI wiring,
real 2016-2025 NFL spine + 2026 PBP empirical artifacts, synchronized equation matrix hash,
additive LanceDB Mind recall, and strict 7-bit ASCII / zero-user-path hygiene.
"""
from __future__ import annotations

import pytest
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np
import pandas as pd

from intelligence.corpus.lancedb_hybrid_mind_rag import query_mind_hybrid
from intelligence.features.wave_aa_state_space_graph_laplacian_qb_spine import OMEGA_V3_BASE_12_FEATURES
from intelligence.features.wave_ab_hmm_trench_movement_and_sdr_kernels import (
    CovariateDrivenStickyHMM,
    adaptive_glicko2_shock_update,
    compute_defensive_convergence_and_gca,
    compute_gaussian_copula_hmm_emission,
    dynamic_commensurate_bivariate_poisson_probs,
    encode_fuzzy_spatial_formation,
    estimate_fast_resistance_graph_laplacian,
    evaluate_step_and_turn_von_mises,
    fit_catalytic_prior_multinomial_ep,
    fit_ridge_bradley_terry_pass_block,
    fit_transform_elo_history_sdr,
    simulate_quantity_quality_match_outcomes,
)
from intelligence.models.wave_aa_gse_omega_v3_foundry_engine import GSEOmegaV3FoundryEngine
from intelligence.models.wave_ab_credal_aggregation_coherence_and_scoring import (
    aggregate_prior_agnostic_minimax,
    aggregate_substitutable_extremized,
    compute_relative_likelihood_credal_set,
    compute_tailored_bregman_scoring_loss,
    evaluate_proper_scoring_rule_family,
    project_beliefs_to_coherent_polytope,
    recalibrate_joint_expert_contingency,
    run_adaptive_bayesian_online_expert_grid,
    run_locally_weighted_aci,
    score_imprecise_credal_forecast,
)
from intelligence.models.wave_z_gse_omega_v3_autoresearch_engine import run_locally_weighted_aci as wired_lw_aci

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_wave_ab_feature_and_state_space_kernels() -> None:
    rng = np.random.default_rng(20261124)

    # 1. Sticky Covariate HMM (2003.10791, 2303.17863, 2308.02414, 2611.08445)
    seqs_x = [rng.normal(0.0, 1.0, size=(8, 3)) for _ in range(30)]
    seqs_y = [(rng.random(8) < (1.0 / (1.0 + np.exp(-0.8 * x[:, 0])))).astype(float) for x in seqs_x]
    hmm = CovariateDrivenStickyHMM(n_states=2, kappa=0.8).fit(seqs_x, seqs_y, max_iter=4, l2_reg=2.0)
    fs = hmm.forward_filter_and_smooth(seqs_x[0], seqs_y[0])
    assert fs["predictive_probs"].shape == (8,)
    assert np.allclose(np.sum(fs["filtered_states"], axis=1), 1.0, atol=1e-6)
    assert np.allclose(np.sum(fs["smoothed_states"], axis=1), 1.0, atol=1e-6)
    masked = hmm.predict_masked_action_probs(seqs_x[0][0], fs["filtered_states"][0], feasible_mask=[False, True])
    assert abs(float(masked[0])) < 1e-9 and abs(float(masked[1]) - 1.0) < 1e-9
    sj = hmm.stationary_and_sojourn_metrics()
    assert abs(sum(sj["stationary_distribution"]) - 1.0) < 1e-4

    # 2. Copula HMM density & Tracking GCA
    assert float(compute_gaussian_copula_hmm_emission(0.9, 0.9, 0.6)) > float(compute_gaussian_copula_hmm_emission(0.9, 0.1, 0.6))
    gca = compute_defensive_convergence_and_gca([10.0, 20.0], [5.0, 0.0], [15.0, 20.0], [-3.0, 0.0], [0.1, 0.1], [[0.2, 0.2]])
    assert gca["closing_velocity_convergence"] > 0.0 and gca["gca_advantage"] > 0.0

    # 3. Ridge Bradley-Terry Pass Block + disruption weights
    r_ids = ["EdgeA", "EdgeB", "EdgeA", "EdgeB"] * 20
    b_lists = [["LT1"], ["LT1"], ["LT2", "LG1"], ["LT2", "LG1"]] * 20
    wins = [1, 0, 1, 0] * 20
    bt = fit_ridge_bradley_terry_pass_block(r_ids, b_lists, wins)
    assert bt["rusher_ratings"]["EdgeA"] > bt["rusher_ratings"]["EdgeB"]
    assert bt["sack_normalized_disruption_weights"]["sack"] == 1.0

    # 4. Step-and-turn von Mises + Catalytic Multinomial EP + Fuzzy spatial
    st = evaluate_step_and_turn_von_mises(np.array([[1.0, 0.0]]), [0.5], [0.0], [0.5, 0.0], 0.1, 0.0, [0.0, 0.0], [50.0])
    assert st["log_likelihood"].shape == (1,) and float(st["expected_end_yardline"][0]) < 50.0

    X_ep = rng.normal(0.0, 1.0, size=(210, 5))
    y_ep = np.tile(np.arange(7), 30)
    d_cnt = np.full(210, 5)
    ep_res = fit_catalytic_prior_multinomial_ep(X_ep, y_ep, d_cnt, X_ep[:10], tau_catalytic=35.0)
    assert ep_res["probs_te"].shape == (10, 7) and np.allclose(np.sum(ep_res["probs_te"], axis=1), 1.0, atol=1e-6)

    pos = np.array([[20.0, 20.0], [45.0, 28.0]])
    f_a = encode_fuzzy_spatial_formation(pos)
    f_b = encode_fuzzy_spatial_formation(pos[::-1])
    assert np.allclose(f_a, f_b, atol=1e-9)

    # 5. Quant-Qual, Glicko-2 shock, Elo SDR, Commensurate Poisson & Fast Laplacian (n < p)
    qq_hi = simulate_quantity_quality_match_outcomes(100.0, n_sims=1000, seed=1)
    qq_lo = simulate_quantity_quality_match_outcomes(-100.0, n_sims=1000, seed=1)
    assert qq_hi["home_win_prob"] > 0.5 > qq_lo["home_win_prob"]

    g_no_shk = adaptive_glicko2_shock_update(1500.0, 50.0, 0.06, 1500.0, 50.0, 7.0, roster_shock=0.0)
    g_shk = adaptive_glicko2_shock_update(1500.0, 50.0, 0.06, 1500.0, 50.0, 7.0, roster_shock=1.0)
    assert g_shk["rd_home_pre_inflated"] > g_no_shk["rd_home_pre_inflated"]
    assert abs((g_shk["p_home"] + g_shk["p_tie"] + g_shk["p_away"]) - 1.0) < 1e-4

    X_lag = rng.normal(0.0, 1.0, size=(120, 6))
    y_bin = (rng.random(120) < (1.0 / (1.0 + np.exp(-X_lag[:, 0] - 0.5 * X_lag[:, 1])))).astype(float)
    sdr = fit_transform_elo_history_sdr(X_lag[:90], y_bin[:90], X_lag[90:], n_slices=2, n_components=2)
    assert sdr["X_sdr_tr"].shape == (90, 2) and sdr["X_sdr_te"].shape == (30, 2)

    biv = dynamic_commensurate_bivariate_poisson_probs(2.2, 1.4, 0.2, 2.5, 1.3)
    assert abs((biv["p_home"] + biv["p_draw"] + biv["p_away"]) - 1.0) < 1e-4 and biv["p_home"] > biv["p_away"]

    lap = estimate_fast_resistance_graph_laplacian(rng.normal(0.0, 1.0, size=(6, 16)))
    assert lap["laplacian"].shape == (16, 16) and lap["fiedler_algebraic_connectivity"] >= 0.0


def test_wave_ab_credal_aggregation_coherence_and_live_wiring() -> None:
    rng = np.random.default_rng(777)

    # Aggregation & Online Bayes
    ext = aggregate_substitutable_extremized([0.70, 0.75, 0.65], prior_p=0.5, substitutability_gamma=0.25)
    assert ext["p_agg"] > ext["mean_prob"]
    mm = aggregate_prior_agnostic_minimax([0.40, 0.60, 0.80], regret_regularization=0.0)
    assert 0.55 <= mm["p_minimax"] <= 0.65

    P_tr = rng.uniform(0.2, 0.8, size=(160, 3))
    y_tr = (rng.random(160) < np.mean(P_tr, axis=1)).astype(float)
    P_te = rng.uniform(0.2, 0.8, size=(40, 3))
    j_res = recalibrate_joint_expert_contingency(P_tr, y_tr, P_te)
    assert j_res["probs_te"].shape == (40,) and j_res["train_agg_brier"] <= j_res["train_oih_brier"] + 0.01

    onl = run_adaptive_bayesian_online_expert_grid(P_tr, y_tr)
    assert len(onl["online_probs"]) == 160 and math.isfinite(onl["oos_brier"])

    # Credal intervals & Savage imprecise score
    cr_tight = compute_relative_likelihood_credal_set([0.76, 0.78, 0.77, 0.79], pseudo_n=60.0, alpha_cut=0.50)
    cr_wide = compute_relative_likelihood_credal_set([0.35, 0.75, 0.50, 0.65], pseudo_n=60.0, alpha_cut=0.50)
    assert cr_tight["straddles_even"] is False and cr_wide["straddles_even"] is True
    assert cr_tight["credal_efficiency"] > cr_wide["credal_efficiency"]
    sc_val = score_imprecise_credal_forecast(cr_tight["credal_lower"], cr_tight["credal_upper"], 1.0)
    assert math.isfinite(sc_val)

    # Polytope coherence projection (fix violating [P(>=7)=0.60, P(>=3)=0.50, P(win)=0.45])
    proj = project_beliefs_to_coherent_polytope([0.60, 0.50, 0.45], order_pairs=((0, 1), (1, 2)), mode="binary_kl")
    assert proj["max_constraint_violation_before"] > 0.05
    assert proj["max_constraint_violation_after"] < 1e-5
    assert proj["p_coherent"][0] <= proj["p_coherent"][1] + 1e-6 <= proj["p_coherent"][2] + 2e-6

    # Tailored Bregman, Proper Scoring Family, and Locally-Weighted ACI
    ipw_l = compute_tailored_bregman_scoring_loss([1.0, 0.0], [0.9, 0.1], task="ate_ipw")
    ipw_bad = compute_tailored_bregman_scoring_loss([1.0, 0.0], [0.2, 0.8], task="ate_ipw")
    assert ipw_bad > ipw_l >= 0.0
    psr = evaluate_proper_scoring_rule_family([1.0, 0.0, 1.0], [0.8, 0.2, 0.7])
    assert psr["spherical_loss"] >= 0.0 and psr["beta_family_loss"] >= 0.0

    y_aci = rng.normal(0.0, 10.0, size=300)
    lw = wired_lw_aci(y_aci, np.zeros(300), target_coverage=0.90, gamma=0.03)
    assert 0.82 <= lw["realized_coverage"] <= 0.98 and lw["min_local_coverage"] > 0.0
    assert wired_lw_aci is run_locally_weighted_aci

    # Live wiring in GSEOmegaV3FoundryEngine + Fail-Closed Market Gate
    syn_df = pd.DataFrame(
        {
            **{c: rng.normal(0.0, 1.0, size=140) for c in OMEGA_V3_BASE_12_FEATURES},
            "rd_roster_qb_synergy_raw": rng.normal(0.0, 1.0, size=140),
            "r_eff": rng.uniform(0.10, 0.25, size=140),
            "is_settled": 1,
            "margin": rng.normal(1.5, 13.0, size=140),
        }
    )
    syn_df["home_win"] = (syn_df["margin"] > 0.0).astype(float)
    eng = GSEOmegaV3FoundryEngine().fit_from_spine(syn_df)
    blocked = False
    try:
        eng.predict_matchup_with_credal_and_bregman("KC", "BUF", {"elo_diff": 1.0, "spread_line": -2.5})
    except ValueError:
        blocked = True
    assert blocked is True
    fc = eng.predict_matchup_with_credal_and_bregman("BAL", "CIN", {c: 0.2 for c in OMEGA_V3_BASE_12_FEATURES})
    assert fc["credal_lower"] <= fc["credal_upper"]
    assert fc["coherent_nested_win_3_7"][0] >= fc["coherent_nested_win_3_7"][1] >= fc["coherent_nested_win_3_7"][2]


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_wave_ab_artifacts_all_26_ids_matrix_lancedb_and_hygiene() -> None:
    expected_26 = {
        "2303.17863", "2308.02414", "2611.08445", "2603.17866", "2003.10791", "2002.01193",
        "2601.00748", "2607.01722", "2606.24171", "2609.23668", "2606.03332", "2604.24517",
        "2604.01491", "2607.08744", "2606.31020", "2607.20239", "2111.03153", "2608.28482",
        "2106.00170", "2412.02777", "2505.22332", "2503.16395", "2501.05873", "2409.04889",
        "2508.05891", "2109.07570",
    }
    cat_p = REPO_ROOT / "data" / "engine" / "wave_ab_26_alphaxiv_papers_catalog_2026_11_24.json"
    ev_p = REPO_ROOT / "data" / "eval" / "wave_ab_26_alphaxiv_papers_benchmark_2026_11_24.json"
    sh_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_24_wave_ab_26_alphaxiv_papers.jsonl"
    doc_p = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-24" / "wave_ab_26_alphaxiv_papers_synthesis_and_benchmarks_2026_11_24.md"

    for p in (cat_p, ev_p, sh_p, doc_p):
        assert p.is_file(), f"Missing {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {p}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {p}"

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["paper_count"] == 26
    assert set(cat["arxiv_ids"]) == expected_26

    ev = json.loads(ev_p.read_text(encoding="utf-8"))
    assert ev["lancedb_index_summary"]["doc_count"] > 20260
    ba = ev["benchmark_a_10season_spine"]
    bb = ev["benchmark_b_2026_pbp"]
    bc = ev["benchmark_c_spectral_spatial_sim"]
    assert ba["n_oos_games"] == 2751
    assert ba["live_foundry_credal_gate_check"]["fail_closed_market_blocked"] is True
    assert bb["pbp_2026_play_call_sticky_hmm"]["oos_plays_w6_w10"] > 5000
    assert math.isfinite(bb["pbp_2026_catalytic_7class_ep_2409_04889"]["catalytic_drive_weighted_log_loss"])
    assert bc["fast_resistance_laplacian_n_lt_p_2609_23668"]["n_weeks"] < bc["fast_resistance_laplacian_n_lt_p_2609_23668"]["n_teams"]

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk
    eq_ids = {e.get("id") for e in mat.get("equations", [])}
    assert {f"EQ-WAB-{i:03d}" for i in range(1, 11)}.issubset(eq_ids)

    hits = query_mind_hybrid("Relative-Likelihood Credal Set Catalytic Prior Sticky HMM", top_k=3)
    assert len(hits) == 3
