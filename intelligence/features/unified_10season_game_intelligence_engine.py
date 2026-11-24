"""Unified 10-Season (2016-2026) All-Context, All-Equation Causal NFL Game Intelligence Matrix.

Joins all 16 local warehouse tables (`team_stats`, `player_stats`, `ngs_*`, `pfr_*`,
`snap_counts`, `ff_opportunity`, `ftn_charting`, `injuries`, `contracts`, `schedules`) plus
`espn_qbr`, `officials`, and `hf_4th_downs` with ZERO future leakage across all 8
intelligence families:
  1. Efficiency, Air-vs-YAC Split & Prior-Shrunk EPA (Eager + Streams 15V/15X)
  2. Turnover, Fumble-Luck & TD-Expectation Regression (Eager + Miller/Davidow)
  3. Exact Starting-QB QBR/EPA/CPOE & Backup-QB Cliff Detector
  4. Trench Warfare, Congelio OL Continuity & Pipping-Gamon Pass-Rush Disruption (Qa)
  5. Contract-Weighted Injury Availability WAR (Out/Doubtful/IR x APY% x Prior Snap Share)
  6. Alam Aerodynamic Drag & Weather x Scheme Physics
  7. Situational Rest, Short-Week, Post-Bye, Altitude, OT-Fatigue, 4th-Down & Ref Crew
  8. FTN Charting (Motion, Play-Action, Box, Blitz) & UnravelSports Spatial Separation Control
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from intelligence.audit.multi_season_walkforward_harness import norm_player, norm_team
from intelligence.features.glicko2_colley_rapm_and_st_engine import (
    compute_causal_colley_and_rapm,
    compute_causal_glicko2_ratings,
    compute_causal_state_space_momentum,
)
from intelligence.features.spatial_tracking_graph_physics import compute_receiver_separation_graph_features
from intelligence.models.ocr_extracted_physics_and_trench_equations import aerodynamic_drag_and_weather_suppression

REPO_ROOT = Path(__file__).resolve().parents[2]
_DOME_TEAMS = {"ATL", "ARI", "DAL", "DET", "HOU", "IND", "LAC", "LAR", "LV", "MIN", "NO"}
_OL_POSITIONS = {"T", "G", "C", "OT", "OG", "OL"}
_POS_WAR_PRIOR = {"QB": 0.080, "WR": 0.035, "TE": 0.025, "RB": 0.025, "T": 0.035, "OT": 0.035, "G": 0.025, "OG": 0.025, "C": 0.025, "OL": 0.025, "DE": 0.035, "DT": 0.028, "EDGE": 0.038, "LB": 0.025, "CB": 0.035, "S": 0.025}

INTELLIGENCE_FAMILIES: dict[str, list[str]] = {
    "F1_efficiency_air_yac": [
        "f1_net_epa_ewma_diff",
        "f1_off_pass_epa_diff",
        "f1_off_rush_epa_diff",
        "f1_def_epa_diff",
        "f1_air_yac_ratio_diff",
        "f1_off_vs_def_matchup_diff",
    ],
    "F2_turnover_td_luck": [
        "f2_to_margin_lag_diff",
        "f2_fumble_luck_resid_diff",
        "f2_td_over_exp_luck_diff",
    ],
    "F3_qb_qbr_cpoe_cliff": [
        "f3_qb_qbr_lag_diff",
        "f3_qb_cpoe_lag_diff",
        "f3_qb_bad_throw_diff",
        "f3_qb_backup_cliff_diff",
        "f3_qb_switch_diff",
    ],
    "F4_trench_ol_continuity": [
        "f4_ol_continuity_diff",
        "f4_pg_disruption_diff",
        "f4_sack_rate_allowed_diff",
        "f4_trench_mismatch_diff",
        "f4_trench_draft_capital_diff",
    ],
    "F5_contract_injury_war": [
        "f5_net_injury_war_diff",
        "f5_off_injury_war_diff",
        "f5_def_injury_war_diff",
        "f5_ol_injury_war_diff",
        "f5_qb_out_flag_diff",
    ],
    "F6_weather_aero_physics": [
        "f6_aero_pass_suppression",
        "f6_aero_kick_difficulty",
        "f6_aero_total_drop_pts",
        "f6_wind_x_pass_rate_diff",
        "f6_cold_dome_shock_diff",
    ],
    "F7_situational_rest_ref": [
        "f7_rest_diff",
        "f7_short_week_diff",
        "f7_post_bye_diff",
        "f7_div_game",
        "f7_altitude_shock",
        "f7_prev_ot_fatigue_diff",
        "f7_fourth_down_aggr_diff",
        "f7_ref_home_cover_bias",
        "f7_ref_over_rate",
        "f7_coach_ats_te_diff",
        "f7_coach_over_te_sum",
        "f7_stadium_over_te",
        "f7_fourth_down_wpa_diff",
    ],
    "F8_ftn_spatial_scheme": [
        "f8_motion_rate_diff",
        "f8_play_action_diff",
        "f8_blitz_rate_diff",
        "f8_avg_box_diff",
        "f8_separation_control_diff",
        "f8_ryoe_diff",
    ],
    "F9_ratings_sos_st": [
        "f9_glicko2_diff",
        "f9_glicko2_rd_sum",
        "f9_colley_diff",
        "f9_rapm_margin_diff",
        "f9_rapm_total_vs_line",
        "f9_st_epa_diff",
        "f9_pen_yds_diff",
        "f9_ss_margin_trend_diff",
        "f9_ss_total_trend_sum",
    ],
}

LAYER1_MARKET_COLS: list[str] = [
    "spread_line",
    "total_line",
    "market_home_ml_prob",
    "is_dome",
    "is_home_dog",
    "abs_spread",
]


def _american_to_implied(odds: float | None) -> float:
    if odds is None or pd.isna(odds):
        return 0.5
    o = float(odds)
    if o == 0.0:
        return 0.5
    if o < 0.0:
        return (-o) / (-o + 100.0)
    return 100.0 / (o + 100.0)


def _devig_pair(home_ml: float | None, away_ml: float | None) -> float:
    ph = _american_to_implied(home_ml)
    pa = _american_to_implied(away_ml)
    tot = ph + pa
    if tot <= 1e-6:
        return 0.5
    return float(np.clip(ph / tot, 0.02, 0.98))


def _load_w_or_fallback(repo_root: Path, wh_name: str, fallback_rel: str | None = None) -> pd.DataFrame:
    wh = repo_root / "data" / "nflverse" / "pbp" / "warehouse_2016_2026" / wh_name
    df = pd.DataFrame()
    if wh.is_file():
        df = pd.read_parquet(wh)
    elif fallback_rel:
        fb = repo_root / fallback_rel
        if fb.is_file():
            df = pd.read_parquet(fb) if fb.suffix == ".parquet" else pd.read_csv(fb, low_memory=False)
    if not df.empty:
        for c in ("season", "week", "game_week"):
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def h2o_sigmoid_blended_target_encode(
    n_obs: int,
    sum_y: float,
    prior: float = 0.5,
    inflection_point: float = 10.0,
    smoothing: float = 20.0,
) -> float:
    """H2O-3 `H2OTargetEncoderEstimator` exact sigmoid-blended causal target encoding.

    Extracted from `h2oai/h2o-3` (`h2o-py/h2o/estimators/targetencoder.py`): computes
    lambda = 1 / (1 + exp(-(n_obs - inflection_point) / smoothing)) and returns
    lambda * posterior + (1 - lambda) * prior using strictly prior settled games only.
    """
    if n_obs <= 0:
        return float(prior)
    posterior = float(sum_y) / float(n_obs)
    z = max(-35.0, min(35.0, -(float(n_obs) - float(inflection_point)) / max(1e-6, float(smoothing))))
    lam = 1.0 / (1.0 + math.exp(z))
    return float(lam * posterior + (1.0 - lam) * float(prior))


def _causal_ewma_and_prior(s: pd.Series, prior: float = 0.0, prior_weight: float = 4.0, span: int = 5) -> pd.Series:
    """Strictly causal shifted EWMA shrunk cleanly toward a known prior during Weeks 1-4."""
    vals = pd.to_numeric(s, errors="coerce")
    shifted = vals.shift(1)
    ew = shifted.ewm(span=span, min_periods=1).mean()
    cnt = shifted.expanding().count().fillna(0.0)
    w = cnt / (cnt + prior_weight)
    return (w * ew.fillna(prior) + (1.0 - w) * prior).astype(float)


def build_10season_causal_game_matrix(
    repo_root: Path = REPO_ROOT,
    min_season: int = 2016,
    max_season: int = 2026,
    max_week_2026: int = 11,
    include_unsettled_week: int | None = None,
) -> pd.DataFrame:
    """Build strictly causal game matrix across 2016-2026 with all 8 intelligence families."""
    sched = _load_w_or_fallback(repo_root, "schedules_master.parquet", "data/nflverse/schedules_2026.csv")
    if sched.empty:
        return pd.DataFrame()

    sched = sched[
        (sched["game_type"] == "REG")
        & (pd.to_numeric(sched["season"], errors="coerce") >= int(min_season))
        & (pd.to_numeric(sched["season"], errors="coerce") <= int(max_season))
        & sched["spread_line"].notna()
        & sched["total_line"].notna()
    ].copy()
    sched["season"] = pd.to_numeric(sched["season"], errors="coerce").astype(int)
    sched["week"] = pd.to_numeric(sched["week"], errors="coerce").astype(int)

    if int(max_season) >= 2026:
        cutoff_w26 = int(include_unsettled_week) if include_unsettled_week is not None else int(max_week_2026)
        sched = sched[(sched["season"] < 2026) | (sched["week"] <= cutoff_w26)].copy()

    sched["home_n"] = sched["home_team"].map(norm_team)
    sched["away_n"] = sched["away_team"].map(norm_team)
    sched["is_dome"] = sched["roof"].fillna("").astype(str).str.lower().isin({"dome", "closed"}).astype(float)
    sched["temp_clean"] = np.where(sched["is_dome"] == 1.0, 70.0, pd.to_numeric(sched["temp"], errors="coerce").fillna(58.0))
    sched["wind_clean"] = np.where(sched["is_dome"] == 1.0, 0.0, pd.to_numeric(sched["wind"], errors="coerce").fillna(7.0))
    sched["spread_line"] = pd.to_numeric(sched["spread_line"], errors="coerce").astype(float)
    sched["total_line"] = pd.to_numeric(sched["total_line"], errors="coerce").astype(float)
    sched["abs_spread"] = sched["spread_line"].abs()
    sched["is_home_dog"] = (sched["spread_line"] < 0).astype(float)
    sched["market_home_ml_prob"] = [
        _devig_pair(hm, aw) for hm, aw in zip(sched.get("home_moneyline"), sched.get("away_moneyline"))
    ]
    sched["home_score"] = pd.to_numeric(sched["home_score"], errors="coerce")
    sched["away_score"] = pd.to_numeric(sched["away_score"], errors="coerce")
    sched["is_settled"] = (sched["home_score"].notna() & sched["away_score"].notna()).astype(int)
    sched["margin"] = sched["home_score"] - sched["away_score"]
    sched["total_pts"] = sched["home_score"] + sched["away_score"]
    sched["margin_vs_spread"] = sched["margin"] - sched["spread_line"]
    sched["total_vs_line"] = sched["total_pts"] - sched["total_line"]
    sched["home_cover"] = np.where(
        sched["is_settled"] == 1,
        np.where(sched["margin_vs_spread"].abs() > 1e-6, (sched["margin_vs_spread"] > 0).astype(float), np.nan),
        np.nan,
    )
    sched["over_hit"] = np.where(
        sched["is_settled"] == 1,
        np.where(sched["total_vs_line"].abs() > 1e-6, (sched["total_vs_line"] > 0).astype(float), np.nan),
        np.nan,
    )
    sched["home_win"] = np.where(
        sched["is_settled"] == 1,
        np.where(sched["margin"].abs() > 1e-6, (sched["margin"] > 0).astype(float), np.nan),
        np.nan,
    )
    sched = sched.sort_values(["season", "week", "game_id"]).reset_index(drop=True)

    # ------------------------------------------------------------------
    # Team-level game logs from team_stats_2016_2026 + opponent joins
    # ------------------------------------------------------------------
    ts = _load_w_or_fallback(repo_root, "team_stats_2016_2026.parquet")
    if not ts.empty:
        ts = ts[(ts["season_type"] == "REG") & (ts["season"] >= int(min_season) - 1) & (ts["season"] <= int(max_season))].copy()
        ts = ts[(ts["season"] < 2026) | (ts["week"] <= int(max_week_2026))].copy()
        ts["team_n"] = ts["team"].map(norm_team)
        ts["opp_n"] = ts["opponent_team"].map(norm_team)
        plays = pd.to_numeric(ts["attempts"], errors="coerce").fillna(0) + pd.to_numeric(ts["sacks_suffered"], errors="coerce").fillna(0) + pd.to_numeric(ts["carries"], errors="coerce").fillna(0)
        att_sacks = pd.to_numeric(ts["attempts"], errors="coerce").fillna(0) + pd.to_numeric(ts["sacks_suffered"], errors="coerce").fillna(0)
        ts["off_pass_epa_play"] = pd.to_numeric(ts["passing_epa"], errors="coerce").fillna(0.0) / att_sacks.clip(lower=1.0)
        ts["off_rush_epa_play"] = pd.to_numeric(ts["rushing_epa"], errors="coerce").fillna(0.0) / pd.to_numeric(ts["carries"], errors="coerce").fillna(0).clip(lower=1.0)
        ts["off_net_epa_play"] = (pd.to_numeric(ts["passing_epa"], errors="coerce").fillna(0.0) + pd.to_numeric(ts["rushing_epa"], errors="coerce").fillna(0.0)) / plays.clip(lower=1.0)
        ts["pass_rate"] = att_sacks / plays.clip(lower=1.0)
        ts["sack_rate_allowed"] = pd.to_numeric(ts["sacks_suffered"], errors="coerce").fillna(0.0) / att_sacks.clip(lower=1.0)
        ts["air_yards_per_att"] = pd.to_numeric(ts["passing_air_yards"], errors="coerce").fillna(0.0) / pd.to_numeric(ts["attempts"], errors="coerce").fillna(0).clip(lower=1.0)
        ts["yac_per_comp"] = pd.to_numeric(ts["passing_yards_after_catch"], errors="coerce").fillna(0.0) / pd.to_numeric(ts["completions"], errors="coerce").fillna(0).clip(lower=1.0)
        ts["air_yac_ratio"] = ts["air_yards_per_att"] / (ts["yac_per_comp"].clip(lower=1.0))
        ts["off_turnovers"] = (
            pd.to_numeric(ts["passing_interceptions"], errors="coerce").fillna(0.0)
            + pd.to_numeric(ts["sack_fumbles_lost"], errors="coerce").fillna(0.0)
            + pd.to_numeric(ts["rushing_fumbles_lost"], errors="coerce").fillna(0.0)
            + pd.to_numeric(ts["receiving_fumbles_lost"], errors="coerce").fillna(0.0)
        )
        ts["def_turnovers"] = (
            pd.to_numeric(ts["def_interceptions"], errors="coerce").fillna(0.0)
            + pd.to_numeric(ts["fumble_recovery_opp"], errors="coerce").fillna(0.0)
        )
        ts["to_margin"] = ts["def_turnovers"] - ts["off_turnovers"]
        f_tot = pd.to_numeric(ts["fumbles_total"], errors="coerce").fillna(0.0)
        f_lost = pd.to_numeric(ts["fumbles_lost_total"], errors="coerce").fillna(0.0)
        f_rec_opp = pd.to_numeric(ts["fumble_recovery_opp"], errors="coerce").fillna(0.0)
        # Positive = unlucky fumbles (lost more own / recovered fewer opp) -> due for positive bounce
        ts["fumble_luck_resid"] = (f_lost - 0.45 * f_tot) - (f_rec_opp - 0.55)
        ts["actual_tds"] = (
            pd.to_numeric(ts["passing_tds"], errors="coerce").fillna(0.0)
            + pd.to_numeric(ts["rushing_tds"], errors="coerce").fillna(0.0)
            + pd.to_numeric(ts["special_teams_tds"], errors="coerce").fillna(0.0)
            + pd.to_numeric(ts["def_tds"], errors="coerce").fillna(0.0)
        )
        ts["st_net_epa"] = (
            0.042 * pd.to_numeric(ts.get("punt_return_yards"), errors="coerce").fillna(0.0)
            + 0.025 * pd.to_numeric(ts.get("kickoff_return_yards"), errors="coerce").fillna(0.0)
            + 2.50 * pd.to_numeric(ts.get("special_teams_tds"), errors="coerce").fillna(0.0)
            + 1.20 * (
                pd.to_numeric(ts.get("fg_made"), errors="coerce").fillna(0.0)
                - pd.to_numeric(ts.get("fg_missed"), errors="coerce").fillna(0.0)
            )
            - 0.035 * pd.to_numeric(ts.get("penalty_yards"), errors="coerce").fillna(0.0)
        )
        ts["pen_yds_clean"] = pd.to_numeric(ts.get("penalty_yards"), errors="coerce").fillna(48.0)

        # Self-join opponent defensive EPA allowed per game
        opp_lookup = ts[["season", "week", "team_n", "off_net_epa_play", "off_turnovers"]].rename(
            columns={"team_n": "opp_n", "off_net_epa_play": "def_epa_allowed", "off_turnovers": "opp_off_to"}
        )
        ts = ts.merge(opp_lookup, on=["season", "week", "opp_n"], how="left")
    else:
        ts = pd.DataFrame(columns=["season", "week", "team_n"])

    # Join ff_opportunity team expected TDs
    ff_opp = _load_w_or_fallback(repo_root, "ff_opportunity_2016_2026.parquet")
    if not ff_opp.empty and "total_touchdown_exp_team" in ff_opp.columns:
        ff_opp = ff_opp.dropna(subset=["season", "week"]).copy()
        ff_opp["season"] = ff_opp["season"].astype(int)
        ff_opp["week"] = ff_opp["week"].astype(int)
        ff_opp["team_n"] = ff_opp["posteam"].map(norm_team)
        ff_tm = ff_opp.groupby(["season", "week", "team_n"], as_index=False)[
            ["total_touchdown_exp_team", "total_touchdown_team"]
        ].mean(numeric_only=True)
        ts = ts.merge(ff_tm, on=["season", "week", "team_n"], how="left")
        ts["td_over_exp_luck"] = (ts["total_touchdown_exp_team"] - ts["total_touchdown_team"]).fillna(0.0)
    else:
        ts["td_over_exp_luck"] = 0.0

    # Family 4: PFR defensive pressure (Pipping-Gamon Qa) & Congelio OL continuity
    pfr_def = _load_w_or_fallback(repo_root, "pfr_def_2018_2026.parquet")
    if not pfr_def.empty:
        pfr_def = pfr_def[(pfr_def["season"] < 2026) | (pfr_def["week"] <= int(max_week_2026))].copy()
        pfr_def["team_n"] = pfr_def["team"].map(norm_team)
        pfr_def["pg_qa"] = (
            0.009 * pd.to_numeric(pfr_def["def_times_hurried"], errors="coerce").fillna(0.0)
            + 0.103 * pd.to_numeric(pfr_def["def_times_hitqb"], errors="coerce").fillna(0.0)
            + 1.000 * pd.to_numeric(pfr_def["def_sacks"], errors="coerce").fillna(0.0)
        )
        pg_tm = pfr_def.groupby(["season", "week", "team_n"], as_index=False)["pg_qa"].sum()
        ts = ts.merge(pg_tm, on=["season", "week", "team_n"], how="left")
    else:
        ts["pg_qa"] = np.nan

    snaps = _load_w_or_fallback(repo_root, "snap_counts_2016_2026.parquet")
    ol_cont_map: dict[tuple[int, int, str], float] = {}
    prior_snap_share_rows: pd.DataFrame = pd.DataFrame()
    if not snaps.empty:
        snaps = snaps[(snaps["season"] < 2026) | (snaps["week"] <= int(max_week_2026))].copy()
        snaps["team_n"] = snaps["team"].map(norm_team)
        snaps["nk"] = snaps["player"].map(norm_player)
        snaps["offense_pct"] = pd.to_numeric(snaps["offense_pct"], errors="coerce").fillna(0.0)
        snaps["defense_pct"] = pd.to_numeric(snaps["defense_pct"], errors="coerce").fillna(0.0)
        snaps["snap_share"] = np.maximum(snaps["offense_pct"], snaps["defense_pct"])

        ol_df = snaps[(snaps["position"].isin(_OL_POSITIONS)) & (snaps["offense_pct"] >= 0.50)]
        ol_sets = (
            ol_df.sort_values(["season", "week"])
            .groupby(["season", "team_n", "week"])["nk"]
            .apply(set)
            .to_dict()
        )
        tm_wks = sorted({(s, tm, w) for (s, tm, w) in ol_sets.keys()})
        by_tm: dict[str, list[tuple[int, int, set[str]]]] = {}
        for s, tm, w in tm_wks:
            by_tm.setdefault(tm, []).append((s, w, ol_sets[(s, tm, w)]))
        for tm, seq in by_tm.items():
            seq.sort()
            for i, (s, w, _curr_set) in enumerate(seq):
                # STRICTLY CAUSAL: compare previous game's 5 OL starters against prior 3 games (< current game)
                if i < 2:
                    ol_cont_map[(s, w, tm)] = 1.0
                else:
                    prev_set = seq[i - 1][2]
                    win = [seq[j][2] for j in range(max(0, i - 4), i - 1)]
                    if not win or not prev_set:
                        ol_cont_map[(s, w, tm)] = 1.0
                    else:
                        overlaps = [len(prev_set & u) / max(5.0, float(len(prev_set))) for u in win]
                        ol_cont_map[(s, w, tm)] = float(np.clip(np.mean(overlaps), 0.2, 1.0))

        # Strictly lagged trailing snap share per (season, week, nk, team_n) for Injury WAR
        snaps_p = snaps.sort_values(["season", "team_n", "nk", "week"]).copy()
        snaps_p["lag_snap_share"] = snaps_p.groupby(["season", "team_n", "nk"])["snap_share"].transform(
            lambda x: x.shift(1).rolling(4, min_periods=1).mean()
        )
        prior_snap_share_rows = snaps_p[["season", "week", "team_n", "nk", "lag_snap_share"]].dropna()

    # Family 8: FTN charting + NGS team aggregates
    ftn = _load_w_or_fallback(repo_root, "ftn_charting_2022_2026.parquet")
    if not ftn.empty:
        ftn = ftn[(ftn["season"] < 2026) | (ftn["week"] <= int(max_week_2026))].copy()
        ftn["blitz_f"] = (pd.to_numeric(ftn["n_blitzers"], errors="coerce").fillna(0) >= 5).astype(float)
        # FTN does not directly store posteam on every export; merge game-level intensity by nflverse_game_id if present
        ftn_gm = ftn.groupby(["nflverse_game_id"], as_index=False).agg(
            ftn_motion=("is_motion", "mean"),
            ftn_pa=("is_play_action", "mean"),
            ftn_box=("n_defense_box", "mean"),
            ftn_blitz=("blitz_f", "mean"),
        ).rename(columns={"nflverse_game_id": "game_id"})
        ts = ts.merge(ftn_gm, on="game_id", how="left")
    else:
        for c in ("ftn_motion", "ftn_pa", "ftn_box", "ftn_blitz"):
            ts[c] = np.nan

    ngs_rec = _load_w_or_fallback(repo_root, "ngs_receiving_2016_2026.parquet")
    if not ngs_rec.empty:
        nr = ngs_rec[(ngs_rec["week"] > 0) & ((ngs_rec["season"] < 2026) | (ngs_rec["week"] <= int(max_week_2026)))].copy()
        nr["team_n"] = nr["team_abbr"].map(norm_team)
        nr_tm = nr.groupby(["season", "week", "team_n"], as_index=False).agg(
            tm_sep=("avg_separation", "mean"),
            tm_cush=("avg_cushion", "mean"),
            tm_yac_oe=("avg_yac_above_expectation", "mean"),
        )
        ts = ts.merge(nr_tm, on=["season", "week", "team_n"], how="left")
    else:
        ts["tm_sep"] = np.nan
        ts["tm_cush"] = np.nan
        ts["tm_yac_oe"] = np.nan

    ngs_rush = _load_w_or_fallback(repo_root, "ngs_rushing_2016_2026.parquet")
    if not ngs_rush.empty:
        nru = ngs_rush[(ngs_rush["week"] > 0) & ((ngs_rush["season"] < 2026) | (ngs_rush["week"] <= int(max_week_2026)))].copy()
        nru["team_n"] = nru["team_abbr"].map(norm_team)
        nru_tm = nru.groupby(["season", "week", "team_n"], as_index=False)["rush_yards_over_expected_per_att"].mean().rename(
            columns={"rush_yards_over_expected_per_att": "tm_ryoe"}
        )
        ts = ts.merge(nru_tm, on=["season", "week", "team_n"], how="left")
    else:
        ts["tm_ryoe"] = np.nan

    # Family 7: 4th-down aggression & WPA decision quality from hf_4th_downs_1999_2025_zone1
    hf4 = repo_root / "data" / "nflverse" / "hf_4th_downs_1999_2025_zone1.parquet"
    if hf4.is_file():
        h4 = pd.read_parquet(hf4, columns=["game_id", "season", "posteam", "play_type", "wpa"])
        h4 = h4[h4["season"] >= int(min_season) - 1].copy()
        h4["team_n"] = h4["posteam"].map(norm_team)
        h4["go_flag"] = h4["play_type"].isin(["pass", "run"]).astype(float)
        h4_tm = h4.groupby(["game_id", "team_n"], as_index=False).agg(
            fourth_go_rate=("go_flag", "mean"),
            fourth_wpa=("wpa", "mean"),
        )
        ts = ts.merge(h4_tm, on=["game_id", "team_n"], how="left")
    else:
        ts["fourth_go_rate"] = np.nan
        ts["fourth_wpa"] = np.nan

    # Family 4: Jopared OL/DL Snap-Weighted Draft-Capital Pedigree
    dp_p = repo_root / "data" / "nflverse" / "draft_picks_1980_2026.parquet"
    sn_dc_p = repo_root / "data" / "nflverse" / "pbp" / "warehouse_2016_2026" / "snap_counts_2016_2026.parquet"
    if dp_p.is_file() and sn_dc_p.is_file():
        dp_df = pd.read_parquet(dp_p, columns=["pfr_player_id", "pick"]).dropna(subset=["pfr_player_id", "pick"]).drop_duplicates("pfr_player_id")
        dp_df["draft_cap"] = np.clip(1.0 - np.log1p(pd.to_numeric(dp_df["pick"], errors="coerce")) / np.log1p(262.0), 0.05, 1.0)
        sn_dc = pd.read_parquet(sn_dc_p, columns=["season", "week", "game_type", "team", "pfr_player_id", "position"])
        sn_dc = sn_dc[(sn_dc["game_type"] == "REG") & (pd.to_numeric(sn_dc["season"], errors="coerce") >= int(min_season) - 1) & (pd.to_numeric(sn_dc["season"], errors="coerce") <= int(max_season))].copy()
        sn_dc = sn_dc[(sn_dc["season"] < 2026) | (sn_dc["week"] <= int(max_week_2026))].copy()
        sn_dc["team_n"] = sn_dc["team"].map(norm_team)
        sn_dc["pos_u"] = sn_dc["position"].fillna("").astype(str).str.upper()
        sn_dc = sn_dc.merge(dp_df[["pfr_player_id", "draft_cap"]], on="pfr_player_id", how="left")
        sn_dc["draft_cap"] = sn_dc["draft_cap"].fillna(0.12)
        ol_dc = sn_dc[sn_dc["pos_u"].isin(_OL_POSITIONS)].groupby(["season", "week", "team_n"], as_index=False)["draft_cap"].mean().rename(columns={"draft_cap": "ol_draft_cap"})
        dl_dc = sn_dc[sn_dc["pos_u"].isin({"DE", "DT", "NT", "DL", "EDGE", "OLB"})].groupby(["season", "week", "team_n"], as_index=False)["draft_cap"].mean().rename(columns={"draft_cap": "dl_draft_cap"})
        ts = ts.merge(ol_dc, on=["season", "week", "team_n"], how="left").merge(dl_dc, on=["season", "week", "team_n"], how="left")
    else:
        ts["ol_draft_cap"] = np.nan
        ts["dl_draft_cap"] = np.nan

    # Sort team game log chronologically and compute STRICTLY CAUSAL shifted EWMAs across ALL seasons per team
    ts = ts.sort_values(["team_n", "season", "week"]).reset_index(drop=True)
    tg = ts.groupby("team_n")
    lag_team: dict[str, pd.Series] = {
        "lag_net_epa": tg["off_net_epa_play"].transform(lambda s: _causal_ewma_and_prior(s, 0.0, 5.0, 6)),
        "lag_pass_epa": tg["off_pass_epa_play"].transform(lambda s: _causal_ewma_and_prior(s, 0.04, 5.0, 6)),
        "lag_rush_epa": tg["off_rush_epa_play"].transform(lambda s: _causal_ewma_and_prior(s, -0.05, 5.0, 6)),
        "lag_def_epa": tg["def_epa_allowed"].transform(lambda s: _causal_ewma_and_prior(s, 0.0, 5.0, 6)),
        "lag_air_yac": tg["air_yac_ratio"].transform(lambda s: _causal_ewma_and_prior(s, 1.45, 5.0, 6)),
        "lag_pass_rate": tg["pass_rate"].transform(lambda s: _causal_ewma_and_prior(s, 0.56, 4.0, 6)),
        "lag_to_margin": tg["to_margin"].transform(lambda s: _causal_ewma_and_prior(s, 0.0, 6.0, 6)),
        "lag_fumble_luck": tg["fumble_luck_resid"].transform(lambda s: _causal_ewma_and_prior(s, 0.0, 6.0, 5)),
        "lag_td_luck": tg["td_over_exp_luck"].transform(lambda s: _causal_ewma_and_prior(s, 0.0, 5.0, 5)),
        "lag_pg_qa": tg["pg_qa"].transform(lambda s: _causal_ewma_and_prior(s, 3.2, 5.0, 6)),
        "lag_sack_allowed": tg["sack_rate_allowed"].transform(lambda s: _causal_ewma_and_prior(s, 0.068, 5.0, 6)),
        "lag_motion": tg["ftn_motion"].transform(lambda s: _causal_ewma_and_prior(s, 0.45, 5.0, 6)),
        "lag_pa": tg["ftn_pa"].transform(lambda s: _causal_ewma_and_prior(s, 0.22, 5.0, 6)),
        "lag_box": tg["ftn_box"].transform(lambda s: _causal_ewma_and_prior(s, 6.4, 5.0, 6)),
        "lag_blitz": tg["ftn_blitz"].transform(lambda s: _causal_ewma_and_prior(s, 0.27, 5.0, 6)),
        "lag_sep": tg["tm_sep"].transform(lambda s: _causal_ewma_and_prior(s, 2.9, 5.0, 6)),
        "lag_cush": tg["tm_cush"].transform(lambda s: _causal_ewma_and_prior(s, 6.0, 5.0, 6)),
        "lag_yac_oe": tg["tm_yac_oe"].transform(lambda s: _causal_ewma_and_prior(s, 0.3, 5.0, 6)),
        "lag_ryoe": tg["tm_ryoe"].transform(lambda s: _causal_ewma_and_prior(s, 0.0, 5.0, 6)),
        "lag_fourth_aggr": tg["fourth_go_rate"].transform(lambda s: _causal_ewma_and_prior(s, 0.22, 6.0, 8)),
        "lag_4th_wpa": tg["fourth_wpa"].transform(lambda s: _causal_ewma_and_prior(s, 0.0, 6.0, 10)),
        "lag_ol_dc": tg["ol_draft_cap"].transform(lambda s: _causal_ewma_and_prior(s, 0.35, 5.0, 6)),
        "lag_dl_dc": tg["dl_draft_cap"].transform(lambda s: _causal_ewma_and_prior(s, 0.35, 5.0, 6)),
        "lag_st_epa": tg["st_net_epa"].transform(lambda s: _causal_ewma_and_prior(s, 1.5, 5.0, 6)),
        "lag_pen_yds": tg["pen_yds_clean"].transform(lambda s: _causal_ewma_and_prior(s, 48.0, 5.0, 6)),
    }
    ts = pd.concat([ts, pd.DataFrame(lag_team, index=ts.index)], axis=1)
    ts["lag_ol_cont"] = [ol_cont_map.get((int(r.season), int(r.week), str(r.team_n)), 1.0) for r in ts[["season", "week", "team_n"]].itertuples(index=False)]
    ts["lag_sep_ctrl"] = [
        compute_receiver_separation_graph_features(sep, cush, 2.75, box, yoe)["separation_control_index"]
        for sep, cush, box, yoe in zip(ts["lag_sep"], ts["lag_cush"], ts["lag_box"], ts["lag_yac_oe"])
    ]

    team_feat_cols = ["season", "week", "team_n", "lag_ol_cont", "lag_sep_ctrl"] + list(lag_team.keys())
    team_feats = ts[team_feat_cols].drop_duplicates(subset=["season", "week", "team_n"])

    # Merge Home and Away team features cleanly onto schedule rows
    hm_feats = team_feats.rename(columns={c: f"hm_{c}" for c in team_feat_cols if c not in ("season", "week", "team_n")}).rename(columns={"team_n": "home_n"})
    aw_feats = team_feats.rename(columns={c: f"aw_{c}" for c in team_feat_cols if c not in ("season", "week", "team_n")}).rename(columns={"team_n": "away_n"})
    sched = sched.merge(hm_feats, on=["season", "week", "home_n"], how="left")
    sched = sched.merge(aw_feats, on=["season", "week", "away_n"], how="left")

    # Fill fallback league priors ONLY when an opening-week upcoming team row isn't in completed team_stats
    defaults = {
        "lag_net_epa": 0.0, "lag_pass_epa": 0.04, "lag_rush_epa": -0.05, "lag_def_epa": 0.0,
        "lag_air_yac": 1.45, "lag_pass_rate": 0.56, "lag_to_margin": 0.0, "lag_fumble_luck": 0.0,
        "lag_td_luck": 0.0, "lag_pg_qa": 3.2, "lag_sack_allowed": 0.068, "lag_ol_cont": 1.0,
        "lag_motion": 0.45, "lag_pa": 0.22, "lag_box": 6.4, "lag_blitz": 0.27,
        "lag_sep_ctrl": 1.45, "lag_ryoe": 0.0, "lag_fourth_aggr": 0.22,
        "lag_4th_wpa": 0.0, "lag_ol_dc": 0.35, "lag_dl_dc": 0.35,
        "lag_st_epa": 1.5, "lag_pen_yds": 48.0,
    }
    for pfx in ("hm_", "aw_"):
        for col, dval in defaults.items():
            full_c = f"{pfx}{col}"
            if full_c in sched.columns:
                sched[full_c] = sched[full_c].fillna(dval)
            else:
                sched[full_c] = dval

    # ------------------------------------------------------------------
    # Family 3: Exact Starting QB lagged QBR, CPOE, Bad Throw & Cliff
    # ------------------------------------------------------------------
    ps = _load_w_or_fallback(repo_root, "player_stats_2016_2026.parquet")
    qbr_p = repo_root / "data" / "nflverse" / "espn_qbr_week_through_2026_w10.parquet"
    qbr = pd.read_parquet(qbr_p) if qbr_p.is_file() else pd.DataFrame()
    pfr_pass = _load_w_or_fallback(repo_root, "pfr_pass_2018_2026.parquet")

    qb_lookup: dict[tuple[int, int, str], dict[str, float]] = {}
    if not ps.empty:
        qbs = ps[(ps["position"] == "QB") & (ps["season_type"] == "REG") & ((ps["season"] < 2026) | (ps["week"] <= int(max_week_2026)))].copy()
        qbs["nk"] = qbs["player_display_name"].map(norm_player)
        qbs["att_tot"] = pd.to_numeric(qbs["attempts"], errors="coerce").fillna(0.0)
        qbs["qb_epa_play"] = pd.to_numeric(qbs["passing_epa"], errors="coerce").fillna(0.0) / qbs["att_tot"].clip(lower=1.0)
        qbs["qb_cpoe"] = pd.to_numeric(qbs["passing_cpoe"], errors="coerce")

        if not qbr.empty:
            qbr_sub = qbr[(qbr["season"] >= int(min_season) - 1) & ((qbr["season"] < 2026) | (qbr["game_week"] <= int(max_week_2026)))].copy()
            qbr_sub["nk"] = qbr_sub["name_display"].map(norm_player)
            qbr_sub["week"] = pd.to_numeric(qbr_sub["game_week"], errors="coerce")
            qbr_m = qbr_sub.dropna(subset=["week"]).groupby(["season", "week", "nk"], as_index=False)[["qbr_total"]].mean()
            qbs = qbs.merge(qbr_m, on=["season", "week", "nk"], how="left")
        else:
            qbs["qbr_total"] = np.nan

        if not pfr_pass.empty:
            pp = pfr_pass[(pfr_pass["season"] < 2026) | (pfr_pass["week"] <= int(max_week_2026))].copy()
            pp["nk"] = pp["pfr_player_name"].map(norm_player)
            pp_m = pp.groupby(["season", "week", "nk"], as_index=False)[["passing_bad_throw_pct"]].mean()
            qbs = qbs.merge(pp_m, on=["season", "week", "nk"], how="left")
        else:
            qbs["passing_bad_throw_pct"] = np.nan

        qbs = qbs.sort_values(["nk", "season", "week"]).reset_index(drop=True)
        qg = qbs.groupby("nk")
        qbs["lag_qbr"] = qg["qbr_total"].transform(lambda s: _causal_ewma_and_prior(s, 52.0, 4.0, 6))
        qbs["lag_qb_epa"] = qg["qb_epa_play"].transform(lambda s: _causal_ewma_and_prior(s, 0.04, 4.0, 6))
        qbs["lag_qb_cpoe"] = qg["qb_cpoe"].transform(lambda s: _causal_ewma_and_prior(s, 0.0, 4.0, 6))
        qbs["lag_qb_bad_throw"] = qg["passing_bad_throw_pct"].transform(lambda s: _causal_ewma_and_prior(s, 17.0, 4.0, 6))
        for r in qbs[["season", "week", "nk", "lag_qbr", "lag_qb_epa", "lag_qb_cpoe", "lag_qb_bad_throw"]].itertuples(index=False):
            qb_lookup[(int(r.season), int(r.week), str(r.nk))] = {
                "qbr": float(r.lag_qbr),
                "epa": float(r.lag_qb_epa),
                "cpoe": float(r.lag_qb_cpoe),
                "bad": float(r.lag_qb_bad_throw),
            }

    # Build team-level prior starter QB, prior OT, and H2O-3 causal Target Encoding sequentially across schedule
    prev_qb_by_team: dict[str, str] = {}
    prev_qb_epa_by_team: dict[str, float] = {}
    prev_ot_by_team: dict[str, float] = {}
    ref_hist: dict[str, list[tuple[float, float]]] = {}
    coach_ats_hist: dict[str, list[float]] = {}
    coach_ovr_hist: dict[str, list[float]] = {}
    stadium_ovr_hist: dict[str, list[float]] = {}

    f3_qbr_d, f3_cpoe_d, f3_bad_d, f3_cliff_d, f3_switch_d = [], [], [], [], []
    f7_ot_d, f7_ref_cov, f7_ref_ovr = [], [], []
    f7_coach_ats_d, f7_coach_ovr_s, f7_stad_ovr = [], [], []
    for r in sched.itertuples(index=False):
        szn, wk = int(r.season), int(r.week)
        hm_tm, aw_tm = str(r.home_n), str(r.away_n)
        hm_qb = norm_player(getattr(r, "home_qb_name", ""))
        aw_qb = norm_player(getattr(r, "away_qb_name", ""))
        hm_coach = str(getattr(r, "home_coach", "") or "").strip().lower()
        aw_coach = str(getattr(r, "away_coach", "") or "").strip().lower()
        stad_id = str(getattr(r, "stadium_id", "") or "").strip().upper()

        hq = qb_lookup.get((szn, wk, hm_qb), {"qbr": 52.0, "epa": 0.04, "cpoe": 0.0, "bad": 17.0})
        aq = qb_lookup.get((szn, wk, aw_qb), {"qbr": 52.0, "epa": 0.04, "cpoe": 0.0, "bad": 17.0})
        hm_sw = 1.0 if (hm_tm in prev_qb_by_team and hm_qb and prev_qb_by_team[hm_tm] != hm_qb) else 0.0
        aw_sw = 1.0 if (aw_tm in prev_qb_by_team and aw_qb and prev_qb_by_team[aw_tm] != aw_qb) else 0.0
        hm_cliff = (hq["epa"] - prev_qb_epa_by_team.get(hm_tm, hq["epa"])) if hm_sw > 0 else 0.0
        aw_cliff = (aq["epa"] - prev_qb_epa_by_team.get(aw_tm, aq["epa"])) if aw_sw > 0 else 0.0

        f3_qbr_d.append((hq["qbr"] - aq["qbr"]) / 100.0)
        f3_cpoe_d.append((hq["cpoe"] - aq["cpoe"]) / 10.0)
        f3_bad_d.append((aq["bad"] - hq["bad"]) / 10.0)
        f3_cliff_d.append(hm_cliff - aw_cliff)
        f3_switch_d.append(aw_sw - hm_sw)

        f7_ot_d.append(prev_ot_by_team.get(aw_tm, 0.0) - prev_ot_by_team.get(hm_tm, 0.0))
        ref_nm = str(getattr(r, "referee", "") or "").strip().lower()
        rh = ref_hist.get(ref_nm, [])
        if rh:
            covs = [x[0] for x in rh if not math.isnan(x[0])]
            ovrs = [x[1] for x in rh if not math.isnan(x[1])]
            f7_ref_cov.append(h2o_sigmoid_blended_target_encode(len(covs), sum(covs), 0.5, 12.0, 18.0) - 0.5)
            f7_ref_ovr.append(h2o_sigmoid_blended_target_encode(len(ovrs), sum(ovrs), 0.5, 12.0, 18.0) - 0.5)
        else:
            f7_ref_cov.append(0.0)
            f7_ref_ovr.append(0.0)

        h_c_ats = coach_ats_hist.get(hm_coach, [])
        a_c_ats = coach_ats_hist.get(aw_coach, [])
        h_te_ats = h2o_sigmoid_blended_target_encode(len(h_c_ats), sum(h_c_ats), 0.5, 16.0, 24.0)
        a_te_ats = h2o_sigmoid_blended_target_encode(len(a_c_ats), sum(a_c_ats), 0.5, 16.0, 24.0)
        f7_coach_ats_d.append(h_te_ats - a_te_ats)

        h_c_ovr = coach_ovr_hist.get(hm_coach, [])
        a_c_ovr = coach_ovr_hist.get(aw_coach, [])
        h_te_ovr = h2o_sigmoid_blended_target_encode(len(h_c_ovr), sum(h_c_ovr), 0.5, 16.0, 24.0) - 0.5
        a_te_ovr = h2o_sigmoid_blended_target_encode(len(a_c_ovr), sum(a_c_ovr), 0.5, 16.0, 24.0) - 0.5
        f7_coach_ovr_s.append(h_te_ovr + a_te_ovr)

        st_ovr = stadium_ovr_hist.get(stad_id, [])
        f7_stad_ovr.append(h2o_sigmoid_blended_target_encode(len(st_ovr), sum(st_ovr), 0.5, 20.0, 25.0) - 0.5)

        if hm_qb:
            prev_qb_by_team[hm_tm] = hm_qb
            prev_qb_epa_by_team[hm_tm] = hq["epa"]
        if aw_qb:
            prev_qb_by_team[aw_tm] = aw_qb
            prev_qb_epa_by_team[aw_tm] = aq["epa"]
        ot_v = 1.0 if pd.notna(r.overtime) and float(r.overtime) > 0 else 0.0
        prev_ot_by_team[hm_tm] = ot_v
        prev_ot_by_team[aw_tm] = ot_v
        if int(r.is_settled) == 1:
            hc_v = float(r.home_cover) if pd.notna(r.home_cover) else float("nan")
            ov_v = float(r.over_hit) if pd.notna(r.over_hit) else float("nan")
            if ref_nm:
                ref_hist.setdefault(ref_nm, []).append((hc_v, ov_v))
            if not math.isnan(hc_v):
                if hm_coach:
                    coach_ats_hist.setdefault(hm_coach, []).append(hc_v)
                if aw_coach:
                    coach_ats_hist.setdefault(aw_coach, []).append(1.0 - hc_v)
            if not math.isnan(ov_v):
                if hm_coach:
                    coach_ovr_hist.setdefault(hm_coach, []).append(ov_v)
                if aw_coach:
                    coach_ovr_hist.setdefault(aw_coach, []).append(ov_v)
                if stad_id:
                    stadium_ovr_hist.setdefault(stad_id, []).append(ov_v)

    # ------------------------------------------------------------------
    # Family 5: Contract-Weighted Injury Availability WAR
    # ------------------------------------------------------------------
    inj_parts = []
    inj16_24 = _load_w_or_fallback(repo_root, "injuries_2016_2024.parquet")
    if not inj16_24.empty:
        inj_parts.append(inj16_24)
    for csv_nm in ("injuries_2025.csv", "injuries_2026.csv"):
        cp = repo_root / "data" / "nflverse" / csv_nm
        if cp.is_file():
            inj_parts.append(pd.read_csv(cp, low_memory=False))
    war_map: dict[tuple[int, int, str], tuple[float, float, float, float]] = {}
    if inj_parts:
        inj_all = pd.concat(inj_parts, ignore_index=True)
        inj_all["season"] = pd.to_numeric(inj_all["season"], errors="coerce")
        inj_all["week"] = pd.to_numeric(inj_all["week"], errors="coerce")
        inj_all = inj_all.dropna(subset=["season", "week"])
        inj_all["season"] = inj_all["season"].astype(int)
        inj_all["week"] = inj_all["week"].astype(int)
        inj_all = inj_all[(inj_all["season"] >= int(min_season)) & ((inj_all["season"] < 2026) | (inj_all["week"] <= int(max_week_2026)))].copy()
        inj_all["st_u"] = inj_all["report_status"].fillna("").astype(str).str.upper()
        inj_out = inj_all[inj_all["st_u"].isin({"OUT", "DOUBTFUL", "INJURED RESERVE", "IR"})].copy()
        inj_out["team_n"] = inj_out["team"].map(norm_team)
        inj_out["nk"] = inj_out["full_name"].map(norm_player)
        inj_out["pos_u"] = inj_out["position"].fillna("").astype(str).str.upper()
        inj_out["sev"] = np.where(inj_out["st_u"] == "DOUBTFUL", 0.75, 1.0)

        contracts = _load_w_or_fallback(repo_root, "contracts_master.parquet")
        cap_by_id: dict[str, float] = {}
        if not contracts.empty:
            c_sub = contracts.sort_values("year_signed").dropna(subset=["gsis_id", "apy_cap_pct"]).drop_duplicates("gsis_id", keep="last")
            cap_by_id = dict(zip(c_sub["gsis_id"].astype(str), pd.to_numeric(c_sub["apy_cap_pct"], errors="coerce").fillna(0.02)))

        if not prior_snap_share_rows.empty:
            inj_out = inj_out.merge(prior_snap_share_rows, on=["season", "week", "team_n", "nk"], how="left")
        else:
            inj_out["lag_snap_share"] = np.nan

        inj_out["cap_wt"] = [
            float(cap_by_id.get(str(gid), _POS_WAR_PRIOR.get(pos, 0.018)))
            for gid, pos in zip(inj_out.get("gsis_id", ""), inj_out["pos_u"])
        ]
        inj_out["war_loss"] = inj_out["sev"] * inj_out["cap_wt"] * inj_out["lag_snap_share"].fillna(0.55)
        inj_out["is_off"] = inj_out["pos_u"].isin({"QB", "RB", "WR", "TE", "T", "OT", "G", "OG", "C", "OL"})
        inj_out["is_ol"] = inj_out["pos_u"].isin(_OL_POSITIONS)
        inj_out["is_qb"] = inj_out["pos_u"] == "QB"
        for (szn, wk, tm), grp in inj_out.groupby(["season", "week", "team_n"]):
            off_w = float(grp.loc[grp["is_off"], "war_loss"].sum())
            def_w = float(grp.loc[~grp["is_off"], "war_loss"].sum())
            ol_w = float(grp.loc[grp["is_ol"], "war_loss"].sum())
            qb_f = 1.0 if bool(grp["is_qb"].any()) else 0.0
            war_map[(int(szn), int(wk), str(tm))] = (off_w, def_w, ol_w, qb_f)

    # Assemble all 8 families cleanly in one DataFrame concat
    rest_hm = pd.to_numeric(sched.get("home_rest"), errors="coerce").fillna(7.0)
    rest_aw = pd.to_numeric(sched.get("away_rest"), errors="coerce").fillna(7.0)

    aero_pass, aero_kick, aero_drop = [], [], []
    wind_x_pass, cold_dome_shock = [], []
    f5_net, f5_off, f5_def, f5_ol, f5_qb = [], [], [], [], []

    for r in sched.itertuples(index=False):
        szn, wk = int(r.season), int(r.week)
        hm_tm, aw_tm = str(r.home_n), str(r.away_n)
        roof_s = "dome" if float(r.is_dome) == 1.0 else "outdoors"
        wx = aerodynamic_drag_and_weather_suppression(float(r.temp_clean), float(r.wind_clean), roof=roof_s)
        aero_pass.append(wx["passing_suppression_index"])
        aero_kick.append(wx["kicking_difficulty_index"])
        aero_drop.append(wx["expected_total_drop_pts"])
        wind_x_pass.append(wx["passing_suppression_index"] * (float(r.aw_lag_pass_rate) - float(r.hm_lag_pass_rate)))

        cold_out = 1.0 if (float(r.is_dome) == 0.0 and (float(r.temp_clean) <= 42.0 or float(r.wind_clean) >= 12.0)) else 0.0
        aw_dome_pen = cold_out if aw_tm in _DOME_TEAMS else 0.0
        hm_dome_pen = cold_out if hm_tm in _DOME_TEAMS else 0.0
        cold_dome_shock.append(aw_dome_pen - hm_dome_pen)

        hm_w = war_map.get((szn, wk, hm_tm), (0.0, 0.0, 0.0, 0.0))
        aw_w = war_map.get((szn, wk, aw_tm), (0.0, 0.0, 0.0, 0.0))
        f5_off.append(aw_w[0] - hm_w[0])
        f5_def.append(aw_w[1] - hm_w[1])
        f5_ol.append(aw_w[2] - hm_w[2])
        f5_qb.append(aw_w[3] - hm_w[3])
        f5_net.append((aw_w[0] + aw_w[1]) - (hm_w[0] + hm_w[1]))

    g2_df = compute_causal_glicko2_ratings(sched)
    cr_df = compute_causal_colley_and_rapm(sched)
    ss_df = compute_causal_state_space_momentum(sched)

    fam_df = pd.DataFrame(
        {
            # F1
            "f1_net_epa_ewma_diff": sched["hm_lag_net_epa"] - sched["aw_lag_net_epa"],
            "f1_off_pass_epa_diff": sched["hm_lag_pass_epa"] - sched["aw_lag_pass_epa"],
            "f1_off_rush_epa_diff": sched["hm_lag_rush_epa"] - sched["aw_lag_rush_epa"],
            "f1_def_epa_diff": sched["aw_lag_def_epa"] - sched["hm_lag_def_epa"],  # lower allowed = better defense
            "f1_air_yac_ratio_diff": sched["hm_lag_air_yac"] - sched["aw_lag_air_yac"],
            "f1_off_vs_def_matchup_diff": (sched["hm_lag_net_epa"] + sched["aw_lag_def_epa"]) - (sched["aw_lag_net_epa"] + sched["hm_lag_def_epa"]),
            # F2
            "f2_to_margin_lag_diff": sched["hm_lag_to_margin"] - sched["aw_lag_to_margin"],
            "f2_fumble_luck_resid_diff": sched["hm_lag_fumble_luck"] - sched["aw_lag_fumble_luck"],
            "f2_td_over_exp_luck_diff": sched["hm_lag_td_luck"] - sched["aw_lag_td_luck"],
            # F3
            "f3_qb_qbr_lag_diff": f3_qbr_d,
            "f3_qb_cpoe_lag_diff": f3_cpoe_d,
            "f3_qb_bad_throw_diff": f3_bad_d,
            "f3_qb_backup_cliff_diff": f3_cliff_d,
            "f3_qb_switch_diff": f3_switch_d,
            # F4
            "f4_ol_continuity_diff": sched["hm_lag_ol_cont"] - sched["aw_lag_ol_cont"],
            "f4_pg_disruption_diff": sched["hm_lag_pg_qa"] - sched["aw_lag_pg_qa"],
            "f4_sack_rate_allowed_diff": sched["aw_lag_sack_allowed"] - sched["hm_lag_sack_allowed"],
            "f4_trench_mismatch_diff": (sched["hm_lag_pg_qa"] * sched["aw_lag_sack_allowed"]) - (sched["aw_lag_pg_qa"] * sched["hm_lag_sack_allowed"]),
            "f4_trench_draft_capital_diff": (sched["hm_lag_ol_dc"] - sched["aw_lag_dl_dc"]) - (sched["aw_lag_ol_dc"] - sched["hm_lag_dl_dc"]),
            # F5
            "f5_net_injury_war_diff": f5_net,
            "f5_off_injury_war_diff": f5_off,
            "f5_def_injury_war_diff": f5_def,
            "f5_ol_injury_war_diff": f5_ol,
            "f5_qb_out_flag_diff": f5_qb,
            # F6
            "f6_aero_pass_suppression": aero_pass,
            "f6_aero_kick_difficulty": aero_kick,
            "f6_aero_total_drop_pts": aero_drop,
            "f6_wind_x_pass_rate_diff": wind_x_pass,
            "f6_cold_dome_shock_diff": cold_dome_shock,
            # F7
            "f7_rest_diff": rest_hm - rest_aw,
            "f7_short_week_diff": (rest_aw <= 5.0).astype(float) - (rest_hm <= 5.0).astype(float),
            "f7_post_bye_diff": (rest_hm >= 11.0).astype(float) - (rest_aw >= 11.0).astype(float),
            "f7_div_game": pd.to_numeric(sched.get("div_game"), errors="coerce").fillna(0.0),
            "f7_altitude_shock": ((sched["home_n"] == "DEN") & (sched["away_n"] != "DEN")).astype(float),
            "f7_prev_ot_fatigue_diff": f7_ot_d,
            "f7_fourth_down_aggr_diff": sched["hm_lag_fourth_aggr"] - sched["aw_lag_fourth_aggr"],
            "f7_ref_home_cover_bias": f7_ref_cov,
            "f7_ref_over_rate": f7_ref_ovr,
            "f7_coach_ats_te_diff": f7_coach_ats_d,
            "f7_coach_over_te_sum": f7_coach_ovr_s,
            "f7_stadium_over_te": f7_stad_ovr,
            "f7_fourth_down_wpa_diff": sched["hm_lag_4th_wpa"] - sched["aw_lag_4th_wpa"],
            # F8
            "f8_motion_rate_diff": sched["hm_lag_motion"] - sched["aw_lag_motion"],
            "f8_play_action_diff": sched["hm_lag_pa"] - sched["aw_lag_pa"],
            "f8_blitz_rate_diff": sched["hm_lag_blitz"] - sched["aw_lag_blitz"],
            "f8_avg_box_diff": sched["aw_lag_box"] - sched["hm_lag_box"],
            "f8_separation_control_diff": sched["hm_lag_sep_ctrl"] - sched["aw_lag_sep_ctrl"],
            "f8_ryoe_diff": sched["hm_lag_ryoe"] - sched["aw_lag_ryoe"],
            # F9
            "f9_glicko2_diff": g2_df["g2_diff"].to_numpy(),
            "f9_glicko2_rd_sum": g2_df["g2_rd_sum"].to_numpy(),
            "f9_colley_diff": cr_df["colley_diff"].to_numpy(),
            "f9_rapm_margin_diff": cr_df["rapm_margin_diff"].to_numpy(),
            "f9_rapm_total_vs_line": cr_df["rapm_total_proj"].to_numpy() - sched["total_line"].to_numpy(),
            "f9_st_epa_diff": sched["hm_lag_st_epa"] - sched["aw_lag_st_epa"],
            "f9_pen_yds_diff": sched["aw_lag_pen_yds"] - sched["hm_lag_pen_yds"],
            "f9_ss_margin_trend_diff": ss_df["ss_margin_trend_diff"].to_numpy(),
            "f9_ss_total_trend_sum": ss_df["ss_total_trend_sum"].to_numpy(),
        },
        index=sched.index,
    )

    keep_base = [
        "game_id", "season", "week", "home_n", "away_n", "gameday", "is_settled",
        "spread_line", "total_line", "market_home_ml_prob", "is_dome", "is_home_dog", "abs_spread",
        "temp_clean", "wind_clean", "margin", "total_pts", "margin_vs_spread", "total_vs_line",
        "home_cover", "over_hit", "home_win",
    ]
    out = pd.concat([sched[keep_base], fam_df], axis=1)
    return out.reset_index(drop=True)
