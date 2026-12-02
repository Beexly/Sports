def sharing_var_diff(weights, pairwise_covs):
    """Guarded variance difference from Sun et al. arXiv:2612.00629 Proposition 2.
    Var_shared(T) - Var_indep(T) = sum_{u != v} w_u w_v Cov(h(Y_u), h(Y_v)).
    Fail-closed on empty, non-finite, or mismatched inputs.
    """
    import math
    try:
        if not weights or not pairwise_covs:
            return None
        if len(weights) != len(pairwise_covs):
            return None
        total = 0.0
        for w, cov in zip(weights, pairwise_covs):
            ww = float(w)
            cc = float(cov)
            if not (math.isfinite(ww) and math.isfinite(cc)):
                return None
            total += ww * cc
        return total
    except (TypeError, ValueError, OverflowError):
        return None
