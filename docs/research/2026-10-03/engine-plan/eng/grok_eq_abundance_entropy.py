"""Normalized abundance entropy from Jarboui & Picone arXiv:2612.06068v1 printed equations (6)-(7).

H(v) = -sum_{j=1}^b v_j log v_j  (with 0 log 0 = 0)
m_i = H(a_hat_i) / log p   in [0,1]

Returns the normalized abundance entropy or None on empty input, non-finite inputs, abundances outside simplex, or parameters outside bounds.
Does not score picks or write mind. Lin 1991 held.
"""
from __future__ import annotations

import math
from typing import Optional, Sequence


def abundance_entropy(
    abundances: Optional[Sequence[float]],
    p: Optional[int] = None,
) -> Optional[float]:
    """Return normalized abundance entropy m = H(a) / log(p), or None fail-closed.

    abundances: estimated fractional abundances a_hat, expected sum ~1, each in [0,1]
    p: number of endmembers; defaults to len(abundances) if positive
    """
    if abundances is None or not abundances:
        return None
    try:
        a = [float(v) for v in abundances]
        if any(not math.isfinite(v) for v in a):
            return None
        n = len(a)
        if p is None:
            p = n
        if not isinstance(p, int) or p <= 1 or p != n:
            return None  # p must match length and >1 for log p >0
        # simplex check: non-negative and sum approximately 1
        if any(v < 0.0 or v > 1.0 + 1e-8 for v in a):
            return None
        s = sum(a)
        if not (0.99 <= s <= 1.01):  # allow small numerical tolerance
            return None
        # H(v)
        h = 0.0
        for v in a:
            if v > 0.0:
                h -= v * math.log(v)
        if not math.isfinite(h):
            return None
        log_p = math.log(float(p))
        if not math.isfinite(log_p) or log_p <= 0.0:
            return None
        m = h / log_p
        if not math.isfinite(m) or not (0.0 <= m <= 1.0 + 1e-8):
            return None
        return float(min(max(m, 0.0), 1.0))
    except (TypeError, ValueError, OverflowError):
        return None
