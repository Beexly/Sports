"""Bivariate Gaussian copula density from the definition in Watts, arXiv:2611.10152 eq (2).

The Gaussian copula CDF is C_R(u,v) = Phi_R(Phi^{-1}(u), Phi^{-1}(v)).
The density is the derivative:
c(u,v; rho) = 1/sqrt(1-rho^2) * exp( -0.5 * (x**2 + y**2 - 2*rho*x*y)/(1-rho**2) + 0.5*(x**2 + y**2) )
where x = Phi^{-1}(u), y = Phi^{-1}(v).

rho in (-1, 1), u,v in (0,1). Bad input -> None.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math
from typing import Optional

def _norm_ppf(p: float) -> Optional[float]:
    """Rational approximation to inverse standard normal CDF (Beasley-Springer-Moro style, simplified)."""
    if not (0.0 < p < 1.0):
        return None
    # Coefficients for central region
    a = [0.0, -3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [0.0, -5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01]
    c = [0.0, -7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [0.0, 7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    plow = 0.02425
    phigh = 1 - plow
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[1]*q + c[2])*q + c[3])*q + c[4])*q + c[5])*q + c[6]) / ((((d[1]*q + d[2])*q + d[3])*q + d[4])*q + 1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[1]*q + c[2])*q + c[3])*q + c[4])*q + c[5])*q + c[6]) / ((((d[1]*q + d[2])*q + d[3])*q + d[4])*q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[1]*r + a[2])*r + a[3])*r + a[4])*r + a[5])*r + a[6]) * q / (((((b[1]*r + b[2])*r + b[3])*r + b[4])*r + b[5])*r + 1)

def gaussian_copula_density(u: Optional[float], v: Optional[float], rho: Optional[float]) -> Optional[float]:
    if u is None or v is None or rho is None:
        return None
    try:
        uu = float(u)
        vv = float(v)
        rr = float(rho)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(uu) and math.isfinite(vv) and math.isfinite(rr)):
        return None
    if not (0.0 < uu < 1.0 and 0.0 < vv < 1.0):
        return None
    if not (-1.0 < rr < 1.0):
        return None
    x = _norm_ppf(uu)
    y = _norm_ppf(vv)
    if x is None or y is None:
        return None
    if abs(rr) < 1e-12:
        return 1.0  # independence density is 1
    one_m_r2 = 1.0 - rr * rr
    if one_m_r2 <= 0.0:
        return None
    quad = (x*x + y*y - 2*rr*x*y) / one_m_r2
    try:
        dens = (1.0 / math.sqrt(one_m_r2)) * math.exp(-0.5 * quad + 0.5 * (x*x + y*y))
        if not math.isfinite(dens) or dens < 0.0:
            return None
        return dens
    except (ValueError, OverflowError):
        return None

COLUMN_BACKED_FUNCS = ("gaussian_copula_density",)
