import math
import pytest

from intelligence.calibration.disko_gelbrich_cvar_gate import (
    check_koopman_observable_health,
    convolve_ambiguity_radius,
    evaluate_disko_shift_gate,
    gelbrich_distance_sq,
    linear_transform_radius,
    worst_case_cvar_upper_loss,
)


def test_gelbrich_distance_sq_scalar_and_vector() -> None:
    assert gelbrich_distance_sq(0.5, 0.04, 0.5, 0.04) == pytest.approx(0.0)
    # (1.0 - 0.0)^2 + (sqrt(0.09) - sqrt(0.04))^2 = 1.0 + (0.3 - 0.2)^2 = 1.01
    assert gelbrich_distance_sq(1.0, 0.09, 0.0, 0.04) == pytest.approx(1.01)

    vec_dist = gelbrich_distance_sq([1.0, 2.0], [0.09, 0.16], [0.0, 2.0], [0.04, 0.25])
    # (1)^2 + 0 + (0.3 - 0.2)^2 + (0.4 - 0.5)^2 = 1.0 + 0.01 + 0.01 = 1.02
    assert vec_dist == pytest.approx(1.02)


def test_gelbrich_validation_errors() -> None:
    with pytest.raises(ValueError, match="same dimension"):
        gelbrich_distance_sq([0.0, 1.0], [0.1], [0.0, 1.0], [0.1, 0.1])
    with pytest.raises(ValueError, match=">= 0"):
        gelbrich_distance_sq(0.0, -0.01, 0.0, 0.1)
    with pytest.raises(ValueError, match="finite"):
        convolve_ambiguity_radius(float("inf"), 0.01)
    with pytest.raises(ValueError, match="finite"):
        worst_case_cvar_upper_loss(float("nan"), 0.03, 0.0, 0.10)


def test_convolve_and_linear_transform_radius() -> None:
    assert convolve_ambiguity_radius(0.0, 0.0) == pytest.approx(0.0)
    assert convolve_ambiguity_radius(0.04, 0.09) == pytest.approx((0.2 + 0.3) ** 2)
    assert linear_transform_radius(0.25, 1.44) == pytest.approx(0.36)


def test_worst_case_cvar_upper_loss() -> None:
    bound = worst_case_cvar_upper_loss(mean_loss=0.40, std_loss=0.03, rho_radius=0.0, delta=0.10)
    assert bound == pytest.approx(0.40 + math.sqrt(9.0) * 0.03)

    shifted = worst_case_cvar_upper_loss(mean_loss=0.40, std_loss=0.03, rho_radius=0.0016, delta=0.10)
    assert shifted == pytest.approx(0.40 + 3.0 * 0.03 + math.sqrt(0.0016 / 0.10))

    with pytest.raises(ValueError, match="strictly in \\(0, 1\\)"):
        worst_case_cvar_upper_loss(0.4, 0.03, 0.0, 1.0)


def test_koopman_observable_health_healthy_collapsed_and_unstable() -> None:
    healthy = check_koopman_observable_health([0.08, 0.12, 0.25], spectral_radius=0.95)
    assert healthy["healthy"] is True
    assert healthy["collapsed_count"] == 0
    assert healthy["l_var"] == pytest.approx(0.0)
    assert healthy["l_stab"] == pytest.approx(0.0)

    collapsed = check_koopman_observable_health([0.01, 0.10], spectral_radius=0.90, kappa_min=0.05)
    assert collapsed["healthy"] is False
    assert collapsed["collapsed_count"] == 1
    assert collapsed["l_var"] == pytest.approx(((0.05 - 0.01) ** 2) / 2.0)

    unstable = check_koopman_observable_health([0.10, 0.20], spectral_radius=1.03, stability_eps=0.02)
    assert unstable["healthy"] is False
    assert unstable["l_stab"] == pytest.approx((1.03 - 0.98) ** 2)


def test_evaluate_disko_shift_gate_clear_vs_tnf_shock() -> None:
    baseline = evaluate_disko_shift_gate(
        nominal_win_prob=0.60,
        prob_std=0.015,
        market_breakeven=0.5238,
        rho_initial=0.0,
        rho_disturbance=0.0,
        delta=0.10,
        min_buffer=0.015,
    )
    assert baseline["status"] == "CLEAR"
    assert baseline["worst_case_prob_lower"] == pytest.approx(0.555)
    assert baseline["margin_over_breakeven"] > 0.015

    tnf_shock = evaluate_disko_shift_gate(
        nominal_win_prob=0.60,
        prob_std=0.015,
        market_breakeven=0.5238,
        rho_initial=0.0002,
        rho_disturbance=0.0004,
        delta=0.10,
        min_buffer=0.015,
    )
    assert tnf_shock["status"] == "PASS_DISTRIBUTION_SHIFT"
    assert tnf_shock["rho_total"] == pytest.approx((math.sqrt(0.0002) + math.sqrt(0.0004)) ** 2)
    assert tnf_shock["worst_case_prob_lower"] == pytest.approx(
        1.0 - (0.40 + 3.0 * 0.015 + math.sqrt(tnf_shock["rho_total"] / 0.10))
    )
    assert tnf_shock["worst_case_prob_lower"] < tnf_shock["required_prob"]
