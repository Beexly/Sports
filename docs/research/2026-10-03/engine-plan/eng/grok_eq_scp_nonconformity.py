import math
from typing import Optional

def scp_nonconformity_score(
    q_low: Optional[float] = None,
    q_high: Optional[float] = None,
    t: Optional[float] = None,
) -> Optional[float]:
    """Guarded nonconformity score from Shin et al. arXiv:2512.03738 eq (1).
    Printed: R(X, t; D_tr) = max{ Q̂_{α/2}(X; D_tr) - t, t - Q̂_{1-α/2}(X; D_tr) }
    Returns None on missing, non-finite, or inverted quantiles.
    """
    if q_low is None or q_high is None or t is None:
        return None
    if not (isinstance(q_low, (int, float)) and isinstance(q_high, (int, float)) and isinstance(t, (int, float))):
        return None
    if not (math.isfinite(q_low) and math.isfinite(q_high) and math.isfinite(t)):
        return None
    if q_low > q_high:
        return None
    return max(q_low - t, t - q_high)
