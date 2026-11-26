def conformal_required_rank(n, alpha):
    """Guarded conformal required rank from Lalakiya arXiv:2611.23329.
    k_star = ceil( (n + 1) * (1 - alpha) ).
    Fail-closed on non-positive n, alpha outside (0,1), or non-numeric.
    """
    import math
    try:
        nn = int(n)
        aa = float(alpha)
        if nn < 1 or not (0.0 < aa < 1.0) or not math.isfinite(aa):
            return None
        return math.ceil((nn + 1) * (1.0 - aa))
    except (TypeError, ValueError, OverflowError):
        return None
