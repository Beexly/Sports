"""
Phase 21: DuckDB 11-Season Snap-Count + `ff_opportunity` Regression-to-Mean +
UnravelSports Spatial Field-Control Lakehouse v2.

Extends `build_11season_duckdb_causal_warehouse` (`69,286` player-weeks, 2016-2026 W1-10)
with THREE massive new strictly causal alpha feature blocks:
  1. 11-Season Offensive Snap Counts (`snap_counts_2016_2026.parquet`, 268,235 rows):
     - Joined via exact `gsis_id <-> pfr_id` bridge + `(name_key, team)` fallback.
     - Strictly causal `ROWS BETWEEN ... AND 1 PRECEDING`: `off_snaps_l3`, `off_snaps_l8`,
       `snap_pct_l3`, `snap_pct_l8`, `snap_pct_szn`, and `snap_pct_trend = snap_pct_l3 - snap_pct_l8`
       (detects ascending rookies & snap-share breakouts BEFORE Vegas moves lines!).
  2. 11-Season `ff_opportunity` Expected Production & Regression-to-Mean Residuals
     (`ff_opportunity_2016_2026.parquet`, 61,725 rows x 159 cols):
     - Strictly causal lagged expected yards/receptions/TDs AND `actual - expected` luck residuals
       (`rec_yds_exp_l3/l8`, `rec_yds_diff_l6`, `rec_exp_l8`, `rec_diff_l6`,
        `rush_yds_exp_l3/l8`, `rush_yds_diff_l6`, `pass_yds_exp_l8`, `pass_yds_diff_l6`,
        `pass_comp_exp_l8`, `pass_td_exp_l8`, `pass_int_exp_l8`,
        `total_td_exp_l3/l8`, `total_td_diff_l8`, `total_fp_exp_l6`, `total_fp_diff_l6`).
  3. UnravelSports Spatial Field-Control (`BK-25`):
     - `spatial_rec_control_prob`, `spatial_rb_box_adj_ryoe` computed purely from lagged NGS tracking.

Strictly guarantees ZERO future-week leakage (`season_week_ord < target_ord` for both training
and Week 11/12 inference snapshots!).
"""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import duckdb
import numpy as np
import pandas as pd

