def quadratic_polynomial_nonconformity(y, beta2, beta1, bag_linear_term):
    """Guarded quadratic-polynomial nonconformity from Hong & Nasreddine arXiv:2510.10324 eq (7).
    M(B, z) = (beta2 * y**2 + beta1 * y) + bag_linear_term.
    Fail-closed on non-finite or non-numeric inputs.
    """
    import math
    try:
        yy = float(y)
        b2 = float(beta2)
        b1 = float(beta1)
        lin = float(bag_linear_term)
        if not (math.isfinite(yy) and math.isfinite(b2) and math.isfinite(b1) and math.isfinite(lin)):
            return None
        return (b2 * yy * yy + b1 * yy) + lin
    except (TypeError, ValueError, OverflowError):
        return None
