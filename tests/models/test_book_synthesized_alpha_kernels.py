"""Unit and mathematical-invariant tests for Phase 3 Book-Synthesized Alpha Kernels."""

from __future__ import annotations

import numpy as np

from intelligence.kernels.book_synthesized_alpha_kernels import (
    AdaptiveHedgeEnsemble,
    dixon_coles_time_decay_weights,
    empirical_bayes_hierarchical_shrink,
    estimate_eb_prior_strength,
    heavy_tail_student_t_over_prob,
    lcb_correlated_portfolio_kelly,
    llp_conserved_bag_allocation,
    market_anchored_logodds_shrink,
    market_anchored_mean_blend,
    nfl_key_number_margin_pmf,
    sample_heavy_tail_yards,
    spread_cover_prob_key_numbers,
)


def test_bda3_empirical_bayes_shrinkage_properties() -> None:
    mu_0, k_opt = estimate_eb_prior_strength(
        np.array([10.0, 14.0, 12.0, 8.0, 16.0]),
        np.array([4.0, 6.0, 5.0, 3.0, 8.0]),
        within_var=25.0,
    )
    assert 10.0 <= mu_0 <= 14.5
    assert 1.5 <= k_opt <= 25.0

    # Small sample shrinks strongly toward prior; large sample approaches observed mean
    small_m, small_v = empirical_bayes_hierarchical_shrink(20.0, n_obs=1.0, prior_mean=10.0, prior_strength_k=5.0, within_var=16.0)
    large_m, large_v = empirical_bayes_hierarchical_shrink(20.0, n_obs=50.0, prior_mean=10.0, prior_strength_k=5.0, within_var=16.0)
    assert abs(small_m - 10.0) < abs(large_m - 10.0)
    assert large_v < small_v


def test_miller_market_anchored_shrinkage_dampens_extreme_divergence() -> None:
    mod_small = market_anchored_logodds_shrink(p_model=0.58, p_market_fair=0.50, trust_weight=0.40)
    mod_extreme = market_anchored_logodds_shrink(p_model=0.88, p_market_fair=0.50, trust_weight=0.40)
    # Winner's Curse shield reduces effective trust on extreme divergence
    assert mod_extreme["effective_trust"] < mod_small["effective_trust"]
    assert mod_extreme["p_post"] < 0.65

    # Returning RB trap: raw proj 33.4 vs Pinnacle 49.5 -> quarantined & pulled strongly toward market
    rb_blend = market_anchored_mean_blend(mu_model=33.4, mu_market_implied=49.5, model_precision_weight=0.35)
    assert rb_blend["mu_post"] > 42.5
    assert rb_blend["effective_weight"] < 0.35


def test_dixon_coles_decay_and_nfl_key_number_pmf() -> None:
    w = dixon_coles_time_decay_weights(np.array([0.0, 1.0, 5.0, 10.0]), xi=0.20)
    assert np.isclose(np.sum(w), 1.0)
    assert w[0] > w[1] > w[2] > w[3]

    margins, pmf = nfl_key_number_margin_pmf(expected_home_margin=3.0, sigma=13.45)
    assert np.isclose(np.sum(pmf), 1.0)
    idx_3 = int(np.where(margins == 3)[0][0])
    idx_2 = int(np.where(margins == 2)[0][0])
    idx_0 = int(np.where(margins == 0)[0][0])
    # Key number 3 has strictly higher probability mass than 2 or 0 (OT tie suppression)
    assert pmf[idx_3] > pmf[idx_2]
    assert pmf[idx_0] < 0.006

    # Hook sensitivity around key number 3
    cov_25 = spread_cover_prob_key_numbers(expected_home_margin=3.0, home_spread_line=2.5)
    cov_35 = spread_cover_prob_key_numbers(expected_home_margin=3.0, home_spread_line=3.5)
    assert cov_25["p_home_cover_no_push"] > cov_35["p_home_cover_no_push"] + 0.03


def test_hazan_adaptive_hedge_shifts_weight_to_accurate_expert() -> None:
    hedge = AdaptiveHedgeEnsemble(["good_expert", "bad_expert"], eta=2.0, alpha_share=0.02)
    for _ in range(25):
        hedge.update([0.75, 0.25], y_outcome=1)
        hedge.update([0.25, 0.75], y_outcome=0)
    assert hedge.weights[0] > 0.90
    assert hedge.weights[1] < 0.10


def test_taleb_heavy_tail_and_mean_conservation() -> None:
    # Heavy tail assigns more probability to extreme right-tail receiving blowup than narrow Gaussian
    p_tail = heavy_tail_student_t_over_prob(mean_proj=35.0, line=75.5, std_proj=18.0, df_nu=4.0, skew_right=0.35)
    assert 0.02 <= p_tail <= 0.30

    rng = np.random.default_rng(7)
    draws = sample_heavy_tail_yards(np.full(5000, 48.0), std_rel=0.45, df_nu=5.0, rng=rng)
    assert np.all(draws >= 0.0)
    assert abs(float(np.mean(draws)) - 48.0) < 0.05


def test_llp_conserved_bag_allocation_exact_conservation() -> None:
    alloc = llp_conserved_bag_allocation([9.5, 6.2, 4.1, 3.8, 2.0], team_bag_total=34.0)
    assert len(alloc) == 5
    assert abs(float(np.sum(alloc)) - 34.0) < 1e-6
    assert alloc[0] > alloc[1] > alloc[4]


def test_lcb_correlated_portfolio_kelly_penalizes_correlation_and_respects_lcb() -> None:
    # Candidate 0 fails LCB (< 0.5238 + 0.015), candidates 1 & 2 pass
    p_means = [0.55, 0.60, 0.60]
    p_lows = [0.51, 0.55, 0.55]
    odds = [-110.0, -110.0, -110.0]

    uncorr = lcb_correlated_portfolio_kelly(p_means, p_lows, odds, corr_matrix=np.eye(3))
    corr_m = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.75], [0.0, 0.75, 1.0]])
    corr = lcb_correlated_portfolio_kelly(p_means, p_lows, odds, corr_matrix=corr_m)

    assert uncorr["stakes"][0] == 0.0
    assert corr["stakes"][1] > 0.0
    # Positive correlation strictly reduces combined Kelly exposure
    assert corr["total_exposure"] < uncorr["total_exposure"]
