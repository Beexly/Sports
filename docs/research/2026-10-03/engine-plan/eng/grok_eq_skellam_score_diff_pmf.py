"""Guarded Skellam score-difference PMF from Shelopugin et al. arXiv:2611.15378 eq (1).

Fail-closed: refuses non-finite or non-positive rates, non-integer difference.
"""
import math
from typing import Union

def _modified_bessel_ik(nu: int, z: float) -> float:
    """Series for modified Bessel I_nu(z), nu integer >=0, z>=0."""
    if z == 0:
        return 1.0 if nu == 0 else 0.0
    # series
    s = 0.0
    term = (z / 2.0) ** nu / math.factorial(nu)
    for m in range(0, 40):
        s += term
        term *= (z / 2.0) ** 2 / ((m + 1) * (m + nu + 1))
        if abs(term) < 1e-15 * abs(s):
            break
    return s

def skellam_score_diff_pmf(k: int, mu1: float, mu2: float) -> float:
    """P(score_diff = k) under independent Poisson(mu1), Poisson(mu2).

    Printed eq (1) of https://arxiv.org/html/2611.15378v1
    p(k, mu1, mu2) = exp(-(mu1+mu2)) * (mu1/mu2)^{k/2} * I_k(2*sqrt(mu1*mu2))
    """
    if not isinstance(k, int):
        raise TypeError("k must be int")
    if not (math.isfinite(mu1) and math.isfinite(mu2)):
        raise ValueError("rates must be finite")
    if mu1 <= 0 or mu2 <= 0:
        raise ValueError("rates must be positive")
    # fail-closed on extreme
    if abs(k) > 30 or mu1 > 20 or mu2 > 20:
        raise ValueError("out of guarded range")
    z = 2.0 * math.sqrt(mu1 * mu2)
    ratio = (mu1 / mu2) ** (k / 2.0)
    bessel = _modified_bessel_ik(abs(k), z)
    return math.exp(-(mu1 + mu2)) * ratio * bessel
