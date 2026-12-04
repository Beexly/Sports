#!/usr/bin/env python3
"""
Incremental ESPN NBA Boxscore Sync + Dec 4-17 Emirates NBA Cup Overlay.

1. Incrementally syncs completed post-2026-12-01 NBA games (schedule, team_box,
   player_box) from ESPN public scoreboard and summary endpoints into
   data/nba/lake/{schedule,team_box,player_box}.parquet.
2. Applies the Dec 4-17 Emirates NBA Cup overlay:
   - Dynamically resolves TBD @ TBD Cup matchups from ESPN scoreboard/standings.
   - Enforces neutral_site = True (hfa = 0.0) on Vegas Semis (Dec 8-9) and Final (Dec 11).
   - Tags Dec 11 Final with is_cup_championship_83rd_game = True.
   - Ingests and tags Dec 6-17 QF-loser consolation games
     (ATL, BOS, DAL, DET, MEM, PHI, POR, SA).
3. Supports offline/mockable JSON payloads and --dry-run.

Pure 7-bit ASCII only.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import polars as pl
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DEFAULT_LAKE_DIR = REPO_ROOT / "data" / "nba" / "lake"
DEFAULT_SYNC_START_DATE = "2026-12-02"
CUP_WINDOW_START = "2026-12-04"
CUP_WINDOW_END = "2026-12-17"
CUP_CONSOLATION_START = "2026-12-06"
CUP_VEGAS_SEMIS_DATES = frozenset({"2026-12-08", "2026-12-09"})
CUP_FINAL_DATE = "2026-12-11"
CUP_QF_LOSER_CONSOLATION_TEAMS = frozenset(
    {"ATL", "BOS", "DAL", "DET", "MEM", "PHI", "POR", "SA"}
)
DEFAULT_HFA_POINTS = 2.4

ESPN_SCOREBOARD_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
ESPN_SUMMARY_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary"
ESPN_STANDINGS_URL = "https://site.api.espn.com/apis/v2/sports/basketball/nba/standings"

_LAKE_ABBR_ALIASES: Dict[str, str] = {
    "SAS": "SA",
    "GSW": "GS",
    "UTAH": "UTAH",
    "UTA": "UTAH",
    "NOP": "NO",
    "NYK": "NY",
    "WSH": "WSH",
    "WAS": "WSH",
    "PHO": "PHX",
}


def canonical_lake_team_abbr(abbr: Any) -> str:
    clean = str(abbr or "").strip().upper()
    if clean in {"SA", "SAS"}:
        return "SA"
    if clean in {"GS", "GSW"}:
        return "GS"
    if clean in {"NO", "NOP"}:
        return "NO"
    if clean in {"NY", "NYK"}:
        return "NY"
    if clean in {"UTAH", "UTA"}:
        return "UTAH"
    if clean in {"WSH", "WAS"}:
        return "WSH"
    return _LAKE_ABBR_ALIASES.get(clean, clean)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_iso_dt(val: Any) -> Optional[datetime]:
    if not val:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    try:
        dt = datetime.fromisoformat(str(val).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _safe_int(val: Any, default: Optional[int] = None) -> Optional[int]:
    if val is None or val == "":
        return default
    try:
        return int(float(str(val).strip()))
    except Exception:
        return default


def _safe_float(val: Any, default: Optional[float] = None) -> Optional[float]:
    if val is None or val == "":
        return default
    try:
        return float(str(val).strip())
    except Exception:
        return default


def to_nba_us_slate_date(raw_ts: Any) -> str:
    """
    Convert a UTC timestamp (or ISO date) to the NBA US slate date using a
    09:00 UTC (-9h) cutoff, matching America/New_York evening slate dates.
    """
    s = str(raw_ts or "").strip()
    if not s:
        return ""
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    if len(s) == 10 and s[4] == "-" and s[7] == "-":
        return s
    dt = _parse_iso_dt(s)
    if dt is None:
        return s[:10] if len(s) >= 10 and s[4] == "-" and s[7] == "-" else ""
    return (dt.astimezone(timezone.utc) - timedelta(hours=9)).strftime("%Y-%m-%d")


def _parse_made_attempted(val: Any) -> Tuple[Optional[int], Optional[int]]:
    txt = str(val or "").strip()
    if "-" not in txt:
        return None, None
    left, right = txt.split("-", 1)
    return _safe_int(left), _safe_int(right)


def is_cup_vegas_semi(
    game_date: str,
    notes_headline: str = "",
    venue_city: str = "",
) -> bool:
    if str(game_date) not in CUP_VEGAS_SEMIS_DATES:
        return False
    hl = str(notes_headline or "").lower()
    vc = str(venue_city or "").lower()
    if "cup" in hl or "semifinal" in hl or "las vegas" in vc:
        return True
    return False


def is_cup_championship_83rd_game(game_date: str, notes_headline: str = "") -> bool:
    if str(game_date) != CUP_FINAL_DATE:
        return False
    hl = str(notes_headline or "").lower()
    return ("cup" in hl and ("championship" in hl or "final" in hl)) or hl == ""


def is_cup_consolation_game(
    game_date: str,
    home_abbr: str,
    away_abbr: str,
    notes_headline: str = "",
    qf_loser_teams: Optional[Iterable[str]] = None,
) -> bool:
    gd = str(game_date or "")
    if not (CUP_CONSOLATION_START <= gd <= CUP_WINDOW_END):
        return False
    if is_cup_vegas_semi(gd, notes_headline) or is_cup_championship_83rd_game(gd, notes_headline):
        return False
    hl = str(notes_headline or "").lower()
    if "consolation" in hl:
        return True
    if qf_loser_teams:
        losers = {canonical_lake_team_abbr(t) for t in qf_loser_teams if t}
        h_u = canonical_lake_team_abbr(home_abbr)
        a_u = canonical_lake_team_abbr(away_abbr)
        return bool(h_u and a_u and h_u in losers and a_u in losers)
    return False


def _extract_notes_headline(comp: Mapping[str, Any]) -> str:
    notes = comp.get("notes") or []
    parts: List[str] = []
    for n in notes:
        if isinstance(n, Mapping):
            hl = str(n.get("headline") or "").strip()
            if hl:
                parts.append(hl)
    return " | ".join(parts)


def parse_espn_scoreboard_to_schedule_rows(
    scoreboard_payload: Mapping[str, Any],
) -> List[Dict[str, Any]]:
    """Convert an ESPN NBA scoreboard JSON payload into schedule lake rows."""
    rows: List[Dict[str, Any]] = []
    now_dt = _utc_now()
    for ev in scoreboard_payload.get("events") or []:
        if not isinstance(ev, Mapping):
            continue
        gid = _safe_int(ev.get("id"))
        if gid is None:
            continue
        comps = ev.get("competitions") or []
        comp = comps[0] if comps and isinstance(comps[0], Mapping) else {}
        start_raw = str(comp.get("date") or ev.get("date") or "")
        tip_dt = _parse_iso_dt(start_raw)
        game_date_str = to_nba_us_slate_date(start_raw)
        if tip_dt is not None and not game_date_str:
            game_date_str = to_nba_us_slate_date(tip_dt.isoformat())

        venue = comp.get("venue") or {}
        venue_addr = venue.get("address") or {}
        venue_city = str(venue_addr.get("city") or "")
        notes_headline = _extract_notes_headline(comp)

        status = comp.get("status") or ev.get("status") or {}
        st_type = status.get("type") or {}
        completed = bool(st_type.get("completed", False))

        home_comp: Mapping[str, Any] = {}
        away_comp: Mapping[str, Any] = {}
        for ctm in comp.get("competitors") or []:
            if not isinstance(ctm, Mapping):
                continue
            ha = str(ctm.get("homeAway") or "").lower()
            if ha == "home":
                home_comp = ctm
            elif ha == "away":
                away_comp = ctm

        home_team = home_comp.get("team") or {}
        away_team = away_comp.get("team") or {}
        home_abbr = canonical_lake_team_abbr(home_team.get("abbreviation") or "TBD")
        away_abbr = canonical_lake_team_abbr(away_team.get("abbreviation") or "TBD")

        raw_neutral = bool(comp.get("neutralSite", False))
        vegas_semi = is_cup_vegas_semi(game_date_str, notes_headline, venue_city)
        cup_final = is_cup_championship_83rd_game(game_date_str, notes_headline)
        neutral = raw_neutral or vegas_semi or cup_final
        consolation = is_cup_consolation_game(
            game_date_str, home_abbr, away_abbr, notes_headline
        )

        season_obj = ev.get("season") or {}
        season_year = _safe_int(season_obj.get("year"), 2027) or 2027
        season_type = _safe_int(season_obj.get("type"), 2) or 2

        rows.append(
            {
                "id": gid,
                "uid": str(ev.get("uid") or ""),
                "date": start_raw,
                "attendance": _safe_int(comp.get("attendance")),
                "time_valid": bool(comp.get("timeValid", True)),
                "neutral_site": neutral,
                "conference_competition": bool(comp.get("conferenceCompetition", False)),
                "recent": bool(comp.get("recent", False)),
                "start_date": start_raw,
                "notes_type": "event" if notes_headline else "",
                "notes_headline": notes_headline,
                "type_id": str((comp.get("type") or {}).get("id") or ""),
                "type_abbreviation": str((comp.get("type") or {}).get("abbreviation") or ""),
                "venue_id": _safe_int(venue.get("id")),
                "venue_full_name": str(venue.get("fullName") or ""),
                "venue_address_city": venue_city,
                "venue_address_state": str(venue_addr.get("state") or ""),
                "venue_capacity": _safe_int(venue.get("capacity")),
                "venue_indoor": bool(venue.get("indoor", True)),
                "status_clock": _safe_float(status.get("clock"), 0.0),
                "status_display_clock": str(status.get("displayClock") or "0.0"),
                "status_period": _safe_int(status.get("period"), 0),
                "status_type_id": str(st_type.get("id") or ""),
                "status_type_name": str(st_type.get("name") or ""),
                "status_type_state": str(st_type.get("state") or ""),
                "status_type_completed": completed,
                "status_type_description": str(st_type.get("description") or ""),
                "status_type_detail": str(st_type.get("detail") or ""),
                "status_type_short_detail": str(st_type.get("shortDetail") or ""),
                "format_regulation_periods": _safe_int(
                    (comp.get("format") or {}).get("regulation", {}).get("periods"), 4
                ),
                "home_id": _safe_int(home_team.get("id")),
                "home_uid": str(home_team.get("uid") or ""),
                "home_location": str(home_team.get("location") or ""),
                "home_name": str(home_team.get("name") or ""),
                "home_abbreviation": home_abbr,
                "home_display_name": str(home_team.get("displayName") or ""),
                "home_short_display_name": str(home_team.get("shortDisplayName") or ""),
                "home_color": str(home_team.get("color") or ""),
                "home_alternate_color": str(home_team.get("alternateColor") or ""),
                "home_is_active": bool(home_team.get("isActive", True)),
                "home_venue_id": _safe_int((home_team.get("venue") or {}).get("id")),
                "home_logo": str(home_team.get("logo") or ""),
                "home_score": _safe_int(home_comp.get("score")),
                "home_winner": bool(home_comp.get("winner", False)) if completed else None,
                "away_id": _safe_int(away_team.get("id")),
                "away_uid": str(away_team.get("uid") or ""),
                "away_location": str(away_team.get("location") or ""),
                "away_name": str(away_team.get("name") or ""),
                "away_abbreviation": away_abbr,
                "away_display_name": str(away_team.get("displayName") or ""),
                "away_short_display_name": str(away_team.get("shortDisplayName") or ""),
                "away_color": str(away_team.get("color") or ""),
                "away_alternate_color": str(away_team.get("alternateColor") or ""),
                "away_is_active": bool(away_team.get("isActive", True)),
                "away_venue_id": _safe_int((away_team.get("venue") or {}).get("id")),
                "away_logo": str(away_team.get("logo") or ""),
                "away_score": _safe_int(away_comp.get("score")),
                "away_winner": bool(away_comp.get("winner", False)) if completed else None,
                "game_id": gid,
                "season": season_year,
                "season_type": season_type,
                "status_type_alt_detail": str(st_type.get("altDetail") or ""),
                "game_date_time": tip_dt,
                "game_date": game_date_str,
                "PBP": completed,
                "team_box": completed,
                "player_box": completed,
                "season_year": season_year,
                "tipoff_utc": tip_dt,
                "available_at_utc": tip_dt,
                "ingested_at_utc": now_dt,
                "lake_source": "espn_live_sync",
                "hfa": 0.0 if neutral else DEFAULT_HFA_POINTS,
                "is_cup_championship_83rd_game": cup_final,
                "is_cup_consolation_game": consolation,
                "cup_stage": (
                    "FINAL_83RD"
                    if cup_final
                    else ("VEGAS_SEMI" if vegas_semi else ("QF_CONSOLATION" if consolation else ""))
                ),
            }
        )
    return rows


def _extract_cup_seed_pairs_from_standings(
    standings_payload: Optional[Mapping[str, Any]],
) -> List[Tuple[str, str]]:
    """Optional fallback: extract Cup bracket/group leaders from ESPN standings JSON."""
    if not isinstance(standings_payload, Mapping):
        return []
    teams: List[str] = []
    for child in standings_payload.get("children") or []:
        if not isinstance(child, Mapping):
            continue
        entries = ((child.get("standings") or {}).get("entries")) or []
        for entry in entries:
            if not isinstance(entry, Mapping):
                continue
            tm = entry.get("team") or {}
            abbr = canonical_lake_team_abbr(tm.get("abbreviation") or "")
            if abbr and abbr != "TBD" and abbr not in teams:
                teams.append(abbr)
    pairs: List[Tuple[str, str]] = []
    for idx in range(0, len(teams) - 1, 2):
        pairs.append((teams[idx], teams[idx + 1]))
    return pairs


def apply_cup_overlay_to_schedule_rows(
    schedule_rows: List[Dict[str, Any]],
    scoreboard_rows: Sequence[Mapping[str, Any]],
    standings_payload: Optional[Mapping[str, Any]] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """
    Resolve TBD @ TBD Cup matchups from ESPN scoreboard/standings and enforce:
    - neutral_site = True (hfa = 0.0) on Vegas Semis (Dec 8-9) and Final (Dec 11)
    - is_cup_championship_83rd_game = True on Dec 11 Final
    - is_cup_consolation_game = True on Dec 6-17 QF-loser consolation games
    """
    sb_by_gid: Dict[int, Mapping[str, Any]] = {}
    sb_by_date_cup: Dict[str, List[Mapping[str, Any]]] = {}
    for row in scoreboard_rows:
        gid = _safe_int(row.get("game_id"))
        if gid is not None:
            sb_by_gid[gid] = row
        gd = str(row.get("game_date") or "")
        hl = str(row.get("notes_headline") or "").lower()
        if CUP_WINDOW_START <= gd <= CUP_WINDOW_END and ("cup" in hl or gd in CUP_VEGAS_SEMIS_DATES or gd == CUP_FINAL_DATE):
            sb_by_date_cup.setdefault(gd, []).append(row)

    by_gid: Dict[int, Dict[str, Any]] = {}
    for r in schedule_rows:
        gid = _safe_int(r.get("game_id"))
        if gid is not None:
            by_gid[gid] = dict(r)

    stats = {
        "cup_tbd_resolved": 0,
        "cup_neutral_enforced": 0,
        "cup_83rd_game_tagged": 0,
        "cup_consolation_games": 0,
    }

    # Upsert scoreboard rows into schedule map.
    for gid, sb_row in sb_by_gid.items():
        if gid in by_gid:
            existing = by_gid[gid]
            was_tbd = (
                canonical_lake_team_abbr(existing.get("home_abbreviation") or "TBD") == "TBD"
                or canonical_lake_team_abbr(existing.get("away_abbreviation") or "TBD") == "TBD"
            )
            for k, v in sb_row.items():
                if v is not None and v != "":
                    existing[k] = v
            now_resolved = (
                canonical_lake_team_abbr(existing.get("home_abbreviation") or "TBD") != "TBD"
                and canonical_lake_team_abbr(existing.get("away_abbreviation") or "TBD") != "TBD"
            )
            if was_tbd and now_resolved:
                stats["cup_tbd_resolved"] += 1
        else:
            by_gid[gid] = dict(sb_row)

    actual_qf_losers: set[str] = set()
    for row in by_gid.values():
        gd_qf = str(row.get("game_date") or "")
        hl_qf = str(row.get("notes_headline") or "").lower()
        if (
            CUP_WINDOW_START <= gd_qf <= CUP_WINDOW_END
            and "quarterfinal" in hl_qf
            and bool(row.get("status_type_completed", False))
        ):
            if row.get("home_winner") is False:
                h_ab = canonical_lake_team_abbr(row.get("home_abbreviation") or "")
                if h_ab and h_ab != "TBD":
                    actual_qf_losers.add(h_ab)
            if row.get("away_winner") is False:
                a_ab = canonical_lake_team_abbr(row.get("away_abbreviation") or "")
                if a_ab and a_ab != "TBD":
                    actual_qf_losers.add(a_ab)

    for gid in sorted(by_gid.keys()):
        row = by_gid[gid]
        gd = str(row.get("game_date") or "")
        hl = str(row.get("notes_headline") or "")
        vc = str(row.get("venue_address_city") or "")
        home_abbr = canonical_lake_team_abbr(row.get("home_abbreviation") or "TBD")
        away_abbr = canonical_lake_team_abbr(row.get("away_abbreviation") or "TBD")

        # Resolve TBD @ TBD Cup matchups dynamically from ESPN scoreboard only.
        if home_abbr == "TBD" or away_abbr == "TBD":
            resolved = False
            cand_sb = sb_by_gid.get(gid)
            if cand_sb is not None:
                c_home = canonical_lake_team_abbr(cand_sb.get("home_abbreviation") or "TBD")
                c_away = canonical_lake_team_abbr(cand_sb.get("away_abbreviation") or "TBD")
                if c_home != "TBD" and c_away != "TBD":
                    row["home_abbreviation"] = c_home
                    row["away_abbreviation"] = c_away
                    home_abbr, away_abbr = c_home, c_away
                    resolved = True
            if not resolved:
                for cand in sb_by_date_cup.get(gd, []):
                    c_home = canonical_lake_team_abbr(cand.get("home_abbreviation") or "TBD")
                    c_away = canonical_lake_team_abbr(cand.get("away_abbreviation") or "TBD")
                    if c_home != "TBD" and c_away != "TBD":
                        row["home_abbreviation"] = c_home
                        row["away_abbreviation"] = c_away
                        home_abbr, away_abbr = c_home, c_away
                        resolved = True
                        break
            if resolved:
                stats["cup_tbd_resolved"] += 1

        vegas_semi = is_cup_vegas_semi(gd, hl, vc)
        cup_final = is_cup_championship_83rd_game(gd, hl)
        consolation = is_cup_consolation_game(
            gd, home_abbr, away_abbr, hl, qf_loser_teams=actual_qf_losers
        )

        if vegas_semi or cup_final:
            row["neutral_site"] = True
            row["hfa"] = 0.0
            stats["cup_neutral_enforced"] += 1
        elif "hfa" not in row or row["hfa"] is None:
            row["hfa"] = 0.0 if bool(row.get("neutral_site", False)) else DEFAULT_HFA_POINTS

        row["is_cup_championship_83rd_game"] = bool(cup_final)
        if cup_final:
            stats["cup_83rd_game_tagged"] += 1

        row["is_cup_consolation_game"] = bool(consolation)
        if consolation:
            stats["cup_consolation_games"] += 1

        if cup_final:
            row["cup_stage"] = "FINAL_83RD"
        elif vegas_semi:
            row["cup_stage"] = "VEGAS_SEMI"
        elif consolation:
            row["cup_stage"] = "QF_CONSOLATION"
        elif "cup_stage" not in row:
            row["cup_stage"] = ""

    return [by_gid[g] for g in sorted(by_gid.keys())], stats


def parse_espn_summary_to_boxscores(
    summary_payload: Mapping[str, Any],
    schedule_row: Optional[Mapping[str, Any]] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Parse ESPN game summary JSON into team_box and player_box rows."""
    header = summary_payload.get("header") or {}
    comps = header.get("competitions") or []
    comp0 = comps[0] if comps and isinstance(comps[0], Mapping) else {}
    gid = _safe_int(header.get("id") or summary_payload.get("event_id") or (schedule_row or {}).get("game_id"))
    if gid is None:
        return [], []

    start_raw = str(comp0.get("date") or (schedule_row or {}).get("start_date") or "")
    tip_dt = _parse_iso_dt(start_raw)
    game_date = str((schedule_row or {}).get("game_date") or to_nba_us_slate_date(start_raw))
    season = _safe_int((schedule_row or {}).get("season"), 2027) or 2027
    season_type = _safe_int((schedule_row or {}).get("season_type"), 2) or 2
    now_dt = _utc_now()

    comp_by_abbr: Dict[str, Mapping[str, Any]] = {}
    for ctm in comp0.get("competitors") or []:
        if isinstance(ctm, Mapping):
            abbr = canonical_lake_team_abbr((ctm.get("team") or {}).get("abbreviation") or "")
            if abbr:
                comp_by_abbr[abbr] = ctm

    boxscore = summary_payload.get("boxscore") or {}
    team_rows: List[Dict[str, Any]] = []
    team_blocks = boxscore.get("teams") or []

    parsed_teams: List[Dict[str, Any]] = []
    for tblk in team_blocks:
        if not isinstance(tblk, Mapping):
            continue
        tm_obj = tblk.get("team") or {}
        abbr = canonical_lake_team_abbr(tm_obj.get("abbreviation") or "")
        if not abbr:
            continue
        stat_map: Dict[str, str] = {}
        for st in tblk.get("statistics") or []:
            if isinstance(st, Mapping):
                nm = str(st.get("name") or st.get("label") or "").strip()
                if nm:
                    stat_map[nm] = str(st.get("displayValue") or "")

        fgm, fga = _parse_made_attempted(stat_map.get("fieldGoalsMade-fieldGoalsAttempted"))
        fg3m, fg3a = _parse_made_attempted(stat_map.get("threePointFieldGoalsMade-threePointFieldGoalsAttempted"))
        ftm, fta = _parse_made_attempted(stat_map.get("freeThrowsMade-freeThrowsAttempted"))
        comp_tm = comp_by_abbr.get(abbr, {})
        ha = str(comp_tm.get("homeAway") or tblk.get("homeAway") or "").lower()
        score = _safe_int(comp_tm.get("score"))
        if score is None and fgm is not None and fg3m is not None and ftm is not None:
            score = (fgm - fg3m) * 2 + fg3m * 3 + ftm

        parsed_teams.append(
            {
                "game_id": gid,
                "season": season,
                "season_type": season_type,
                "game_date": game_date,
                "game_date_time": tip_dt,
                "team_id": _safe_int(tm_obj.get("id")),
                "team_uid": str(tm_obj.get("uid") or ""),
                "team_slug": str(tm_obj.get("slug") or ""),
                "team_location": str(tm_obj.get("location") or ""),
                "team_name": str(tm_obj.get("name") or ""),
                "team_abbreviation": abbr,
                "team_display_name": str(tm_obj.get("displayName") or ""),
                "team_short_display_name": str(tm_obj.get("shortDisplayName") or ""),
                "team_home_away": ha,
                "team_score": score,
                "team_winner": bool(comp_tm.get("winner", False)),
                "assists": _safe_int(stat_map.get("assists")),
                "blocks": _safe_int(stat_map.get("blocks")),
                "defensive_rebounds": _safe_int(stat_map.get("defensiveRebounds")),
                "fast_break_points": str(stat_map.get("fastBreakPoints") or ""),
                "field_goal_pct": _safe_float(stat_map.get("fieldGoalPct")),
                "field_goals_made": fgm,
                "field_goals_attempted": fga,
                "flagrant_fouls": _safe_int(stat_map.get("flagrantFouls")),
                "fouls": _safe_int(stat_map.get("fouls")),
                "free_throw_pct": _safe_float(stat_map.get("freeThrowPct")),
                "free_throws_made": ftm,
                "free_throws_attempted": fta,
                "largest_lead": str(stat_map.get("largestLead") or ""),
                "offensive_rebounds": _safe_int(stat_map.get("offensiveRebounds")),
                "points_in_paint": str(stat_map.get("pointsInPaint") or ""),
                "steals": _safe_int(stat_map.get("steals")),
                "team_turnovers": _safe_int(stat_map.get("teamTurnovers")),
                "technical_fouls": _safe_int(stat_map.get("technicalFouls")),
                "three_point_field_goal_pct": _safe_float(stat_map.get("threePointFieldGoalPct")),
                "three_point_field_goals_made": fg3m,
                "three_point_field_goals_attempted": fg3a,
                "total_rebounds": _safe_int(stat_map.get("totalRebounds")),
                "total_technical_fouls": _safe_int(stat_map.get("totalTechnicalFouls")),
                "total_turnovers": _safe_int(stat_map.get("totalTurnovers")),
                "turnover_points": str(stat_map.get("turnoverPoints") or ""),
                "turnovers": _safe_int(stat_map.get("turnovers")),
                "season_year": season,
                "tipoff_utc": tip_dt,
                "available_at_utc": tip_dt,
                "ingested_at_utc": now_dt,
                "lake_source": "espn_live_sync",
            }
        )

    for idx, trow in enumerate(parsed_teams):
        opp = parsed_teams[1 - idx] if len(parsed_teams) == 2 else {}
        trow["opponent_team_id"] = opp.get("team_id")
        trow["opponent_team_abbreviation"] = opp.get("team_abbreviation", "")
        trow["opponent_team_display_name"] = opp.get("team_display_name", "")
        trow["opponent_team_score"] = opp.get("team_score")
        team_rows.append(trow)

    team_lookup = {t["team_abbreviation"]: t for t in team_rows}
    player_rows: List[Dict[str, Any]] = []
    for pblk in boxscore.get("players") or []:
        if not isinstance(pblk, Mapping):
            continue
        tm_obj = pblk.get("team") or {}
        abbr = canonical_lake_team_abbr(tm_obj.get("abbreviation") or "")
        tmeta = team_lookup.get(abbr, {})
        for sblk in pblk.get("statistics") or []:
            if not isinstance(sblk, Mapping):
                continue
            names = [str(n) for n in (sblk.get("names") or [])]
            for ath_entry in sblk.get("athletes") or []:
                if not isinstance(ath_entry, Mapping):
                    continue
                ath = ath_entry.get("athlete") or {}
                stats_vals = ath_entry.get("stats") or []
                sdict = {
                    names[i]: stats_vals[i]
                    for i in range(min(len(names), len(stats_vals)))
                }
                fgm, fga = _parse_made_attempted(sdict.get("FG"))
                fg3m, fg3a = _parse_made_attempted(sdict.get("3PT"))
                ftm, fta = _parse_made_attempted(sdict.get("FT"))
                dnp = bool(ath_entry.get("didNotPlay", False))
                player_rows.append(
                    {
                        "game_id": gid,
                        "season": season,
                        "season_type": season_type,
                        "game_date": game_date,
                        "game_date_time": tip_dt,
                        "athlete_id": _safe_int(ath.get("id")),
                        "athlete_display_name": str(ath.get("displayName") or ""),
                        "team_id": _safe_int(tm_obj.get("id")),
                        "team_name": str(tm_obj.get("name") or ""),
                        "team_location": str(tm_obj.get("location") or ""),
                        "team_short_display_name": str(tm_obj.get("shortDisplayName") or ""),
                        "team_abbreviation": abbr,
                        "team_display_name": str(tm_obj.get("displayName") or ""),
                        "minutes": str(sdict.get("MIN") or "") if not dnp else None,
                        "field_goals_made": fgm,
                        "field_goals_attempted": fga,
                        "three_point_field_goals_made": fg3m,
                        "three_point_field_goals_attempted": fg3a,
                        "free_throws_made": ftm,
                        "free_throws_attempted": fta,
                        "offensive_rebounds": _safe_int(sdict.get("OREB")),
                        "defensive_rebounds": _safe_int(sdict.get("DREB")),
                        "rebounds": _safe_int(sdict.get("REB")),
                        "assists": _safe_int(sdict.get("AST")),
                        "steals": _safe_int(sdict.get("STL")),
                        "blocks": _safe_int(sdict.get("BLK")),
                        "turnovers": _safe_int(sdict.get("TO")),
                        "fouls": _safe_int(sdict.get("PF")),
                        "plus_minus": str(sdict.get("+/-") or ""),
                        "points": _safe_int(sdict.get("PTS")),
                        "starter": bool(ath_entry.get("starter", False)),
                        "ejected": bool(ath_entry.get("ejected", False)),
                        "did_not_play": dnp,
                        "reason": str(ath_entry.get("reason") or ""),
                        "active": bool(ath_entry.get("active", not dnp)),
                        "athlete_jersey": str(ath.get("jersey") or ""),
                        "athlete_short_name": str(ath.get("shortName") or ""),
                        "athlete_position_abbreviation": str(
                            (ath.get("position") or {}).get("abbreviation") or ""
                        ),
                        "home_away": str(tmeta.get("team_home_away") or ""),
                        "team_winner": tmeta.get("team_winner"),
                        "team_score": tmeta.get("team_score"),
                        "opponent_team_id": tmeta.get("opponent_team_id"),
                        "opponent_team_abbreviation": tmeta.get("opponent_team_abbreviation", ""),
                        "opponent_team_display_name": tmeta.get("opponent_team_display_name", ""),
                        "opponent_team_score": tmeta.get("opponent_team_score"),
                        "season_year": season,
                        "tipoff_utc": tip_dt,
                        "available_at_utc": tip_dt,
                        "ingested_at_utc": now_dt,
                        "lake_source": "espn_live_sync",
                    }
                )
    return team_rows, player_rows


