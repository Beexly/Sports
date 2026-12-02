"""Guarded function for CHC accounting from Varghese & Lomuscio arXiv:2611.37059 Prop 1.

1 - CHC = attacker + loose
ceiling - CHC = loose - error_budget
"""

def chc_accounting(chc: float, ceiling: float, attacker: float, loose: float, error_budget: float) -> dict:
    """Fail-closed accounting of certified harmful coverage shortfall.
    
    Returns dict with components; raises on invalid inputs that violate the identity.
    """
    if not (0 <= chc <= 1 and 0 <= ceiling <= 1 and 0 <= attacker <= 1 and 0 <= loose <= 1):
        raise ValueError("probabilities must be in [0,1]")
    shortfall = 1 - chc
    if abs(shortfall - (attacker + loose)) > 1e-6:
        raise ValueError("1 - CHC must equal attacker + loose")
    ceiling_diff = ceiling - chc
    if abs(ceiling_diff - (loose - error_budget)) > 1e-6:
        raise ValueError("ceiling - CHC must equal loose - error_budget")
    return {
        "shortfall": shortfall,
        "attacker": attacker,
        "loose": loose,
        "ceiling_diff": ceiling_diff,
        "error_budget": error_budget,
    }
