"""Printed identity from Ge et al. arXiv:2611.32182 eq (1).

Under unconfoundedness: P(Y(a) | X, T=t) = P(Y(a) | X) for all a, t.
Guarded: returns the common value only when inputs are finite probabilities in [0,1]
and the two sides match within tol; else None.
Does not score, mint, or write mind.jsonl.
Source: https://arxiv.org/html/2611.32182v1 opened 2026-11-26.
Picks settled stay 0. Jensen-Shannon 63d5c908 stays held.
"""
from __future__ import annotations

import math
from typing import Any


def _finite(x: Any) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(v):
        return None
    return v


def multivalued_ite_identity(
    p_given_treatment: Any,
    p_given_x: Any,
    *,
    tol: float = 1e-8,
) -> float | None:
    """Return the common conditional probability if the printed identity holds; else None."""
    pt = _finite(p_given_treatment)
    px = _finite(p_given_x)
    if pt is None or px is None:
        return None
    if not (0.0 <= pt <= 1.0 and 0.0 <= px <= 1.0):
        return None
    if abs(pt - px) > tol:
        return None
    return pt
