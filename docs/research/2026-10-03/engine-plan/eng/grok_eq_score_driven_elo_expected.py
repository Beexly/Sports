"""Guarded expected win probability for Elo / score-driven rating.

From Holý and Černý, arXiv:2604.09143, equation (4):
P[Y_t^{(A)}=1 | r_t^{(A)}, r_t^{(B)}] = 1 / (1 + 10**(-(r_t^{(A)} - r_t^{(B)}) / 400))

Fail-closed on non-finite, non-numeric inputs.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math


def score_driven_elo_expected(r_a, r_b):
    """Return expected P(A wins) or None on failure."""
    try:
        ra = float(r_a)
        rb = float(r_b)
        if not (math.isfinite(ra) and math.isfinite(rb)):
            return None
        diff = (ra - rb) / 400.0
        # 10**(-diff)
        try:
            denom = 1.0 + math.pow(10.0, -diff)
        except OverflowError:
            return None
        if denom == 0:
            return None
        return 1.0 / denom
    except (TypeError, ValueError, OverflowError):
        return None
