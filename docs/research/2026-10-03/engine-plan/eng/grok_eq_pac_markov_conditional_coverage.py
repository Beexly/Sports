def pac_markov_conditional_coverage(alpha, delta):
    """Guarded Markov PAC bound on input-conditional coverage from Colombo arXiv:2611.33023 eq (9).
    Returns the lower threshold 1 - alpha/delta, or None on fail-closed.
    """
    import math
    try:
        a = float(alpha)
        d = float(delta)
        if not (math.isfinite(a) and math.isfinite(d)):
            return None
        if not (0 < a < 1 and 0 < d < 1):
            return None
        if d == 0:
            return None
        thresh = 1.0 - a / d
        if not math.isfinite(thresh):
            return None
        return thresh
    except (TypeError, ValueError, OverflowError, ZeroDivisionError):
        return None
