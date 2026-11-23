"""Sign-flip best-of-many selection-bias correction (@yim0e X PM F8).

Corrects extreme single-game / rolling-window claims (`"best since 2022"`) when
entities have unequal opportunity counts (`n_windows`). Centers each entity's
series around the shared or entity baseline, performs Monte Carlo +/-1 residual
sign flips while preserving window counts `n_i`, and computes:
  - `raw_max`
  - `null_expected_max`
  - `selection_adjusted_excess = raw_max - null_expected_max`
  - `p_true_rank_1` (empirical share of draws where entity `i`'s adjusted score
    exceeds all peers' null maxima / finishes #1)
"""

from __future__ import annotations

from typing import Any
import numpy as np


def compute_sign_flip_max_correction(
    entity_series: dict[str, list[float]],
    *,
    n_trials: int = 1000,
    seed: int = 42,
    center_mode: str = "global",
) -> list[dict[str, Any]]:
    """Run @yim0e sign-flip selection-bias correction across variable-length entity series."""
    cleaned: dict[str, np.ndarray] = {}
    for key, vals in entity_series.items():
        arr = np.asarray([float(v) for v in vals if v is not None and not np.isnan(float(v))], dtype=np.float64)
        if arr.size > 0:
            cleaned[key] = arr

    if not cleaned:
        return []

    rng = np.random.default_rng(seed)
    all_vals = np.concatenate(list(cleaned.values()))
    global_mean = float(np.mean(all_vals))

    keys = sorted(cleaned.keys())
    k_count = len(keys)
    raw_maxes = np.array([float(np.max(cleaned[k])) for k in keys], dtype=np.float64)

    residuals: list[np.ndarray] = []
    centers: list[float] = []
    for k in keys:
        arr = cleaned[k]
        mu = float(np.mean(arr)) if center_mode == "entity" else global_mean
        centers.append(mu)
        residuals.append(arr - mu)

    null_max_draws = np.empty((n_trials, k_count), dtype=np.float64)
    for t in range(n_trials):
        for idx, res in enumerate(residuals):
            signs = rng.choice((-1.0, 1.0), size=res.size)
            null_series = centers[idx] + signs * res
            null_max_draws[t, idx] = float(np.max(null_series))

    # Build true-rank-1 probability: compare entity i's excess over its own null noise
    # against peer randomized draws (`obs_i - (null_draw_i - null_mean_i)` winning max).
    null_means = np.mean(null_max_draws, axis=0)
    debiased_draws = np.empty((n_trials, k_count), dtype=np.float64)
    for idx in range(k_count):
        # Under H0 of random residual sign fluctuations around entity baseline:
        # observed extremum minus centered fluctuation across peers
        fluct = null_max_draws[:, idx] - null_means[idx]
        debiased_draws[:, idx] = (raw_maxes[idx] - null_means[idx] + global_mean) - fluct

    winners = np.argmax(debiased_draws, axis=1)
    rows: list[dict[str, Any]] = []
    for idx, k in enumerate(keys):
        arr = cleaned[k]
        null_exp = float(null_means[idx])
        raw_m = float(raw_maxes[idx])
        excess = raw_m - null_exp
        p_first = float(np.mean(winners == idx))
        rows.append(
            {
                "entity": k,
                "n_windows": int(arr.size),
                "mean_value": round(float(np.mean(arr)), 4),
                "raw_max": round(raw_m, 4),
                "null_expected_max": round(null_exp, 4),
                "selection_adjusted_excess": round(excess, 4),
                "p_true_rank_1": round(p_first, 4),
            }
        )

    rows.sort(key=lambda r: (-r["selection_adjusted_excess"], -r["raw_max"]))
    for rank, r in enumerate(rows, start=1):
        r["adjusted_rank"] = rank
    return rows
