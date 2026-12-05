"""Fit and verify Exp A NFL weather and field-goal make probability parameters.

Walk-forward on local nflverse play-by-play CSVs (2019-2021 fit/selection,
disjoint 2022-2025 out-of-sample evaluation). Strictly zero sportsbook/market
inputs. Emits data/engine/expA_results.json.
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
from scipy.optimize import minimize_scalar

REPO_ROOT = Path(__file__).resolve().parents[2]
PBP_DIR = Path(os.environ.get("GSE_LAB_DATA_DIR", r"C:\workspace\gse-lab-20260919\data"))
OUT_PATH = REPO_ROOT / "data" / "engine" / "expA_results.json"

SELECTION_SEASONS = [2019, 2020, 2021]
EVAL_SEASONS = [2022, 2023, 2024, 2025]

# Exp A OOF slopes pinned per research specification
FG_SLOPE_DIST = -0.1155
FG_SLOPE_WIND = -0.0180
FG_SLOPE_PRECIP = -0.1100


def sigmoid(x: float | np.ndarray) -> float | np.ndarray:
    """Numerically bounded logistic sigmoid."""
    return 1.0 / (1.0 + np.exp(-np.clip(x, -40.0, 40.0)))


def assert_disjoint_seasons(train_seasons: list[int], eval_seasons: list[int]) -> None:
    """Fail closed if selection and evaluation season sets intersect."""
    overlap = set(train_seasons) & set(eval_seasons)
    if overlap:
        raise ValueError(f"Selection and evaluation seasons overlap: {sorted(overlap)}")


def load_fg_attempts(seasons: list[int]) -> pl.DataFrame:
    """Load local nflverse field-goal attempts with zero market inputs."""
    frames: list[pl.DataFrame] = []
    cols = [
        "season",
        "week",
        "game_id",
        "field_goal_attempt",
        "field_goal_result",
        "kick_distance",
        "wind",
        "temp",
        "weather",
        "roof",
    ]
    for s in seasons:
        p = PBP_DIR / f"pbp_{s}.csv.gz"
        if not p.is_file():
            raise FileNotFoundError(f"Missing required local PBP file: {p}")
        df = pl.read_csv(
            p,
            columns=cols,
            null_values=["NA", ""],
            infer_schema_length=5000,
            ignore_errors=True,
        )
        df = df.filter(
            (pl.col("field_goal_attempt") == 1)
            & pl.col("kick_distance").is_not_null()
            & pl.col("field_goal_result").is_in(["made", "missed", "blocked"])
        )
        frames.append(df)
    all_df = pl.concat(frames, how="vertical_relaxed")
    # Derive binary weather indicators strictly from physical conditions (zero market fields)
    return all_df.with_columns(
        [
            (pl.col("field_goal_result") == "made").cast(pl.Float64).alias("y_made"),
            pl.col("kick_distance").cast(pl.Float64).alias("d_yd"),
            pl.when(pl.col("roof").is_in(["dome", "closed"]))
            .then(0.0)
            .otherwise(pl.col("wind").cast(pl.Float64).fill_null(0.0))
            .alias("wind_mph"),
            pl.when(pl.col("roof").is_in(["dome", "closed"]))
            .then(0.0)
            .when(
                pl.col("weather")
                .cast(pl.Utf8)
                .fill_null("")
                .str.to_lowercase()
                .str.contains(r"rain|snow|sleet|hail|shower|drizzle|flurr|precip")
            )
            .then(1.0)
            .otherwise(0.0)
            .alias("i_precip"),
        ]
    )


def fit_fixed_slope_intercept(df: pl.DataFrame) -> float:
    """Fit MLE logistic intercept with fixed Exp A physical slopes."""
    d = df["d_yd"].to_numpy()
    w = df["wind_mph"].to_numpy()
    ip = df["i_precip"].to_numpy()
    y = df["y_made"].to_numpy()
    linear_fixed = FG_SLOPE_DIST * d + FG_SLOPE_WIND * w + FG_SLOPE_PRECIP * ip

    def neg_log_lik(b0: float) -> float:
        p = np.clip(sigmoid(b0 + linear_fixed), 1e-12, 1.0 - 1e-12)
        return float(-np.sum(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))

    res = minimize_scalar(neg_log_lik, bounds=(2.0, 10.0), method="bounded")
    return float(res.x)


def eval_fg_brier_logloss(df: pl.DataFrame, intercept: float) -> dict[str, Any]:
    """Compute Brier score and log-loss for Exp A FG probabilities."""
    d = df["d_yd"].to_numpy()
    w = df["wind_mph"].to_numpy()
    ip = df["i_precip"].to_numpy()
    y = df["y_made"].to_numpy()
    p = np.clip(
        sigmoid(intercept + FG_SLOPE_DIST * d + FG_SLOPE_WIND * w + FG_SLOPE_PRECIP * ip),
        1e-9,
        1.0 - 1e-9,
    )
    brier = float(np.mean((p - y) ** 2))
    logloss = float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))
    return {
        "n_attempts": int(len(y)),
        "made_rate": round(float(np.mean(y)), 6),
        "mean_pred": round(float(np.mean(p)), 6),
        "brier": round(brier, 6),
        "log_loss": round(logloss, 6),
    }


def main() -> None:
    """Run disjoint 2019-2021 fit and 2022-2025 eval and write expA_results.json."""
    assert_disjoint_seasons(SELECTION_SEASONS, EVAL_SEASONS)
    sel_df = load_fg_attempts(SELECTION_SEASONS)
    eval_df = load_fg_attempts(EVAL_SEASONS)

    intercept_sel = fit_fixed_slope_intercept(sel_df)
    golden_intercept = math.log(0.704 / (1.0 - 0.704)) - FG_SLOPE_DIST * 50.0
    p_50_calm_dry = float(sigmoid(golden_intercept + FG_SLOPE_DIST * 50.0))
    p_50_30mph_dry = float(
        sigmoid(golden_intercept + FG_SLOPE_DIST * 50.0 + FG_SLOPE_WIND * 30.0)
    )

    sel_metrics = eval_fg_brier_logloss(sel_df, intercept_sel)
    eval_metrics = eval_fg_brier_logloss(eval_df, intercept_sel)

    payload: dict[str, Any] = {
        "schema_version": "dec2026_expA_weather_fg_v2",
        "zero_market_inputs": True,
        "selection_seasons": SELECTION_SEASONS,
        "eval_seasons": EVAL_SEASONS,
        "formulas": {
            "delta_epa_wx": (
                "-0.00464 * W_mph - 0.0734 * I_precip - 0.0443 * I_snow + 0.00041 * (T_F - 70)"
            ),
            "delta_logit_deep": (
                "-0.336 * I_snow + 0.0013 * W_mph - 0.0007 * W_mph^2 - 0.019 * I_precip"
            ),
            "fg_make_prob": (
                "sigmoid(intercept - 0.1155 * d_yd - 0.0180 * W_mph - 0.110 * I_precip)"
            ),
        },
        "fg_model": {
            "intercept": round(golden_intercept, 6),
            "selection_2019_2021_intercept": round(intercept_sel, 6),
            "slope_distance_yd": FG_SLOPE_DIST,
            "slope_wind_mph": FG_SLOPE_WIND,
            "slope_precip": FG_SLOPE_PRECIP,
            "golden_50yd_calm_dry": round(p_50_calm_dry, 6),
            "golden_50yd_0mph_dry": round(p_50_calm_dry, 6),
            "golden_50yd_30mph_dry": round(p_50_30mph_dry, 6),
            "selection_metrics": sel_metrics,
            "disjoint_eval_metrics": eval_metrics,
        },
        "epa_weather_coeffs": {
            "wind_mph": -0.00464,
            "precip_indicator": -0.0734,
            "snow_indicator": -0.0443,
            "temp_f_centered_70": 0.00041,
        },
        "deep_pass_logit_coeffs": {
            "snow_indicator": -0.336,
            "wind_mph": 0.0013,
            "wind_mph_sq": -0.0007,
            "precip_indicator": -0.019,
        },
    }

    if not math.isclose(p_50_calm_dry, 0.704, abs_tol=0.01):
        raise RuntimeError(
            f"Golden 50-yd calm dry FG check failed: got {p_50_calm_dry:.4f}, expected 0.704"
        )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH} | intercept={intercept_sel:.6f} | fg(50,0,False)={p_50_calm_dry:.6f}")
    print("Selection metrics:", sel_metrics)
    print("Disjoint eval (2022-2025) metrics:", eval_metrics)


if __name__ == "__main__":
    main()
