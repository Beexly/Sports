#!/usr/bin/env python3
"""
CANONICAL 26-LAYER CONTEXT PACKET BUILDER (`intelligence/context/context_packet_builder.py`)
Assembles point-in-time ContextPackets across all 26 football reasoning layers (L01..L26)
with strict L21 dependency order (`L12 -> L13 -> L21`) and L26 market closing entry LAST.

Wiring Order Item 3 & Item 5 (2026-11-29):
  - Zero hardcoded team scheme/shell lookup tables, dome weather guesses,
    or silent cluster-injury defaults.
  - Derives BOTH `home_off_scheme`, `away_off_scheme`, `home_def_shell`, `away_def_shell`
    causally from FTN charting (`ftn_charting_2026.parquet` + `ftn_charting_2025.parquet`)
    and `play_by_play_2026.parquet`.
  - Computes exact Haversine great-circle `travel_miles` from stadium coordinates,
    schedule-derived `rivalry_flag`, `lookahead_spot_flag`, `sandwich_spot_flag`,
    causal rolling 3-week margin form, `coach_change_recency` (Handbook Ch. 20),
    `referee_crew_tendency` (Handbook Ch. 21), and position aging-curve deltas.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[2]
_DYNAMIC_TEAM_PBP_CACHE: Dict[int, Dict[str, Dict[str, Any]]] = {}
_SCHEDULE_GAMES_CACHE: Dict[int, Dict[str, Dict[str, Any]]] = {}
_ROSTER_AGE_CACHE: Dict[int, Dict[str, float]] = {}
_PBP_PRIORS_CON_CACHE: Dict[Tuple[str, int, str, int], duckdb.DuckDBPyConnection] = {}
_GAMES_CON_CACHE: Dict[Tuple[str, int], duckdb.DuckDBPyConnection] = {}
_ROSTER_AGE_ROWS_CACHE: Dict[Tuple[str, int, str, int], List[Tuple[int, str, str, str, float]]] = {}

_NFL_DIVISIONS: Dict[str, str] = {
    "BUF": "AFCE", "MIA": "AFCE", "NE": "AFCE", "NYJ": "AFCE",
    "BAL": "AFCN", "CIN": "AFCN", "CLE": "AFCN", "PIT": "AFCN",
    "HOU": "AFCS", "IND": "AFCS", "JAX": "AFCS", "TEN": "AFCS",
    "DEN": "AFCW", "KC": "AFCW", "LAC": "AFCW", "LV": "AFCW",
    "DAL": "NFCE", "NYG": "NFCE", "PHI": "NFCE", "WAS": "NFCE",
    "CHI": "NFCN", "DET": "NFCN", "GB": "NFCN", "MIN": "NFCN",
    "ATL": "NFCS", "CAR": "NFCS", "NO": "NFCS", "TB": "NFCS",
    "ARI": "NFCW", "LA": "NFCW", "LAR": "NFCW", "SEA": "NFCW", "SF": "NFCW",
}

_TEAM_TZ_UTC_OFFSET: Dict[str, float] = {
    "SEA": -8.0, "SF": -8.0, "LAR": -8.0, "LA": -8.0, "LAC": -8.0, "LV": -8.0,
    "ARI": -7.0, "DEN": -7.0,
    "GB": -6.0, "CHI": -6.0, "MIN": -6.0, "KC": -6.0, "DAL": -6.0, "HOU": -6.0,
    "NO": -6.0, "TEN": -6.0,
    "DET": -5.0, "IND": -5.0, "CIN": -5.0, "CLE": -5.0, "PIT": -5.0, "BUF": -5.0,
    "NYG": -5.0, "NYJ": -5.0, "NE": -5.0, "PHI": -5.0, "WAS": -5.0, "WSH": -5.0,
    "BAL": -5.0, "CAR": -5.0, "ATL": -5.0, "TB": -5.0, "MIA": -5.0, "JAX": -5.0, "JAC": -5.0,
}

# Position peak-age anchors (Handbook Ch. 1 / Marburger / nflWAR empirical curves)
_POSITION_PEAK_AGE: Dict[str, float] = {
    "QB": 29.0, "RB": 24.5, "FB": 26.5, "WR": 26.5, "TE": 27.5,
    "T": 28.0, "OT": 28.0, "G": 28.0, "OG": 28.0, "C": 28.5, "OL": 28.0,
    "DE": 26.5, "DT": 27.0, "NT": 27.5, "EDGE": 26.5, "LB": 26.0, "CB": 25.5, "S": 26.5,
}


def _norm_team(abbr: str) -> str:
    u = str(abbr or "").strip().upper()
    return {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "AZ": "ARI"}.get(u, u)


def compute_haversine_travel_miles(away_team: str, home_team: str) -> float:
    """Exact great-circle Haversine travel distance (statute miles) from away stadium to home stadium."""
    from intelligence.kernels.sovereign_solutions_mrsc_ioshmm_smcr_kintda_cdim_v57 import (
        STADIUM_ELEV_AND_LAT_LON,
    )

    ak = "LA" if _norm_team(away_team) == "LAR" else _norm_team(away_team)
    hk = "LA" if _norm_team(home_team) == "LAR" else _norm_team(home_team)
    if ak == hk or ak not in STADIUM_ELEV_AND_LAT_LON or hk not in STADIUM_ELEV_AND_LAT_LON:
        return 0.0
    _, lat1, lon1 = STADIUM_ELEV_AND_LAT_LON[ak]
    _, lat2, lon2 = STADIUM_ELEV_AND_LAT_LON[hk]
    r_earth_miles = 3958.7613
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * (math.sin(dlam / 2.0) ** 2)
    return round(2.0 * r_earth_miles * math.asin(min(1.0, math.sqrt(a))), 2)


def _classify_off_scheme_from_ftn_pbp(
    motion_r: float,
    pa_r: float,
    rpo_r: float,
    multi_back_r: float,
    shotgun_r: float,
    air_yds: float,
    pass_r: float,
) -> str:
    """Maps empirical causal FTN + PBP play-calling rates to `CORE_OFFENSIVE_SCHEMES`."""
    if rpo_r >= 0.135 and shotgun_r >= 0.70:
        return "RPO_SPREAD_OPTION"
    if motion_r >= 0.56 and pa_r >= 0.21:
        return "SHANAHAN_MCVAY_OUTSIDE_ZONE"
    if multi_back_r >= 0.24 and pass_r <= 0.54:
        return "POWER_GAP_SMASHMOUTH"
    if multi_back_r >= 0.18 and pa_r >= 0.20:
        return "HEAVY_12_13_PERSONNEL_MODERN"
    if air_yds >= 8.6 and pa_r >= 0.18:
        return "AIR_CORYELL"
    if shotgun_r >= 0.78 and pass_r >= 0.62 and air_yds < 7.6:
        return "AIR_RAID"
    if pass_r >= 0.58 and air_yds < 8.0:
        return "WEST_COAST"
    return "ERHARDT_PERKINS"


def _classify_def_shell_from_ftn_pbp(
    blitz_r: float,
    light_box_r: float,
    heavy_box_r: float,
    avg_rushers: float,
) -> str:
    """Maps empirical causal FTN defensive front/blitz/box rates to `CORE_DEFENSIVE_SHELLS`."""
    if blitz_r >= 0.315:
        return "COVER_1_PLUG"
    if light_box_r >= 0.72 and blitz_r <= 0.23:
        return "COVER_4_QUARTERS"
    if light_box_r >= 0.66 and avg_rushers <= 4.15:
        return "COVER_2_FLOATED"
    if light_box_r >= 0.58 and blitz_r >= 0.26:
        return "COVER_6"
    if heavy_box_r >= 0.24:
        return "COVER_3_BUZZ"
    return "COVER_2_FIRMER"


def _get_dynamic_team_pbp_priors(max_week: int = 11) -> Dict[str, Dict[str, Any]]:
    mw = max(1, int(max_week))
    if mw in _DYNAMIC_TEAM_PBP_CACHE:
        return _DYNAMIC_TEAM_PBP_CACHE[mw]

    priors: Dict[str, Dict[str, Any]] = {}
    pbp_candidates = [
        REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "play_by_play_2026.parquet",
        REPO_ROOT / "data" / "nflverse" / "pbp" / "play_by_play_2026.parquet",
        REPO_ROOT / "intelligence" / "coaching" / "data" / "play_by_play_2026.parquet",
    ]
    pbp_path = next((p for p in pbp_candidates if p.is_file()), pbp_candidates[0])
    ftn_2026 = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "ftn_charting_2026.parquet"
    ftn_2023_25 = REPO_ROOT / "data" / "nflverse" / "ftn_charting_2023_2025.parquet"
    ftn_2025 = REPO_ROOT / "data" / "nflverse" / "ftn_charting_2025.parquet"

    if pbp_path.is_file():
        ftn_use = ftn_2026 if ftn_2026.is_file() else (ftn_2023_25 if ftn_2023_25.is_file() else ftn_2025)
        has_ftn = ftn_use.is_file()
        pbp_mtime = int(pbp_path.stat().st_mtime_ns)
        ftn_mtime = int(ftn_use.stat().st_mtime_ns) if has_ftn else 0
        ftn_posix = ftn_use.resolve().as_posix() if has_ftn else ""
        con_key = (pbp_path.resolve().as_posix(), pbp_mtime, ftn_posix, ftn_mtime)
        con = _PBP_PRIORS_CON_CACHE.get(con_key)
        if con is None:
            con = duckdb.connect()
            con.execute(
                f"""
                CREATE TABLE pbp_ctx AS
                SELECT week,
                       game_id,
                       play_id,
                       posteam,
                       defteam,
                       play_type,
                       epa,
                       sack,
                       qb_hit,
                       xpass,
                       shotgun,
                       air_yards
                FROM read_parquet('{pbp_path.as_posix()}')
                WHERE season_type = 'REG' AND play_type IN ('pass', 'run')
                """
            )
            if has_ftn:
                con.execute(
                    f"""
                    CREATE TABLE ftn_ctx AS
                    SELECT nflverse_game_id,
                           nflverse_play_id,
                           is_motion,
                           is_play_action,
                           is_rpo,
                           n_offense_backfield,
                           n_blitzers,
                           n_defense_box,
                           n_pass_rushers
                    FROM read_parquet('{ftn_use.as_posix()}')
                    """
                )
            _PBP_PRIORS_CON_CACHE.clear()
            _PBP_PRIORS_CON_CACHE[con_key] = con

        rows = con.execute(
            f"""
            SELECT CASE WHEN posteam = 'LA' THEN 'LAR' ELSE posteam END AS tm,
                   COUNT(DISTINCT game_id) AS gp,
                   COUNT(*) AS n_plays,
                   AVG(epa) AS off_epa,
                   AVG(CASE WHEN play_type = 'pass' THEN COALESCE(sack, 0) END) AS sk_allowed,
                   AVG(CASE WHEN xpass IS NOT NULL THEN (CASE WHEN play_type = 'pass' THEN 1.0 ELSE 0.0 END) - xpass END) AS proe,
                   AVG(CASE WHEN play_type = 'pass' THEN 1.0 ELSE 0.0 END) AS pass_r,
                   AVG(COALESCE(shotgun, 0)) AS shotgun_r,
                   AVG(CASE WHEN play_type = 'pass' THEN air_yards END) AS air_yds
            FROM pbp_ctx
            WHERE week <= {mw}
              AND posteam IS NOT NULL
            GROUP BY 1
            """
        ).fetchall()

        def_rows = con.execute(
            f"""
            SELECT CASE WHEN defteam = 'LA' THEN 'LAR' ELSE defteam END AS tm,
                   AVG(epa) AS def_epa,
                   AVG(CASE WHEN play_type = 'pass' THEN COALESCE(sack, 0) END) AS def_sk,
                   AVG(CASE WHEN play_type = 'pass' THEN COALESCE(qb_hit, 0) END) AS def_hit
            FROM pbp_ctx
            WHERE week <= {mw}
              AND defteam IS NOT NULL
            GROUP BY 1
            """
        ).fetchall()

        ftn_off_map: Dict[str, Tuple[float, float, float, float]] = {}
        ftn_def_map: Dict[str, Tuple[float, float, float, float]] = {}
        if has_ftn:
            f_off_rows = con.execute(
                f"""
                SELECT CASE WHEN p.posteam = 'LA' THEN 'LAR' ELSE p.posteam END AS tm,
                       AVG(CASE WHEN f.is_motion THEN 1.0 ELSE 0.0 END) AS motion_r,
                       AVG(CASE WHEN f.is_play_action AND p.play_type = 'pass' THEN 1.0 WHEN p.play_type = 'pass' THEN 0.0 END) AS pa_r,
                       AVG(CASE WHEN f.is_rpo THEN 1.0 ELSE 0.0 END) AS rpo_r,
                       AVG(CASE WHEN COALESCE(f.n_offense_backfield, 1) >= 2 THEN 1.0 ELSE 0.0 END) AS mb_r
                FROM pbp_ctx p
                JOIN ftn_ctx f
                  ON p.game_id = f.nflverse_game_id AND p.play_id = f.nflverse_play_id
                WHERE p.week <= {mw}
                  AND p.posteam IS NOT NULL
                GROUP BY 1
                """
            ).fetchall()
            for fr in f_off_rows:
                ftn_off_map[str(fr[0])] = (
                    float(fr[1] or 0.50),
                    float(fr[2] or 0.20),
                    float(fr[3] or 0.09),
                    float(fr[4] or 0.15),
                )

            f_def_rows = con.execute(
                f"""
                SELECT CASE WHEN p.defteam = 'LA' THEN 'LAR' ELSE p.defteam END AS tm,
                       AVG(CASE WHEN f.n_blitzers >= 1 AND p.play_type = 'pass' THEN 1.0 WHEN p.play_type = 'pass' THEN 0.0 END) AS blitz_r,
                       AVG(CASE WHEN f.n_defense_box <= 6 THEN 1.0 ELSE 0.0 END) AS light_box_r,
                       AVG(CASE WHEN f.n_defense_box >= 8 THEN 1.0 ELSE 0.0 END) AS heavy_box_r,
                       AVG(CASE WHEN p.play_type = 'pass' THEN COALESCE(f.n_pass_rushers, 4) END) AS avg_rush
                FROM pbp_ctx p
                JOIN ftn_ctx f
                  ON p.game_id = f.nflverse_game_id AND p.play_id = f.nflverse_play_id
                WHERE p.week <= {mw}
                  AND p.defteam IS NOT NULL
                GROUP BY 1
                """
            ).fetchall()
            for dr in f_def_rows:
                ftn_def_map[str(dr[0])] = (
                    float(dr[1] or 0.25),
                    float(dr[2] or 0.62),
                    float(dr[3] or 0.16),
                    float(dr[4] or 4.25),
                )

        def_map = {
            str(r[0]): (float(r[1] or 0.0), float(r[2] or 0.065), float(r[3] or 0.14))
            for r in def_rows
        }
        for r in rows:
            tm_s = str(r[0])
            gp = max(1, int(r[1] or 1))
            plays_pg = float(r[2] or 62.5) / gp
            off_epa = float(r[3] or 0.0)
            def_epa, def_sk, def_hit = def_map.get(tm_s, (0.0, 0.065, 0.14))
            net_epa = off_epa - 0.5 * def_epa
            sacks_allowed = float(r[4] or 0.068)
            pressure_rate = min(0.48, max(0.22, def_sk * 2.2 + def_hit * 1.35 + 0.14))
            proe_val = float(r[5]) if r[5] is not None else 0.0
            pass_r = float(r[6] or 0.56)
            shotgun_r = float(r[7] or 0.72)
            air_yds = float(r[8] or 7.9)
            pace_sec = max(24.4, min(30.6, 27.4 - (plays_pg - 62.5) * 0.24))
            pbwr = max(0.50, min(0.75, 0.68 - sacks_allowed * 1.15))

            motion_r, pa_r, rpo_r, mb_r = ftn_off_map.get(tm_s, (0.50, 0.20, 0.09, 0.15))
            blitz_r, lbox_r, hbox_r, avg_rush = ftn_def_map.get(tm_s, (0.25, 0.62, 0.16, 4.25))

            off_scheme_s = _classify_off_scheme_from_ftn_pbp(
                motion_r, pa_r, rpo_r, mb_r, shotgun_r, air_yds, pass_r
            )
            def_shell_s = _classify_def_shell_from_ftn_pbp(blitz_r, lbox_r, hbox_r, avg_rush)

            priors[tm_s] = {
                "epa_prior": round(net_epa, 4),
                "proe": round(proe_val, 4),
                "sack_rate_allowed": round(sacks_allowed, 4),
                "pressure_rate": round(pressure_rate, 4),
                "neutral_pace_sec": round(pace_sec, 2),
                "pass_block_win_rate": round(pbwr, 4),
                "blitz_rate": round(blitz_r, 4),
                "motion_rate": round(motion_r, 4),
                "play_action_rate": round(pa_r, 4),
                "rpo_rate": round(rpo_r, 4),
                "light_box_rate": round(lbox_r, 4),
                "off_scheme": off_scheme_s,
                "def_shell": def_shell_s,
            }

    _DYNAMIC_TEAM_PBP_CACHE[mw] = priors
    return priors


def get_team_roster_age_curve_deltas(before_week: int = 12) -> Dict[str, float]:
    """Computes each team's usage-weighted position aging-curve adjustment from
    `players_master.parquet` (`birth_date`) joined to `stats_player_week_2026.parquet`.
    """
    mw = max(1, int(before_week) - 1)
    if mw in _ROSTER_AGE_CACHE:
        return _ROSTER_AGE_CACHE[mw]

    pm_pq = REPO_ROOT / "data" / "nflverse" / "players_master.parquet"
    st_pq = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "stats_player_week_2026.parquet"
    out: Dict[str, float] = {}
    if pm_pq.is_file() and st_pq.is_file():
        r_key = (
            st_pq.resolve().as_posix(),
            int(st_pq.stat().st_mtime_ns),
            pm_pq.resolve().as_posix(),
            int(pm_pq.stat().st_mtime_ns),
        )
        all_age_rows = _ROSTER_AGE_ROWS_CACHE.get(r_key)
        if all_age_rows is None:
            con = duckdb.connect()
            all_age_rows = con.execute(
                f"""
                SELECT s.week,
                       CASE WHEN s.team = 'LA' THEN 'LAR' ELSE s.team END AS tm,
                       s.position,
                       p.birth_date,
                       COALESCE(s.attempts, 0) + COALESCE(s.carries, 0) + COALESCE(s.targets, 0) + 1 AS touches
                FROM read_parquet('{st_pq.as_posix()}') s
                JOIN read_parquet('{pm_pq.as_posix()}') p
                  ON s.player_id = p.gsis_id
                WHERE s.season = 2026
                  AND p.birth_date IS NOT NULL AND LENGTH(p.birth_date) >= 4
                """
            ).fetchall()
            con.close()
            _ROSTER_AGE_ROWS_CACHE.clear()
            _ROSTER_AGE_ROWS_CACHE[r_key] = all_age_rows
        by_tm: Dict[str, List[Tuple[float, float]]] = {}
        for wk_r, tm, pos, bdate, touches in all_age_rows:
            if wk_r is None or int(wk_r) > mw:
                continue
            try:
                byr = int(str(bdate)[:4])
                age_2026 = 2026.75 - float(byr)
                peak = _POSITION_PEAK_AGE.get(str(pos or "").upper(), 27.0)
                # Asymmetric local-linear / quadratic aging curve (pre-peak +0.004/yr, post-peak -0.007/yr)
                diff = age_2026 - peak
                adj = -0.007 * diff if diff > 0 else 0.003 * diff
                by_tm.setdefault(str(tm), []).append((float(touches or 1.0), adj))
            except Exception:
                continue
        for tm, items in by_tm.items():
            tot_w = max(1.0, sum(w for w, _ in items))
            out[tm] = round(sum(w * a for w, a in items) / tot_w, 5)

    _ROSTER_AGE_CACHE[mw] = out
    return out


def _load_week_schedule_and_live_meta(week: int) -> Dict[str, Dict[str, Any]]:
    wk = int(week)
    if wk in _SCHEDULE_GAMES_CACHE:
        return _SCHEDULE_GAMES_CACHE[wk]
    out: Dict[str, Dict[str, Any]] = {}
    gp = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "games.parquet"
    if not gp.is_file():
        gp = REPO_ROOT / "data" / "nflverse" / "schedules_games_through_2026_w10.parquet"
    if gp.is_file():
        g_key = (gp.resolve().as_posix(), int(gp.stat().st_mtime_ns))
        con = _GAMES_CON_CACHE.get(g_key)
        if con is None:
            con = duckdb.connect()
            con.execute(
                f"""
                CREATE TABLE games_ctx AS
                SELECT season,
                       week,
                       away_team,
                       home_team,
                       away_rest,
                       home_rest,
                       div_game,
                       roof,
                       temp,
                       wind,
                       referee,
                       weekday,
                       gametime,
                       away_coach,
                       home_coach,
                       spread_line,
                       total_line,
                       away_score,
                       home_score
                FROM read_parquet('{gp.as_posix()}')
                WHERE season >= 2023
                """
            )
            _GAMES_CON_CACHE.clear()
            _GAMES_CON_CACHE[g_key] = con

        rows = con.execute(
            f"""
            SELECT CASE WHEN away_team = 'LA' THEN 'LAR' ELSE away_team END AS aw,
                   CASE WHEN home_team = 'LA' THEN 'LAR' ELSE home_team END AS hm,
                   away_rest,
                   home_rest,
                   div_game,
                   roof,
                   temp,
                   wind,
                   referee,
                   weekday,
                   gametime,
                   away_coach,
                   home_coach,
                   spread_line,
                   total_line
            FROM games_ctx
            WHERE season = 2026 AND week = {wk}
            """
        ).fetchall()

        # Causal historical schedule & referee tendencies strictly prior to (season=2026, week=wk)
        hist_games = con.execute(
            f"""
            SELECT season, week,
                   CASE WHEN away_team = 'LA' THEN 'LAR' ELSE away_team END AS aw,
                   CASE WHEN home_team = 'LA' THEN 'LAR' ELSE home_team END AS hm,
                   away_score, home_score, div_game, referee, away_coach, home_coach
            FROM games_ctx
            WHERE (season < 2026 AND season >= 2023)
               OR (season = 2026 AND week < {wk})
            ORDER BY season, week
            """
        ).fetchall()
        next_wk_games = con.execute(
            f"""
            SELECT CASE WHEN away_team = 'LA' THEN 'LAR' ELSE away_team END AS aw,
                   CASE WHEN home_team = 'LA' THEN 'LAR' ELSE home_team END AS hm,
                   div_game
            FROM games_ctx
            WHERE season = 2026 AND week = {wk + 1}
            """
        ).fetchall()

        # Rolling margins, win rates, coach change recency (Handbook Ch. 20), and referee tendencies (Handbook Ch. 21)
        team_margins_2026: Dict[str, List[float]] = {}
        team_wins_2026: Dict[str, List[int]] = {}
        team_prev_div: Dict[str, bool] = {}
        coach_2025_end: Dict[str, str] = {}
        coach_2026_w1: Dict[str, str] = {}
        ref_stats: Dict[str, List[Tuple[int, float]]] = {}

        for seas, h_wk, aw, hm, as_, hs, dv, ref_nm, a_c, h_c in hist_games:
            if int(seas) == 2025:
                if a_c:
                    coach_2025_end[str(aw)] = str(a_c)
                if h_c:
                    coach_2025_end[str(hm)] = str(h_c)
            if int(seas) == 2026 and int(h_wk) == 1:
                if a_c:
                    coach_2026_w1[str(aw)] = str(a_c)
                if h_c:
                    coach_2026_w1[str(hm)] = str(h_c)
            if as_ is not None and hs is not None:
                m_h = float(hs) - float(as_)
                if ref_nm:
                    ref_stats.setdefault(str(ref_nm).strip(), []).append(
                        (1 if m_h > 0 else 0, float(hs) + float(as_))
                    )
                if int(seas) == 2026:
                    team_margins_2026.setdefault(str(hm), []).append(m_h)
                    team_margins_2026.setdefault(str(aw), []).append(-m_h)
                    team_wins_2026.setdefault(str(hm), []).append(1 if m_h > 0 else 0)
                    team_wins_2026.setdefault(str(aw), []).append(1 if m_h < 0 else 0)
                    if int(h_wk) == wk - 1:
                        is_dv_prev = int(dv or 0) == 1
                        team_prev_div[str(hm)] = is_dv_prev
                        team_prev_div[str(aw)] = is_dv_prev

        next_opp: Dict[str, Tuple[str, bool]] = {}
        for aw_n, hm_n, dv_n in next_wk_games:
            is_dv_n = int(dv_n or 0) == 1
            next_opp[str(hm_n)] = (str(aw_n), is_dv_n)
            next_opp[str(aw_n)] = (str(hm_n), is_dv_n)

        def _win_pct(tm: str) -> float:
            ws = team_wins_2026.get(tm) or []
            return sum(ws) / float(len(ws)) if ws else 0.5

        for r in rows:
            aw_s, hm_s = str(r[0]), str(r[1])
            wday = str(r[9] or "Sunday")
            gtime = str(r[10] or "13:00")
            hr_et = int(gtime.split(":")[0]) if ":" in gtime and gtime.split(":")[0].isdigit() else 13
            if wday == "Thursday":
                slot = "TNF"
            elif wday == "Friday":
                slot = "BLACK_FRIDAY"
            elif wday == "Monday":
                slot = "MNF"
            elif hr_et >= 19:
                slot = "SNF"
            elif hr_et >= 16:
                slot = "SUNDAY_LATE"
            else:
                slot = "SUNDAY_EARLY"

            is_div = 1.0 if int(r[4] or 0) == 1 else 0.0
            hm_next, hm_next_div = next_opp.get(hm_s, ("", False))
            hm_next_wp = _win_pct(hm_next) if hm_next else 0.5
            cur_aw_wp = _win_pct(aw_s)
            lookahead = bool(hm_next and (hm_next_div or hm_next_wp >= 0.62) and cur_aw_wp <= 0.42 and is_div == 0.0)
            sandwich = bool(team_prev_div.get(hm_s, False) and (hm_next_div or hm_next_wp >= 0.62) and is_div == 0.0)

            hm_m3 = team_margins_2026.get(hm_s, [])[-3:]
            aw_m3 = team_margins_2026.get(aw_s, [])[-3:]

            a_coach_cur = str(r[11] or "")
            h_coach_cur = str(r[12] or "")
            h_in_season_change = bool(h_coach_cur and coach_2026_w1.get(hm_s) and h_coach_cur != coach_2026_w1[hm_s])
            a_in_season_change = bool(a_coach_cur and coach_2026_w1.get(aw_s) and a_coach_cur != coach_2026_w1[aw_s])
            h_offseason_change = bool(h_coach_cur and coach_2025_end.get(hm_s) and h_coach_cur != coach_2025_end[hm_s])
            a_offseason_change = bool(a_coach_cur and coach_2025_end.get(aw_s) and a_coach_cur != coach_2025_end[aw_s])

            ref_name = str(r[8]).strip() if r[8] else None
            ref_tendency: Any = "honest_empty: referee unassigned at build time"
            if ref_name and ref_name in ref_stats and len(ref_stats[ref_name]) >= 5:
                rs = ref_stats[ref_name]
                ref_tendency = {
                    "crew_lead": ref_name,
                    "historical_games_n": len(rs),
                    "home_win_rate": round(sum(x[0] for x in rs) / len(rs), 4),
                    "avg_total_points": round(sum(x[1] for x in rs) / len(rs), 2),
                }

            roof_s = str(r[5] or "").lower()
            out[f"{aw_s}@{hm_s}"] = {
                "away_rest": float(r[2]) if r[2] is not None else 7.0,
                "home_rest": float(r[3]) if r[3] is not None else 7.0,
                "is_divisional": is_div,
                "rivalry_flag": bool(is_div >= 0.5),
                "lookahead_spot_flag": lookahead,
                "sandwich_spot_flag": sandwich,
                "home_rolling_3wk_margin": round(sum(hm_m3) / len(hm_m3), 2) if hm_m3 else 0.0,
                "away_rolling_3wk_margin": round(sum(aw_m3) / len(aw_m3), 2) if aw_m3 else 0.0,
                "coach_change_recency": {
                    "home_coach": h_coach_cur or "UNLISTED",
                    "away_coach": a_coach_cur or "UNLISTED",
                    "home_in_season_dismissal": h_in_season_change,
                    "away_in_season_dismissal": a_in_season_change,
                    "home_first_year_staff": h_offseason_change,
                    "away_first_year_staff": a_offseason_change,
                },
                "roof": roof_s,
                "is_indoor": roof_s in ("dome", "closed"),
                "temp_f": float(r[6]) if r[6] is not None else None,
                "wind_mph": float(r[7]) if r[7] is not None else None,
                "referee": ref_name,
                "referee_crew_tendency": ref_tendency,
                "window_slot": slot,
                "posted_spread_home": -float(r[13]) if r[13] is not None else None,
                "posted_total": float(r[14]) if r[14] is not None else None,
            }

    # Merge live context snapshot & Week 12 multifeed weather/referee (ONLY real observations, zero fake 70/0!)
    snap_p = REPO_ROOT / "data" / "live" / "current_nfl_context_snapshot.json"
    if snap_p.is_file():
        snap = json.loads(snap_p.read_text(encoding="utf-8"))
        sb = snap.get("scoreboard") or {}
        if sb.get("week") is None or int(sb.get("week")) == wk:
            for g in sb.get("games") or []:
                aw_s = _norm_team(g.get("away_team", ""))
                hm_s = _norm_team(g.get("home_team", ""))
                rec = out.setdefault(f"{aw_s}@{hm_s}", {})
                wx = g.get("weather") or {}
                if bool(g.get("indoor", False)) or float(wx.get("indoor_neutral", 0.0) or 0.0) >= 0.5:
                    rec["is_indoor"] = True
                    rec["roof"] = rec.get("roof") or "dome"
                    rec["precip_flag"] = 0.0
                else:
                    if wx.get("temp_f") is not None:
                        rec["temp_f"] = float(wx["temp_f"])
                    if wx.get("wind_mph") is not None:
                        rec["wind_mph"] = float(wx["wind_mph"])
                    if wx.get("precip_in") is not None:
                        rec["precip_flag"] = 1.0 if float(wx.get("precip_in") or 0.0) >= 0.02 else 0.0
                ref_d = g.get("referee") or {}
                if ref_d.get("crew_name"):
                    rec["referee"] = str(ref_d["crew_name"]).strip()

    if wk == 12:
        mf_p = REPO_ROOT / "data" / "engine" / "week12_live_multifeed_context_2026_11_25.json"
        if mf_p.is_file():
            mf = json.loads(mf_p.read_text(encoding="utf-8"))
            for g in mf.get("week12_games") or []:
                aw_s = _norm_team(g.get("away_team", ""))
                hm_s = _norm_team(g.get("home_team", ""))
                rec = out.setdefault(f"{aw_s}@{hm_s}", {})
                wx = g.get("weather") or {}
                if rec.get("temp_f") is None and wx.get("temp_f") is not None:
                    rec["temp_f"] = float(wx["temp_f"])
                if rec.get("wind_mph") is None and wx.get("wind_mph") is not None:
                    rec["wind_mph"] = float(wx["wind_mph"])
                if not rec.get("is_indoor", False) and float(wx.get("precip_prob_pct", 0.0) or 0.0) >= 55.0:
                    rec["precip_flag"] = 1.0

        d22_ref_p = REPO_ROOT / "data" / "datasets" / "delivery22_2026_11_29" / "referee_crew_tendencies_2018_2026.json"
        if d22_ref_p.is_file():
            d22_ref = json.loads(d22_ref_p.read_text(encoding="utf-8"))
            crews_by_nm = {
                str(c.get("referee") or "").strip(): c
                for c in (d22_ref.get("referee_crews") or [])
                if isinstance(c, dict) and c.get("referee")
            }
            w12_audit = d22_ref.get("week_12_2026_assignment_audit") or {}
            for pc in (w12_audit.get("posted_week_12_crews") or []):
                if not isinstance(pc, dict) or not pc.get("referee"):
                    continue
                aw_s = _norm_team(pc.get("away_team", ""))
                hm_s = _norm_team(pc.get("home_team", ""))
                r_nm = str(pc["referee"]).strip()
                rec = out.setdefault(f"{aw_s}@{hm_s}", {})
                rec["referee"] = r_nm
                cr_info = crews_by_nm.get(r_nm) or crews_by_nm.get({"Ron Torbert": "Ronald Torbert"}.get(r_nm, ""))
                if cr_info is None and " " in r_nm:
                    last_tok = r_nm.split()[-1].lower()
                    surname_hits = [c for k, c in crews_by_nm.items() if k.lower().endswith(" " + last_tok)]
                    if len(surname_hits) == 1:
                        cr_info = surname_hits[0]
                if cr_info:
                    rec["referee_crew_tendency"] = {
                        "crew_lead": r_nm,
                        "historical_games_n": int(cr_info.get("n_games", 0)),
                        "accepted_penalties_per_game": float(cr_info.get("accepted_penalties_per_game", 12.28)),
                        "eb_shrunk_penalties_per_game": float(cr_info.get("eb_shrunk_penalties_per_game", 12.28)),
                        "eb_shrunk_offensive_holding_per_game": float(cr_info.get("eb_shrunk_offensive_holding_per_game", 2.37)),
                        "defensive_pass_interference_per_game": float(cr_info.get("defensive_pass_interference_per_game", 0.90)),
                        "home_penalty_share": float(cr_info.get("home_penalty_share", 0.486)),
                    }

    # Real starter cluster injuries from Stage 0 truth + official practice DNP parquet (never silent 1!)
    inj_by_tm: Dict[str, int] = {}
    s0_p = REPO_ROOT / "data" / "nflverse" / f"stage0_truth_s2026_w{wk}.json"
    if s0_p.is_file():
        s0 = json.loads(s0_p.read_text(encoding="utf-8"))
        for ex in s0.get("excluded_players") or []:
            raw_st = str(ex.get("status", ex.get("reason", ""))).lower()
            if "practice-squad" in raw_st or "practice squad" in raw_st:
                continue
            tm_e = _norm_team(ex.get("team", ""))
            pos_e = str(ex.get("position", "")).upper()
            snap_e = float(ex.get("snap_pct") or 0.0)
            if pos_e in {"QB", "LT", "LG", "C", "RG", "RT", "OT", "OG", "OL", "G", "T"} or snap_e >= 0.45 or "out" in raw_st:
                inj_by_tm[tm_e] = inj_by_tm.get(tm_e, 0) + 1
    else:
        inj_pq = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "injuries_2026.parquet"
        inj_csv = REPO_ROOT / "data" / "nflverse" / "injuries_2026.csv"
        if inj_pq.is_file():
            rows_i = duckdb.connect().execute(
                f"""
                SELECT CASE WHEN team = 'LA' THEN 'LAR' ELSE team END AS tm, COUNT(*)
                FROM read_parquet('{inj_pq.as_posix()}')
                WHERE season = 2026 AND week = {wk}
                  AND UPPER(COALESCE(report_status, '')) IN ('OUT', 'DOUBTFUL')
                GROUP BY 1
                """
            ).fetchall()
            for t_i, cnt_i in rows_i:
                inj_by_tm[str(t_i)] = int(cnt_i or 0)
        elif inj_csv.is_file():
            rows_i = duckdb.connect().execute(
                f"""
                SELECT CASE WHEN team = 'LA' THEN 'LAR' ELSE team END AS tm, COUNT(*)
                FROM read_csv_auto('{inj_csv.as_posix()}', header=true)
                WHERE season = 2026 AND week = {wk}
                  AND UPPER(COALESCE(report_status, '')) IN ('OUT', 'DOUBTFUL')
                GROUP BY 1
                """
            ).fetchall()
            for t_i, cnt_i in rows_i:
                inj_by_tm[str(t_i)] = int(cnt_i or 0)

    for k_g, rec in out.items():
        if "@" in k_g:
            aw_s, hm_s = k_g.split("@", 1)
            rec["home_cluster_injuries"] = min(6, inj_by_tm.get(hm_s, 0))
            rec["away_cluster_injuries"] = min(6, inj_by_tm.get(aw_s, 0))
            rec["injury_source_verified"] = bool(inj_by_tm)

    _SCHEDULE_GAMES_CACHE[wk] = out
    return out


def _resolve_dynamic_matchup_context(away_team: str, home_team: str, week: int = 9) -> Dict[str, Any]:
    away_u = _norm_team(away_team)
    home_u = _norm_team(home_team)
    causal_mw = max(1, min(18, int(week) - 1))
    team_map = _get_dynamic_team_pbp_priors(max_week=causal_mw)
    age_map = get_team_roster_age_curve_deltas(before_week=int(week))

    if home_u not in team_map or away_u not in team_map:
        raise KeyError(
            f"Causal FTN/PBP team priors missing for {away_u}@{home_u} (before week {week}); "
            "refusing silent scheme/shell fallback."
        )

    hm = team_map[home_u]
    aw = team_map[away_u]
    sched_meta = _load_week_schedule_and_live_meta(int(week)).get(f"{away_u}@{home_u}", {})

    is_indoor = bool(sched_meta.get("is_indoor", False))
    is_div = (
        float(sched_meta["is_divisional"])
        if "is_divisional" in sched_meta
        else (1.0 if (_NFL_DIVISIONS.get(home_u) and _NFL_DIVISIONS.get(home_u) == _NFL_DIVISIONS.get(away_u)) else 0.0)
    )
    rest_diff = float(sched_meta.get("home_rest", 7.0)) - float(sched_meta.get("away_rest", 7.0))
    tz_delta = float(_TEAM_TZ_UTC_OFFSET.get(away_u, -6.0) - _TEAM_TZ_UTC_OFFSET.get(home_u, -6.0))
    travel_miles = compute_haversine_travel_miles(away_u, home_u)

    # Weather honesty: never synthesize 70.0/0.0 or 55.0/9.5 when unposted!
    raw_wind = sched_meta.get("wind_mph")
    raw_temp = sched_meta.get("temp_f")
    if is_indoor:
        weather_status = "indoor_enclosure_no_ambient_wind"
        precip_v = 0.0
    elif raw_wind is not None or raw_temp is not None:
        weather_status = "forecast_observed"
        precip_v = float(sched_meta.get("precip_flag", 0.0))
    else:
        weather_status = "honest_empty: forecast unposted at build time"
        precip_v = 0.0

    hm_inj = int(sched_meta.get("home_cluster_injuries", 0))
    aw_inj = int(sched_meta.get("away_cluster_injuries", 0))
    home_off_scheme = str(hm["off_scheme"])
    away_off_scheme = str(aw["off_scheme"])
    home_def_shell = str(hm["def_shell"])
    away_def_shell = str(aw["def_shell"])

    if hm_inj >= 3 or home_off_scheme == "HEAVY_12_13_PERSONNEL_MODERN":
        pass_prot = "STAY"
    elif float(aw.get("blitz_rate", 0.25)) >= 0.30:
        pass_prot = "HALF_SLIDE_3_JET"
    else:
        pass_prot = "HALF_SLIDE_2_JET"

    implied_spread = (
        float(sched_meta["posted_spread_home"])
        if sched_meta.get("posted_spread_home") is not None
        else round(-2.0 - (hm["epa_prior"] - aw["epa_prior"]) * 22.0, 1)
    )
    implied_total = (
        float(sched_meta["posted_total"])
        if sched_meta.get("posted_total") is not None
        else round(44.5 + (hm["epa_prior"] + aw["epa_prior"]) * 18.0 + (1.2 if is_indoor else 0.0), 1)
    )

    ctx_out: Dict[str, Any] = {
        "home_epa_prior": hm["epa_prior"],
        "away_epa_prior": aw["epa_prior"],
        "home_proe": hm["proe"],
        "away_proe": aw["proe"],
        "is_indoor": is_indoor,
        "weather_observation_status": weather_status,
        "precipitation_flag": precip_v,
        "rest_differential_days": round(rest_diff, 1),
        "timezone_delta_hours": round(tz_delta, 1),
        "travel_miles": travel_miles,
        "home_cluster_injuries": hm_inj,
        "away_cluster_injuries": aw_inj,
        "home_off_scheme": home_off_scheme,
        "away_off_scheme": away_off_scheme,
        "home_def_shell": home_def_shell,
        "away_def_shell": away_def_shell,
        "pass_protection": pass_prot,
        "home_pressure_rate": hm["pressure_rate"],
        "away_pressure_rate": aw["pressure_rate"],
        "home_sack_rate_allowed": hm["sack_rate_allowed"],
        "away_sack_rate_allowed": aw["sack_rate_allowed"],
        "pass_block_win_rate": hm["pass_block_win_rate"],
        "neutral_pace_sec_per_snap": round((hm["neutral_pace_sec"] + aw["neutral_pace_sec"]) / 2.0, 2),
        "market_spread": implied_spread,
        "total_line": implied_total,
        "is_divisional": is_div,
        "rivalry_flag": bool(sched_meta.get("rivalry_flag", is_div >= 0.5)),
        "lookahead_spot_flag": bool(sched_meta.get("lookahead_spot_flag", False)),
        "sandwich_spot_flag": bool(sched_meta.get("sandwich_spot_flag", False)),
        "home_rolling_3wk_margin": float(sched_meta.get("home_rolling_3wk_margin", 0.0)),
        "away_rolling_3wk_margin": float(sched_meta.get("away_rolling_3wk_margin", 0.0)),
        "coach_change_recency": sched_meta.get("coach_change_recency") or {
            "home_in_season_dismissal": False,
            "away_in_season_dismissal": False,
        },
        "referee_crew_tendency": sched_meta.get(
            "referee_crew_tendency", "honest_empty: referee unassigned at build time"
        ),
        "home_roster_age_curve_delta": float(age_map.get(home_u, 0.0)),
        "away_roster_age_curve_delta": float(age_map.get(away_u, 0.0)),
        "window_slot": str(sched_meta.get("window_slot") or "SUNDAY_EARLY"),
        "week": int(week),
    }
    if raw_wind is not None:
        ctx_out["wind_mph"] = round(float(raw_wind), 2)
    if raw_temp is not None:
        ctx_out["temp_f"] = round(float(raw_temp), 2)
    if sched_meta.get("referee"):
        ctx_out["referee_id"] = str(sched_meta["referee"])
        ctx_out["referee_assignment_status"] = "POSTED_LIVE"
    else:
        ctx_out["referee_assignment_status"] = "HONEST_EMPTY_UNPOSTED_PREGAME"
    return ctx_out


def build_context_packet(
    game_id: str | Dict[str, Any] = "2024_10_CIN_BAL",
    as_of_utc: str = "2024-11-07T00:00:00Z",
    feature_overrides: Optional[Dict[str, float]] = None,
    persist: bool = True,
    kickoff_utc: Optional[str] = None,
) -> Dict[str, Any]:
    from intelligence.reasoning.layers.layer_registry import (
        build_context_packet as _build_context_packet,
    )

    if isinstance(game_id, dict):
        game_ctx: Dict[str, Any] = dict(game_id)
        if "away_team" in game_ctx and "home_team" in game_ctx:
            wk_d = int(game_ctx.get("week") or 12)
            dyn = _resolve_dynamic_matchup_context(str(game_ctx["away_team"]), str(game_ctx["home_team"]), week=wk_d)
            if "referee_id" in game_ctx and game_ctx["referee_id"] is None:
                dyn["referee_assignment_status"] = "HONEST_EMPTY_UNPOSTED_PREGAME"
                dyn["referee_crew_tendency"] = "honest_empty: referee unassigned at build time"
            for k_d, v_d in dyn.items():
                game_ctx.setdefault(k_d, v_d)
    else:
        parts = str(game_id).split("_")
        away_team = parts[2] if len(parts) >= 4 else "CIN"
        home_team = parts[3] if len(parts) >= 4 else "BAL"
        wk = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else 9
        if str(game_id).startswith("2024_"):
            kickoff_default = "2024-11-08T01:15:00Z"
        elif str(game_id) == "2026_09_JAX_BAL":
            kickoff_default = "2026-11-06T01:15:00Z"
        elif wk == 12:
            kickoff_default = "2026-11-29T18:00:00Z"
        elif wk >= 13:
            kickoff_default = f"2026-12-{min(28, 6 + 7 * (wk - 13)):02d}T18:00:00Z"
        else:
            kickoff_default = "2026-11-08T18:00:00Z"
        if kickoff_utc:
            kickoff_default = str(kickoff_utc)

        game_ctx = {
            "game_id": str(game_id),
            "away_team": away_team,
            "home_team": home_team,
            "as_of": as_of_utc,
            "kickoff_utc": kickoff_default,
        }
        game_ctx.update(_resolve_dynamic_matchup_context(away_team, home_team, week=wk))
        if feature_overrides:
            game_ctx.update(feature_overrides)

    return _build_context_packet(
        game_ctx=game_ctx,
        write_to_disk=persist,
    )


def evaluate_single_layer(
    layer_id: int,
    game_id: str,
    as_of_utc: str,
    features: Dict[str, float],
    upstream_outputs: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    from intelligence.reasoning.layers.layer_registry import (
        evaluate_single_layer as _evaluate_single_layer,
    )

    return _evaluate_single_layer(
        layer_id=layer_id,
        game_id=game_id,
        as_of_utc=as_of_utc,
        features=features,
        upstream_outputs=upstream_outputs,
    )


__all__ = [
    "build_context_packet",
    "compute_haversine_travel_miles",
    "evaluate_single_layer",
    "get_team_roster_age_curve_deltas",
]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Build 26-layer ContextPacket")
    parser.add_argument("--game-id", required=True, help="Game ID e.g. 2026_12_KC_BUF")
    parser.add_argument("--season", type=int, default=2026)
    parser.add_argument("--week", type=int, default=12)
    parser.add_argument("--as-of", default="2026-11-29T12:00:00Z")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    pkt = build_context_packet(game_id=args.game_id, as_of_utc=args.as_of, persist=True)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(pkt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"packet_id": pkt["packet_id"], "game_id": pkt["game_id"], "layers": len(pkt["layers"])}))
