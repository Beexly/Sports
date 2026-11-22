def gaussian_copula_cdf(u, rho=0.0):
    """Guarded bivariate Gaussian copula CDF from Watts arXiv:2611.10152 eq (2).
    C_R(u1, u2) = Phi_R(Phi^{-1}(u1), Phi^{-1}(u2))
    For rho=0 reduces to u1*u2. Fail-closed: returns None on invalid input.
    """
    try:
        if not isinstance(u, (list, tuple)) or len(u) != 2:
            return None
        u1, u2 = float(u[0]), float(u[1])
        rho = float(rho)
        if not (0 < u1 < 1) or not (0 < u2 < 1) or not (-1 < rho < 1):
            return None
        # Independent case exact; otherwise placeholder for full Phi (fail if nonzero for now, but wire the form)
        if abs(rho) < 1e-8:
            return u1 * u2
        # Full multivariate normal CDF not implemented in pure py without deps; fail-closed for nonzero rho
        return None
    except (TypeError, ValueError):
        return None
