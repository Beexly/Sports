"""Purged Walk-Forward Empirical Experiments for Referee Crews, Rest Differentials & Weather/Roof.

Evaluates candidate game-environment hypotheses strictly out-of-sample (train 2019-2023 REG,
OOS test 2024-2026 W10 REG) against closing market lines (`total_line` / `spread_line`) from
`data/nflverse/schedules_games_through_2026_w10.parquet`:
  - Experiment E1 (`referee_crew_totals_fwl_residual`): pre-game Empirical-Bayes shrunk referee
    crew total residuals predicting `total - total_line`.
  - Experiment E2a/E2b (`rest_differential_fwl_spread_residual`): linear rest differential vs
    non-linear rest spots predicting FWL spread residual `result - spread_line`, compared against
    the unresidualized `result ~ rest_diff` slope to test market pricing efficiency.
  - Experiment E3 (`outdoor_wind_cold_roof_posture_fwl_totals_residual`): outdoor roof-posture
    wind (>15 mph) and cold (<32 F) features predicting `total - total_line` overall and on
    the active high-wind outdoor slice.

Honesty contract: NO weight is promoted unless BOTH `delta_mae < 0`, `rademacher_p <= 0.05`,
and `paired_brier_eb_lcb > 0.0`. All failing or marginal candidates remain locked at
`TESTED_NULL_HOLD`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.frozen.score_walkforward_calibration_v1 import (  # noqa: E402
    paired_brier_empirical_bernstein_lcb,
)

SCHEDULES_PATH = REPO_ROOT / "data" / "nflverse" / "schedules_games_through_2026_w10.parquet"
DEFAULT_OUT_PATH = (
    REPO_ROOT / "data" / "engine" / "wave5_referee_rest_weather_walkforward_2026_11_21.json"
)
SEED = 20261121


def _normal_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def rademacher_sign_flip_pvalue(
    improvements: np.ndarray,
    n_draws: int = 10000,
    seed: int = SEED,
) -> float:
    """One-sided Rademacher sign-flip p-value on per-game absolute-error reduction."""
    arr = np.asarray(improvements, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    n = int(arr.shape[0])
    if n < 2:
        return 1.0
    obs_mean = float(np.mean(arr))
    rng = np.random.default_rng(seed)
    chunk = 2000
    exceed = 0
    done = 0
    while done < n_draws:
        m = min(chunk, n_draws - done)
        signs = rng.choice([-1.0, 1.0], size=(m, n))
        means = (signs @ arr) / float(n)
        exceed += int(np.sum(means >= obs_mean))
        done += m
    return round(float(exceed + 1) / float(n_draws + 1), 6)


def _ridge_fit(X: np.ndarray, y: np.ndarray, alpha: float) -> np.ndarray:
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    p = X.shape[1]
    XtX = X.T @ X + alpha * np.eye(p, dtype=np.float64)
    Xty = X.T @ y
    return np.linalg.solve(XtX, Xty)


def _ols_slope(x: np.ndarray, y: np.ndarray) -> float:
    mx = float(np.mean(x))
    my = float(np.mean(y))
    denom = float(np.sum((x - mx) ** 2))
    if denom <= 1e-12:
        return 0.0
    return round(float(np.sum((x - mx) * (y - my)) / denom), 6)


def _load_clean_schedules(schedules_path: Path = SCHEDULES_PATH) -> pd.DataFrame:
    df = pd.read_parquet(schedules_path)
    sub = df[
        (df["game_type"] == "REG")
        & (df["season"] >= 2019)
        & (df["season"] <= 2026)
        & df["away_score"].notna()
        & df["home_score"].notna()
        & df["result"].notna()
        & df["total"].notna()
        & df["spread_line"].notna()
        & df["total_line"].notna()
    ].copy()
    sub["season"] = sub["season"].astype(int)
    sub["week"] = sub["week"].astype(int)
    sub["game_id"] = sub["game_id"].astype(str)
    sub = sub.sort_values(["season", "week", "game_id"]).reset_index(drop=True)
    sub["total_residual"] = sub["total"].astype(float) - sub["total_line"].astype(float)
    sub["margin_residual"] = sub["result"].astype(float) - sub["spread_line"].astype(float)
    return sub


def compute_strict_causal_referee_priors(
    df: pd.DataFrame,
    shrinkage_k: float = 25.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Return `(eb_shrunk_prior, prev_game_count)` strictly before each game row."""
    n_rows = len(df)
    priors = np.zeros(n_rows, dtype=np.float64)
    counts = np.zeros(n_rows, dtype=np.int64)
    sum_by_ref: dict[str, float] = {}
    cnt_by_ref: dict[str, int] = {}

    refs = df["referee"].fillna("").astype(str).tolist()
    residuals = df["total_residual"].astype(float).tolist()
    for idx, (ref_name, tot_res) in enumerate(zip(refs, residuals)):
        clean_ref = ref_name.strip()
        if clean_ref:
            c = cnt_by_ref.get(clean_ref, 0)
            s = sum_by_ref.get(clean_ref, 0.0)
            counts[idx] = c
            if c > 0:
                raw_mean = s / float(c)
                priors[idx] = (float(c) / (float(c) + shrinkage_k)) * raw_mean
            cnt_by_ref[clean_ref] = c + 1
            sum_by_ref[clean_ref] = s + float(tot_res)
    return priors, counts


