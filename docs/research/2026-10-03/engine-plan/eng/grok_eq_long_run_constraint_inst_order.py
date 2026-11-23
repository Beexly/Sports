import math

def long_run_constraint_inst_order(T, beta):
    """Guarded phase-transition order from Gui, Barber, Ma arXiv:2611.21542 eq (7).
    The minimax cumulative instantaneous deviation is of order T^{max{1/2, beta}}.
    Fail-closed: returns None on empty, non-finite, or parameter outside printed bound.
    """
    try:
        T = float(T)
        beta = float(beta)
        if not math.isfinite(T) or not math.isfinite(beta):
            return None
        if T <= 0 or not (0 <= beta <= 1):
            return None
        exponent = max(0.5, beta)
        return T ** exponent
    except (TypeError, ValueError):
        return None
