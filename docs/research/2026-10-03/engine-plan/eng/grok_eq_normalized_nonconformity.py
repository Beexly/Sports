def normalized_nonconformity(R, eta):
    """Guarded normalized nonconformity score from Loukrezis et al. arXiv:2611.09579 eq (3).
    s_j^n = R_j / eta_hat(x_j)
    Fail-closed: returns None on empty, non-finite, or eta <= 0.
    """
    import math
    try:
        rr = float(R)
        et = float(eta)
        if not (math.isfinite(rr) and math.isfinite(et)) or et <= 0:
            return None
        return rr / et
    except (TypeError, ValueError, OverflowError):
        return None
