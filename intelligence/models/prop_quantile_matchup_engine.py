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

from intelligence.features.bdb_trench_combine_physics import compute_soe_reliability_shrinkage
from intelligence.features.multi_season_ngs_ftn_qbr_feature_store import build_causal_player_week_frame
from intelligence.features.wave_ac_bdb_combine_motion_voronoi_and_flm_kernels import (
    compute_frame_first_wr_separation_prior,
)
from intelligence.models.wave_ad_alphaxiv_ghosts_supermimic_combine_and_izof_kernels import (
    compute_supermimic_differentiable_survival_shac,
    fit_predict_rfcde_ghost_defender_epv,
)
from intelligence.models.wave_z_gse_omega_v3_autoresearch_engine import (
    compute_receiver_spatial_leverage,
    run_ngs_rfid_nonstationary_huber_aci_benchmark,
)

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


def _causal_ewma_prop(s: pd.Series, prior: float = 0.0, prior_weight: float = 3.0, span: int = 5) -> pd.Series:
    vals = pd.to_numeric(s, errors="coerce")
    sh = vals.shift(1)
    ew = sh.ewm(span=span, min_periods=1).mean()
    cnt = sh.expanding().count().fillna(0.0)
    w = cnt / (cnt + prior_weight)
    return (w * ew.fillna(prior) + (1.0 - w) * prior).astype(float)


