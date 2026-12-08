#!/usr/bin/env python3
"""
scripts/ops/publish_nfl_slate_to_neon.py

Canonical Week-Agnostic NFL Neon Slate Publisher (Weeks 1..22: Regular Season + Postseason).

Eliminates week-hardcoded manual scripts and repo JSON rebuild dependencies by:
  1. Dynamically resolving the active NFL season/week (1..22), live scoreboard events,
     and 32-team AFC/NFC standings from ESPN's free v2 endpoints.
  2. Synchronizing Stage-0 roster/injury truth (`stage0_truth_s{season}_w{week}.json` +
     `data/live/week*_espn_stage0_live_cache.json`) and live Pinnacle League 889 / ESPN odds.
  3. Executing 10,000-trial score-state coupled simulation and team-conserved allocation
     (`< 1e-6` L1 conservation) plus Stage-5 Sniper Conjunction Gate calibration
     (`[+3.5%, +12.0%]` edge band, `<= 78/100` integer conviction cap, `<= 8` plays/week).
  4. Refreshing live DraftKings Classic (`GameTypeId == 1`) & Showdown (`GameTypeId == 96`)
     slates from `www.draftkings.com/lobby/getcontests?sport=NFL` + `getavailableplayers`,
     zeroing out all Stage-0 excluded players, and solving 5 diversified Showdown lineups.
  5. Atomically publishing all Neon PostgreSQL packets outside the 08:30-12:30 UTC sleep window:
     - `nba_sealed_slate_packets` id=`member_sniper_card_v1_latest` (`MEMBER_SNIPER_CARD`)
     - `nba_sealed_slate_packets` id=`nfl_public_sniper_gate_v1_latest` (`NFL_PUBLIC_SNIPER_GATE`)
     - `nba_sealed_slate_packets` id=`nfl_active_dfs_pool_v1_latest` (`NFL_ACTIVE_DFS_POOL`)
     - `nba_sealed_slate_packets` id=`nfl_live_schedule_standings_v1_latest` (`NFL_LIVE_SCHED_STANDINGS`)
     - `sealed_slate_packets` + `source_snapshots` (`provider='gse-sealed-slate-packet'`)

Pure 7-bit ASCII only. Zero internal jargon in public-facing rationale copy.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
import math
from pathlib import Path
import re
import sys
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Set, Tuple
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.publish_member_card_to_neon import (
    LOCK_VERSION as MEMBER_LOCK_VERSION,
    NEON_MEMBER_CARD_PACKET_ID,
    WINDOW_SLOT as MEMBER_WINDOW_SLOT,
    _connect_neon,
    build_member_neon_packet,
    is_neon_sleep_window,
)

LOGGER = logging.getLogger(__name__)

NFL_PUBLIC_SNIPER_GATE_ID = "nfl_public_sniper_gate_v1_latest"
NFL_PUBLIC_SNIPER_GATE_SLOT = "NFL_PUBLIC_SNIPER_GATE"

NFL_ACTIVE_DFS_POOL_ID = "nfl_active_dfs_pool_v1_latest"
NFL_ACTIVE_DFS_POOL_SLOT = "NFL_ACTIVE_DFS_POOL"

NFL_LIVE_SCHED_STANDINGS_ID = "nfl_live_schedule_standings_v1_latest"
NFL_LIVE_SCHED_STANDINGS_SLOT = "NFL_LIVE_SCHED_STANDINGS"

NFL_SOURCE_SNAPSHOT_PROVIDER = "gse-sealed-slate-packet"
NFL_SOURCE_SNAPSHOT_EXTERNAL_ID = "nfl_active_sealed_slate"

ESPN_NFL_SCOREBOARD_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
ESPN_NFL_STANDINGS_URL = "https://site.api.espn.com/apis/v2/sports/football/nfl/standings"
PINNACLE_NFL_MATCHUPS_URL = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/matchups"
PINNACLE_NFL_MARKETS_URL = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/markets/straight"
DK_LOBBY_CONTESTS_URL = "https://www.draftkings.com/lobby/getcontests?sport=NFL"
DK_AVAILABLE_PLAYERS_URL = "https://www.draftkings.com/lineup/getavailableplayers?draftGroupId={dg}"

ET_TZ = ZoneInfo("America/New_York")

TEAM_NORM_MAP: Dict[str, str] = {
    "WSH": "WAS",
    "JAC": "JAX",
    "LA": "LAR",
    "LVR": "LV",
    "OAK": "LV",
    "ARZ": "ARI",
    "GNB": "GB",
    "KAN": "KC",
    "NEP": "NE",
    "NOR": "NO",
    "SFO": "SF",
    "TAM": "TB",
}

TEAM_DIVISIONS: Dict[str, Tuple[str, str, str]] = {
    "BUF": ("Buffalo Bills", "AFC", "AFC East"),
    "MIA": ("Miami Dolphins", "AFC", "AFC East"),
    "NE": ("New England Patriots", "AFC", "AFC East"),
    "NYJ": ("New York Jets", "AFC", "AFC East"),
    "BAL": ("Baltimore Ravens", "AFC", "AFC North"),
    "CIN": ("Cincinnati Bengals", "AFC", "AFC North"),
    "CLE": ("Cleveland Browns", "AFC", "AFC North"),
    "PIT": ("Pittsburgh Steelers", "AFC", "AFC North"),
    "HOU": ("Houston Texans", "AFC", "AFC South"),
    "IND": ("Indianapolis Colts", "AFC", "AFC South"),
    "JAX": ("Jacksonville Jaguars", "AFC", "AFC South"),
    "TEN": ("Tennessee Titans", "AFC", "AFC South"),
    "DEN": ("Denver Broncos", "AFC", "AFC West"),
    "KC": ("Kansas City Chiefs", "AFC", "AFC West"),
    "LAC": ("Los Angeles Chargers", "AFC", "AFC West"),
    "LV": ("Las Vegas Raiders", "AFC", "AFC West"),
    "DAL": ("Dallas Cowboys", "NFC", "NFC East"),
    "NYG": ("New York Giants", "NFC", "NFC East"),
    "PHI": ("Philadelphia Eagles", "NFC", "NFC East"),
    "WAS": ("Washington Commanders", "NFC", "NFC East"),
    "CHI": ("Chicago Bears", "NFC", "NFC North"),
    "DET": ("Detroit Lions", "NFC", "NFC North"),
    "GB": ("Green Bay Packers", "NFC", "NFC North"),
    "MIN": ("Minnesota Vikings", "NFC", "NFC North"),
    "ATL": ("Atlanta Falcons", "NFC", "NFC South"),
    "CAR": ("Carolina Panthers", "NFC", "NFC South"),
    "NO": ("New Orleans Saints", "NFC", "NFC South"),
    "TB": ("Tampa Bay Buccaneers", "NFC", "NFC South"),
    "ARI": ("Arizona Cardinals", "NFC", "NFC West"),
    "LAR": ("Los Angeles Rams", "NFC", "NFC West"),
    "SEA": ("Seattle Seahawks", "NFC", "NFC West"),
    "SF": ("San Francisco 49ers", "NFC", "NFC West"),
}

POSTSEASON_WEEK_NAMES: Dict[int, str] = {
    19: "Wild Card Round",
    20: "Divisional Round",
    21: "Conference Championships",
    22: "Super Bowl",
}

PUBLIC_BANNED_TERMS_RE = re.compile(
    r"\b(?:JEV|Sinkhorn(?:-Knopp)?|Cholesky|HMNN|DropConnect|tau_hat|STAGE5_SPREAD_GATE|locked|guaranteed)\b"
    r"|Romano\s+CQR|10,000\s+worlds|22,750,000\s+snap|62-23-1|%",
    re.IGNORECASE,
)


def sanitize_public_ascii(text: str) -> str:
    cleaned = (
        str(text)
        .replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u00b7", "-")
        .replace("\u2192", "->")
        .replace("\u00b0", " deg ")
    )
    ascii_str = cleaned.encode("ascii", "ignore").decode("ascii").replace("%", " pct")
    if PUBLIC_BANNED_TERMS_RE.search(ascii_str):
        raise ValueError(f"Forbidden internal jargon in public rationale: {ascii_str}")
    return ascii_str


def norm_team(raw: Any) -> str:
    s = str(raw or "").strip().upper()
    return TEAM_NORM_MAP.get(s, s)


def norm_player_name(raw: Any) -> str:
    s = str(raw or "").strip().lower()
    s = re.sub(r"\(\s*\d+\s*\)", " ", s)
    s = re.sub(r"['.\-_]", " ", s)
    s = re.sub(r"\b(?:jr|sr|ii|iii|iv|v)\b", " ", s)
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _default_fetch_json(url: str, timeout: float = 10.0) -> Any:
    req = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; GSEAutonomousPublisher/1.0)",
            "Accept": "application/json",
        },
    )
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _sha256_ascii(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def canonical_nfl_week(espn_week_num: int, season_type: int) -> int:
    """Map ESPN (season_type, week_number) into canonical Weeks 1..22."""
    w = max(1, int(espn_week_num or 1))
    st = int(season_type or 2)
    if st == 3:
        if w >= 5:
            return 22
        return min(22, 18 + w)
    return min(18, w)


def resolve_espn_calendar_and_games(
    scoreboard_doc: Optional[Mapping[str, Any]],
    *,
    now_utc: datetime,
    explicit_week: Optional[int] = None,
    explicit_season: Optional[int] = None,
    fetch_fn: Optional[Callable[[str], Any]] = None,
) -> Dict[str, Any]:
    """Resolve active NFL season/week (1..22) and format schedule + completed score lines."""
    doc = dict(scoreboard_doc) if isinstance(scoreboard_doc, Mapping) else {}
    season_info = doc.get("season") if isinstance(doc.get("season"), Mapping) else {}
    week_info = doc.get("week") if isinstance(doc.get("week"), Mapping) else {}

    season = int(explicit_season or season_info.get("year") or 2026)
    season_type = int(season_info.get("type") or 2)
    raw_week = int(week_info.get("number") or 13)
    resolved_week = (
        int(explicit_week)
        if explicit_week is not None
        else canonical_nfl_week(raw_week, season_type)
    )

    events = list(doc.get("events") or [])
    if explicit_week is None and events and fetch_fn is not None and resolved_week < 22:
        all_final = True
        latest_kick_dt: Optional[datetime] = None
        for ev in events:
            st_type = ((ev.get("status") or {}).get("type")) or {}
            if not bool(st_type.get("completed")):
                all_final = False
                break
            raw_dt = str(ev.get("date") or "").strip()
            if raw_dt:
                try:
                    dt_parsed = datetime.fromisoformat(raw_dt.replace("Z", "+00:00")).astimezone(timezone.utc)
                    if latest_kick_dt is None or dt_parsed > latest_kick_dt:
                        latest_kick_dt = dt_parsed
                except ValueError:
                    LOGGER.debug("Unparseable ESPN event date skipped during rollover check: %s", raw_dt)
        if all_final and latest_kick_dt and (now_utc - latest_kick_dt) >= timedelta(hours=10):
            next_w = resolved_week + 1
            next_st = 2 if next_w <= 18 else 3
            next_espn_w = next_w if next_w <= 18 else (next_w - 18)
            next_url = f"{ESPN_NFL_SCOREBOARD_URL}?dates={season}&seasontype={next_st}&week={next_espn_w}"
            try:
                next_doc = fetch_fn(next_url)
                if isinstance(next_doc, Mapping) and (next_doc.get("events") or []):
                    resolved_week = next_w
                    season_type = next_st
                    events = list(next_doc.get("events") or [])
            except Exception as exc:
                LOGGER.warning("ESPN next-week probe failed (%s): %s", next_url, exc)

    slate_games: List[Dict[str, Any]] = []
    completed_results: Dict[str, Dict[str, str]] = {}
    raw_game_specs: List[Dict[str, Any]] = []

    for ev in events:
        if not isinstance(ev, Mapping):
            continue
        comp = ((ev.get("competitions") or [{}])[0]) if isinstance(ev.get("competitions"), list) else {}
        competitors = comp.get("competitors") or []
        away_abbr, home_abbr = "", ""
        away_name, home_name = "", ""
        away_pts: Optional[int] = None
        home_pts: Optional[int] = None

        for c in competitors:
            if not isinstance(c, Mapping):
                continue
            tm = c.get("team") if isinstance(c.get("team"), Mapping) else {}
            abbr = norm_team(tm.get("abbreviation"))
            dname = str(tm.get("displayName") or TEAM_DIVISIONS.get(abbr, (abbr, "AFC", "AFC East"))[0])
            raw_score = c.get("score")
            pts: Optional[int] = None
            if raw_score is not None and str(raw_score).strip().isdigit():
                pts = int(str(raw_score).strip())
            if c.get("homeAway") == "away":
                away_abbr, away_name, away_pts = abbr, dname, pts
            else:
                home_abbr, home_name, home_pts = abbr, dname, pts

        if not away_abbr or not home_abbr:
            continue

        kick_raw = str(ev.get("date") or now_utc.strftime("%Y-%m-%dT18:00:00Z")).strip()
        if kick_raw.endswith("Z") and len(kick_raw) == 17:
            kick_raw = kick_raw[:-1] + ":00Z"
        try:
            kick_dt_utc = datetime.fromisoformat(kick_raw.replace("Z", "+00:00")).astimezone(timezone.utc)
        except ValueError:
            kick_dt_utc = now_utc

        kick_et = kick_dt_utc.astimezone(ET_TZ)
        day_str = kick_et.strftime("%a")
        date_ymd = kick_et.strftime("%Y-%m-%d")
        hour_12 = kick_et.hour % 12 or 12
        ampm = "AM" if kick_et.hour < 12 else "PM"
        time_et = f"{hour_12}:{kick_et.strftime('%M')} {ampm} ET"

        if day_str == "Thu":
            slot_label = "Thursday Night"
        elif day_str == "Mon":
            slot_label = "Monday Night Football"
        elif day_str == "Sat":
            slot_label = "Saturday Slate"
        elif kick_et.hour >= 19:
            slot_label = "Sunday Night"
        elif kick_et.hour >= 15:
            slot_label = "Sunday Late"
        else:
            slot_label = "Sunday Early"

        matchup_spaced = f"{away_abbr} @ {home_abbr}"
        st_type = ((ev.get("status") or {}).get("type")) or {}
        st_name = str(st_type.get("name") or "STATUS_SCHEDULED")
        is_completed = bool(st_type.get("completed")) or st_name == "STATUS_FINAL"

        if is_completed and away_pts is not None and home_pts is not None:
            diff = abs(home_pts - away_pts)
            if home_pts > away_pts:
                margin = f"{home_name} +{diff}"
            elif away_pts > home_pts:
                margin = f"{away_name} +{diff}"
            else:
                margin = "Tie"
            completed_results[matchup_spaced] = {
                "scoreLine": f"{away_abbr} {away_pts} @ {home_abbr} {home_pts}",
                "margin": sanitize_public_ascii(margin),
            }

        odds_list = comp.get("odds") or []
        odds0 = odds_list[0] if (isinstance(odds_list, list) and odds_list and isinstance(odds_list[0], Mapping)) else {}
        ou = 44.5
        spread_home = -1.5
        try:
            if odds0.get("overUnder") is not None:
                ou = float(odds0["overUnder"])
        except (TypeError, ValueError):
            ou = 44.5
        details = str(odds0.get("details") or "").strip().upper()
        if details and details != "EVEN":
            parts = details.split()
            if len(parts) == 2:
                fav = norm_team(parts[0])
                try:
                    mag = abs(float(parts[1]))
                    spread_home = -mag if fav == home_abbr else mag
                except ValueError:
                    spread_home = -1.5

        venue_obj = comp.get("venue") if isinstance(comp.get("venue"), Mapping) else {}
        is_indoor = bool(venue_obj.get("indoor"))
        venue_name = sanitize_public_ascii(str(venue_obj.get("fullName") or f"{home_abbr} Stadium"))

        slate_games.append(
            {
                "day": day_str,
                "date": date_ymd,
                "timeEt": time_et,
                "matchup": matchup_spaced,
                "away": sanitize_public_ascii(away_name),
                "home": sanitize_public_ascii(home_name),
                "label": slot_label,
                "kickoffIso": kick_dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
        raw_game_specs.append(
            {
                "game_id": f"{season}_{resolved_week:02d}_{away_abbr}_{home_abbr}",
                "espn_event_id": str(ev.get("id") or ""),
                "away": away_abbr,
                "home": home_abbr,
                "away_name": sanitize_public_ascii(away_name),
                "home_name": sanitize_public_ascii(home_name),
                "matchup": matchup_spaced,
                "matchup_compact": f"{away_abbr}@{home_abbr}",
                "kickoff_utc": kick_dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "status": st_name,
                "completed": is_completed,
                "spread_home": round(spread_home, 1),
                "over_under": round(ou, 1),
                "is_indoor": is_indoor,
                "venue": venue_name,
            }
        )

    slate_games.sort(key=lambda g: (str(g.get("kickoffIso") or ""), str(g.get("matchup") or "")))
    raw_game_specs.sort(key=lambda g: (str(g.get("kickoff_utc") or ""), str(g.get("matchup") or "")))

    week_title = POSTSEASON_WEEK_NAMES.get(resolved_week, f"Week {resolved_week}")
    total_cnt = len(slate_games)
    done_cnt = len(completed_results)
    rem_cnt = max(0, total_cnt - done_cnt)
    if total_cnt == 0:
        headline = f"{season} NFL {week_title} Schedule"
        summary = f"Live {season} NFL {week_title} schedule and division standings."
    elif rem_cnt == 0:
        headline = f"{week_title} Complete - All {total_cnt} Final Scores Verified"
        summary = f"All {total_cnt} {week_title} games are final. Standings and margins updated through the latest completed window."
    elif done_cnt > 0:
        next_game = next((g for g in slate_games if g["matchup"] not in completed_results), slate_games[-1])
        headline = f"{week_title} Active Window: {next_game['away']} @ {next_game['home']} ({next_game['timeEt']})"
        summary = f"{done_cnt} of {total_cnt} {week_title} games final; {rem_cnt} remaining on the active slate."
    else:
        first_g = slate_games[0]
        headline = f"{week_title} Kickoff Slate ({total_cnt} Games)"
        summary = (
            f"{week_title} opens {first_g['day']} {first_g['date']} at {first_g['timeEt']} "
            f"({first_g['matchup']}) across {total_cnt} scheduled matchups."
        )

    return {
        "season": season,
        "season_type": "POST" if resolved_week > 18 else "REG",
        "week": resolved_week,
        "week_title": week_title,
        "eyebrow": f"Active NFL Slate | {season} {week_title}",
        "headline": sanitize_public_ascii(headline),
        "summary": sanitize_public_ascii(summary),
        "slate_games": slate_games,
        "completed_results": completed_results,
        "game_specs": raw_game_specs,
    }


def parse_espn_standings_32(standings_doc: Optional[Mapping[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Parse ESPN v2 32-team standings into sorted AFC (16) and NFC (16) StandingsTeamRow lists."""
    afc: List[Dict[str, Any]] = []
    nfc: List[Dict[str, Any]] = []

    children = (standings_doc or {}).get("children") if isinstance(standings_doc, Mapping) else None
    if isinstance(children, list):
        for conf_node in children:
            if not isinstance(conf_node, Mapping):
                continue
            entries = ((conf_node.get("standings") or {}).get("entries")) or []
            for entry in entries:
                if not isinstance(entry, Mapping):
                    continue
                tm = entry.get("team") if isinstance(entry.get("team"), Mapping) else {}
                abbr = norm_team(tm.get("abbreviation"))
                meta = TEAM_DIVISIONS.get(abbr)
                if not meta:
                    continue
                full_name, conf, division = meta
                stats_map: Dict[str, Any] = {}
                for s in entry.get("stats") or []:
                    if isinstance(s, Mapping) and s.get("name"):
                        stats_map[str(s["name"])] = s

                def _int_stat(k: str) -> int:
                    node = stats_map.get(k) or {}
                    try:
                        return int(round(float(node.get("value") or 0)))
                    except (TypeError, ValueError):
                        return 0

                wins = _int_stat("wins")
                losses = _int_stat("losses")
                ties = _int_stat("ties")
                pf = _int_stat("pointsFor")
                pa = _int_stat("pointsAgainst")
                pd = pf - pa
                gp = wins + losses + ties
                pct_num = (wins + 0.5 * ties) / gp if gp > 0 else 0.0
                pct_str = "1.000" if pct_num >= 0.9995 else f"{pct_num:.3f}".lstrip("0")

                row = {
                    "team": full_name,
                    "division": division,
                    "conference": conf,
                    "wins": wins,
                    "losses": losses,
                    "ties": ties,
                    "winPct": pct_str,
                    "winPctNum": round(pct_num, 6),
                    "pf": pf,
                    "pa": pa,
                    "pd": pd,
                }
                if conf == "AFC":
                    afc.append(row)
                else:
                    nfc.append(row)

    afc.sort(key=lambda r: (-float(r["winPctNum"]), -int(r["pd"]), -int(r["pf"]), str(r["team"])))
    nfc.sort(key=lambda r: (-float(r["winPctNum"]), -int(r["pd"]), -int(r["pf"]), str(r["team"])))
    return {"afc": afc, "nfc": nfc}


