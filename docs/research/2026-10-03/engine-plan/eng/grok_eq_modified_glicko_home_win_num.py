"""Modified Glicko home-win numerator from Shelopugin & Sirotkin, arXiv:2611.15378v1 printed equation (10).

num = exp( θ_i + x_ij * (α_crowd + α_logistic + α_1 * (θ_i + θ_j)/2 + α_2 * g_ij ) )

Returns the numerator (positive finite) or None on empty, non-finite inputs, venue not in {-1,0,1}, or non-positive D-scale bounds.
Does not score picks or write mind. Lin 1991 held.
"""
from __future__ import annotations

import math
from typing import Optional


def modified_glicko_home_win_num(
    theta_i: float | None,
    theta_j: float | None,
    x_ij: float | None,
    alpha_crowd: float | None,
    alpha_logistic: float | None,
    alpha1: float | None,
    alpha2: float | None,
    g_ij: float | None,
) -> Optional[float]:
    """Return home-win numerator of printed eq (10), or None fail-closed."""
    if any(v is None for v in (theta_i, theta_j, x_ij, alpha_crowd, alpha_logistic, alpha1, alpha2, g_ij)):
        return None
    try:
        ti = float(theta_i)
        tj = float(theta_j)
        x = float(x_ij)
        ac = float(alpha_crowd)
        al = float(alpha_logistic)
        a1 = float(alpha1)
        a2 = float(alpha2)
        g = float(g_ij)
        if not all(math.isfinite(v) for v in (ti, tj, x, ac, al, a1, a2, g)):
            return None
        if x not in (-1.0, 0.0, 1.0):
            return None
        # printed bound: ratings finite; g clipped in paper but we guard extreme
        if abs(ti) > 1e6 or abs(tj) > 1e6 or abs(g) > 1e4:
            return None
        inner = ac + al + a1 * (ti + tj) / 2.0 + a2 * g
        if not math.isfinite(inner):
            return None
        exponent = ti + x * inner
        if abs(exponent) > 700.0:  # exp overflow guard
            return None
        num = math.exp(exponent)
        if not math.isfinite(num) or num <= 0.0:
            return None
        return float(num)
    except (TypeError, ValueError, OverflowError):
        return None
