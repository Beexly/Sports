def spectral_adaptive_grouping_score(e, jac_frobenius_sq):
    """Guarded Mondrian grouping score from Marchante Arjona et al. arXiv:2612.07719 eq (10).
    rho(X) = e(X) * ||J(X)||_F^2
    Fail-closed on empty, non-finite, non-numeric, or non-positive inputs.
    """
    import math
    if e is None or jac_frobenius_sq is None:
        return None
    try:
        ee = float(e)
        jj = float(jac_frobenius_sq)
        if not (math.isfinite(ee) and math.isfinite(jj)):
            return None
        if ee < 0 or jj < 0:
            return None
        return ee * jj
    except (TypeError, ValueError, OverflowError):
        return None
