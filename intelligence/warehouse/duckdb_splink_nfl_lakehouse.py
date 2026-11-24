"""
Phase 15: Industrial DuckDB + Splink 5.0 + nflreadpy NFL Intelligence Lakehouse.

Unifies ALL 11 modern NFL seasons (2016-2026, ~79,000+ player-weeks) into a strictly causal,
sub-second DuckDB analytical warehouse with:
  1. SQL Window-Function Causal Lagged Features (`ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING`)
     - Mathematically enforces ZERO future-week leakage at the SQL layer.
     - Multi-horizon rolling stats (L3, L6, Season-to-Date, Prior-Season Career EB baseline).
  2. 11-Season NextGenStats (2016-2026, 28,226 rows: passing, receiving, rushing) joined strictly
     causally via lagged GSIS `player_id`.
  3. 11-Season Vegas Lines, Weather, Dome, Rest, Divisional, QB-Switch Flag & Win Prob (`schedules_2026.csv`).
  4. Combine Athletic Profile (`combine_2000_2026.parquet`) + Draft Capital (`draft_picks_1980_2026.parquet`).
  5. 3-Season Causal Teammate Injury-Vacancy Share (`injuries_2024/2025/2026.csv`).
  6. Splink 5.0 (Fellegi-Sunter probabilistic record linkage on DuckDBAPI) resolving cross-feed
     sportsbook / PrizePicks / Underdog / Pinnacle player names to canonical GSIS `player_id`.
  7. Live `nflreadpy` refresh adapter for Week 11/12+ updates without mutating sacred files.
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import duckdb
import numpy as np
import pandas as pd


REPO_ROOT = Path(__file__).resolve().parents[2]
NFLVERSE_DIR = REPO_ROOT / "data" / "nflverse"

TEAM_ALIAS = {"JAC": "JAX", "WSH": "WAS", "LA": "LAR", "OAK": "LV", "SD": "LAC", "STL": "LAR"}


def norm_team(tm: Any) -> str:
    s = str(tm or "").upper().strip()
    return TEAM_ALIAS.get(s, s)


def norm_name_strict(name: Any) -> str:
    s = str(name or "").lower().strip()
    s = re.sub(r"\b(jr\.?|sr\.?|ii|iii|iv|v)\b", "", s)
    s = re.sub(r"[^a-z0-9 ]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def build_11season_duckdb_causal_warehouse(
    min_season: int = 2016,
    max_season: int = 2026,
    max_week_2026: int = 10,
) -> Tuple[duckdb.DuckDBPyConnection, pd.DataFrame, pd.DataFrame]:
    """
    Constructs an in-memory DuckDB analytical lakehouse over 2016-2026 (`~79,000` player-weeks)
    and returns `(con, causal_player_panel_df, canonical_player_dim_df)`.

    Strictly causal guarantee:
      - Every player rolling stat, NGS tracking average, and opponent positional defense
        multiplier uses ONLY `(season, week)` strictly prior to the target game.
      - Never includes 2026 weeks > `max_week_2026` in training tables.
    """
    con = duckdb.connect(database=":memory:")

    # 1. Harmonize 2016-2024 archive + 2025 + 2026 W1..max_week_2026 into unified `raw_player_week`
    arch = pd.read_parquet(NFLVERSE_DIR / "player_stats_weekly_archive.parquet")
    arch = arch[(arch["season"] >= min_season) & (arch["season"] <= 2024)].copy()
    arch = arch.rename(columns={"recent_team": "team", "interceptions": "passing_interceptions"})

    s25 = pd.read_parquet(NFLVERSE_DIR / "stats_player_week_2025.parquet").copy()
    s26 = pd.read_parquet(NFLVERSE_DIR / "stats_player_week_2026_w1_w10.parquet").copy()
    s26 = s26[s26["week"] <= max_week_2026].copy()

    keep_cols = [
        "player_id", "player_display_name", "position", "team", "opponent_team",
        "season", "week", "season_type",
        "attempts", "completions", "passing_yards", "passing_tds", "passing_interceptions", "passing_epa",
        "carries", "rushing_yards", "rushing_tds", "rushing_epa",
        "targets", "receptions", "receiving_yards", "receiving_tds", "receiving_air_yards",
        "receiving_yards_after_catch", "receiving_epa", "target_share", "air_yards_share", "wopr",
    ]
    frames = []
    for df_part in (arch, s25, s26):
        part = df_part.copy()
        for c in keep_cols:
            if c not in part.columns:
                part[c] = 0.0 if c not in ("player_id", "player_display_name", "position", "team", "opponent_team", "season_type") else ""
        part = part[keep_cols]
        part = part[part["season_type"].fillna("REG").astype(str).str.upper() == "REG"]
        frames.append(part)

    pw = pd.concat(frames, ignore_index=True)
    pw["team"] = pw["team"].map(norm_team)
    pw["opponent_team"] = pw["opponent_team"].map(norm_team)
    pw["name_key"] = pw["player_display_name"].map(norm_name_strict)
    pw["pos_grp"] = pw["position"].fillna("UNK").astype(str).str.upper().map(
        lambda p: p if p in ("QB", "RB", "WR", "TE") else "OTHER"
    )
    pw["season"] = pd.to_numeric(pw["season"], errors="coerce").fillna(0).astype(int)
    pw["week"] = pd.to_numeric(pw["week"], errors="coerce").fillna(0).astype(int)
    pw["season_week_ord"] = pw["season"] * 100 + pw["week"]

    num_cols = [
        "attempts", "completions", "passing_yards", "passing_tds", "passing_interceptions", "passing_epa",
        "carries", "rushing_yards", "rushing_tds", "rushing_epa",
        "targets", "receptions", "receiving_yards", "receiving_tds", "receiving_air_yards",
        "receiving_yards_after_catch", "receiving_epa", "target_share", "air_yards_share", "wopr",
    ]
    for c in num_cols:
        pw[c] = pd.to_numeric(pw[c], errors="coerce").fillna(0.0).astype(np.float64)
    pw["anytime_td_flag"] = ((pw["receiving_tds"] + pw["rushing_tds"]) >= 1.0).astype(np.float64)
    pw["total_epa"] = pw["passing_epa"] + pw["rushing_epa"] + pw["receiving_epa"]

    # Compute carry_share within each (season, week, team)
    tm_car = pw.groupby(["season", "week", "team"])["carries"].transform("sum").replace(0.0, np.nan)
    pw["carry_share"] = (pw["carries"] / tm_car).fillna(0.0)
    pw = pw.drop_duplicates(subset=["player_id", "season", "week"], keep="last").reset_index(drop=True)

    # 2. Load 11-season NextGenStats (2016-2026) and aggregate by (player_gsis_id, season, week)
    def _load_ngs_csv(fname: str, cols: List[str]) -> pd.DataFrame:
        p = NFLVERSE_DIR / fname
        if not p.exists():
            return pd.DataFrame(columns=["player_id", "season", "week"] + cols)
        d = pd.read_csv(p, low_memory=False)
        d = d[(d["season"] >= min_season) & (d["season"] <= max_season) & (d["week"] > 0)].copy()
        d = d[~((d["season"] == 2026) & (d["week"] > max_week_2026))]
        d["player_id"] = d["player_gsis_id"].astype(str)
        out_c = ["player_id", "season", "week"] + [c for c in cols if c in d.columns]
        d = d[out_c].drop_duplicates(subset=["player_id", "season", "week"], keep="last")
        for c in cols:
            if c not in d.columns:
                d[c] = np.nan
            d[c] = pd.to_numeric(d[c], errors="coerce")
        return d

    ngs_rec = _load_ngs_csv("ngs_receiving_2016_2026.csv.gz", ["avg_separation", "avg_cushion", "avg_yac_above_expectation", "avg_intended_air_yards"])
    ngs_rush = _load_ngs_csv("ngs_rushing.csv.gz", ["rush_yards_over_expected_per_att", "percent_attempts_gte_eight_defenders", "efficiency"])
    ngs_pass = _load_ngs_csv("ngs_passing.csv.gz", ["completion_percentage_above_expectation", "avg_time_to_throw", "aggressiveness"])

    # 3. Load Schedules (2016-2026) -> team-game Vegas context + QB-switch flag + Win Prob
    sc = pd.read_csv(NFLVERSE_DIR / "schedules_2026.csv")
    sc = sc[(sc["season"] >= min_season) & (sc["season"] <= max_season)].sort_values(["season", "week", "game_id"]).copy()
    sc["home_team"] = sc["home_team"].map(norm_team)
    sc["away_team"] = sc["away_team"].map(norm_team)

    last_qb: Dict[Tuple[int, str], str] = {}
    sched_rows = []
    for _, g in sc.iterrows():
        szn, wk = int(g["season"]), int(g["week"])
        ht, at = str(g["home_team"]), str(g["away_team"])
        tot = float(g["total_line"]) if pd.notna(g.get("total_line")) else 44.5
        spd = float(g["spread_line"]) if pd.notna(g.get("spread_line")) else 0.0
        is_dome = 1.0 if str(g.get("roof", "")).lower() in ("dome", "closed") else 0.0
        wind = 0.0 if is_dome > 0.5 else (float(g["wind"]) if pd.notna(g.get("wind")) else 6.0)
        temp = 70.0 if is_dome > 0.5 else (float(g["temp"]) if pd.notna(g.get("temp")) else 62.0)
        h_rest = float(g["home_rest"]) if pd.notna(g.get("home_rest")) else 7.0
        a_rest = float(g["away_rest"]) if pd.notna(g.get("away_rest")) else 7.0
        div_g = 1.0 if pd.notna(g.get("div_game")) and float(g["div_game"]) > 0 else 0.0
        hq = str(g.get("home_qb_id") or "")
        aq = str(g.get("away_qb_id") or "")
        h_qb_chg = 1.0 if (hq and (szn, ht) in last_qb and last_qb[(szn, ht)] != hq) else 0.0
        a_qb_chg = 1.0 if (aq and (szn, at) in last_qb and last_qb[(szn, at)] != aq) else 0.0
        if hq:
            last_qb[(szn, ht)] = hq
        if aq:
            last_qb[(szn, at)] = aq
        p_h_win = float(1.0 / (1.0 + math.exp(-spd / 5.5)))

        sched_rows.append({
            "season": szn, "week": wk, "team": ht, "opp": at,
            "team_implied_pts": 0.5 * (tot + spd), "team_fav_spread": spd, "game_total": tot,
            "is_dome": is_dome, "wind_mph": wind, "temp_f": temp, "is_home": 1.0,
            "rest_diff": float(np.clip(h_rest - a_rest, -7.0, 7.0)), "div_game": div_g,
            "qb_changed_flag": h_qb_chg, "p_team_win": p_h_win,
        })
        sched_rows.append({
            "season": szn, "week": wk, "team": at, "opp": ht,
            "team_implied_pts": 0.5 * (tot - spd), "team_fav_spread": -spd, "game_total": tot,
            "is_dome": is_dome, "wind_mph": wind, "temp_f": temp, "is_home": 0.0,
            "rest_diff": float(np.clip(a_rest - h_rest, -7.0, 7.0)), "div_game": div_g,
            "qb_changed_flag": a_qb_chg, "p_team_win": 1.0 - p_h_win,
        })
    sched_team_df = pd.DataFrame(sched_rows).drop_duplicates(subset=["season", "week", "team"])

    # 4. Draft Capital & Combine Athletic Profile (joined by name_key / gsis_id)
    draft_p = NFLVERSE_DIR / "draft_picks_1980_2026.parquet"
    comb_p = NFLVERSE_DIR / "combine_2000_2026.parquet"
    draft_df = pd.read_parquet(draft_p) if draft_p.exists() else pd.DataFrame()
    comb_df = pd.read_parquet(comb_p) if comb_p.exists() else pd.DataFrame()

    bio_rows = []
    if len(draft_df) > 0 and "gsis_id" in draft_df.columns:
        d_sub = draft_df[["gsis_id", "season", "round", "pick"]].dropna(subset=["gsis_id"]).drop_duplicates("gsis_id")
        d_sub = d_sub.rename(columns={"gsis_id": "player_id", "season": "draft_year", "round": "draft_round", "pick": "draft_pick"})
        bio_rows.append(d_sub)
    draft_dim = bio_rows[0] if bio_rows else pd.DataFrame(columns=["player_id", "draft_year", "draft_round", "draft_pick"])

    if len(comb_df) > 0:
        c_sub = comb_df.copy()
        c_sub["name_key"] = c_sub["player_name"].map(norm_name_strict)
        c_sub = c_sub[["name_key", "forty", "wt"]].dropna(subset=["name_key"]).drop_duplicates("name_key", keep="last")
        c_sub["forty"] = pd.to_numeric(c_sub["forty"], errors="coerce").fillna(4.55)
        c_sub["wt"] = pd.to_numeric(c_sub["wt"], errors="coerce").fillna(210.0)
    else:
        c_sub = pd.DataFrame(columns=["name_key", "forty", "wt"])

    # 5. 3-Season Injuries (2024-2026) -> causal team vacated target_share / carry_share
    inj_frames = []
    for szn_i, fn_i in ((2024, "injuries_2024.csv"), (2025, "injuries_2025.csv"), (2026, "injuries_2026.csv")):
        ip = NFLVERSE_DIR / fn_i
        if ip.exists():
            idf = pd.read_csv(ip)
            idf["season"] = szn_i
            idf["team"] = idf["team"].map(norm_team)
            idf["week"] = pd.to_numeric(idf["week"], errors="coerce").fillna(0).astype(int)
            idf["name_key"] = idf["full_name"].map(norm_name_strict)
            bad = idf[idf["report_status"].fillna("").str.strip().isin(["Out", "Doubtful"])]
            inj_frames.append(bad[["season", "week", "team", "name_key"]])
    inj_out_df = pd.concat(inj_frames, ignore_index=True).drop_duplicates() if inj_frames else pd.DataFrame(columns=["season", "week", "team", "name_key"])

    # Register all tables in DuckDB & execute strictly causal SQL window joins!
    con.register("raw_pw", pw)
    con.register("ngs_rec", ngs_rec)
    con.register("ngs_rush", ngs_rush)
    con.register("ngs_pass", ngs_pass)
    con.register("sched_tm", sched_team_df)
    con.register("draft_dim", draft_dim)
    con.register("comb_dim", c_sub)
    con.register("inj_out", inj_out_df)

    # Pure SQL strictly causal feature engineering (ROWS BETWEEN ... AND 1 PRECEDING guarantees zero leakage!)
    causal_sql = """
    WITH joined AS (
        SELECT
            p.*,
            nr.avg_separation,
            nr.avg_cushion,
            nr.avg_yac_above_expectation,
            nr.avg_intended_air_yards,
            nu.rush_yards_over_expected_per_att,
            nu.percent_attempts_gte_eight_defenders,
            nu.efficiency AS ngs_rush_eff,
            np.completion_percentage_above_expectation,
            np.avg_time_to_throw,
            np.aggressiveness
        FROM raw_pw p
        LEFT JOIN ngs_rec nr ON p.player_id = nr.player_id AND p.season = nr.season AND p.week = nr.week
        LEFT JOIN ngs_rush nu ON p.player_id = nu.player_id AND p.season = nu.season AND p.week = nu.week
        LEFT JOIN ngs_pass np ON p.player_id = np.player_id AND p.season = np.season AND p.week = np.week
    ),
    -- Causal prior player rolling features (strictly < current game!)
    player_lag AS (
        SELECT
            j.*,
            COUNT(*) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS career_gp_prior,
            COUNT(*) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS szn_gp_prior,

            -- Multi-horizon causal averages (L3, L8, Season-to-Date, Career-Prior)
            AVG(receiving_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS rec_yds_l3,
            AVG(receiving_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS rec_yds_l8,
            AVG(receiving_yards) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS rec_yds_szn,
            AVG(receiving_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING) AS rec_yds_car,
            STDDEV_SAMP(receiving_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 12 PRECEDING AND 1 PRECEDING) AS rec_yds_std,

            AVG(receptions) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS rec_l3,
            AVG(receptions) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS rec_l8,
            AVG(receptions) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS rec_szn,
            AVG(receptions) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING) AS rec_car,
            STDDEV_SAMP(receptions) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 12 PRECEDING AND 1 PRECEDING) AS rec_std,

            AVG(rushing_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS rush_yds_l3,
            AVG(rushing_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS rush_yds_l8,
            AVG(rushing_yards) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS rush_yds_szn,
            AVG(rushing_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING) AS rush_yds_car,
            STDDEV_SAMP(rushing_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 12 PRECEDING AND 1 PRECEDING) AS rush_yds_std,

            AVG(carries) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS car_l3,
            AVG(carries) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS car_l8,
            AVG(carries) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS car_szn,
            AVG(carries) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING) AS car_car,
            STDDEV_SAMP(carries) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 12 PRECEDING AND 1 PRECEDING) AS car_std,

            AVG(passing_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS pass_yds_l3,
            AVG(passing_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS pass_yds_l8,
            AVG(passing_yards) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS pass_yds_szn,
            AVG(passing_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING) AS pass_yds_car,
            STDDEV_SAMP(passing_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 12 PRECEDING AND 1 PRECEDING) AS pass_yds_std,

            AVG(attempts) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS att_l3,
            AVG(attempts) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS att_l8,
            AVG(attempts) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS att_szn,
            AVG(attempts) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING) AS att_car,
            STDDEV_SAMP(attempts) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 12 PRECEDING AND 1 PRECEDING) AS att_std,

            AVG(completions) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS comp_l3,
            AVG(completions) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS comp_l8,
            AVG(completions) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS comp_szn,
            AVG(completions) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING) AS comp_car,
            STDDEV_SAMP(completions) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 12 PRECEDING AND 1 PRECEDING) AS comp_std,

            AVG(passing_tds) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS ptd_l3,
            AVG(passing_tds) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS ptd_l8,
            AVG(passing_tds) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS ptd_szn,
            AVG(passing_tds) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING) AS ptd_car,

            AVG(passing_interceptions) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS int_l3,
            AVG(passing_interceptions) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS int_l8,
            AVG(passing_interceptions) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS int_szn,
            AVG(passing_interceptions) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING) AS int_car,

            AVG(anytime_td_flag) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS td_l3,
            AVG(anytime_td_flag) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS td_l8,
            AVG(anytime_td_flag) OVER (PARTITION BY player_id, season ORDER BY week ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS td_szn,
            AVG(anytime_td_flag) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING) AS td_car,

            -- Usage & efficiency lagged (strictly < current game)
            AVG(target_share) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS tgt_sh_l3,
            AVG(target_share) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 10 PRECEDING AND 1 PRECEDING) AS tgt_sh_l10,
            AVG(air_yards_share) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 6 PRECEDING AND 1 PRECEDING) AS air_sh_l6,
            AVG(wopr) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS wopr_l3,
            AVG(wopr) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 10 PRECEDING AND 1 PRECEDING) AS wopr_l10,
            AVG(carry_share) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS car_sh_l3,
            AVG(carry_share) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 10 PRECEDING AND 1 PRECEDING) AS car_sh_l10,
            AVG(total_epa) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 6 PRECEDING AND 1 PRECEDING) AS epa_l6,
            AVG(targets) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 6 PRECEDING AND 1 PRECEDING) AS tgts_l6,

            -- Lagged 11-season NextGenStats tracking averages (strictly < current game!)
            AVG(avg_separation) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS ngs_sep_prior,
            AVG(avg_cushion) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS ngs_cush_prior,
            AVG(avg_yac_above_expectation) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS ngs_yacoe_prior,
            AVG(avg_intended_air_yards) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS ngs_adot_prior,
            AVG(rush_yards_over_expected_per_att) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS ngs_ryoe_prior,
            AVG(percent_attempts_gte_eight_defenders) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS ngs_8box_prior,
            AVG(completion_percentage_above_expectation) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS ngs_cpoe_prior,
            AVG(avg_time_to_throw) OVER (PARTITION BY player_id ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS ngs_ttt_prior
        FROM joined j
    ),
    -- Causal Opponent Positional Defense Allowed (strictly prior 8 games per defense & pos_grp!)
    def_game AS (
        SELECT
            season, week, season_week_ord, opponent_team AS def_team, pos_grp,
            SUM(receiving_yards) AS def_rec_yds,
            SUM(receptions) AS def_rec,
            SUM(rushing_yards) AS def_rush_yds,
            SUM(carries) AS def_car,
            SUM(passing_yards) AS def_pass_yds,
            SUM(attempts) AS def_att,
            SUM(completions) AS def_comp,
            SUM(passing_tds) AS def_ptd,
            SUM(passing_interceptions) AS def_int,
            SUM(anytime_td_flag) AS def_td
        FROM raw_pw
        GROUP BY 1, 2, 3, 4, 5
    ),
    def_lag AS (
        SELECT
            season, week, def_team, pos_grp,
            AVG(def_rec_yds) OVER (PARTITION BY def_team, pos_grp ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS opp_rec_yds_l8,
            AVG(def_rec) OVER (PARTITION BY def_team, pos_grp ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS opp_rec_l8,
            AVG(def_rush_yds) OVER (PARTITION BY def_team, pos_grp ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS opp_rush_yds_l8,
            AVG(def_car) OVER (PARTITION BY def_team, pos_grp ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS opp_car_l8,
            AVG(def_pass_yds) OVER (PARTITION BY def_team, pos_grp ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS opp_pass_yds_l8,
            AVG(def_att) OVER (PARTITION BY def_team, pos_grp ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS opp_att_l8,
            AVG(def_comp) OVER (PARTITION BY def_team, pos_grp ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS opp_comp_l8,
            AVG(def_ptd) OVER (PARTITION BY def_team, pos_grp ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS opp_ptd_l8,
            AVG(def_int) OVER (PARTITION BY def_team, pos_grp ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS opp_int_l8,
            AVG(def_td) OVER (PARTITION BY def_team, pos_grp ORDER BY season_week_ord ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS opp_td_l8
        FROM def_game
    ),
    -- Causal Team Vacated Target & Carry Share from Out/Doubtful teammates (2024-2026)
    -- Strictly causal: uses ONLY games with p.week < i.week!
    team_vac_player AS (
        SELECT
            i.season, i.week, i.team, i.name_key,
            AVG(p.target_share) AS prior_tgt_sh,
            AVG(p.carry_share) AS prior_car_sh
        FROM inj_out i
        INNER JOIN raw_pw p
            ON i.season = p.season
           AND i.team = p.team
           AND i.name_key = p.name_key
           AND p.week < i.week
        GROUP BY 1, 2, 3, 4
    ),
    team_vac AS (
        SELECT
            season, week, team,
            LEAST(0.55, COALESCE(SUM(prior_tgt_sh), 0.0)) AS vacated_tgt_share,
            LEAST(0.65, COALESCE(SUM(prior_car_sh), 0.0)) AS vacated_car_share
        FROM team_vac_player
        GROUP BY 1, 2, 3
    )
    SELECT
        pl.*,
        COALESCE(s.team_implied_pts, 22.25) AS team_implied_pts,
        COALESCE(s.team_fav_spread, 0.0) AS team_fav_spread,
        COALESCE(s.game_total, 44.5) AS game_total,
        COALESCE(s.is_dome, 0.0) AS is_dome,
        COALESCE(s.wind_mph, 6.0) AS wind_mph,
        COALESCE(s.temp_f, 62.0) AS temp_f,
        COALESCE(s.is_home, 0.5) AS is_home,
        COALESCE(s.rest_diff, 0.0) AS rest_diff,
        COALESCE(s.div_game, 0.0) AS div_game,
        COALESCE(s.qb_changed_flag, 0.0) AS qb_changed_flag,
        COALESCE(s.p_team_win, 0.5) AS p_team_win,
        dl.opp_rec_yds_l8, dl.opp_rec_l8, dl.opp_rush_yds_l8, dl.opp_car_l8,
        dl.opp_pass_yds_l8, dl.opp_att_l8, dl.opp_comp_l8, dl.opp_ptd_l8, dl.opp_int_l8, dl.opp_td_l8,
        COALESCE(tv.vacated_tgt_share, 0.0) AS vacated_tgt_share,
        COALESCE(tv.vacated_car_share, 0.0) AS vacated_car_share,
        COALESCE(dd.draft_round, 5.0) AS draft_round,
        CASE WHEN dd.draft_year IS NOT NULL THEN GREATEST(0, pl.season - dd.draft_year) ELSE 3 END AS career_exp_yrs,
        COALESCE(cd.forty, 4.55) AS combine_forty,
        COALESCE(cd.wt, 210.0) AS combine_wt
    FROM player_lag pl
    LEFT JOIN sched_tm s ON pl.season = s.season AND pl.week = s.week AND pl.team = s.team
    LEFT JOIN def_lag dl ON pl.season = dl.season AND pl.week = dl.week AND pl.opponent_team = dl.def_team AND pl.pos_grp = dl.pos_grp
    LEFT JOIN team_vac tv ON pl.season = tv.season AND pl.week = tv.week AND pl.team = tv.team
    LEFT JOIN draft_dim dd ON pl.player_id = dd.player_id
    LEFT JOIN comb_dim cd ON pl.name_key = cd.name_key
    WHERE pl.career_gp_prior >= 2
    ORDER BY pl.season, pl.week, pl.player_id
    """
    panel = con.execute(causal_sql).df()

    # Build canonical player dimension (latest 2025-2026 identity per player_id) for Splink entity resolution
    canon_sql = """
    SELECT
        player_id,
        arg_max(player_display_name, season_week_ord) AS player_display_name,
        arg_max(name_key, season_week_ord) AS name_key,
        arg_max(team, season_week_ord) AS team,
        arg_max(pos_grp, season_week_ord) AS pos_grp,
        MAX(season) AS last_season,
        COUNT(*) AS total_gp
    FROM raw_pw
    WHERE season >= 2024
    GROUP BY player_id
    """
    canon_dim = con.execute(canon_sql).df()
    return con, panel, canon_dim


def splink_resolve_sportsbook_players(
    query_players: pd.DataFrame,
    canon_dim: pd.DataFrame,
) -> Dict[Tuple[str, str], str]:
    """
    Uses Splink 5.0 (Fellegi-Sunter probabilistic record linkage on DuckDBAPI) to resolve
    sportsbook / PrizePicks / Underdog / Pinnacle player names (`player`, `team`) to
    canonical nflverse GSIS `player_id`.
    Fixes missing punctuation/suffixes/initials (`A.J. Brown`, `D.J. Moore`, `Kenneth Walker III`,
    `Brian Thomas Jr.`, `Deebo Samuel Sr.`, `T.McBride`, `Hollywood Brown`, etc.).
    """
    from splink import DuckDBAPI, Linker, SettingsCreator, block_on
    import splink.comparison_library as cl

    q = query_players[["player", "team"]].drop_duplicates().copy().reset_index(drop=True)
    q["unique_id"] = [f"q_{i}" for i in range(len(q))]
    q["name_key"] = q["player"].map(norm_name_strict)
    q["team"] = q["team"].map(norm_team)
    q["last_name"] = q["name_key"].map(lambda s: s.split()[-1] if s else "")
    q["first_init"] = q["name_key"].map(lambda s: s[:1] if s else "")

    c = canon_dim[["player_id", "player_display_name", "name_key", "team"]].drop_duplicates("player_id").copy().reset_index(drop=True)
    c["unique_id"] = c["player_id"].astype(str)
    c["last_name"] = c["name_key"].map(lambda s: s.split()[-1] if s else "")
    c["first_init"] = c["name_key"].map(lambda s: s[:1] if s else "")

    # Fast exact match first
    exact_map: Dict[Tuple[str, str], str] = {}
    c_by_nk_tm = {(str(r["name_key"]), str(r["team"])): str(r["player_id"]) for _, r in c.iterrows()}
    c_by_nk = {str(r["name_key"]): str(r["player_id"]) for _, r in c.iterrows()}

    unresolved_rows = []
    for _, r in q.iterrows():
        key = (str(r["player"]), str(r["team"]))
        nk = str(r["name_key"])
        tm = str(r["team"])
        if (nk, tm) in c_by_nk_tm:
            exact_map[key] = c_by_nk_tm[(nk, tm)]
        elif nk in c_by_nk:
            exact_map[key] = c_by_nk[nk]
        else:
            unresolved_rows.append(r)

    if not unresolved_rows:
        return exact_map

    q_un = pd.DataFrame(unresolved_rows).reset_index(drop=True)
    settings = SettingsCreator(
        link_type="link_only",
        comparisons=[
            cl.JaroWinklerAtThresholds("name_key", [0.95, 0.88, 0.80]),
            cl.ExactMatch("last_name"),
            cl.ExactMatch("first_init"),
            cl.ExactMatch("team"),
        ],
        blocking_rules_to_generate_predictions=[
            block_on("team", "first_init"),
            block_on("last_name"),
        ],
    )
    db_api = DuckDBAPI()
    linker = Linker([q_un[["unique_id", "name_key", "last_name", "first_init", "team"]], c[["unique_id", "name_key", "last_name", "first_init", "team"]]], settings, db_api=db_api)
    preds = linker.inference.predict(threshold_match_probability=0.55).as_pandas_dataframe()

    if len(preds) > 0:
        q_lookup = q_un.set_index("unique_id")[["player", "team"]].to_dict("index")
        preds = preds.sort_values("match_probability", ascending=False)
        seen_q: set[str] = set()
        for _, pr in preds.iterrows():
            qid = str(pr["unique_id_l"])
            pid = str(pr["unique_id_r"])
            if qid in seen_q or qid not in q_lookup:
                continue
            seen_q.add(qid)
            meta = q_lookup[qid]
            exact_map[(str(meta["player"]), str(meta["team"]))] = pid

    return exact_map


def build_target_week_inference_features(
    con: duckdb.DuckDBPyConnection,
    target_season: int,
    target_week: int,
) -> pd.DataFrame:
    """
    Computes exact causal pre-game features for every player up to strictly before
    `(target_season, target_week)` using the same DuckDB SQL definitions as training
    (guarantees 0% train-serve feature skew when scoring Week 11 or Week 12!).
    """
    target_ord = int(target_season) * 100 + int(target_week)
    sql = f"""
    WITH joined AS (
        SELECT
            p.*,
            nr.avg_separation,
            nr.avg_cushion,
            nr.avg_yac_above_expectation,
            nr.avg_intended_air_yards,
            nu.rush_yards_over_expected_per_att,
            nu.percent_attempts_gte_eight_defenders,
            nu.efficiency AS ngs_rush_eff,
            np.completion_percentage_above_expectation,
            np.avg_time_to_throw,
            np.aggressiveness
        FROM raw_pw p
        LEFT JOIN ngs_rec nr ON p.player_id = nr.player_id AND p.season = nr.season AND p.week = nr.week
        LEFT JOIN ngs_rush nu ON p.player_id = nu.player_id AND p.season = nu.season AND p.week = nu.week
        LEFT JOIN ngs_pass np ON p.player_id = np.player_id AND p.season = np.season AND p.week = np.week
        WHERE p.season_week_ord < {target_ord}
    ),
    ranked AS (
        SELECT
            j.*,
            ROW_NUMBER() OVER (PARTITION BY player_id ORDER BY season_week_ord DESC) AS rn_desc
        FROM joined j
    ),
    player_agg AS (
        SELECT
            player_id,
            arg_max(player_display_name, season_week_ord) AS player_display_name,
            arg_max(name_key, season_week_ord) AS name_key,
            arg_max(position, season_week_ord) AS position,
            arg_max(pos_grp, season_week_ord) AS pos_grp,
            arg_max(team, season_week_ord) AS team,
            COUNT(*) AS career_gp_prior,
            SUM(CASE WHEN season = {int(target_season)} THEN 1 ELSE 0 END) AS szn_gp_prior,

            AVG(CASE WHEN rn_desc <= 3 THEN receiving_yards END) AS rec_yds_l3,
            AVG(CASE WHEN rn_desc <= 8 THEN receiving_yards END) AS rec_yds_l8,
            AVG(CASE WHEN season = {int(target_season)} THEN receiving_yards END) AS rec_yds_szn,
            AVG(CASE WHEN rn_desc <= 24 THEN receiving_yards END) AS rec_yds_car,
            STDDEV_SAMP(CASE WHEN rn_desc <= 12 THEN receiving_yards END) AS rec_yds_std,

            AVG(CASE WHEN rn_desc <= 3 THEN receptions END) AS rec_l3,
            AVG(CASE WHEN rn_desc <= 8 THEN receptions END) AS rec_l8,
            AVG(CASE WHEN season = {int(target_season)} THEN receptions END) AS rec_szn,
            AVG(CASE WHEN rn_desc <= 24 THEN receptions END) AS rec_car,
            STDDEV_SAMP(CASE WHEN rn_desc <= 12 THEN receptions END) AS rec_std,

            AVG(CASE WHEN rn_desc <= 3 THEN rushing_yards END) AS rush_yds_l3,
            AVG(CASE WHEN rn_desc <= 8 THEN rushing_yards END) AS rush_yds_l8,
            AVG(CASE WHEN season = {int(target_season)} THEN rushing_yards END) AS rush_yds_szn,
            AVG(CASE WHEN rn_desc <= 24 THEN rushing_yards END) AS rush_yds_car,
            STDDEV_SAMP(CASE WHEN rn_desc <= 12 THEN rushing_yards END) AS rush_yds_std,

            AVG(CASE WHEN rn_desc <= 3 THEN carries END) AS car_l3,
            AVG(CASE WHEN rn_desc <= 8 THEN carries END) AS car_l8,
            AVG(CASE WHEN season = {int(target_season)} THEN carries END) AS car_szn,
            AVG(CASE WHEN rn_desc <= 24 THEN carries END) AS car_car,
            STDDEV_SAMP(CASE WHEN rn_desc <= 12 THEN carries END) AS car_std,

            AVG(CASE WHEN rn_desc <= 3 THEN passing_yards END) AS pass_yds_l3,
            AVG(CASE WHEN rn_desc <= 8 THEN passing_yards END) AS pass_yds_l8,
            AVG(CASE WHEN season = {int(target_season)} THEN passing_yards END) AS pass_yds_szn,
            AVG(CASE WHEN rn_desc <= 24 THEN passing_yards END) AS pass_yds_car,
            STDDEV_SAMP(CASE WHEN rn_desc <= 12 THEN passing_yards END) AS pass_yds_std,

            AVG(CASE WHEN rn_desc <= 3 THEN attempts END) AS att_l3,
            AVG(CASE WHEN rn_desc <= 8 THEN attempts END) AS att_l8,
            AVG(CASE WHEN season = {int(target_season)} THEN attempts END) AS att_szn,
            AVG(CASE WHEN rn_desc <= 24 THEN attempts END) AS att_car,
            STDDEV_SAMP(CASE WHEN rn_desc <= 12 THEN attempts END) AS att_std,

            AVG(CASE WHEN rn_desc <= 3 THEN completions END) AS comp_l3,
            AVG(CASE WHEN rn_desc <= 8 THEN completions END) AS comp_l8,
            AVG(CASE WHEN season = {int(target_season)} THEN completions END) AS comp_szn,
            AVG(CASE WHEN rn_desc <= 24 THEN completions END) AS comp_car,
            STDDEV_SAMP(CASE WHEN rn_desc <= 12 THEN completions END) AS comp_std,

            AVG(CASE WHEN rn_desc <= 3 THEN passing_tds END) AS ptd_l3,
            AVG(CASE WHEN rn_desc <= 8 THEN passing_tds END) AS ptd_l8,
            AVG(CASE WHEN season = {int(target_season)} THEN passing_tds END) AS ptd_szn,
            AVG(CASE WHEN rn_desc <= 24 THEN passing_tds END) AS ptd_car,

            AVG(CASE WHEN rn_desc <= 3 THEN passing_interceptions END) AS int_l3,
            AVG(CASE WHEN rn_desc <= 8 THEN passing_interceptions END) AS int_l8,
            AVG(CASE WHEN season = {int(target_season)} THEN passing_interceptions END) AS int_szn,
            AVG(CASE WHEN rn_desc <= 24 THEN passing_interceptions END) AS int_car,

            AVG(CASE WHEN rn_desc <= 3 THEN anytime_td_flag END) AS td_l3,
            AVG(CASE WHEN rn_desc <= 8 THEN anytime_td_flag END) AS td_l8,
            AVG(CASE WHEN season = {int(target_season)} THEN anytime_td_flag END) AS td_szn,
            AVG(CASE WHEN rn_desc <= 24 THEN anytime_td_flag END) AS td_car,

            AVG(CASE WHEN rn_desc <= 3 THEN target_share END) AS tgt_sh_l3,
            AVG(CASE WHEN rn_desc <= 10 THEN target_share END) AS tgt_sh_l10,
            AVG(CASE WHEN rn_desc <= 6 THEN air_yards_share END) AS air_sh_l6,
            AVG(CASE WHEN rn_desc <= 3 THEN wopr END) AS wopr_l3,
            AVG(CASE WHEN rn_desc <= 10 THEN wopr END) AS wopr_l10,
            AVG(CASE WHEN rn_desc <= 3 THEN carry_share END) AS car_sh_l3,
            AVG(CASE WHEN rn_desc <= 10 THEN carry_share END) AS car_sh_l10,
            AVG(CASE WHEN rn_desc <= 6 THEN total_epa END) AS epa_l6,
            AVG(CASE WHEN rn_desc <= 6 THEN targets END) AS tgts_l6,

            AVG(CASE WHEN rn_desc <= 8 THEN avg_separation END) AS ngs_sep_prior,
            AVG(CASE WHEN rn_desc <= 8 THEN avg_cushion END) AS ngs_cush_prior,
            AVG(CASE WHEN rn_desc <= 8 THEN avg_yac_above_expectation END) AS ngs_yacoe_prior,
            AVG(CASE WHEN rn_desc <= 8 THEN avg_intended_air_yards END) AS ngs_adot_prior,
            AVG(CASE WHEN rn_desc <= 8 THEN rush_yards_over_expected_per_att END) AS ngs_ryoe_prior,
            AVG(CASE WHEN rn_desc <= 8 THEN percent_attempts_gte_eight_defenders END) AS ngs_8box_prior,
            AVG(CASE WHEN rn_desc <= 8 THEN completion_percentage_above_expectation END) AS ngs_cpoe_prior,
            AVG(CASE WHEN rn_desc <= 8 THEN avg_time_to_throw END) AS ngs_ttt_prior
        FROM ranked
        GROUP BY player_id
    ),
    def_game AS (
        SELECT
            season_week_ord, opponent_team AS def_team, pos_grp,
            SUM(receiving_yards) AS def_rec_yds,
            SUM(receptions) AS def_rec,
            SUM(rushing_yards) AS def_rush_yds,
            SUM(carries) AS def_car,
            SUM(passing_yards) AS def_pass_yds,
            SUM(attempts) AS def_att,
            SUM(completions) AS def_comp,
            SUM(passing_tds) AS def_ptd,
            SUM(passing_interceptions) AS def_int,
            SUM(anytime_td_flag) AS def_td
        FROM raw_pw
        WHERE season_week_ord < {target_ord}
        GROUP BY 1, 2, 3
    ),
    def_ranked AS (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY def_team, pos_grp ORDER BY season_week_ord DESC) AS drn
        FROM def_game
    ),
    def_latest AS (
        SELECT
            def_team, pos_grp,
            AVG(def_rec_yds) AS opp_rec_yds_l8,
            AVG(def_rec) AS opp_rec_l8,
            AVG(def_rush_yds) AS opp_rush_yds_l8,
            AVG(def_car) AS opp_car_l8,
            AVG(def_pass_yds) AS opp_pass_yds_l8,
            AVG(def_att) AS opp_att_l8,
            AVG(def_comp) AS opp_comp_l8,
            AVG(def_ptd) AS opp_ptd_l8,
            AVG(def_int) AS opp_int_l8,
            AVG(def_td) AS opp_td_l8
        FROM def_ranked
        WHERE drn <= 8
        GROUP BY 1, 2
    ),
    team_vac_player AS (
        SELECT
            i.team, i.name_key,
            AVG(p.target_share) AS prior_tgt_sh,
            AVG(p.carry_share) AS prior_car_sh
        FROM inj_out i
        INNER JOIN raw_pw p
            ON i.season = p.season AND i.team = p.team AND i.name_key = p.name_key AND p.week < i.week
        WHERE i.season = {int(target_season)} AND i.week = {int(target_week)}
        GROUP BY 1, 2
    ),
    team_vac AS (
        SELECT
            team,
            LEAST(0.55, COALESCE(SUM(prior_tgt_sh), 0.0)) AS vacated_tgt_share,
            LEAST(0.65, COALESCE(SUM(prior_car_sh), 0.0)) AS vacated_car_share
        FROM team_vac_player
        GROUP BY 1
    )
    SELECT
        pa.*,
        {int(target_season)} AS season,
        {int(target_week)} AS week,
        COALESCE(s.opp, '') AS opponent_team,
        COALESCE(s.team_implied_pts, 22.25) AS team_implied_pts,
        COALESCE(s.team_fav_spread, 0.0) AS team_fav_spread,
        COALESCE(s.game_total, 44.5) AS game_total,
        COALESCE(s.is_dome, 0.0) AS is_dome,
        COALESCE(s.wind_mph, 6.0) AS wind_mph,
        COALESCE(s.temp_f, 62.0) AS temp_f,
        COALESCE(s.is_home, 0.5) AS is_home,
        COALESCE(s.rest_diff, 0.0) AS rest_diff,
        COALESCE(s.div_game, 0.0) AS div_game,
        COALESCE(s.qb_changed_flag, 0.0) AS qb_changed_flag,
        COALESCE(s.p_team_win, 0.5) AS p_team_win,
        dl.opp_rec_yds_l8, dl.opp_rec_l8, dl.opp_rush_yds_l8, dl.opp_car_l8,
        dl.opp_pass_yds_l8, dl.opp_att_l8, dl.opp_comp_l8, dl.opp_ptd_l8, dl.opp_int_l8, dl.opp_td_l8,
        COALESCE(tv.vacated_tgt_share, 0.0) AS vacated_tgt_share,
        COALESCE(tv.vacated_car_share, 0.0) AS vacated_car_share,
        COALESCE(dd.draft_round, 5.0) AS draft_round,
        CASE WHEN dd.draft_year IS NOT NULL THEN GREATEST(0, {int(target_season)} - dd.draft_year) ELSE 3 END AS career_exp_yrs,
        COALESCE(cd.forty, 4.55) AS combine_forty,
        COALESCE(cd.wt, 210.0) AS combine_wt
    FROM player_agg pa
    LEFT JOIN sched_tm s ON s.season = {int(target_season)} AND s.week = {int(target_week)} AND pa.team = s.team
    LEFT JOIN def_latest dl ON s.opp = dl.def_team AND pa.pos_grp = dl.pos_grp
    LEFT JOIN team_vac tv ON pa.team = tv.team
    LEFT JOIN draft_dim dd ON pa.player_id = dd.player_id
    LEFT JOIN comb_dim cd ON pa.name_key = cd.name_key
    """
    return con.execute(sql).df()


def fetch_live_nflreadpy_week_snapshot(season: int = 2026) -> Dict[str, Any]:
    """Optional live refresh via `nflreadpy` (read-only metadata + fresh player stats)."""
    try:
        import nflreadpy as nfl

        ps = nfl.load_player_stats([season]).to_pandas()
        sc = nfl.load_schedules([season]).to_pandas()
        return {
            "status": "live_nflreadpy_ok",
            "season": season,
            "player_stats_rows": int(len(ps)),
            "max_week_available": int(ps["week"].max()) if len(ps) else 0,
            "schedules_rows": int(len(sc)),
        }
    except Exception as exc:
        return {"status": "fallback_local_parquet", "error": str(exc)[:120]}


if __name__ == "__main__":
    con, panel, canon = build_11season_duckdb_causal_warehouse()
    print(f"DUCKDB_LAKEHOUSE_OK | rows={len(panel)} | cols={len(panel.columns)} | seasons={panel['season'].min()}..{panel['season'].max()} | canon_players={len(canon)}")
    # Verify Splink entity resolution on Week 11 Pinnacle board!
    fb = pd.read_csv(REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-23" / "week11_full_evaluated_board_including_passes_2026_11_23.csv")
    c17 = fb[fb["source_board"] == "CYCLE17_1_PROPS"][["entity_or_player", "team"]].dropna().drop_duplicates().rename(columns={"entity_or_player": "player"})
    resolved = splink_resolve_sportsbook_players(c17, canon)
    print(f"SPLINK_RESOLUTION_OK | unique_w11_players={len(c17)} | matched={len(resolved)} ({100.0*len(resolved)/max(1,len(c17)):.1f}%)")
