"""Guarded absolute residual for gridded weather forecasts.

From Mariya arXiv:2611.24329, section 3.3:
r_{n,l,i} = |y_{n,l,i} - ŷ_{n,l,i}|

Fail-closed on non-finite, non-numeric, or mismatched inputs.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math


def weather_spatiotemporal_abs_residual(y, yhat):
    """Return |y - yhat| or None on failure."""
    try:
        yy = float(y)
        yh = float(yhat)
        if not (math.isfinite(yy) and math.isfinite(yh)):
            return None
        return abs(yy - yh)
    except (TypeError, ValueError, OverflowError):
        return None
