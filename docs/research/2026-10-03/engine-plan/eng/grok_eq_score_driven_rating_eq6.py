"""Score-driven rating update printed eq (6) Holý & Černý arXiv:2604.09143.

r_{t+1}^{(i)} = r_t^{(i)} + K * nabla_i for i=1..n
Fail-closed: None on bad input. Picks settled 0. No mind.jsonl.
"""
from __future__ import annotations
from typing import Sequence

def score_driven_rating_eq6(
    ratings: Sequence[float] | None,
    nabla: Sequence[float] | None,
    k: float | None,
) -> list[float] | None:
    if ratings is None or nabla is None or k is None:
        return None
    try:
        rs = [float(x) for x in ratings]
        ns = [float(x) for x in nabla]
        kk = float(k)
        if len(rs) != len(ns) or len(rs) == 0 or not (kk > 0):
            return None
        return [r + kk * n for r, n in zip(rs, ns)]
    except (TypeError, ValueError):
        return None
