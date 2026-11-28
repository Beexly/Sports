import math

def gaussian_copula_ordinal_bias_first_order(lam, rho):
    """Guarded first-order worst-case bias for Gaussian copula from Loginov arXiv:2611.24439.
    S_lambda(g) equals |lambda| * rho(g) / (2 * pi) to first order.
    Fail-closed on non-finite, non-numeric, or rho < 0, |lam| >= 1.
    """
    try:
        l = float(lam)
        r = float(rho)
        if not (math.isfinite(l) and math.isfinite(r)):
            return None
        if r < 0 or abs(l) >= 1:
            return None
        return abs(l) * r / (2 * math.pi)
    except (TypeError, ValueError, OverflowError):
        return None