def _evaluate_binary_residual_brier(
    y_binary: np.ndarray,
    pred_res: np.ndarray,
    train_sigma: float,
    non_push_mask: np.ndarray,
) -> dict[str, Any]:
    yt = y_binary[non_push_mask].astype(int).tolist()
    if len(yt) < 2:
        return {
            "n_non_push": int(len(yt)),
            "brier_market": None,
            "brier_model": None,
            "paired_brier_eb_lcb": -1.0,
        }
    sigma = max(1.0, float(train_sigma))
    p_mkt = [0.5] * len(yt)
    p_mod = [
        min(0.95, max(0.05, _normal_cdf(float(val) / sigma)))
        for val in pred_res[non_push_mask]
    ]
    eb = paired_brier_empirical_bernstein_lcb(yt, p_mkt, p_mod)
    b_mkt = float(np.mean([(0.5 - y) ** 2 for y in yt]))
    b_mod = float(np.mean([(p - y) ** 2 for p, y in zip(p_mod, yt)]))
    return {
        "n_non_push": int(len(yt)),
        "brier_market": round(b_mkt, 6),
        "brier_model": round(b_mod, 6),
        "paired_brier_eb_lcb": eb["lcb"],
    }


def _score_oos_regression(
    y_actual_res: np.ndarray,
    pred_res: np.ndarray,
    train_sigma: float,
) -> dict[str, Any]:
    err_mkt = np.abs(y_actual_res)
    err_mod = np.abs(y_actual_res - pred_res)
    mae_mkt = float(np.mean(err_mkt))
    mae_mod = float(np.mean(err_mod))
    rmse_mkt = float(np.sqrt(np.mean(y_actual_res**2)))
    rmse_mod = float(np.sqrt(np.mean((y_actual_res - pred_res) ** 2)))
    ss_tot = float(np.sum((y_actual_res - np.mean(y_actual_res)) ** 2))
    ss_res = float(np.sum((y_actual_res - pred_res) ** 2))
    oos_r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-12 else 0.0
    rad_p = rademacher_sign_flip_pvalue(err_mkt - err_mod)

    non_push = np.abs(y_actual_res) > 1e-9
    y_bin = (y_actual_res > 0.0).astype(int)
    brier_info = _evaluate_binary_residual_brier(y_bin, pred_res, train_sigma, non_push)
    eb_lcb = float(brier_info["paired_brier_eb_lcb"])
    delta_mae = mae_mod - mae_mkt
    promoted = (delta_mae < 0.0) and (rad_p <= 0.05) and (eb_lcb > 0.0)

    return {
        "n_test": int(len(y_actual_res)),
        "mae_market": round(mae_mkt, 6),
        "mae_model": round(mae_mod, 6),
        "delta_mae": round(delta_mae, 6),
        "rmse_market": round(rmse_mkt, 6),
        "rmse_model": round(rmse_mod, 6),
        "oos_r2_residual": round(oos_r2, 6),
        "rademacher_p": rad_p,
        **brier_info,
        "verdict": "PROMOTED_CANDIDATE" if promoted else "TESTED_NULL_HOLD",
    }


