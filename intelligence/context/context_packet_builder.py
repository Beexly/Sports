#!/usr/bin/env python3
"""
CANONICAL 26-LAYER CONTEXT PACKET BUILDER (`intelligence/context/context_packet_builder.py`)
Assembles point-in-time ContextPackets across all 26 football reasoning layers (L01..L26)
with strict L21 dependency order (`L12 -> L18 -> L21`) and L26 market closing entry LAST.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
_DYNAMIC_TEAM_PBP_CACHE: Dict[int, Dict[str, Dict[str, Any]]] = {}
_SCHEDULE_GAMES_CACHE: Dict[int, Dict[str, Dict[str, Any]]] = {}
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
_DOME_TEAMS = {"ATL", "ARI", "DAL", "DET", "HOU", "IND", "LAC", "LAR", "LA", "LV", "MIN", "NO"}
_TEAM_TZ_UTC_OFFSET: Dict[str, float] = {
    "SEA": -8.0, "SF": -8.0, "LAR": -8.0, "LA": -8.0, "LAC": -8.0, "LV": -8.0,
    "ARI": -7.0, "DEN": -7.0,
    "GB": -6.0, "CHI": -6.0, "MIN": -6.0, "KC": -6.0, "DAL": -6.0, "HOU": -6.0,
    "NO": -6.0, "TEN": -6.0,
    "DET": -5.0, "IND": -5.0, "CIN": -5.0, "CLE": -5.0, "PIT": -5.0, "BUF": -5.0,
    "NYG": -5.0, "NYJ": -5.0, "NE": -5.0, "PHI": -5.0, "WAS": -5.0, "WSH": -5.0,
    "BAL": -5.0, "CAR": -5.0, "ATL": -5.0, "TB": -5.0, "MIA": -5.0, "JAX": -5.0, "JAC": -5.0,
}
_TEAM_OFF_SCHEME: Dict[str, str] = {
    "SF": "SHANAHAN_MCVAY_OUTSIDE_ZONE", "LAR": "SHANAHAN_MCVAY_OUTSIDE_ZONE",
    "GB": "SHANAHAN_MCVAY_OUTSIDE_ZONE", "MIA": "SHANAHAN_MCVAY_OUTSIDE_ZONE",
    "HOU": "SHANAHAN_MCVAY_OUTSIDE_ZONE", "MIN": "SHANAHAN_MCVAY_OUTSIDE_ZONE",
    "ATL": "SHANAHAN_MCVAY_OUTSIDE_ZONE", "SEA": "SHANAHAN_MCVAY_OUTSIDE_ZONE",
    "NO": "SHANAHAN_MCVAY_OUTSIDE_ZONE",
    "KC": "WEST_COAST", "CIN": "WEST_COAST", "DAL": "WEST_COAST",
    "NYJ": "WEST_COAST", "TEN": "WEST_COAST", "DEN": "WEST_COAST",
    "PHI": "RPO_SPREAD_OPTION", "BAL": "RPO_SPREAD_OPTION",
    "WAS": "RPO_SPREAD_OPTION", "IND": "RPO_SPREAD_OPTION", "CHI": "RPO_SPREAD_OPTION",
    "DET": "POWER_GAP_SMASHMOUTH", "LAC": "POWER_GAP_SMASHMOUTH",
    "PIT": "HEAVY_12_13_PERSONNEL_MODERN", "ARI": "HEAVY_12_13_PERSONNEL_MODERN",
    "CLE": "HEAVY_12_13_PERSONNEL_MODERN", "LV": "HEAVY_12_13_PERSONNEL_MODERN",
    "BUF": "ERHARDT_PERKINS", "NE": "ERHARDT_PERKINS", "NYG": "ERHARDT_PERKINS",
    "TB": "AIR_CORYELL", "JAX": "AIR_CORYELL", "CAR": "AIR_CORYELL",
}
_TEAM_DEF_SHELL_DEFAULT: Dict[str, str] = {
    "MIN": "COVER_2_FLOATED", "KC": "COVER_1_PLUG", "DEN": "COVER_1_PLUG",
    "CLE": "COVER_1_PLUG", "DET": "COVER_1_PLUG", "PIT": "COVER_1_PLUG",
    "NYG": "COVER_1_PLUG", "BAL": "COVER_6", "MIA": "COVER_6",
    "SEA": "COVER_6", "LAC": "COVER_4_QUARTERS", "LAR": "COVER_4_QUARTERS",
    "SF": "COVER_4_QUARTERS", "PHI": "COVER_4_QUARTERS", "GB": "COVER_4_QUARTERS",
    "CHI": "COVER_2_FIRMER", "TB": "COVER_2_FIRMER", "BUF": "COVER_2_FIRMER",
    "HOU": "COVER_4_QUARTERS", "NYJ": "COVER_4_QUARTERS", "IND": "COVER_3_BUZZ",
    "LV": "COVER_3_BUZZ", "ATL": "COVER_3_BUZZ", "NO": "COVER_4_QUARTERS",
    "CIN": "COVER_3_BUZZ", "JAX": "COVER_3_BUZZ", "TEN": "COVER_4_QUARTERS",
    "NE": "COVER_1_PLUG", "ARI": "COVER_4_QUARTERS", "WAS": "COVER_3_BUZZ",
    "DAL": "COVER_3_BUZZ", "CAR": "COVER_4_QUARTERS",
}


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
    ftn_path = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "ftn_charting_2026.parquet"
    slim_csv_path = REPO_ROOT / "data" / "nflverse" / "pbp_2026_slim_clean_checkout.csv.gz"
    if pbp_path.is_file() or slim_csv_path.is_file():
        import duckdb

        con = duckdb.connect()
        if pbp_path.is_file():
            rows = con.execute(
                f"""
                SELECT CASE WHEN posteam = 'LA' THEN 'LAR' ELSE posteam END AS tm,
                       COUNT(DISTINCT game_id) AS gp,
                       COUNT(*) AS n_plays,
                       AVG(epa) AS off_epa,
                       AVG(CASE WHEN play_type = 'pass' THEN COALESCE(sack, 0) END) AS sk_allowed,
                       AVG(CASE WHEN xpass IS NOT NULL THEN (CASE WHEN play_type = 'pass' THEN 1.0 ELSE 0.0 END) - xpass END) AS proe
                FROM read_parquet('{pbp_path.as_posix()}')
                WHERE season_type = 'REG' AND week <= {mw}
                  AND play_type IN ('pass', 'run') AND posteam IS NOT NULL
                GROUP BY 1
                """
            ).fetchall()
            def_rows = con.execute(
                f"""
                SELECT CASE WHEN defteam = 'LA' THEN 'LAR' ELSE defteam END AS tm,
                       AVG(epa) AS def_epa,
                       AVG(CASE WHEN play_type = 'pass' THEN COALESCE(sack, 0) END) AS def_sk,
                       AVG(CASE WHEN play_type = 'pass' THEN COALESCE(qb_hit, 0) END) AS def_hit
                FROM read_parquet('{pbp_path.as_posix()}')
                WHERE season_type = 'REG' AND week <= {mw}
                  AND play_type IN ('pass', 'run') AND defteam IS NOT NULL
                GROUP BY 1
                """
            ).fetchall()
            ftn_blitz_map: Dict[str, Tuple[float, float]] = {}
            if ftn_path.is_file():
                f_rows = con.execute(
                    f"""
                    SELECT CASE WHEN p.defteam = 'LA' THEN 'LAR' ELSE p.defteam END AS tm,
                           AVG(CASE WHEN f.n_blitzers >= 1 AND p.play_type = 'pass' THEN 1.0 WHEN p.play_type = 'pass' THEN 0.0 END) AS blitz_r,
                           AVG(CASE WHEN f.n_defense_box <= 6 THEN 1.0 ELSE 0.0 END) AS light_box_r
                    FROM read_parquet('{pbp_path.as_posix()}') p
                    JOIN read_parquet('{ftn_path.as_posix()}') f
                      ON p.game_id = f.nflverse_game_id AND p.play_id = f.nflverse_play_id
                    WHERE p.season_type = 'REG' AND p.week <= {mw}
                      AND p.play_type IN ('pass', 'run') AND p.defteam IS NOT NULL
                    GROUP BY 1
                    """
                ).fetchall()
                for fr in f_rows:
                    ftn_blitz_map[str(fr[0])] = (float(fr[1] or 0.26), float(fr[2] or 0.62))
            def_map = {str(r[0]): (float(r[1] or 0.0), float(r[2] or 0.065), float(r[3] or 0.14)) for r in def_rows}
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
                pace_sec = max(24.4, min(30.6, 27.4 - (plays_pg - 62.5) * 0.24))
                pbwr = max(0.50, min(0.75, 0.68 - sacks_allowed * 1.15))
                blitz_r, lbox_r = ftn_blitz_map.get(tm_s, (0.26, 0.62))
                if blitz_r >= 0.31:
                    shell_s = "COVER_1_PLUG"
                elif lbox_r >= 0.70:
                    shell_s = "COVER_4_QUARTERS"
                else:
                    shell_s = _TEAM_DEF_SHELL_DEFAULT.get(tm_s, "COVER_3_BUZZ")
                priors[tm_s] = {
                    "epa_prior": round(net_epa, 4),
                    "proe": round(proe_val, 4),
                    "sack_rate_allowed": round(sacks_allowed, 4),
                    "pressure_rate": round(pressure_rate, 4),
                    "neutral_pace_sec": round(pace_sec, 2),
                    "pass_block_win_rate": round(pbwr, 4),
                    "blitz_rate": round(blitz_r, 4),
                    "def_shell": shell_s,
                }

    _DYNAMIC_TEAM_PBP_CACHE[mw] = priors
    return priors


def _load_week_schedule_and_live_meta(week: int) -> Dict[str, Dict[str, Any]]:
    wk = int(week)
    if wk in _SCHEDULE_GAMES_CACHE:
        return _SCHEDULE_GAMES_CACHE[wk]
    out: Dict[str, Dict[str, Any]] = {}
    gp = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "games.parquet"
    if gp.is_file():
        import duckdb

        con = duckdb.connect()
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
                   gametime
            FROM read_parquet('{gp.as_posix()}')
            WHERE season = 2026 AND week = {wk}
            """
        ).fetchall()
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
            out[f"{aw_s}@{hm_s}"] = {
                "away_rest": float(r[2]) if r[2] is not None else 7.0,
                "home_rest": float(r[3]) if r[3] is not None else 7.0,
                "is_divisional": 1.0 if int(r[4] or 0) == 1 else 0.0,
                "roof": str(r[5] or ""),
                "temp_f": float(r[6]) if r[6] is not None else None,
                "wind_mph": float(r[7]) if r[7] is not None else None,
                "referee": str(r[8]).strip() if r[8] else None,
                "window_slot": slot,
            }

    # Merge live context snapshot & Week 12 multifeed weather/referee
    snap_p = REPO_ROOT / "data" / "live" / "current_nfl_context_snapshot.json"
    if snap_p.is_file():
        snap = json.loads(snap_p.read_text(encoding="utf-8"))
        sb = snap.get("scoreboard") or {}
        if sb.get("week") is None or int(sb.get("week")) == wk:
            for g in sb.get("games") or []:
                aw_s = "LAR" if str(g.get("away_team", "")).upper() == "LA" else str(g.get("away_team", "")).upper()
                hm_s = "LAR" if str(g.get("home_team", "")).upper() == "LA" else str(g.get("home_team", "")).upper()
                rec = out.setdefault(f"{aw_s}@{hm_s}", {})
                wx = g.get("weather") or {}
                if bool(g.get("indoor", False)) or float(wx.get("indoor_neutral", 0.0) or 0.0) >= 0.5:
                    rec["is_indoor"] = True
                    rec["temp_f"] = 70.0
                    rec["wind_mph"] = 0.0
                    rec["precip_flag"] = 0.0
                else:
                    rec["is_indoor"] = False
                    if wx.get("temp_f") is not None:
                        rec["temp_f"] = float(wx["temp_f"])
                    if wx.get("wind_mph") is not None:
                        rec["wind_mph"] = float(wx["wind_mph"])
                    rec["precip_flag"] = 1.0 if float(wx.get("precip_in", 0.0) or 0.0) >= 0.02 else 0.0
                ref_d = g.get("referee") or {}
                if ref_d.get("crew_name"):
                    rec["referee"] = str(ref_d["crew_name"]).strip()
                elif ref_d.get("status"):
                    rec["referee_status"] = str(ref_d["status"])

    if wk == 12:
        mf_p = REPO_ROOT / "data" / "engine" / "week12_live_multifeed_context_2026_11_25.json"
        if mf_p.is_file():
            mf = json.loads(mf_p.read_text(encoding="utf-8"))
            for g in mf.get("week12_games") or []:
                aw_s = "LAR" if str(g.get("away_team", "")).upper() == "LA" else str(g.get("away_team", "")).upper()
                hm_s = "LAR" if str(g.get("home_team", "")).upper() == "LA" else str(g.get("home_team", "")).upper()
                rec = out.setdefault(f"{aw_s}@{hm_s}", {})
                wx = g.get("weather") or {}
                if rec.get("temp_f") is None and wx.get("temp_f") is not None:
                    rec["temp_f"] = float(wx["temp_f"])
                if rec.get("wind_mph") is None and wx.get("wind_mph") is not None:
                    rec["wind_mph"] = float(wx["wind_mph"])
                if not rec.get("is_indoor", False) and float(wx.get("precip_prob_pct", 0.0) or 0.0) >= 55.0:
                    rec["precip_flag"] = 1.0

    # Stage 0 starter cluster injuries by team
    s0_p = REPO_ROOT / "data" / "nflverse" / f"stage0_truth_s2026_w{wk}.json"
    if s0_p.is_file():
        s0 = json.loads(s0_p.read_text(encoding="utf-8"))
        inj_by_tm: Dict[str, int] = {}
        for ex in s0.get("excluded_players") or []:
            raw_st = str(ex.get("status", ex.get("reason", ""))).lower()
            if "practice-squad" in raw_st or "practice squad" in raw_st:
                continue
            tm_e = "LAR" if str(ex.get("team", "")).upper() == "LA" else str(ex.get("team", "")).upper()
            pos_e = str(ex.get("position", "")).upper()
            snap_e = float(ex.get("snap_pct") or 0.0)
            if pos_e in {"QB", "LT", "LG", "C", "RG", "RT", "OT", "OG", "OL", "G", "T"} or snap_e >= 0.45 or "out" in raw_st:
                inj_by_tm[tm_e] = inj_by_tm.get(tm_e, 0) + 1
        for k_g, rec in out.items():
            hm_s = k_g.split("@", 1)[1]
            rec["home_cluster_injuries"] = min(5, inj_by_tm.get(hm_s, 0))

    _SCHEDULE_GAMES_CACHE[wk] = out
    return out