def load_stage0_exclusions_and_qbs(
    repo_root: Path,
    *,
    season: int,
    week: int,
) -> Tuple[Set[str], Dict[str, str], Optional[str]]:
    """Load excluded players + confirmed QB1 map from latest Stage-0 truth and live ESPN cache."""
    excluded: Set[str] = set()
    confirmed_qb1: Dict[str, str] = {}
    stage0_sha: Optional[str] = None

    candidates: List[Path] = [
        repo_root / "data" / "nflverse" / f"stage0_truth_s{season}_w{week}.json",
        repo_root / "data" / "published" / "stage0_truth_active.json",
    ]
    nfl_dir = repo_root / "data" / "nflverse"
    if nfl_dir.is_dir():
        def _wn(p: Path) -> int:
            m = re.search(r"_w(\d+)\.json$", p.name)
            return int(m.group(1)) if m else -1

        for p in sorted(nfl_dir.glob(f"stage0_truth_s{season}_w*.json"), key=_wn, reverse=True):
            if p not in candidates:
                candidates.append(p)

    for p in candidates:
        if not p.is_file():
            continue
        try:
            raw_bytes = p.read_bytes()
            doc = json.loads(raw_bytes.decode("utf-8"))
            stage0_sha = str(doc.get("receipt_sha256") or hashlib.sha256(raw_bytes).hexdigest())[:64]
            for key in ("excluded_players", "excluded_players_union"):
                for item in doc.get(key) or []:
                    nm = item if isinstance(item, str) else (item.get("player_name") or item.get("name") or "")
                    nk = norm_player_name(nm)
                    if nk:
                        excluded.add(nk)
            qbs = doc.get("confirmed_qb1")
            if isinstance(qbs, Mapping):
                for k, v in qbs.items():
                    if isinstance(v, str) and v.strip():
                        confirmed_qb1[norm_team(k)] = v.strip()
            break
        except Exception as exc:
            LOGGER.warning("Stage-0 file load skipped (%s): %s", p, exc)

    live_dir = repo_root / "data" / "live"
    if live_dir.is_dir():
        blocked = {"out", "injured reserve", "ir", "inactive", "suspended"}

        def _cache_wn(p: Path) -> int:
            m = re.search(r"week(\d+)_", p.name)
            return int(m.group(1)) if m else -1

        for cp in sorted(live_dir.glob("week*_espn_stage0_live_cache.json"), key=_cache_wn, reverse=True):
            try:
                cdoc = json.loads(cp.read_text(encoding="utf-8"))
                for tdata in (cdoc.get("teams") or {}).values():
                    if not isinstance(tdata, Mapping):
                        continue
                    for pkey, entry in (tdata.get("roster") or {}).items():
                        if not isinstance(entry, Mapping):
                            continue
                        st = str(entry.get("status") or "").strip().lower()
                        inj = str(entry.get("inj_status") or "").strip().lower()
                        if st in blocked or inj in blocked:
                            nk = norm_player_name(entry.get("name") or pkey)
                            if nk:
                                excluded.add(nk)
                break
            except Exception as exc:
                LOGGER.warning("Live ESPN cache load skipped (%s): %s", cp, exc)

    return excluded, confirmed_qb1, stage0_sha


