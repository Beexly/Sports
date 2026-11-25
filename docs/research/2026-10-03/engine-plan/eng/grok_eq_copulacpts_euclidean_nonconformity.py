def copulacpts_euclidean_nonconformity(y, f_hat):
    """Guarded Euclidean nonconformity score from Sun & Yu arXiv:2212.03281 eq (2).
    A = ||y - f_hat(x)||_2. For scalar, abs.
    Fail-closed on non-finite or non-numeric inputs.
    """
    import math
    try:
        yy = float(y)
        ff = float(f_hat)
        if not (math.isfinite(yy) and math.isfinite(ff)):
            return None
        return abs(yy - ff)
    except (TypeError, ValueError, OverflowError):
        return None
