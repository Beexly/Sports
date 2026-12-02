"""Markov bound on input-conditional coverage as printed in Colombo arXiv:2611.33023 eq (9).

P_X ( P >= 1 - alpha/delta ) >= 1 - delta.
Returns (threshold, success_prob) or None on invalid inputs.
Missing, non-finite, or out-of-(0,1) alpha/delta -> None.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations


def markov_conditional_coverage_bound(
    alpha: float | int | None,
    delta: float | int | None,
) -> tuple[float, float] | None:
    if alpha is None or delta is None:
        return None
    try:
        a = float(alpha)
        d = float(delta)
    except (TypeError, ValueError):
        return None
    if not (a == a and d == d):  # finite
        return None
    if not (0.0 < a < 1.0 and 0.0 < d < 1.0):
        return None
    threshold = 1.0 - a / d
    success = 1.0 - d
    return (threshold, success)
