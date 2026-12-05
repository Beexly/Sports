"""NLED conditional CDF from Freitas et al. arXiv:2612.02727v1 printed equation (1).

F_{Y|X=x}(y) = F_{E|X=x}(y - M(x))

Returns the shifted residual CDF value or None on empty input, non-finite inputs, or parameters outside bounds.
Does not score picks or write mind. Lin 1991 held.
"""
from __future__ import annotations

import math
from typing import Optional, Callable


def nled_conditional_cdf(
    residual_cdf: Optional[Callable[[float], float]],
    y: float | None,
    m_x: float | None,
) -> Optional[float]:
    """Return F_Y|X=x(y) = residual_cdf(y - M(x)), or None fail-closed."""
    if residual_cdf is None or y is None or m_x is None:
        return None
    try:
        y_f = float(y)
        m_f = float(m_x)
        if not (math.isfinite(y_f) and math.isfinite(m_f)):
            return None
        residual = y_f - m_f
        if not math.isfinite(residual):
            return None
        # bound residual to avoid extreme CDF evaluation; printed form has no explicit bound, use finite check
        cdf_val = residual_cdf(residual)
        if not isinstance(cdf_val, (int, float)) or not math.isfinite(float(cdf_val)):
            return None
        cdf_f = float(cdf_val)
        if not (0.0 <= cdf_f <= 1.0):
            return None  # CDF must be in [0,1]
        return cdf_f
    except (TypeError, ValueError, OverflowError):
        return None
