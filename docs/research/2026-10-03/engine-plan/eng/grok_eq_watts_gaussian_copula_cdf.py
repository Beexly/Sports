"""Gaussian copula CDF as printed in Watts arXiv:2611.10152v2 eq (2).

C_R(u1, ..., ud) = Phi_R( Phi^{-1}(u1), ..., Phi^{-1}(ud) )
Bivariate form with correlation rho.
Fail-closed on non-finite, u outside (0,1), |rho| > 1, or computation failure.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math


def watts_gaussian_copula_cdf(u1: float | None, u2: float | None, rho: float | None) -> float | None:
    if u1 is None or u2 is None or rho is None:
        return None
    try:
        u = float(u1)
        v = float(u2)
        r = float(rho)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(u) and math.isfinite(v) and math.isfinite(r)):
        return None
    if not (0.0 < u < 1.0 and 0.0 < v < 1.0):
        return None
    if abs(r) > 1.0:
        return None
    if abs(r) < 1e-12:
        return u * v
    # For non-zero rho, the full MVN CDF is not implemented in pure math here;
    # fail closed to avoid incorrect approximation. Callers may extend with scipy.
    # Printed eq is guarded only for the independence case of the family.
    return None
