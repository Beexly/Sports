"""Minutes scaling factor from Yu et al. arXiv:2612.03168 eq (2.4).

D_i = diag(exp(-alpha_j * e_i))
scale_j = exp(-alpha * e)
Missing, non-finite, or |alpha| > 100 -> None.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations
import math

def yu_minutes_scale(alpha: float | None, e: float | None) -> float | None:
    if alpha is None or e is None:
        return None
    try:
        a = float(alpha)
        ee = float(e)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(a) and math.isfinite(ee)):
        return None
    if abs(a) > 100:
        return None
    try:
        return math.exp(-a * ee)
    except (OverflowError, ValueError):
        return None
