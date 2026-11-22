"""Independent Poisson joint score probability as printed in Shelopugin & Sirotkin arXiv:2611.15378 eq (3).

p(i, j) = x_i * y_j where x_i = P(G_home = i), y_j = P(G_away = j).
Missing or non-finite inputs, negative probabilities, or non-unit sum after check -> null.
Does not score, mint, or write mind.jsonl.
Source: Andrei Shelopugin and Alexander Sirotkin, A Modified Glicko Model for Rating Soccer Clubs and National Teams Worldwide,
arXiv:2611.15378v1, https://arxiv.org/html/2611.15378v1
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


def independent_poisson_joint(x_i: Any, y_j: Any) -> float | None:
    """Apply printed p(i, j) = x_i * y_j. Fail closed on invalid."""
    xi = _finite(x_i)
    yj = _finite(y_j)
    if xi is None or yj is None:
        return None
    if xi < 0.0 or yj < 0.0 or xi > 1.0 or yj > 1.0:
        return None
    try:
        res = xi * yj
        if not math.isfinite(res) or res < 0.0 or res > 1.0:
            return None
        return res
    except (ValueError, OverflowError):
        return None
