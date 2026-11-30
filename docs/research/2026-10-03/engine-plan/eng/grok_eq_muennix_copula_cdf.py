def muennix_schafer_copula_cdf(u, v, fa_inv, fb_inv, joint_f):
    """Guarded copula CDF from Muennix & Schaefer arXiv:1102.1099 eq (4).
    Cop_a,b(u, v) = F_a,b( F_a^{-1}(u), F_b^{-1}(v) ).
    Fail-closed on non-finite, non-numeric, or out-of-range inputs.
    """
    import math
    try:
        uu = float(u)
        vv = float(v)
        if not (math.isfinite(uu) and math.isfinite(vv)):
            return None
        if not (0.0 <= uu <= 1.0 and 0.0 <= vv <= 1.0):
            return None
        qa = fa_inv(uu)
        qb = fb_inv(vv)
        if qa is None or qb is None:
            return None
        if not (math.isfinite(qa) and math.isfinite(qb)):
            return None
        val = joint_f(qa, qb)
        if val is None or not math.isfinite(val):
            return None
        if not (0.0 <= val <= 1.0):
            return None
        return float(val)
    except (TypeError, ValueError, OverflowError):
        return None
