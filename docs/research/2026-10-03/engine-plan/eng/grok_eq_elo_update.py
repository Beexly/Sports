def elo_update(theta, K, s, p_hat):
    """Guarded Elo update from printed eq (1) of Hua & Weng 2026: theta' = theta + K*(s - p_hat).
    Returns None on empty, non-finite, or K outside (0, inf)."""
    if theta is None or K is None or s is None or p_hat is None:
        return None
    try:
        theta = float(theta)
        K = float(K)
        s = float(s)
        p_hat = float(p_hat)
    except (TypeError, ValueError):
        return None
    import math
    if not all(math.isfinite(x) for x in (theta, K, s, p_hat)):
        return None
    if K <= 0:
        return None
    if not (0 <= s <= 1) or not (0 <= p_hat <= 1):
        return None
    return theta + K * (s - p_hat)