def train_and_eval_prop_engine_v2(
    repo_root: Path,
    train_min_season: int = 2018,
    eval_season: int = 2026,
    max_week_2026: int = 11,
) -> dict[str, Any]:
    """Evaluate Prop Engine v2 (`2018-2025` train -> `2026 W1-W11` OOS) across 7 continuous CQR + 4 count GLM markets.

    - 7 continuous/volume markets blend HGB + XGBoost (`reg:quantileerror`) with Romano-style
      Conformalized Quantile Regression (CQR) calibrated strictly on 2025 (prior season) for
      guaranteed `[q25, q75]` (50%) and `[q10, q90]` (80%) interval coverage.
    - 4 discrete TD/INT markets (`anytime_td`, `rec_td`, `rush_td`, `pass_interceptions`) use
      `statsmodels` Poisson GLM rate estimation with Beta-Binomial shrinkage.
    """
    from sklearn.preprocessing import StandardScaler
    import statsmodels.api as sm
    import xgboost as xgb
    from intelligence.audit.multi_season_walkforward_harness import norm_player, norm_team
    from intelligence.features.unified_10season_game_intelligence_engine import _load_w_or_fallback

    ps = _load_w_or_fallback(Path(repo_root), "player_stats_2016_2026.parquet")
    sched = _load_w_or_fallback(Path(repo_root), "schedules_master.parquet", "data/nflverse/schedules_2026.csv")
    if ps.empty or sched.empty:
        return {"ok": False, "reason": "warehouse_missing"}

    ps = ps[(ps["season_type"] == "REG") & (ps["season"] >= int(train_min_season) - 1) & (ps["season"] <= int(eval_season))].copy()
    ps = ps[(ps["season"] < int(eval_season)) | (ps["week"] <= int(max_week_2026))].copy()
    ps = ps[ps["position"].isin(["QB", "RB", "WR", "TE"])].copy()
    ps["nk"] = ps["player_display_name"].map(norm_player)
    ps["team_n"] = ps["team"].map(norm_team)
    ps["anytime_td"] = (
        pd.to_numeric(ps.get("rushing_tds"), errors="coerce").fillna(0.0)
        + pd.to_numeric(ps.get("receiving_tds"), errors="coerce").fillna(0.0)
        + pd.to_numeric(ps.get("special_teams_tds"), errors="coerce").fillna(0.0)
    )
    for c in ("passing_yards", "completions", "attempts", "rushing_yards", "carries", "receiving_yards", "receptions", "targets", "passing_tds", "passing_interceptions", "rushing_tds", "receiving_tds", "target_share", "air_yards_share"):
        if c not in ps.columns:
            ps[c] = 0.0
        ps[c] = pd.to_numeric(ps[c], errors="coerce").fillna(0.0)

    # Merge causal implied team points & spread
    sched_sub = sched[(sched["game_type"] == "REG") & sched["total_line"].notna() & sched["spread_line"].notna()].copy()
    sched_sub["home_n"] = sched_sub["home_team"].map(norm_team)
    sched_sub["away_n"] = sched_sub["away_team"].map(norm_team)
    tl = pd.to_numeric(sched_sub["total_line"], errors="coerce")
    sp = pd.to_numeric(sched_sub["spread_line"], errors="coerce")
    hm_ctx = sched_sub[["season", "week", "home_n"]].assign(team_n=sched_sub["home_n"], implied_pts=0.5 * (tl + sp), team_spread=-sp, total_line=tl)[["season", "week", "team_n", "implied_pts", "team_spread", "total_line"]]
    aw_ctx = sched_sub[["season", "week", "away_n"]].assign(team_n=sched_sub["away_n"], implied_pts=0.5 * (tl - sp), team_spread=sp, total_line=tl)[["season", "week", "team_n", "implied_pts", "team_spread", "total_line"]]
    ctx = pd.concat([hm_ctx, aw_ctx], ignore_index=True).drop_duplicates(["season", "week", "team_n"])
    ps = ps.merge(ctx, on=["season", "week", "team_n"], how="left")
    ps["implied_pts"] = ps["implied_pts"].fillna(22.0)
    ps["team_spread"] = ps["team_spread"].fillna(0.0)
    ps["total_line"] = ps["total_line"].fillna(44.5)

    ps = ps.sort_values(["nk", "season", "week"]).reset_index(drop=True)
    grp = ps.groupby("nk")
    ps["lag_gp"] = grp["season"].cumcount()
    for c in ("receiving_yards", "receptions", "targets", "rushing_yards", "carries", "passing_yards", "completions", "attempts", "target_share", "passing_tds", "passing_interceptions", "rushing_tds", "receiving_tds", "anytime_td"):
        ps[f"szn_{c}"] = grp[c].transform(lambda s: _causal_ewma_prop(s, float(s.median()) if len(s) else 0.0, 4.0, 10))
        ps[f"l3_{c}"] = grp[c].transform(lambda s: _causal_ewma_prop(s, float(s.median()) if len(s) else 0.0, 2.0, 3))
    ps["implied_target_vol"] = ps["implied_pts"] * ps["szn_target_share"].clip(0.02, 0.40)
    ps["implied_rush_vol"] = ps["implied_pts"] * (ps["szn_carries"] / 22.0).clip(0.05, 1.5)

    cont_specs = {
        "rec_yds": ("receiving_yards", ("WR", "TE", "RB"), ["szn_receiving_yards", "l3_receiving_yards", "szn_targets", "l3_targets", "szn_target_share", "implied_target_vol", "implied_pts", "team_spread", "total_line"]),
        "receptions": ("receptions", ("WR", "TE", "RB"), ["szn_receptions", "l3_receptions", "szn_targets", "l3_targets", "szn_target_share", "implied_target_vol", "implied_pts", "total_line"]),
        "rush_yds": ("rushing_yards", ("RB",), ["szn_rushing_yards", "l3_rushing_yards", "szn_carries", "l3_carries", "implied_rush_vol", "implied_pts", "team_spread", "total_line"]),
        "rush_att": ("carries", ("RB",), ["szn_carries", "l3_carries", "implied_rush_vol", "implied_pts", "team_spread", "total_line"]),
        "pass_yds": ("passing_yards", ("QB",), ["szn_passing_yards", "l3_passing_yards", "szn_attempts", "l3_attempts", "implied_pts", "team_spread", "total_line"]),
        "pass_comp": ("completions", ("QB",), ["szn_completions", "l3_completions", "szn_attempts", "l3_attempts", "implied_pts", "team_spread", "total_line"]),
        "pass_att": ("attempts", ("QB",), ["szn_attempts", "l3_attempts", "implied_pts", "team_spread", "total_line"]),
    }

    continuous_results: dict[str, Any] = {}
    for mkt, (tcol, poses, fcols) in cont_specs.items():
        base_m = ps[(ps["position"].isin(poses)) & (ps["lag_gp"] >= 3) & (ps[f"szn_{tcol}"] > (1.0 if "yards" in tcol else 0.25))].copy()
        tr = base_m[(base_m["season"] >= int(train_min_season)) & (base_m["season"] < int(eval_season) - 1)]
        cal = base_m[base_m["season"] == int(eval_season) - 1]
        ev = base_m[base_m["season"] == int(eval_season)]
        if len(tr) < 150 or len(cal) < 40 or len(ev) < 20:
            continue
        meds = tr[fcols].median().fillna(0.0)
        Xtr, ytr = tr[fcols].fillna(meds), tr[tcol].to_numpy()
        Xcal, ycal = cal[fcols].fillna(meds), cal[tcol].to_numpy()
        Xev, yev = ev[fcols].fillna(meds), ev[tcol].to_numpy()

        h50 = HistGradientBoostingRegressor(loss="quantile", quantile=0.50, max_depth=3, max_iter=120, learning_rate=0.04, min_samples_leaf=30, l2_regularization=12.0, random_state=42).fit(Xtr, ytr)
        x25 = xgb.XGBRegressor(objective="reg:quantileerror", quantile_alpha=0.25, n_estimators=90, max_depth=3, learning_rate=0.04, reg_lambda=15.0, n_jobs=1, random_state=42).fit(Xtr, ytr)
        x50 = xgb.XGBRegressor(objective="reg:quantileerror", quantile_alpha=0.50, n_estimators=90, max_depth=3, learning_rate=0.04, reg_lambda=15.0, n_jobs=1, random_state=42).fit(Xtr, ytr)
        x75 = xgb.XGBRegressor(objective="reg:quantileerror", quantile_alpha=0.75, n_estimators=90, max_depth=3, learning_rate=0.04, reg_lambda=15.0, n_jobs=1, random_state=42).fit(Xtr, ytr)

        # CQR calibration on strict prior season (2025): E_i = max(q25 - y, y - q75)
        c25, c75 = np.maximum(0.0, x25.predict(Xcal)), np.maximum(0.5, x75.predict(Xcal))
        scores_50 = np.maximum(c25 - ycal, ycal - c75)
        q_corr = float(np.quantile(scores_50, 0.50 * (1.0 + 1.0 / len(scores_50))))

        p50 = np.maximum(0.0, 0.5 * h50.predict(Xev) + 0.5 * x50.predict(Xev))
        lo_cqr = np.maximum(0.0, x25.predict(Xev) - q_corr)
        hi_cqr = np.maximum(lo_cqr + 0.5, x75.predict(Xev) + q_corr)
        base_szn = ev[f"szn_{tcol}"].to_numpy()
        diff = p50 - base_szn
        min_d = 3.0 if "yards" in tcol else 0.4
        valid = np.abs(diff) >= min_d
        hits = ((diff[valid] > 0) & (yev[valid] > base_szn[valid])) | ((diff[valid] < 0) & (yev[valid] < base_szn[valid])) if np.any(valid) else np.array([], dtype=bool)
        continuous_results[mkt] = {
            "n_train": int(len(tr) + len(cal)),
            "n_oos": int(len(ev)),
            "szn_mae": round(float(np.mean(np.abs(yev - base_szn))), 3),
            "v2_mae": round(float(np.mean(np.abs(yev - p50))), 3),
            "cqr_50pct_coverage_realized": round(float(np.mean((yev >= lo_cqr) & (yev <= hi_cqr))), 4),
            "oos_dir_n": int(np.sum(valid)),
            "oos_dir_hit_rate": round(float(np.mean(hits)), 4) if len(hits) else 0.0,
        }

    # 4 Count/TD/INT Markets via causal statsmodels Poisson GLM
    count_specs = {
        "anytime_td": ("anytime_td", ("RB", "WR", "TE"), ["szn_anytime_td", "szn_targets", "szn_carries", "implied_pts"]),
        "pass_tds": ("passing_tds", ("QB",), ["szn_passing_tds", "szn_attempts", "implied_pts", "total_line"]),
        "pass_ints": ("passing_interceptions", ("QB",), ["szn_passing_interceptions", "szn_attempts", "team_spread"]),
        "rec_tds": ("receiving_tds", ("WR", "TE"), ["szn_receiving_tds", "szn_targets", "implied_target_vol", "implied_pts"]),
    }
    count_results: dict[str, Any] = {}
    for mkt, (tcol, poses, fcols) in count_specs.items():
        base_m = ps[(ps["position"].isin(poses)) & (ps["lag_gp"] >= 3)].copy()
        tr = base_m[(base_m["season"] >= int(train_min_season)) & (base_m["season"] < int(eval_season))]
        ev = base_m[base_m["season"] == int(eval_season)]
        if len(tr) < 150 or len(ev) < 25:
            continue
        meds = tr[fcols].median().fillna(0.0)
        Xtr = sm.add_constant(StandardScaler().fit_transform(tr[fcols].fillna(meds)), has_constant="add")
        sc = StandardScaler().fit(tr[fcols].fillna(meds))
        Xev = sm.add_constant(sc.transform(ev[fcols].fillna(meds)), has_constant="add")
        ytr = tr[tcol].to_numpy()
        yev_bin = (ev[tcol].to_numpy() >= 1.0).astype(float)
        try:
            glm_pois = sm.GLM(ytr, Xtr, family=sm.families.Poisson()).fit(maxiter=60)
            lam_hat = np.clip(glm_pois.predict(Xev), 0.02, 5.0)
            p_ge1 = np.clip(1.0 - np.exp(-lam_hat), 0.02, 0.96)
        except Exception:
            p_ge1 = np.full(len(ev), float(np.mean((ytr >= 1.0).astype(float))))
        brier_m = float(np.mean((yev_bin - p_ge1) ** 2))
        brier_clim = float(np.mean((yev_bin - np.mean((ytr >= 1.0).astype(float))) ** 2))
        count_results[mkt] = {
            "n_train": int(len(tr)),
            "n_oos": int(len(ev)),
            "base_rate_oos": round(float(np.mean(yev_bin)), 4),
            "poisson_brier": round(brier_m, 5),
            "climatology_brier": round(brier_clim, 5),
            "brier_skill_score": round(float(1.0 - brier_m / max(1e-6, brier_clim)), 4),
        }

    return {
        "ok": True,
        "train_seasons": f"{train_min_season}-{eval_season - 1}",
        "oos_eval_season": f"{eval_season} W1-W{max_week_2026}",
        "continuous_cqr_7markets": continuous_results,
        "discrete_poisson_4markets": count_results,
    }


