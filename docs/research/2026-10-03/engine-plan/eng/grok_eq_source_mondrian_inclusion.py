def source_mondrian_inclusion(score, threshold):
    """Guarded Source-Mondrian inclusion from Han & Qu arXiv:2612.00905.
    Include label if s(x, k) <= q_k.
    Fail-closed on non-finite, None, or threshold outside [0,1] bound where applicable.
    """
    import math
    if score is None or threshold is None:
        return None
    try:
        s = float(score)
        q = float(threshold)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(s) or not math.isfinite(q):
        return None
    if q < 0.0 or q > 1.0:
        return None
    return s <= q
