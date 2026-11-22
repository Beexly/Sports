"""Skellam PMF as printed in arXiv:2611.15378 eq (1).

p(k, μ1, μ2) = exp(-(μ1 + μ2)) * (μ1 / μ2)^{k/2} * I_k(2 * sqrt(μ1 * μ2))

Guarded: returns None on invalid input. Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations
import math

def modified_bessel_i(k: int, x: float) -> float:
    """Simple series approximation for modified Bessel function of the first kind I_k(x)."""
    if k < 0:
        return modified_bessel_i(-k, x)
    if x < 0:
        return 0.0
    # Series: sum_{m=0}^inf (1/m! / (m+k)!) * (x/2)^{2m+k}
    term = (x / 2) ** k / math.factorial(k)
    result = term
    for m in range(1, 50):  # sufficient for practical values
        term *= (x / 2) ** 2 / (m * (m + k))
        result += term
        if abs(term) < 1e-15 * abs(result):
            break
    return result

def skellam_pmf(k: int | None, mu1: float | None, mu2: float | None) -> float | None:
    if k is None or mu1 is None or mu2 is None:
        return None
    if not isinstance(k, int) or not isinstance(mu1, (int, float)) or not isinstance(mu2, (int, float)):
        return None
    if mu1 <= 0 or mu2 <= 0 or mu1 != mu1 or mu2 != mu2:
        return None
    try:
        exp_term = math.exp(-(mu1 + mu2))
        ratio = (mu1 / mu2) ** (k / 2.0)
        bessel = modified_bessel_i(abs(k), 2 * math.sqrt(mu1 * mu2))
        return exp_term * ratio * bessel
    except (OverflowError, ValueError, ZeroDivisionError):
        return None
