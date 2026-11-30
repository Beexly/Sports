def scaled_residual_score(y, yhat, sigma):
    """Guarded scaled residual score from Angelopoulos, Barber, Bates arXiv:2411.11824.
    s(x, y) = |y - \hat{f}(x)| / \hat{\sigma}(x).
    Fail-closed on non-finite, non-numeric, or sigma <= 0.
    """
    import math
    try:
        yy = float(y)
        yh = float(yhat)
        sig = float(sigma)
        if not (math.isfinite(yy) and math.isfinite(yh) and math.isfinite(sig)):
            return None
        if sig <= 0:
            return None
        return abs(yy - yh) / sig
    except (TypeError, ValueError, OverflowError):
        return None
