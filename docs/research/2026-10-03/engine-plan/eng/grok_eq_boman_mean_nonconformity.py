"""Guarded mean nonconformity score from Boman arXiv:2605.24983 eq (17).

s_mean = d(f(X_i), mean of same-class calibration features).
Returns Euclidean distance, or None on invalid inputs.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math
from typing import Sequence


def boman_mean_nonconformity(
    feature: Sequence[float] | None,
    class_mean: Sequence[float] | None,
) -> float | None:
    """Return Euclidean distance ||feature - class_mean||_2. None on missing, mismatched, non-finite."""
    if feature is None or class_mean is None:
        return None
    try:
        if len(feature) == 0 or len(feature) != len(class_mean):
            return None
        total = 0.0
        for a, b in zip(feature, class_mean):
            if a is None or b is None:
                return None
            fa = float(a)
            fb = float(b)
            if not (math.isfinite(fa) and math.isfinite(fb)):
                return None
            diff = fa - fb
            total += diff * diff
        dist = math.sqrt(total)
        if not math.isfinite(dist):
            return None
        return dist
    except (TypeError, ValueError, OverflowError):
        return None
