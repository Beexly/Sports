def watts_rank_pseudo_observation(rank, n):
    """Guarded rank-based pseudo-observation from Watts arXiv:2611.10152 eq (3).
    \hat{u} = r / (n + 1).
    Fail-closed on non-finite, non-numeric, or invalid (rank <=0 or >n) inputs.
    """
    import math
    try:
        rr = float(rank)
        nn = float(n)
        if not (math.isfinite(rr) and math.isfinite(nn)):
            return None
        if nn <= 0 or rr < 0 or rr > nn:
            return None
        return rr / (nn + 1.0)
    except (TypeError, ValueError, OverflowError):
        return None