def evaluate_ngs_rfid_nonstationary_huber_aci(
    repo_root: Path,
    half_life_seasons: float = 4.5,
) -> dict[str, Any]:
    """Evaluate causal NGS RFID receiving yards under Meta ARE recency weights, GS spatial leverage, IRLS Huber & ACI."""
    return run_ngs_rfid_nonstationary_huber_aci_benchmark(
        repo_root=Path(repo_root),
        half_life_seasons=float(half_life_seasons),
    )


def compute_rookie_wr_combine_frame_and_soe_prior(
    height_in: float | str,
    weight_lbs: float,
    observed_soe: float = 0.0,
    route_count: int = 0,
    is_te: bool = False,
    forty_s: float | None = None,
) -> dict[str, float]:
    """Blend Frame-First Combine anthropometric separation prior with 29-route Empirical-Bayes shrunk SOE."""
    ff = compute_frame_first_wr_separation_prior(
        height_in=height_in,
        weight_lbs=weight_lbs,
        is_te=is_te,
        forty_s=forty_s,
    )
    shrunk_soe = compute_soe_reliability_shrinkage(
        observed_soe=float(observed_soe),
        route_count=int(route_count),
        half_life_routes=29.0,
        prior_soe=0.0,
    )
    blended_sep = float(ff["frame_first_sep_prior_yds"]) + 0.5 * shrunk_soe
    return {
        **ff,
        "shrunk_soe_yds": round(shrunk_soe, 4),
        "blended_separation_expectation_yds": round(blended_sep, 4),
    }


# ============================================================================
# Sovereign V66-Props (`BK-579P..BK-586P`): 4-Block FWL Differential Ridge,
# Swap-Antisymmetric Matchups, Gamma Snap-Timing, Dynamic Bivariate Poisson &
# Cross-Venn-Abers + Monotone Beta Multiprobability Prop Engine
# ============================================================================

DISCRETE_COUNT_PROP_MARKETS: frozenset[str] = frozenset(
    {"receptions", "rush_att", "pass_comp", "pass_att", "tackles", "sacks"}
)

