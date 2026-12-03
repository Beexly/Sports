def fleet_aggregation_sum(sites):
    """Guarded fleet aggregation sum from Moradi et al. arXiv:2602.02583 eq (2).
    x_{0,t} = sum_{i=1}^N x_{i,t}.
    Fail-closed on non-finite, non-numeric, or empty inputs.
    """
    import math
    try:
        if not sites or not hasattr(sites, "__iter__"):
            return None
        total = 0.0
        for x in sites:
            xx = float(x)
            if not math.isfinite(xx):
                return None
            total += xx
        return total
    except (TypeError, ValueError, OverflowError):
        return None
