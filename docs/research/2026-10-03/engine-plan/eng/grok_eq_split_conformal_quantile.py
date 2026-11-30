"""Split conformal quantile level from Angelopoulos and Bates, arXiv:2107.07511.

Printed equation (step 3 / (2) related):

    q_level = ceil((n+1)*(1-alpha)) / n

Guarded: returns None on empty scores, non-finite inputs, alpha not in (0,1), or n=0.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Optional

IDENTITY = "angelopoulos_bates_2022_split_conformal_quantile"


def _finite_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def split_conformal_quantile_level(
    calibration_scores: Sequence[float] | None,
    alpha: float,
) -> Optional[float]:
    """Adjusted quantile level ceil((n+1)*(1-alpha))/n as printed.

    Does not compute the quantile itself; returns the level for use with empirical quantile.
    """
    if not _finite_number(alpha):
        return None
    alpha_f = float(alpha)
    if not (0.0 < alpha_f < 1.0):
        return None
    if calibration_scores is None or len(calibration_scores) == 0:
        return None
    for raw in calibration_scores:
        if not _finite_number(raw):
            return None
    n = len(calibration_scores)
    level = math.ceil((n + 1) * (1.0 - alpha_f)) / n
    if not math.isfinite(level) or level <= 0.0 or level > 1.0:
        return None
    return level


COLUMN_BACKED_FUNCS: Sequence[str] = ("split_conformal_quantile_level",)
