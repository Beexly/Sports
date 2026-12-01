"""LACI local-error weighted miscoverage update as printed in Sanchela & Anand, arXiv:2611.37953 eqs (24)-(25).

alpha_{i+1} = alpha_i + gamma * (alpha - sum w_tilde_s * err_s)
w_tilde_s = 0.95^{i-s} * LE_s / sum_k 0.95^{i-k} * LE_k
Missing inputs, non-finite, non-positive gamma, empty history, non-matching lengths, or non-positive LE -> None.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math
from typing import Any, Sequence

def _finite(x: Any) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(v):
        return None
    return v

def laci_weighted_update(
    alpha_curr: Any,
    gamma: Any,
    alpha_target: Any,
    errs: Sequence[Any] | None,
    les: Sequence[Any] | None,
    decay: float = 0.95,
) -> float | None:
    """Guarded LACI one-step alpha update. Fail-closed on bad inputs."""
    a = _finite(alpha_curr)
    g = _finite(gamma)
    at = _finite(alpha_target)
    if a is None or g is None or at is None or g <= 0.0 or g >= 1.0:
        return None
    if errs is None or les is None or len(errs) != len(les) or len(errs) == 0:
        return None
    n = len(errs)
    weights = []
    denom = 0.0
    for i in range(n):
        e = _finite(errs[i])
        le = _finite(les[i])
        if e is None or le is None or le <= 0.0 or e not in (0.0, 1.0):
            return None
        w_base = decay ** (n - 1 - i)
        num = w_base * le
        weights.append(num)
        denom += num
    if denom <= 0.0:
        return None
    weighted_err = 0.0
    for i in range(n):
        w = weights[i] / denom
        weighted_err += w * float(errs[i])
    try:
        next_alpha = a + g * (at - weighted_err)
        if not math.isfinite(next_alpha):
            return None
        return next_alpha
    except (ValueError, OverflowError):
        return None
