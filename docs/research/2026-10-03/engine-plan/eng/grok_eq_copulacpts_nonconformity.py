def copulacpts_nonconformity(y, yhat):
    """Guarded nonconformity score from Sun & Yu arXiv:2212.03281 eq (2).
    A(D_train, (x,y)) = ||y - fhat(x)||_2  (scalar absolute residual as special case).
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
