def holy_score_driven_rating_update(current_rating, k_factor, score_gradient):
    """Guarded score-driven rating update from Holý & Černý arXiv:2604.09143.
    r_{t+1}^{(i)} = r_t^{(i)} + K \nabla_i(r_t; y_t).
    Fail-closed on non-finite or non-numeric inputs.
    """
    import math
    try:
        r = float(current_rating)
        k = float(k_factor)
        g = float(score_gradient)
        if not (math.isfinite(r) and math.isfinite(k) and math.isfinite(g)):
            return None
        if k <= 0:
            return None
        return r + k * g
    except (TypeError, ValueError, OverflowError):
        return None
