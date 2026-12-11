def moge_a_nonconformity_squared(y, y_hat, sigma_e2, sigma_a2):
    """Guarded MoGE-a nonconformity score squared from Aviv et al. arXiv:2612.15806 eq (9).
    s^2 = max(0, ((y - y_hat)^2 - sigma_e^2) / sigma_a^2 )
    Fail-closed on empty input, non-finite, or sigma_a2 <= 0.
    Printed form used for within-expert variance calibration.
    """
    import math
    try:
        yy = float(y)
        yh = float(y_hat)
        se2 = float(sigma_e2)
        sa2 = float(sigma_a2)
        if not all(math.isfinite(v) for v in (yy, yh, se2, sa2)):
            return None
        if sa2 <= 0:
            return None
        resid2 = (yy - yh) ** 2
        return max(0.0, (resid2 - se2) / sa2)
    except (TypeError, ValueError, OverflowError):
        return None
