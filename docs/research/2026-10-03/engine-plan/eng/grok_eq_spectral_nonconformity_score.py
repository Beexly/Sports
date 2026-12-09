def spectral_nonconformity_score(f_y):
    """Guarded nonconformity score from Marchante Arjona et al. arXiv:2612.07719 eq (3).
    s(X, y) = 1 - f_y(X)
    Fail-closed on empty, non-finite, non-numeric, or out-of-range inputs.
    """
    import math
    if f_y is None:
        return None
    try:
        fy = float(f_y)
        if not math.isfinite(fy):
            return None
        if fy < 0.0 or fy > 1.0:
            return None
        return 1.0 - fy
    except (TypeError, ValueError, OverflowError):
        return None
