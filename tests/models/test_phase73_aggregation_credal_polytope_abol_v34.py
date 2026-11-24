"""
Task 11 (Phase 73, Generation V34, BK-200..BK-205) RED -> GREEN Unit Tests:
  - `bk200_prior_agnostic_log_odds_aggregator` (arXiv:2604.24517)
  - `bk201_projective_substitutes_extremizer` (arXiv:2111.03153)
  - `bk202_blackwell_calibrated_maxmin_lp_aggregator` (arXiv:2606.31020 + arXiv:2607.08744)
  - `bk203_curvature_matched_proper_scoring_and_dual_head` (arXiv:2606.03332 + arXiv:2608.28482)
  - `bk204_abol_adaptive_bayesian_conformal_inference` (arXiv:2106.00170 + arXiv:2607.20239)
  - `bk205_credal_relative_likelihood_and_coherent_polytope` (arXiv:2505.22332 + 2503.16395 + 2412.02777)
"""

from __future__ import annotations

import numpy as np

from intelligence.kernels.alphaxiv_aggregation_credal_abol_aci_v34 import (
    bk200_prior_agnostic_log_odds_aggregator,
    bk201_projective_substitutes_extremizer,
    bk202_blackwell_calibrated_maxmin_lp_aggregator,
    bk203_curvature_matched_proper_scoring_and_dual_head,
    bk204_abol_adaptive_bayesian_conformal_inference,
    bk205_credal_relative_likelihood_and_coherent_polytope,
    write_phase73_v34_verification_bundle,
)


def test_bk200_bk201_bk202_robust_and_blackwell_forecast_aggregation():
    # BK-200: Prior-agnostic log-odds pool preserves 0.5 symmetry and respects unanimous >0.5 consensus
    pa_sym = bk200_prior_agnostic_log_odds_aggregator([0.5, 0.5, 0.5, 0.5])
    assert abs(pa_sym["p_prior_agnostic"] - 0.5) < 1e-9
    pa_pos = bk200_prior_agnostic_log_odds_aggregator([0.64, 0.66, 0.62, 0.68])
    assert 0.62 < pa_pos["p_prior_agnostic"] < 0.80
    assert pa_pos["theoretical_minimax_regret_bound"] < 0.0226

    # BK-201: Neyman-Roughgarden projective-substitutes extremizer moves consensus away from prior p0
    ex = bk201_projective_substitutes_extremizer([0.62, 0.64, 0.60, 0.63], prior_p0=0.50)
    assert ex["p_extremized"] > ex["linear_average"] > 0.50

    # BK-202: Blackwell calibrated LP/cone refinement weakly beats every single input expert on Brier
    rng = np.random.default_rng(2607)
    z1 = rng.normal(size=500)
    z2 = rng.normal(size=500)
    p_true = 1.0 / (1.0 + np.exp(-(0.8 * z1 + 0.8 * z2)))
    y = rng.binomial(1, p_true).astype(float)
    e1 = 1.0 / (1.0 + np.exp(-0.8 * z1))
    e2 = 1.0 / (1.0 + np.exp(-0.8 * z2))
    bw = bk202_blackwell_calibrated_maxmin_lp_aggregator(np.column_stack([e1, e2]), y)
    assert bw["agg_brier"] < min(bw["expert_briers"])
    assert bw["agg_ece_5bin"] < 0.035


def test_bk203_bk204_bk205_proper_scoring_abol_aci_and_credal_polytope():
    # BK-203: Curvature-matched proper scoring rule peaks near Sniper threshold and stays strictly proper
    sc = bk203_curvature_matched_proper_scoring_and_dual_head(
        y_true=[1.0, 0.0, 1.0, 1.0],
        p_brier_head=[0.66, 0.38, 0.62, 0.59],
        p_log_head=[0.63, 0.41, 0.60, 0.57],
    )
    assert sc["weight_at_sniper_threshold"] > sc["weight_at_extreme_tail"]
    assert len(sc["dual_head_probs"]) == 4

    # BK-204: ABOL-ACI adapts across a sharp mid-stream distribution shift and holds ~80% coverage
    rng = np.random.default_rng(2106)
    res_pre = rng.normal(0.0, 8.0, size=300)
    res_post = rng.normal(0.0, 16.0, size=300)
    abol = bk204_abol_adaptive_bayesian_conformal_inference(np.concatenate([res_pre, res_post]), alpha=0.20, warmup=100)
    assert 0.76 <= abol["oos_realized_coverage"] <= 0.84
    assert abol["post_shift_mean_radius"] > abol["pre_shift_mean_radius"] * 1.35

    # BK-205: Relative-likelihood credal set + Hess-Levine binary-KL coherent polytope projection
    # Deliberately feed incoherent beliefs: P(Home Win)=0.68, P(Away Win)=0.42 (sum=1.10!), P(Home -3.5)=0.72 > P(Home Win)!
    cr = bk205_credal_relative_likelihood_and_coherent_polytope(
        pillar_probs=[0.62, 0.64, 0.63, 0.65, 0.41],
        pillar_logliks=[-120.1, -119.8, -120.0, -119.9, -135.0],
        raw_event_beliefs={
            "home_win": 0.68,
            "away_win": 0.42,
            "home_cover_3_5": 0.72,
            "away_cover_3_5": 0.35,
        },
        rel_lik_alpha=0.10,
    )
    # Outlier pillar (-135.0 loglik) must be excluded from relative-likelihood credal set!
    assert cr["credal_lower"] >= 0.619
    assert cr["credal_upper"] <= 0.651
    assert cr["pre_projection_incoherence_bits"] > 0.005
    assert cr["post_projection_incoherence_bits"] == 0.0
    coh = cr["coherent_beliefs"]
    assert abs(coh["home_win"] + coh["away_win"] - 1.0) < 1e-8
    assert coh["home_cover_3_5"] <= coh["home_win"] + 1e-8

    bundle = write_phase73_v34_verification_bundle()
    assert bundle["status"] == "OK"