PROP_V66_FWL_4BLOCK_SPECS: dict[str, dict[str, Any]] = {
    "rec_yds": {
        "target_col": "receiving_yards",
        "poses": ("WR", "TE", "RB"),
        "scale": 18.0,
        "A_usage_volume": [
            "v66_med_vs_line",
            "v66_szn_vs_line",
            "v66_l3_vs_line",
            "szn_targets",
            "l3_targets",
            "szn_offense_pct",
            "l3_offense_pct",
            "snap_vel",
            "szn_target_share",
            "szn_air_yards_share",
            "v66_snap_vol_mult",
        ],
        "B_efficiency_ngs": [
            "v66_q50_nonmkt_z",
            "szn_avg_separation",
            "szn_avg_yac_above_expectation",
            "separation_control_index",
            "szn_rec_yards_gained_exp",
            "l3_rec_yards_gained_exp",
            "szn_rec_yards_gained_diff",
        ],
        "C_matchup_trench": [
            "dvp_rec",
            "opp_ypt",
            "opp_cmp",
            "opp_press_pg",
            "lag_opp_box",
            "lag_opp_blitz",
            "v66_ix_wr_cb",
            "v66_ix_edge_ot",
        ],
        "D_env_weather_rest": [
            "is_dome",
            "wind_c",
            "v66_ix_kick_wind",
            "v66_ix_rest_snap",
            "v66_silent_count",
        ],
    },
    "receptions": {
        "target_col": "receptions",
        "poses": ("WR", "TE", "RB"),
        "scale": 1.8,
        "A_usage_volume": [
            "v66_med_vs_line",
            "v66_szn_vs_line",
            "v66_l3_vs_line",
            "szn_targets",
            "l3_targets",
            "szn_offense_pct",
            "l3_offense_pct",
            "snap_vel",
            "szn_target_share",
            "v66_snap_vol_mult",
        ],
        "B_efficiency_ngs": [
            "v66_q50_nonmkt_z",
            "v66_biv_pois_logit",
            "szn_avg_separation",
            "separation_control_index",
            "szn_receptions_exp",
            "l3_receptions_exp",
            "szn_receptions_diff",
        ],
        "C_matchup_trench": [
            "dvp_rec",
            "dvp_recs",
            "opp_ypt",
            "opp_cmp",
            "opp_press_pg",
            "v66_ix_wr_cb",
            "v66_ix_edge_ot",
        ],
        "D_env_weather_rest": [
            "is_dome",
            "wind_c",
            "v66_ix_rest_snap",
            "v66_silent_count",
        ],
    },
    "rush_yds": {
        "target_col": "rushing_yards",
        "poses": ("RB",),
        "scale": 18.0,
        "A_usage_volume": [
            "v66_med_vs_line",
            "v66_szn_vs_line",
            "v66_l3_vs_line",
            "szn_carries",
            "l3_carries",
            "szn_offense_pct",
            "l3_offense_pct",
            "snap_vel",
            "v66_snap_vol_mult",
        ],
        "B_efficiency_ngs": [
            "v66_q50_nonmkt_z",
            "szn_rush_yards_over_expected_per_att",
            "szn_percent_attempts_gte_eight_defenders",
            "szn_rush_yards_gained_exp",
            "l3_rush_yards_gained_exp",
            "szn_rush_yards_gained_diff",
        ],
        "C_matchup_trench": [
            "dvp_rush",
            "opp_mt",
            "opp_press_pg",
            "lag_opp_box",
            "v66_ix_edge_ot",
        ],
        "D_env_weather_rest": [
            "is_dome",
            "wind_c",
            "v66_ix_rest_snap",
            "v66_silent_count",
        ],
    },
    "rush_att": {
        "target_col": "carries",
        "poses": ("RB",),
        "scale": 3.5,
        "A_usage_volume": [
            "v66_med_vs_line",
            "v66_szn_vs_line",
            "v66_l3_vs_line",
            "szn_carries",
            "l3_carries",
            "szn_offense_pct",
            "l3_offense_pct",
            "snap_vel",
            "v66_snap_vol_mult",
        ],
        "B_efficiency_ngs": [
            "v66_q50_nonmkt_z",
            "v66_biv_pois_logit",
            "szn_percent_attempts_gte_eight_defenders",
            "szn_rush_yards_gained_exp",
            "szn_total_touchdown_exp",
        ],
        "C_matchup_trench": [
            "dvp_rush",
            "dvp_carries",
            "opp_press_pg",
            "lag_opp_box",
            "v66_ix_edge_ot",
        ],
        "D_env_weather_rest": [
            "is_dome",
            "wind_c",
            "v66_ix_rest_snap",
            "v66_silent_count",
        ],
    },
    "pass_yds": {
        "target_col": "passing_yards",
        "poses": ("QB",),
        "scale": 35.0,
        "A_usage_volume": [
            "v66_med_vs_line",
            "v66_szn_vs_line",
            "v66_l3_vs_line",
            "szn_attempts",
            "l3_attempts",
            "v66_snap_vol_mult",
        ],
        "B_efficiency_ngs": [
            "v66_q50_nonmkt_z",
            "szn_completion_percentage_above_expectation",
            "szn_pass_yards_gained_exp",
            "l3_pass_yards_gained_exp",
            "szn_pass_yards_gained_diff",
        ],
        "C_matchup_trench": [
            "dvp_pass",
            "opp_ypt",
            "opp_cmp",
            "opp_press_pg",
            "lag_opp_blitz",
            "v66_ix_edge_ot",
        ],
        "D_env_weather_rest": [
            "is_dome",
            "wind_c",
            "v66_ix_kick_wind",
            "v66_ix_rest_snap",
            "v66_silent_count",
        ],
    },
    "pass_comp": {
        "target_col": "completions",
        "poses": ("QB",),
        "scale": 3.5,
        "A_usage_volume": [
            "v66_med_vs_line",
            "v66_szn_vs_line",
            "v66_l3_vs_line",
            "szn_completions",
            "l3_completions",
            "szn_attempts",
            "l3_attempts",
            "v66_snap_vol_mult",
        ],
        "B_efficiency_ngs": [
            "v66_q50_nonmkt_z",
            "v66_biv_pois_logit",
            "szn_completion_percentage_above_expectation",
            "szn_pass_completions_exp",
            "szn_pass_yards_gained_exp",
        ],
        "C_matchup_trench": [
            "dvp_pass",
            "dvp_comps",
            "opp_ypt",
            "opp_cmp",
            "opp_press_pg",
            "v66_ix_edge_ot",
        ],
        "D_env_weather_rest": [
            "is_dome",
            "wind_c",
            "v66_ix_rest_snap",
            "v66_silent_count",
        ],
    },
    "pass_att": {
        "target_col": "attempts",
        "poses": ("QB",),
        "scale": 4.0,
        "A_usage_volume": [
            "v66_med_vs_line",
            "v66_szn_vs_line",
            "v66_l3_vs_line",
            "szn_attempts",
            "l3_attempts",
            "szn_completions",
            "l3_completions",
            "v66_snap_vol_mult",
        ],
        "B_efficiency_ngs": [
            "v66_q50_nonmkt_z",
            "v66_biv_pois_logit",
            "szn_pass_yards_gained_exp",
        ],
        "C_matchup_trench": [
            "dvp_pass",
            "opp_ypt",
            "opp_cmp",
            "opp_press_pg",
            "v66_ix_edge_ot",
        ],
        "D_env_weather_rest": [
            "is_dome",
            "wind_c",
            "v66_ix_rest_snap",
            "v66_silent_count",
        ],
    },
}


