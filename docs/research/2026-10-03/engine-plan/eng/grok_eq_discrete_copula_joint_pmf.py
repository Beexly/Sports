"""Discrete copula joint PMF as printed in arXiv:1908.00823 eq (1).

c_theta(F1(y1), F2(y2)) = C(F1(y1), F2(y2)) - C(F1(y1-1), F2(y2))
                        - C(F1(y1), F2(y2-1)) + C(F1(y1-1), F2(y2-1)).

Missing inputs, non-integer y, F outside [0,1], invalid C, or math failure -> null.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math
from typing import Callable


def discrete_copula_joint_pmf(
    y1: int | None,
    y2: int | None,
    F1: Callable[[int], float] | None,
    F2: Callable[[int], float] | None,
    C: Callable[[float, float], float] | None,
) -> float | None:
    if y1 is None or y2 is None or F1 is None or F2 is None or C is None:
        return None
    try:
        yi = int(y1)
        yj = int(y2)
        if yi < 0 or yj < 0:
            return None
        f1 = F1(yi)
        f2 = F2(yj)
        f1m = F1(yi - 1) if yi > 0 else 0.0
        f2m = F2(yj - 1) if yj > 0 else 0.0
        for v in (f1, f2, f1m, f2m):
            if not math.isfinite(v) or not (0.0 <= v <= 1.0):
                return None
        res = C(f1, f2) - C(f1m, f2) - C(f1, f2m) + C(f1m, f2m)
        if not math.isfinite(res) or res < 0.0 or res > 1.0:
            return None
        return res
    except (ValueError, OverflowError, ZeroDivisionError, TypeError, IndexError):
        return None
