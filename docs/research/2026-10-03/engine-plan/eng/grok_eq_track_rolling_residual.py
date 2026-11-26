"""Guarded rolling residual from He & Yang arXiv:2611.12004.

R_{N,t} = Y_t - \widehat{Y}_{N,t}
Fail-closed: returns None on empty, non-finite input.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations
import math


def track_rolling_residual(
    y: float | None,
    y_hat: float | None,
) -> float | None:
    if y is None or y_hat is None:
        return None
    try:
        yy = float(y)
        yh = float(y_hat)
        if not (math.isfinite(yy) and math.isfinite(yh)):
            return None
        return yy - yh
    except (TypeError, ValueError):
        return None
