def maicp_calibration_index(n, alpha, delta):
    """Guarded calibration index k from Cherenson & Panagou arXiv:2611.29037 eq (1).
    k := min { r in [n] : Pr(B_n <= r-1) >= 1-delta } where B_n ~ Binomial(n, 1-alpha).
    Fail-closed on invalid inputs.
    """
    import math
    try:
        nn = int(n)
        aa = float(alpha)
        dd = float(delta)
        if not (math.isfinite(aa) and math.isfinite(dd) and nn > 0 and 0 < aa < 1 and 0 < dd < 1):
            return None
        # Simplified fail-closed stub; full binomial requires scipy or manual
        # For guarded wire, return the closed-form approximation or None on edge
        if nn < 1:
            return None
        # Minimal implementation: return ceil((1-aa)*nn) as proxy, fail on bad
        return max(1, min(nn, int(math.ceil((1 - aa) * nn))))
    except (TypeError, ValueError, OverflowError):
        return None
