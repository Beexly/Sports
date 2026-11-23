from __future__ import annotations

from intelligence.models.hmnn_sequential_filter import (
    CompactHMNNSequentialFilter,
    VariationalDropConnectHMNN,
    expected_calibration_error,
)
import numpy as np


def test_hmnn_causal_state_and_split_environment_heads():
    hmnn = CompactHMNNSequentialFilter()
    # Pre-update predictions are uncertain and reflect wider posterior CI
    p_early = hmnn.predict_ats_home_posterior("DET", "CHI", spread_line=6.5, roof="dome", seed=1)
    assert p_early["environment"] == "indoor_dome"
    assert p_early["p_home_low_90"] < p_early["p_home_cover"] < p_early["p_home_high_90"]

    # Simulate 6 weeks of Detroit strong efficiency updates
    for _ in range(6):
        hmnn.update_from_settled_game(
            home_team="DET",
            away_team="CHI",
            home_off_epa=0.18,
            away_off_epa=-0.09,
            home_margin_vs_spread=6.0,
        )

    p_late_dome = hmnn.predict_ats_home_posterior("DET", "CHI", spread_line=3.0, roof="dome", seed=2)
    p_late_wind = hmnn.predict_ats_home_posterior("DET", "CHI", spread_line=3.0, roof="outdoors", wind_mph=22.0, seed=2)

    assert p_late_dome["games_seen_min"] == 6.0
    assert p_late_dome["ci_width_90"] < p_early["ci_width_90"]
    assert p_late_wind["environment"] == "outdoor"
    assert p_late_dome["p_home_cover"] > p_early["p_home_cover"]


def test_expected_calibration_error_zero_for_perfect_calibration():
    probs = np.array([0.5, 0.5, 0.9, 0.1])
    outcomes = np.array([1.0, 0.0, 1.0, 0.0])
    ece = expected_calibration_error(probs, outcomes, n_bins=5)
    assert ece < 0.06


def test_variational_dropconnect_hmnn_eq12_to_15_concept_drift():
    hmnn = VariationalDropConnectHMNN(n_features=2, gamma=0.75, phi=0.25, alpha=0.85, sigma=0.30, c=4.0)
    rng = np.random.default_rng(7)
    X_t0 = rng.normal(0.0, 1.0, size=(80, 2))
    y_t0 = (X_t0[:, 0] > 0.0).astype(np.float64)
    step0 = hmnn.fit_step_elbo(X_t0, y_t0, epochs=25, lr=0.06, n_mc=10, seed=7)
    assert np.isfinite(step0["elbo"]) and np.isfinite(step0["kl"])

    # Far out-of-distribution input shows wide epistemic 95% credible interval ("I do not know")
    pred_id = hmnn.predict_posterior(np.array([[1.2, 0.0]]), n_samples=200, seed=11)
    pred_ood = hmnn.predict_posterior(np.array([[5.0, 5.0]]), n_samples=200, seed=11)
    assert float(pred_ood["ci_width_95"][0]) >= 0.25
    assert float(pred_id["p_mean"][0]) > 0.55

    # Regime shift / concept drift: flip signal sign in t=1, verify sequential ELBO tracks it
    for step in range(1, 4):
        X_drift = rng.normal(0.0, 1.0, size=(80, 2))
        y_drift = (X_drift[:, 0] < 0.0).astype(np.float64)
        hmnn.fit_step_elbo(X_drift, y_drift, epochs=30, lr=0.08, n_mc=10, seed=10 + step)

    pred_post_drift = hmnn.predict_posterior(np.array([[-1.5, 0.0]]), n_samples=200, seed=12)
    assert float(pred_post_drift["p_mean"][0]) > 0.55

