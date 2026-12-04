"""Offline unit tests for GSE Combine Flexibility, Asymmetry, Injury-Type & Cognitive Engine."""

from __future__ import annotations

import math

import pytest

from scripts.ops.gse_combine_flexibility_injury_cognitive_engine import (
    INJURY_CATEGORIES,
    compute_cognitive_processing_residual,
    compute_flexibility_and_asymmetry,
    compute_signed_kinematics,
    predict_injury_hazard_profile,
    score_prospect_intelligence_rubric,
)


def _make_turn_drill_frames(*, asym_right_slowdown: float = 1.0) -> list[dict[str, float]]:
    """Build synthetic 10 Hz frames with stationary warm-up, left turn, and right turn."""
    frames: list[dict[str, float]] = [
        {"s": 0.1, "dir": 90.0},
        {"s": 0.2, "dir": 90.0},
    ]
    # Accelerate forward
    for i in range(6):
        frames.append({"s": 2.0 + 0.9 * i, "dir": 90.0})
    # Left curve (increasing angle, positive omega)
    for i in range(6):
        frames.append({"s": 6.4 - 0.15 * i, "dir": (90.0 + 18.0 * (i + 1)) % 360.0})
    # Straight deceleration
    for i in range(4):
        frames.append({"s": 5.5 - 0.6 * i, "dir": 198.0})
    # Right curve (decreasing angle, negative omega; optionally degraded on right side)
    for i in range(6):
        spd = (6.4 - 0.15 * i) * asym_right_slowdown
        step_deg = 18.0 * (0.45 if asym_right_slowdown < 0.8 else 1.0)
        frames.append({"s": spd, "dir": (198.0 - step_deg * (i + 1)) % 360.0})
    return frames


def test_signed_kinematics_recovers_negative_deceleration_and_wraps_360() -> None:
    frames = [
        {"s": 0.2, "dir": 355.0},
        {"s": 5.0, "dir": 355.0},
        {"s": 4.2, "dir": 5.0},  # +10 deg wrap across 0, -0.8 yd/s -> -8.0 yd/s^2
    ]
    kin = compute_signed_kinematics(frames)
    assert len(kin) == 2  # trimmed stationary s=0.2 frame
    assert kin[1]["a_long"] == pytest.approx(-8.0, abs=1e-3)
    assert kin[1]["omega"] == pytest.approx(math.radians(10.0) / 0.1, abs=1e-3)


def test_flexibility_and_asymmetry_detect_unilateral_deficit() -> None:
    sym = compute_flexibility_and_asymmetry(_make_turn_drill_frames(asym_right_slowdown=1.0), weight_lbs=220.0)
    asym = compute_flexibility_and_asymmetry(_make_turn_drill_frames(asym_right_slowdown=0.65), weight_lbs=220.0)

    assert 0.0 <= sym["flexibility_score"] <= 100.0
    assert 0.0 <= asym["flexibility_score"] <= 100.0
    assert sym["bilateral_asymmetry_pct"] < 3.0
    assert asym["bilateral_asymmetry_pct"] > 15.0
    assert asym["asymmetry_alert_tier"] == "HIGH"
    assert asym["flexibility_score"] < sym["flexibility_score"]
    assert sym["eccentric_braking_load_index"] > 0.0


def test_injury_hazard_competing_risks_normalize_and_respond_to_history() -> None:
    low_risk = predict_injury_hazard_profile(
        flexibility_score=84.0,
        bilateral_asymmetry_pct=3.5,
        eccentric_braking_load_index=4.2,
        hs_prior_injuries=0,
        college_prior_injuries=0,
        position_group="WR",
    )
    knee_risk = predict_injury_hazard_profile(
        flexibility_score=44.0,
        bilateral_asymmetry_pct=19.0,
        eccentric_braking_load_index=9.5,
        hs_prior_injuries=1,
        college_prior_injuries=2,
        prior_knee_flag=True,
        position_group="WR",
    )
    soft_risk = predict_injury_hazard_profile(
        flexibility_score=42.0,
        bilateral_asymmetry_pct=4.0,
        eccentric_braking_load_index=9.0,
        college_prior_injuries=2,
        prior_soft_tissue_flag=True,
        position_group="WR",
    )

    assert low_risk["overall_injury_risk_prob"] < knee_risk["overall_injury_risk_prob"]
    assert sum(knee_risk["conditional_type_shares"].values()) == pytest.approx(1.0, abs=1e-3)
    assert set(knee_risk["conditional_type_shares"].keys()) == set(INJURY_CATEGORIES)
    assert knee_risk["primary_predicted_category"] == "knee_noncontact_decel"
    assert soft_risk["primary_predicted_category"] == "hamstring_soft_tissue"


def test_cognitive_residual_and_gpii_rubric() -> None:
    high_iq = compute_cognitive_processing_residual(
        high_entropy_perf_z=1.35,
        low_entropy_perf_z=0.40,
        physical_combine_z=0.10,
    )
    low_iq = compute_cognitive_processing_residual(
        high_entropy_perf_z=-0.90,
        low_entropy_perf_z=0.80,
        physical_combine_z=1.50,
    )
    assert high_iq["cpae_score"] > 75.0
    assert low_iq["cpae_score"] < 25.0

    rubric = score_prospect_intelligence_rubric(
        technical_iq_0_100=88.0,
        ambiguity_decision_speed_0_100=84.0,
        contract_media_maturity_0_100=79.0,
        work_ethic_consistency_0_100=91.0,
        scouting_polarity_z=0.75,
    )
    assert 80.0 <= rubric["gpii_score"] <= 100.0
    assert rubric["tier"] == "ELITE"
