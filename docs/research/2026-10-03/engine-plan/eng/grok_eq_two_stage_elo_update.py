def two_stage_elo_update(theta_hat, K, s, p_hat):
    """Guarded Elo rating update: theta' = theta + K * (s - p_hat).
    From Hua & Weng arXiv:2612.04891 eq (1) (page open).
    Returns new rating if all inputs finite numeric and K>0, else None (fail-closed).
    """
    import math
    try:
        th = float(theta_hat)
        kk = float(K)
        ss = float(s)
        pp = float(p_hat)
        if not (math.isfinite(th) and math.isfinite(kk) and math.isfinite(ss) and math.isfinite(pp)):
            return None
        if kk <= 0:
            return None
        if not (0 <= ss <= 1 and 0 <= pp <= 1):
            return None
        return th + kk * (ss - pp)
    except (TypeError, ValueError, OverflowError):
        return None
