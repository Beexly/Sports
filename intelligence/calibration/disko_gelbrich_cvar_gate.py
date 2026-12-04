"""
Pure-Python DiSKO-inspired Gelbrich ambiguity propagation, CVaR tail loss bound,
Koopman observable health checks, and distribution-shift calibration gate.

Reference: Moustroufis & Tsiotras, "DiSKO: Distribution Steering for Nonlinear
Systems using the Koopman Operator" (arXiv:2611.17301).
"""

from __future__ import annotations

import math
from typing import Any, Sequence


NumberOrVector = float | Sequence[float]


def _to_vector(val: NumberOrVector, name: str) -> list[float]:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        f = float(val)
        if not math.isfinite(f):
            raise ValueError(f"{name} must be finite (got {val})")
        return [f]
    if isinstance(val, (str, bytes)):
        raise ValueError(f"{name} must be numeric or a sequence of floats")
    vec = [float(x) for x in val]
    if not vec:
        raise ValueError(f"{name} must not be empty")
    for idx, x in enumerate(vec):
        if not math.isfinite(x):
            raise ValueError(f"{name}[{idx}] must be finite (got {x})")
    return vec


def _validate_non_negative(value: float, name: str) -> float:
    v = float(value)
    if not math.isfinite(v) or v < 0.0:
        raise ValueError(f"{name} must be finite and >= 0 (got {value})")
    return v


def gelbrich_distance_sq(
    mu_a: NumberOrVector,
    var_a: NumberOrVector,
    mu_b: NumberOrVector,
    var_b: NumberOrVector,
) -> float:
    """
    Squared Gelbrich distance between two axis-aligned distributions:
    ||mu_a - mu_b||_2^2 + sum_i (sqrt(var_a_i) - sqrt(var_b_i))^2.
    """
    m_a = _to_vector(mu_a, "mu_a")
    v_a = _to_vector(var_a, "var_a")
    m_b = _to_vector(mu_b, "mu_b")
    v_b = _to_vector(var_b, "var_b")

    dim = len(m_a)
    if not (len(v_a) == dim and len(m_b) == dim and len(v_b) == dim):
        raise ValueError("mu_a, var_a, mu_b, and var_b must share the same dimension")

    mean_sq = 0.0
    cov_sq = 0.0
    for idx in range(dim):
        va = _validate_non_negative(v_a[idx], f"var_a[{idx}]")
        vb = _validate_non_negative(v_b[idx], f"var_b[{idx}]")
        mean_sq += (m_a[idx] - m_b[idx]) ** 2
        cov_sq += (math.sqrt(va) - math.sqrt(vb)) ** 2
    return mean_sq + cov_sq


def convolve_ambiguity_radius(rho_initial: float, rho_disturbance: float) -> float:
    """
    Subadditive Gelbrich ambiguity propagation across independent uncertainty sources:
    rho_next = (sqrt(rho_initial) + sqrt(rho_disturbance))^2.
    """
    ri = _validate_non_negative(rho_initial, "rho_initial")
    rd = _validate_non_negative(rho_disturbance, "rho_disturbance")
    return (math.sqrt(ri) + math.sqrt(rd)) ** 2


def linear_transform_radius(rho: float, spectral_norm_sq: float) -> float:
    """
    Propagate a squared Wasserstein/Gelbrich radius through a linear Koopman pushforward A:
    rho_out = ||A||_2^2 * rho = spectral_norm_sq * rho.
    """
    r = _validate_non_negative(rho, "rho")
    s = _validate_non_negative(spectral_norm_sq, "spectral_norm_sq")
    return s * r


