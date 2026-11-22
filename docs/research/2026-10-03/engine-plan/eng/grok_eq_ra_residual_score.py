"""RA residual nonconformity as printed in Liao et al. arXiv:2601.23128.

s^{RA}(X_i, r) := |r - Rhat_i^{c+t}|
Missing inputs or non-numeric -> null. Fail closed.
Does not score, mint, or write mind.jsonl.
Source page: https://arxiv.org/html/2601.23128v1 opened 2026-11-22.
Picks settled stay 0. 63d5c908 remains held.
"""
from __future__ import annotations

from typing import Any


def ra_residual_score(predicted_rank: Any, candidate_rank: Any) -> float | None:
    if predicted_rank is None or candidate_rank is None:
        return None
    try:
        p = float(predicted_rank)
        c = float(candidate_rank)
        if not (p == p and c == c):  # NaN check
            return None
        return abs(p - c)
    except (TypeError, ValueError, OverflowError):
        return None