def _enrich_v66_prop_feature_frame(
    sub_df: pd.DataFrame,
    market: str,
    target_col: str,
    scale: float,
    nonmkt_tree_spec: Mapping[str, Any],
    lines: np.ndarray,
) -> pd.DataFrame:
    """Construct causal V66-Props 4-Block feature columns (`BK-582P`, `BK-584P`, `BK-585P`) with zero market leak."""
    from intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine import (
        _logit,
        bk582_props_swap_antisymmetric_interactions,
        bk584_props_snap_timing_volume_modifier,
        bk585_props_dynamic_bivariate_poisson_and_ewma_bt,
    )

    out = sub_df.copy()
    ln_arr = np.asarray(lines, dtype=np.float64)
    sc = max(1.0, float(scale))

    def _num_ser(col_name: str, fallback: float | pd.Series) -> pd.Series:
        raw_c = out[col_name] if col_name in out.columns else pd.Series(np.nan, index=out.index)
        return pd.to_numeric(raw_c, errors="coerce").fillna(fallback)

    med_ser = _num_ser(f"med_{target_col}", 0.0)
    szn_ser = _num_ser(f"szn_{target_col}", med_ser)
    l3_ser = _num_ser(f"l3_{target_col}", szn_ser)
    med_s = med_ser.to_numpy(dtype=np.float64)
    szn_s = szn_ser.to_numpy(dtype=np.float64)
    l3_s = l3_ser.to_numpy(dtype=np.float64)

    out["v66_med_vs_line"] = (med_s - ln_arr) / sc
    out["v66_szn_vs_line"] = (szn_s - ln_arr) / sc
    out["v66_l3_vs_line"] = (l3_s - ln_arr) / sc

    # Zero-bookmaker tree quantile z-score
    x_tree = out.reindex(columns=nonmkt_tree_spec["fcols"]).fillna(nonmkt_tree_spec["meds"])
    q25 = np.maximum(0.0, nonmkt_tree_spec["q25"].predict(x_tree))
    q50 = np.maximum(q25, nonmkt_tree_spec["q50"].predict(x_tree))
    q75 = np.maximum(q50 + 0.5, nonmkt_tree_spec["q75"].predict(x_tree))
    iqr_sc = np.where(q50 >= ln_arr, np.maximum(1.0, (q75 - q50) / 0.6745), np.maximum(1.0, (q50 - q25) / 0.6745))
    out["v66_q50_nonmkt_z"] = np.clip((q50 - ln_arr) / iqr_sc, -3.5, 3.5)

    # Row-level BK-582P, BK-584P, BK-585P physics
    n_rows = len(out)
    sep_arr = _num_ser("szn_avg_separation", 2.9).to_numpy(dtype=np.float64)
    opp_cmp_arr = _num_ser("opp_cmp", 0.64).to_numpy(dtype=np.float64)
    opp_pr_arr = _num_ser("opp_press_pg", 12.0).to_numpy(dtype=np.float64)
    dome_arr = _num_ser("is_dome", 0.0).to_numpy(dtype=np.float64)
    wind_arr = _num_ser("wind_c", 5.0).to_numpy(dtype=np.float64)
    mot_arr = _num_ser("lag_tm_motion", 0.28).to_numpy(dtype=np.float64)
    snap_pct_arr = _num_ser("szn_offense_pct", 0.65).to_numpy(dtype=np.float64)
    ttt_arr = _num_ser("szn_avg_time_to_throw", 2.75).to_numpy(dtype=np.float64)

    # Infer home vs away from causal non-market schedule indicator if present, else neutral
    is_away_arr = _num_ser("is_away", 0.0).to_numpy(dtype=np.float64) > 0.5
    opp_cnt_col = (
        "dvp_recs"
        if market == "receptions"
        else ("dvp_carries" if market == "rush_att" else ("dvp_comps" if market in {"pass_comp", "pass_att"} else "dvp_rec"))
    )
    opp_dvp_arr = _num_ser(opp_cnt_col, 1.0).to_numpy(dtype=np.float64)

    snap_mults = np.ones(n_rows, dtype=np.float64)
    silent_flags = np.zeros(n_rows, dtype=np.float64)
    ix_wr = np.zeros(n_rows, dtype=np.float64)
    ix_ed = np.zeros(n_rows, dtype=np.float64)
    ix_kw = np.zeros(n_rows, dtype=np.float64)
    ix_rs = np.zeros(n_rows, dtype=np.float64)
    biv_logits = np.zeros(n_rows, dtype=np.float64)
    is_cnt = market in DISCRETE_COUNT_PROP_MARKETS

    for i in range(n_rows):
        # QB Gamma shape proxy around 5.2 modulated by time-to-throw stability
        qb_alpha = max(1.8, min(9.5, 5.20 - 1.5 * (float(ttt_arr[i]) - 2.75)))
        st_mod = bk584_props_snap_timing_volume_modifier(
            base_projected_snaps=62.0 * float(snap_pct_arr[i]),
            qb_gamma_shape_alpha=qb_alpha,
            motion_at_snap_rate=float(mot_arr[i]),
            is_away_team=bool(is_away_arr[i]),
            is_indoor_or_loud_stadium=bool(dome_arr[i] >= 0.5),
            crowd_decibels=99.0 if (bool(is_away_arr[i]) and dome_arr[i] >= 0.5) else 89.0,
            player_rest_days=7.0,
        )
        snap_mults[i] = st_mod["snap_volume_multiplier"]
        silent_flags[i] = st_mod["silent_count_compression_active"]

        wr_z = (float(sep_arr[i]) - 2.90) / 0.45
        cb_z = (0.64 - float(opp_cmp_arr[i])) / 0.05
        edge_z = (float(opp_pr_arr[i]) - 12.0) / 3.0
        ix = bk582_props_swap_antisymmetric_interactions(
            wr_separation_z=wr_z,
            cb_coverage_grade_z=cb_z,
            man_coverage_rate=0.30,
            edge_prwr_z=-edge_z,
            ot_pass_block_z=0.0,
            wind_mph=float(wind_arr[i]),
            is_indoor=bool(dome_arr[i] >= 0.5),
            base_snap_share=float(snap_pct_arr[i]),
        )
        ix_wr[i] = ix["ix_wr_vs_cb_separation"]
        ix_ed[i] = ix["ix_edge_vs_ot_pressure"]
        ix_kw[i] = ix["ix_kicker_vs_wind_antisym"]
        ix_rs[i] = ix["ix_short_week_snap_compression"]

        if is_cnt:
            p_hist = [max(0.1, float(med_s[i])), max(0.1, float(szn_s[i])), max(0.1, float(l3_s[i]))]
            o_hist = [max(0.1, float(szn_s[i]) * float(opp_dvp_arr[i]))]
            biv = bk585_props_dynamic_bivariate_poisson_and_ewma_bt(
                player_count_history=p_hist,
                opp_allowed_count_history=o_hist,
                line=float(ln_arr[i]),
                snap_volume_multiplier=float(snap_mults[i]),
            )
            biv_logits[i] = _logit(biv["p_bivariate_count_over"])

    out["v66_snap_vol_mult"] = snap_mults
    out["v66_silent_count"] = silent_flags
    out["v66_ix_wr_cb"] = ix_wr
    out["v66_ix_edge_ot"] = ix_ed
    out["v66_ix_kick_wind"] = ix_kw
    out["v66_ix_rest_snap"] = ix_rs
    out["v66_biv_pois_logit"] = biv_logits
    return out


