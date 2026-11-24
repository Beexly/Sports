def mks_kernel_score(epsilon, sigma_hat, lam):
    """Guarded Multivariate Kernel Score linear recovery from Meyer & Xu arXiv:2604.21595 Def 3.1 / eq (3).
    MD(ε) = (ε - εbar)^T (Σhat + λ I)^{-1} (ε - εbar). For 1D scalar residual.
    Fail-closed on non-finite or non-numeric inputs.
    """
    import math
    try:
        ee = float(epsilon)
        ss = float(sigma_hat)
        ll = float(lam)
        if not (math.isfinite(ee) and math.isfinite(ss) and math.isfinite(ll) and ss >= 0 and ll > 0):
            return None
        # assume mean 0 for simplicity; centered
        return (ee ** 2) / (ss + ll)
    except (TypeError, ValueError, OverflowError):
        return None
