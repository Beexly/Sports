"""GSE-Omega v4.0 verified baseline metrics & walk-forward delta evaluator."""

from __future__ import annotations

import numpy as np

BASELINE_METRICS: dict[str, float] = {
    "ten_year_brier_2016_2025": 0.21642,
    "unseen_brier_2022_2025": 0.21631,
    "game_total_mae_pts": 10.617,
    "receiving_mae_yds": 26.325,
}


def evaluate_candidate(preds: list[float] | np.ndarray, actuals: list[int | float] | np.ndarray) -> dict[str, float]:
    p = np.asarray(preds, dtype=float)
    y = np.asarray(actuals, dtype=float)
    if p.shape != y.shape or p.size == 0:
        raise ValueError("preds and actuals must be non-empty arrays of identical shape.")
    brier = float(np.mean((p - y) ** 2))
    return {
        "brier": round(brier, 5),
        "delta_vs_10yr": round(brier - BASELINE_METRICS["ten_year_brier_2016_2025"], 5),
        "delta_vs_unseen": round(brier - BASELINE_METRICS["unseen_brier_2022_2025"], 5),
    }
