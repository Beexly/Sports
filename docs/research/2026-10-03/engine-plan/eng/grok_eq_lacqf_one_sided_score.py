def lacqf_one_sided_score(y, yhat_lo):
    """Guarded one-sided lower score from Wang et al. arXiv:2612.07369 eq (1).
    S_lo = Y - Y_hat_lo.
    Fail-closed on empty, non-finite, or non-numeric inputs.
    """
    import math
    if y is None or yhat_lo is None:
        return None
    try:
        yy = float(y)
        yh = float(yhat_lo)
        if not (math.isfinite(yy) and math.isfinite(yh)):
            return None
        return yy - yh
    except (TypeError, ValueError, OverflowError):
        return None
