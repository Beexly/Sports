"""Guarded ease score from Jang & Lee 2025, arXiv:2511.11472 Eq. (1).

E(x; f) = (1/L) * sum_{l=1}^L sim(f(x), f(t_l(x)))

Returns None on empty, non-finite, L mismatch, or sim outside [0, 1].
"""
from typing import Optional, Sequence
import math


def grok_eq_ease_score(sims: Sequence[float], L: int) -> Optional[float]:
    if not sims or L < 1 or L != len(sims):
        return None
    total = 0.0
    for s in sims:
        if not math.isfinite(s) or s < 0.0 or s > 1.0:
            return None
        total += s
    result = total / L
    if not math.isfinite(result) or result < 0.0 or result > 1.0:
        return None
    return result
