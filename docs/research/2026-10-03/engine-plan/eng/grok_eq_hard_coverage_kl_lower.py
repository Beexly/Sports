def hard_coverage_kl_lower(q, alpha):
    """Guarded lower bound on KL from Liu arXiv:2611.22646 eq (2).
    kl(q || alpha) >= 2 * (q - alpha)**2
    Fail-closed: returns None on invalid input.
    """
    try:
        qf = float(q)
        af = float(alpha)
        if not (0 < af < 1) or not (0 <= qf <= 1):
            return None
        return 2.0 * (qf - af) ** 2
    except (TypeError, ValueError):
        return None
