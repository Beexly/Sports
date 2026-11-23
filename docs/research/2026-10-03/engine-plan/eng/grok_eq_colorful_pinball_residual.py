def colorful_pinball_residual(s, q):
    """Guarded residual from Chen & Li arXiv:2512.24139 eq (22).
    R_j = S_j - \hat{q}_\tau(x_j).
    Fail-closed on non-finite or non-numeric inputs.
    """
    import math
    try:
        ss = float(s)
        qq = float(q)
        if not (math.isfinite(ss) and math.isfinite(qq)):
            return None
        return ss - qq
    except (TypeError, ValueError, OverflowError):
        return None