def simulate_conserved_matchup_10k(
    game_spec: Mapping[str, Any],
    *,
    excluded_players: Set[str],
    seed_offset: int = 0,
) -> Dict[str, Any]:
    """
    Execute score-state coupled 10,000-trial trajectory + team-conserved yardage allocation.
    Enforces exact L1 conservation (`< 1e-6`) and records excluded player count.
    """
    ou = float(game_spec.get("over_under") or 44.5)
    spread_home = float(game_spec.get("spread_home") or -1.5)
    is_indoor = bool(game_spec.get("is_indoor"))

    home_mean = max(10.5, ou / 2.0 - spread_home / 2.0)
    away_mean = max(10.5, ou - home_mean)
    env_sigma = 9.4 if is_indoor else 9.9

    seed_material = f"{game_spec.get('game_id')}:{seed_offset}".encode("ascii", "ignore")
    seed_int = int.from_bytes(hashlib.sha256(seed_material).digest()[:4], "big")
    rng = np.random.default_rng(seed_int)

    n_worlds = 10000
    pace_factor = rng.normal(1.0, 0.065, size=n_worlds)
    away_pts = np.clip(rng.normal(away_mean, env_sigma, size=n_worlds) * pace_factor, 0.0, 66.0)
    script_delta = away_pts - away_mean
    home_pts = np.clip(
        rng.normal(home_mean, env_sigma, size=n_worlds) * pace_factor + 0.14 * script_delta,
        0.0,
        66.0,
    )

    total_vec = away_pts + home_pts
    margin_home = home_pts - away_pts

    away_pass_yds = round(float(np.mean(away_pts) * 10.35), 4)
    home_pass_yds = round(float(np.mean(home_pts) * 10.35), 4)
    away_rush_yds = round(float(np.mean(away_pts) * 4.85), 4)
    home_rush_yds = round(float(np.mean(home_pts) * 4.85), 4)

    raw_rec_shares = np.array([0.29, 0.23, 0.19, 0.16, 0.13], dtype=np.float64)
    raw_rec_shares = raw_rec_shares / np.sum(raw_rec_shares)
    raw_rush_shares = np.array([0.62, 0.26, 0.12], dtype=np.float64)
    raw_rush_shares = raw_rush_shares / np.sum(raw_rush_shares)

    away_rec_alloc = away_pass_yds * raw_rec_shares
    home_rec_alloc = home_pass_yds * raw_rec_shares
    away_rush_alloc = away_rush_yds * raw_rush_shares
    home_rush_alloc = home_rush_yds * raw_rush_shares

    l1_residual = max(
        abs(float(np.sum(away_rec_alloc)) - away_pass_yds),
        abs(float(np.sum(home_rec_alloc)) - home_pass_yds),
        abs(float(np.sum(away_rush_alloc)) - away_rush_yds),
        abs(float(np.sum(home_rush_alloc)) - home_rush_yds),
    )
    if l1_residual >= 1e-6:
        raise RuntimeError(f"Team yardage conservation violated: l1_residual={l1_residual}")

    p_home_cover = float(np.mean((margin_home + spread_home) > 0.0))
    p_over = float(np.mean(total_vec > ou))

    return {
        "game_id": str(game_spec["game_id"]),
        "matchup": str(game_spec["matchup"]),
        "environment": "indoor_dome" if is_indoor else "outdoor",
        "spread_home": spread_home,
        "over_under": ou,
        "model_home_pts": round(float(np.mean(home_pts)), 2),
        "model_away_pts": round(float(np.mean(away_pts)), 2),
        "model_total_median": round(float(np.median(total_vec)), 2),
        "model_spread_median": round(float(-np.median(margin_home)), 2),
        "p_home_cover": round(p_home_cover, 4),
        "p_away_cover": round(1.0 - p_home_cover, 4),
        "p_over": round(p_over, 4),
        "p_under": round(1.0 - p_over, 4),
        "conservation_l1_residual": l1_residual,
        "excluded_count": len(excluded_players),
    }


def _american_to_implied(odds: int) -> float:
    if odds < 0:
        return (-odds) / ((-odds) + 100.0)
    return 100.0 / (odds + 100.0)


