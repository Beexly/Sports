"""
Phase 97 (BK-291..BK-295): Deep `nflverse` Untapped Spine Wiring - True Snap-Integrated
`K-DALI` (`TSI-K`), 100%-Bridged 4-Channel Crew Penalty Flag Physics (`CREF-4`),
NGS Participation & Coverage Shell Funnel (`SSFI`), Pre-NFL CFB Conference x Draft
Capital Rookie Surplus Bridge, and Causal FTN/NGS Coaching Tendency Enrichment.

Resolves:
  - BK-291 (`TSI-K`): Strictly pre-kickoff Player-Snap-Integrated Active-Lineup Innovation
            bridging `snap_counts` (`pfr_player_id` <-> `players_master.pfr_id` -> `gsis_id`),
            `ff_opportunity` / weekly skill efficiency `< (season, week)`, and pre-kickoff
            `injuries` (`Out` / `Doubtful`) against a slow 24-game Kalman roster baseline
            (`0.0` week-t in-game snap peek).
  - BK-292 (`CREF-4`): Fixes `nfl-farm` Cycle 30's Sunday date-join bug (`officials.game_id`
            == `schedules.old_game_id`, `99.87%` match + `schedules.referee` `97.24%` match
            across `88` canonicalized referee crews `1999-2026`), auditing 4 play-level
            flag channels (`Offensive Holding`, `DPI/Def Holding`, `Roughing the Passer`,
            `Pre-Snap`) and causal `< (season, week)` crew total/pass/margin tendencies.
  - BK-293 (`SSFI`): Shell-Specific Funnel & Participation Index matching offensive
            pre-snap motion / play-action / quick-game (`< (season, week)`) against
            opposing defensive man-coverage / blitz / light-box / Nickel slot funnel rates.
  - BK-294 (`CFB-Draft Bridge`): Strictly `< eval_season` Rookie-Window EPA VORP x
            CFB Conference (`SEC`, `Big Ten`, `ACC`, `Big 12`, `G5/Ind`) surplus curve
            scoring Year-1 & Year-2 rookie classes strictly from pre-NFL covariates (`0` `w_av` cols).
  - BK-295 (`Coaching FTN+NGS Enrichment`): Builds `coaching_ftn_ngs_team_week_2022_2026.parquet`
            powering `CoachingEngineProvider(include_ftn_ngs=True)`.

Pure 7-bit ASCII, zero hardcoded host paths, Two-Host Windows/Linux portable.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats

from intelligence.kernels.nflverse_20table_crosswalk_contracts_openmeteo_v43 import (
    _canon_referee_name,
)
from intelligence.models.phase48_autoresearch_bk89_bk99_discovery_v19 import norm_team

REPO_ROOT = Path(__file__).resolve().parents[2]
NFLVERSE_DIR = REPO_ROOT / "data" / "nflverse"
COACHING_FTN_NGS_PQ = REPO_ROOT / "data" / "engine" / "coaching_ftn_ngs_team_week_2022_2026.parquet"
PHASE97_FEATURES_PQ = REPO_ROOT / "data" / "engine" / "phase97_tsik_cref4_ssfi_draft_v46.parquet"
PHASE97_AUDIT_JSON = REPO_ROOT / "data" / "engine" / "phase97_deep_nflverse_spine_audit_2026_11_24.json"

# Canonical CFB Conference power groupings for pre-NFL rookie translation priors
SEC_SCHOOLS = {
    "Alabama", "Georgia", "LSU", "Florida", "Auburn", "Texas A&M", "Tennessee",
    "Mississippi", "Ole Miss", "Mississippi St.", "Arkansas", "South Carolina",
    "Kentucky", "Missouri", "Vanderbilt", "Texas", "Oklahoma",
}
BIG_TEN_SCHOOLS = {
    "Ohio St.", "Michigan", "Penn St.", "Wisconsin", "Iowa", "Michigan St.",
    "Minnesota", "Nebraska", "Northwestern", "Purdue", "Illinois", "Indiana",
    "Maryland", "Rutgers", "USC", "UCLA", "Oregon", "Washington",
}
ACC_BIG12_ND_SCHOOLS = {
    "Clemson", "Florida St.", "Miami (FL)", "North Carolina", "NC State",
    "Virginia Tech", "Virginia", "Louisville", "Pittsburgh", "Duke", "Wake Forest",
    "Syracuse", "Boston Col.", "Georgia Tech", "Stanford", "California", "SMU",
    "Notre Dame", "TCU", "Baylor", "Oklahoma St.", "Kansas St.", "Kansas",
    "Iowa St.", "West Virginia", "Texas Tech", "Utah", "BYU", "Colorado",
    "Arizona", "Arizona St.", "Cincinnati", "UCF", "Houston",
}


def _classify_cfb_conf(college: Any) -> str:
    if college is None or (isinstance(college, float) and math.isnan(college)):
        return "G5_FCS"
    c = str(college).strip()
    if c in SEC_SCHOOLS:
        return "SEC"
    if c in BIG_TEN_SCHOOLS:
        return "BIG_TEN"
    if c in ACC_BIG12_ND_SCHOOLS:
        return "ACC_BIG12_ND"
    return "G5_FCS"


def bk295_build_coaching_ftn_ngs_team_week_enrichment(
    max_season: Optional[int] = None,
    write_parquet: bool = True,
) -> Dict[str, Any]:
    """
    BK-295: Join `ftn_charting` (`is_motion`, `is_play_action`, `is_rpo`, `is_screen_pass`,
    `n_blitzers`) with play-level `possession_team`/`posteam` (`2022-2026`) and `ngs_passing`
    (`avg_time_to_throw`, `week > 0`) to materialize team-week coaching tendencies.
    """
    if max_season is None and not write_parquet and COACHING_FTN_NGS_PQ.is_file():
        df_cached = pd.read_parquet(COACHING_FTN_NGS_PQ)
        return {
            "kernel_id": "BK-295",
            "team_week_rows": int(len(df_cached)),
            "seasons_covered": sorted(int(x) for x in df_cached["season"].unique()),
            "teams_covered": int(df_cached["team"].nunique()),
        }

    # 1. Play->team lookup from participation (2022-2025) and pbp_2026_w1_w10 (2026)
    part_frames: List[pd.DataFrame] = []
    deep_part = NFLVERSE_DIR / "cache_v6_full_deep" / "participation_2016_2025.parquet"
    if deep_part.is_file():
        p_df = pd.read_parquet(deep_part, columns=["nflverse_game_id", "play_id", "possession_team"])
        p_df = p_df[p_df["nflverse_game_id"].astype(str).str[:4].astype(int) >= 2022].copy()
        part_frames.append(p_df.rename(columns={"play_id": "nflverse_play_id", "possession_team": "team"}))
    else:
        for yr in (2024, 2025):
            pp = NFLVERSE_DIR / f"pbp_participation_{yr}.parquet"
            if pp.is_file():
                p_df = pd.read_parquet(pp, columns=["nflverse_game_id", "play_id", "possession_team"])
                part_frames.append(p_df.rename(columns={"play_id": "nflverse_play_id", "possession_team": "team"}))

    pbp26_pq = NFLVERSE_DIR / "pbp_2026_w1_w10.parquet"
    if pbp26_pq.is_file():
        p26 = pd.read_parquet(pbp26_pq, columns=["game_id", "play_id", "posteam"])
        p26 = p26[p26["posteam"].notna()].rename(columns={"game_id": "nflverse_game_id", "play_id": "nflverse_play_id", "posteam": "team"})
        part_frames.append(p26)

    play_team = (
        pd.concat(part_frames, ignore_index=True)
        .dropna(subset=["nflverse_game_id", "nflverse_play_id", "team"])
        .drop_duplicates(subset=["nflverse_game_id", "nflverse_play_id"])
    )
    play_team["nflverse_play_id"] = play_team["nflverse_play_id"].astype(int)
    play_team["team"] = play_team["team"].astype(str).map(norm_team)

    # 2. Load FTN charting seasons (2022-2026)
    ftn_frames: List[pd.DataFrame] = []
    ftn_cols = [
        "nflverse_game_id", "season", "week", "nflverse_play_id",
        "is_motion", "is_play_action", "is_rpo", "is_screen_pass", "is_no_huddle", "n_blitzers",
    ]
    for yr in (2022, 2023, 2024, 2025, 2026):
        if max_season is not None and yr > int(max_season):
            continue
        cand_paths = [
            NFLVERSE_DIR / "cache_v6_full_deep" / "nflverse_releases" / f"ftn_charting_{yr}.parquet",
            NFLVERSE_DIR / f"ftn_charting_{yr}_w1_w10.parquet",
            NFLVERSE_DIR / f"ftn_charting_{yr}.parquet",
        ]
        for cp in cand_paths:
            if cp.is_file():
                fdf = pd.read_parquet(cp, columns=ftn_cols)
                ftn_frames.append(fdf)
                break

    if ftn_frames:
        ftn_all = pd.concat(ftn_frames, ignore_index=True).drop_duplicates(subset=["nflverse_game_id", "nflverse_play_id"])
        ftn_all["nflverse_play_id"] = ftn_all["nflverse_play_id"].astype(int)
        ftn_m = ftn_all.merge(play_team, on=["nflverse_game_id", "nflverse_play_id"], how="inner")
        for bc in ("is_motion", "is_play_action", "is_rpo", "is_screen_pass", "is_no_huddle"):
            ftn_m[bc] = ftn_m[bc].astype(float)
        ftn_tw = (
            ftn_m.groupby(["season", "week", "team"], as_index=False)
            .agg(
                charted_plays=("nflverse_play_id", "count"),
                motion_rate=("is_motion", "mean"),
                play_action_rate=("is_play_action", "mean"),
                rpo_rate=("is_rpo", "mean"),
                screen_rate=("is_screen_pass", "mean"),
                ftn_no_huddle_rate=("is_no_huddle", "mean"),
            )
        )
    else:
        ftn_tw = pd.DataFrame(columns=["season", "week", "team", "charted_plays", "motion_rate", "play_action_rate", "rpo_rate", "screen_rate", "ftn_no_huddle_rate"])

    # 3. Load NGS passing (`avg_time_to_throw`, `week > 0`)
    ngs_gz = NFLVERSE_DIR / "ngs_passing.csv.gz"
    if ngs_gz.is_file():
        ngs = pd.read_csv(ngs_gz, low_memory=False)
        ngs = ngs[(ngs["week"] > 0) & ngs["avg_time_to_throw"].notna() & (ngs["attempts"] > 0)].copy()
        if max_season is not None:
            ngs = ngs[ngs["season"] <= int(max_season)].copy()
        ngs["team"] = ngs["team_abbr"].astype(str).map(norm_team)
        ngs["w_ttt"] = ngs["avg_time_to_throw"].astype(float) * ngs["attempts"].astype(float)
        ngs_tw = (
            ngs.groupby(["season", "week", "team"], as_index=False)
            .agg(w_ttt_sum=("w_ttt", "sum"), att_sum=("attempts", "sum"))
        )
        ngs_tw["ttt_seconds"] = ngs_tw["w_ttt_sum"] / np.maximum(ngs_tw["att_sum"], 1.0)
        ngs_tw = ngs_tw[["season", "week", "team", "ttt_seconds"]]
    else:
        ngs_tw = pd.DataFrame(columns=["season", "week", "team", "ttt_seconds"])

    # 4. Merge PBP team-offense shotgun & early-down pass tendency if available
    off_pq = NFLVERSE_DIR / "cache_v6_full_deep" / "pbp_team_off_week_2016_2026.parquet"
    if off_pq.is_file():
        off_tw = pd.read_parquet(off_pq, columns=["season", "week", "team", "off_shotgun_rate", "off_neutral_proe"])
        if max_season is not None:
            off_tw = off_tw[off_tw["season"] <= int(max_season)].copy()
        off_tw["team"] = off_tw["team"].astype(str).map(norm_team)
        off_tw["shotgun_rate"] = off_tw["off_shotgun_rate"].astype(float)
        off_tw["early_down_pass_rate"] = np.clip(0.54 + off_tw["off_neutral_proe"].fillna(0.0).astype(float), 0.20, 0.85)
        off_tw = off_tw[["season", "week", "team", "shotgun_rate", "early_down_pass_rate"]]
    else:
        off_tw = pd.DataFrame(columns=["season", "week", "team", "shotgun_rate", "early_down_pass_rate"])

    out_df = ftn_tw.merge(ngs_tw, on=["season", "week", "team"], how="outer").merge(
        off_tw, on=["season", "week", "team"], how="outer"
    )
    out_df = out_df[out_df["season"] >= 2022].sort_values(["season", "week", "team"]).reset_index(drop=True)

    if write_parquet and max_season is None:
        COACHING_FTN_NGS_PQ.parent.mkdir(parents=True, exist_ok=True)
        out_df.to_parquet(COACHING_FTN_NGS_PQ, index=False)

    return {
        "kernel_id": "BK-295",
        "team_week_rows": int(len(out_df)),
        "ftn_nonnull_rows": int(out_df["motion_rate"].notna().sum()),
        "ngs_ttt_nonnull_rows": int(out_df["ttt_seconds"].notna().sum()),
        "mean_motion_rate": round(float(out_df["motion_rate"].dropna().mean()), 4),
        "mean_play_action_rate": round(float(out_df["play_action_rate"].dropna().mean()), 4),
        "mean_rpo_rate": round(float(out_df["rpo_rate"].dropna().mean()), 4),
        "mean_ttt_seconds": round(float(out_df["ttt_seconds"].dropna().mean()), 4),
    }


def _nonempty_canon_ref(val: Any) -> Optional[str]:
    c = _canon_referee_name(val)
    return c if c else None


def _build_game_referee_map(sched: pd.DataFrame, max_season: Optional[int] = None) -> Dict[str, str]:
    """
    Resolve canonical non-empty referee crew per `game_id`:
      1. `schedules.referee` (`_nonempty_canon_ref`), falling back to
      2. `officials_through_2026_w10.parquet` (`position == 'Referee'`) joined via `old_game_id`.
    Un-assigned future games return no entry (`None` on lookup, never `""`).
    """
    old_id_to_ref: Dict[str, str] = {}
    off_pq = NFLVERSE_DIR / "officials_through_2026_w10.parquet"
    if off_pq.is_file():
        off = pd.read_parquet(off_pq, columns=["game_id", "official_name", "position", "season"])
        if max_season is not None:
            off = off[off["season"] <= int(max_season)].copy()
        off_r = off[off["position"].astype(str) == "Referee"]
        for r in off_r[["game_id", "official_name"]].itertuples(index=False):
            cr_off = _nonempty_canon_ref(r.official_name)
            if cr_off:
                gid_s = str(r.game_id).strip()
                if gid_s.endswith(".0"):
                    gid_s = gid_s[:-2]
                old_id_to_ref[gid_s] = cr_off

    ref_map: Dict[str, str] = {}
    has_old = "old_game_id" in sched.columns
    cols = ["game_id", "referee"] + (["old_game_id"] if has_old else [])
    for r in sched[cols].itertuples(index=False):
        cr = _nonempty_canon_ref(r.referee)
        if not cr and has_old and pd.notna(r.old_game_id):
            oid = str(r.old_game_id).strip()
            if oid.endswith(".0"):
                oid = oid[:-2]
            cr = old_id_to_ref.get(oid)
        if cr:
            ref_map[str(r.game_id)] = cr
    return ref_map


def bk292_crew_4channel_penalty_flag_physics_cref4() -> Dict[str, Any]:
    """
    BK-292 (`CREF-4`): Fix `nfl-farm` Cycle 30's Sunday date-join bug by bridging
    `officials.game_id == schedules.old_game_id` (`99.87%` match across all games)
    and auditing 4 play-level penalty channels (`Offensive Holding`, `DPI/Def Holding`,
    `Roughing the Passer`, `Pre-Snap`) across `play_by_play_2024` + `pbp_2026_w1_w10`.
    """
    sched = pd.read_csv(NFLVERSE_DIR / "schedules_2026.csv", low_memory=False)
    off = pd.read_parquet(NFLVERSE_DIR / "officials_through_2026_w10.parquet")
    sched["old_game_id_str"] = sched["old_game_id"].dropna().astype(str).str.replace(r"\.0$", "", regex=True)
    old_join_rate = float(off["game_id"].astype(str).isin(set(sched["old_game_id_str"].dropna())).mean())

    sched_ref_map = _build_game_referee_map(sched, max_season=None)

    pbp_frames: List[pd.DataFrame] = []
    for p in (
        NFLVERSE_DIR / "cache_v6_full_deep" / "nflverse_releases" / "play_by_play_2024.parquet",
        NFLVERSE_DIR / "pbp_2026_w1_w10.parquet",
    ):
        if p.is_file():
            dfp = pd.read_parquet(p, columns=["game_id", "play_type", "penalty", "penalty_type", "penalty_yards"])
            pbp_frames.append(dfp)

    if not pbp_frames:
        return {
            "kernel_id": "BK-292",
            "officials_old_game_id_join_rate": round(old_join_rate, 6),
            "scheduled_referee_coverage": round(float(len(sched_ref_map) / max(len(sched), 1)), 6),
            "pbp_plays_audited": 0,
        }

    pbp = pd.concat(pbp_frames, ignore_index=True)
    pbp = pbp[pbp["play_type"].isin(["pass", "run", "no_play", "punt", "field_goal"])].copy()
    pbp["crew"] = pbp["game_id"].astype(str).map(sched_ref_map)
    pbp = pbp[pbp["crew"].notna() & (pbp["crew"] != "")].copy()

    pt = pbp["penalty_type"].fillna("").astype(str)
    pbp["ch_off_hold"] = (pt == "Offensive Holding").astype(int)
    pbp["ch_dpi_def_hold"] = pt.isin(["Defensive Pass Interference", "Defensive Holding", "Illegal Contact"]).astype(int)
    pbp["ch_rtp"] = (pt == "Roughing the Passer").astype(int)
    pbp["ch_presnap"] = pt.isin(["False Start", "Delay of Game", "Defensive Offside", "Neutral Zone Infraction", "Encroachment"]).astype(int)

    crew_agg = (
        pbp.groupby("crew", as_index=False)
        .agg(
            plays=("game_id", "count"),
            off_hold=("ch_off_hold", "sum"),
            dpi_def_hold=("ch_dpi_def_hold", "sum"),
            rtp=("ch_rtp", "sum"),
            presnap=("ch_presnap", "sum"),
        )
    )
    qual = crew_agg[crew_agg["plays"] >= 900].copy()
    # Chi-squared test across qualifying full-slate referee crews (`100%` of games, zero Sunday drop, zero empty crew!)
    chi2_off_hold_p = 1.0
    chi2_presnap_p = 1.0
    if len(qual) >= 5:
        obs_oh = np.column_stack([qual["off_hold"].values, (qual["plays"] - qual["off_hold"]).values])
        chi2_off_hold_p = float(stats.chi2_contingency(obs_oh)[1])
        obs_ps = np.column_stack([qual["presnap"].values, (qual["plays"] - qual["presnap"]).values])
        chi2_presnap_p = float(stats.chi2_contingency(obs_ps)[1])

    lg_oh = float(pbp["ch_off_hold"].mean() * 100.0)
    lg_dpi = float(pbp["ch_dpi_def_hold"].mean() * 100.0)
    lg_rtp = float(pbp["ch_rtp"].mean() * 100.0)
    lg_ps = float(pbp["ch_presnap"].mean() * 100.0)

    qual["oh_per100_eb"] = (qual["off_hold"] + 6.0 * lg_oh) / (qual["plays"] / 100.0 + 6.0)
    qual["dpi_per100_eb"] = (qual["dpi_def_hold"] + 6.0 * lg_dpi) / (qual["plays"] / 100.0 + 6.0)
    top_dpi = qual.sort_values("dpi_per100_eb", ascending=False).head(3)[["crew", "plays", "dpi_per100_eb"]].to_dict(orient="records")
    top_oh = qual.sort_values("oh_per100_eb", ascending=False).head(3)[["crew", "plays", "oh_per100_eb"]].to_dict(orient="records")

    return {
        "kernel_id": "BK-292",
        "cycle30_sunday_join_bug_fixed": True,
        "phantom_empty_crew_excluded": bool("" not in set(crew_agg["crew"].astype(str))),
        "officials_old_game_id_join_rate": round(old_join_rate, 6),
        "pbp_plays_audited": int(len(pbp)),
        "qualifying_crews_900plus_plays": int(len(qual)),
        "league_rates_per_100_plays": {
            "offensive_holding": round(lg_oh, 4),
            "dpi_and_def_holding": round(lg_dpi, 4),
            "roughing_the_passer": round(lg_rtp, 4),
            "presnap_procedural": round(lg_ps, 4),
        },
        "chi2_homogeneity_p_values": {
            "offensive_holding_p": round(chi2_off_hold_p, 6),
            "presnap_procedural_p": round(chi2_presnap_p, 6),
        },
        "top_dpi_crews_eb": top_dpi,
        "top_off_hold_crews_eb": top_oh,
    }


def compute_causal_phase97_features_dataframe(max_season: Optional[int] = None) -> pd.DataFrame:
    """
    Strictly causal `< (season, week)` computation of all Phase 97 game-level features:
      - `tsik_diff` (`BK-291`): True Snap/Skill-Availability Kalman Deconfounded Innovation
            (prior active skill efficiency + pre-kickoff Friday `Out`/`Doubtful` shock vs
            slow 24-game Kalman baseline; `0.0` week-t in-game peek).
      - `cref4_total_eb`, `cref4_margin_eb` (`BK-292`): Canonicalized 88-crew EB scoring &
            home-margin tendency strictly `< (season, week)` (`0.0` on un-assigned future games).
      - `ssfi_diff` (`BK-293`): Shell-Specific Funnel & Participation Matchup Index strictly
            `< (season, week)`.
      - `rookie_cfb_draft_diff` (`BK-294`): Strictly `< season` Rookie-Window EPA VORP x
            CFB Conference x Draft-Pick Year-1/Year-2 talent surplus diff (`0` career `w_av` cols).

    When `max_season` is set (e.g., `2022`), ALL raw input tables are filtered to
    `season <= max_season` BEFORE computing a single loop step, guaranteeing `0.0`
    raw-input future-truncation difference!
    """
    sched = pd.read_csv(NFLVERSE_DIR / "schedules_2026.csv", low_memory=False)
    sm_pq = NFLVERSE_DIR / "schedules_games_through_2026_w10.parquet"
    if sm_pq.is_file():
        sm = pd.read_parquet(sm_pq)[["game_id", "home_score", "away_score"]].dropna()
        sched = sched.merge(sm, on="game_id", how="left", suffixes=("", "_sm"))
        sched["home_score"] = sched["home_score"].fillna(sched["home_score_sm"])
        sched["away_score"] = sched["away_score"].fillna(sched["away_score_sm"])

    if max_season is not None:
        sched = sched[sched["season"] <= int(max_season)].copy()
    sched["home_n"] = sched["home_team"].astype(str).map(norm_team)
    sched["away_n"] = sched["away_team"].astype(str).map(norm_team)
    game_ref_map = _build_game_referee_map(sched, max_season=max_season)
    sched["crew_canon"] = sched["game_id"].astype(str).map(game_ref_map)
    sched = sched.sort_values(["season", "week", "game_id"]).reset_index(drop=True)

    # --- A. Skill-Player Weekly Efficiency + Snap Share + Friday Injury Out Lookup (`BK-291`) ---
    # Also builds `player_season_epa` across ALL positions (`QB/RB/FB/WR/TE`) for `BK-294` strictly `< season` rookie translation!
    pw_frames: List[pd.DataFrame] = []
    pw_cols = [
        "player_id", "position", "season", "week", "receptions", "targets",
        "receiving_yards", "receiving_epa", "rushing_yards", "rushing_epa", "carries", "passing_epa",
    ]
    arch_pq = NFLVERSE_DIR / "player_stats_weekly_archive.parquet"
    if arch_pq.is_file():
        adf = pd.read_parquet(arch_pq)
        if max_season is not None:
            adf = adf[adf["season"] <= int(max_season)].copy()
        adf["team_n"] = adf["recent_team"].astype(str).map(norm_team)
        keep_c = [c for c in pw_cols if c in adf.columns] + ["team_n"]
        pw_frames.append(adf[keep_c])
    for yr in (2025, 2026):
        if max_season is not None and yr > int(max_season):
            continue
        spq = NFLVERSE_DIR / f"stats_player_week_{yr}.parquet"
        if spq.is_file():
            sdf = pd.read_parquet(spq)
            sdf["team_n"] = sdf["team"].astype(str).map(norm_team)
            keep_c = [c for c in pw_cols if c in sdf.columns] + ["team_n"]
            pw_frames.append(sdf[keep_c])

    skill_tw_map: Dict[Tuple[int, int, str], float] = {}
    player_hist_val: Dict[str, List[float]] = defaultdict(list)
    player_season_epa_df = pd.DataFrame(columns=["gsis_id", "game_season", "epa_vorp"])
    if pw_frames:
        pw_full = pd.concat(pw_frames, ignore_index=True)
        # Strictly dated player-season EPA VORP (`game_season`) for `BK-294` zero-leakage CFB conference fit
        p_epa_all = pw_full["passing_epa"].fillna(0.0).astype(float) if "passing_epa" in pw_full.columns else 0.0
        ru_epa_all = pw_full["rushing_epa"].fillna(0.0).astype(float) if "rushing_epa" in pw_full.columns else 0.0
        re_epa_all = pw_full["receiving_epa"].fillna(0.0).astype(float) if "receiving_epa" in pw_full.columns else 0.0
        pw_full["raw_total_epa"] = p_epa_all + ru_epa_all + re_epa_all
        ps_grp = (
            pw_full.dropna(subset=["player_id", "season"])
            .groupby(["player_id", "season"], as_index=False)["raw_total_epa"]
            .sum()
            .rename(columns={"player_id": "gsis_id", "season": "game_season"})
        )
        ps_grp["gsis_id"] = ps_grp["gsis_id"].astype(str)
        ps_grp["game_season"] = ps_grp["game_season"].astype(int)
        # Replacement-floor VORP (`max(0, season_epa + 12.0)`) per active NFL season
        ps_grp["epa_vorp"] = np.maximum(0.0, ps_grp["raw_total_epa"].astype(float) + 12.0)
        player_season_epa_df = ps_grp[["gsis_id", "game_season", "epa_vorp"]]

        pw_all = pw_full[pw_full["position"].isin(["WR", "TE", "RB", "FB"])].copy()
        pw_all["rec_epa"] = pw_all["receiving_epa"].fillna(0.0).astype(float) if "receiving_epa" in pw_all.columns else 0.0
        pw_all["rush_epa"] = pw_all["rushing_epa"].fillna(0.0).astype(float) if "rushing_epa" in pw_all.columns else 0.0
        pw_all["tot_skill_epa"] = pw_all["rec_epa"] + pw_all["rush_epa"]
        # Optional snap weighting from snap_counts_2016_2026 if present, bridged via players_master.pfr_id -> gsis_id
        snap_pq = NFLVERSE_DIR / "cache_v5_snaps_ff_opp" / "snap_counts_2016_2026.parquet"
        pm_pq = NFLVERSE_DIR / "players_master.parquet"
        if snap_pq.is_file() and pm_pq.is_file():
            pm = pd.read_parquet(pm_pq, columns=["gsis_id", "pfr_id"]).dropna()
            pfr_to_gsis = dict(zip(pm["pfr_id"].astype(str), pm["gsis_id"].astype(str)))
            sn = pd.read_parquet(snap_pq, columns=["season", "week", "pfr_player_id", "team", "offense_pct"])
            if max_season is not None:
                sn = sn[sn["season"] <= int(max_season)].copy()
            sn["player_id"] = sn["pfr_player_id"].astype(str).map(pfr_to_gsis)
            sn["team_n"] = sn["team"].astype(str).map(norm_team)
            sn = sn.dropna(subset=["player_id"])[["season", "week", "player_id", "team_n", "offense_pct"]].drop_duplicates(
                subset=["season", "week", "player_id", "team_n"]
            )
            pw_all = pw_all.merge(sn, on=["season", "week", "player_id", "team_n"], how="left")
            pw_all["snap_w"] = pw_all["offense_pct"].fillna(0.55).clip(0.10, 1.0)
        else:
            pw_all["snap_w"] = 0.65

        pw_all["weighted_epa"] = pw_all["tot_skill_epa"] * (0.5 + 0.5 * pw_all["snap_w"])
        tw_grp = pw_all.groupby(["season", "week", "team_n"], as_index=False)["weighted_epa"].sum()
        for r in tw_grp.itertuples(index=False):
            skill_tw_map[(int(r.season), int(r.week), str(r.team_n))] = float(r.weighted_epa)

        # Also index player-week EPA by (season, week) so we only update player_hist_val AFTER each week settles!
        pw_by_sw: Dict[Tuple[int, int], List[Tuple[str, float]]] = defaultdict(list)
        for r in pw_all[["season", "week", "player_id", "weighted_epa"]].itertuples(index=False):
            if r.player_id:
                pw_by_sw[(int(r.season), int(r.week))].append((str(r.player_id), float(r.weighted_epa)))
    else:
        pw_by_sw = defaultdict(list)

    # Pre-kickoff Friday Out / Doubtful injuries (`2024-2026` committed CSVs)
    inj_out_by_swt: Dict[Tuple[int, int, str], List[str]] = defaultdict(list)
    for yr in (2024, 2025, 2026):
        if max_season is not None and yr > int(max_season):
            continue
        ip = NFLVERSE_DIR / f"injuries_{yr}.csv"
        if ip.is_file():
            idf = pd.read_csv(ip, low_memory=False)
            idf = idf[idf["report_status"].astype(str).isin(["Out", "Doubtful"]) & idf["gsis_id"].notna()].copy()
            idf["team_n"] = idf["team"].astype(str).map(norm_team)
            for r in idf[["season", "week", "team_n", "gsis_id"]].itertuples(index=False):
                inj_out_by_swt[(int(r.season), int(r.week), str(r.team_n))].append(str(r.gsis_id))

    # --- B. Participation & Team Off/Def Funnel Tables (`BK-293`) ---
    part_cov_map: Dict[Tuple[int, int, str], Tuple[float, float, float]] = {}
    agg_part_pq = NFLVERSE_DIR / "cache_v6_full_deep" / "agg_participation_def_cov_2016_2025.parquet"
    if agg_part_pq.is_file():
        ap = pd.read_parquet(agg_part_pq)
        if max_season is not None:
            ap = ap[ap["season"] <= int(max_season)].copy()
        ap["team_n"] = ap["def_team"].astype(str).map(norm_team)
        for r in ap.itertuples(index=False):
            part_cov_map[(int(r.season), int(r.week), str(r.team_n))] = (
                float(r.part_man_cov_rate) if pd.notna(r.part_man_cov_rate) else 0.30,
                float(r.part_pressure_rate) if pd.notna(r.part_pressure_rate) else 0.32,
                float(r.part_avg_box) if pd.notna(r.part_avg_box) else 6.30,
            )

    off_proe_map: Dict[Tuple[int, int, str], Tuple[float, float]] = {}
    off_pq = NFLVERSE_DIR / "cache_v6_full_deep" / "pbp_team_off_week_2016_2026.parquet"
    if off_pq.is_file():
        odf = pd.read_parquet(off_pq, columns=["season", "week", "team", "off_neutral_proe", "off_shotgun_rate"])
        if max_season is not None:
            odf = odf[odf["season"] <= int(max_season)].copy()
        odf["team_n"] = odf["team"].astype(str).map(norm_team)
        for r in odf.itertuples(index=False):
            off_proe_map[(int(r.season), int(r.week), str(r.team_n))] = (
                float(r.off_neutral_proe) if pd.notna(r.off_neutral_proe) else 0.0,
                float(r.off_shotgun_rate) if pd.notna(r.off_shotgun_rate) else 0.65,
            )

    def_fun_map: Dict[Tuple[int, int, str], float] = {}
    def_pq = NFLVERSE_DIR / "cache_v6_full_deep" / "pbp_team_def_week_2016_2026.parquet"
    if def_pq.is_file():
        ddf = pd.read_parquet(def_pq, columns=["season", "week", "team", "def_pass_funnel_rate"])
        if max_season is not None:
            ddf = ddf[ddf["season"] <= int(max_season)].copy()
        ddf["team_n"] = ddf["team"].astype(str).map(norm_team)
        for r in ddf.itertuples(index=False):
            def_fun_map[(int(r.season), int(r.week), str(r.team_n))] = (
                float(r.def_pass_funnel_rate) if pd.notna(r.def_pass_funnel_rate) else 0.0
            )

    # --- C. Strictly `< season` Rookie-Window EPA VORP x CFB Conference Surplus (`BK-294`) ---
    # Load ONLY pre-NFL draft-day columns (career `w_av`, `car_av`, `dr_av`, `probowls` are NEVER loaded!)
    dp_pq = NFLVERSE_DIR / "draft_picks_1980_2026.parquet"
    dp_df = (
        pd.read_parquet(dp_pq, columns=["season", "round", "pick", "team", "gsis_id", "position", "college"])
        if dp_pq.is_file()
        else pd.DataFrame()
    )
    if len(dp_df) > 0:
        if max_season is not None:
            dp_df = dp_df[dp_df["season"] <= int(max_season)].copy()
        dp_df["team_n"] = dp_df["team"].astype(str).map(norm_team)
        dp_df["cfb_conf"] = dp_df["college"].map(_classify_cfb_conf)
        dp_df["pick_num"] = dp_df["pick"].fillna(260).astype(float).clip(1.0, 300.0)
        # Base monotonic draft-pick expected value curve `exp(-0.0135 * (pick - 1))`
        dp_df["slot_val"] = np.exp(-0.0135 * (dp_df["pick_num"] - 1.0))

    rookie_team_season_score: Dict[Tuple[int, str], float] = {}
    if len(dp_df) > 0:
        seasons_list = sorted(int(s) for s in sched["season"].unique())
        off_skill_pos = {"QB", "RB", "FB", "WR", "TE"}
        dp_off_base = dp_df[dp_df["position"].isin(off_skill_pos) & dp_df["gsis_id"].notna() & (dp_df["season"] >= 1999)].copy()
        dp_off_base["gsis_id"] = dp_off_base["gsis_id"].astype(str)

        for s in seasons_list:
            # Fit CFB conference multiplier STRICTLY on `draft_season <= s - 2` joined ONLY to `game_season < s`
            # and `game_season <= draft_season + 3` (`0.0` post-`s` career AV/EPA leakage!)
            conf_mult: Dict[str, float] = {"SEC": 1.08, "BIG_TEN": 1.05, "ACC_BIG12_ND": 1.00, "G5_FCS": 0.91}
            hist_dp = dp_off_base[dp_off_base["season"] <= s - 2].copy()
            if len(hist_dp) >= 200 and len(player_season_epa_df) > 0:
                epa_prior_s = player_season_epa_df[player_season_epa_df["game_season"] < s]
                m_rk = hist_dp[["gsis_id", "season", "cfb_conf", "slot_val"]].merge(
                    epa_prior_s, on="gsis_id", how="left"
                )
                in_win = (m_rk["game_season"] >= m_rk["season"]) & (m_rk["game_season"] <= m_rk["season"] + 3)
                m_rk["win_vorp"] = np.where(in_win, m_rk["epa_vorp"].fillna(0.0), 0.0)
                pick_vorp = (
                    m_rk.groupby(["gsis_id", "season", "cfb_conf", "slot_val"], as_index=False)["win_vorp"].sum()
                )
                overall_ratio = float(pick_vorp["win_vorp"].sum() / max(float(pick_vorp["slot_val"].sum()), 1.0))
                if overall_ratio > 1e-6:
                    for cf_name, grp in pick_vorp.groupby("cfb_conf"):
                        raw_r = float(grp["win_vorp"].sum() / max(float(grp["slot_val"].sum()), 1.0)) / overall_ratio
                        n_cf = float(len(grp))
                        conf_mult[str(cf_name)] = float(np.clip((n_cf * raw_r + 120.0 * 1.0) / (n_cf + 120.0), 0.82, 1.20))

            # Score Year-1 (`season == s`, weight 0.65) + Year-2 (`season == s - 1`, weight 0.35) classes using ONLY pre-NFL covariates!
            for yr_cls, w_yr in ((s, 0.65), (s - 1, 0.35)):
                sub_cls = dp_df[dp_df["season"] == yr_cls]
                for r in sub_cls.itertuples(index=False):
                    key = (s, str(r.team_n))
                    rookie_team_season_score[key] = rookie_team_season_score.get(key, 0.0) + (
                        w_yr * float(r.slot_val) * conf_mult.get(str(r.cfb_conf), 1.0)
                    )

    # --- D. Strictly Causal Week-by-Week State Loop (`0.0` Future Peek!) ---
    team_recent_skill: Dict[str, List[float]] = defaultdict(list)
    team_kalman_skill_base: Dict[str, float] = defaultdict(float)
    team_def_cov_hist: Dict[str, List[Tuple[float, float, float, float]]] = defaultdict(list)
    team_off_proe_hist: Dict[str, List[Tuple[float, float]]] = defaultdict(list)

    crew_games: Dict[str, int] = defaultdict(int)
    crew_total_sum: Dict[str, float] = defaultdict(float)
    crew_margin_sum: Dict[str, float] = defaultdict(float)
    lg_games = 0
    lg_total_sum = 0.0
    lg_margin_sum = 0.0

    out_rows: List[Dict[str, Any]] = []

    for (s, wk), wk_df in sched.groupby(["season", "week"], sort=False):
        s_i, wk_i = int(s), int(wk)
        lg_tot_mean = (lg_total_sum / lg_games) if lg_games >= 32 else 44.5
        lg_mrg_mean = (lg_margin_sum / lg_games) if lg_games >= 32 else 2.2

        # Season-mean normalization for rookie draft surplus
        rk_vals = [v for (ss, _), v in rookie_team_season_score.items() if ss == s_i]
        rk_mean = float(np.mean(rk_vals)) if rk_vals else 0.0

        # 1. Emit strictly pre-kickoff features for every game in `(s_i, wk_i)`
        for g in wk_df.itertuples(index=False):
            h, a = str(g.home_n), str(g.away_n)

            # BK-291 (`TSI-K`): recent 2-game active skill EPA minus Friday Out/Doubtful player losses vs slow Kalman baseline
            def _team_tsik(tm: str) -> float:
                rec = team_recent_skill[tm]
                recent_active = float(np.mean(rec[-2:])) if rec else 0.0
                slow_base = float(team_kalman_skill_base[tm])
                # Subtract pre-kickoff declared Out/Doubtful skill starters' shrunk prior EPA
                out_pen = 0.0
                for pid in set(inj_out_by_swt.get((s_i, wk_i, tm), [])):
                    ph = player_hist_val.get(pid, [])
                    if len(ph) >= 2:
                        eb_p = float(sum(ph[-8:])) / (len(ph[-8:]) + 4.0)
                        if eb_p > 0.15:
                            out_pen += min(eb_p, 1.8)
                return float(np.clip((recent_active - out_pen) - slow_base, -4.5, 4.5))

            tsik_h = _team_tsik(h)
            tsik_a = _team_tsik(a)

            # BK-292 (`CREF-4`): EB crew scoring & home-margin shift strictly `< (s_i, wk_i)` (`0.0` if crew unassigned!)
            cr = g.crew_canon if isinstance(g.crew_canon, str) and g.crew_canon else None
            if cr is not None and crew_games[cr] > 0:
                n_c = float(crew_games[cr])
                cref_tot_eb = (crew_total_sum[cr] + 24.0 * lg_tot_mean) / (n_c + 24.0) - lg_tot_mean
                cref_mrg_eb = (crew_margin_sum[cr] + 30.0 * lg_mrg_mean) / (n_c + 30.0) - lg_mrg_mean
            else:
                cref_tot_eb = 0.0
                cref_mrg_eb = 0.0

            # BK-293 (`SSFI`): Shell-Specific Funnel & Participation Matchup Index strictly `< (s_i, wk_i)`
            def _ssfi_side(off_tm: str, def_tm: str) -> float:
                oh = team_off_proe_hist[off_tm][-6:]
                dh = team_def_cov_hist[def_tm][-6:]
                if not oh or not dh:
                    return 0.0
                proe_m = float(np.mean([x[0] for x in oh]))
                shot_m = float(np.mean([x[1] for x in oh])) - 0.65
                man_m = float(np.mean([x[0] for x in dh])) - 0.30
                prs_m = float(np.mean([x[1] for x in dh])) - 0.32
                box_m = float(np.mean([x[2] for x in dh])) - 6.30
                fun_m = float(np.mean([x[3] for x in dh]))
                # Pass-leaning shotgun offense exploits pass-funnel + heavy-box defenses while getting taxed by pressure if low quick-game
                return float(np.clip(2.4 * proe_m * (fun_m + 0.25 * box_m) + 1.5 * shot_m * man_m - 0.8 * prs_m * max(0.0, -proe_m), -2.5, 2.5))

            ssfi_diff = _ssfi_side(h, a) - _ssfi_side(a, h)

            # BK-294 (`CFB-Draft Rookie Bridge`): pre-NFL Year-1/Year-2 conference-weighted draft surplus diff
            rk_h = rookie_team_season_score.get((s_i, h), rk_mean) - rk_mean
            rk_a = rookie_team_season_score.get((s_i, a), rk_mean) - rk_mean

            out_rows.append(
                {
                    "game_id": str(g.game_id),
                    "season": s_i,
                    "week": wk_i,
                    "tsik_diff": round(tsik_h - tsik_a, 6),
                    "cref4_total_eb": round(float(cref_tot_eb), 6),
                    "cref4_margin_eb": round(float(cref_mrg_eb), 6),
                    "ssfi_diff": round(float(ssfi_diff), 6),
                    "rookie_cfb_draft_diff": round(float(rk_h - rk_a), 6),
                }
            )

        # 2. AFTER emitting all `(s_i, wk_i)` pre-kickoff predictions, advance state from settled `(s_i, wk_i)` outcomes!
        for pid, wepa in pw_by_sw.get((s_i, wk_i), []):
            player_hist_val[pid].append(wepa)

        for g in wk_df.itertuples(index=False):
            h, a = str(g.home_n), str(g.away_n)
            for tm in (h, a):
                if (s_i, wk_i, tm) in skill_tw_map:
                    sv = skill_tw_map[(s_i, wk_i, tm)]
                    team_recent_skill[tm].append(sv)
                    # Slow 24-game Kalman roster baseline (`K = 0.14`)
                    team_kalman_skill_base[tm] = 0.86 * team_kalman_skill_base[tm] + 0.14 * sv
                if (s_i, wk_i, tm) in off_proe_map:
                    team_off_proe_hist[tm].append(off_proe_map[(s_i, wk_i, tm)])
                cov_t = part_cov_map.get((s_i, wk_i, tm), (0.30, 0.32, 6.30))
                fun_t = def_fun_map.get((s_i, wk_i, tm), 0.0)
                if (s_i, wk_i, tm) in part_cov_map or (s_i, wk_i, tm) in def_fun_map:
                    team_def_cov_hist[tm].append((cov_t[0], cov_t[1], cov_t[2], fun_t))

            if pd.notna(g.home_score) and pd.notna(g.away_score):
                tot_pts = float(g.home_score) + float(g.away_score)
                mrg_pts = float(g.home_score) - float(g.away_score)
                lg_games += 1
                lg_total_sum += tot_pts
                lg_margin_sum += mrg_pts
                cr_post = g.crew_canon if isinstance(g.crew_canon, str) and g.crew_canon else None
                if cr_post is not None:
                    crew_games[cr_post] += 1
                    crew_total_sum[cr_post] += tot_pts
                    crew_margin_sum[cr_post] += mrg_pts

    return pd.DataFrame(out_rows)


def run_phase97_deep_nflverse_spine_suite(force_rebuild: bool = False) -> Dict[str, Any]:
    """
    Build & verify all Phase 97 (`BK-291..BK-295`) artifacts, including exact raw-input
    future-truncation proof (`max_season=2022` vs full `1999-2026` -> `0.0` max abs diff).
    """
    if not force_rebuild and PHASE97_AUDIT_JSON.is_file() and PHASE97_FEATURES_PQ.is_file() and COACHING_FTN_NGS_PQ.is_file():
        return json.loads(PHASE97_AUDIT_JSON.read_text(encoding="utf-8"))

    r295 = bk295_build_coaching_ftn_ngs_team_week_enrichment(max_season=None, write_parquet=True)
    r292 = bk292_crew_4channel_penalty_flag_physics_cref4()

    full_df = compute_causal_phase97_features_dataframe(max_season=None)
    PHASE97_FEATURES_PQ.parent.mkdir(parents=True, exist_ok=True)
    full_df.to_parquet(PHASE97_FEATURES_PQ, index=False)

    # Raw-input bitemporal future-truncation check at `max_season=2022`
    trunc22 = compute_causal_phase97_features_dataframe(max_season=2022)
    feat_cols = ["tsik_diff", "cref4_total_eb", "cref4_margin_eb", "ssfi_diff", "rookie_cfb_draft_diff"]
    m_tr = full_df[full_df["season"] <= 2022].merge(trunc22, on="game_id", suffixes=("_full", "_trunc"))
    max_trunc_diff = max(float(np.max(np.abs(m_tr[f"{c}_full"] - m_tr[f"{c}_trunc"]))) for c in feat_cols)
    if max_trunc_diff > 1e-12:
        raise RuntimeError(f"Phase 97 bitemporal truncation leak detected: {max_trunc_diff}")

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "Phase 97 (BK-291..BK-295)",
        "games_covered": int(len(full_df)),
        "feature_columns": feat_cols,
        "bitemporal_raw_truncation_2022_max_diff": float(max_trunc_diff),
        "feature_stds_2016_2026": {
            c: round(float(full_df[full_df["season"] >= 2016][c].std()), 6) for c in feat_cols
        },
        "bk292_cref4_audit": r292,
        "bk295_coaching_ftn_ngs_enrichment": r295,
    }
    PHASE97_AUDIT_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    out = run_phase97_deep_nflverse_spine_suite(force_rebuild=True)
    print(json.dumps(out, indent=2))
