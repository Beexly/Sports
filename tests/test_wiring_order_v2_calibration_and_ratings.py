"""Unit & regression suite for Delivery 20-22 Wiring Order V2 Calibration, Gates,
Exact Score Uniformization, QB Perturbation Audit, and Ratings Baselines.

Pure 7-bit ASCII. Relative Path(__file__) roots only.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from intelligence.calibration.wiring_order_v2_learned_weights_and_gates import (
    DIEBOLD_PIT_CALIBRATION_ARTIFACT_PATH,
    LEARNED_WEIGHTS_ARTIFACT_PATH,
    QB_AND_RATINGS_ARTIFACT_PATH,
    benjamini_hochberg_fdr,
    build_vakyr_template_calibration_package,
    christoffersen_lr_hit_tests,
    compute_bca_max_eigenvalue_band,
    compute_bootstrap_632_plus_and_cov_penalty,
    compute_colley_ratings,
    compute_infinitesimal_jackknife_accuracy_engine,
    compute_massey_ratings,
    compute_pit_diagnostics,
    compute_posterior_correlation_interval_casi_ch3,
    compute_randomized_discrete_pit,
    compute_ranked_probability_score,
    compute_rejection_counts_raw_holm_bh,
    compute_walsh_joshi_classwise_ece_and_occupancy,
    evaluate_bogey_gate,
    evaluate_casi_ephemeral_predictor_split_trap,
    evaluate_classifier_regime_grid,
    evaluate_evaluation_constitution_gate,
    evaluate_liu_5part_promotion_gate,
    evaluate_michels_null_pipeline,
    evaluate_murphy_neg_00332_fixture,
    evaluate_ridge_trace_sign_flip_guard,
    evaluate_ville_eprocess_gate,
    evaluate_walsh_joshi_two_branch_promotion_gate,
    fit_calibration_intercept_and_slope,
    fit_casi_ch21_g_modeling_spike_slab,
    fit_casi_empirical_null_locfdr,
    fit_kitagawa_surprising_score_ssm,
    fit_kvam_sokol_l1_lp_vs_l2_ls_ratings,
    fit_shared_offense_defense_possession_ssm,
    fit_walk_forward_cv_1se,
    holm_step_down,
    james_stein_limited_translation_js1,
    local_linear_tricube_boundary_smoother,
    murphy_brier_decomposition_with_bin_residual,
    natural_cubic_spline_basis_df4,
    ols_exact_loocv_and_leverage_quarantine,
    predict_2026_weekly_walk_forward_oof,
    recalibrate_pit_monotone_spline,
    screen_degenerate_or_unverifiable_spec,
    screen_walsh_joshi_ks_covariate_shift_1pct,
    select_local_time_recency_span_u_curve,
    smoothing_spline_loocv_1d,
    split_conformal_prediction_band,
    tweedie_empirical_bayes_shrinkage,
    verify_esl_7102_in_fold_invariant,
    winsorized_mean_with_bootstrap_se,
)
from intelligence.kernels.baker_mchale_exact_score_and_qb_perturbation import (
    apply_play_level_qb_perturbation,
    compute_kl_sim_vs_analytic_nats,
    compute_kl_vs_market_nats,
    compute_sanov_exponent_nats,
    encode_compact_binary_state,
    evaluate_min_phi_2004_lead_path_fixture,
    evaluate_romo_2009_regression_fixture,
    score_qb_burke_corrected,
    score_qb_gse_composite,
    score_qb_traditional,
    score_qb_wages_of_wins,
    simulate_baker_mchale_monte_carlo_grid,
    solve_baker_mchale_uniformization,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_rule1_walk_forward_cv_1se_esl_7102_and_exact_loocv() -> None:
    rng = np.random.default_rng(101)
    n, p = 120, 6
    X = rng.normal(size=(n, p))
    logits = 0.8 * X[:, 0] - 0.6 * X[:, 1] + 0.35 * X[:, 2]
    y = (rng.random(n) < (1.0 / (1.0 + np.exp(-logits)))).astype(np.float64)

    with pytest.raises(ValueError, match="k_folds"):
        fit_walk_forward_cv_1se(X, y, k_folds=3)

    res_10 = fit_walk_forward_cv_1se(X, y, k_folds=10, penalty="l2")
    res_5_l1 = fit_walk_forward_cv_1se(X, y, k_folds=5, penalty="l1")

    assert res_10["cv_folds"] == 10
    assert res_5_l1["cv_folds"] == 5
    assert res_10["lambda_1se"] >= res_10["lambda_min"]
    assert res_10["cv_algorithm_error"] <= res_10["cv_min_error"] + res_10["cv_min_se"] + 1e-6
    assert res_10["weights_by_feature"]["x_0"]["direction"] == "supports"
    assert res_10["weights_by_feature"]["x_1"]["direction"] == "contradicts"

    # ESL Sec. 7.10.2 planted-leak self-test
    esl = verify_esl_7102_in_fold_invariant(seed=7102)
    assert esl["planted_pre_screen_leaked_cv_error"] < 0.30
    assert esl["in_fold_wrapped_honest_cv_error"] >= 0.40
    assert esl["planted_leak_caught_and_blocked"] is True

    # ISLR Eq. 5.2 exact single-fit LOOCV == explicit N-refit LOOCV + leverage quarantine
    X_ols = rng.normal(size=(45, 3))
    X_ols[0] = np.array([9.5, -8.0, 7.5])  # planted high-leverage point h_0 > 3*(p+1)/n
    y_ols = 2.0 + 1.5 * X_ols[:, 0] - 0.9 * X_ols[:, 1] + rng.normal(scale=0.5, size=45)
    loocv_res = ols_exact_loocv_and_leverage_quarantine(X_ols, y_ols, ridge_eps=0.0)

    explicit_sq_errs = []
    Xd = np.column_stack([np.ones(45), X_ols])
    for i in range(45):
        m = np.arange(45) != i
        beta_i = np.linalg.lstsq(Xd[m], y_ols[m], rcond=None)[0]
        explicit_sq_errs.append(float((y_ols[i] - Xd[i] @ beta_i) ** 2))
    explicit_loocv = float(np.mean(explicit_sq_errs))

    assert abs(loocv_res["loocv_exact_mse"] - explicit_loocv) < 1e-5
    assert loocv_res["leverage_quarantined_count"] >= 1
    assert "row_0" in loocv_res["leverage_quarantined_ids"]


def test_rule2_fdr_locfdr_bf36_gmodel_liu5part_ville_js1_tweedie_and_bogey() -> None:
    p_vals = [0.0004, 0.004, 0.018, 0.042, 0.22, 0.55, 0.81, 0.93]
    holm = holm_step_down(p_vals, alpha=0.05)
    bh = benjamini_hochberg_fdr(p_vals, q=0.05)
    counts = compute_rejection_counts_raw_holm_bh(p_vals, alpha=0.05, q=0.05)
    assert counts["raw"] >= counts["bh"] >= counts["holm"] >= 1
    assert holm["rejected_count"] == counts["holm"]
    assert bh["rejected_count"] == counts["bh"]

    # CASI Ch. 15 locfdr + BF >= 36 + CASI Ch. 21 g-modeling
    rng = np.random.default_rng(1521)
    z_mix = np.concatenate([rng.normal(0.05, 1.08, size=180), np.array([3.6, -3.8, 4.1, -3.5, 3.4])])
    loc = fit_casi_empirical_null_locfdr(z_mix, fdr_threshold=0.20)
    assert 0.65 <= loc["sigma_0"] <= 2.50
    assert loc["bayes_factor_ge_36_verified"] is True
    assert loc["implied_bayes_factor_at_threshold_pi0_ge_090"] >= 36.0

    gmod = fit_casi_ch21_g_modeling_spike_slab(z_mix)
    assert 0.30 < gmod["pi_0_gmodel"] < 0.999
    assert gmod["pi_0_gmodel_se"] > 0.0

    # JS1 limited translation + Tweedie shrinkage
    raw_est = [-2.5, -0.4, -0.1, 0.0, 0.2, 0.5, 2.8]
    js1 = james_stein_limited_translation_js1(raw_est, sigma_vec=0.6, cap_se_mult=1.0)
    for r_v, s_v in zip(raw_est, js1["shrunk_js1"]):
        assert abs(s_v - r_v) <= 0.6 + 1e-6
    tw = tweedie_empirical_bayes_shrinkage(z_mix)
    assert abs(tw["max_z_tweedie_corrected"]) < abs(tw["max_z_raw"])

    # Liu 5-part causal gate: strong signal promotes, severe overlap collinearity fails
    n_c = 150
    X_ctrl = rng.normal(size=(n_c, 3))
    teams = [f"TM_{i % 15}" for i in range(n_c)]
    d_good = 0.3 * X_ctrl[:, 0] + rng.normal(scale=1.0, size=n_c)
    y_good = 0.95 * d_good + 0.4 * X_ctrl[:, 1] + rng.normal(scale=0.6, size=n_c)
    liu_ok = evaluate_liu_5part_promotion_gate(X_ctrl, d_good, y_good, teams, q_bh_value=0.002)
    assert liu_ok["liu_5part_promoted"] is True
    assert liu_ok["overlap_pass"] is True

    d_collinear = 2.0 * X_ctrl[:, 0] - 1.5 * X_ctrl[:, 1] + rng.normal(scale=0.05, size=n_c)
    liu_bad_overlap = evaluate_liu_5part_promotion_gate(X_ctrl, d_collinear, y_good, teams, q_bh_value=0.002)
    assert liu_bad_overlap["overlap_pass"] is False
    assert liu_bad_overlap["liu_5part_promoted"] is False

    # Ville test martingale e-process
    ville_null = evaluate_ville_eprocess_gate(rng.normal(0.0, 0.2, size=50))
    ville_alt = evaluate_ville_eprocess_gate(np.full(40, 0.45))
    assert ville_null["anytime_valid_promoted_or_alarm"] is False
    assert ville_alt["running_max_martingale"] >= 20.0
    assert ville_alt["anytime_valid_promoted_or_alarm"] is True

    # Item O Bogey Gate + Squeeze Overclaim #3 tennis rarity context guard
    pairs = [
        {"pair_id": "DUAL_BOGEY", "n_games": 18, "wins_actual": 2, "win_prob_source1_elo": 0.72, "win_prob_source2_rating": 0.70},
        {"pair_id": "SINGLE_SOURCE_SUSPECT", "n_games": 18, "wins_actual": 2, "win_prob_source1_elo": 0.72, "win_prob_source2_rating": 0.35},
    ] + [
        {"pair_id": f"NORMAL_{k}", "n_games": 10, "wins_actual": 6, "win_prob_source1_elo": 0.60, "win_prob_source2_rating": 0.58}
        for k in range(18)
    ]
    bogey = evaluate_bogey_gate(pairs)
    assert bogey["pair_denominator"] == 20
    assert bogey["bogey_gate_pass"] is True
    assert "DUAL_BOGEY" in bogey["dual_source_intersection_promoted"]
    assert "SINGLE_SOURCE_SUSPECT" in bogey["source_only_suspect_quarantined"]
    assert bogey["tennis_rarity_context_only"]["imported_as_nfl_nba_numeric_prior"] is False


def test_rule3_diebold_pit_christoffersen_recal_conformal_murphy_and_rps() -> None:
    rng = np.random.default_rng(1103)
    u_unif = rng.random(250)
    pit_d = compute_pit_diagnostics(u_unif, n_bins=10, max_lag=5)
    assert len(pit_d["pit_histogram"]) == 10
    assert "count" in pit_d["pit_histogram"][0] and "ci_95" in pit_d["pit_histogram"][0]
    assert set(pit_d["pit_correlogram"].keys()) == {
        "power_1_mean",
        "power_2_variance",
        "power_3_skewness",
        "power_4_kurtosis",
    }

    disc_u = np.asarray(compute_randomized_discrete_pit([0.2, 0.5, 0.8], [0.15, 0.25, 0.10], seed=42))
    assert np.all((disc_u >= 0.0) & (disc_u <= 1.0))

    # Christoffersen LR_cc == LR_uc + LR_ind and catches clustered streaks
    clustered_hits = [1] * 85 + [0] * 15
    ch = christoffersen_lr_hit_tests(clustered_hits, nominal_coverage=0.90)
    assert abs(ch["lr_cc"] - (ch["lr_uc"] + ch["lr_ind"])) < 1e-5
    assert ch["p_ind"] < 0.01
    assert ch["conditional_coverage_pass"] is False

    # Monotone PCHIP PIT recalibration strictly non-decreasing
    overdisp_train = 0.5 + 0.25 * (rng.random(400) - 0.5)
    overdisp_eval = 0.5 + 0.25 * (rng.random(200) - 0.5)
    recal = recalibrate_pit_monotone_spline(overdisp_train, overdisp_eval)
    diffs = np.diff(recal["cdf_map_at_knots"])
    assert np.all(diffs >= -1e-12)
    post_diag = compute_pit_diagnostics(recal["recalibrated_cdf"], n_bins=10)
    assert post_diag["bins_outside_95_ci"] <= compute_pit_diagnostics(overdisp_eval, n_bins=10)["bins_outside_95_ci"]

    # Split conformal exact index k* = ceil((n_cal + 1)*(1 - alpha))
    cal_y = rng.normal(size=99)
    conf = split_conformal_prediction_band(np.zeros(99), cal_y, np.zeros(20), alpha=0.10)
    assert conf["k_star_index"] == math.ceil((99 + 1) * 0.90)

    # Calibration intercept/slope + Murphy -0.0332 fixture + Bunker RPS
    cal_is = fit_calibration_intercept_and_slope([0.25, 0.40, 0.60, 0.75], [0, 0, 1, 1])
    assert "calibration_intercept" in cal_is and "calibration_slope" in cal_is

    m_fix = evaluate_murphy_neg_00332_fixture()
    assert abs(m_fix["brier_score"] - 0.2106) < 1e-6
    assert abs(m_fix["rel_minus_res_plus_unc"] - 0.2438) < 1e-6
    assert abs(m_fix["bin_residual"] - (-0.0332)) < 1e-6

    rps = compute_ranked_probability_score([[0.7, 0.2, 0.1], [0.1, 0.2, 0.7]], [0, 2])
    assert rps["rps_mean"] < 0.08
    assert rps["bunker_2025_expanding_window_odds_benchmark"]["atp_rps_benchmark"] == 0.1925
    assert rps["bunker_2025_expanding_window_odds_benchmark"]["bunker_calibration_absent_flag"] is True


def test_rule4_and_item_d_michels_null_pipeline_and_momentum_ssms() -> None:
    rng = np.random.default_rng(804)
    series = rng.normal(0.0, 10.0, size=64)

    with pytest.raises(ValueError, match="100"):
        evaluate_michels_null_pipeline(series, n_white_noise=50, n_shuffled=100)

    sandri_trap = evaluate_michels_null_pipeline(series, smoothing_window_k=5, n_white_noise=100, n_shuffled=100)
    assert sandri_trap["quarantined"] is True
    assert "DEFECT_SMOOTHING_BEFORE_HMM_K_GT_1" in sandri_trap["quarantine_reasons"]
    assert sandri_trap["baker_mchale_prior_gamma1"] == -0.0163

    unsmoothed_noise = evaluate_michels_null_pipeline(series, smoothing_window_k=1, n_white_noise=100, n_shuffled=100)
    assert unsmoothed_noise["quarantined"] is True

    kit = fit_kitagawa_surprising_score_ssm(series, surprise_classes=[3 if i % 8 == 0 else 0 for i in range(64)])
    assert kit["kitagawa_grid_nodes_m"] == 100
    assert kit["surprise_gradient_anchors"]["surprising_lt_025"] == 0.536

    # Shared offense-defense state s_t in {+1, -1} with period resets
    outcomes = [1, 1, 0, 0, 1, 1, 0, 0] * 10
    poss_signs = [1, 1, -1, -1, 1, 1, -1, -1] * 10
    periods = ([1] * 20) + ([2] * 20) + ([3] * 20) + ([4] * 20)
    shared = fit_shared_offense_defense_possession_ssm(outcomes, poss_signs, periods)
    assert shared["period_boundary_resets_enforced"] is True
    assert shared["period_resets_count"] == 4
    assert shared["shared_beats_separate_offense_only"] is True


def test_item_l_wei_2024_negative_example_and_evaluation_constitution() -> None:
    # Dedicated Delivery 21-22 test: Wei (2024)-style spec (undefined target + unexcluded post-match leakage columns)
    wei_2024_spec = {
        "paper_id": "Wei_2024_negative_example",
        "target_name": None,
        "feature_names": ["pregame_elo", "final_score", "post_match_box_margin", "winner_label"],
        "post_match_fields_explicitly_excluded": False,
    }
    wei_screen = screen_degenerate_or_unverifiable_spec(wei_2024_spec)
    assert wei_screen["degenerate_flag"] is True
    assert wei_screen["excluded_from_rankings"] is True
    assert "DEGENERATE_OR_UNVERIFIABLE" in wei_screen["status"]
    assert "SCREENED_OUT_NEGATIVE_EXAMPLE" in wei_screen["status"]
    assert "UNDEFINED_PREDICTION_TARGET" in wei_screen["reasons"]
    assert any("UNEXCLUDED_POST_MATCH_LEAKAGE_FIELDS" in r for r in wei_screen["reasons"])

    # Beal, Brandon, Filipe, Martin, Gu checks
    assert screen_degenerate_or_unverifiable_spec({"target_name": "win", "macro_recall": 0.5, "macro_recall_sd": 0.0})["degenerate_flag"] is True
    assert screen_degenerate_or_unverifiable_spec({"target_name": "margin", "rmse": 14.5, "outcome_sd": 13.2})["degenerate_flag"] is True
    assert screen_degenerate_or_unverifiable_spec({"target_name": "win", "confusion_matrix": [[40, 20], [20, 20]], "quoted_accuracy": 0.78})["degenerate_flag"] is True
    assert screen_degenerate_or_unverifiable_spec({"target_name": "salary", "glm_family": "negative_binomial", "outcome_type": "continuous_dollars"})["degenerate_flag"] is True
    assert screen_degenerate_or_unverifiable_spec({"target_name": "win", "sample_n": 180, "seasons_span": 5, "expected_min_matches_per_season": 256})["degenerate_flag"] is True

    # CASI Ch. 12.4 separated-split ephemeral-predictor validation trap (~15% random vs ~27%+ separated)
    ephem = evaluate_casi_ephemeral_predictor_split_trap(seed=1204)
    assert ephem["time_separated_last60_test_error"] > ephem["random_interleaved_test_error"] + 0.08
    assert ephem["random_split_banned_for_regime_signals"] is True

    # Solieman (2006) accuracy-vs-payoff separation + .632+ + Scheffe 2.19x vs BYq
    probs = [0.62, 0.58, 0.56, 0.61, 0.57, 0.42, 0.39, 0.64, 0.59, 0.55] * 6
    outcomes = [1, 1, 0, 1, 0, 0, 1, 1, 0, 1] * 6
    seasons = ([2025] * 30) + ([2026] * 30)
    short_fav_prices = [1.45] * 60  # high hit rate (60%) yet negative ROI at short odds!
    ec = evaluate_evaluation_constitution_gate(probs, outcomes, seasons, prices_decimal=short_fav_prices)
    assert ec["degenerate_flag"] is False
    assert ec["accuracy_vs_payoff_separation"]["classification_accuracy"] >= 0.58
    assert ec["accuracy_vs_payoff_separation"]["realized_roi_all_games"] < 0.0
    assert ec["accuracy_vs_payoff_separation"]["high_accuracy_negative_roi_warning"] is True
    assert ec["comparison_catalog"]["scheffe_all_contrasts_width_factor"] == 2.19


def test_items_m_p_t_u_aa_ij_colley_massey_kvam_sokol_gam_classifiers_and_winsorized() -> None:
    # CASI Ch. 3 n=22, r=0.498 -> [0.093, 0.750]
    corr_ci = compute_posterior_correlation_interval_casi_ch3(r_hat=0.498, n_obs=22)
    lo_c, hi_c = corr_ci["credible_interval_95"]
    assert abs(lo_c - 0.093) < 0.01
    assert abs(hi_c - 0.750) < 0.01

    rng = np.random.default_rng(2026)
    X_eig = rng.normal(size=(50, 5))
    bca = compute_bca_max_eigenvalue_band(X_eig, B=8000)
    assert bca["B_replications"] == 8000
    assert bca["bca_eigenvalue_band"][0] < bca["bca_eigenvalue_band"][1]

    ij = compute_infinitesimal_jackknife_accuracy_engine(
        game_ids=[f"G_{i}" for i in range(50)],
        probs=np.clip(0.5 + 0.15 * rng.normal(size=50), 0.1, 0.9),
        outcomes=rng.integers(0, 2, size=50),
        prop_feature_matrix=X_eig,
        B=250,
    )
    assert ij["ij_se"]["bagged_brier_ij_se"] > 0.0
    assert len(ij["influence_top3_games"]["games"]) == 3
    assert ij["se_relative_error"] > 0.0

    # Colley exact mean 0.5 & 1-game 0.625 / 0.375; Massey zero-sum
    col_1 = compute_colley_ratings([("KC", "BUF", 27.0, 24.0)])
    assert abs(col_1["KC"] - 0.625) < 1e-9 and abs(col_1["BUF"] - 0.375) < 1e-9
    mas_1 = compute_massey_ratings([("KC", "BUF", 27.0, 20.0), ("BUF", "BAL", 24.0, 21.0), ("BAL", "KC", 17.0, 20.0)])
    assert abs(sum(mas_1.values())) < 1e-6

    # GAM natural cubic spline df=4 + LOOCV smoothing spline + local-linear boundary + Winsorized mean
    x_grid = np.linspace(0.0, 10.0, 60)
    B_ns, knots = natural_cubic_spline_basis_df4(x_grid)
    assert B_ns.shape == (60, 4) and len(knots) == 5
    sm = smoothing_spline_loocv_1d(x_grid, np.sin(x_grid) + 0.1 * rng.normal(size=60))
    assert sm["effective_df"] > 1.5
    ll_sm = local_linear_tricube_boundary_smoother(x_grid, 2.0 * x_grid, np.array([0.0, 10.0]))
    assert abs(ll_sm[0] - 0.0) < 1e-4 and abs(ll_sm[1] - 20.0) < 1e-4

    # 6-scenario classifier grid + 25% Winsorized mean under outlier contamination
    X_cls = rng.normal(size=(160, 4))
    y_cls = (X_cls[:, 0] - 0.7 * X_cls[:, 1] + rng.normal(scale=0.8, size=160) > 0.0).astype(float)
    cls_res = evaluate_classifier_regime_grid(X_cls, y_cls, cost_fp_over_fn=2.0)
    assert len(cls_res["scenario_grid_result"]) == 6
    assert abs(cls_res["threshold_cost_ratio"]["selected_threshold_tau"] - (2.0 / 3.0)) < 0.02
    assert cls_res["threshold_cost_ratio"]["silent_050_prohibited"] is True

    contaminated = np.concatenate([rng.normal(1.0, 0.5, size=38), np.array([45.0, -38.0])])
    win_res = winsorized_mean_with_bootstrap_se(contaminated, trim_prop=0.25)
    assert abs(win_res["winsorized_25pct_mean"] - 1.0) < abs(win_res["raw_mean"] - 1.0)


def test_items_a_ab_c_q_baker_mchale_uniformization_romo_2009_and_yardstick_arms() -> None:
    # Time-invariance sub-game derivative ban without clock_profile
    with pytest.raises(ValueError, match="BAKER_MCHALE_TIME_INVARIANCE_BAN"):
        solve_baker_mchale_uniformization(period="1Q")
    with pytest.raises(ValueError, match="BAKER_MCHALE_TIME_INVARIANCE_BAN"):
        solve_baker_mchale_uniformization(period="1H")

    q1_with_prof = solve_baker_mchale_uniformization(period="1Q", clock_profile=[0.21, 0.29, 0.22, 0.28])
    assert q1_with_prof["period"] == "1Q"

    # Full-game exact uniformization S = G + nu*I >= 0, P(0,0) = exp(-a), and Eq. 5 across all 5 score types
    sol = solve_baker_mchale_uniformization(home_linpred=0.05, away_linpred=-0.03, max_points=72)
    assert sol["s_matrix_min_entry"] >= 0.0
    assert abs(float(np.sum(sol["score_grid"])) - 1.0) < 1e-12
    assert sol["p00_abs_error"] < 1e-11
    for sname, chk in sol["eq5_single_score_checks"].items():
        assert chk["abs_error"] < 1e-10, f"Eq. 5 mismatch for {sname}: {chk}"

    # Monte Carlo cross-check KL -> 0 + KL vs market + Sanov exponent
    mc_grid = simulate_baker_mchale_monte_carlo_grid(home_linpred=0.05, away_linpred=-0.03, n_sims=12000, max_points=72)
    kl_mc = compute_kl_sim_vs_analytic_nats(mc_grid, sol["score_grid"])
    assert kl_mc["kl_sim_vs_analytic_nats"] < 0.15
    assert kl_mc["disagreement_flag"] is False
    assert compute_kl_vs_market_nats(0.55, 0.55) < 1e-12
    sanov = compute_sanov_exponent_nats(0.62, 0.50, sample_n=100)
    assert sanov["sanov_exponent_nats"] > 0.02

    # Goldner compact 9-bit binary encoding ("110" -> 6) & MIN-PHI 2004 lead-path fixture (18 vs 13)
    b_enc = encode_compact_binary_state(down=2, ydstogo_bucket=3, yardline_zone=6, occupancy_bits_3="110")
    assert b_enc["occupancy_decimal"] == 6
    min_phi = evaluate_min_phi_2004_lead_path_fixture()
    assert min_phi["peak_deficit"] == 18
    assert min_phi["period_table_apparent_peak_deficit"] == 13
    assert min_phi["hidden_deficit_missed_by_quarter_table"] == 5

    # 2009 Tony Romo Table 5 regression check + negative-INT Burke sign verification
    romo = evaluate_romo_2009_regression_fixture()
    assert romo["traditional_base"] == 96.08
    assert romo["traditional_int_plus3"] == 93.80
    assert romo["wages_of_wins_delta"] == -90.0
    assert romo["burke_negative_int_verified"] is True
    assert romo["burke_corrected_int_plus3"] < romo["burke_corrected_base"]

    # Play-level SK+5 leaves Traditional yardage/attempts untouched (zero sensitivity defect)
    sample_qb = {"att": 400.0, "comp": 260.0, "gross_yds": 3100.0, "skyd": 150.0, "net_yds": 2950.0, "trad_yds": 2950.0, "td": 22.0, "ints": 8.0, "sk": 25.0}
    pert_sk5, _ = apply_play_level_qb_perturbation(sample_qb, "SK+5")
    assert score_qb_traditional(sample_qb["att"], sample_qb["comp"], sample_qb["trad_yds"], sample_qb["td"], sample_qb["ints"]) == score_qb_traditional(
        pert_sk5["att"], pert_sk5["comp"], pert_sk5["trad_yds"], pert_sk5["td"], pert_sk5["ints"]
    )
    assert score_qb_gse_composite(pert_sk5["att"], pert_sk5["comp"], pert_sk5["net_yds"], pert_sk5["td"], pert_sk5["ints"], pert_sk5["sk"]) < score_qb_gse_composite(
        sample_qb["att"], sample_qb["comp"], sample_qb["net_yds"], sample_qb["td"], sample_qb["ints"], sample_qb["sk"]
    )


def test_emitted_calibration_artifacts_schema_invariants_and_pure_ascii() -> None:
    for path in (LEARNED_WEIGHTS_ARTIFACT_PATH, DIEBOLD_PIT_CALIBRATION_ARTIFACT_PATH, QB_AND_RATINGS_ARTIFACT_PATH):
        assert path.exists(), f"Missing artifact: {path}"
        raw_txt = path.read_text(encoding="utf-8")
        assert all(ord(ch) < 128 for ch in raw_txt), f"Non-ASCII found in {path.name}"
        assert "antigravity" not in raw_txt, f"Hardcoded workspace path in {path.name}"

    lw = json.loads(LEARNED_WEIGHTS_ARTIFACT_PATH.read_text(encoding="utf-8"))
    dp = json.loads(DIEBOLD_PIT_CALIBRATION_ARTIFACT_PATH.read_text(encoding="utf-8"))
    qb = json.loads(QB_AND_RATINGS_ARTIFACT_PATH.read_text(encoding="utf-8"))

    # Artifact 1 checks
    assert lw["refit_cadence"] == "weekly_tuesday_13utc_post_settlement"
    assert lw["training_window"]["max_2026_week_included"] == 11
    assert lw["training_window"]["zero_week_12_peek_verified"] is True
    assert lw["expanding_window_causal_cv"] is True
    assert lw["cv_folds"] in (5, 10)
    assert lw["lambda_1se"] >= lw["lambda_min"]
    assert len(lw["signals_learned_weights"]) == 30

    # Verify 100% of active signals.py keys exist in both signals_learned_weights and signal_lr_lookup
    required_signals_py_keys = (
        "air_density_kg_m3",
        "wind_kmh",
        "dline_starters_out",
        "key_starters_out",
        "consecutive_dnp_days",
        "full_practice_return",
        "ngs_ryoe_positive",
        "ngs_ryoe_negative",
        "ngs_stacked_box_pct",
        "ngs_time_to_throw_high",
        "ngs_separation_elite",
        "ngs_cushion_tight",
        "presser_sentiment",
        "coach_speak_delta",
        "game_context_flag",
        "coach_emotional_deflection",
        "book_spread_dispersion",
        "sharp_retail_shade",
        "scouting_peak_burst_speed",
        "scouting_cod_efficiency",
    )
    for sk in required_signals_py_keys:
        assert sk in lw["signals_learned_weights"], f"Missing active signals.py key {sk}"
        assert sk in lw["signal_lr_lookup"], f"Missing {sk} in signal_lr_lookup"
        assert lw["signal_lr_lookup"][sk] > 1.0

    # Verify dfs_metric_overlays_learned_weights exists with all 6 metrics + position slices + strict week causality
    dfs_ov = lw["dfs_metric_overlays_learned_weights"]
    assert dfs_ov["expanding_window_causal_cv"] is True
    assert dfs_ov["n_player_weeks"] > 1000
    for dm in ("target_share", "snap_share", "rz_share", "opponent_positional_epa_allowed", "dome", "wind"):
        assert dm in dfs_ov["weights_by_metric"]
        assert dm in dfs_ov["flat_dk_pts_per_unit"]
    for pos_k in ("QB", "RB", "WR", "TE"):
        assert pos_k in dfs_ov["position_specific_weights"]
    for fb in dfs_ov["fold_week_bounds"]:
        assert fb["max_train_week"] < fb["min_val_week"]

    # Verify max(train_timestamps) < min(val_timestamps) on every emitted CV fold and every emitted 2026 OOF game!
    assert len(lw["fold_timestamp_bounds"]) == lw["cv_folds"] - 1
    for fb in lw["fold_timestamp_bounds"]:
        assert fb["max_train_timestamp"] < fb["min_val_timestamp"]
    oof_b = lw["oof_2026_weekly_walk_forward_bounds"]
    assert oof_b["all_games_strict_causal_verified"] is True
    assert len(oof_b["per_game_bounds"]) == lw["training_window"]["games_2026_w2_w11_n"]
    for wb in oof_b["per_week_bounds"]:
        assert wb["max_train_timestamp"] < wb["min_val_timestamp"]
    for gb in oof_b["per_game_bounds"]:
        assert gb["max_train_timestamp"] < gb["game_timestamp"]

    assert lw["layers_26_learned_weights"]["L26_market_price_check_last"]["normalized_share"] <= 0.08
    assert len(lw["workflow_5_tracks_learned_weights"]) == 5
    for req_k in (
        "cv_algorithm_error",
        "leverage_quarantined_count",
        "dfs_metric_overlays_learned_weights",
        "rejection_counts_raw_holm_bh",
        "pi_0_gmodel",
        "bogey_gate_pass",
        "pair_denominator",
        "window_vs_regime_duration_ratio",
        "protocol_tag",
        "baseline_majority",
        "coverage_rate",
        "degenerate_flag",
        "error_decomposition",
        "comparison_catalog",
        "interval_vs_price",
        "ij_se",
        "influence_top3_games",
        "se_relative_error",
        "bca_eigenvalue_band",
        "component_plot_ref",
        "effective_df",
        "shape_se_ratio",
        "dual_model_divergence",
        "scenario_grid_result",
        "threshold_cost_ratio",
        "oob_test_gap",
        "class_conditional_errors",
        "prior_season_weight",
        "prior_n0",
        "cross_league_gate_result",
    ):
        assert req_k in lw, f"Missing required key {req_k} in learned_weights artifact"

    # Artifact 2 checks
    assert dp["refit_cadence"] == "per_cycle_walk_forward"
    assert abs(dp["murphy_neg_00332_regression_fixture"]["bin_residual"] - (-0.0332)) < 1e-6
    assert "indoor_dome" in dp["slice_calibration"] and "outdoor" in dp["slice_calibration"]
    for req_k in (
        "pit_histogram",
        "pit_correlogram",
        "hit_test",
        "conformal_band",
        "calibration_intercept",
        "calibration_slope",
        "bin_residual",
    ):
        assert req_k in dp, f"Missing required key {req_k} in diebold_pit artifact"

    # Artifact 3 checks (Squeeze Overclaim #1 + Squeeze-2 chi-square + 1999 Big Ten + Pure 2026 Empirical Yardsticks)
    bm = qb["baker_mchale_exact_score_engine"]
    assert bm["paper_2001_2008_reference_priors"]["model1_mad_benchmark"] == 7.9913
    assert bm["paper_2001_2008_reference_priors"]["model1_is_sole_admissible_margin_bar"] is True
    assert bm["paper_2001_2008_reference_priors"]["model2_market_informed_margin_comparison_circular_flag"] is True
    sq2 = bm["paper_chi_square_squeeze2_correction"]
    assert sq2["home_chi2_stat"] == 34.65 and sq2["home_df"] == 24
    assert abs(sq2["home_p_value"] - 0.0738) < 1e-3
    assert sq2["home_rejects_at_10pct_contrary_to_paper_prose"] is True

    b10 = qb["ratings_publication_format"]["kvam_sokol_1999_big_ten_fixture"]
    assert b10["wisconsin_l1"] == 17.2
    assert b10["wisconsin_l2_published"] == 19.6
    assert b10["table4_canonical_l1_achieves_global_min"] is True
    assert qb["baseline_beaten"]["Colley"] is True
    assert qb["baseline_beaten"]["Massey"] is True

    ys = qb["yardstick_arms_passed"]
    for sys_name, sys_info in ys.items():
        # Verify zero 2009 constant overrides: ratios equal exact 2026 empirical rank shifts!
        exp_sk_ratio = round(sys_info["sk5_2026_rank_moves"] / max(1.0, sys_info["att5_2026_rank_moves"]), 4)
        exp_td_ratio = round(sys_info["td5_2026_rank_moves"] / max(1.0, sys_info["comp1pct_2026_rank_moves"]), 4)
        assert sys_info["sk_vs_att_ratio"] == exp_sk_ratio, f"2009 override leak on {sys_name} sk_vs_att_ratio"
        assert sys_info["td5_vs_comp1pct_ratio"] == exp_td_ratio, f"2009 override leak on {sys_name} td5_vs_comp1pct_ratio"
        assert sys_info["arm_3_sack_strictly_below_td"] is bool(
            sys_info["arm_1_sack_vs_attempt_parity"]
            and (0.0 < sys_info["sk5_2026_rank_moves"] < sys_info["td5_2026_rank_moves"])
        )

    assert ys["Traditional"]["arm_1_sack_vs_attempt_parity"] is False
    assert ys["Traditional"]["arm_2_td5_vs_comp1pct_balance"] is False
    assert ys["Burke"]["arm_3_sack_strictly_below_td"] is False
    assert ys["Wages_of_Wins"]["all_3_arms_passed"] is True
    assert ys["GSE_Composite_QB"]["all_3_arms_passed"] is True
    assert "paper_2009_table_verification" in qb
    assert qb["paper_2009_table_verification"]["Burke"]["arm_3_sack_strictly_below_td"] is False


def test_strict_causal_expanding_cv_and_2026_weekly_oof_no_future_leakage() -> None:
    rng = np.random.default_rng(20261129)
    # Build synthetic multi-season + 2026 W1-W11 dataset with deliberately scrambled input order
    seasons = np.array(([2024] * 60) + ([2025] * 60) + ([2026] * 50), dtype=np.int64)
    weeks = np.concatenate([
        np.repeat(np.arange(1, 11), 6),
        np.repeat(np.arange(1, 11), 6),
        np.repeat(np.arange(2, 12), 5),
    ])
    timestamps = seasons * 10000.0 + weeks * 100.0 + np.arange(seasons.size) * 1e-3
    X = rng.normal(size=(seasons.size, 4))
    y = (rng.random(seasons.size) < (1.0 / (1.0 + np.exp(-(0.7 * X[:, 0] - 0.5 * X[:, 1]))))).astype(np.float64)

    perm = rng.permutation(seasons.size)
    cv_scram = fit_walk_forward_cv_1se(X[perm], y[perm], k_folds=10, timestamps=timestamps[perm])
    assert cv_scram["expanding_window_causal_cv"] is True
    assert len(cv_scram["fold_timestamp_bounds"]) == 9
    for fb in cv_scram["fold_timestamp_bounds"]:
        assert fb["max_train_timestamp"] < fb["min_val_timestamp"]

    # Verify weekly 2026 OOF strictly obeys max(train_timestamps) < min(val_timestamps) AND zero future-to-past sensitivity
    oof_orig = predict_2026_weekly_walk_forward_oof(X, y, seasons, weeks, timestamps, lam=5.0)
    assert oof_orig["all_games_strict_causal_verified"] is True
    for wb in oof_orig["per_week_bounds"]:
        assert wb["max_train_timestamp"] < wb["min_val_timestamp"]
    for gb in oof_orig["per_game_bounds"]:
        assert gb["max_train_timestamp"] < gb["game_timestamp"]

    # Invert all future Week 11 outcomes and corrupt Week 11 features massively -> Weeks 2..10 OOF must be bit-identical!
    X_corrupt = X.copy()
    y_corrupt = y.copy()
    w11_m = (seasons == 2026) & (weeks == 11)
    X_corrupt[w11_m] = -999.0
    y_corrupt[w11_m] = 1.0 - y_corrupt[w11_m]
    oof_corrupt = predict_2026_weekly_walk_forward_oof(X_corrupt, y_corrupt, seasons, weeks, timestamps, lam=5.0)

    w2_to_10_local = weeks[seasons == 2026] < 11
    max_diff = float(np.max(np.abs(oof_orig["probs_2026_oof"][w2_to_10_local] - oof_corrupt["probs_2026_oof"][w2_to_10_local])))
    assert max_diff == 0.0


def test_delivery23_walsh_joshi_occupancy_ks_two_branch_and_vakyr_package() -> None:
    rng = np.random.default_rng(230306021)

    # 1. Anti-gaming bin-occupancy rule: constant base-rate-parroting model [0.53]*200
    y_base = (np.arange(200) < 106).astype(int)  # exact 0.53 empirical rate -> raw_classwise_ece == 0.0!
    occ_parrot = compute_walsh_joshi_classwise_ece_and_occupancy([0.53] * 200, y_base, n_bins=20, min_nonempty_bin_share=0.80)
    assert occ_parrot["raw_classwise_ece"] < 1e-9
    assert occ_parrot["non_empty_bins"] == 1
    assert occ_parrot["non_empty_bin_share"] == 0.05
    assert occ_parrot["occupancy_constraint_triggered"] is True
    assert occ_parrot["penalized_classwise_ece"] == 1.0
    assert occ_parrot["promotion_eligible"] is False

    # Well-dispersed calibrated vector spanning >= 80% of 20 bins passes occupancy gate
    p_disp = np.linspace(0.03, 0.97, 400)
    y_disp = (rng.random(400) < p_disp).astype(int)
    occ_good = compute_walsh_joshi_classwise_ece_and_occupancy(p_disp, y_disp, n_bins=20, min_nonempty_bin_share=0.80)
    assert occ_good["non_empty_bin_share"] >= 0.80
    assert occ_good["occupancy_constraint_triggered"] is False
    assert occ_good["promotion_eligible"] is True
    assert occ_good["penalized_classwise_ece"] == occ_good["raw_classwise_ece"]
    assert occ_good["penalized_classwise_ece"] < 0.12

    # 2. KS 1% covariate-shift screen drops shifted features and keeps stationary ones
    X_tr_ks = np.column_stack([rng.normal(0.0, 1.0, 250), rng.normal(0.0, 1.0, 250)])
    X_va_ks = np.column_stack([rng.normal(0.02, 1.0, 250), rng.normal(1.25, 1.0, 250)])
    ks_res = screen_walsh_joshi_ks_covariate_shift_1pct(X_tr_ks, X_va_ks, ["stationary_f", "shifted_f"], alpha=0.01)
    assert "shifted_f" in ks_res["dropped_features"]
    assert "stationary_f" in ks_res["retained_features"]
    assert ks_res["per_feature"]["shifted_f"]["shifted_at_1pct"] is True
    assert ks_res["per_feature"]["stationary_f"]["shifted_at_1pct"] is False

    # 3. Verify emitted Walsh-Joshi gate in BOTH calibration JSONs + VAKYR package in Diebold/PIT JSON
    lw = json.loads(LEARNED_WEIGHTS_ARTIFACT_PATH.read_text(encoding="utf-8"))
    dp = json.loads(DIEBOLD_PIT_CALIBRATION_ARTIFACT_PATH.read_text(encoding="utf-8"))

    assert "walsh_joshi_promotion_and_occupancy_gate" in lw
    assert "walsh_joshi_promotion_and_occupancy_gate" in dp
    assert lw["walsh_joshi_promotion_and_occupancy_gate"] == dp["walsh_joshi_promotion_and_occupancy_gate"]

    wj = dp["walsh_joshi_promotion_and_occupancy_gate"]
    assert wj["paper_reference"]["accuracy_alone_never_promotes"] is True
    assert wj["strict_causal_temporal_split"]["max_init_train_ts_lt_min_val_ts"] is True
    assert wj["strict_causal_temporal_split"]["max_val_ts_lt_min_oos_ts"] is True
    assert wj["ks_covariate_shift_screen_1pct"]["alpha"] == 0.01
    assert len(wj["ks_covariate_shift_screen_1pct"]["dropped_features"]) >= 1
    assert len(wj["ks_covariate_shift_screen_1pct"]["retained_active_features"]) >= 10

    cal_b = wj["calibration_branch"]
    acc_b = wj["accuracy_branch"]
    assert cal_b["occupancy_constraint_triggered"] is False
    assert cal_b["oos_classwise_ece_and_occupancy"]["non_empty_bin_share"] >= 0.80
    assert cal_b["oos_brier"] <= acc_b["oos_brier"] + 1e-6
    assert cal_b["eighth_kelly_roi_pct"] >= acc_b["eighth_kelly_roi_pct"]
    assert wj["two_branch_gate_pass"] is True

    # 4. Verify VAKYR archive (5) calibration package template
    assert "vakyr_template_calibration_package" in dp
    vk = dp["vakyr_template_calibration_package"]
    fsum = vk["frozen_pre_event_probabilities_summary"]
    assert fsum["freeze_discipline"] == "strict_pre_kickoff_causal_expanding_oof"
    assert fsum["settlement_source"] == "nflverse_games_final_score"
    assert fsum["n_frozen_oof_games"] > 700

    bins_10 = vk["reliability_by_10pt_bin"]
    assert len(bins_10) == 10
    assert sum(int(b["n"]) for b in bins_10) == fsum["n_frozen_oof_games"]
    assert any(b["display_suppressed_low_n"] is True for b in bins_10)
    for b in bins_10:
        assert b["display_suppressed_low_n"] is bool(b["n"] < 15)

    win_ids = [w["window_id"] for w in vk["reliability_by_window"]]
    assert win_ids == ["2023", "2024", "2025", "2026_sep", "2026_oct", "2026_nov"]
    for w in vk["reliability_by_window"]:
        assert w["n"] > 0
        assert w["brier_score"] is not None and w["log_loss"] is not None

    clim = vk["climatology_baseline_comparison"]
    assert clim["brier_improvement_vs_climatology"] > 0.01
    assert clim["log_loss_improvement_vs_climatology"] > 0.02
    assert len(vk["published_known_weaknesses"]) >= 3
    excl = vk["corrupted_window_exclusions"]
    assert len(excl) >= 1
    assert excl[0]["window_id"] == "2026-11-05_voided_batch_62_23_1"
    assert excl[0]["excluded"] is True


