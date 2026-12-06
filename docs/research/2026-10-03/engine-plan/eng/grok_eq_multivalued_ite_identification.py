"""Identification of potential outcome distributions under multivalued treatments from Ge, Li & Zhao arXiv:2611.32182v1 printed equation (1).

P(Y(a) | X, T=t) = P(Y(a) | X, T=a) = P(Y(a) | X)

Returns a boolean indicator of identification holding under the printed equality, or None on empty input, non-finite input, or parameters outside bounds.
Does not score picks or write mind. Lin 1991 held.
"""
from __future__ import annotations

import math
from typing import Optional


def multivalued_ite_identification(
    p_y_given_x_t: Optional[float],
    p_y_given_x_a: Optional[float],
    p_y_given_x: Optional[float],
    tolerance: float = 1e-8,
) -> Optional[bool]:
    """Return True if the printed identification equality holds within tolerance, else None fail-closed.

    p_y_given_x_t: P(Y(a) | X, T=t)
    p_y_given_x_a: P(Y(a) | X, T=a)
    p_y_given_x: P(Y(a) | X)
    """
    if any(v is None for v in (p_y_given_x_t, p_y_given_x_a, p_y_given_x)):
        return None
    try:
        vals = [float(v) for v in (p_y_given_x_t, p_y_given_x_a, p_y_given_x)]
        if any(not math.isfinite(v) for v in vals):
            return None
        if any(v < 0.0 or v > 1.0 for v in vals):
            return None
        if not math.isfinite(tolerance) or tolerance < 0.0 or tolerance > 0.1:
            return None
        # check equality within tolerance
        if abs(vals[0] - vals[1]) > tolerance or abs(vals[1] - vals[2]) > tolerance:
            return False
        return True
    except (TypeError, ValueError):
        return None
