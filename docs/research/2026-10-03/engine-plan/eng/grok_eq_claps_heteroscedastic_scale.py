import math

def claps_heteroscedastic_scale(g_x, eps=1e-6):
    """Guarded CLAPS heteroscedastic scale from arXiv:2512.01384.
    Printed: h^2(x) = softplus(g(x)) + eps
    softplus(z) = ln(1 + exp(z)). Fail-closed on non-numeric or non-finite.
    """
    try:
        z = float(g_x)
        e = float(eps)
        if not (math.isfinite(z) and math.isfinite(e) and e >= 0.0):
            return None
        # numerically stable softplus
        if z > 20.0:
            soft = z
        else:
            soft = math.log1p(math.exp(z))
        return soft + e
    except (TypeError, ValueError, OverflowError):
        return None
