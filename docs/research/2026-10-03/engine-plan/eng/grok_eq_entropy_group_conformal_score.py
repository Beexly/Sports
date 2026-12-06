"""Entropy-group conformal nonconformity score from Jarboui & Picone arXiv:2612.06068v1.

s(x, k) = 1 - π̂_k(x)

Prediction set: C_E(x) = {k ∈ K : s(x, k) ≤ q̂_g(x)}

Returns the score or membership indicator, or None fail-closed on invalid inputs.
Does not score picks or write mind. Lin 1991 held.
"""
from __future__ import annotations

import math
from typing import Optional, Sequence


def entropy_group_nonconformity_score(
    class_prob: Optional[float],
) -> Optional[float]:
    """Return s = 1 - π̂_k for a class probability, or None fail-closed."""
    if class_prob is None:
        return None
    try:
        p = float(class_prob)
        if not math.isfinite(p) or p < 0.0 or p > 1.0:
            return None
        s = 1.0 - p
        if not math.isfinite(s) or s < 0.0 or s > 1.0:
            return None
        return float(s)
    except (TypeError, ValueError, OverflowError):
        return None


def in_entropy_group_prediction_set(
    class_prob: Optional[float],
    quantile: Optional[float],
) -> Optional[bool]:
    """Return True if s(x,k) <= q̂_g(x), False if not, None fail-closed."""
    score = entropy_group_nonconformity_score(class_prob)
    if score is None or quantile is None:
        return None
    try:
        q = float(quantile)
        if not math.isfinite(q) or q < 0.0 or q > 1.0:
            return None
        return bool(score <= q)
    except (TypeError, ValueError, OverflowError):
        return None
