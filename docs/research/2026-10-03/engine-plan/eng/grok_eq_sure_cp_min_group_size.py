def sure_cp_min_group_size(rho, c):
    """Guarded min group size L_{rho,c} from Feng et al. arXiv:2612.12149 eq (6).
    L = ceil( (1/rho - 1) / c )
    Fail-closed on empty, non-finite, non-positive rho or c, or rho >= 1.
    Printed bound: rho = 0.05, c = 2 yields L = 10.
    """
    import math
    try:
        r = float(rho)
        cc = float(c)
        if not (math.isfinite(r) and math.isfinite(cc)):
            return None
        if r <= 0 or r >= 1 or cc <= 0:
            return None
        return math.ceil((1.0 / r - 1.0) / cc)
    except (TypeError, ValueError, OverflowError):
        return None
