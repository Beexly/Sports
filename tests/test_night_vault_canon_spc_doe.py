#!/usr/bin/env python3
"""Unit tests for Night-Vault Lane C statistical canon, SPC/DOE, energy/dCor,
Shalizi nonparametric specification & block bootstrap, CRPS & fair Brier,
POT GPD & copula tail dependence, Pearl causal / Krippendorff alpha, and
Armstrong combining benchmark.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from intelligence.kernels.night_vault_statistical_canon_and_spc_doe import (
    DEFAULT_CALIBRATION_PATH,
    REPO_ROOT,
    analyze_doe_effects_and_lenth_pse,
    armstrong_forecast_combining_benchmark,
    audit_copula_tail_dependence,
    audit_nelsen_star_product_markov_consistency,
    brook_evans_cusum_arl,
    build_fractional_factorial_2k_minus_p,
    build_plackett_burman_12,
    calibrate_nelsen_copula_by_tau_inversion,
    check_nelsen_tau_rho_feasibility,
    compute_darsow_star_product,
    compute_nelsen_makarov_sum_bounds,
    compute_rizzo_antithetic_and_control_variate_mc,
    crps_empirical_ensemble,
    crps_gaussian_closed_form,
    distance_correlation_test,
    energy_distance_two_sample,
    eval_nelsen_copula_cdf,
    evaluate_nelsen_multileg_compatibility_gate,
    ewma_control_chart,
    fair_brier_and_murphy_decomposition,
    fit_pot_gpd,
    krippendorff_alpha,
    moving_block_bootstrap_ci,
    pearl_backdoor_and_standardization,
    pearl_frontdoor_adjustment,
    shalizi_nonparametric_specification_test,
    siegmund_cusum_arl,
    tabular_cusum_chart,
)


def test_cusum_brook_evans_arl0_465_and_shift_detection() -> None:
    arl0_mc = brook_evans_cusum_arl(delta=0.0, k=0.5, h=5.0, n_states=110)
    arl0_sieg = siegmund_cusum_arl(delta=0.0, k=0.5, h=5.0)
    arl1_mc = brook_evans_cusum_arl(delta=1.0, k=0.5, h=5.0, n_states=110)
    arl2_mc = brook_evans_cusum_arl(delta=2.0, k=0.5, h=5.0, n_states=110)

    assert 460.0 <= arl0_mc <= 470.0
    assert 465.0 <= arl0_sieg <= 475.0
    assert 9.5 <= arl1_mc <= 11.2
    assert arl2_mc < 4.5

    # In-control for 12 weeks then +2.5*sigma shift at index 12
    x = np.concatenate([np.zeros(12), np.full(8, 2.5)])
    res = tabular_cusum_chart(x, mu_0=0.0, sigma=1.0, k=0.5, h=5.0)
    assert res["in_control"] is False
    assert res["first_alarm_index"] is not None and res["first_alarm_index"] >= 14
    assert res["estimated_changepoint_index"] == 12
    assert abs(res["post_shift_mean_estimate"] - 2.5) < 0.05


def test_ewma_exact_time_varying_limits_and_drift_alarm() -> None:
    x = np.full(20, 10.0, dtype=float)
    lam = 0.20
    L = 3.0
    sigma = 2.0
    res = ewma_control_chart(x, mu_0=10.0, sigma=sigma, lam=lam, L=L)
    assert res["in_control"] is True

    # At t=1, sqrt((lam/(2-lam))*(1 - (1-lam)^2)) == lam exactly
    expected_ucl_1 = 10.0 + L * sigma * lam
    assert abs(res["ucl_t"][0] - expected_ucl_1) < 1e-6
    assert res["ucl_t"][0] < res["ucl_t"][-1] <= res["steady_state_ucl"] + 1e-6

    # Persistent -1.5*sigma shift triggers EWMA lower alarm even though |x_t - mu_0| < 3*sigma
    x_drift = np.full(15, 10.0 - 1.5 * sigma)
    res_drift = ewma_control_chart(x_drift, mu_0=10.0, sigma=sigma, lam=lam, L=L)
    assert res_drift["in_control"] is False
    assert len(res_drift["alarm_indices"]) >= 5


def test_fractional_factorial_res_iv_plus_and_pb12_lenth_pse() -> None:
    for k in (4, 5, 6, 7, 8):
        ff = build_fractional_factorial_2k_minus_p(k=k)
        assert ff["resolution"] >= 4
        if k == 5:
            assert ff["resolution"] == 5
        assert ff["main_effects_clear_of_2way_interactions"] is True
        assert ff["orthogonality_max_abs_offdiag"] == 0.0

    ff6 = build_fractional_factorial_2k_minus_p(k=6)
    X = ff6["design_matrix"]
    # True response depends strongly on factor A (+4.0 -> effect +8.0) and C (-2.5 -> effect -5.0)
    rng = np.random.default_rng(42)
    y = 45.0 + 4.0 * X[:, 0] - 2.5 * X[:, 2] + rng.normal(0.0, 0.08, size=X.shape[0])
    names = ["F_A", "F_B", "F_C", "F_D", "F_E", "F_F"]
    ana = analyze_doe_effects_and_lenth_pse(X, y, factor_names=names)
    by_name = {r["factor"]: r for r in ana["factor_table"]}
    assert abs(by_name["F_A"]["main_effect"] - 8.0) < 0.15
    assert abs(by_name["F_C"]["main_effect"] - (-5.0)) < 0.15
    assert set(ana["active_factors_SME"]) == {"F_A", "F_C"}

    pb = build_plackett_burman_12(n_factors=8)
    assert pb["n_runs"] == 12
    assert pb["orthogonality_max_abs_offdiag"] == 0.0


def test_rizzo_energy_distance_and_nonlinear_dcor() -> None:
    rng = np.random.default_rng(2026)
    x = rng.standard_normal(240)
    y_quad = x * x + rng.normal(0.0, 0.15, size=240)

    res_dcor = distance_correlation_test(x, y_quad, n_perm=199, seed=2026)
    assert 0.0 <= res_dcor["dcor_squared"] <= 1.0
    assert abs(res_dcor["pearson_r"]) < 0.12
    assert res_dcor["dcor"] > 0.42
    assert res_dcor["permutation_p_value"] <= 0.01
    assert res_dcor["nonlinear_signal_caught_missed_by_pearson"] is True

    # Two-sample energy test: null vs shifted
    s1 = rng.normal(0.0, 1.0, size=120)
    s2_same = rng.normal(0.0, 1.0, size=120)
    s2_shift = rng.normal(0.9, 1.3, size=120)
    e_null = energy_distance_two_sample(s1, s2_same, n_perm=149, seed=11)
    e_alt = energy_distance_two_sample(s1, s2_shift, n_perm=149, seed=11)
    assert e_null["reject_equal_distribution_5pct"] is False
    assert e_alt["reject_equal_distribution_5pct"] is True


def test_shalizi_nonparametric_spec_test_and_moving_block_bootstrap() -> None:
    rng = np.random.default_rng(77)
    x = rng.uniform(-2.0, 2.0, size=140)
    y_lin = 1.5 + 2.2 * x + rng.normal(0.0, 0.5, size=140)
    y_nonlin = np.sin(2.4 * x) + 0.8 * (x ** 2) + rng.normal(0.0, 0.22, size=140)

    spec_null = shalizi_nonparametric_specification_test(
        x, y_lin, family="linear", bootstrap_mode="wild", n_boot=149, seed=77
    )
    spec_alt = shalizi_nonparametric_specification_test(
        x, y_nonlin, family="linear", bootstrap_mode="wild", n_boot=149, seed=77
    )
    spec_block = shalizi_nonparametric_specification_test(
        x, y_nonlin, family="linear", bootstrap_mode="block", n_boot=149, seed=77
    )
    assert spec_null["reject_parametric_spec_5pct"] is False
    assert spec_alt["reject_parametric_spec_5pct"] is True
    assert spec_block["reject_parametric_spec_5pct"] is True

    # Positively autocorrelated AR(1) series: moving-block SE exceeds naive i.i.d. SE
    eps = rng.normal(0.0, 1.0, size=250)
    ar1 = np.zeros(250, dtype=float)
    for t in range(1, 250):
        ar1[t] = 0.78 * ar1[t - 1] + eps[t]
    mbb = moving_block_bootstrap_ci(ar1, stat_fn=np.mean, block_length=12, n_boot=399, seed=77)
    assert mbb["dependence_se_ratio"] > 1.35


def test_crps_exact_identities_and_fair_brier_unbiasedness() -> None:
    rng = np.random.default_rng(314)
    ens = rng.normal(3.0, 2.0, size=(3, 40))
    y = np.array([2.5, 4.0, 1.0])
    fast = crps_empirical_ensemble(ens, y)

    # Explicit O(M^2) double-sum verification
    for i in range(3):
        xm = ens[i]
        t1 = np.mean(np.abs(xm - y[i]))
        t2 = np.mean(np.abs(xm[:, None] - xm[None, :])) / 2.0
        assert abs(fast["crps_empirical_per_obs"][i] - (t1 - t2)) < 1e-12

    # Large ensemble converges to closed-form Gaussian CRPS
    big_ens = rng.normal(5.0, 3.5, size=(1, 12000))
    c_emp = crps_empirical_ensemble(big_ens, [6.2])["mean_crps_fair_unbiased"]
    c_exact = float(crps_gaussian_closed_form(5.0, 3.5, 6.2))
    assert abs(c_emp - c_exact) < 0.03

    # Ferro (2014) Fair Finite-Ensemble Brier unbiasedness for M=5
    p_true = 0.65
    n_mc = 8000
    m_small = 5
    y_mc = rng.binomial(1, p_true, size=n_mc)
    p_bar_mc = rng.binomial(m_small, p_true, size=n_mc) / float(m_small)
    fb = fair_brier_and_murphy_decomposition(p_bar_mc, y_mc, ensemble_size_m=m_small, n_bins=10)
    oracle_bs = p_true * (1.0 - p_true)  # 0.2275
    assert fb["brier_score"] > oracle_bs + 0.035  # raw BS suffers +p(1-p)/M = +0.0455 penalty
    assert abs(fb["fair_brier_score"] - oracle_bs) < 0.008
    assert fb["murphy_identity_residual"] < 1e-8


def test_pot_gpd_and_nelsen_copula_tail_audit() -> None:
    rng = np.random.default_rng(909)
    # Pareto heavy-tailed sample with xi_true = 0.30, sigma = 10.0 above u = 20.0
    u_unif = rng.uniform(0.0, 1.0, size=1500)
    xi_true = 0.30
    pareto_sample = 20.0 + (10.0 / xi_true) * ((u_unif ** (-xi_true)) - 1.0)
    pot = fit_pot_gpd(pareto_sample, threshold_quantile=0.80)
    assert pot["tail_regime"] == "heavy_pareto_frechet"
    assert 0.15 <= pot["xi_tail_index"] <= 0.45
    assert pot["p99_pot_ceiling"] > pot["p95_pot_ceiling"] > pot["threshold_u"]

    # Upper-tail shock co-boom data (Marshall-Olkin / Gumbel-like upper tail)
    base_x = rng.exponential(1.0, size=500)
    base_y = rng.exponential(1.0, size=500)
    shared_boom = rng.exponential(1.6, size=500)
    x_stack = np.maximum(base_x, shared_boom)
    y_stack = np.maximum(base_y, shared_boom)
    cop = audit_copula_tail_dependence(x_stack, y_stack, upper_q=0.90, lower_q=0.10)
    assert cop["gaussian_asymptotic_lambda_U"] == 0.0
    assert cop["gumbel_lambda_U"] > 0.30
    assert cop["cfg_lambda_U"] > 0.25
    assert cop["upper_tail_warning_flag"] is True


def test_pearl_backdoor_frontdoor_and_krippendorff_alpha() -> None:
    rng = np.random.default_rng(1234)
    n = 4000
    # Confounded back-door SCM: Z -> X and Z -> Y, true causal effect of X on Y is +2.0
    z = rng.binomial(1, 0.5, size=n)
    p_x = np.where(z == 1, 0.80, 0.20)
    x = rng.binomial(1, p_x)
    y = 2.0 * x + 5.0 * z + rng.normal(0.0, 0.5, size=n)
    df = pd.DataFrame({"x": x, "y": y, "z": z})
    bd = pearl_backdoor_and_standardization(df, "x", "y", ["z"])
    assert bd["naive_unadjusted_diff"] > 4.5  # severely confounded (+3.0 upward bias)
    assert abs(bd["pearl_backdoor_ate"] - 2.0) < 0.08
    assert abs(bd["brumback_gformula_ate"] - 2.0) < 0.08
    assert abs(bd["aipw_doubly_robust_ate"] - 2.0) < 0.08

    # Unobserved confounder front-door SCM: U -> X, U -> Y, X -> M -> Y (no direct X -> Y)
    u = rng.binomial(1, 0.5, size=8000)
    x_fd = rng.binomial(1, np.where(u == 1, 0.80, 0.20))
    m_fd = rng.binomial(1, np.where(x_fd == 1, 0.85, 0.15))
    # True E[Y | do(X=1)] - E[Y | do(X=0)] = (0.85 - 0.15) * 0.40 = 0.28
    p_y = np.clip(0.10 + 0.40 * m_fd + 0.35 * u, 0.01, 0.99)
    y_fd = rng.binomial(1, p_y)
    fd = pearl_frontdoor_adjustment(x_fd, m_fd, y_fd)
    assert fd["naive_diff"] > 0.42  # inflated by unobserved U
    assert abs(fd["frontdoor_ate"] - 0.28) < 0.035
    assert abs(fd["interventional_prob_mass_sum"]["0"] - 1.0) < 1e-9
    assert abs(fd["interventional_prob_mass_sum"]["1"] - 1.0) < 1e-9

    # Krippendorff's alpha with missingness across interval, ordinal, nominal
    perfect_mat = np.array([[1.0, 1.0, np.nan], [2.0, 2.0, 2.0], [3.5, np.nan, 3.5], [4.0, 4.0, 4.0]])
    for metric in ("interval", "ordinal", "nominal"):
        res_k = krippendorff_alpha(perfect_mat, level_of_measurement=metric)
        assert abs(res_k["krippendorff_alpha"] - 1.0) < 1e-9

    # Permuting coder columns leaves Krippendorff's alpha strictly invariant
    noisy_mat = np.array(
        [
            [0.2, 0.3, np.nan],
            [1.4, 1.1, 1.3],
            [-0.8, -0.7, -0.9],
            [2.1, np.nan, 1.9],
            [0.0, 0.2, -0.1],
        ]
    )
    a1 = krippendorff_alpha(noisy_mat, "interval")["krippendorff_alpha"]
    a2 = krippendorff_alpha(noisy_mat[:, [2, 0, 1]], "interval")["krippendorff_alpha"]
    assert a1 > 0.85
    assert abs(a1 - a2) < 1e-12


def test_armstrong_combining_and_calibrated_artifact_ascii_integrity() -> None:
    rng = np.random.default_rng(555)
    weeks = np.repeat(np.arange(1, 11), 16)
    signal = rng.normal(0.0, 4.0, size=weeks.size)
    y = signal + rng.normal(0.0, 3.0, size=weeks.size)
    # 4 clean forecasters + 1 heavily outlier-corrupted forecaster
    f1 = signal + rng.normal(0.0, 1.5, size=weeks.size)
    f2 = signal + rng.normal(0.0, 1.6, size=weeks.size)
    f3 = signal + rng.normal(0.0, 1.7, size=weeks.size)
    f4 = signal + rng.normal(0.0, 1.5, size=weeks.size)
    f5_bad = signal + rng.normal(0.0, 14.0, size=weeks.size)
    F = np.column_stack([f1, f2, f3, f4, f5_bad])

    bench = armstrong_forecast_combining_benchmark(F, y, weeks, warmup_weeks=3)
    trim_mse = bench["combiner_oos_metrics"]["trimmed_mean"]["oos_mse"]
    ew_mse = bench["combiner_oos_metrics"]["equal_weight"]["oos_mse"]
    inv_mse = bench["combiner_oos_metrics"]["inverse_mse_walk_forward"]["oos_mse"]
    assert trim_mse < ew_mse
    assert inv_mse < ew_mse

    assert DEFAULT_CALIBRATION_PATH.exists(), "Calibration JSON artifact must exist"
    cal = json.loads(DEFAULT_CALIBRATION_PATH.read_text(encoding="ascii"))
    assert cal["refit_cadence"] == "per_cycle_walk_forward"
    assert cal["dataset_summary_2026_nflverse"]["pbp_2026_w1_w10_games"] == 150
    assert (
        cal["montgomery_spc_and_doe"]["fractional_factorial_2_IV_8_minus_4"][
            "main_effects_clear_of_2way_interactions"
        ]
        is True
    )

    # Pure 7-bit ASCII & relative Path(__file__) audit across all Lane C deliverables
    kernel_file = REPO_ROOT / "intelligence" / "kernels" / "night_vault_statistical_canon_and_spc_doe.py"
    dossier_dir = REPO_ROOT / "docs" / "data-sources" / "research" / "2026-11-29" / "night-vault-canon"
    manifest_file = dossier_dir / "manifest.json"
    extraction_md = dossier_dir / "NIGHT-VAULT-CANON-EXTRACTION-2026-11-29.md"
    test_file = Path(__file__).resolve()
    for p in (kernel_file, test_file, DEFAULT_CALIBRATION_PATH, manifest_file, extraction_md):
        assert p.exists(), f"Missing deliverable {p}"
        raw_bytes = p.read_bytes()
        assert all(b < 128 for b in raw_bytes), f"Non-ASCII byte detected in {p}"
    manifest_obj = json.loads(manifest_file.read_text(encoding="ascii"))
    assert manifest_obj["summary_counts"]["drive_ids_supplied"] == 42
    assert manifest_obj["summary_counts"]["drive_unique_sha256"] == 37
    assert manifest_obj["summary_counts"]["explicit_urls_checked"] == 10
    assert "delivery_23_citation_clarifications" in manifest_obj
    k_txt = kernel_file.read_text(encoding="ascii")
    assert "/home/" not in k_txt


def test_nelsen_tau_rho_feasibility_and_tau_inversion_suite() -> None:
    # M (1, 1), W (-1, -1), Pi (0, 0), and Nelsen Example 5.10(a) boundary (0.36, 0.04) all pass
    assert check_nelsen_tau_rho_feasibility(1.0, 1.0)["feasible"] is True
    assert check_nelsen_tau_rho_feasibility(-1.0, -1.0)["feasible"] is True
    assert check_nelsen_tau_rho_feasibility(0.0, 0.0)["feasible"] is True
    assert check_nelsen_tau_rho_feasibility(0.36, 0.04)["feasible"] is True
    # Infeasible pairs rejected by Daniels / Durbin-Stuart bounds
    assert check_nelsen_tau_rho_feasibility(0.80, -0.10)["feasible"] is False
    assert check_nelsen_tau_rho_feasibility(0.0, 0.70)["feasible"] is False

    # Nelsen Example 5.18: symmetric quadratic V = X^2 has tau ~ 0 yet Schweizer-Wolff sigma_C > 0.15
    x_sym = np.linspace(-1.0, 1.0, 180)
    y_sym = x_sym * x_sym
    cal_circ = calibrate_nelsen_copula_by_tau_inversion(x_sym, y_sym)
    assert abs(cal_circ["kendall_tau"]) < 0.05
    assert cal_circ["schweizer_wolff_sigma_C"] > 0.20
    assert cal_circ["circular_or_non_monotone_dependence_flag"] is True

    # Nelsen Example 5.23 (4.5.3) closed-form dual-tail inversion recovers (lambda_U*, lambda_L*)
    rng = np.random.default_rng(202623)
    # Marshall-Olkin Gamma frailty simulation of Clayton(theta = 4.0)
    theta_cl = 4.0
    frailty = rng.gamma(shape=1.0 / theta_cl, scale=1.0, size=300)
    e1 = rng.exponential(1.0, size=300)
    e2 = rng.exponential(1.0, size=300)
    u_cl = np.power(1.0 + e1 / frailty, -1.0 / theta_cl)
    v_cl = np.power(1.0 + e2 / frailty, -1.0 / theta_cl)

    cal_cl = calibrate_nelsen_copula_by_tau_inversion(
        u_cl, v_cl, lambda_u_star=0.42, lambda_l_star=0.31
    )
    assert cal_cl["tau_rho_feasibility"]["feasible"] is True
    ex523 = cal_cl["inverted_families"]["two_param_nelsen_4_5_3"]
    assert abs(ex523["recovered_lambda_U"] - 0.42) < 1e-5
    assert abs(ex523["recovered_lambda_L"] - 0.31) < 1e-5
    assert cal_cl["selected_family_corner_weighted_l1"] == "clayton"


def test_nelsen_makarov_bounds_darsow_star_product_and_multileg_gate() -> None:
    rng = np.random.default_rng(88)
    x = rng.normal(24.0, 7.0, size=160)
    y_ind = rng.normal(21.0, 6.5, size=160)
    y_comon = np.sort(y_ind)[np.argsort(np.argsort(x))]
    y_counter = np.sort(y_ind)[::-1][np.argsort(np.argsort(x))]

    for y_case in (y_ind, y_comon, y_counter):
        mb = compute_nelsen_makarov_sum_bounds(x, y_case, z_thresholds=[38.0, 45.0, 52.0])
        assert mb["all_empirical_within_makarov_bounds"] is True

    # Darsow-Nguyen-Olsen Theorem 6.4.3 star product algebraic identities: M*M=M, W*W=M, Pi*C=Pi
    g = np.linspace(0.0, 1.0, 81)
    U, V = np.meshgrid(g, g, indexing="ij")
    M_grid = eval_nelsen_copula_cdf(U, V, "comonotonic_M")
    W_grid = eval_nelsen_copula_cdf(U, V, "countermonotonic_W")
    Pi_grid = eval_nelsen_copula_cdf(U, V, "independence_Pi")
    Gum_grid = eval_nelsen_copula_cdf(U, V, "gumbel_hougaard", {"theta": 2.0})

    assert np.max(np.abs(compute_darsow_star_product(M_grid, M_grid) - M_grid)) < 0.015
    assert np.max(np.abs(compute_darsow_star_product(W_grid, W_grid) - M_grid)) < 0.015
    assert np.max(np.abs(compute_darsow_star_product(Pi_grid, Gum_grid) - Pi_grid)) < 1e-10

    # Gaussian AR(1) Markov chain satisfies C_13 = C_12 * C_23
    z1 = rng.normal(0.0, 1.0, size=220)
    z2 = 0.75 * z1 + math.sqrt(1.0 - 0.75 ** 2) * rng.normal(0.0, 1.0, size=220)
    z3 = 0.75 * z2 + math.sqrt(1.0 - 0.75 ** 2) * rng.normal(0.0, 1.0, size=220)
    star_audit = audit_nelsen_star_product_markov_consistency(z1, z2, z3, n_grid=50)
    assert star_audit["markov_copula_consistent"] is True
    assert star_audit["star_product_sup_gap"] < 0.04

    # Kimberling Theorem 4.6.2 & Corollary 4.6.3 multi-leg compatibility gate
    g_w3 = evaluate_nelsen_multileg_compatibility_gate(3, "countermonotonic_W", -1.0)
    assert g_w3["compatible"] is False
    assert g_w3["wn_upper_orthant_volume_reference"] == -0.5

    assert evaluate_nelsen_multileg_compatibility_gate(2, "frank", -3.0)["compatible"] is True
    assert evaluate_nelsen_multileg_compatibility_gate(3, "frank", -3.0)["compatible"] is False

    # Non-strict negative Clayton m-monotonic bound: theta = -0.4 -> max n = 1 - 1/(-0.4) = 3.5
    assert (
        evaluate_nelsen_multileg_compatibility_gate(
            3, "clayton", -0.4, allow_non_strict_m_monotonic=False
        )["compatible"]
        is False
    )
    assert (
        evaluate_nelsen_multileg_compatibility_gate(
            3, "clayton", -0.4, allow_non_strict_m_monotonic=True
        )["compatible"]
        is True
    )
    assert (
        evaluate_nelsen_multileg_compatibility_gate(
            4, "clayton", -0.4, allow_non_strict_m_monotonic=True
        )["compatible"]
        is False
    )

    # Non-PSD 3x3 equicorrelation rho = -0.6 (lambda_min = 1 + 2*(-0.6) = -0.2 < 0)
    assert evaluate_nelsen_multileg_compatibility_gate(3, "gaussian", -0.6)["compatible"] is False

    # Exchangeability warning on heterogeneous 3-leg Archimedean stack
    g_het = evaluate_nelsen_multileg_compatibility_gate(
        3, "gumbel_hougaard", 2.0, leg_positions=["QB", "WR", "OPP_RB"]
    )
    assert g_het["compatible"] is True
    assert g_het["exchangeability_heterogeneous_pair_warning"] is True
    assert g_het["verdict"] == "PASS_WITH_EXCHANGEABILITY_WARNING"


def test_rizzo_antithetic_control_variate_and_delivery23_citations() -> None:
    rng = np.random.default_rng(608)
    u = rng.uniform(1e-5, 1.0 - 1e-5, size=2000)
    # Rizzo Ch. 6 exponential/lognormal monotone call payoff with known control mean mu_f = exp(0.5)
    f_u = np.exp(u)
    f_anti = np.exp(1.0 - u)
    mu_f_exact = math.e - 1.0
    g_u = np.maximum(0.0, f_u - 1.5)
    g_anti = np.maximum(0.0, f_anti - 1.5)

    vr = compute_rizzo_antithetic_and_control_variate_mc(g_u, g_anti, f_u, f_anti, mu_f=mu_f_exact)
    assert vr["m_total_worlds"] == 4000
    assert vr["antithetic_mc_var"] < vr["plain_mc_var"]
    assert vr["control_variate_mc_var"] < vr["plain_mc_var"]
    assert vr["combined_antithetic_cv_var"] < vr["antithetic_mc_var"]
    assert vr["antithetic_variance_reduction_pct"] > 50.0
    assert vr["control_variate_variance_reduction_pct"] > 80.0
    assert vr["combined_variance_reduction_pct"] > 90.0
    assert vr["forbid_delete1_jackknife_on_quantiles"] is True

    cal = json.loads(DEFAULT_CALIBRATION_PATH.read_text(encoding="ascii"))
    pa_bd = cal["causal_inference_and_krippendorff_alpha"]["play_action_to_epa_backdoor_and_gformula"]
    assert "peng_ding_gformula_ate" in pa_bd
    assert pa_bd["brumback_2021_book_body_acquired"] is False
    assert "citation_clarifications_delivery_23" in cal["corpus_provenance"]
    assert "nelsen_delivery23_copula_suite" in cal

