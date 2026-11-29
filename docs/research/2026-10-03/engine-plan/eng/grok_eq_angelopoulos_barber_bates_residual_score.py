def angelopoulos_barber_bates_residual_score(y, yhat):
    """Guarded residual score from Angelopoulos, Barber, Bates arXiv:2411.11824.
    s(x, y) = |y - \hat{f}(x)|.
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
