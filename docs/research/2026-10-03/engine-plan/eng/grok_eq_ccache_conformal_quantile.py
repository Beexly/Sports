"""Timestep-wise conformal quantile correction from Wu et al. CCache, arXiv:2611.37574v1 eq (8).

q_{t,1-alpha} = the ceil((1-alpha)*(N+1))-th smallest value in S_t
where S_t = {E_{i,t}} union {+inf}.

Returns the quantile or None on empty, non-finite, or alpha outside (0,1).
Does not score or write mind. Lin 1991 held.
"""
from __future__ import annotations

import math
from typing import Optional, Sequence


def ccache_conformal_quantile(scores: Sequence[float] | None, alpha: float | None) -> Optional[float]:
    """Return the (ceil((1-alpha)*(N+1)))-th smallest score, or None fail-closed."""
    if scores is None or not isinstance(alpha, (int, float)):
        return None
    try:
        a = float(alpha)
        if not (math.isfinite(a) and 0.0 < a < 1.0):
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
        # include the +inf sentinel as printed
        # rank is 1-based index into sorted ascending
        rank = math.ceil((1.0 - a) * (n + 1))
        if rank < 1 or rank > n + 1:
            return None
        sorted_scores = sorted(finite)
        if rank == n + 1:
            return float("inf")
        return float(sorted_scores[rank - 1])
    except (TypeError, ValueError, OverflowError):
        return None
