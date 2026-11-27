def amoukou_absolute_residual_nonconformity(y, yhat):
    """Guarded absolute residual nonconformity from Amoukou & Brunel arXiv:2303.12695.
    \widehat{V}_i = |Y_i - \widehat{\mu}(X_i)|.
    Fail-closed on non-finite or non-numeric inputs.
    """
    import math
    try:
        yy = float(y)
        yh = float(yhat)
        if not (math.isfinite(yy) and math.isfinite(yh)):
            return None
        return abs(yy - yh)
    except (TypeError, ValueError, OverflowError):
        return None
