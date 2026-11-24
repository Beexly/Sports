"""Multi-season Quantile-50 Player Prop & Matchup Residual Engine.

Trains HistGradientBoostingRegressor quantile triads (q25, q50, q75) on causal
2025-2026 player-weeks enriched with NGS separation/YAC/RYOE/CPOE, PFR AdvStats
YPT/completion%/pressure/YBC, FTN charting, Snap Velocity (L3 - Season), and
Opponent DVP across all 7 continuous/volume prop markets (zero blanket bans).
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from intelligence.features.multi_season_ngs_ftn_qbr_feature_store import build_causal_player_week_frame

MARKET_QUANTILE_SPECS: dict[str, tuple[str, tuple[str, ...], list[str]]] = {
    "rec_yds": (
        "receiving_yards",
        ("WR", "TE", "RB"),
        [
            "med_receiving_yards", "szn_receiving_yards", "l3_receiving_yards", "szn_targets", "l3_targets",
            "szn_offense_pct", "l3_offense_pct", "snap_vel", "szn_target_share", "szn_air_yards_share",
            "szn_avg_separation", "szn_avg_yac_above_expectation", "separation_control_index",
            "szn_rec_yards_gained_exp", "l3_rec_yards_gained_exp", "szn_rec_yards_gained_diff",
            "dvp_rec", "opp_ypt", "opp_cmp", "opp_press_pg",
            "implied_pts", "team_spread", "total_line", "is_dome", "wind_c",
        ],
    ),
    "receptions": (
        "receptions",
        ("WR", "TE", "RB"),
        [
            "med_receptions", "szn_receptions", "l3_receptions", "szn_targets", "l3_targets",
            "szn_offense_pct", "l3_offense_pct", "snap_vel", "szn_target_share", "szn_avg_separation",
            "separation_control_index", "szn_receptions_exp", "l3_receptions_exp", "szn_receptions_diff",
            "dvp_rec", "opp_ypt", "opp_cmp", "opp_press_pg", "implied_pts", "team_spread", "total_line", "is_dome", "wind_c",
        ],
    ),
    "rush_yds": (
        "rushing_yards",
        ("RB",),
        [
            "med_rushing_yards", "szn_rushing_yards", "l3_rushing_yards", "szn_carries", "l3_carries",
            "szn_offense_pct", "l3_offense_pct", "snap_vel", "szn_rush_yards_over_expected_per_att",
            "szn_percent_attempts_gte_eight_defenders", "szn_rush_yards_gained_exp", "l3_rush_yards_gained_exp",
            "szn_rush_yards_gained_diff", "dvp_rush", "opp_mt", "opp_press_pg",
            "implied_pts", "team_spread", "total_line", "is_dome", "wind_c",
        ],
    ),
    "rush_att": (
        "carries",
        ("RB",),
        [
            "med_carries", "szn_carries", "l3_carries", "szn_offense_pct", "l3_offense_pct", "snap_vel",
            "szn_percent_attempts_gte_eight_defenders", "szn_rush_yards_gained_exp", "szn_total_touchdown_exp",
            "dvp_rush", "opp_press_pg",
            "implied_pts", "team_spread", "total_line", "is_dome", "wind_c",
        ],
    ),
    "pass_yds": (
        "passing_yards",
        ("QB",),
        [
            "med_passing_yards", "szn_passing_yards", "l3_passing_yards", "szn_attempts", "l3_attempts",
            "szn_pass_yards_gained_exp", "l3_pass_yards_gained_exp", "szn_pass_yards_gained_diff",
            "dvp_pass", "opp_ypt", "opp_cmp", "opp_press_pg", "implied_pts", "team_spread", "total_line", "is_dome", "wind_c",
        ],
    ),
    "pass_comp": (
        "completions",
        ("QB",),
        [
            "med_completions", "szn_completions", "l3_completions", "szn_attempts", "l3_attempts",
            "szn_pass_completions_exp", "szn_pass_yards_gained_exp",
            "dvp_pass", "opp_ypt", "opp_cmp", "opp_press_pg", "implied_pts", "team_spread", "total_line", "is_dome", "wind_c",
        ],
    ),
    "pass_att": (
        "attempts",
        ("QB",),
        [
            "med_attempts", "szn_attempts", "l3_attempts", "szn_completions", "l3_completions",
            "szn_pass_yards_gained_exp",
            "dvp_pass", "opp_ypt", "opp_cmp", "opp_press_pg", "implied_pts", "team_spread", "total_line", "is_dome", "wind_c",
        ],
    ),
}


def train_quantile_prop_models(df: pd.DataFrame) -> dict[str, Any]:
    """Fit q25/q50/q75 HistGradientBoosting quantile triads per market on a causal player-week DataFrame."""
    models: dict[str, Any] = {}
    if df.empty:
        return models
    for mkt, (target_col, poses, fcols) in MARKET_QUANTILE_SPECS.items():
        sub = df[(df["position"].isin(poses)) & (df["lag_gp"] >= 3) & (df["offense_pct"].fillna(0) >= 0.20)].copy()
        if len(sub) < 60:
            continue
        present_cols = [c for c in fcols if c in sub.columns]
        meds = sub[present_cols].median().fillna(0.0)
        X = sub[present_cols].fillna(meds)
        y = pd.to_numeric(sub[target_col], errors="coerce").fillna(0.0).to_numpy()
        fit_kw = dict(
            loss="quantile",
            max_depth=3,
            learning_rate=0.04,
            max_iter=120,
            min_samples_leaf=25,
            l2_regularization=10.0,
            random_state=42,
        )
        models[mkt] = {
            "q25": HistGradientBoostingRegressor(quantile=0.25, **fit_kw).fit(X, y),
            "q50": HistGradientBoostingRegressor(quantile=0.50, **fit_kw).fit(X, y),
            "q75": HistGradientBoostingRegressor(quantile=0.75, **fit_kw).fit(X, y),
            "meds": meds,
            "fcols": present_cols,
            "target_col": target_col,
            "poses": set(poses),
            "n_train": int(len(sub)),
        }
    return models


def predict_player_prop_quantiles(
    models: Mapping[str, Any],
    market: str,
    player_snap: Mapping[str, Any],
    opp_dvp: Mapping[str, float] | None,
    opp_adv: Mapping[str, float] | None,
    game_ctx: Mapping[str, float] | None,
    line: float | None = None,
) -> dict[str, Any] | None:
    """Predict monotonic `(q25, q50, q75)` and optional asymmetric OVER probability vs `line`."""
    spec = models.get(market)
    if not spec:
        return None
    pos = str(player_snap.get("pos") or player_snap.get("position") or "")
    if pos not in spec["poses"]:
        return None

    dvp = opp_dvp or {}
    adv = opp_adv or {}
    gctx = game_ctx or {}
    row_dict = {
        **player_snap,
        "dvp_rec": float(dvp.get("dvp_rec", 1.0)),
        "dvp_recs": float(dvp.get("dvp_recs", 1.0)),
        "dvp_rush": float(dvp.get("dvp_rush", 1.0)),
        "dvp_pass": float(dvp.get("dvp_pass", 1.0)),
        "opp_ypt": float(adv.get("opp_ypt", 7.0)),
        "opp_cmp": float(adv.get("opp_cmp", 0.64)),
        "opp_press_pg": float(adv.get("opp_press_pg", 12.0)),
        "opp_mt": float(adv.get("opp_mt", 0.10)),
        "implied_pts": float(gctx.get("implied_pts", 22.5)),
        "team_spread": float(gctx.get("team_spread", 0.0)),
        "total_line": float(gctx.get("total_line", 45.0)),
        "is_dome": float(gctx.get("is_dome", 0.0)),
        "wind_c": float(gctx.get("wind_c", 5.0)),
    }
    xdf = pd.DataFrame([{c: row_dict.get(c, np.nan) for c in spec["fcols"]}]).fillna(spec["meds"])
    q25_raw = float(max(0.0, spec["q25"].predict(xdf)[0]))
    q50_raw = float(max(q25_raw, spec["q50"].predict(xdf)[0]))
    q75_raw = float(max(q50_raw + 0.5, spec["q75"].predict(xdf)[0]))

    out: dict[str, Any] = {
        "market": market,
        "q25": round(q25_raw, 2),
        "q50": round(q50_raw, 2),
        "q75": round(q75_raw, 2),
        "iqr_width": round(q75_raw - q25_raw, 2),
        "snap_velocity": round(float(player_snap.get("snap_vel", 0.0)), 4),
        "dvp_index": round(float(row_dict.get("dvp_rush" if "rush" in market else ("dvp_pass" if "pass" in market else "dvp_rec"), 1.0)), 4),
        "opp_ypt": round(float(row_dict["opp_ypt"]), 3),
        "opp_press_pg": round(float(row_dict["opp_press_pg"]), 2),
    }

    if line is not None:
        ln = float(line)
        iqr_scale = max(1.0, (q75_raw - q50_raw) / 0.6745) if q50_raw >= ln else max(1.0, (q50_raw - q25_raw) / 0.6745)
        z_q50 = (q50_raw - ln) / iqr_scale
        p_over = float(np.clip(0.5 * (1.0 + math.erf(z_q50 / math.sqrt(2.0))), 0.05, 0.95))
        out["z_q50"] = round(z_q50, 4)
        out["p_q50_over"] = round(p_over, 4)
        out["p_q50_under"] = round(1.0 - p_over, 4)
    return out


def run_strict_oos_2026_w6_w10_quantile_benchmark(repo_root: Path) -> dict[str, Any]:
    """Train strictly on `2025 + 2026 W1-5` and evaluate OOS on `2026 W6-10` across all 7 prop markets."""
    df = build_causal_player_week_frame(repo_root, max_season=2026, max_week=10)
    if df.empty:
        return {"by_market": {}, "pooled": {"n_eval": 0, "oos_dir_hit_rate": 0.0}}

    tr_mask = (df["season"] == 2025) | ((df["season"] == 2026) & (df["week"] <= 5))
    va_mask = (df["season"] == 2026) & (df["week"] >= 6)
    models = train_quantile_prop_models(df.loc[tr_mask])
    va_df = df.loc[va_mask].copy()

    by_market: dict[str, dict[str, Any]] = {}
    pooled_hits, pooled_total = 0, 0
    for mkt, spec in models.items():
        col = spec["target_col"]
        sub = va_df[(va_df["position"].isin(spec["poses"])) & (va_df["lag_gp"] >= 3) & (va_df["offense_pct"].fillna(0) >= 0.20)].copy()
        if sub.empty:
            continue
        Xva = sub[spec["fcols"]].fillna(spec["meds"])
        p50 = np.maximum(0.0, spec["q50"].predict(Xva))
        base_med = sub[f"med_{col}"].fillna(0.0).to_numpy()
        yva = pd.to_numeric(sub[col], errors="coerce").fillna(0.0).to_numpy()
        diff = p50 - base_med
        min_med = 8.0 if "yards" in col else 1.5
        min_diff = 3.5 if "yards" in col else 0.4
        valid = (base_med >= min_med) & (np.abs(diff) >= min_diff) & (np.abs(yva - base_med) > 1e-9)
        if np.any(valid):
            hits = ((diff[valid] > 0) & (yva[valid] > base_med[valid])) | ((diff[valid] < 0) & (yva[valid] < base_med[valid]))
            n_ev = int(np.sum(valid))
            n_hits = int(np.sum(hits))
            hit_rate = round(float(n_hits / n_ev), 4)
        else:
            n_ev, n_hits, hit_rate = 0, 0, 0.0
        pooled_hits += n_hits
        pooled_total += n_ev
        by_market[mkt] = {
            "n_all": int(len(sub)),
            "n_eval": n_ev,
            "n_hits": n_hits,
            "base_mae": round(float(np.mean(np.abs(yva - base_med))), 3),
            "q50_mae": round(float(np.mean(np.abs(yva - p50))), 3),
            "oos_dir_hit_rate": hit_rate,
            "over_frac": round(float(np.mean(yva > p50)), 4),
        }

    return {
        "train_window": "2025 + 2026 W1-W5",
        "oos_eval_window": "2026 W6-W10",
        "by_market": by_market,
        "pooled": {
            "n_eval": pooled_total,
            "n_hits": pooled_hits,
            "oos_dir_hit_rate": round(float(pooled_hits / max(1, pooled_total)), 4),
        },
    }
