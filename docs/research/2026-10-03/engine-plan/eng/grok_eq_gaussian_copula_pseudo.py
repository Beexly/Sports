"""Rank-based pseudo-observation for Gaussian copula as printed in Watts arXiv:2611.10152 eq (3).

û_sj = r_sj / (n + 1)
Missing inputs, non-positive n, rank outside 1..n, or non-finite -> None.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations


def gaussian_copula_pseudo(rank: float | int | None, n: float | int | None) -> float | None:
    if rank is None or n is None:
        return None
    try:
        r = float(rank)
        nn = float(n)
    except (TypeError, ValueError):
        return None
    if not (r == r and nn == nn):  # finite
        return None
    if nn <= 0.0 or not nn.is_integer():
        return None
    if r < 1.0 or r > nn or not r.is_integer():
        return None
    return r / (nn + 1.0)