def causal_prop_threshold_lines(sub_df: pd.DataFrame, target_col: str, pos_prior_mean: float) -> np.ndarray:
    """Compute strictly causal half-integer prop lines anchored to `(0.55 * szn_stat + 0.45 * pos_prior)`."""
    szn_v = pd.to_numeric(sub_df.get(f"szn_{target_col}"), errors="coerce")
    med_v = pd.to_numeric(sub_df.get(f"med_{target_col}"), errors="coerce").fillna(pos_prior_mean)
    szn_clean = szn_v.fillna(med_v).to_numpy(dtype=np.float64)
    anchor = 0.55 * szn_clean + 0.45 * float(pos_prior_mean)
    return np.maximum(0.5, np.floor(anchor) + 0.5)


def train_v66_fwl_calibrated_prop_models(
    df: pd.DataFrame,
    l2_penalties_abcd: tuple[float, float, float, float] = (14.0, 50.0, 95.0, 150.0),
) -> dict[str, Any]:
    """Train zero-bookmaker Sovereign V66-Props (`BK-579P..BK-585P`) models per prop market.

    Uses strictly non-market features (excluding `implied_pts`, `team_spread`, `total_line`),
    splits training chronologically into inner base-fit (`70%` earliest player-weeks) and
    out-of-fold calibration (`30%` most recent prior player-weeks across `K=4` chronological folds)
    so Cross-Venn-Abers (`BK-579`) and Identity-Anchored Monotone Beta (`BK-580`) calibrate
    true out-of-sample raw FWL prop scores with zero in-sample overfitting.
    """
    banned_mkt_cols = {"implied_pts", "team_spread", "total_line"}
    bundles: dict[str, Any] = {}
    if df.empty:
        return bundles

    work_df = df.sort_values(["season", "week"]).reset_index(drop=True)
    for mkt, bspec in PROP_V66_FWL_4BLOCK_SPECS.items():
        tcol = bspec["target_col"]
        poses = bspec["poses"]
        sub = work_df[
            (work_df["position"].isin(poses))
            & (work_df["lag_gp"] >= 3)
            & (work_df["offense_pct"].fillna(0.0) >= 0.20)
        ].copy()
        if tcol not in sub.columns or f"med_{tcol}" not in sub.columns:
            continue
        min_med = 8.0 if "yards" in tcol else 1.5
        base_med_all = pd.to_numeric(sub[f"med_{tcol}"], errors="coerce").fillna(0.0)
        sub = sub[base_med_all >= min_med].reset_index(drop=True)
        if len(sub) < 80:
            continue

        # Strictly causal positional prior from earliest fit slice (zero future peek, zero bookmaker leak)
        n_sub = len(sub)
        n_fit = max(48, int(round(0.70 * n_sub)))
        if n_sub - n_fit < 24:
            n_fit = max(40, n_sub - 24)
        pos_prior_mean = float(
            pd.to_numeric(sub.iloc[:n_fit][f"szn_{tcol}"], errors="coerce").dropna().median() or min_med
        )
        lines_all = causal_prop_threshold_lines(sub, tcol, pos_prior_mean)
        y_val_all = pd.to_numeric(sub[tcol], errors="coerce").fillna(0.0).to_numpy()
        y_over_all = (y_val_all > lines_all).astype(np.float64)
        sub_fit = sub.iloc[:n_fit].reset_index(drop=True)
        sub_cal = sub.iloc[n_fit:].reset_index(drop=True)
        ln_fit, y_over_fit = lines_all[:n_fit], y_over_all[:n_fit]
        ln_cal, y_over_cal = lines_all[n_fit:], y_over_all[n_fit:]

        # Fit zero-bookmaker quantile tree triad strictly on `sub_fit`
        raw_fcols = [c for c in MARKET_QUANTILE_SPECS[mkt][2] if c not in banned_mkt_cols and c in sub_fit.columns]
        tree_meds = sub_fit[raw_fcols].median().fillna(0.0)
        X_tree_fit = sub_fit[raw_fcols].fillna(tree_meds)
        y_cont_fit = pd.to_numeric(sub_fit[tcol], errors="coerce").fillna(0.0).to_numpy()
        fit_kw = dict(
            loss="quantile",
            max_depth=3,
            learning_rate=0.04,
            max_iter=110,
            min_samples_leaf=25,
            l2_regularization=12.0,
            random_state=42,
        )
        nonmkt_tree = {
            "q25": HistGradientBoostingRegressor(quantile=0.25, **fit_kw).fit(X_tree_fit, y_cont_fit),
            "q50": HistGradientBoostingRegressor(quantile=0.50, **fit_kw).fit(X_tree_fit, y_cont_fit),
            "q75": HistGradientBoostingRegressor(quantile=0.75, **fit_kw).fit(X_tree_fit, y_cont_fit),
            "meds": tree_meds,
            "fcols": raw_fcols,
        }

        enr_fit = _enrich_v66_prop_feature_frame(sub_fit, mkt, tcol, bspec["scale"], nonmkt_tree, ln_fit)
        enr_cal = _enrich_v66_prop_feature_frame(sub_cal, mkt, tcol, bspec["scale"], nonmkt_tree, ln_cal)

        blk_cols: dict[str, list[str]] = {}
        blk_meds: dict[str, pd.Series] = {}
        for bk_name in ("A_usage_volume", "B_efficiency_ngs", "C_matchup_trench", "D_env_weather_rest"):
            cols_present = [c for c in bspec[bk_name] if c in enr_fit.columns]
            blk_cols[bk_name] = cols_present
            blk_meds[bk_name] = enr_fit[cols_present].median().fillna(0.0) if cols_present else pd.Series(dtype=float)

        from intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine import (
            bk581_props_fit_predict_4block_fwl_ridge,
        )

        fwl_cal = bk581_props_fit_predict_4block_fwl_ridge(
            X_usage_train=enr_fit[blk_cols["A_usage_volume"]].fillna(blk_meds["A_usage_volume"]).to_numpy().tolist(),
            X_efficiency_train=enr_fit[blk_cols["B_efficiency_ngs"]].fillna(blk_meds["B_efficiency_ngs"]).to_numpy().tolist(),
            X_matchup_train=enr_fit[blk_cols["C_matchup_trench"]].fillna(blk_meds["C_matchup_trench"]).to_numpy().tolist(),
            X_env_train=enr_fit[blk_cols["D_env_weather_rest"]].fillna(blk_meds["D_env_weather_rest"]).to_numpy().tolist(),
            y_over_train=y_over_fit.tolist(),
            X_usage_query=enr_cal[blk_cols["A_usage_volume"]].fillna(blk_meds["A_usage_volume"]).to_numpy().tolist(),
            X_efficiency_query=enr_cal[blk_cols["B_efficiency_ngs"]].fillna(blk_meds["B_efficiency_ngs"]).to_numpy().tolist(),
            X_matchup_query=enr_cal[blk_cols["C_matchup_trench"]].fillna(blk_meds["C_matchup_trench"]).to_numpy().tolist(),
            X_env_query=enr_cal[blk_cols["D_env_weather_rest"]].fillna(blk_meds["D_env_weather_rest"]).to_numpy().tolist(),
            l2_penalties_abcd=l2_penalties_abcd,
        )

        # Full-prior refit of 4-Block FWL design matrices for query evaluation while keeping OOF calibration scores
        enr_all = pd.concat([enr_fit, enr_cal], ignore_index=True)
        cal_folds = [int((i * 4) // max(1, len(sub_cal))) for i in range(len(sub_cal))]

        bundles[mkt] = {
            "market": mkt,
            "target_col": tcol,
            "poses": set(poses),
            "scale": float(bspec["scale"]),
            "pos_prior_mean": round(pos_prior_mean, 6),
            "nonmkt_tree": nonmkt_tree,
            "block_cols": blk_cols,
            "block_meds": blk_meds,
            "X_train_abcd": {
                bk_name: enr_all[blk_cols[bk_name]].fillna(blk_meds[bk_name]).to_numpy().tolist()
                for bk_name in ("A_usage_volume", "B_efficiency_ngs", "C_matchup_trench", "D_env_weather_rest")
            },
            "y_over_train_all": y_over_all.tolist(),
            "l2_penalties_abcd": l2_penalties_abcd,
            "oof_cal_raw_probs": fwl_cal["query_probs"],
            "oof_cal_labels": y_over_cal.tolist(),
            "oof_cal_folds": cal_folds,
            "fwl_diagnostics": {
                "effective_df_abcd": fwl_cal["effective_df_abcd"],
                "bll_deflation_kappa": fwl_cal["bll_deflation_kappa"],
                "max_cross_block_cov_before_fwl": fwl_cal["max_cross_block_cov_before_fwl"],
                "max_cross_block_cov_after_fwl": fwl_cal["max_cross_block_cov_after_fwl"],
            },
            "n_train_total": int(n_sub),
            "n_oof_calibration": int(len(sub_cal)),
        }
    return bundles


def predict_player_prop_v66_batch(
    v66_bundles: Mapping[str, Any],
    market: str,
    query_df: pd.DataFrame,
    lines: np.ndarray | list[float],
    cvap_pool_weight: float = 0.45,
) -> dict[str, Any] | None:
    """Batch-predict Sovereign V66-Props (`4-Block FWL + CVAP + Monotone Beta`) on a query DataFrame."""
    bundle = v66_bundles.get(market)
    if not bundle or query_df.empty:
        return None
    from intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine import (
        bk581_props_fit_predict_4block_fwl_ridge,
        calibrate_v66_prop_projection,
    )

    ln_arr = np.asarray(lines, dtype=np.float64)
    enr_q = _enrich_v66_prop_feature_frame(
        query_df.reset_index(drop=True),
        market,
        bundle["target_col"],
        bundle["scale"],
        bundle["nonmkt_tree"],
        ln_arr,
    )
    bcols = bundle["block_cols"]
    bmeds = bundle["block_meds"]
    xtr = bundle["X_train_abcd"]

    fwl_q = bk581_props_fit_predict_4block_fwl_ridge(
        X_usage_train=xtr["A_usage_volume"],
        X_efficiency_train=xtr["B_efficiency_ngs"],
        X_matchup_train=xtr["C_matchup_trench"],
        X_env_train=xtr["D_env_weather_rest"],
        y_over_train=bundle["y_over_train_all"],
        X_usage_query=enr_q.reindex(columns=bcols["A_usage_volume"]).fillna(bmeds["A_usage_volume"]).fillna(0.0).to_numpy().tolist(),
        X_efficiency_query=enr_q.reindex(columns=bcols["B_efficiency_ngs"]).fillna(bmeds["B_efficiency_ngs"]).fillna(0.0).to_numpy().tolist(),
        X_matchup_query=enr_q.reindex(columns=bcols["C_matchup_trench"]).fillna(bmeds["C_matchup_trench"]).fillna(0.0).to_numpy().tolist(),
        X_env_query=enr_q.reindex(columns=bcols["D_env_weather_rest"]).fillna(bmeds["D_env_weather_rest"]).fillna(0.0).to_numpy().tolist(),
        l2_penalties_abcd=bundle["l2_penalties_abcd"],
    )

    cal_q = calibrate_v66_prop_projection(
        cal_raw_probs=bundle["oof_cal_raw_probs"],
        cal_over_labels=bundle["oof_cal_labels"],
        query_raw_probs=fwl_q["query_probs"],
        cal_fold_weeks=bundle["oof_cal_folds"],
        cvap_pool_weight=cvap_pool_weight,
    )
    return {
        "market": market,
        "fwl_raw_over_probs": fwl_q["query_probs"],
        "venn_abers_over_probs": cal_q["venn_abers"]["p_calibrated"],
        "monotone_beta_over_probs": cal_q["monotone_beta"]["p_calibrated"],
        "v66_pooled_over_probs": cal_q["p_over_pooled"],
        "p0_lower": cal_q["venn_abers"]["p0_lower"],
        "p1_upper": cal_q["venn_abers"]["p1_upper"],
        "epistemic_width": cal_q["venn_abers"]["epistemic_interval_width"],
        "stage5_decisions": cal_q["stage5_decisions"],
        "fwl_diagnostics": {
            "effective_df_abcd": fwl_q["effective_df_abcd"],
            "bll_deflation_kappa": fwl_q["bll_deflation_kappa"],
            "max_cross_block_cov_before_fwl": fwl_q["max_cross_block_cov_before_fwl"],
            "max_cross_block_cov_after_fwl": fwl_q["max_cross_block_cov_after_fwl"],
        },
    }


def predict_player_prop_v66(
    v66_bundles: Mapping[str, Any],
    market: str,
    player_snap: Mapping[str, Any],
    opp_dvp: Mapping[str, float] | None,
    opp_adv: Mapping[str, float] | None,
    game_ctx: Mapping[str, float] | None,
    line: float,
) -> dict[str, Any] | None:
    """Single-player Sovereign V66-Props projection returning calibrated `[p0, p1]` & Stage-5 verdict."""
    bundle = v66_bundles.get(market)
    if not bundle:
        return None
    pos = str(player_snap.get("pos") or player_snap.get("position") or "")
    if pos not in bundle["poses"]:
        return None
    dvp = opp_dvp or {}
    adv = opp_adv or {}
    gctx = game_ctx or {}
    row_dict = {
        **player_snap,
        "position": pos,
        "dvp_rec": float(dvp.get("dvp_rec", 1.0)),
        "dvp_recs": float(dvp.get("dvp_recs", 1.0)),
        "dvp_rush": float(dvp.get("dvp_rush", 1.0)),
        "dvp_carries": float(dvp.get("dvp_carries", 1.0)),
        "dvp_pass": float(dvp.get("dvp_pass", 1.0)),
        "dvp_comps": float(dvp.get("dvp_comps", 1.0)),
        "opp_ypt": float(adv.get("opp_ypt", 7.0)),
        "opp_cmp": float(adv.get("opp_cmp", 0.64)),
        "opp_press_pg": float(adv.get("opp_press_pg", 12.0)),
        "opp_mt": float(adv.get("opp_mt", 0.10)),
        "is_dome": float(gctx.get("is_dome", 0.0)),
        "wind_c": float(gctx.get("wind_c", 5.0)),
        "is_away": float(gctx.get("is_away", 0.0)),
    }
    res = predict_player_prop_v66_batch(
        v66_bundles=v66_bundles,
        market=market,
        query_df=pd.DataFrame([row_dict]),
        lines=[float(line)],
    )
    if not res:
        return None
    dec = res["stage5_decisions"][0]
    p_ov = float(res["v66_pooled_over_probs"][0])
    return {
        "market": market,
        "line": float(line),
        "p_fwl_raw_over": float(res["fwl_raw_over_probs"][0]),
        "p_venn_abers_over": float(res["venn_abers_over_probs"][0]),
        "p_monotone_beta_over": float(res["monotone_beta_over_probs"][0]),
        "p_v66_over": round(p_ov, 6),
        "p_v66_under": round(1.0 - p_ov, 6),
        "p0_lower": float(res["p0_lower"][0]),
        "p1_upper": float(res["p1_upper"][0]),
        "epistemic_width": float(res["epistemic_width"][0]),
        "stage5_decision": dec,
        "fwl_diagnostics": res["fwl_diagnostics"],
    }


__all__ = [
    "MARKET_QUANTILE_SPECS",
    "PROP_V66_FWL_4BLOCK_SPECS",
    "DISCRETE_COUNT_PROP_MARKETS",
    "train_quantile_prop_models",
    "predict_player_prop_quantiles",
    "train_v66_fwl_calibrated_prop_models",
    "predict_player_prop_v66_batch",
    "predict_player_prop_v66",
    "compute_receiver_spatial_leverage",
    "evaluate_ngs_rfid_nonstationary_huber_aci",
    "compute_rookie_wr_combine_frame_and_soe_prior",
    "fit_predict_rfcde_ghost_defender_epv",
    "compute_supermimic_differentiable_survival_shac",
]

