"""Wave 7 Steps 6-10 — Forecasting Eval, Bates-Granger Combination,
Judgmental Adjustment Ledger, Christoffersen/PIT Coverage, Rolling-Origin + Naive.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from intelligence.calibration.wave6_calibration_suite import (
    compute_frozen_ece,
    pit_diagnostics,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def diebold_mariano_test(
    e1: Sequence[float],
    e2: Sequence[float],
    power: int = 2,
) -> dict[str, Any]:
    """Diebold-Mariano (1995) equal predictive accuracy test on loss differential d_t = |e1|^p - |e2|^p."""
    a = np.asarray(e1, dtype=float)
    b = np.asarray(e2, dtype=float)
    d = (np.abs(a) ** power) - (np.abs(b) ** power)
    n = len(d)
    if n < 10:
        return {"n": n, "dm_stat": 0.0, "p_value": 1.0, "significant_p05": False}
    d_bar = float(np.mean(d))
    var = float(np.var(d, ddof=1))
    se = math.sqrt(max(1e-12, var / n))
    dm = d_bar / se
    p_val = 2.0 * (1.0 - _norm_cdf(abs(dm)))
    return {
        "n": int(n),
        "mean_loss_diff": round(d_bar, 6),
        "dm_stat": round(dm, 4),
        "p_value": round(p_val, 6),
        "significant_p05": bool(p_val < 0.05),
    }


def evaluate_forecast_and_payoff(
    p_model: Sequence[float],
    p_market: Sequence[float],
    y: Sequence[float],
    edge_threshold: float = 0.03,
) -> dict[str, Any]:
    """Step 6: Proper scoring (Brier, LogLoss) + flat-unit -110 payoff ROI + DM test."""
    pm = np.clip(np.asarray(p_model, dtype=float), 1e-6, 1.0 - 1e-6)
    pb = np.clip(np.asarray(p_market, dtype=float), 1e-6, 1.0 - 1e-6)
    ya = np.asarray(y, dtype=float)
    brier_m = float(np.mean((pm - ya) ** 2))
    brier_b = float(np.mean((pb - ya) ** 2))
    ll_m = float(-np.mean(ya * np.log(pm) + (1.0 - ya) * np.log(1.0 - pm)))
    ll_b = float(-np.mean(ya * np.log(pb) + (1.0 - ya) * np.log(1.0 - pb)))
    dm = diebold_mariano_test(pm - ya, pb - ya, power=2)

    # Flat-unit simulated -110 bet whenever |p_model - p_market| >= edge_threshold
    diff = pm - pb
    bet_home = diff >= edge_threshold
    bet_away = diff <= -edge_threshold
    bet_mask = bet_home | bet_away
    n_bets = int(np.sum(bet_mask))
    if n_bets > 0:
        won = np.where(bet_home, ya == 1.0, ya == 0.0)
        pnl = np.where(bet_mask, np.where(won, 100.0 / 110.0, -1.0), 0.0)
        roi = float(np.sum(pnl) / n_bets)
    else:
        roi = 0.0
    return {
        "n": int(len(ya)),
        "brier_model": round(brier_m, 6),
        "brier_market_naive": round(brier_b, 6),
        "logloss_model": round(ll_m, 6),
        "logloss_market_naive": round(ll_b, 6),
        "ece_model": compute_frozen_ece(pm, ya),
        "dm_vs_market": dm,
        "n_bets_at_edge_thresh": n_bets,
        "flat_110_roi": round(roi, 4),
    }


def bates_granger_weights(errors_matrix: np.ndarray, reg: float = 1e-4) -> np.ndarray:
    """Step 7: Bates-Granger (1969) min-variance optimal forecast combination weights: w = (Sigma^-1 1) / (1^T Sigma^-1 1)."""
    E = np.asarray(errors_matrix, dtype=float)  # shape (T, K)
    K = E.shape[1]
    cov = np.cov(E, rowvar=False, ddof=1)
    if cov.ndim == 0:
        return np.array([1.0])
    cov_reg = cov + reg * np.eye(K)
    inv = np.linalg.inv(cov_reg)
    ones = np.ones(K, dtype=float)
    raw = inv @ ones
    # Clip negative extreme weights on noisy colinear forecasters onto simplex if needed, keeping sum=1
    w = np.maximum(0.0, raw)
    if float(w.sum()) <= 1e-12:
        return np.ones(K) / K
    return w / float(w.sum())


def combine_bates_granger(preds_train: np.ndarray, y_train: np.ndarray, preds_eval: np.ndarray) -> dict[str, Any]:
    """Fit Bates-Granger weights strictly on training fold and combine OOS forecasts."""
    err_tr = np.asarray(preds_train, dtype=float) - np.asarray(y_train, dtype=float)[:, None]
    w = bates_granger_weights(err_tr)
    combined_eval = np.asarray(preds_eval, dtype=float) @ w
    return {
        "weights": [round(float(x), 4) for x in w],
        "combined_predictions": np.clip(combined_eval, 1e-6, 1.0 - 1e-6),
    }


class JudgmentalAdjustmentLedger:
    """Step 8: Track human/qualitative probability overrides vs unadjusted model accuracy."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else (REPO_ROOT / "data" / "calibration" / "judgmental_adjustment_ledger.jsonl")

    def record(
        self,
        game_id: str,
        surface: str,
        model_prob: float,
        adjusted_prob: float,
        reason: str,
        outcome: float | None = None,
    ) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "game_id": game_id,
            "surface": surface,
            "model_prob": round(float(model_prob), 4),
            "adjusted_prob": round(float(adjusted_prob), 4),
            "delta": round(float(adjusted_prob - model_prob), 4),
            "reason": reason,
            "outcome": outcome,
        }
        if outcome is not None:
            b_mod = (float(model_prob) - float(outcome)) ** 2
            b_adj = (float(adjusted_prob) - float(outcome)) ** 2
            entry["brier_improvement_over_model"] = round(b_mod - b_adj, 6)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
        return entry

    def summary(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"count": 0, "settled": 0, "net_brier_improvement": 0.0}
        rows = [json.loads(ln) for ln in self.path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        settled = [r for r in rows if r.get("outcome") is not None]
        imp = [float(r["brier_improvement_over_model"]) for r in settled if "brier_improvement_over_model" in r]
        return {
            "count": len(rows),
            "settled": len(settled),
            "net_brier_improvement": round(float(np.mean(imp)), 6) if imp else 0.0,
        }


def rolling_origin_benchmark(
    seasons: Sequence[int],
    p_model: Sequence[float],
    p_market: Sequence[float],
    y: Sequence[float],
    min_train_seasons: int = 3,
) -> dict[str, Any]:
    """Step 10: Rolling-origin evaluation requiring explicit naive/market benchmark column every fold."""
    sa = np.asarray(seasons, dtype=int)
    pm = np.asarray(p_model, dtype=float)
    pb = np.asarray(p_market, dtype=float)
    ya = np.asarray(y, dtype=float)
    uniq = sorted(int(s) for s in np.unique(sa))
    folds: list[dict[str, Any]] = []
    for i in range(min_train_seasons, len(uniq)):
        s_eval = uniq[i]
        m = sa == s_eval
        folds.append({
            "test_season": s_eval,
            "n": int(np.sum(m)),
            "brier_model": round(float(np.mean((pm[m] - ya[m]) ** 2)), 6),
            "brier_naive_0_5": round(float(np.mean((0.5 - ya[m]) ** 2)), 6),
            "brier_market": round(float(np.mean((pb[m] - ya[m]) ** 2)), 6),
        })
    return {
        "n_folds": len(folds),
        "has_naive_benchmark_column": True,
        "folds": folds,
    }