def run_experiments(schedules_df: pd.DataFrame | None = None) -> dict[str, Any]:
    df = _load_clean_schedules() if schedules_df is None else schedules_df.copy()
    df = df.sort_values(["season", "week", "game_id"]).reset_index(drop=True)
    if "total_residual" not in df.columns:
        df["total_residual"] = df["total"].astype(float) - df["total_line"].astype(float)
    if "margin_residual" not in df.columns:
        df["margin_residual"] = df["result"].astype(float) - df["spread_line"].astype(float)

    train_mask = (df["season"] >= 2019) & (df["season"] <= 2023)
    test_mask = (df["season"] >= 2024) & (df["season"] <= 2026)

    spread_result_corr = round(
        float(df[["result", "spread_line"]].corr().iloc[0, 1]),
        6,
    )

    # ---- Experiment E1: Referee Crew Totals FWL Residual ----
    ref_prior, ref_cnt = compute_strict_causal_referee_priors(df, shrinkage_k=25.0)
    e1_tr = train_mask.to_numpy() & (ref_cnt >= 5)
    e1_te = test_mask.to_numpy()
    beta_ref = float(_ridge_fit(ref_prior[e1_tr], df.loc[e1_tr, "total_residual"].to_numpy(), 25.0)[0])
    e1_sigma = float(np.std(df.loc[train_mask, "total_residual"].to_numpy(), ddof=1))
    e1_pred = beta_ref * ref_prior[e1_te]
    e1_metrics = _score_oos_regression(df.loc[e1_te, "total_residual"].to_numpy(), e1_pred, e1_sigma)
    e1 = {
        "experiment": "E1_referee_crew_totals_fwl_residual",
        "n_train": int(np.sum(e1_tr)),
        "beta_ref": round(beta_ref, 6),
        "shrinkage_k": 25.0,
        "ridge_alpha": 25.0,
        **e1_metrics,
    }

    # ---- Experiment E2: Rest Differential Linear (E2a) & Non-Linear (E2b) ----
    rest_df_mask = df["home_rest"].notna() & df["away_rest"].notna()
    rest_diff = np.clip(
        (df["home_rest"].fillna(7.0) - df["away_rest"].fillna(7.0)).to_numpy(dtype=np.float64),
        -7.0,
        7.0,
    )
    e2_tr = train_mask.to_numpy() & rest_df_mask.to_numpy()
    e2_te = test_mask.to_numpy() & rest_df_mask.to_numpy()
    y_margin_tr = df.loc[e2_tr, "margin_residual"].to_numpy(dtype=np.float64)
    y_margin_te = df.loc[e2_te, "margin_residual"].to_numpy(dtype=np.float64)
    e2_sigma = float(np.std(y_margin_tr, ddof=1))

    raw_rest_slope_all = _ols_slope(
        rest_diff[rest_df_mask.to_numpy()],
        df.loc[rest_df_mask, "result"].to_numpy(dtype=np.float64),
    )
    fwl_rest_slope_all = _ols_slope(
        rest_diff[rest_df_mask.to_numpy()],
        df.loc[rest_df_mask, "margin_residual"].to_numpy(dtype=np.float64),
    )

    beta_e2a = float(_ridge_fit(rest_diff[e2_tr], y_margin_tr, 50.0)[0])
    e2a_pred = beta_e2a * rest_diff[e2_te]
    e2a = {
        "experiment": "E2a_rest_differential_linear_fwl_spread",
        "n_train": int(np.sum(e2_tr)),
        "beta_rest_linear": round(beta_e2a, 6),
        "ols_slope_raw_result_per_rest_day": raw_rest_slope_all,
        "ols_slope_fwl_residual_per_rest_day": fwl_rest_slope_all,
        **_score_oos_regression(y_margin_te, e2a_pred, e2_sigma),
    }

    home_rest = df["home_rest"].fillna(7.0).to_numpy(dtype=np.float64)
    away_rest = df["away_rest"].fillna(7.0).to_numpy(dtype=np.float64)
    X_nl = np.column_stack(
        [
            ((away_rest <= 6.0) & ((home_rest - away_rest) >= 2.0)).astype(np.float64),
            ((home_rest >= 13.0) & (away_rest <= 8.0)).astype(np.float64),
            ((away_rest >= 13.0) & (home_rest <= 8.0)).astype(np.float64),
        ]
    )
    beta_e2b = _ridge_fit(X_nl[e2_tr], y_margin_tr, 50.0)
    e2b_pred = X_nl[e2_te] @ beta_e2b
    e2b = {
        "experiment": "E2b_rest_situational_spots_fwl_spread",
        "n_train": int(np.sum(e2_tr)),
        "beta_short_away_disadvantage": round(float(beta_e2b[0]), 6),
        "beta_home_post_bye": round(float(beta_e2b[1]), 6),
        "beta_away_post_bye": round(float(beta_e2b[2]), 6),
        **_score_oos_regression(y_margin_te, e2b_pred, e2_sigma),
    }

    # ---- Experiment E3: Outdoor Roof Posture + Wind + Cold Totals Residual ----
    is_outdoor = df["roof"].fillna("").astype(str).str.lower().isin(["outdoors", "open"]).to_numpy()
    wind_val = pd.to_numeric(df["wind"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
    temp_val = pd.to_numeric(df["temp"], errors="coerce").fillna(65.0).to_numpy(dtype=np.float64)
    wx_finite = (df["wind"].notna() & df["temp"].notna()) | (~is_outdoor)
    X_wx = np.column_stack(
        [
            np.maximum(0.0, wind_val - 15.0) * is_outdoor.astype(np.float64),
            np.maximum(0.0, 32.0 - temp_val) * is_outdoor.astype(np.float64),
        ]
    )
    e3_tr = train_mask.to_numpy() & wx_finite.to_numpy()
    e3_te = test_mask.to_numpy() & wx_finite.to_numpy()
    beta_e3 = _ridge_fit(X_wx[e3_tr], df.loc[e3_tr, "total_residual"].to_numpy(dtype=np.float64), 50.0)
    e3_pred_all = X_wx[e3_te] @ beta_e3
    e3_all_metrics = _score_oos_regression(
        df.loc[e3_te, "total_residual"].to_numpy(dtype=np.float64),
        e3_pred_all,
        e1_sigma,
    )

    high_wind_oos = e3_te & is_outdoor & (wind_val >= 15.0)
    n_hw = int(np.sum(high_wind_oos))
    if n_hw >= 2:
        y_hw = df.loc[high_wind_oos, "total_residual"].to_numpy(dtype=np.float64)
        pred_hw = X_wx[high_wind_oos] @ beta_e3
        hw_metrics = _score_oos_regression(y_hw, pred_hw, e1_sigma)
        non_push_hw = np.abs(y_hw) > 1e-9
        under_rate = (
            round(float(np.mean(y_hw[non_push_hw] < 0.0)), 6)
            if int(np.sum(non_push_hw)) > 0
            else None
        )
    else:
        hw_metrics = {"verdict": "INSUFFICIENT_SAMPLE"}
        under_rate = None

    e3 = {
        "experiment": "E3_outdoor_wind_cold_roof_posture_fwl_totals",
        "n_train": int(np.sum(e3_tr)),
        "beta_wind_over_15": round(float(beta_e3[0]), 6),
        "beta_cold_below_32": round(float(beta_e3[1]), 6),
        "provenance_caveat": (
            "Schedule wind/temp reflects game-book kickoff environment; pregame serving requires "
            "as-of forecast ingestion (getAsOfGameWeatherPreviousRuns + weather-pit-bridge.ts)."
        ),
        "all_oos": e3_all_metrics,
        "outdoor_wind_ge_15_oos": {
            "n_high_wind_oos": n_hw,
            "realized_under_rate_non_push": under_rate,
            **hw_metrics,
        },
        "verdict": e3_all_metrics["verdict"],
    }

    payload: dict[str, Any] = {
        "schema": "gse_wave5_walkforward_experiments_v1",
        "as_of_date": "2026-11-21",
        "dataset": SCHEDULES_PATH.name,
        "filter": "game_type==REG, season 2019-2026 W10, non-null scores & market lines",
        "split": {"train_seasons": "2019-2023", "oos_test_seasons": "2024-2026 W10"},
        "n_total_reg_games": int(len(df)),
        "spread_line_vs_result_corr": spread_result_corr,
        "experiments": {
            "E1_referee_crew_totals": e1,
            "E2a_rest_linear": e2a,
            "E2b_rest_nonlinear": e2b,
            "E3_outdoor_wind_cold_totals": e3,
        },
    }
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["receipt_sha256"] = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    return payload


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run Wave 5 purged walk-forward empirical experiments.")
    ap.add_argument("--write-json", action="store_true", help="Persist JSON receipt under data/engine/")
    ap.add_argument("--out", default=str(DEFAULT_OUT_PATH), help="Optional output JSON path")
    args = ap.parse_args(argv)

    result = run_experiments()
    if args.write_json:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
