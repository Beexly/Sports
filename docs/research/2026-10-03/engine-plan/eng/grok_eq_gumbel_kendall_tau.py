def gumbel_kendall_tau(theta):
    """Guarded Gumbel Kendall tau from Hofert et al. arXiv:1108.6032 Table 2.
    τ = (θ - 1)/θ for θ ≥ 1.
    Fail-closed on non-finite, non-numeric, or θ < 1.
    """
    import math
    try:
        th = float(theta)
        if not math.isfinite(th) or th < 1.0:
            return None
        return (th - 1.0) / th
    except (TypeError, ValueError, OverflowError):
        return None