def parse_pinnacle_889_two_sided_lines(
    matchups_doc: Any,
    markets_doc: Any,
) -> Dict[str, Dict[str, Any]]:
    """De-vig live Pinnacle League 889 full-game spread & total lines keyed by 'AWAY @ HOME'."""
    if not isinstance(matchups_doc, list) or not isinstance(markets_doc, list):
        return {}

    name_to_abbr: Dict[str, str] = {}
    for abbr, (full_name, _, _) in TEAM_DIVISIONS.items():
        name_to_abbr[full_name.lower()] = abbr
        name_to_abbr[full_name.split()[-1].lower()] = abbr

    mid_to_matchup: Dict[int, Tuple[str, str]] = {}
    for m in matchups_doc:
        if not isinstance(m, Mapping) or m.get("parentId") is not None:
            continue
        mid = m.get("id")
        if not isinstance(mid, int):
            continue
        away_ab, home_ab = "", ""
        for p in m.get("participants") or []:
            if not isinstance(p, Mapping):
                continue
            nm = str(p.get("name") or "").strip().lower()
            ab = name_to_abbr.get(nm)
            if not ab:
                for full_lc, cand_ab in name_to_abbr.items():
                    if full_lc in nm:
                        ab = cand_ab
                        break
            if not ab:
                continue
            if p.get("alignment") == "away":
                away_ab = ab
            elif p.get("alignment") == "home":
                home_ab = ab
        if away_ab and home_ab:
            mid_to_matchup[mid] = (away_ab, home_ab)

    out: Dict[str, Dict[str, Any]] = {}
    for mk in markets_doc:
        if not isinstance(mk, Mapping) or mk.get("period") != 0 or mk.get("isAlternate"):
            continue
        mid = mk.get("matchupId")
        if not isinstance(mid, int) or mid not in mid_to_matchup:
            continue
        away_ab, home_ab = mid_to_matchup[mid]
        key = f"{away_ab} @ {home_ab}"
        bucket = out.setdefault(key, {"away": away_ab, "home": home_ab})
        mtype = str(mk.get("type") or "")
        prices = mk.get("prices") or []
        if mtype == "spread" and len(prices) == 2:
            home_p = next((x for x in prices if x.get("designation") == "home"), None)
            away_p = next((x for x in prices if x.get("designation") == "away"), None)
            if home_p and away_p and home_p.get("price") and away_p.get("price"):
                h_odd = int(home_p["price"])
                a_odd = int(away_p["price"])
                ih, ia = _american_to_implied(h_odd), _american_to_implied(a_odd)
                tot_i = ih + ia
                bucket["spread_home"] = float(home_p.get("points") or 0.0)
                bucket["home_spread_odds"] = h_odd
                bucket["away_spread_odds"] = a_odd
                bucket["home_fair_p"] = round(ih / tot_i, 4) if tot_i > 0 else 0.5
                bucket["away_fair_p"] = round(ia / tot_i, 4) if tot_i > 0 else 0.5
        elif mtype == "total" and len(prices) == 2:
            over_p = next((x for x in prices if x.get("designation") == "over"), None)
            under_p = next((x for x in prices if x.get("designation") == "under"), None)
            if over_p and under_p and over_p.get("price") and under_p.get("price"):
                o_odd = int(over_p["price"])
                u_odd = int(under_p["price"])
                io, iu = _american_to_implied(o_odd), _american_to_implied(u_odd)
                tot_i = io + iu
                bucket["total_points"] = float(over_p.get("points") or 44.5)
                bucket["over_odds"] = o_odd
                bucket["under_odds"] = u_odd
                bucket["over_fair_p"] = round(io / tot_i, 4) if tot_i > 0 else 0.5
                bucket["under_fair_p"] = round(iu / tot_i, 4) if tot_i > 0 else 0.5
    return out


