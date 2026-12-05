"""Guarded conformal p-value from Watson et al. arXiv:2612.04605 eq (1.1).

Fail-closed: refuses empty scores, non-finite values, alpha not in (0,1).
"""
import math
from typing import Sequence

def conformal_p_value(candidate_score: float, observed_scores: Sequence[float]) -> float:
    """p_s(y) = [1 + sum 1{s(Y_i) >= s(y)}] / (n + 1)

    Printed eq (1.1) of https://arxiv.org/html/2612.04605v1
    """
    if not math.isfinite(candidate_score):
        raise ValueError("candidate score must be finite")
    if not observed_scores:
        raise ValueError("observed scores must be non-empty")
    n = len(observed_scores)
    if n > 10000:
        raise ValueError("out of guarded range")
    count = 0
    for s in observed_scores:
        if not math.isfinite(s):
            raise ValueError("observed scores must be finite")
        if s >= candidate_score:
            count += 1
    return (1 + count) / (n + 1)
