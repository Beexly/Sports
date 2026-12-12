def classical_conformal_fraction(calib_scores, new_score):
    """Guarded classical conformal fraction from Wei et al. arXiv:2612.14238 eq (1).
    frac = (1 + sum_{i=1}^n 1{A(Z_i) >= A(z)}) / (n + 1)
    Fail-closed on empty calib, non-finite scores, or invalid input.
    Printed form for score-based prediction set membership threshold.
    """
    import math
    try:
        if not calib_scores or not isinstance(calib_scores, (list, tuple)):
            return None
        ns = float(new_score)
        if not math.isfinite(ns):
            return None
        n = len(calib_scores)
        count = 1
        for s in calib_scores:
            ss = float(s)
            if not math.isfinite(ss):
                return None
            if ss >= ns:
                count += 1
        return count / (n + 1)
    except (TypeError, ValueError, OverflowError):
        return None
