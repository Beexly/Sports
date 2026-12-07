def soft_elo_calibrated_target(beta, s):
    """Guarded soft target for Elo/BT: y_tilde = sigma(beta * s).
    From Kargi & Salinas arXiv:2606.13221 eq (5) (page open).
    Returns logistic(beta * s) if beta > 0 and both inputs finite numeric, else None (fail-closed).
    """
    import math
    try:
        bb = float(beta)
        ss = float(s)
        if not (math.isfinite(bb) and math.isfinite(ss)):
            return None
        if bb <= 0:
            return None
        z = bb * ss
        if not math.isfinite(z):
            return None
        # logistic
        if z >= 0:
            ez = math.exp(-z)
            return 1.0 / (1.0 + ez)
        else:
            ez = math.exp(z)
            return ez / (1.0 + ez)
    except (TypeError, ValueError, OverflowError):
        return None
