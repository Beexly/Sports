"""Laplace-smoothed empirical probability as printed in Watts arXiv:2611.10152.

p̂_Laplace = (k + 1) / (n + 2)
Missing, non-finite, k < 0, n < 0, or k > n -> null.
Does not score, mint, or write mind.jsonl.
Source: Kenny Watts, Modeling the Joint Distribution of Box Score Statistics: A Gaussian Copula Approach,
arXiv:2611.10152v2, https://arxiv.org/html/2611.10152v2 eq near (7).
Opened 2026-11-22. Picks settled stay 0.
Jensen-Shannon 63d5c908 stays held.
"""
from __future__ import annotations

import math
from typing import Any


def _finite(x: Any) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(v):
        return None
    return v


def laplace_smoothed_empirical(k: Any, n: Any) -> float | None:
    """Return (k + 1) / (n + 2) or None on invalid input."""
    kk = _finite(k)
    nn = _finite(n)
    if kk is None or nn is None:
        return None
    if kk < 0 or nn < 0 or kk > nn:
        return None
    denom = nn + 2.0
    if denom == 0:
        return None
    return (kk + 1.0) / denom
