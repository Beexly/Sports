"""Sample CRPS from Lakatos 2610.24591.
Printed: CRPS(f, y) = 1/K sum |f_k - y| - 1/(2 K^2) sum sum |f_k - f_ell|
Guarded: returns None on empty, non-finite, or K < 1.
"""
from typing import Optional, Sequence
import math

def sample_crps(f: Sequence[float], y: float) -> Optional[float]:
    if not f or len(f) < 1:
        return None
    K = len(f)
    if not math.isfinite(y):
        return None
    for fk in f:
        if not math.isfinite(fk):
            return None
    abs_sum = sum(abs(fk - y) for fk in f)
    pair_sum = sum(abs(fk - fell) for fk in f for fell in f)
    return (1.0 / K) * abs_sum - (1.0 / (2 * K * K)) * pair_sum
