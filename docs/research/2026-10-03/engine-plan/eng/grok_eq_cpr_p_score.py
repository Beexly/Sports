def cpr_p_score(scores_obs, score_y):
    """Guarded p_s(y) from equation (1.1) of Watson et al. arXiv:2612.04605.
    p = (1 + sum 1{s(Y_i) >= s(y)}) / (n+1)
    Returns float if valid numeric inputs, else None (fail-closed).
    """
    import math
    try:
        if not isinstance(scores_obs, (list, tuple)) or not isinstance(score_y, (int, float)):
            return None
        if len(scores_obs) == 0 or not math.isfinite(float(score_y)):
            return None
        count = 1
        for s in scores_obs:
            if not isinstance(s, (int, float)) or not math.isfinite(float(s)):
                return None
            if float(s) >= float(score_y):
                count += 1
        n = len(scores_obs)
        return count / (n + 1)
    except (TypeError, ValueError, OverflowError):
        return None
