"""CFBQuant AQ Production Score & cfbfastR-cfb-data pipeline."""

from __future__ import annotations

import numpy as np

RIDGE_LAMBDA = 50.0
GLOSSARY_METRIC_COUNT = 264
CFBFASTR_PBP_RELEASE_TEMPLATE = (
    "https://github.com/sportsdataverse/cfbfastR-cfb-data/releases/download/"
    "cfbfastR_pbp/play_by_play_{season}.parquet"
)


def is_garbage_time(quarter: int, score_diff: float) -> bool:
    """Standard CFBQuant garbage-time exclusion filter."""
    margin = abs(float(score_diff))
    if quarter == 3 and margin > 28.0:
        return True
    if quarter >= 4 and margin > 21.0:
        return True
    return False


def fit_ridge_opponent_adjusted(X: np.ndarray, y: np.ndarray, ridge_lambda: float = RIDGE_LAMBDA) -> np.ndarray:
    """Closed-form ridge regression (X^T X + lambda I)^-1 X^T y with lambda=50 default."""
    if X.ndim != 2 or y.ndim != 1 or X.shape[0] != y.shape[0]:
        raise ValueError("Shape mismatch between design matrix X and target y.")
    n_features = X.shape[1]
    xtx = X.T @ X + ridge_lambda * np.eye(n_features, dtype=float)
    return np.linalg.solve(xtx, X.T @ y)


def compute_aq_production_scores(plays: list[dict]) -> list[dict]:
    """Filter garbage time and compute opponent-adjusted AQ Production Scores."""
    clean = [p for p in plays if not is_garbage_time(int(p.get("quarter", 1)), float(p.get("score_diff", 0.0)))]
    if not clean:
        return []
    teams = sorted({p["offense"] for p in clean} | {p["defense"] for p in clean})
    idx = {t: i for i, t in enumerate(teams)}
    X = np.zeros((len(clean), len(teams) * 2), dtype=float)
    y = np.zeros(len(clean), dtype=float)
    for row_i, p in enumerate(clean):
        X[row_i, idx[p["offense"]]] = 1.0
        X[row_i, len(teams) + idx[p["defense"]]] = -1.0
        y[row_i] = float(p.get("epa", 0.0))
    weights = fit_ridge_opponent_adjusted(X, y, ridge_lambda=RIDGE_LAMBDA)
    return [
        {
            "team": team,
            "aq_offense": round(float(weights[i]), 6),
            "aq_defense": round(float(weights[len(teams) + i]), 6),
            "aq_production_score": round(float(weights[i] + weights[len(teams) + i]), 6),
            "ridge_lambda": RIDGE_LAMBDA,
        }
        for i, team in enumerate(teams)
    ]