def _resolve_dynamic_matchup_context(away_team: str, home_team: str, week: int = 9) -> Dict[str, Any]:
    away_u = "LAR" if away_team.upper() == "LA" else away_team.upper()
    home_u = "LAR" if home_team.upper() == "LA" else home_team.upper()
    causal_mw = max(1, min(18, int(week) - 1))
    team_map = _get_dynamic_team_pbp_priors(max_week=causal_mw)
    hm = team_map.get(home_u, {
        "epa_prior": 0.04,
        "proe": 0.01,
        "sack_rate_allowed": 0.068,
        "pressure_rate": 0.33,
        "neutral_pace_sec": 26.8,
        "pass_block_win_rate": 0.61,
        "blitz_rate": 0.26,
        "def_shell": _TEAM_DEF_SHELL_DEFAULT.get(home_u, "COVER_4_QUARTERS"),
    })
    aw = team_map.get(away_u, {
        "epa_prior": 0.01,
        "proe": -0.005,
        "sack_rate_allowed": 0.072,
        "pressure_rate": 0.31,
        "neutral_pace_sec": 27.0,
        "pass_block_win_rate": 0.59,
        "blitz_rate": 0.26,
        "def_shell": _TEAM_DEF_SHELL_DEFAULT.get(away_u, "COVER_4_QUARTERS"),
    })
    sched_meta = _load_week_schedule_and_live_meta(int(week)).get(f"{away_u}@{home_u}", {})
    is_dome = bool(sched_meta.get("is_indoor")) if "is_indoor" in sched_meta else (home_u in _DOME_TEAMS)
    is_div = (
        float(sched_meta["is_divisional"])
        if "is_divisional" in sched_meta
        else (1.0 if (_NFL_DIVISIONS.get(home_u) and _NFL_DIVISIONS.get(home_u) == _NFL_DIVISIONS.get(away_u)) else 0.0)
    )
    rest_diff = float(sched_meta.get("home_rest", 7.0)) - float(sched_meta.get("away_rest", 7.0))
    tz_delta = float(_TEAM_TZ_UTC_OFFSET.get(away_u, -6.0) - _TEAM_TZ_UTC_OFFSET.get(home_u, -6.0))
    wind_v = 0.0 if is_dome else float(sched_meta.get("wind_mph") if sched_meta.get("wind_mph") is not None else 9.5)
    temp_v = 70.0 if is_dome else float(sched_meta.get("temp_f") if sched_meta.get("temp_f") is not None else 55.0)
    precip_v = 0.0 if is_dome else float(sched_meta.get("precip_flag", 0.0))
    hm_inj = int(sched_meta.get("home_cluster_injuries", 1))
    off_scheme = _TEAM_OFF_SCHEME.get(home_u, "SHANAHAN_MCVAY_OUTSIDE_ZONE")
    def_shell = str(aw.get("def_shell") or _TEAM_DEF_SHELL_DEFAULT.get(away_u, "COVER_4_QUARTERS"))
    if hm_inj >= 3 or off_scheme == "HEAVY_12_13_PERSONNEL_MODERN":
        pass_prot = "STAY"
    elif float(aw.get("blitz_rate", 0.26)) >= 0.30:
        pass_prot = "HALF_SLIDE_3_JET"
    else:
        pass_prot = "HALF_SLIDE_2_JET"

    implied_spread = round(-2.2 - (hm["epa_prior"] - aw["epa_prior"]) * 22.0, 1)
    implied_total = round(44.5 + (hm["epa_prior"] + aw["epa_prior"]) * 18.0 + (1.5 if is_dome else 0.0), 1)
    ctx_out: Dict[str, Any] = {
        "home_epa_prior": hm["epa_prior"],
        "away_epa_prior": aw["epa_prior"],
        "home_proe": hm["proe"],
        "away_proe": aw["proe"],
        "wind_mph": round(wind_v, 2),
        "temp_f": round(temp_v, 2),
        "precipitation_flag": precip_v,
        "rest_differential_days": round(rest_diff, 1),
        "timezone_delta_hours": round(tz_delta, 1),
        "home_cluster_injuries": hm_inj,
        "home_off_scheme": off_scheme,
        "away_def_shell": def_shell,
        "pass_protection": pass_prot,
        "home_pressure_rate": hm["pressure_rate"],
        "away_sack_rate_allowed": aw["sack_rate_allowed"],
        "pass_block_win_rate": hm["pass_block_win_rate"],
        "neutral_pace_sec_per_snap": round((hm["neutral_pace_sec"] + aw["neutral_pace_sec"]) / 2.0, 2),
        "market_spread": implied_spread,
        "total_line": implied_total,
        "is_divisional": is_div,
        "window_slot": str(sched_meta.get("window_slot") or "SUNDAY_EARLY"),
        "week": week,
    }
    if sched_meta.get("referee"):
        ctx_out["referee_id"] = str(sched_meta["referee"])
        ctx_out["referee_assignment_status"] = "POSTED_LIVE"
    elif int(week) >= 10:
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
    else:
        parts = str(game_id).split("_")
        away_team = parts[2] if len(parts) >= 4 else "CIN"
        home_team = parts[3] if len(parts) >= 4 else "BAL"
        if str(game_id).startswith("2024_"):
            kickoff_default = "2024-11-08T01:15:00Z"
        elif str(game_id) == "2026_09_JAX_BAL":
            kickoff_default = "2026-11-06T01:15:00Z"
        else:
            kickoff_default = "2026-11-08T18:00:00Z"
        # Real kickoff from the live slate overrides the historical default
        # (Week 10+ games must not inherit the Week 9 pin -> temporal leakage).
        if kickoff_utc:
            kickoff_default = str(kickoff_utc)
        matchup_priors = {
            "2026_09_DET_GB": {
                "home_epa_prior": 0.088,
                "away_epa_prior": 0.162,
                "home_proe": 0.019,
                "away_proe": 0.011,
                "wind_mph": 13.5,
                "temp_f": 49.0,
                "home_pressure_rate": 0.335,
                "away_sack_rate_allowed": 0.058,
                "market_spread": 2.5,
                "total_line": 48.5,
                "is_divisional": 1.0,
                "window_slot": "SUNDAY_LATE",
            },
            "2026_09_IND_MIN": {
                "home_epa_prior": 0.074,
                "away_epa_prior": -0.021,
                "home_proe": 0.034,
                "away_proe": -0.018,
                "wind_mph": 0.0,
                "temp_f": 70.0,
                "home_pressure_rate": 0.412,
                "away_sack_rate_allowed": 0.081,
                "market_spread": -5.5,
                "total_line": 46.5,
                "is_divisional": 0.0,
                "window_slot": "SNF",
            },
            "2026_09_TB_KC": {
                "home_epa_prior": 0.118,
                "away_epa_prior": 0.052,
                "home_proe": 0.041,
                "away_proe": 0.022,
                "wind_mph": 11.0,
                "temp_f": 56.0,
                "home_pressure_rate": 0.368,
                "away_sack_rate_allowed": 0.066,
                "market_spread": -8.5,
                "total_line": 45.5,
                "is_divisional": 0.0,
                "window_slot": "MNF",
            },
            "2026_09_LAC_CLE": {
                "home_epa_prior": -0.064,
                "away_epa_prior": 0.045,
                "home_proe": -0.015,
                "away_proe": 0.009,
                "wind_mph": 15.0,
                "temp_f": 52.0,
                "home_pressure_rate": 0.385,
                "away_sack_rate_allowed": 0.074,
                "market_spread": 1.5,
                "total_line": 42.5,
                "is_divisional": 0.0,
                "window_slot": "SUNDAY_EARLY",
            },
            "2026_09_DEN_BAL": {
                "home_epa_prior": 0.175,
                "away_epa_prior": -0.012,
                "home_proe": 0.026,
                "away_proe": -0.009,
                "wind_mph": 7.5,
                "temp_f": 58.0,
                "home_pressure_rate": 0.352,
                "away_sack_rate_allowed": 0.069,
                "market_spread": -9.0,
                "total_line": 46.0,
                "is_divisional": 0.0,
                "window_slot": "SUNDAY_EARLY",
            },
        }
        game_ctx = {
            "game_id": str(game_id),
            "away_team": away_team,
            "home_team": home_team,
            "as_of": as_of_utc,
            "kickoff_utc": kickoff_default,
        }
        if str(game_id) in matchup_priors:
            game_ctx.update(matchup_priors[str(game_id)])
        elif str(game_id) not in ("2026_09_JAX_BAL", "2024_10_CIN_BAL"):
            wk = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else 9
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
    "evaluate_single_layer",
]


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Build 26-layer ContextPacket")
    parser.add_argument("--game-id", required=True, help="Game ID e.g. 2026_09_JAX_BAL")
    parser.add_argument("--season", type=int, default=2026)
    parser.add_argument("--week", type=int, default=9)
    parser.add_argument("--as-of", default="2026-11-05T18:00:00Z")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    pkt = build_context_packet(game_id=args.game_id, as_of_utc=args.as_of, persist=True)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(pkt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"packet_id": pkt["packet_id"], "game_id": pkt["game_id"], "layers": len(pkt["layers"])}))