def _date_range_yyyymmdd(start_date: str, end_date: str) -> List[str]:
    d0 = date.fromisoformat(start_date)
    d1 = date.fromisoformat(end_date)
    out: List[str] = []
    cur = d0
    while cur <= d1:
        out.append(cur.strftime("%Y%m%d"))
        cur += timedelta(days=1)
    return out


def _http_get_json(url: str, params: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    resp = requests.get(url, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    return data if isinstance(data, dict) else {}


def _merge_polars_table(
    existing_path: Path,
    new_rows: List[Dict[str, Any]],
    key_cols: Sequence[str],
) -> pl.DataFrame:
    if existing_path.exists():
        base_df = pl.read_parquet(existing_path)
    else:
        base_df = pl.DataFrame()

    if not new_rows:
        return base_df

    new_df = pl.from_dicts(new_rows, infer_schema_length=None)
    if base_df.is_empty():
        return new_df

    # Align columns across base_df and new_df.
    for col in base_df.columns:
        if col not in new_df.columns:
            new_df = new_df.with_columns(pl.lit(None).cast(base_df.schema[col]).alias(col))
    for col in new_df.columns:
        if col not in base_df.columns:
            base_df = base_df.with_columns(pl.lit(None).cast(new_df.schema[col]).alias(col))

    # Cast new_df columns to base_df types where compatible.
    cast_exprs = []
    for col in base_df.columns:
        target_dtype = base_df.schema[col]
        if new_df.schema[col] != target_dtype:
            cast_exprs.append(pl.col(col).cast(target_dtype, strict=False))
        else:
            cast_exprs.append(pl.col(col))
    new_df = new_df.select(cast_exprs)

    combined = pl.concat([base_df, new_df], how="vertical_relaxed")
    return combined.unique(subset=list(key_cols), keep="last", maintain_order=True)


def sync_nba_live_cup_and_boxscores(
    lake_dir: Path = DEFAULT_LAKE_DIR,
    start_date: str = DEFAULT_SYNC_START_DATE,
    end_date: Optional[str] = None,
    dry_run: bool = False,
    mock_scoreboards: Optional[Mapping[str, Mapping[str, Any]]] = None,
    mock_summaries: Optional[Mapping[str, Mapping[str, Any]]] = None,
    mock_standings: Optional[Mapping[str, Any]] = None,
    http_get_fn: Optional[Callable[[str, Optional[Mapping[str, Any]]], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Run incremental ESPN NBA boxscore sync (post-2026-12-01) and Dec 4-17 Emirates
    NBA Cup overlay.
    """
    today_us = to_nba_us_slate_date(_utc_now().isoformat())
    if end_date:
        eff_end = end_date
    elif CUP_WINDOW_START <= today_us <= CUP_WINDOW_END:
        eff_end = max(today_us, CUP_WINDOW_END)
    else:
        eff_end = today_us
    getter = http_get_fn or _http_get_json

    schedule_path = lake_dir / "schedule.parquet"
    team_box_path = lake_dir / "team_box.parquet"
    player_box_path = lake_dir / "player_box.parquet"

    existing_schedule_rows = (
        pl.read_parquet(schedule_path).to_dicts() if schedule_path.exists() else []
    )
    existing_tb_gids = (
        set(pl.read_parquet(team_box_path, columns=["game_id"])["game_id"].to_list())
        if team_box_path.exists()
        else set()
    )

    scoreboard_rows: List[Dict[str, Any]] = []
    for yyyymmdd in _date_range_yyyymmdd(start_date, eff_end):
        iso_day = f"{yyyymmdd[:4]}-{yyyymmdd[4:6]}-{yyyymmdd[6:8]}"
        if mock_scoreboards is not None:
            sb_payload = mock_scoreboards.get(iso_day) or mock_scoreboards.get(yyyymmdd) or {}
        else:
            sb_payload = getter(ESPN_SCOREBOARD_URL, {"dates": yyyymmdd})
        if sb_payload:
            scoreboard_rows.extend(parse_espn_scoreboard_to_schedule_rows(sb_payload))

    standings_payload = (
        dict(mock_standings)
        if mock_standings is not None
        else (getter(ESPN_STANDINGS_URL, None) if mock_scoreboards is None else None)
    )

    updated_schedule_rows, cup_stats = apply_cup_overlay_to_schedule_rows(
        existing_schedule_rows, scoreboard_rows, standings_payload=standings_payload
    )

    # Sync completed post-2026-12-01 games missing from team_box.
    new_team_rows: List[Dict[str, Any]] = []
    new_player_rows: List[Dict[str, Any]] = []
    games_synced = 0
    for srow in updated_schedule_rows:
        gd = str(srow.get("game_date") or "")
        gid = _safe_int(srow.get("game_id"))
        if gid is None or gd < start_date:
            continue
        if not bool(srow.get("status_type_completed", False)):
            continue
        if gid in existing_tb_gids:
            continue
        if mock_summaries is not None:
            sum_payload = mock_summaries.get(str(gid)) or mock_summaries.get(gid)  # type: ignore[arg-type]
        else:
            sum_payload = getter(ESPN_SUMMARY_URL, {"event": str(gid)})
        if not sum_payload:
            continue
        t_rows, p_rows = parse_espn_summary_to_boxscores(sum_payload, schedule_row=srow)
        if t_rows or p_rows:
            new_team_rows.extend(t_rows)
            new_player_rows.extend(p_rows)
            games_synced += 1

    if not dry_run:
        lake_dir.mkdir(parents=True, exist_ok=True)
        sched_df = _merge_polars_table(schedule_path, updated_schedule_rows, ["game_id"])
        sched_df.write_parquet(schedule_path)
        if new_team_rows:
            tb_df = _merge_polars_table(team_box_path, new_team_rows, ["game_id", "team_id"])
            tb_df.write_parquet(team_box_path)
        if new_player_rows:
            pb_df = _merge_polars_table(
                player_box_path, new_player_rows, ["game_id", "team_id", "athlete_id"]
            )
            pb_df.write_parquet(player_box_path)

    return {
        "start_date": start_date,
        "end_date": eff_end,
        "dry_run": dry_run,
        "games_synced": games_synced,
        "team_box_rows_added": len(new_team_rows),
        "player_box_rows_added": len(new_player_rows),
        **cup_stats,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Incremental ESPN NBA boxscore sync and Emirates NBA Cup overlay."
    )
    parser.add_argument("--start-date", default=DEFAULT_SYNC_START_DATE)
    parser.add_argument("--end-date", default=None)
    parser.add_argument("--lake-dir", type=Path, default=DEFAULT_LAKE_DIR)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--mock-json", type=Path, default=None)
    args = parser.parse_args(argv)

    mock_sb = None
    mock_sum = None
    mock_stand = None
    if args.mock_json is not None:
        payload = json.loads(args.mock_json.read_text(encoding="utf-8"))
        mock_sb = payload.get("scoreboards") or {}
        mock_sum = payload.get("summaries") or {}
        mock_stand = payload.get("standings")

    receipt = sync_nba_live_cup_and_boxscores(
        lake_dir=args.lake_dir,
        start_date=args.start_date,
        end_date=args.end_date,
        dry_run=args.dry_run,
        mock_scoreboards=mock_sb,
        mock_summaries=mock_sum,
        mock_standings=mock_stand,
    )
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
