"""Guarded Sklar copula representation from Masillo et al. arXiv:2611.24801 eq (1).

F_Y(y; θ) = C( F_1(y^{(1)}; λ_1), ..., F_d(y^{(d)}; λ_d); ψ )

Missing inputs, marginals outside [0,1], or non-finite → null.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations
from typing import Callable


def sklar_copula_representation(
    marginal_cdfs: list[float] | None,
    copula: Callable[[list[float]], float] | None,
) -> float | None:
    if marginal_cdfs is None or copula is None:
        return None
    if not marginal_cdfs:
        return None
    us = []
    for u in marginal_cdfs:
        if u is None or not (0.0 <= float(u) <= 1.0):
            return None
        us.append(float(u))
    try:
        c = copula(us)
        if c is None or not (0.0 <= float(c) <= 1.0):
            return None
        return float(c)
    except Exception:
        return None
