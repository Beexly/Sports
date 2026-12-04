"""Elo expected score from Maitra et al. Empirical parameterization of the Elo Rating System, arXiv:2512.18013v1 printed E_1.

E_1 = 1 / (1 + 10^{(rating_2 - rating_1) / D})

Returns the expected score in (0,1) or None on empty, non-finite ratings, or D not positive finite.
Does not score picks or write mind. Lin 1991 held.
"""
from __future__ import annotations

import math
from typing import Optional


def elo_expected_score(rating1: float | None, rating2: float | None, D: float | None = 400.0) -> Optional[float]:
    """Return expected score for player 1, or None fail-closed."""
    if rating1 is None or rating2 is None or D is None:
        return None
    try:
        r1 = float(rating1)
        r2 = float(rating2)
        d = float(D)
        if not (math.isfinite(r1) and math.isfinite(r2) and math.isfinite(d) and d > 0.0):
            return None
        diff = (r2 - r1) / d
        # guard extreme exponents
        if abs(diff) > 20.0:  # 10**20 is already huge; further is non-finite risk
            return 1.0 if diff < 0 else 0.0
        exp_term = 10.0 ** diff
        if not math.isfinite(exp_term):
            return 1.0 if diff < 0 else 0.0
        e1 = 1.0 / (1.0 + exp_term)
        if not math.isfinite(e1):
            return None
        return float(e1)
    except (TypeError, ValueError, OverflowError):
        return None
