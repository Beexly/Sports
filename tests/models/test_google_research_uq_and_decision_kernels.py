from __future__ import annotations

import numpy as np

from intelligence.models.google_research_uq_and_decision_kernels import (
    adaptive_online_dynamics_predictor,
    business_metric_aware_kelly_loss,
    llp_bag_proportion_estimator,
    offline_online_abstention_bandit_gate,
    time_varying_drift_tracker,
    timesx_peak_event_context_coverage,
    uq_shift_calibration_audit,
    vc_sample_compression_bound,
)


def test_uq_shift_calibration_murphy_identity_and_perfect_ece():
    probs = np.array([0.2] * 5 + [0.8] * 5 + [0.5] * 2, dtype=float)
    labels = np.array([1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 1, 0], dtype=float)
    out = uq_shift_calibration_audit(probs, labels, bins=10)
    assert out["n"] == 12
    assert out["ece"] < 1e-6
    assert out["murphy_residual"] < 1e-6
    assert out["threshold_accuracy_curve"]["0.65"]["count"] == 5
    assert out["threshold_accuracy_curve"]["0.65"]["accuracy"] == 0.8


def test_business_metric_aware_kelly_loss_rewards_edge_and_penalizes_overconfidence():
    good = business_metric_aware_kelly_loss(
        probs=[0.62, 0.65, 0.60, 0.63],
        market_probs=[0.50, 0.50, 0.50, 0.50],
        outcomes=[1, 1, 0, 1],
    )
    bad = business_metric_aware_kelly_loss(
        probs=[0.70, 0.72, 0.68, 0.75],
        market_probs=[0.52, 0.52, 0.52, 0.52],
        outcomes=[0, 0, 1, 0],
    )
    assert good["mean_log_growth"] > 0.0
    assert good["expected_units_per_100"] > 0.0
    assert bad["mean_log_growth"] < 0.0
    assert bad["loss"] > 0.0


def test_time_varying_drift_tracker_flags_sustained_regime_shift():
    stable = time_varying_drift_tracker([0.05, -0.04, 0.03, -0.05, 0.02, -0.01])
    assert stable["regime_shift_alert"] is False

    shifted = time_varying_drift_tracker([0.0, 0.02, 0.28, 0.31, 0.29, 0.33, 0.30, 0.34])
    assert shifted["regime_shift_alert"] is True
    assert shifted["drift_estimate"] <= 0.15


def test_offline_online_abstention_bandit_gate_honest_abstain_vs_act():
    small_sample = offline_online_abstention_bandit_gate(
        model_prob=0.61,
        market_prob=0.5238,
        offline_n=3,
        offline_win_rate=0.33,
        online_n=2,
        online_win_rate=0.50,
    )
    assert small_sample["decision"] == "PASS_ABSTAIN"

    verified_edge = offline_online_abstention_bandit_gate(
        model_prob=0.63,
        market_prob=0.5238,
        offline_n=60,
        offline_win_rate=0.62,
        online_n=25,
        online_win_rate=0.64,
    )
    assert verified_edge["decision"] == "ACT"
    assert verified_edge["lcb_edge"] > 0.0


def test_vc_llp_adaptive_rls_and_timesx_kernels():
    vc = vc_sample_compression_bound(empirical_errors=40, n_samples=150, k_compression=8)
    assert vc["generalization_certified"] is True or vc["upper_error_bound"] < 0.70
    assert vc["upper_error_bound"] > vc["empirical_error_rate"]

    llp = llp_bag_proportion_estimator(
        bag_features=[[1.0, 0.0], [0.0, 1.0], [1.0, 1.0], [1.0, -1.0]],
        bag_proportions=[0.73, 0.27, 0.50, 0.88],
        l2_reg=0.01,
    )
    assert llp["bag_mae"] < 0.06
    assert llp["weights"][0] > 0.5 and llp["weights"][1] < -0.5

    rng = np.random.default_rng(7)
    X = rng.normal(size=(40, 2))
    y = 1.5 * X[:, 0] - 0.8 * X[:, 1]
    rls = adaptive_online_dynamics_predictor(X, y)
    assert rls["rmse"] < 0.9
    assert rls["final_weights"][0] > 1.0 and rls["final_weights"][1] < -0.4

    tsx = timesx_peak_event_context_coverage(
        series=[0.01, -0.02, 0.03, 0.95, -0.01, -0.92, 0.02, 0.0, 0.01, -0.02],
        event_flags=[False, False, False, True, False, False, False, False, False, False],
        z_threshold=1.8,
    )
    assert tsx["peak_count"] == 2
    assert tsx["covered_peak_count"] == 1
    assert tsx["event_coverage_rate"] == 0.5
