from __future__ import annotations

import numpy as np
from intelligence.models.ocr_extracted_physics_and_trench_equations import (
    aerodynamic_drag_and_weather_suppression,
    asymmetric_pinball_conformal_score,
    buffer_free_continual_gate,
    conformal_ess_abstain_gate,
    conformal_mahalanobis_whitening,
    dfl_dfs_sharpe_lineup_score,
    fit_opponent_adjusted_pass_rush_ridge,
    ghost_yac_and_coverage_disguise_delta,
    referee_crew_tempo_penalty_adjustment,
    short_week_prony_fatigue_decay,
    step_and_turn_kinematics,
)


def test_conformal_whitening_decorrelates_and_scores_residuals():
    rng = np.random.default_rng(123)
    X_hist = rng.normal(0.0, 1.0, size=(50, 4))
    X_hist[:, 1] = 2.0 * X_hist[:, 0] + rng.normal(0.0, 0.2, size=50)
    Z_h, Z_t = conformal_mahalanobis_whitening(X_hist, X_hist[:5], gamma=1e-4)
    assert Z_h.shape == (50, 4)
    assert Z_t.shape == (5, 4)
    cov = np.cov(Z_h, rowvar=False)
    assert np.allclose(np.diag(cov), 1.0, atol=0.1)

    scores = asymmetric_pinball_conformal_score(
        np.array([1.0, 5.0]), np.array([2.0, 2.0]), np.array([4.0, 4.0]), np.array([2.0, 1.0])
    )
    assert np.allclose(scores, [0.5, 1.0])


def test_opponent_adjusted_ridge_identifies_strong_pass_rush():
    # Team A dominates pass rush (allows little, forces high pressure) vs C and D
    matchups = [
        ("C", "A", 0.48),
        ("D", "A", 0.50),
        ("A", "C", 0.14),
        ("A", "D", 0.16),
        ("C", "D", 0.28),
        ("D", "C", 0.26),
    ]
    ratings = fit_opponent_adjusted_pass_rush_ridge(matchups, l2_alpha=1.0)
    assert ratings["A"][0] > ratings["C"][0]  # A stronger pass protection
    assert ratings["A"][1] > ratings["C"][1]  # A stronger pass rush


def test_aerodynamic_drag_and_kinematics_and_dfl():
    dome = aerodynamic_drag_and_weather_suppression(temp_f=15.0, wind_mph=28.0, roof="dome")
    assert dome["indoor_neutral"] == 1.0 and dome["passing_suppression_index"] == 0.0

    windy = aerodynamic_drag_and_weather_suppression(temp_f=22.0, wind_mph=22.0, roof="outdoors", yaw_deg=60.0, precip_inch=0.1)
    assert windy["passing_suppression_index"] > 0.45
    assert windy["kicking_difficulty_index"] > 0.55
    assert windy["expected_total_drop_pts"] < -4.0

    kin = step_and_turn_kinematics(np.array([0.0, 2.0, 2.0]), np.array([0.0, 0.0, 3.0]))
    assert abs(kin["max_turn_rad"] - 1.5708) < 0.05

    assert ghost_yac_and_coverage_disguise_delta(0.25, 0.05, 4.0) > 0.10
    blended = buffer_free_continual_gate(np.array([1.0, 0.0]), np.array([0.0, 1.0]), gate_strength=0.25)
    assert np.allclose(blended, [0.75, 0.25])

    sharpe = dfl_dfs_sharpe_lineup_score(
        np.array([22.0, 16.0]), np.array([[16.0, 4.0], [4.0, 9.0]]), np.array([0.25, 0.10]), np.array([1.0, 1.0])
    )
    assert sharpe > 36.0


def test_short_week_prony_ess_abstain_and_ref_guard():
    # Home on 10 days rest vs away on 4-day Thanksgiving short week
    prony = short_week_prony_fatigue_decay(rest_days_home=10.0, rest_days_away=4.0, is_divisional=False)
    assert prony["short_week_flag"] == 1.0
    assert prony["away_fatigue"] > prony["home_fatigue"]
    assert prony["rest_fatigue_edge"] > 0.0

    # Concentrated weights trigger ESS_ABSTAIN (> 12.42)
    spiky = np.zeros(100)
    spiky[0] = 1.0
    gate_spiky = conformal_ess_abstain_gate(spiky, max_concentration=12.42)
    assert gate_spiky["abstain"] is True
    assert gate_spiky["state"] == "ESS_ABSTAIN"

    uniform = np.ones(50)
    gate_ok = conformal_ess_abstain_gate(uniform, max_concentration=12.42)
    assert gate_ok["abstain"] is False
    assert gate_ok["state"] == "ACTIVE"

    ref_empty = referee_crew_tempo_penalty_adjustment()
    assert ref_empty["status"] == "HONEST_EMPTY_UNPOSTED_PREGAME"
    assert ref_empty["delta_total_pts"] == 0.0

    ref_high = referee_crew_tempo_penalty_adjustment("Shawn Hochuli", 16.5)
    assert ref_high["status"] == "POSTED"
    assert ref_high["delta_total_pts"] < 0.0