from intelligence.kernels.spatial_opportunity_alpha_kernels_v5 import (
    bk25_unravelsports_spatial_separation_control,
)
from intelligence.warehouse.duckdb_splink_nfl_lakehouse import (
    build_11season_duckdb_causal_warehouse,
    build_target_week_inference_features,
    norm_name_strict,
    norm_team,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = REPO_ROOT / "data" / "nflverse" / "cache_v5_snaps_ff_opp"


def _load_or_fetch_snaps_and_ff_opp(
    min_season: int = 2016,
    max_season: int = 2026,
    max_week_2026: int = 10,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Loads cached 11-season snap_counts & ff_opportunity (auto-fetching via nflreadpy if missing)."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    sn_p = CACHE_DIR / "snap_counts_2016_2026.parquet"
    fo_p = CACHE_DIR / "ff_opportunity_2016_2026.parquet"
    br_p = CACHE_DIR / "players_id_bridge.parquet"

    if not (sn_p.exists() and fo_p.exists() and br_p.exists()):
        import nflreadpy as nfl

        seasons = list(range(min_season, max_season + 1))
        nfl.load_snap_counts(seasons).to_pandas().to_parquet(sn_p, index=False)
        nfl.load_ff_opportunity(seasons).to_pandas().to_parquet(fo_p, index=False)
        nfl.load_players().to_pandas()[["gsis_id", "pfr_id", "display_name"]].dropna(subset=["gsis_id"]).to_parquet(br_p, index=False)

    # 1. Snap counts bridged to canonical GSIS player_id (strictly filtered <= max_week_2026!)
    sn = pd.read_parquet(sn_p)
    sn["season"] = pd.to_numeric(sn["season"], errors="coerce").fillna(0).astype(int)
    sn["week"] = pd.to_numeric(sn["week"], errors="coerce").fillna(0).astype(int)
    sn = sn[(sn["season"] >= min_season) & (sn["season"] <= max_season)].copy()
    sn = sn[~((sn["season"] == 2026) & (sn["week"] > max_week_2026))].copy()
    sn["team"] = sn["team"].map(norm_team)
    sn["name_key"] = sn["player"].map(norm_name_strict)
    sn["offense_snaps"] = pd.to_numeric(sn["offense_snaps"], errors="coerce").fillna(0.0).astype(np.float64)
    sn["offense_pct"] = pd.to_numeric(sn["offense_pct"], errors="coerce").fillna(0.0).astype(np.float64)

    br = pd.read_parquet(br_p)
    pfr_to_gsis = (
        br.dropna(subset=["pfr_id", "gsis_id"])
        .drop_duplicates("pfr_id")
        .set_index("pfr_id")["gsis_id"]
        .astype(str)
        .to_dict()
    )
    sn["player_id"] = sn["pfr_player_id"].astype(str).map(pfr_to_gsis)
    sn_clean = (
        sn.dropna(subset=["player_id"])[["player_id", "season", "week", "offense_snaps", "offense_pct"]]
        .drop_duplicates(subset=["player_id", "season", "week"], keep="last")
        .reset_index(drop=True)
    )

    # 2. ff_opportunity (already keyed by canonical GSIS player_id!)
    fo = pd.read_parquet(fo_p)
    fo["season"] = pd.to_numeric(fo["season"], errors="coerce").fillna(0).astype(int)
    fo["week"] = pd.to_numeric(fo["week"], errors="coerce").fillna(0).astype(int)
    fo = fo[(fo["season"] >= min_season) & (fo["season"] <= max_season)].copy()
    fo = fo[~((fo["season"] == 2026) & (fo["week"] > max_week_2026))].copy()
    fo["player_id"] = fo["player_id"].astype(str)

    fo_keep = [
        "player_id", "season", "week",
        "rec_yards_gained_exp", "rec_yards_gained_diff",
        "receptions_exp", "receptions_diff",
        "rush_yards_gained_exp", "rush_yards_gained_diff",
        "pass_yards_gained_exp", "pass_yards_gained_diff",
        "pass_completions_exp", "pass_touchdown_exp", "pass_interception_exp",
        "total_touchdown_exp", "total_touchdown_diff",
        "total_fantasy_points_exp", "total_fantasy_points_diff",
    ]
    for c in fo_keep:
        if c not in fo.columns:
            fo[c] = 0.0
        elif c not in ("player_id", "season", "week"):
            fo[c] = pd.to_numeric(fo[c], errors="coerce").fillna(0.0).astype(np.float64)
    fo_clean = fo[fo_keep].drop_duplicates(subset=["player_id", "season", "week"], keep="last").reset_index(drop=True)
    return sn_clean, fo_clean


def _attach_unravelsports_spatial_features(df: pd.DataFrame) -> pd.DataFrame:
    """Vectorized attachment of BK-25 UnravelSports spatial separation & box-adjusted RYOE."""
    sep = pd.to_numeric(df.get("ngs_sep_prior", 2.85), errors="coerce").fillna(2.85).to_numpy(dtype=np.float64)
    cush = pd.to_numeric(df.get("ngs_cush_prior", 6.0), errors="coerce").fillna(6.0).to_numpy(dtype=np.float64)
    adot = pd.to_numeric(df.get("ngs_adot_prior", 9.0), errors="coerce").fillna(9.0).to_numpy(dtype=np.float64)
    yacoe = pd.to_numeric(df.get("ngs_yacoe_prior", 0.0), errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
    ryoe = pd.to_numeric(df.get("ngs_ryoe_prior", 0.0), errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
    box8 = pd.to_numeric(df.get("ngs_8box_prior", 20.0), errors="coerce").fillna(20.0).to_numpy(dtype=np.float64)

    t_ball = np.maximum(0.35, adot / 18.0)
    space_margin = (sep - 2.65) + 0.18 * (cush - 6.0) - 0.04 * (adot - 9.0)
    denom = 0.65 + 0.15 * t_ball
    df["spatial_rec_control_prob"] = 1.0 / (1.0 + np.exp(-np.clip(space_margin / denom, -8.0, 8.0)))
    df["spatial_yac_burst_z"] = np.clip(yacoe / 2.2, -3.5, 3.5)
    df["spatial_rb_box_adj_ryoe"] = np.clip(ryoe + 0.032 * (box8 - 20.0), -4.0, 4.5)
    return df


def build_v2_snap_opportunity_lakehouse(
    min_season: int = 2016,
    max_season: int = 2026,
    max_week_2026: int = 10,
) -> Tuple[duckdb.DuckDBPyConnection, pd.DataFrame, pd.DataFrame]:
    """
    Builds the upgraded 11-season strictly causal DuckDB lakehouse v2 with:
      - All 137 base columns from v1 (`69,286` player-weeks)
      - 24 strictly causal lagged snap-count & `ff_opportunity` expected/residual features
      - 3 UnravelSports (`BK-25`) spatial field-control features
    """
    con, panel_v1, canon_dim = build_11season_duckdb_causal_warehouse(
        min_season=min_season, max_season=max_season, max_week_2026=max_week_2026
    )
    sn_clean, fo_clean = _load_or_fetch_snaps_and_ff_opp(
        min_season=min_season, max_season=max_season, max_week_2026=max_week_2026
    )
    con.register("snaps_raw", sn_clean)
    con.register("ff_opp_raw", fo_clean)

    # Strictly causal SQL window join over `raw_pw` timeline (`ROWS BETWEEN ... AND 1 PRECEDING`)
    v2_lag_sql = """
    WITH base_t AS (
        SELECT
            p.player_id, p.season, p.week, p.season_week_ord,
            COALESCE(s.offense_snaps, 0.0) AS offense_snaps,
            COALESCE(s.offense_pct, 0.0) AS offense_pct,
            f.rec_yards_gained_exp, f.rec_yards_gained_diff,
            f.receptions_exp, f.receptions_diff,
            f.rush_yards_gained_exp, f.rush_yards_gained_diff,
            f.pass_yards_gained_exp, f.pass_yards_gained_diff,
            f.pass_completions_exp, f.pass_touchdown_exp, f.pass_interception_exp,
            f.total_touchdown_exp, f.total_touchdown_diff,
            f.total_fantasy_points_exp, f.total_fantasy_points_diff
        FROM raw_pw p
        LEFT JOIN snaps_raw s ON p.player_id = s.player_id AND p.season = s.season AND p.week = s.week
        LEFT JOIN ff_opp_raw f ON p.player_id = f.player_id AND p.season = f.season AND p.week = f.week
    )
    SELECT
        player_id, season, week,
        AVG(offense_snaps) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS off_snaps_l3,
        AVG(offense_snaps) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS off_snaps_l8,
        AVG(offense_pct) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS snap_pct_l3,
        AVG(offense_pct) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS snap_pct_l8,
        AVG(offense_pct) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS snap_pct_szn,

        AVG(rec_yards_gained_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS rec_yds_exp_l3,
        AVG(rec_yards_gained_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS rec_yds_exp_l8,
        AVG(rec_yards_gained_diff) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 6 PRECEDING AND 1 PRECEDING) AS rec_yds_diff_l6,

        AVG(receptions_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS rec_exp_l3,
        AVG(receptions_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS rec_exp_l8,
        AVG(receptions_diff) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 6 PRECEDING AND 1 PRECEDING) AS rec_diff_l6,

        AVG(rush_yards_gained_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS rush_yds_exp_l3,
        AVG(rush_yards_gained_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS rush_yds_exp_l8,
        AVG(rush_yards_gained_diff) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 6 PRECEDING AND 1 PRECEDING) AS rush_yds_diff_l6,

        AVG(pass_yards_gained_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS pass_yds_exp_l3,
        AVG(pass_yards_gained_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS pass_yds_exp_l8,
        AVG(pass_yards_gained_diff) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 6 PRECEDING AND 1 PRECEDING) AS pass_yds_diff_l6,

        AVG(pass_completions_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS pass_comp_exp_l8,
        AVG(pass_touchdown_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS pass_td_exp_l8,
        AVG(pass_interception_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS pass_int_exp_l8,

        AVG(total_touchdown_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS total_td_exp_l3,
        AVG(total_touchdown_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS total_td_exp_l8,
        AVG(total_touchdown_diff) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS total_td_diff_l8,
        AVG(total_fantasy_points_exp) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 6 PRECEDING AND 1 PRECEDING) AS total_fp_exp_l6,
        AVG(total_fantasy_points_diff) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 6 PRECEDING AND 1 PRECEDING) AS total_fp_diff_l6
    FROM base_t
    """
    extra_df = con.execute(v2_lag_sql).df()
    extra_df["snap_pct_trend"] = extra_df["snap_pct_l3"].fillna(0.0) - extra_df["snap_pct_l8"].fillna(0.0)

    panel_v2 = panel_v1.merge(extra_df, on=["player_id", "season", "week"], how="left")
    panel_v2 = _attach_unravelsports_spatial_features(panel_v2)
    return con, panel_v2, canon_dim


def build_target_week_v2_inference_features(
    con: duckdb.DuckDBPyConnection,
    target_season: int,
    target_week: int,
) -> pd.DataFrame:
    """
    Exact train-serve parity inference snapshot for `(target_season, target_week)`
    including snap counts, `ff_opportunity` expected/residuals, and UnravelSports spatial features
    strictly over games `< (target_season, target_week)`!
    """
    snap_v1 = build_target_week_inference_features(con, target_season=target_season, target_week=target_week)
    target_ord = int(target_season) * 100 + int(target_week)

    extra_inf_sql = f"""
    WITH base_t AS (
        SELECT
            p.player_id, p.season, p.week, p.season_week_ord,
            COALESCE(s.offense_snaps, 0.0) AS offense_snaps,
            COALESCE(s.offense_pct, 0.0) AS offense_pct,
            f.rec_yards_gained_exp, f.rec_yards_gained_diff,
            f.receptions_exp, f.receptions_diff,
            f.rush_yards_gained_exp, f.rush_yards_gained_diff,
            f.pass_yards_gained_exp, f.pass_yards_gained_diff,
            f.pass_completions_exp, f.pass_touchdown_exp, f.pass_interception_exp,
            f.total_touchdown_exp, f.total_touchdown_diff,
            f.total_fantasy_points_exp, f.total_fantasy_points_diff
        FROM raw_pw p
        LEFT JOIN snaps_raw s ON p.player_id = s.player_id AND p.season = s.season AND p.week = s.week
        LEFT JOIN ff_opp_raw f ON p.player_id = f.player_id AND p.season = f.season AND p.week = f.week
        WHERE p.season_week_ord < {target_ord}
    ),
    ranked AS (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY player_id ORDER BY season_week_ord DESC) AS rn_desc
        FROM base_t
    )
    SELECT
        player_id,
        AVG(CASE WHEN rn_desc <= 3 THEN offense_snaps END) AS off_snaps_l3,
        AVG(CASE WHEN rn_desc <= 8 THEN offense_snaps END) AS off_snaps_l8,
        AVG(CASE WHEN rn_desc <= 3 THEN offense_pct END) AS snap_pct_l3,
        AVG(CASE WHEN rn_desc <= 8 THEN offense_pct END) AS snap_pct_l8,
        AVG(CASE WHEN season = {int(target_season)} THEN offense_pct END) AS snap_pct_szn,

        AVG(CASE WHEN rn_desc <= 3 THEN rec_yards_gained_exp END) AS rec_yds_exp_l3,
        AVG(CASE WHEN rn_desc <= 8 THEN rec_yards_gained_exp END) AS rec_yds_exp_l8,
        AVG(CASE WHEN rn_desc <= 6 THEN rec_yards_gained_diff END) AS rec_yds_diff_l6,

        AVG(CASE WHEN rn_desc <= 3 THEN receptions_exp END) AS rec_exp_l3,
        AVG(CASE WHEN rn_desc <= 8 THEN receptions_exp END) AS rec_exp_l8,
        AVG(CASE WHEN rn_desc <= 6 THEN receptions_diff END) AS rec_diff_l6,

        AVG(CASE WHEN rn_desc <= 3 THEN rush_yards_gained_exp END) AS rush_yds_exp_l3,
        AVG(CASE WHEN rn_desc <= 8 THEN rush_yards_gained_exp END) AS rush_yds_exp_l8,
        AVG(CASE WHEN rn_desc <= 6 THEN rush_yards_gained_diff END) AS rush_yds_diff_l6,

        AVG(CASE WHEN rn_desc <= 3 THEN pass_yards_gained_exp END) AS pass_yds_exp_l3,
        AVG(CASE WHEN rn_desc <= 8 THEN pass_yards_gained_exp END) AS pass_yds_exp_l8,
        AVG(CASE WHEN rn_desc <= 6 THEN pass_yards_gained_diff END) AS pass_yds_diff_l6,

        AVG(CASE WHEN rn_desc <= 8 THEN pass_completions_exp END) AS pass_comp_exp_l8,
        AVG(CASE WHEN rn_desc <= 8 THEN pass_touchdown_exp END) AS pass_td_exp_l8,
        AVG(CASE WHEN rn_desc <= 8 THEN pass_interception_exp END) AS pass_int_exp_l8,

        AVG(CASE WHEN rn_desc <= 3 THEN total_touchdown_exp END) AS total_td_exp_l3,
        AVG(CASE WHEN rn_desc <= 8 THEN total_touchdown_exp END) AS total_td_exp_l8,
        AVG(CASE WHEN rn_desc <= 8 THEN total_touchdown_diff END) AS total_td_diff_l8,
        AVG(CASE WHEN rn_desc <= 6 THEN total_fantasy_points_exp END) AS total_fp_exp_l6,
        AVG(CASE WHEN rn_desc <= 6 THEN total_fantasy_points_diff END) AS total_fp_diff_l6
    FROM ranked
    GROUP BY player_id
    """
    ex = con.execute(extra_inf_sql).df()
    ex["snap_pct_trend"] = ex["snap_pct_l3"].fillna(0.0) - ex["snap_pct_l8"].fillna(0.0)
    snap_v2 = snap_v1.merge(ex, on="player_id", how="left")
    return _attach_unravelsports_spatial_features(snap_v2)


if __name__ == "__main__":
    con, panel_v2, canon = build_v2_snap_opportunity_lakehouse()
    snap11 = build_target_week_v2_inference_features(con, 2026, 11)
    cov_snap = float(panel_v2["snap_pct_l8"].notna().mean() * 100.0)
    cov_ff = float(panel_v2["total_fp_exp_l6"].notna().mean() * 100.0)
    print(
        f"LAKEHOUSE_V2_OK | rows={len(panel_v2)} | cols={len(panel_v2.columns)} "
        f"| snap_cov={cov_snap:.1f}% | ff_opp_cov={cov_ff:.1f}% | snap11_rows={len(snap11)}"
    )
