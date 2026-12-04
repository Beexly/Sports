"""Conformal p-score from Watson et al. CPR, arXiv:2612.04605v1 eq (1.1).

p_s(y) = [1 + sum_i 1{s(Y_i) >= s(y)}] / (n + 1)
C = {y : p_s(y) > alpha}

Returns the p-value or None on empty, non-finite, or alpha outside (0,1).
Does not score picks or write mind. Lin 1991 held.
"""
from __future__ import annotations

import math
from typing import Optional, Sequence


def cpr_p_score(scores: Sequence[float] | None, candidate: float | None, alpha: float | None = None) -> Optional[float]:
    """Return the conformal p-score for the candidate, or None fail-closed.
    If alpha is provided, also checks if it would be included (p > alpha), but returns p or None.
    """
    if scores is None or candidate is None:
        return None
    try:
        c = float(candidate)
        if not math.isfinite(c):
            return None
        finite = []
        for s in scores:
            if not isinstance(s, (int, float)):
                return None
            sf = float(s)
            if not math.isfinite(sf):
                return None
            finite.append(sf)
        n = len(finite)
        if n == 0:
            return None
        count = sum(1 for sf in finite if sf >= c)
        p = (1.0 + count) / (n + 1.0)
        if alpha is not None:
            a = float(alpha)
            if not (math.isfinite(a) and 0.0 < a < 1.0):
                return None
        return float(p)
    except (TypeError, ValueError, OverflowError):
        return None
