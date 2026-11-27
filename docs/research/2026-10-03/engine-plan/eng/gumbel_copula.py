"""Bivariate Gumbel copula CDF as printed in Gunawan et al. arXiv:1608.06174 supplement S1.1.

C(u, v) = exp( - [ (-ln u)^\u03b8 + (-ln v)^\u03b8 ]^{1/\u03b8} ) for \u03b8 \u2265 1.

\u03b8 = 1 is independence. u, v in (0, 1], \u03b8 < 1 or non-finite \u2192 None.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math
from typing import Optional

def gumbel_copula(u: Optional[float], v: Optional[float], theta: Optional[float]) -> Optional[float]:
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
    if not (0.0 < uu <= 1.0 and 0.0 < vv <= 1.0):
        return None
    if th < 1.0:
        return None
    if th == 1.0:
        return uu * vv
    try:
        ln_u = -math.log(uu)
        ln_v = -math.log(vv)
        inner = (ln_u ** th + ln_v ** th) ** (1.0 / th)
        return math.exp(-inner)
    except (ValueError, OverflowError):
        return None

COLUMN_BACKED_FUNCS = ("gumbel_copula",)
