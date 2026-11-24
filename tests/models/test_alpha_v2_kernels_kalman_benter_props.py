"""Unit tests for Phase 7-9 Alpha Kernels v2 (BK-08 through BK-13) and Kalman-Benter Engine."""

from __future__ import annotations

import numpy as np

from intelligence.kernels.book_synthesized_alpha_kernels_v2 import (
    AdaptiveConformalIntervalTracker,
    KalmanNFLStateSpaceFilter,
    benter_combine_market_and_fundamental,
    benter_two_stage_conditional_logit_fit,
    beta_binomial_anytime_td_prob,
    cholesky_pd_safe,
    damped_trend_ewma,
    negbin_over_prob,
    pd_shrunk_covariance_matrix,
    zero_inflated_negbin_over_prob,
)


def test_bk08_kalman_nfl_state_space_updates_and_qb_shock() -> None:
    kf = KalmanNFLStateSpaceFilter()
    p0 = kf.predict_game("CIN", "WAS", season=2026, home_qb_id="JB", away_qb_id="JD")
    assert abs(p0["pred_margin"] - 2.0) < 1e-6  # HFA prior on equal teams

    # CIN blows out WAS 35-14
    kf.update_after_game("CIN", "WAS", season=2026, home_score=35.0, away_score=14.0, home_qb_id="JB", away_qb_id="JD")
    p1 = kf.predict_game("CIN", "WAS", season=2026, home_qb_id="JB", away_qb_id="JD")
    assert p1["home_off"] > 0.0
    assert p1["home_def"] > 0.0
    assert p1["pred_margin"] > p0["pred_margin"] + 2.0

    # QB switch inflates variance and damps offense rating
    p_backup = kf.predict_game("CIN", "WAS", season=2026, home_qb_id="BACKUP_QB", away_qb_id="JD")
    assert p_backup["home_qb_changed"] == 1.0
    assert p_backup["uncertainty_sum"] > p1["uncertainty_sum"]
    assert p_backup["home_off"] < p1["home_off"]


def test_bk09_benter_two_stage_conditional_logit_recovers_signal_without_overfitting() -> None:
    rng = np.random.default_rng(7)
    n = 600
    p_mkt = rng.uniform(0.30, 0.70, size=n)
    x_sig = rng.normal(0.0, 1.0, size=(n, 2))
    true_logit = np.log(p_mkt / (1.0 - p_mkt)) + 0.45 * x_sig[:, 0]
    y = (rng.random(n) < (1.0 / (1.0 + np.exp(-true_logit)))).astype(float)

    model = benter_two_stage_conditional_logit_fit(p_mkt, x_sig, y, l2_beta=10.0)
    assert 0.70 <= model.alpha_market <= 1.25
    assert model.beta_fundamental[0] > 0.20
    assert abs(model.beta_fundamental[1]) < abs(model.beta_fundamental[0])

    preds = benter_combine_market_and_fundamental(model, p_mkt, x_sig)
    brier_mod = float(np.mean((preds - y) ** 2))
    brier_mkt = float(np.mean((p_mkt - y) ** 2))
    assert brier_mod < brier_mkt


def test_bk10_exact_discrete_count_pmfs_monotonicity() -> None:
    p_lo = negbin_over_prob(mean_count=5.0, line=3.5, dispersion_alpha=0.15)
    p_mid = negbin_over_prob(mean_count=5.0, line=4.5, dispersion_alpha=0.15)
    p_hi = negbin_over_prob(mean_count=5.0, line=6.5, dispersion_alpha=0.15)
    assert 0.01 < p_hi < p_mid < p_lo < 0.99

    p_zinb = zero_inflated_negbin_over_prob(mean_count=1.2, line=0.5, zero_inflation_pi=0.15, dispersion_alpha=0.20)
    assert 0.15 < p_zinb < 0.85

    p_td_low = beta_binomial_anytime_td_prob(expected_opportunities=6.0, td_rate_per_opp=0.03)
    p_td_high = beta_binomial_anytime_td_prob(expected_opportunities=12.0, td_rate_per_opp=0.08)
    assert 0.05 < p_td_low < p_td_high < 0.95


def test_bk11_pd_shrunk_covariance_and_cholesky_safe_on_singular_matrix() -> None:
    # Rank-deficient singular matrix (duplicate legs) -> must become strictly PD
    singular = np.array([
        [1.0, 1.0, 0.99],
        [1.0, 1.0, 0.99],
        [0.99, 0.99, 1.0],
    ])
    pd_mat = pd_shrunk_covariance_matrix(singular, shrinkage_lambda=0.12, min_eigenvalue=1e-3)
    eigvals = np.linalg.eigvalsh(pd_mat)
    assert float(np.min(eigvals)) >= 1e-3 - 1e-9
    L = cholesky_pd_safe(singular, shrinkage_lambda=0.12, min_eigenvalue=1e-3)
    assert np.allclose(L @ L.T, pd_mat, atol=1e-6)


def test_bk12_adaptive_conformal_and_bk13_damped_trend() -> None:
    aci = AdaptiveConformalIntervalTracker(target_alpha=0.10, step_gamma=0.05)
    # Repeated misses must tighten alpha_t (widening intervals)
    for _ in range(15):
        aci.update(point_est=0.5, actual=1.5, default_width=0.1)
    assert aci.alpha_t < 0.05
    assert aci.current_half_width() >= 0.95

    # Armstrong damped trend captures growth without linear runaway
    fc, tr = damped_trend_ewma([20.0, 22.0, 25.0, 32.0, 48.0])
    assert tr > 0.0
    assert 30.0 < fc < 52.0
