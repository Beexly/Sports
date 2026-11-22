"""Upper copula capacity as printed in Côté & Wang arXiv:2611.25237 definition.

For two-dimensional convex sets the upper copula capacity equals the smaller of the two coordinate projection lengths.
Missing or invalid inputs, non-convex, or higher-dimensional -> null.
Does not score, mint, or write mind.jsonl.
Source: Benjamin Côté, Ruodu Wang, The upper copula capacity,
arXiv:2611.25237v1, https://arxiv.org/html/2611.25237v1
Opened 2026-11-21. Picks settled stay 0.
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


def upper_copula_capacity(proj1: Any, proj2: Any, convex_2d: Any = True) -> float | None:
    """Apply printed 2D convex case: min of projection lengths. Fail closed otherwise."""
    p1 = _finite(proj1)
    p2 = _finite(proj2)
    if p1 is None or p2 is None:
        return None
    if not (0.0 <= p1 <= 1.0 and 0.0 <= p2 <= 1.0):
        return None
    if convex_2d is not True:
        return None
    try:
        return min(p1, p2)
    except (ValueError, OverflowError):
        return None
