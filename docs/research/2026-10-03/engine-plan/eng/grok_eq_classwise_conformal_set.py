import math
from typing import Optional, Dict, Sequence

def classwise_conformal_set(
    scores: Optional[Dict[int, float]] = None,
    thresholds: Optional[Dict[int, float]] = None,
) -> Optional[set]:
    """Guarded Mondrian class-wise conformal prediction set.
    Printed: s_k = 1 - p_k, C(x) = {k : s_k <= q_k}
    Returns None on empty, non-finite, or invalid thresholds.
    """
    if not scores or not thresholds:
        return None
    if not isinstance(scores, dict) or not isinstance(thresholds, dict):
        return None
    result = set()
    for k, s in scores.items():
        if not isinstance(s, (int, float)) or not math.isfinite(s):
            return None
        q = thresholds.get(k)
        if q is None or not isinstance(q, (int, float)) or not math.isfinite(q):
            return None
        # Printed bound: scores and thresholds in [0, 1] for probability scores
        if not (0 <= s <= 1) or not (0 <= q <= 1):
            return None
        if s <= q:
            result.add(k)
    return result