def worst_case_cvar_upper_loss(
    mean_loss: float,
    std_loss: float,
    rho_radius: float,
    delta: float,
) -> float:
    """
    Distributionally robust CVaR_delta upper bound under squared Gelbrich radius rho:
    mean_loss + sqrt((1 - delta) / delta) * std_loss + sqrt(rho_radius / delta).
    """
    ml = float(mean_loss)
    if not math.isfinite(ml):
        raise ValueError(f"mean_loss must be finite (got {mean_loss})")
    sl = _validate_non_negative(std_loss, "std_loss")
    rr = _validate_non_negative(rho_radius, "rho_radius")
    d = float(delta)
    if not math.isfinite(d) or d <= 0.0 or d >= 1.0:
        raise ValueError(f"delta must lie strictly in (0, 1) (got {delta})")

    tail_coeff = math.sqrt((1.0 - d) / d)
    shift_penalty = math.sqrt(rr / d)
    return ml + tail_coeff * sl + shift_penalty


def check_koopman_observable_health(
    observable_variances: Sequence[float],
    spectral_radius: float,
    kappa_min: float = 0.05,
    stability_eps: float = 0.02,
) -> dict[str, Any]:
    """
    Evaluate DiSKO regularization health for learned lifted Koopman observables:
    - L_var: penalizes observable dimensions collapsing below kappa_min.
    - L_stab: penalizes operator spectral radius exceeding (1 - stability_eps).
    """
    vars_list = _to_vector(observable_variances, "observable_variances")
    sr = _validate_non_negative(spectral_radius, "spectral_radius")
    km = float(kappa_min)
    if not math.isfinite(km) or km <= 0.0:
        raise ValueError(f"kappa_min must be finite and > 0 (got {kappa_min})")
    se = _validate_non_negative(stability_eps, "stability_eps")
    if se >= 1.0:
        raise ValueError(f"stability_eps must be < 1 (got {stability_eps})")

    collapsed_count = 0
    var_loss_sum = 0.0
    min_var = float("inf")
    for idx, v_raw in enumerate(vars_list):
        v = _validate_non_negative(v_raw, f"observable_variances[{idx}]")
        if v < min_var:
            min_var = v
        if v < km:
            collapsed_count += 1
            var_loss_sum += (km - v) ** 2

    stability_limit = 1.0 - se
    l_var = var_loss_sum / float(len(vars_list))
    l_stab = max(0.0, sr - stability_limit) ** 2
    healthy = (collapsed_count == 0) and (sr <= stability_limit)

    return {
        "l_var": l_var,
        "l_stab": l_stab,
        "collapsed_count": collapsed_count,
        "healthy": healthy,
        "min_variance": min_var,
        "spectral_radius": sr,
        "stability_limit": stability_limit,
    }


def evaluate_disko_shift_gate(
    nominal_win_prob: float,
    prob_std: float,
    market_breakeven: float,
    rho_initial: float,
    rho_disturbance: float,
    delta: float = 0.10,
    min_buffer: float = 0.015,
) -> dict[str, Any]:
    """
    Evaluate whether a candidate pick clears market breakeven + safety buffer
    under propagated Gelbrich ambiguity (initial state shift + environmental shock).
    """
    p = float(nominal_win_prob)
    be = float(market_breakeven)
    if not math.isfinite(p) or p <= 0.0 or p >= 1.0:
        raise ValueError(f"nominal_win_prob must lie strictly in (0, 1) (got {nominal_win_prob})")
    if not math.isfinite(be) or be <= 0.0 or be >= 1.0:
        raise ValueError(f"market_breakeven must lie strictly in (0, 1) (got {market_breakeven})")

    sd = _validate_non_negative(prob_std, "prob_std")
    buf = _validate_non_negative(min_buffer, "min_buffer")

    rho_total = convolve_ambiguity_radius(rho_initial, rho_disturbance)
    mean_loss = 1.0 - p
    worst_loss = min(1.0, worst_case_cvar_upper_loss(mean_loss, sd, rho_total, delta))
    worst_case_prob_lower = max(0.0, 1.0 - worst_loss)
    required_prob = be + buf
    margin_over_breakeven = worst_case_prob_lower - be
    status = "CLEAR" if worst_case_prob_lower >= required_prob else "PASS_DISTRIBUTION_SHIFT"

    return {
        "status": status,
        "rho_total": rho_total,
        "worst_case_prob_lower": worst_case_prob_lower,
        "required_prob": required_prob,
        "margin_over_breakeven": margin_over_breakeven,
    }
