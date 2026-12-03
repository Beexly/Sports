def conformal_set_membership(s_value, lambda_cp):
    """Guarded conformal prediction set membership from Wu et al. arXiv:2612.00622 eq (1).
    C(x) = { y : s(x, y) <= lambda_cp }.
    Returns True if s_value <= lambda_cp, False otherwise, None on bad input.
    Fail-closed on non-finite, non-numeric inputs.
    """
    import math
    try:
        s = float(s_value)
        lam = float(lambda_cp)
        if not (math.isfinite(s) and math.isfinite(lam)):
            return None
        if lam < 0:
            return None
        return s <= lam
    except (TypeError, ValueError, OverflowError):
        return None
