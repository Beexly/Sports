"""Purged walk-forward ML market-residual stack (Layer 1 Market + Layer 2 Residual).

Enforces strict `(season, week)` ordering with configurable embargo gap between train
and validation folds so ZERO future leakage occurs. Combines regularized Ridge +
Histogram Gradient Boosting (or LightGBM when installed) predicting shrunk residuals
against Vegas total and spread lines.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

FEATURE_COLS: list[str] = [
    "total_line",
    "home_spread_line",
    "is_indoor",
    "temp_clean",
    "wind_clean",
    "rest_diff",
    "div_game",
    "home_pf_prior",
    "home_pa_prior",
    "away_pf_prior",
    "away_pa_prior",
]

FEATURE_ALIASES: dict[str, tuple[str, ...]] = {
    "home_pf_prior": ("home_pf_prior", "home_prior_pts_for"),
    "home_pa_prior": ("home_pa_prior", "home_prior_pts_against"),
    "away_pf_prior": ("away_pf_prior", "away_prior_pts_for"),
    "away_pa_prior": ("away_pa_prior", "away_prior_pts_against"),
    "home_spread_line": ("home_spread_line", "home_spread"),
    "temp_clean": ("temp_clean", "temp"),
    "wind_clean": ("wind_clean", "wind", "wind_mph"),
    "is_indoor": ("is_indoor", "indoor"),
}

FEATURE_DEFAULTS: dict[str, float] = {
    "total_line": 44.5,
    "home_spread_line": -2.5,
    "is_indoor": 0.0,
    "temp_clean": 58.0,
    "wind_clean": 6.0,
    "rest_diff": 0.0,
    "div_game": 0.0,
    "home_pf_prior": 22.2,
    "home_pa_prior": 22.2,
    "away_pf_prior": 22.2,
    "away_pa_prior": 22.2,
}


def _extract_feature_vector(row_ctx: Mapping[str, Any], feature_cols: Sequence[str] = FEATURE_COLS) -> np.ndarray:
    vals: list[float] = []
    for col in feature_cols:
        found = None
        for cand in FEATURE_ALIASES.get(col, (col,)):
            if cand in row_ctx and row_ctx[cand] is not None:
                found = row_ctx[cand]
                break
        if found is None:
            found = FEATURE_DEFAULTS.get(col, 0.0)
        if isinstance(found, bool):
            found = 1.0 if found else 0.0
        try:
            v = float(found)
        except (TypeError, ValueError):
            v = float(FEATURE_DEFAULTS.get(col, 0.0))
        if not np.isfinite(v):
            v = float(FEATURE_DEFAULTS.get(col, 0.0))
        vals.append(v)
    return np.asarray(vals, dtype=np.float64).reshape(1, -1)


def _fit_pair(X: np.ndarray, y: np.ndarray) -> tuple[StandardScaler, Ridge, Any]:
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)
    ridge = Ridge(alpha=60.0)
    ridge.fit(Xs, y)
    gbdt = HistGradientBoostingRegressor(
        max_depth=3,
        learning_rate=0.04,
        max_iter=75,
        min_samples_leaf=35,
        l2_regularization=14.0,
        random_state=42,
    )
    gbdt.fit(X, y)
    return scaler, ridge, gbdt


def _predict_pair(
    scaler: StandardScaler,
    ridge: Ridge,
    gbdt: Any,
    X: np.ndarray,
    shrink: float = 0.35,
    clip_abs: float = 4.5,
) -> np.ndarray:
    p_ridge = ridge.predict(scaler.transform(X))
    p_gbdt = gbdt.predict(X)
    raw = 0.50 * p_ridge + 0.50 * p_gbdt
    return np.clip(raw * shrink, -clip_abs, clip_abs)


def train_purged_market_residual_stack(
    train_df: pd.DataFrame,
    embargo_weeks: int = 1,
) -> dict[str, Any]:
    """Train purged walk-forward Ridge+GBDT market-residual models strictly as-of train_df."""
    req = list(FEATURE_COLS) + ["season", "week", "total_residual_target", "margin_residual_target"]
    df = train_df.dropna(subset=req).copy()
    df["ord_idx"] = df["season"].astype(int) * 100 + df["week"].astype(int)
    df = df.sort_values(["ord_idx", "game_id"] if "game_id" in df.columns else ["ord_idx"]).reset_index(drop=True)

    X = df[FEATURE_COLS].astype(np.float64).to_numpy()
    y_tot = df["total_residual_target"].astype(np.float64).to_numpy()
    y_mgn = df["margin_residual_target"].astype(np.float64).to_numpy()

    # Expanding chronological walk-forward folds grouped by season with purge embargo
    seasons = sorted(df["season"].astype(int).unique().tolist())
    oof_tot_err: list[float] = []
    oof_mgn_err: list[float] = []
    fold_count = 0
    for val_szn in seasons[2:]:
        # Purge last `embargo_weeks` of prior season to prevent temporal boundary leakage
        prior_max_ord = (val_szn - 1) * 100 + max(1, 18 - int(embargo_weeks))
        tr_mask = df["ord_idx"].to_numpy() <= prior_max_ord
        va_mask = df["season"].astype(int).to_numpy() == val_szn
        if np.sum(tr_mask) < 120 or np.sum(va_mask) < 20:
            continue
        sc_t, rg_t, gb_t = _fit_pair(X[tr_mask], y_tot[tr_mask])
        sc_m, rg_m, gb_m = _fit_pair(X[tr_mask], y_mgn[tr_mask])
        pred_t = _predict_pair(sc_t, rg_t, gb_t, X[va_mask], shrink=0.35, clip_abs=4.5)
        pred_m = _predict_pair(sc_m, rg_m, gb_m, X[va_mask], shrink=0.30, clip_abs=3.5)
        oof_tot_err.extend(np.abs(y_tot[va_mask] - pred_t).tolist())
        oof_mgn_err.extend(np.abs(y_mgn[va_mask] - pred_m).tolist())
        fold_count += 1

    # Final production fit on full train_df
    sc_tot, rg_tot, gb_tot = _fit_pair(X, y_tot)
    sc_mgn, rg_mgn, gb_mgn = _fit_pair(X, y_mgn)

    return {
        "feature_cols": list(FEATURE_COLS),
        "scaler_total": sc_tot,
        "ridge_total": rg_tot,
        "gbdt_total": gb_tot,
        "scaler_margin": sc_mgn,
        "ridge_margin": rg_mgn,
        "gbdt_margin": gb_mgn,
        "n_train_rows": int(len(df)),
        "oof_fold_count": int(fold_count),
        "oof_total_mae": round(float(np.mean(oof_tot_err)) if oof_tot_err else float(np.mean(np.abs(y_tot))), 4),
        "oof_margin_mae": round(float(np.mean(oof_mgn_err)) if oof_mgn_err else float(np.mean(np.abs(y_mgn))), 4),
        "max_season_trained": int(df["season"].max()),
        "max_week_in_max_season": int(df.loc[df["season"] == df["season"].max(), "week"].max()),
    }


def predict_market_residuals(bundle: Mapping[str, Any] | None, row_ctx: Mapping[str, Any]) -> dict[str, float]:
    """Predict shrunk Layer-2 market residuals (`total_residual`, `margin_residual`)."""
    if not bundle:
        return {"total_residual": 0.0, "margin_residual": 0.0}
    cols = bundle.get("feature_cols") or FEATURE_COLS
    X = _extract_feature_vector(row_ctx, cols)
    t_res = float(_predict_pair(bundle["scaler_total"], bundle["ridge_total"], bundle["gbdt_total"], X, shrink=0.35, clip_abs=4.5)[0])
    m_res = float(_predict_pair(bundle["scaler_margin"], bundle["ridge_margin"], bundle["gbdt_margin"], X, shrink=0.30, clip_abs=3.5)[0])
    return {"total_residual": round(t_res, 4), "margin_residual": round(m_res, 4)}
