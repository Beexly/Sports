import math

def barber_tibshirani_cp_quantile(scores, alpha):
    """Guarded conformal prediction quantile from Barber and Tibshirani arXiv:2504.02292 eq (3).
    Quantile_{1-alpha}(S_1^y, ..., S_{n+1}^y).
    Fail-closed on empty input, non-finite scores, or alpha outside (0, 1).
    """
    try:
        if not scores or not isinstance(scores, (list, tuple)):
            return None
        a = float(alpha)
        if not (math.isfinite(a) and 0 < a < 1):
            return None
        finite_scores = []
        for s in scores:
            fs = float(s)
            if not math.isfinite(fs):
                return None
            finite_scores.append(fs)
        if not finite_scores:
            return None
        # Empirical quantile: sort and pick the appropriate index
        sorted_scores = sorted(finite_scores)
        n = len(sorted_scores)
        # Level tau = 1 - alpha, quantile index
        tau = 1.0 - a
        # Standard empirical quantile index (0-based)
        idx = math.ceil(tau * n) - 1
        if idx < 0:
            idx = 0
        if idx >= n:
            idx = n - 1
        return sorted_scores[idx]
    except (TypeError, ValueError, OverflowError):
        return None
