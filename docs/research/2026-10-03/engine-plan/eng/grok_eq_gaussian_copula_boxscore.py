"""Gaussian copula as printed in Watts arXiv:2611.10152 eq (2).

C_R(u_1, ..., u_d) = Phi_R( Phi^{-1}(u_1), ..., Phi^{-1}(u_d) ).
Bivariate special cases: independence rho=0 -> u*v; Frechet bounds; midpoint closed form.
General multivariate or non-closed-form -> null.
Missing inputs, margins outside [0,1], rho outside [-1,1] -> null.
Does not score, mint, or write mind.jsonl.
Source: Kenny Watts, Modeling the Joint Distribution of Box Score Statistics: A Gaussian Copula Approach,
arXiv:2611.10152v1, https://arxiv.org/html/2611.10152v1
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


def gaussian_copula_boxscore(u: Any, v: Any, rho: Any) -> float | None:
    """Apply printed bivariate Gaussian copula special cases. Fail closed otherwise."""
    uu = _finite(u)
    vv = _finite(v)
    r = _finite(rho)
    if uu is None or vv is None or r is None:
        return None
    if not (0.0 <= uu <= 1.0 and 0.0 <= vv <= 1.0):
        return None
    if not (-1.0 <= r <= 1.0):
        return None
    try:
        if r == 1.0:
            return min(uu, vv)
        if r == -1.0:
            return max(uu + vv - 1.0, 0.0)
        if r == 0.0:
            return uu * vv
        if uu == 0.5 and vv == 0.5:
            return 0.25 + (1.0 / (2.0 * math.pi)) * math.asin(r)
        # general case requires multivariate normal CDF; fail closed
        return None
    except (ValueError, OverflowError, ZeroDivisionError):
        return None
