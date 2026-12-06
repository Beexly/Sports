def scenario_conformal_score(residuals, scales):
    """Guarded scenario-level conformal score R_r = max |rho| / sigma.
    From Taghieh & Park arXiv:2611.41841 eq (22) (page open).
    Returns the max normalized residual if all finite positive scales, else None (fail-closed).
    """
    import math
    try:
        if not isinstance(residuals, (list, tuple)) or not isinstance(scales, (list, tuple)):
            return None
        if len(residuals) == 0 or len(residuals) != len(scales):
            return None
        max_r = None
        for rho, sig in zip(residuals, scales):
            if not (isinstance(rho, (int, float)) and isinstance(sig, (int, float))):
                return None
            fr = float(rho)
            fs = float(sig)
            if not math.isfinite(fr) or not math.isfinite(fs) or fs <= 0:
                return None
            ratio = abs(fr) / fs
            if max_r is None or ratio > max_r:
                max_r = ratio
        return max_r
    except (TypeError, ValueError, OverflowError, ZeroDivisionError):
        return None
