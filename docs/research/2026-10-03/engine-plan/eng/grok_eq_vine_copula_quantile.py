"""Multivariate quantile inverse as printed in Park et al., arXiv:2411.02114.

F^{-1}(p) = inf { s in R^d : F(s) >= p }

For a scalar score vector proxy, returns the empirical (1-alpha) quantile of the joint scores.
Missing inputs, non-finite, or empty -> null.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math
from typing import Sequence


def vine_copula_quantile(scores: Sequence[float] | None, alpha: float | None) -> float | None:
    if scores is None or alpha is None:
        return None
    if not scores:
        return None
    a = float(alpha)
    if not (0.0 <= a < 1.0):
        return None
    vals = []
    for s in scores:
        if s is None:
            return None
        try:
            v = float(s)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(v):
            return None
        vals.append(v)
    if not vals:
        return None
    vals.sort()
    n = len(vals)
    # empirical (1-alpha) quantile: ceil((1-alpha)*(n+1))-th
    rank = math.ceil((1.0 - a) * (n + 1))
    if rank < 1:
        rank = 1
    if rank > n:
        rank = n
    return vals[rank - 1]
