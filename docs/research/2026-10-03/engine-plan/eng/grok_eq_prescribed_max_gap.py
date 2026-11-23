"""Prescribed maximum coupling gap as printed in arXiv:2610.30642 eq (2).

G(t) - G(s) <= sum_i (F_i(t) - F_i(s)) for s < t.
Returns the residual sum_delta_F - delta_G if finite and inputs valid; else None.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math
from typing import Sequence


def prescribed_max_gap(
    g_t: float | None,
    g_s: float | None,
    f_t: Sequence[float] | None,
    f_s: Sequence[float] | None,
) -> float | None:
    if g_t is None or g_s is None or f_t is None or f_s is None:
        return None
    try:
        gt = float(g_t)
        gs = float(g_s)
        if len(f_t) != len(f_s) or len(f_t) < 1:
            return None
        ft = [float(x) for x in f_t]
        fs = [float(x) for x in f_s]
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(gt) and math.isfinite(gs)):
        return None
    if any(not math.isfinite(x) for x in ft + fs):
        return None
    if gs > gt:  # s should be < t for positive measure, but allow and fail if nonsense
        return None
    delta_g = gt - gs
    delta_f_sum = sum(ft_i - fs_i for ft_i, fs_i in zip(ft, fs))
    residual = delta_f_sum - delta_g
    if not math.isfinite(residual):
        return None
    return residual
