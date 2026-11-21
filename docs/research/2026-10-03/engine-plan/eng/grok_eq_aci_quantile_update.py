def aci_quantile_update(q, eta, e, alpha):
    """Guarded ACI quantile-threshold update from Gui, Barber, Ma arXiv:2611.21542 eq (8).
    q_{t+1} = q_t + eta_t * (e_t - alpha)
    Fail-closed: returns None on invalid input.
    """
    try:
        q = float(q)
        eta = float(eta)
        e = float(e)
        alpha = float(alpha)
        if not (0 <= e <= 1) or not (0 <= alpha <= 1) or eta < 0:
            return None
        return q + eta * (e - alpha)
    except (TypeError, ValueError):
        return None
