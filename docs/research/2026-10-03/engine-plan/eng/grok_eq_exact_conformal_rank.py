"""Exact conformal quantile rank as printed in Manokhin, arXiv:2611.36063v1 §3.1.

k = ceil( (n+1) * (1 - alpha) ) computed in exact rational arithmetic.
Returns the rank k (1-based), or None on fail-closed.
Does not score or write mind. Lin 1991 held.
"""
from __future__ import annotations

from fractions import Fraction
import math
from typing import Optional


def exact_conformal_rank(n: int | None, alpha: float | None) -> Optional[int]:
    """Return the exact 1-based rank k = ceil((n+1)*(1-alpha)) or None."""
    if not isinstance(n, int) or not isinstance(alpha, (int, float)):
        return None
    try:
        if n < 0:
            return None
        a = float(alpha)
        if not (math.isfinite(a) and 0.0 < a < 1.0):
            return None
        alpha_frac = Fraction(repr(a)).limit_denominator(1000000)
        if not (0 < alpha_frac < 1):
            return None
        product = Fraction(n + 1) * (1 - alpha_frac)
        # integer ceiling
        num = product.numerator
        den = product.denominator
        k = (num + den - 1) // den
        if k < 1 or k > n:
            return None
        return int(k)
    except (TypeError, ValueError, OverflowError, ZeroDivisionError):
        return None
