def angelopoulos_residual_score(y, f_hat):
    """Guarded residual score from Angelopoulos et al. arXiv:2411.11824 eq residual score.
    s(x, y) = |y - f̂(x)|.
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
