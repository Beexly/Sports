"""Bivariate Frank copula density as printed in Sukeda and Sei, arXiv:2406.14814 eq (1).

c_theta(u, v) = theta * (1 - exp(-theta)) * exp(-theta*(u+v)) / [1 - exp(-theta) - (1 - exp(-theta*u))*(1 - exp(-theta*v))]**2

for theta != 0. Independence (theta -> 0) density is 1.
u, v in (0, 1). Bad input -> None.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math
from typing import Optional


def frank_copula_density(u: Optional[float], v: Optional[float], theta: Optional[float]) -> Optional[float]:
    if u is None or v is None or theta is None:
        return None
    try:
        uu = float(u)
        vv = float(v)
        th = float(theta)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(uu) and math.isfinite(vv) and math.isfinite(th)):
        return None
    if not (0.0 < uu < 1.0 and 0.0 < vv < 1.0):
        return None
    if abs(th) < 1e-8:
        return 1.0  # independence limit
    try:
        exp_th = math.exp(-th)
        exp_th_u = math.exp(-th * uu)
        exp_th_v = math.exp(-th * vv)
        num = th * (1.0 - exp_th) * math.exp(-th * (uu + vv))
        denom_base = 1.0 - exp_th - (1.0 - exp_th_u) * (1.0 - exp_th_v)
        if denom_base == 0.0 or not math.isfinite(denom_base):
            return None
        dens = num / (denom_base ** 2)
        if not math.isfinite(dens) or dens < 0.0:
            return None
        return dens
    except (ValueError, OverflowError):
        return None


COLUMN_BACKED_FUNCS = ("frank_copula_density",)
