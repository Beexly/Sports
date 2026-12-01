def dcp_offset_update(b, eta_b, e, alpha):
    """Guarded DCP offset update from Wang Zhou Dobriban arXiv:2611.38217 eq in Alg. 1.
    b_{t+1} = b_t + eta_b * (e_t - alpha)
    Fail-closed: returns None on invalid input.
    """
    try:
        b = float(b)
        eta_b = float(eta_b)
        e = float(e)
        alpha = float(alpha)
        if not (0 <= e <= 1) or not (0 <= alpha <= 1) or eta_b < 0:
            return None
        return b + eta_b * (e - alpha)
    except (TypeError, ValueError):
        return None