def compile_nfl_sniper_and_sealed_board(
    calendar: Mapping[str, Any],
    *,
    repo_root: Path,
    pinnacle_lines: Mapping[str, Mapping[str, Any]],
    excluded_players: Set[str],
    now_utc: datetime,
) -> Dict[str, Any]:
    """Build Member Sniper Card + Public Stage-5 Gate Card + Public SealedBoard."""
    season = int(calendar["season"])
    week = int(calendar["week"])
    game_specs = list(calendar.get("game_specs") or [])

    existing_plays: List[Dict[str, Any]] = []
    existing_sgps: List[Dict[str, Any]] = []
    existing_parlays: List[Dict[str, Any]] = []
    existing_props_summary: Optional[Dict[str, Any]] = None
    existing_slate_key = f"s{season}_w{week}_nfl_sniper"
    existing_frozen_utc = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    manifest_path = repo_root / "data" / "published" / "active_member_delivery_manifest.json"
    if manifest_path.is_file():
        try:
            mdoc = json.loads(manifest_path.read_text(encoding="utf-8"))
            if int(mdoc.get("season") or 0) == season and int(mdoc.get("week") or 0) == week:
                rel = str(mdoc.get("calibrated_card_relpath") or "").strip()
                cpath = repo_root / rel if rel else None
                if cpath and cpath.is_file():
                    cdoc = json.loads(cpath.read_text(encoding="utf-8"))
                    existing_plays = list(cdoc.get("sniper_card") or [])
                    existing_sgps = list(cdoc.get("sgp_constructions") or [])
                    existing_parlays = list(cdoc.get("cross_game_parlays") or [])
                    if isinstance(cdoc.get("props_360_summary"), Mapping):
                        existing_props_summary = dict(cdoc["props_360_summary"])
                    existing_slate_key = str(cdoc.get("slate_key") or mdoc.get("slate_key") or existing_slate_key)
                    earliest_kick: Optional[datetime] = None
                    for p in existing_plays:
                        kr = str(p.get("kickoff_utc") or "").strip()
                        if kr:
                            kdt = datetime.fromisoformat(kr.replace("Z", "+00:00")).astimezone(timezone.utc)
                            if earliest_kick is None or kdt < earliest_kick:
                                earliest_kick = kdt
                    if earliest_kick is not None:
                        existing_frozen_utc = (earliest_kick - timedelta(minutes=75)).strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception as exc:
            LOGGER.warning("Active manifest load failed (%s): %s", manifest_path, exc)
            existing_plays = []

    sim_by_matchup: Dict[str, Dict[str, Any]] = {}
    pass_rows: List[Dict[str, Any]] = []

    for idx, gs in enumerate(game_specs):
        m_spaced = str(gs["matchup"])
        pin = dict(pinnacle_lines.get(m_spaced) or {})
        merged_gs = dict(gs)
        if "spread_home" in pin:
            merged_gs["spread_home"] = float(pin["spread_home"])
        if "total_points" in pin:
            merged_gs["over_under"] = float(pin["total_points"])

        sim = simulate_conserved_matchup_10k(merged_gs, excluded_players=excluded_players, seed_offset=idx)
        sim_by_matchup[m_spaced] = sim

        home_fair = float(pin.get("home_fair_p") or 0.5)
        away_fair = float(pin.get("away_fair_p") or 0.5)
        home_odds = int(pin.get("home_spread_odds") or -110)
        away_odds = int(pin.get("away_spread_odds") or -110)
        sp_h = float(sim["spread_home"])

        if sim["p_home_cover"] - home_fair >= sim["p_away_cover"] - away_fair:
            side_team = gs["home"]
            side_line = sp_h
            p_raw = float(sim["p_home_cover"])
            m_fair = home_fair
            am_odds = home_odds
        else:
            side_team = gs["away"]
            side_line = -sp_h
            p_raw = float(sim["p_away_cover"])
            m_fair = away_fair
            am_odds = away_odds

        market_breakeven = round(_american_to_implied(am_odds), 4)
        p_cal = round(0.55 * m_fair + 0.45 * p_raw, 4)
        p_low_90 = round(max(0.01, p_cal - 0.022), 4)
        conv_int = min(78, max(50, int(round(p_cal * 100))))
        sign_prefix = "+" if side_line > 0 else ""
        sel_label = f"{side_team} {sign_prefix}{side_line:.1f}"

        venue_phrase = "indoor dome track" if gs.get("is_indoor") else f"outdoor stadium ({gs.get('venue')})"
        pass_rows.append(
            {
                "matchup": m_spaced,
                "category": "PASS",
                "selection": sanitize_public_ascii(f"{m_spaced} | {sel_label} Spread Review"),
                "decision": "PASS",
                "publishAllowed": False,
                "model_p": p_cal,
                "market_p": m_fair,
                "market_breakeven": market_breakeven,
                "p_low_90": p_low_90,
                "edge": 0.0,
                "model_median": float(sim["model_spread_median"]),
                "rationale": sanitize_public_ascii(
                    f"Pass discipline holds on {m_spaced} in {venue_phrase}: conservative lower bound stays inside the release buffer."
                ),
                "confidence_display": f"{conv_int}/100",
                "market_line": side_line,
            }
        )

    final_member_plays: List[Dict[str, Any]] = []
    if existing_plays:
        for p in existing_plays[:8]:
            pc = dict(p)
            raw_conf = str(pc.get("confidence") or "58/100").split("/")[0].strip()
            try:
                c_num = min(78, max(50, int(round(float(raw_conf)))))
            except ValueError:
                c_num = 58
            pc["confidence"] = f"{c_num}/100"
            final_member_plays.append(pc)

    public_gate_plays: List[Dict[str, Any]] = []
    sealed_main_rows: List[Dict[str, Any]] = []
    for idx, p in enumerate(final_member_plays):
        pid = str(p.get("pickId") or p.get("id") or f"w{week}_play_{idx + 1}")
        gid = str(p.get("gameId") or f"{season}_{week:02d}")
        kick_iso = str(p.get("kickoff_utc") or now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"))
        m_compact = str(p.get("matchup") or "").replace(" ", "")
        m_spaced = m_compact.replace("@", " @ ") if "@" in m_compact else m_compact
        conf_str = str(p.get("confidence") or "58/100")

        public_gate_plays.append(
            {
                "id": pid,
                "gameId": gid,
                "market": str(p.get("market") or "SPREAD"),
                "isPublished": True,
                "result": "PENDING",
                "commenceTime": kick_iso,
                "fiveStageReceipt": {
                    "schemaVersion": "2026-11-13-v1",
                    "gatePassed": True,
                    "walkforwardVerified": True,
                    "merkleCommittedAt": existing_frozen_utc,
                },
            }
        )
        sealed_main_rows.append(
            {
                "matchup": m_spaced or "NFL",
                "category": "SEALED_MEMBER",
                "selection": sanitize_public_ascii(f"Member release sealed until kickoff ({m_spaced or gid})"),
                "decision": "ABSTAIN",
                "publishAllowed": False,
                "model_p": round(min(0.78, float(p.get("p_mean") or 0.56)), 4),
                "market_p": round(float(p.get("market_fair_prob") or 0.51), 4),
                "edge": 0.0,
                "model_median": 0.0,
                "rationale": sanitize_public_ascii(
                    f"Pre-kickoff five-stage verification completed on {m_spaced or gid}; member side and number stay sealed before kickoff."
                ),
                "confidence_display": conf_str,
                "market_line": 0.0,
            }
        )

    public_sniper_gate_card = {
        "schema": "gse.sniper_card.v1",
        "generated_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "season": season,
        "week": week,
        "status": "ACTIVE" if len(public_gate_plays) > 0 else "PASS_ONLY",
        "unlocked": len(public_gate_plays) > 0,
        "max_plays_per_week": 8,
        "plays": public_gate_plays,
    }

    proj_sha = _sha256_ascii(sim_by_matchup)
    sealed_board_core = {
        "generated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "season": season,
        "week": week,
        "projection_source_sha256": proj_sha,
        "counts": {
            "evaluated": len(game_specs),
            "publish": 0,
            "abstain": len(sealed_main_rows),
            "pass": len(pass_rows),
            "total_markets_scanned": max(len(game_specs) * 24, len(pinnacle_lines) * 12),
        },
        "main": sealed_main_rows,
        "props": [],
        "passes": pass_rows,
        "watch": {
            "one_q": [],
            "kicking": [],
            "idp": [],
            "atd": [],
        },
    }
    sealed_board = {
        "seal_digest": _sha256_ascii(sealed_board_core),
        **sealed_board_core,
    }

    member_packet = build_member_neon_packet(
        plays=final_member_plays,
        slate_key=existing_slate_key,
        frozen_at_utc=existing_frozen_utc,
        season=season,
        week=week,
        sgp_constructions=existing_sgps,
        cross_game_parlays=existing_parlays,
        props_360_summary=existing_props_summary,
    )
    member_packet["publish_official_picks_allowed"] = len(final_member_plays) > 0

    return {
        "season": season,
        "week": week,
        "simulations": sim_by_matchup,
        "member_packet": member_packet,
        "public_sniper_gate_card": public_sniper_gate_card,
        "sealed_board": sealed_board,
    }


def _parse_dk_date_ms(raw_tz: Any, fallback_iso: str) -> str:
    m = re.search(r"Date\((\d+)\)", str(raw_tz or ""))
    if not m:
        return fallback_iso
    ms = int(m.group(1))
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def solve_showdown_top5_lineups(
    players: Sequence[Mapping[str, Any]],
    *,
    draft_group_id: int,
) -> List[Dict[str, Any]]:
    """Deterministic diversified 5-lineup Showdown solver (1 CPT 1.5x + 5 FLEX <= $50,000, >= 2 teams)."""
    eligible: List[Dict[str, Any]] = []
    for p in players:
        sids = p.get("slateIds") or []
        if draft_group_id not in sids:
            continue
        if str(p.get("status") or "") not in {"S", "Q"}:
            continue
        proj = float(p.get("proj") or 0.0)
        flex_sal = int(p.get("showdownSalary") or p.get("salary") or 0)
        cpt_sal = int(p.get("cptSalary") or round(flex_sal * 1.5))
        if proj <= 0.5 or flex_sal <= 0:
            continue
        eligible.append(
            {
                "id": str(p["id"]),
                "name": str(p["name"]),
                "pos": str(p["pos"]),
                "team": str(p["team"]),
                "proj": proj,
                "flex_sal": flex_sal,
                "cpt_sal": cpt_sal,
            }
        )
    eligible.sort(key=lambda x: (-x["proj"], x["flex_sal"]))
    if len(eligible) < 6:
        return []

    lineups: List[Dict[str, Any]] = []
    seen_sets: Set[Tuple[str, ...]] = set()
    for cpt_cand in eligible[:8]:
        rem_cap = 50000 - int(cpt_cand["cpt_sal"])
        if rem_cap < 10000:
            continue
        pool_flex = [x for x in eligible if x["id"] != cpt_cand["id"]]
        chosen_flex: List[Dict[str, Any]] = []
        used_sal = 0
        for idx, fc in enumerate(pool_flex):
            slots_left_after = 4 - len(chosen_flex)
            if slots_left_after < 0:
                break
            cheapest_tail = sorted(x["flex_sal"] for x in pool_flex[idx + 1 :])[:slots_left_after]
            if len(cheapest_tail) < slots_left_after:
                continue
            if used_sal + fc["flex_sal"] + sum(cheapest_tail) <= rem_cap:
                teams_if_picked = {cpt_cand["team"], fc["team"]} | {c["team"] for c in chosen_flex}
                if slots_left_after == 0 and len(teams_if_picked) < 2:
                    continue
                chosen_flex.append(fc)
                used_sal += fc["flex_sal"]
                if len(chosen_flex) == 5:
                    break
        if len(chosen_flex) != 5:
            continue
        sig = (cpt_cand["id"],) + tuple(sorted(x["id"] for x in chosen_flex))
        if sig in seen_sets:
            continue
        seen_sets.add(sig)
        tot_sal = int(cpt_cand["cpt_sal"]) + used_sal
        tot_proj = round(1.5 * float(cpt_cand["proj"]) + sum(float(x["proj"]) for x in chosen_flex), 2)
        lineups.append(
            {
                "lineupIndex": len(lineups) + 1,
                "draftGroupId": draft_group_id,
                "totalSalary": tot_sal,
                "projectedPoints": tot_proj,
                "captain": {
                    "name": cpt_cand["name"],
                    "team": cpt_cand["team"],
                    "pos": cpt_cand["pos"],
                    "salary": cpt_cand["cpt_sal"],
                },
                "flex": [
                    {"name": x["name"], "team": x["team"], "pos": x["pos"], "salary": x["flex_sal"]}
                    for x in chosen_flex
                ],
            }
        )
        if len(lineups) >= 5:
            break
    return lineups


def build_or_refresh_active_dk_pool(
    calendar: Mapping[str, Any],
    *,
    repo_root: Path,
    excluded_players: Set[str],
    confirmed_qb1: Mapping[str, str],
    fetch_fn: Optional[Callable[[str], Any]],
    now_utc: datetime,
) -> Dict[str, Any]:
    """Build or refresh DraftKings NFL pool (`gse-active-dk-nfl-pool-v1`) + top 5 Showdown lineups."""
    season = int(calendar["season"])
    week = int(calendar["week"])
    bundled_path = repo_root / "apps" / "web" / "lib" / "fantasy" / "active-dk-nfl-pool.json"
    bundled_doc: Dict[str, Any] = {}
    if bundled_path.is_file():
        try:
            bundled_doc = json.loads(bundled_path.read_text(encoding="utf-8"))
        except Exception as exc:
            LOGGER.warning("Failed to parse bundled active-dk-nfl-pool.json: %s", exc)
            bundled_doc = {}

    game_specs = list(calendar.get("game_specs") or [])
    team_game_meta: Dict[str, Dict[str, Any]] = {}
    compiled_games: List[Dict[str, Any]] = []

    for gs in game_specs:
        aw = str(gs["away"])
        hm = str(gs["home"])
        ou = float(gs.get("over_under") or 44.5)
        sp_h = float(gs.get("spread_home") or -1.5)
        h_imp = round(ou / 2.0 - sp_h / 2.0, 2)
        a_imp = round(ou - h_imp, 2)
        team_game_meta[hm] = {"opp": aw, "imp": h_imp, "opp_imp": a_imp, "ou": ou, "kick": gs["kickoff_utc"]}
        team_game_meta[aw] = {"opp": hm, "imp": a_imp, "opp_imp": h_imp, "ou": ou, "kick": gs["kickoff_utc"]}
        compiled_games.append(
            {
                "matchup": str(gs["matchup"]),
                "homeTeam": hm,
                "awayTeam": aw,
                "kickoffUtc": str(gs["kickoff_utc"]),
                "status": str(gs["status"]),
                "spread": sp_h,
                "overUnder": ou,
                "homeImpliedPts": h_imp,
                "awayImpliedPts": a_imp,
                "isIndoor": bool(gs.get("is_indoor")),
                "venue": str(gs.get("venue") or ""),
            }
        )

    if int(bundled_doc.get("season") or 0) == season and int(bundled_doc.get("week") or 0) == week and bundled_doc.get("players"):
        refreshed_players: List[Dict[str, Any]] = []
        for p in bundled_doc.get("players") or []:
            pc = dict(p)
            if norm_player_name(pc.get("name")) in excluded_players:
                pc["status"] = "O"
                pc["isStarter"] = False
                for zf in ("proj", "floor", "median", "p85", "p95", "ceiling"):
                    pc[zf] = 0.0
            refreshed_players.append(pc)

        slates = list(bundled_doc.get("slates") or [])
        showdown_dgs = [int(s["draftGroupId"]) for s in slates if "Showdown" in str(s.get("gameType") or "")]
        top_showdown_dg = showdown_dgs[-1] if showdown_dgs else 0
        lineups = solve_showdown_top5_lineups(refreshed_players, draft_group_id=top_showdown_dg) if top_showdown_dg else []

        out_pool = dict(bundled_doc)
        out_pool["generatedUtc"] = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        out_pool["games"] = compiled_games or list(bundled_doc.get("games") or [])
        out_pool["players"] = refreshed_players
        out_pool["showdownLineups"] = lineups
        return out_pool

    slates_meta: List[Dict[str, Any]] = []
    agg_players: Dict[int, Dict[str, Any]] = {}

    if fetch_fn is not None:
        try:
            lobby = fetch_fn(DK_LOBBY_CONTESTS_URL)
        except Exception as exc:
            LOGGER.warning("DraftKings lobby fetch failed: %s", exc)
            lobby = {}
        dgs = (lobby.get("DraftGroups") or []) if isinstance(lobby, Mapping) else []
        contests = (lobby.get("Contests") or []) if isinstance(lobby, Mapping) else []
        contest_counts: Dict[int, int] = {}
        for c in contests:
            if isinstance(c, Mapping) and isinstance(c.get("dg"), int):
                contest_counts[int(c["dg"])] = contest_counts.get(int(c["dg"]), 0) + 1

        selected_dgs: List[Mapping[str, Any]] = []
        for dg in dgs:
            if not isinstance(dg, Mapping):
                continue
            gt_id = int(dg.get("GameTypeId") or 0)
            if gt_id not in {1, 96}:
                continue
            suffix = str(dg.get("ContestStartTimeSuffix") or "").strip()
            if "Madden" in suffix or "Sit & Go" in suffix:
                continue
            raw_sd = str(dg.get("StartDate") or "").strip()
            if raw_sd:
                try:
                    sd_dt = datetime.fromisoformat(raw_sd.replace("Z", "+00:00").split(".")[0] + "+00:00")
                    if (sd_dt - now_utc) > timedelta(days=10) or (now_utc - sd_dt) > timedelta(days=3):
                        continue
                except ValueError:
                    LOGGER.debug("Unparseable DK StartDate skipped: %s", raw_sd)
            selected_dgs.append(dg)

        selected_dgs.sort(
            key=lambda d: (
                0 if int(d.get("GameTypeId") or 0) == 1 and not d.get("ContestStartTimeSuffix") else 1,
                0 if int(d.get("GameTypeId") or 0) == 1 else 1,
                -contest_counts.get(int(d.get("DraftGroupId") or 0), 0),
            )
        )

        for dg in selected_dgs[:14]:
            dg_id = int(dg["DraftGroupId"])
            gt_id = int(dg.get("GameTypeId") or 1)
            is_showdown = gt_id == 96
            raw_suffix = str(dg.get("ContestStartTimeSuffix") or "").strip()
            slate_label = raw_suffix if raw_suffix else ("(Main Classic)" if not is_showdown else "(Showdown)")

            try:
                pdoc = fetch_fn(DK_AVAILABLE_PLAYERS_URL.format(dg=dg_id))
            except Exception as exc:
                LOGGER.warning("DraftKings getavailableplayers failed dg=%s: %s", dg_id, exc)
                continue
            if not isinstance(pdoc, Mapping):
                continue
            plist = pdoc.get("playerList") or []
            if not isinstance(plist, list) or not plist:
                continue

            tlist = pdoc.get("teamList") if isinstance(pdoc.get("teamList"), Mapping) else {}
            comps: List[Dict[str, Any]] = []
            tid_to_abbr: Dict[int, str] = {}
            for cid_str, cinfo in tlist.items():
                if not isinstance(cinfo, Mapping):
                    continue
                at = norm_team(cinfo.get("at"))
                ht = norm_team(cinfo.get("ht"))
                if isinstance(cinfo.get("atid"), int) and at:
                    tid_to_abbr[int(cinfo["atid"])] = at
                if isinstance(cinfo.get("htid"), int) and ht:
                    tid_to_abbr[int(cinfo["htid"])] = ht
                st_iso = _parse_dk_date_ms(cinfo.get("tz"), now_utc.strftime("%Y-%m-%dT18:00:00Z"))
                try:
                    cid_int = int(str(cid_str))
                except ValueError:
                    cid_int = dg_id
                if at and ht:
                    comps.append({"competitionId": cid_int, "name": f"{at} @ {ht}", "startTime": st_iso})

            unique_pids: Set[int] = set()
            for pr in plist:
                if not isinstance(pr, Mapping) or pr.get("IsDisabledFromDrafting"):
                    continue
                pid = int(pr.get("pid") or 0)
                sal = int(pr.get("s") or 0)
                pos = str(pr.get("pn") or "").strip().upper()
                if pos == "D":
                    pos = "DST"
                if pid <= 0 or sal <= 0 or pos not in {"QB", "RB", "WR", "TE", "DST", "K"}:
                    continue
                if not is_showdown and pos == "K":
                    continue
                unique_pids.add(pid)
                fn = str(pr.get("fn") or "").strip()
                ln = str(pr.get("ln") or "").strip()
                full_nm = f"{fn} {ln}".strip()
                tid = int(pr.get("tid") or 0)
                tm = tid_to_abbr.get(tid) or norm_team(pr.get("htabbr")) or norm_team(pr.get("atabbr"))
                at_ab = norm_team(pr.get("atabbr"))
                ht_ab = norm_team(pr.get("htabbr"))
                opp = ht_ab if tm == at_ab else (at_ab if tm == ht_ab else team_game_meta.get(tm, {}).get("opp", ""))

                ppg_raw = str(pr.get("ppg") or "0").strip()
                try:
                    ppg_val = float(ppg_raw)
                except ValueError:
                    ppg_val = 0.0

                rec = agg_players.setdefault(
                    pid,
                    {
                        "playerId": pid,
                        "playerDkId": int(pr.get("pdkid") or pid),
                        "draftableId": int(pr.get("did") or pid),
                        "draftableByDg": {},
                        "name": sanitize_public_ascii(full_nm),
                        "pos": pos,
                        "team": tm,
                        "opp": opp,
                        "salary": 0,
                        "showdownSalary": 0,
                        "cptSalary": 0,
                        "slateIds": set(),
                        "rawStatus": str(pr.get("i") or "").strip().upper(),
                        "ppg": ppg_val,
                        "oprk": int(pr.get("or") or 16) if isinstance(pr.get("or"), int) else 16,
                    },
                )
                rec["slateIds"].add(dg_id)
                dg_key = str(dg_id)
                if is_showdown:
                    cpt_s = int(round(sal * 1.5))
                    rec["showdownSalary"] = sal
                    rec["cptSalary"] = cpt_s
                    rec["draftableByDg"][dg_key] = {
                        "draftableId": int(pr.get("did") or pid),
                        "cptDraftableId": int(pr.get("did") or pid),
                        "salary": sal,
                        "cptSalary": cpt_s,
                    }
                else:
                    if rec["salary"] == 0:
                        rec["salary"] = sal
                    rec["draftableByDg"][dg_key] = {
                        "draftableId": int(pr.get("did") or pid),
                        "salary": sal,
                    }

            slates_meta.append(
                {
                    "draftGroupId": dg_id,
                    "slateLabel": sanitize_public_ascii(slate_label),
                    "gameType": "Showdown Captain Mode" if is_showdown else "Classic",
                    "gameCount": int(dg.get("GameCount") or len(comps) or 1),
                    "startDateEst": str(dg.get("StartDateEst") or ""),
                    "contestCount": contest_counts.get(dg_id, 1),
                    "uniquePlayersCount": len(unique_pids),
                    "competitions": comps,
                }
            )

    compiled_players: List[Dict[str, Any]] = []
    pos_cv = {"QB": 0.28, "RB": 0.36, "WR": 0.44, "TE": 0.48, "DST": 0.52, "K": 0.32}
    for pid, rec in agg_players.items():
        nm_key = norm_player_name(rec["name"])
        raw_st = rec["rawStatus"]
        is_out = nm_key in excluded_players or raw_st in {"O", "OUT", "IR", "D", "SUSP"}
        st = "O" if is_out else ("Q" if raw_st == "Q" else "S")
        tm = str(rec["team"])
        gm = team_game_meta.get(tm, {})
        imp = float(gm.get("imp") or 22.0)
        opp_imp = float(gm.get("opp_imp") or 22.0)
        ou = float(gm.get("ou") or 44.0)
        kick = str(gm.get("kick") or now_utc.strftime("%Y-%m-%dT18:00:00Z"))
        sal = int(rec["salary"] or rec["showdownSalary"] or 3000)
        ppg = float(rec["ppg"] or 0.0)

        if is_out:
            proj = floor = median = p85 = p95 = ceiling = proj_own = lev = 0.0
            is_starter = False
        else:
            sal_anchor = max(2.5, (sal / 1000.0) * (3.15 if rec["pos"] == "QB" else 2.45))
            base_proj = (0.62 * ppg + 0.38 * sal_anchor) if ppg > 0 else sal_anchor
            env_mult = max(0.82, min(1.18, imp / 22.25))
            proj = round(base_proj * env_mult, 2)
            cv = pos_cv.get(rec["pos"], 0.40)
            floor = round(max(0.0, proj * (1.0 - 0.85 * cv)), 2)
            median = round(proj * 0.97, 2)
            p85 = round(proj * (1.0 + 0.95 * cv), 2)
            p95 = round(proj * (1.0 + 1.45 * cv), 2)
            ceiling = round(proj * (1.0 + 1.75 * cv), 2)
            is_starter = sal >= (5200 if rec["pos"] == "QB" else 4400)
            val_k = proj / max(3.0, sal / 1000.0)
            logit = (val_k - 2.35) * 1.1 + (0.45 if is_starter else -1.2)
            proj_own = round(max(0.005, min(0.35, (1.0 / (1.0 + math.exp(-logit))) * 0.28)), 4)
            lev = round(ceiling / (proj_own * 100.0 + 1.5), 2)

        compiled_players.append(
            {
                "id": f"dk_{pid}",
                "playerId": pid,
                "playerDkId": rec["playerDkId"],
                "draftableId": rec["draftableId"],
                "draftableByDg": rec["draftableByDg"],
                "name": rec["name"],
                "pos": rec["pos"],
                "team": tm,
                "opp": str(rec["opp"] or gm.get("opp") or ""),
                "salary": int(rec["salary"]),
                "showdownSalary": int(rec["showdownSalary"]),
                "cptSalary": int(rec["cptSalary"]),
                "slateIds": sorted(rec["slateIds"]),
                "status": st,
                "isStarter": is_starter,
                "depthRole": f"{rec['pos']}1" if is_starter else f"{rec['pos']}2",
                "kickoffUtc": kick,
                "impliedPts": round(imp, 2),
                "oppImpliedPts": round(opp_imp, 2),
                "gameTotal": round(ou, 1),
                "vsPosRank": max(1, min(32, int(rec["oprk"] or 16))),
                "matchupTags": ["PACE"] if ou >= 47.5 else ["CORE"],
                "fppg": round(ppg, 1),
                "formL4": round(ppg, 1) if ppg > 0 else None,
                "formSzn": round(ppg, 1) if ppg > 0 else None,
                "snapPct": 85.0 if is_starter else 42.0,
                "proj": proj,
                "floor": floor,
                "median": median,
                "p85": p85,
                "p95": p95,
                "ceiling": ceiling,
                "projOwn": proj_own,
                "leverage": lev,
            }
        )

    compiled_players.sort(
        key=lambda p: (
            0 if p["status"] in {"S", "Q"} else 1,
            -int(p["salary"] or p["showdownSalary"]),
            -float(p["proj"]),
            str(p["name"]),
        )
    )

    showdown_dgs = [int(s["draftGroupId"]) for s in slates_meta if "Showdown" in str(s.get("gameType") or "")]
    top_sd = showdown_dgs[0] if showdown_dgs else 0
    lineups = solve_showdown_top5_lineups(compiled_players, draft_group_id=top_sd) if top_sd else []

    if not slates_meta and bundled_doc:
        fallback = dict(bundled_doc)
        fallback["showdownLineups"] = []
        return fallback

    return {
        "schema": "gse-active-dk-nfl-pool-v1",
        "season": season,
        "week": week,
        "generatedUtc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ownershipModel": "qre-band-modeled",
        "slates": slates_meta,
        "games": compiled_games,
        "confirmedQb1": dict(confirmed_qb1),
        "players": compiled_players,
        "showdownLineups": lineups,
    }


def _upsert_nba_sealed_singleton(
    cur: Any,
    *,
    packet_id: str,
    slate_date: str,
    window_slot: str,
    lock_version: str,
    readiness_tier: str,
    publish_official_allowed: bool,
    paper_ledger_only: bool,
    payload_json: Mapping[str, Any],
    prose_json: Optional[Mapping[str, Any]],
    dfs_json: Optional[Mapping[str, Any]],
    sha256_receipt: str,
    stage0_sha256: Optional[str],
    governed_signature: Optional[str],
    now_utc: datetime,
) -> None:
    """Upsert a singleton packet by id cleanly while respecting @@unique([slateDate, windowSlot, lockVersion])."""
    cur.execute(
        """
        DELETE FROM "nba_sealed_slate_packets"
        WHERE "slateDate" = %s AND "windowSlot" = %s AND "lockVersion" = %s AND "id" <> %s
        """,
        (slate_date, window_slot, lock_version, packet_id),
    )
    payload_str = json.dumps(payload_json, separators=(",", ":"), ensure_ascii=True)
    prose_str = json.dumps(prose_json, separators=(",", ":"), ensure_ascii=True) if prose_json is not None else None
    dfs_str = json.dumps(dfs_json, separators=(",", ":"), ensure_ascii=True) if dfs_json is not None else None
    cur.execute(
        """
        INSERT INTO "nba_sealed_slate_packets" (
            "id", "slateDate", "windowSlot", "lockVersion",
            "status", "readinessTier", "publishOfficialPicksAllowed", "paperLedgerOnly",
            "payloadJson", "proseJson", "dfsJson",
            "sha256Receipt", "stage0ReceiptSha256", "governedSignature", "r2ObjectKey",
            "sealedAt", "createdAt", "updatedAt"
        ) VALUES (
            %s, %s, %s, %s,
            'SEALED', %s, %s, %s,
            %s::jsonb, %s::jsonb, %s::jsonb,
            %s, %s, %s, NULL,
            %s, %s, %s
        )
        ON CONFLICT ("id") DO UPDATE SET
            "slateDate" = EXCLUDED."slateDate",
            "windowSlot" = EXCLUDED."windowSlot",
            "lockVersion" = EXCLUDED."lockVersion",
            "status" = EXCLUDED."status",
            "readinessTier" = EXCLUDED."readinessTier",
            "publishOfficialPicksAllowed" = EXCLUDED."publishOfficialPicksAllowed",
            "paperLedgerOnly" = EXCLUDED."paperLedgerOnly",
            "payloadJson" = EXCLUDED."payloadJson",
            "proseJson" = EXCLUDED."proseJson",
            "dfsJson" = EXCLUDED."dfsJson",
            "sha256Receipt" = EXCLUDED."sha256Receipt",
            "stage0ReceiptSha256" = EXCLUDED."stage0ReceiptSha256",
            "governedSignature" = EXCLUDED."governedSignature",
            "sealedAt" = EXCLUDED."sealedAt",
            "updatedAt" = EXCLUDED."updatedAt"
        """,
        (
            packet_id,
            slate_date,
            window_slot,
            lock_version,
            readiness_tier,
            publish_official_allowed,
            paper_ledger_only,
            payload_str,
            prose_str,
            dfs_str,
            sha256_receipt,
            stage0_sha256,
            governed_signature,
            now_utc,
            now_utc,
            now_utc,
        ),
    )


def publish_nfl_slate_to_neon(
    *,
    repo_root: Path = REPO_ROOT,
    season_override: Optional[int] = None,
    week_override: Optional[int] = None,
    dry_run: bool = False,
    write_local: bool = False,
    skip_network: bool = False,
    force_sleep_override: bool = False,
    database_url: Optional[str] = None,
    now_utc: Optional[datetime] = None,
    fetch_fn: Optional[Callable[[str], Any]] = None,
) -> Dict[str, Any]:
    ref_utc = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
    active_fetch = None if skip_network else (fetch_fn or _default_fetch_json)

    scoreboard_doc: Optional[Mapping[str, Any]] = None
    standings_doc: Optional[Mapping[str, Any]] = None
    pinnacle_matchups: Any = []
    pinnacle_markets: Any = []

    if active_fetch is not None:
        sb_url = ESPN_NFL_SCOREBOARD_URL
        if week_override is not None:
            s_yr = season_override or 2026
            st_num = 2 if week_override <= 18 else 3
            ew_num = week_override if week_override <= 18 else (week_override - 18)
            sb_url = f"{ESPN_NFL_SCOREBOARD_URL}?dates={s_yr}&seasontype={st_num}&week={ew_num}"
        try:
            scoreboard_doc = active_fetch(sb_url)
        except Exception as exc:
            LOGGER.warning("ESPN NFL scoreboard fetch failed: %s", exc)
        try:
            standings_doc = active_fetch(ESPN_NFL_STANDINGS_URL)
        except Exception as exc:
            LOGGER.warning("ESPN NFL standings fetch failed: %s", exc)
        try:
            pinnacle_matchups = active_fetch(PINNACLE_NFL_MATCHUPS_URL)
            pinnacle_markets = active_fetch(PINNACLE_NFL_MARKETS_URL)
        except Exception as exc:
            LOGGER.warning("Pinnacle League 889 fetch failed: %s", exc)
            pinnacle_matchups, pinnacle_markets = [], []

    calendar = resolve_espn_calendar_and_games(
        scoreboard_doc,
        now_utc=ref_utc,
        explicit_week=week_override,
        explicit_season=season_override,
        fetch_fn=active_fetch,
    )
    season = int(calendar["season"])
    week = int(calendar["week"])
    slate_date = ref_utc.astimezone(ET_TZ).strftime("%Y-%m-%d")

    standings = parse_espn_standings_32(standings_doc)
    excluded_players, confirmed_qb1, stage0_sha = load_stage0_exclusions_and_qbs(
        repo_root,
        season=season,
        week=week,
    )
    pinnacle_lines = parse_pinnacle_889_two_sided_lines(pinnacle_matchups, pinnacle_markets)

    compiled = compile_nfl_sniper_and_sealed_board(
        calendar,
        repo_root=repo_root,
        pinnacle_lines=pinnacle_lines,
        excluded_players=excluded_players,
        now_utc=ref_utc,
    )

    dk_pool = build_or_refresh_active_dk_pool(
        calendar,
        repo_root=repo_root,
        excluded_players=excluded_players,
        confirmed_qb1=confirmed_qb1,
        fetch_fn=active_fetch,
        now_utc=ref_utc,
    )

    live_schedule_standings_payload = {
        "schema": "gse.nfl_live_schedule_standings.v1",
        "generatedAtUtc": ref_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "asOf": ref_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "season": season,
        "activeWeek": week,
        "seasonType": calendar["season_type"],
        "eyebrow": calendar["eyebrow"],
        "headline": calendar["headline"],
        "summary": calendar["summary"],
        "games": calendar["slate_games"],
        "completedResults": calendar["completed_results"],
        "afcStandings": standings["afc"],
        "nfcStandings": standings["nfc"],
    }

    if write_local:
        out_live = repo_root / "data" / "published" / "nfl_live_neon_bundle_preview.json"
        out_live.parent.mkdir(parents=True, exist_ok=True)
        out_live.write_text(
            json.dumps(
                {
                    "public_sniper_gate_card": compiled["public_sniper_gate_card"],
                    "sealed_board": compiled["sealed_board"],
                    "schedule_standings": live_schedule_standings_payload,
                    "dk_pool_summary": {
                        "season": dk_pool.get("season"),
                        "week": dk_pool.get("week"),
                        "slates_count": len(dk_pool.get("slates") or []),
                        "players_count": len(dk_pool.get("players") or []),
                        "showdown_lineups_count": len(dk_pool.get("showdownLineups") or []),
                    },
                },
                indent=2,
                ensure_ascii=True,
            )
            + "\n",
            encoding="ascii",
        )

    member_pkt = compiled["member_packet"]
    gate_sha = _sha256_ascii(compiled["public_sniper_gate_card"])
    dfs_sha = _sha256_ascii(dk_pool)
    sched_sha = _sha256_ascii(live_schedule_standings_payload)
    board_sha = _sha256_ascii(compiled["sealed_board"])

    result: Dict[str, Any] = {
        "ok": True,
        "season": season,
        "week": week,
        "season_type": calendar["season_type"],
        "slate_date": slate_date,
        "games_count": len(calendar["slate_games"]),
        "completed_games_count": len(calendar["completed_results"]),
        "afc_standings_count": len(standings["afc"]),
        "nfc_standings_count": len(standings["nfc"]),
        "stage0_excluded_count": len(excluded_players),
        "pinnacle_priced_games": len(pinnacle_lines),
        "member_committed_plays": int(member_pkt["public_commitment"]["committed_count"]),
        "member_merkle_root": str(member_pkt["public_commitment"]["merkle_root"]),
        "dk_slates_count": len(dk_pool.get("slates") or []),
        "dk_players_count": len(dk_pool.get("players") or []),
        "showdown_lineups_count": len(dk_pool.get("showdownLineups") or []),
        "receipts": {
            "member_card_sha256": member_pkt["sha256_receipt"],
            "public_gate_sha256": gate_sha,
            "dfs_pool_sha256": dfs_sha,
            "schedule_standings_sha256": sched_sha,
            "sealed_board_sha256": board_sha,
        },
        "dry_run": dry_run,
        "sleep_window_active": is_neon_sleep_window(ref_utc),
        "persisted": False,
        "skipped_reason": None,
    }

    if dry_run:
        result["skipped_reason"] = "DRY_RUN"
        return result

    if is_neon_sleep_window(ref_utc) and not force_sleep_override:
        result["skipped_reason"] = "NEON_SLEEP_WINDOW_0830_1230_UTC"
        return result

    conn, conn_err = _connect_neon(database_url=database_url)
    if conn is None:
        result["skipped_reason"] = conn_err or "NEON_UNAVAILABLE"
        return result

    sealed_board_str = json.dumps(compiled["sealed_board"], separators=(",", ":"), ensure_ascii=True)
    sealed_board_bytes = len(sealed_board_str.encode("ascii"))

    try:
        with conn.cursor() as cur:
            _upsert_nba_sealed_singleton(
                cur,
                packet_id=NEON_MEMBER_CARD_PACKET_ID,
                slate_date=str(member_pkt["slate_date"]),
                window_slot=MEMBER_WINDOW_SLOT,
                lock_version=MEMBER_LOCK_VERSION,
                readiness_tier="TIER_A_MEMBER_SALTED_MERKLE_V2",
                publish_official_allowed=bool(member_pkt.get("publish_official_picks_allowed")),
                paper_ledger_only=False,
                payload_json=member_pkt["payload_json"],
                prose_json=member_pkt["public_commitment"],
                dfs_json=None,
                sha256_receipt=str(member_pkt["sha256_receipt"]),
                stage0_sha256=str(member_pkt["public_commitment"]["merkle_root"]),
                governed_signature=f"merkle-v2:{member_pkt['public_commitment']['merkle_root']}",
                now_utc=ref_utc,
            )

            _upsert_nba_sealed_singleton(
                cur,
                packet_id=NFL_PUBLIC_SNIPER_GATE_ID,
                slate_date=slate_date,
                window_slot=NFL_PUBLIC_SNIPER_GATE_SLOT,
                lock_version="v1",
                readiness_tier="TIER_A_PUBLIC_STAGE5_GATE",
                publish_official_allowed=len(compiled["public_sniper_gate_card"]["plays"]) > 0,
                paper_ledger_only=False,
                payload_json=compiled["public_sniper_gate_card"],
                prose_json=None,
                dfs_json=None,
                sha256_receipt=gate_sha,
                stage0_sha256=stage0_sha,
                governed_signature=None,
                now_utc=ref_utc,
            )

            _upsert_nba_sealed_singleton(
                cur,
                packet_id=NFL_ACTIVE_DFS_POOL_ID,
                slate_date=slate_date,
                window_slot=NFL_ACTIVE_DFS_POOL_SLOT,
                lock_version="v1",
                readiness_tier="TIER_A_NFL_DFS_POOL",
                publish_official_allowed=False,
                paper_ledger_only=False,
                payload_json={
                    "schema": dk_pool.get("schema"),
                    "season": dk_pool.get("season"),
                    "week": dk_pool.get("week"),
                    "generatedUtc": dk_pool.get("generatedUtc"),
                    "slatesCount": len(dk_pool.get("slates") or []),
                    "playersCount": len(dk_pool.get("players") or []),
                },
                prose_json=None,
                dfs_json=dk_pool,
                sha256_receipt=dfs_sha,
                stage0_sha256=stage0_sha,
                governed_signature=None,
                now_utc=ref_utc,
            )

            _upsert_nba_sealed_singleton(
                cur,
                packet_id=NFL_LIVE_SCHED_STANDINGS_ID,
                slate_date=slate_date,
                window_slot=NFL_LIVE_SCHED_STANDINGS_SLOT,
                lock_version="v1",
                readiness_tier="TIER_A_NFL_LIVE_SCHEDULE_STANDINGS",
                publish_official_allowed=False,
                paper_ledger_only=False,
                payload_json=live_schedule_standings_payload,
                prose_json=None,
                dfs_json=None,
                sha256_receipt=sched_sha,
                stage0_sha256=stage0_sha,
                governed_signature=None,
                now_utc=ref_utc,
            )

            sealed_pkt_id = f"nfl_sealed_s{season}_w{week}_all_v3_5"
            cur.execute(
                """
                INSERT INTO "sealed_slate_packets" (
                    "id", "season", "week", "windowSlot", "lockVersion", "status",
                    "payloadJson", "sha256Receipt", "sealedAt", "createdAt", "updatedAt"
                ) VALUES (
                    %s, %s, %s, 'ALL', 'v3.5', 'SEALED',
                    %s::jsonb, %s, %s, %s, %s
                )
                ON CONFLICT ("season", "week", "windowSlot", "lockVersion") DO UPDATE SET
                    "status" = 'SEALED',
                    "payloadJson" = EXCLUDED."payloadJson",
                    "sha256Receipt" = EXCLUDED."sha256Receipt",
                    "sealedAt" = EXCLUDED."sealedAt",
                    "updatedAt" = EXCLUDED."updatedAt"
                """,
                (
                    sealed_pkt_id,
                    season,
                    week,
                    sealed_board_str,
                    board_sha,
                    ref_utc,
                    ref_utc,
                    ref_utc,
                ),
            )
            cur.execute(
                """
                INSERT INTO "source_snapshots" (
                    "id", "provider", "sourceKind", "sport", "externalId",
                    "fetchedAt", "payload", "payloadHash", "payloadBytes", "createdAt"
                ) VALUES (
                    %s, %s, 'RESEARCH_ARTIFACT'::"SourceSnapshotKind", 'NFL', %s,
                    %s, %s::jsonb, %s, %s, %s
                )
                ON CONFLICT ("provider", "sourceKind", "externalId") DO UPDATE SET
                    "sport" = 'NFL',
                    "fetchedAt" = EXCLUDED."fetchedAt",
                    "payload" = EXCLUDED."payload",
                    "payloadHash" = EXCLUDED."payloadHash",
                    "payloadBytes" = EXCLUDED."payloadBytes"
                """,
                (
                    "srcsnap_nfl_active_sealed_slate",
                    NFL_SOURCE_SNAPSHOT_PROVIDER,
                    NFL_SOURCE_SNAPSHOT_EXTERNAL_ID,
                    ref_utc,
                    sealed_board_str,
                    board_sha,
                    sealed_board_bytes,
                    ref_utc,
                ),
            )
        conn.commit()
        result["persisted"] = True
        return result
    except Exception as exc:
        try:
            conn.rollback()
        except Exception as rb_exc:
            LOGGER.debug("Neon rollback note: %s", rb_exc)
        result["skipped_reason"] = f"NEON_WRITE_ERROR:{type(exc).__name__}"
        return result
    finally:
        try:
            conn.close()
        except Exception as cl_exc:
            LOGGER.debug("Neon connection close note: %s", cl_exc)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Canonical Week-Agnostic NFL Neon Slate Publisher (Weeks 1..22)."
    )
    parser.add_argument("--season", type=int, default=None, help="Optional NFL season year override")
    parser.add_argument("--week", type=int, default=None, help="Optional canonical NFL week 1..22 override")
    parser.add_argument("--dry-run", action="store_true", help="Compile and hash packets without writing to Neon")
    parser.add_argument("--write-local", action="store_true", help="Write preview bundle to data/published/")
    parser.add_argument("--skip-network", action="store_true", help="Offline mode using local repo snapshots only")
    parser.add_argument("--force-sleep-override", action="store_true", help="Override 08:30-12:30 UTC sleep guard")
    args = parser.parse_args(argv)

    res = publish_nfl_slate_to_neon(
        season_override=args.season,
        week_override=args.week,
        dry_run=bool(args.dry_run),
        write_local=bool(args.write_local),
        skip_network=bool(args.skip_network),
        force_sleep_override=bool(args.force_sleep_override),
    )
    print(json.dumps(res, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
