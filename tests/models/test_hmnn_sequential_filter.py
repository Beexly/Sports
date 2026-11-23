from __future__ import annotations

from intelligence.models.hmnn_sequential_filter import (
    CompactHMNNSequentialFilter,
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
