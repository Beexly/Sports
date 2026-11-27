def copulacpts_quantile(scores, alpha):
    """Guarded empirical nonconformity quantile from Sun & Yu arXiv:2212.03281 eq (3).
    Q(1-alpha, S) := inf { s* : (1/|S| sum 1_{s_i <= s*}) >= 1-alpha }.
    Fail-closed on empty, non-finite, non-numeric, or alpha not in (0,1).
    """
    import math
    try:
        if not isinstance(scores, (list, tuple)) or len(scores) == 0:
            return None
        a = float(alpha)
        if not (math.isfinite(a) and 0.0 < a < 1.0):
            return None
        cleaned = []
        for s in scores:
            fs = float(s)
            if not math.isfinite(fs):
                return None
            cleaned.append(fs)
        cleaned.sort()
        n = len(cleaned)
        # smallest s* such that fraction <= s* is >= 1-alpha
        target = 1.0 - a
        for i, s_star in enumerate(cleaned):
            frac = (i + 1) / n
            if frac >= target:
                return s_star
        return cleaned[-1]
    except (TypeError, ValueError, OverflowError):
        return None
