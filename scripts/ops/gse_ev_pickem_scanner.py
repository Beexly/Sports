#!/usr/bin/env python3
"""
GSE Multi-Sport Soft-Book & Correlated Pick'em +EV Scanner.

Pulls live unauthenticated boards from:
  - PrizePicks Partner API (NFL=9, NBA=7, NHL=8, CFB=15)
  - Underdog Fantasy v2 API (NFL, NBA, NHL, CFB)

Matches against de-vigged Pinnacle sharp consensus lines (when present on disk/DB)
AND detects cross-book soft-line discrepancies (PrizePicks line vs Underdog line
or Underdog asymmetric higher/lower pricing) across all 4 sports year-round.

Writes pure-JSON output to `data/ev/live_ev_board.json` (never invents odds).
"""

from __future__ import annotations

import argparse
import email.utils
import hashlib
import json
import logging
import math
import os
import re
import sys
import time
import unicodedata
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple
from zoneinfo import ZoneInfo

NBA_ET_TZ = ZoneInfo("America/New_York")

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from scripts.ops.runtime_kill_switch import RuntimeGovernanceGuard  # noqa: E402

EV_OUT_PATH = REPO_ROOT / "data" / "ev" / "live_ev_board.json"
EV_CURSOR_PATH = REPO_ROOT / "data" / "ev" / ".ev_change_hash_cursors.sqlite"


def resolve_latest_nfl_stage0_path(repo_root: Path = REPO_ROOT) -> Path:
    nfl_dir = repo_root / "data" / "nflverse"
    published_active = repo_root / "data" / "published" / "stage0_truth_active.json"

    def _week_num(p: Path) -> int:
        m = re.search(r"_w(\d+)\.json$", p.name)
        return int(m.group(1)) if m else -1

    week_files = (
        sorted(nfl_dir.glob("stage0_truth_s2026_w*.json"), key=_week_num, reverse=True)
        if nfl_dir.is_dir()
        else []
    )
    if published_active.is_file():
        try:
            active_doc = json.loads(published_active.read_text(encoding="utf-8"))
            active_week = int(active_doc.get("week") or 0)
        except (OSError, ValueError, TypeError):
            active_week = 0
        top_file_week = _week_num(week_files[0]) if week_files else -1
        if active_week >= top_file_week:
            return published_active
    if week_files:
        return week_files[0]
    return nfl_dir / "stage0_truth_s2026_w12.json"


STAGE0_NFL_PATH = resolve_latest_nfl_stage0_path(REPO_ROOT)
STAGE0_W12_PATH = STAGE0_NFL_PATH
STAGE0_NBA_PATH = REPO_ROOT / "data" / "nba" / "stage0_truth_latest.json"
NBA_26_PACKET_PATH = REPO_ROOT / "data" / "nba" / "nba_26_layer_sample_packet.json"
PINNACLE_SNAPSHOT_GLOB = "pinnacle_360_*.json"

PINNACLE_ARCADIA_BASE = "https://guest.api.arcadia.pinnacle.com/0.1/leagues"
PRIZEPICKS_BASE = "https://partner-api.prizepicks.com/projections"
UNDERDOG_BASE = "https://api.underdogfantasy.com/v2/over_under_lines"

LEAGUES: Dict[str, Dict[str, Any]] = {
    "NFL": {"prizepicks_id": 9, "underdog_id": "NFL", "pinnacle_id": 889},
    "NBA": {"prizepicks_id": 7, "underdog_id": "NBA", "pinnacle_id": 487},
    "NHL": {"prizepicks_id": 8, "underdog_id": "NHL", "pinnacle_id": 1456},
    "CFB": {"prizepicks_id": 15, "underdog_id": "CFB", "pinnacle_id": None},
}

PRIZEPICKS_ID_TO_SPORT: Dict[str, str] = {
    str(cfg["prizepicks_id"]): sp for sp, cfg in LEAGUES.items() if cfg.get("prizepicks_id") is not None
}

# Exact Pick'em payout breakeven per leg
BREAKEVEN_2_POWER = 1.0 / math.sqrt(3.0)  # ~0.57735 (3x payout on 2/2)
BREAKEVEN_5_FLEX = 0.5434                 # 5-pick Flex (10x / 2x / 0.4x)
BREAKEVEN_6_FLEX = 0.5421                 # 6-pick Flex (25x / 2x / 0.4x)
MIN_EV_5FLEX_PCT = 3.0
STALE_LINE_MAX_MINUTES = 15
HARD_EXCLUDED_PLAYERS: Set[str] = {"tee higgins"}
EXCLUDED_CROSSBOOK_STATS: Set[str] = {"fantasy_score", "fantasy_points", "fp"}
HIGH_ALTITUDE_NBA_TEAMS: Set[str] = {"DEN", "UTA"}

STAT_ALIAS_MAP: Dict[str, str] = {
    "passing_yds": "pass_yds",
    "pass_yards": "pass_yds",
    "passing_yards": "pass_yds",
    "pass_yds": "pass_yds",
    "passing_tds": "pass_tds",
    "pass_tds": "pass_tds",
    "touchdown_passes": "pass_tds",
    "passing_attempts": "pass_att",
    "pass_attempts": "pass_att",
    "passing_att": "pass_att",
    "pass_att": "pass_att",
    "passing_completions": "pass_comp",
    "passing_comps": "pass_comp",
    "completions": "pass_comp",
    "pass_completions": "pass_comp",
    "pass_comp": "pass_comp",
    "interceptions": "ints",
    "passing_interceptions": "ints",
    "passing_ints": "ints",
    "pass_ints": "ints",
    "int": "ints",
    "rushing_yds": "rush_yds",
    "rush_yards": "rush_yds",
    "rushing_yards": "rush_yds",
    "rush_yds": "rush_yds",
    "rushing_attempts": "rush_att",
    "rush_attempts": "rush_att",
    "rushing_att": "rush_att",
    "rush_att": "rush_att",
    "carries": "rush_att",
    "receiving_yds": "rec_yds",
    "rec_yards": "rec_yds",
    "receiving_yards": "rec_yds",
    "rec_yds": "rec_yds",
    "receiving_rec": "receptions",
    "receptions": "receptions",
    "rush_plus_rec_yds": "rush_rec_yds",
    "rushing_receiving_yards": "rush_rec_yds",
    "rushing_and_receiving_yds": "rush_rec_yds",
    "rush_and_rec_yds": "rush_rec_yds",
    "rush_receiving_yds": "rush_rec_yds",
    "rush_rec_yards": "rush_rec_yds",
    "rush_rec_yds": "rush_rec_yds",
    "pass_rush_yds": "pass_rush_yds",
    "passing_rushing_yards": "pass_rush_yds",
    "passing_and_rushing_yds": "pass_rush_yds",
    "field_goals": "fg_made",
    "field_goals_made": "fg_made",
    "fg_made": "fg_made",
    "extra_points_made": "xp_made",
    "xp_made": "xp_made",
    "kicking_points": "kicking_points",
    "points": "pts",
    "pts": "pts",
    "rebounds": "reb",
    "rebs": "reb",
    "reb": "reb",
    "assists": "ast",
    "asts": "ast",
    "ast": "ast",
    "steals": "stl",
    "stl": "stl",
    "blocks": "blk",
    "blk": "blk",
    "blks_stls": "stocks",
    "blocks_steals": "stocks",
    "stocks": "stocks",
    "turnovers": "tov",
    "tov": "tov",
    "pts_rebs_asts": "pra",
    "points_rebs_asts": "pra",
    "points_rebounds_assists": "pra",
    "pra": "pra",
    "pts_rebs": "pts_rebs",
    "points_rebounds": "pts_rebs",
    "pts_asts": "pts_asts",
    "points_assists": "pts_asts",
    "rebs_asts": "rebs_asts",
    "rebounds_assists": "rebs_asts",
    "threes_made": "threes",
    "three_pointers_made": "threes",
    "three_points_made": "threes",
    "three_pointers": "threes",
    "3pm": "threes",
    "3_pointers_made": "threes",
    "3_pt_made": "threes",
    "threes": "threes",
    "shots_on_goal": "sog",
    "shots": "sog",
    "sog": "sog",
    "goals": "goals",
    "saves": "saves",
    "goalie_saves": "saves",
    "goals_against": "goals_allowed",
    "goals_allowed": "goals_allowed",
    "blocked_shots": "blocked_shots",
    "touchdowns": "anytime_td",
    "anytime_tds": "anytime_td",
    "rush_rec_tds": "anytime_td",
}

SAME_TEAM_CORRELATIONS: Dict[Tuple[str, str], float] = {
    ("pass_yds", "rec_yds"): 0.48,
    ("pass_yds", "receptions"): 0.36,
    ("pass_tds", "rec_yds"): 0.35,
    ("pass_att", "receptions"): 0.34,
    ("pass_comp", "receptions"): 0.38,
    ("pts", "ast"): 0.24,
}


def ascii_clean(text: str) -> str:
    norm = unicodedata.normalize("NFKD", str(text or ""))
    return norm.encode("ascii", "ignore").decode("ascii").strip()


def normalize_name(name: str) -> str:
    ascii_text = ascii_clean(name)
    cleaned = "".join(ch.lower() if ch.isalnum() or ch.isspace() else " " for ch in ascii_text)
    tokens = [t for t in cleaned.split() if t not in {"jr", "sr", "ii", "iii", "iv"}]
    return " ".join(tokens)


def normalize_stat(raw_stat: str, sport: str = "") -> str:
    key = "_".join(normalize_name(raw_stat).split())
    key = re.sub(r"_incl_overtime$", "", key)
    key = re.sub(r"^total_", "", key).strip("_")
    if sport.upper() == "NFL" and key == "assists":
        return "def_assists"
    return STAT_ALIAS_MAP.get(key, key)


def load_stage0_excluded_players(repo_root: Path = REPO_ROOT) -> Set[str]:
    out: Set[str] = set(HARD_EXCLUDED_PLAYERS)
    nfl_dir = repo_root / "data" / "nflverse"

    def _week_num(p: Path) -> int:
        m = re.search(r"w(?:eek)?_?(\d+)", p.name, re.I)
        return int(m.group(1)) if m else -1

    resolved_latest = resolve_latest_nfl_stage0_path(repo_root)
    candidates: List[Path] = [resolved_latest]
    published_active = repo_root / "data" / "published" / "stage0_truth_active.json"
    if published_active not in candidates:
        candidates.append(published_active)
    if nfl_dir.is_dir():
        week_files = sorted(nfl_dir.glob("stage0_truth_s2026_w*.json"), key=_week_num, reverse=True)
        for wf in week_files:
            if wf not in candidates:
                candidates.append(wf)

    for stage0_path in candidates:
        if not stage0_path.is_file():
            continue
        try:
            doc = json.loads(stage0_path.read_text(encoding="utf-8"))
            for key in ("excluded_players", "excluded_players_union"):
                for item in doc.get(key) or []:
                    raw = (
                        item
                        if isinstance(item, str)
                        else (item.get("player_name") or item.get("name") or "")
                    )
                    nk = normalize_name(str(raw))
                    if nk:
                        out.add(nk)
            break
        except (OSError, ValueError) as exc:
            logging.getLogger(__name__).warning("stage0 excluded players load failed (%s): %s", stage0_path, exc)

    live_dir = repo_root / "data" / "live"
    if live_dir.is_dir():
        espn_caches = sorted(
            live_dir.glob("week*_espn_stage0_live_cache.json"),
            key=_week_num,
            reverse=True,
        )
        blocked_statuses = {"out", "injured reserve", "ir", "inactive", "suspended"}
        for cache_path in espn_caches:
            if not cache_path.is_file():
                continue
            try:
                cache_doc = json.loads(cache_path.read_text(encoding="utf-8"))
                teams = cache_doc.get("teams") or {}
                if isinstance(teams, dict):
                    for team_data in teams.values():
                        if not isinstance(team_data, dict):
                            continue
                        roster = team_data.get("roster") or {}
                        if not isinstance(roster, dict):
                            continue
                        for pkey, entry in roster.items():
                            if not isinstance(entry, dict):
                                continue
                            st = str(entry.get("status") or "").strip().lower()
                            inj = str(entry.get("inj_status") or "").strip().lower()
                            if st in blocked_statuses or inj in blocked_statuses:
                                raw_name = entry.get("name") or pkey
                                nk = normalize_name(str(raw_name))
                                if nk:
                                    out.add(nk)
                break
            except (OSError, ValueError) as exc:
                logging.getLogger(__name__).warning("live espn cache load failed (%s): %s", cache_path, exc)
    return out


def _current_us_slate_date(now: Optional[datetime] = None) -> str:
    ref = now or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    return ref.astimezone(NBA_ET_TZ).strftime("%Y-%m-%d")


def load_stage0_nba_excluded_players(
    repo_root: Path = REPO_ROOT,
    current_slate_date: Optional[str] = None,
) -> Set[str]:
    out: Set[str] = set()
    target_slate_date = current_slate_date or _current_us_slate_date()
    nba_dir = repo_root / "data" / "nba"
    candidates: List[Path] = [nba_dir / "stage0_truth_latest.json"]
    if nba_dir.is_dir():
        dated = sorted(nba_dir.glob("stage0_truth_????-??-??.json"), reverse=True)
        candidates.extend(dated)
    for stage0_path in candidates:
        if not stage0_path.is_file():
            continue
        try:
            doc = json.loads(stage0_path.read_text(encoding="utf-8"))
            doc_slate = str(doc.get("slate_date") or "").strip()[:10]
            if doc_slate and doc_slate != target_slate_date:
                continue
            for key in ("scratched_players", "doubtful_players", "book_pulled_star_names"):
                for item in doc.get(key) or []:
                    raw = item if isinstance(item, str) else (item.get("player_name") or item.get("name") or "")
                    nk = normalize_name(str(raw))
                    if nk:
                        out.add(nk)
            break
        except Exception:
            continue
    return out


def _parse_iso_date(raw: Any) -> Optional[date]:
    txt = str(raw or "").strip()[:10]
    if not txt:
        return None
    try:
        return date.fromisoformat(txt)
    except ValueError:
        return None


def _has_fresh_nba_stage0_truth(
    repo_root: Path = REPO_ROOT,
    current_slate_date: Optional[str] = None,
    max_date_delta_days: int = 1,
) -> bool:
    target_date = _parse_iso_date(current_slate_date or _current_us_slate_date())
    if target_date is None:
        return False
    nba_dir = repo_root / "data" / "nba"
    candidates: List[Path] = [nba_dir / f"stage0_truth_{target_date.isoformat()}.json", nba_dir / "stage0_truth_latest.json"]
    for cand in candidates:
        if not cand.is_file():
            continue
        try:
            doc = json.loads(cand.read_text(encoding="utf-8"))
            doc_date = _parse_iso_date(doc.get("slate_date"))
            if doc_date is not None and abs((target_date - doc_date).days) <= max_date_delta_days:
                return True
        except Exception:
            continue
    return False


def load_nba_situational_context(
    repo_root: Path = REPO_ROOT,
    current_slate_date: Optional[str] = None,
    max_date_delta_days: int = 1,
) -> Dict[str, Dict[str, Any]]:
    """Loads per-team NBA Stage-0 / situational tags strictly from date-fresh workflow dossiers."""
    team_ctx: Dict[str, Dict[str, Any]] = {}
    target_date = _parse_iso_date(current_slate_date or _current_us_slate_date())

    engine_nba_dir = repo_root / "data" / "engine" / "nba"
    if engine_nba_dir.is_dir() and target_date is not None:
        for dossier_path in sorted(engine_nba_dir.glob("nba_workflow_dossier_*.json")):
            try:
                doc = json.loads(dossier_path.read_text(encoding="utf-8"))
                doc_date = _parse_iso_date(doc.get("slate_date"))
                if doc_date is None:
                    m = re.search(r"nba_workflow_dossier_(\d{4}-\d{2}-\d{2})_", dossier_path.name)
                    doc_date = _parse_iso_date(m.group(1)) if m else None
                if doc_date is None or abs((target_date - doc_date).days) > max_date_delta_days:
                    continue

                home = str(doc.get("home_team") or "").upper()
                away = str(doc.get("away_team") or "").upper()
                matchup = str(doc.get("matchup") or (f"{away}@{home}" if away and home else ""))
                s0 = doc.get("stage0_roster_gate") or {}
                s1 = doc.get("stage1_26_layer_context") or {}
                l01 = s1.get("l01_schedule") or {}
                l25 = s1.get("l25_rules_firewall") or {}
                s2 = doc.get("stage2_simulation") or {}
                expected_margin = float(s2.get("expected_margin") or 0.0)
                b2b_alt_blow = float(l25.get("b2b_x_altitude_x_blowout") or 0.0)
                is_alt = home in HIGH_ALTITUDE_NBA_TEAMS
                for side, tm in (("home", home), ("away", away)):
                    if not tm:
                        continue
                    blow_flag = abs(expected_margin) >= 8.0 or b2b_alt_blow >= 0.20
                    team_ctx[tm] = {
                        "slate_date": doc_date.isoformat(),
                        "b2b": bool(l01.get(f"{side}_is_b2b")),
                        "altitude": is_alt,
                        "blowout_risk": blow_flag,
                        "expected_margin": round(expected_margin, 2),
                        "effective_spot": str(l01.get(f"{side}_effective_spot") or "NORMAL_REST"),
                        "matchup": matchup,
                        "stage0_verified": bool(s0.get("stage0_receipt_sha256")),
                    }
            except Exception:
                continue
    return team_ctx


def _attach_nba_situational_context(
    edges: List[Dict[str, Any]],
    repo_root: Path = REPO_ROOT,
    current_slate_date: Optional[str] = None,
) -> None:
    nba_edges = [e for e in edges if str(e.get("sport") or "").upper() == "NBA"]
    if not nba_edges:
        return
    effective_slate_date = current_slate_date or _current_us_slate_date()
    team_ctx = load_nba_situational_context(repo_root=repo_root, current_slate_date=effective_slate_date)
    stage0_ok = _has_fresh_nba_stage0_truth(repo_root=repo_root, current_slate_date=effective_slate_date)
    for e in nba_edges:
        tm = str(e.get("team") or "").upper()
        ctx = team_ctx.get(tm)
        tags: List[str] = []
        if ctx:
            e["nba_situational"] = ctx
            if ctx.get("b2b"):
                tags.append("b2b")
            if ctx.get("altitude"):
                tags.append("altitude")
            if ctx.get("blowout_risk"):
                tags.append("blowout_risk")
            if ctx.get("stage0_verified") or stage0_ok:
                tags.append("stage0_verified")
                e["stage0_verified"] = True
        elif stage0_ok:
            tags.append("stage0_verified")
            e["stage0_verified"] = True
        if tags:
            e["situational_tags"] = tags


def american_to_implied_prob(odds: float) -> float:
    if odds == 0:
        raise ValueError("American odds cannot be 0")
    if odds < 0:
        return abs(odds) / (abs(odds) + 100.0)
    return 100.0 / (odds + 100.0)


def devig_multiplicative(over_american: float, under_american: float) -> Tuple[float, float]:
    p_over_raw = american_to_implied_prob(over_american)
    p_under_raw = american_to_implied_prob(under_american)
    total = p_over_raw + p_under_raw
    if total <= 0:
        raise ValueError("Invalid implied probability sum")
    return p_over_raw / total, p_under_raw / total


def pickem_ev_pct(fair_prob: float, breakeven_prob: float = BREAKEVEN_5_FLEX) -> float:
    """Approximate per-leg edge/EV relative to pick'em breakeven threshold."""
    if breakeven_prob <= 0:
        return 0.0
    return ((fair_prob - breakeven_prob) / breakeven_prob) * 100.0


def quarter_kelly_stake(fair_prob: float, decimal_odds: float = 1.84, max_units: float = 1.5) -> float:
    b = decimal_odds - 1.0
    if b <= 0:
        return 0.0
    full_kelly = ((fair_prob * (b + 1.0)) - 1.0) / b
    if full_kelly <= 0:
        return 0.0
    return round(min(max_units, max(0.0, full_kelly * 0.25 * 20.0)), 2)


def is_snapshot_fresh(updated_at_iso: Optional[str], now: datetime, max_age_minutes: int = STALE_LINE_MAX_MINUTES) -> Tuple[bool, Optional[float]]:
    if not updated_at_iso:
        return False, None
    try:
        iso = updated_at_iso.replace("Z", "+00:00")
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        age_min = (now - dt).total_seconds() / 60.0
        # Future updated_at shouldn't happen; allow minor clock skew up to 5 min, strictly < max_age_minutes
        return (-5.0 <= age_min < float(max_age_minutes)), round(max(0.0, age_min), 1)
    except Exception:
        return False, None


def fetch_json_with_timestamp(url: str, timeout: int = 12) -> Tuple[Optional[Any], Optional[str]]:
    for attempt in range(3):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status != 200:
                    return None, None
                raw_date = resp.headers.get("Date")
                fetched_iso: Optional[str] = None
                if raw_date:
                    try:
                        dt = email.utils.parsedate_to_datetime(raw_date)
                        if dt.tzinfo is None:
                            dt = dt.replace(tzinfo=timezone.utc)
                        fetched_iso = dt.astimezone(timezone.utc).isoformat()
                    except Exception:
                        fetched_iso = None
                data = json.loads(resp.read().decode("utf-8"))
                return data, fetched_iso
        except Exception as exc:
            if getattr(exc, "code", None) == 429 and attempt < 2:
                time.sleep(3.2 * (attempt + 1))
                continue
            return None, None
    return None, None


def fetch_json(url: str, timeout: int = 12) -> Optional[Any]:
    data, _ = fetch_json_with_timestamp(url, timeout=timeout)
    return data


def _extract_prizepicks_players(payload: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
    players: Dict[str, Dict[str, str]] = {}
    for inc in payload.get("included") or []:
        if isinstance(inc, dict) and inc.get("type") == "new_player":
            pid = str(inc.get("id") or "")
            attrs = inc.get("attributes") or {}
            if pid:
                players[pid] = {
                    "name": ascii_clean(str(attrs.get("display_name") or attrs.get("name") or "")),
                    "team": ascii_clean(str(attrs.get("team") or "")).upper(),
                    "position": ascii_clean(str(attrs.get("position") or "")),
                }
    return players


def _parse_prizepicks_item(
    item: Dict[str, Any],
    sport: str,
    players: Dict[str, Dict[str, str]],
    fetched_at_iso: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    attrs = item.get("attributes") or {}
    if attrs.get("odds_type") not in (None, "standard"):
        return None
    if attrs.get("is_promo") is True or attrs.get("flash_sale_line_score") is not None:
        return None
    status_val = str(attrs.get("status") or "pre_game").lower()
    if status_val not in ("pre_game", ""):
        return None
    pid = str((((item.get("relationships") or {}).get("new_player") or {}).get("data") or {}).get("id") or "")
    pinfo = players.get(pid, {})
    pname = pinfo.get("name") or ""
    if not pname or "+" in pname:
        return None
    stat_raw = ascii_clean(str(attrs.get("stat_type") or ""))
    if not stat_raw or "(combo)" in stat_raw.lower():
        return None
    try:
        line = float(attrs.get("line_score"))
    except (TypeError, ValueError):
        return None
    if not math.isfinite(line):
        return None
    stat_key = normalize_stat(stat_raw, sport)
    if stat_key.startswith("period_") or re.match(r"^(1h|1q|2h)_", stat_key):
        return None
    return {
        "book": "PrizePicks",
        "sport": sport,
        "player_name": pname,
        "player_key": normalize_name(pname),
        "team": pinfo.get("team") or "",
        "position": pinfo.get("position") or "",
        "stat_display": stat_raw,
        "stat_key": stat_key,
        "line": line,
        "start_time": attrs.get("start_time"),
        "updated_at": attrs.get("updated_at"),
        "snapshot_fetched_at": fetched_at_iso,
        "matchup": ascii_clean(str(attrs.get("description") or "")),
        "higher_prob_implied": BREAKEVEN_5_FLEX,
        "lower_prob_implied": BREAKEVEN_5_FLEX,
    }


def parse_prizepicks_payload(
    payload: Dict[str, Any],
    sport: str,
    fetched_at_iso: Optional[str] = None,
) -> List[Dict[str, Any]]:
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        return []
    players = _extract_prizepicks_players(payload)
    rows: List[Dict[str, Any]] = []
    for item in payload["data"]:
        parsed = _parse_prizepicks_item(item, sport, players, fetched_at_iso=fetched_at_iso)
        if parsed is not None:
            rows.append(parsed)
    return rows


def parse_multi_prizepicks_payload(
    payload: Dict[str, Any],
    allowed_sports: Set[str],
    fetched_at_iso: Optional[str] = None,
) -> List[Dict[str, Any]]:
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        return []
    players = _extract_prizepicks_players(payload)
    rows: List[Dict[str, Any]] = []
    for item in payload["data"]:
        lid = str((((item.get("relationships") or {}).get("league") or {}).get("data") or {}).get("id") or "")
        sport = PRIZEPICKS_ID_TO_SPORT.get(lid)
        if not sport or sport not in allowed_sports:
            continue
        parsed = _parse_prizepicks_item(item, sport, players, fetched_at_iso=fetched_at_iso)
        if parsed is not None:
            rows.append(parsed)
    return rows


def parse_underdog_payload(
    payload: Dict[str, Any],
    sport: str,
    fetched_at_iso: Optional[str] = None,
) -> List[Dict[str, Any]]:
    if not isinstance(payload, dict) or not isinstance(payload.get("over_under_lines"), list):
        return []

    team_id_to_abbr: Dict[str, str] = {}
    match_id_to_start: Dict[str, str] = {}
    for gm in payload.get("games") or []:
        if gm.get("id") is not None and gm.get("scheduled_at"):
            match_id_to_start[str(gm["id"])] = str(gm["scheduled_at"])
        parts = [p.strip().upper() for p in str(gm.get("abbreviated_title") or "").split("@")]
        if len(parts) == 2 and parts[0] and parts[1]:
            if gm.get("away_team_id"):
                team_id_to_abbr[str(gm["away_team_id"])] = ascii_clean(parts[0]).upper()
            if gm.get("home_team_id"):
                team_id_to_abbr[str(gm["home_team_id"])] = ascii_clean(parts[1]).upper()

    app_map: Dict[str, Dict[str, str]] = {}
    for app in payload.get("appearances") or []:
        if app.get("id") and app.get("player_id"):
            aid = str(app["id"])
            mid = str(app.get("match_id") or "")
            tid = str(app.get("team_id") or "")
            app_map[aid] = {
                "player_id": str(app["player_id"]),
                "start_time": match_id_to_start.get(mid, ""),
                "team_abbr": team_id_to_abbr.get(tid, ""),
            }

    players: Dict[str, Dict[str, str]] = {}
    for pl in payload.get("players") or []:
        pid = str(pl.get("id") or "")
        if pid:
            full = ascii_clean(f"{pl.get('first_name') or ''} {pl.get('last_name') or ''}")
            pl_tid = str(pl.get("team_id") or "")
            resolved_team = ascii_clean(
                str(pl.get("team_name") or pl.get("team") or team_id_to_abbr.get(pl_tid, "") or "")
            ).upper()
            players[pid] = {
                "name": full,
                "team": resolved_team,
                "position": ascii_clean(str(pl.get("position_display_name") or "")),
            }

    rows: List[Dict[str, Any]] = []
    for line_obj in payload["over_under_lines"]:
        if str(line_obj.get("status") or "") != "active":
            continue
        ou = line_obj.get("over_under") or {}
        app_stat = ou.get("appearance_stat") or {}
        aid = str(app_stat.get("appearance_id") or "")
        ainfo = app_map.get(aid, {})
        pid = ainfo.get("player_id", "")
        pinfo = players.get(pid, {})
        pname = pinfo.get("name") or ""
        stat_raw = ascii_clean(str(app_stat.get("stat") or app_stat.get("display_stat") or ""))
        if not pname or not stat_raw or stat_raw.lower().startswith("period_"):
            continue
        try:
            line_val = float(line_obj.get("stat_value"))
        except (TypeError, ValueError):
            continue
        if not math.isfinite(line_val):
            continue

        higher_mult = None
        lower_mult = None
        higher_am = None
        lower_am = None
        for opt in line_obj.get("options") or []:
            raw_mult = opt.get("payout_multiplier")
            raw_dec = opt.get("decimal_price")
            raw_am = opt.get("american_price")
            mult = None
            try:
                if raw_mult is not None and str(raw_mult).strip() != "":
                    mult = float(raw_mult)
                elif raw_dec is not None and str(raw_dec).strip() != "":
                    dec_val = float(raw_dec)
                    if 0.85 <= dec_val <= 1.25:
                        mult = dec_val
                    elif 1.75 <= dec_val <= 2.08:
                        mult = 1.0
            except (TypeError, ValueError):
                mult = None
            am_val: Optional[int] = None
            if raw_am is not None and str(raw_am).strip() != "":
                try:
                    am_f = float(raw_am)
                    if math.isfinite(am_f) and abs(am_f) >= 100:
                        am_val = int(round(am_f))
                except (TypeError, ValueError):
                    am_val = None
            choice_low = str(opt.get("choice") or "").strip().lower()
            if choice_low in ("higher", "over", "more"):
                higher_mult = mult
                higher_am = am_val
            elif choice_low in ("lower", "under", "fewer"):
                lower_mult = mult
                lower_am = am_val

        # Require active two-way multipliers in [0.85, 1.25] (skip extreme scorchers/boosts)
        if higher_mult is None or lower_mult is None:
            continue
        if not (0.85 <= higher_mult <= 1.25 and 0.85 <= lower_mult <= 1.25):
            continue

        row_out: Dict[str, Any] = {
            "book": "Underdog",
            "sport": sport,
            "player_name": pname,
            "player_key": normalize_name(pname),
            "team": pinfo.get("team") or ainfo.get("team_abbr") or "",
            "position": pinfo.get("position") or "",
            "stat_display": ascii_clean(str(app_stat.get("display_stat") or stat_raw)),
            "stat_key": normalize_stat(stat_raw, sport),
            "line": line_val,
            "start_time": line_obj.get("expires_at") or ainfo.get("start_time") or "",
            "updated_at": line_obj.get("updated_at"),
            "snapshot_fetched_at": fetched_at_iso,
            "matchup": ascii_clean(str(ou.get("title") or "")),
            "higher_decimal_mult": round(higher_mult, 4),
            "lower_decimal_mult": round(lower_mult, 4),
        }
        if higher_am is not None and lower_am is not None:
            row_out["higher_american"] = higher_am
            row_out["lower_american"] = lower_am
        rows.append(row_out)
    return rows


def fetch_live_pinnacle_arcadia_consensus(
    leagues: Iterable[str] = ("NFL", "NBA", "NHL"),
    now: Optional[datetime] = None,
) -> Tuple[Dict[Tuple[str, str, str], Dict[str, Any]], Dict[str, Any]]:
    """Fetches real live unauthenticated Pinnacle Arcadia straight Player Props across NFL/NBA/NHL
    and computes Class B multiplicative de-vigged probabilities (`pa / (pa + pb)`)."""
    now = now or datetime.now(timezone.utc)
    now_ts = now.timestamp()
    lookup: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    status: Dict[str, Any] = {}

    def _parse_iso_ts(raw_iso: Any) -> Optional[float]:
        if not raw_iso:
            return None
        try:
            dt = datetime.fromisoformat(str(raw_iso).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.timestamp()
        except Exception:
            return None

    for sp in leagues:
        cfg = LEAGUES.get(sp) or {}
        lid = cfg.get("pinnacle_id")
        if not lid:
            continue
        mu_url = f"{PINNACLE_ARCADIA_BASE}/{lid}/matchups"
        mk_url = f"{PINNACLE_ARCADIA_BASE}/{lid}/markets/straight"
        matchups, mu_ts = fetch_json_with_timestamp(mu_url)
        markets, mk_ts = fetch_json_with_timestamp(mk_url)
        effective_ts = mk_ts or mu_ts
        fresh, age_min = is_snapshot_fresh(effective_ts, now, STALE_LINE_MAX_MINUTES)
        if not isinstance(matchups, list) or not isinstance(markets, list) or not fresh:
            status[sp] = {"ok": False, "props": 0, "snapshot_age_minutes": age_min}
            continue

        mu_by_id: Dict[Any, Dict[str, Any]] = {
            m.get("id"): m for m in matchups if isinstance(m, dict) and m.get("id") is not None
        }
        covered_prop_ids: Set[Any] = {
            mk.get("matchupId")
            for mk in markets
            if isinstance(mk, dict) and mk.get("type") == "total" and not mk.get("isAlternate")
        }
        parent_ids_to_fetch: List[int] = []
        seen_parents: Set[int] = set()
        for mu in matchups:
            if not isinstance(mu, dict):
                continue
            sp_meta = mu.get("special") or {}
            if sp_meta.get("category") != "Player Props":
                continue
            mu_id = mu.get("id")
            if mu_id in covered_prop_ids:
                continue
            parent_id = mu.get("parentId")
            if not isinstance(parent_id, int) or parent_id in seen_parents:
                continue
            parent_obj = mu_by_id.get(parent_id) or {}
            start_iso = parent_obj.get("startTime") or mu.get("startTime")
            start_ts = _parse_iso_ts(start_iso)
            if start_ts is not None and start_ts <= now_ts:
                continue
            seen_parents.add(parent_id)
            parent_ids_to_fetch.append(parent_id)

        related_parents_fetched = 0
        if parent_ids_to_fetch:
            parent_ids_to_fetch = sorted(parent_ids_to_fetch)[:16]
            seen_market_keys: Set[Tuple[Any, Any, Any, bool]] = {
                (
                    mk.get("matchupId"),
                    mk.get("key"),
                    mk.get("period"),
                    bool(mk.get("isAlternate")),
                )
                for mk in markets
                if isinstance(mk, dict)
            }
            for pid in parent_ids_to_fetch:
                rel_url = f"https://guest.api.arcadia.pinnacle.com/0.1/matchups/{pid}/markets/related/straight"
                rel_mk, _ = fetch_json_with_timestamp(rel_url)
                if not isinstance(rel_mk, list):
                    continue
                related_parents_fetched += 1
                for rmk in rel_mk:
                    if not isinstance(rmk, dict):
                        continue
                    dedup_key = (
                        rmk.get("matchupId"),
                        rmk.get("key"),
                        rmk.get("period"),
                        bool(rmk.get("isAlternate")),
                    )
                    if dedup_key not in seen_market_keys:
                        seen_market_keys.add(dedup_key)
                        markets.append(rmk)

        sport_count = 0
        for mk in markets:
            if not isinstance(mk, dict):
                continue
            if mk.get("type") != "total" or mk.get("isAlternate"):
                continue
            mu = mu_by_id.get(mk.get("matchupId"))
            if not mu:
                continue
            special = mu.get("special") or {}
            if special.get("category") != "Player Props":
                continue

            parent = mu_by_id.get(mu.get("parentId")) or {}
            start_iso = parent.get("startTime") or mu.get("startTime") or mk.get("cutoffAt")
            start_ts = _parse_iso_ts(start_iso)
            if start_ts is None or start_ts <= now_ts:
                continue

            desc = ascii_clean(str(special.get("description") or ""))
            m_desc = re.match(r"^(.+?)\s+Total\s+(.+)$", desc)
            if not m_desc:
                continue
            raw_player = re.sub(r"\s*\([A-Z]{2,5}\)\s*$", "", m_desc.group(1)).strip()
            raw_stat = m_desc.group(2).strip()
            player_key = normalize_name(raw_player)
            stat_key = normalize_stat(raw_stat, sp)
            if not player_key or not stat_key or stat_key == "anytime_td":
                continue

            part_side: Dict[Any, str] = {}
            for p in mu.get("participants") or []:
                nm_low = str(p.get("name") or "").strip().lower()
                if nm_low in ("over", "under") and p.get("id") is not None:
                    part_side[p["id"]] = nm_low

            over_am: Optional[float] = None
            under_am: Optional[float] = None
            over_pts: Optional[float] = None
            under_pts: Optional[float] = None
            for pr in mk.get("prices") or []:
                side = part_side.get(pr.get("participantId"))
                pts = pr.get("points")
                price = pr.get("price")
                if side == "over" and pts is not None and price is not None:
                    over_pts = float(pts)
                    over_am = float(price)
                elif side == "under" and pts is not None and price is not None:
                    under_pts = float(pts)
                    under_am = float(price)

            if (
                over_am is None
                or under_am is None
                or over_pts is None
                or under_pts is None
                or abs(over_pts - under_pts) > 1e-6
                or over_pts <= 0
                or abs(over_am) < 100
                or abs(under_am) < 100
            ):
                continue

            p_over, p_under = devig_multiplicative(over_am, under_am)
            lookup[(sp, player_key, stat_key)] = {
                "sport": sp,
                "player_name": raw_player,
                "stat_display": raw_stat,
                "line": over_pts,
                "fair_over_prob": p_over,
                "fair_under_prob": p_under,
                "over_american": int(round(over_am)),
                "under_american": int(round(under_am)),
                "matchup_id": mk.get("matchupId"),
                "start_time": str(start_iso),
                "updated_at": effective_ts,
            }
            sport_count += 1

        status[sp] = {
            "ok": True,
            "props": sport_count,
            "snapshot_age_minutes": age_min,
            "related_parents_fetched": related_parents_fetched,
        }

    return lookup, status


def load_latest_pinnacle_consensus(repo_root: Path = REPO_ROOT) -> Dict[Any, Dict[str, Any]]:
    """Loads any available local Pinnacle 360 snapshot without fabricating odds."""
    lookup: Dict[Any, Dict[str, Any]] = {}
    search_dirs = [repo_root / "data" / "odds", repo_root / "data" / "ev"]
    files: List[Path] = []
    for d in search_dirs:
        if d.exists():
            files.extend(sorted(d.glob(PINNACLE_SNAPSHOT_GLOB)))
    if not files:
        return lookup
    try:
        latest = json.loads(files[-1].read_text(encoding="utf-8"))
        items = latest if isinstance(latest, list) else latest.get("props") or latest.get("lines") or []
        for item in items:
            pname = normalize_name(str(item.get("player_name") or item.get("playerName") or ""))
            skey = normalize_stat(str(item.get("stat_key") or item.get("market") or ""))
            over_am = item.get("over_american") or item.get("overOdds")
            under_am = item.get("under_american") or item.get("underOdds")
            line_val = item.get("line")
            if not pname or not skey or over_am is None or under_am is None or line_val is None:
                continue
            p_over, p_under = devig_multiplicative(float(over_am), float(under_am))
            lookup[(pname, skey)] = {
                "line": float(line_val),
                "fair_over_prob": p_over,
                "fair_under_prob": p_under,
                "over_american": int(round(float(over_am))),
                "under_american": int(round(float(under_am))),
                "updated_at": item.get("updated_at") or latest.get("generated_at"),
            }
    except Exception:
        return {}
    return lookup


def _load_v59_pickem_kernels() -> Any:
    import sys as _sys
    if str(REPO_ROOT) not in _sys.path:
        _sys.path.insert(0, str(REPO_ROOT))
    from intelligence.kernels import multisport_pickem_dp_nba_nhl_cfb_v59 as _v59_pk
    return _v59_pk


def _load_nba_360_spine() -> Any:
    import sys as _sys
    if str(REPO_ROOT) not in _sys.path:
        _sys.path.insert(0, str(REPO_ROOT))
    from intelligence.nba import nba_360_multi_venue_spine as _nba_spine
    return _nba_spine


def _collect_nba_multi_venue_probs(
    *,
    dk_markets: Optional[Sequence[Mapping[str, Any]]] = None,
    an_splits: Optional[Sequence[Mapping[str, Any]]] = None,
    kalshi_markets: Optional[Sequence[Mapping[str, Any]]] = None,
    live_fetch: bool = False,
) -> Dict[str, Dict[str, float]]:
    """Build market-aligned implied probabilities across DK 42648, ActionNetwork, and Kalshi.

    Keys encode the exact market scope (e.g. ``BOS|moneyline``, ``BOS|spread``,
    ``BOS@NYK|total``, or ``prop|<player_key>|<stat_key>|<line>``) so Sheaf H^1
    never mixes game ML/spread/total markets with player props.
    """
    spine = _load_nba_360_spine()
    by_market: Dict[str, Dict[str, float]] = {}

    if live_fetch:
        if dk_markets is None:
            try:
                dk_markets = spine.fetch_dk_nba_42648_360_markets().get("markets") or []
            except Exception:
                dk_markets = []
        if an_splits is None:
            try:
                an_splits = spine.fetch_actionnetwork_nba_splits().get("splits") or []
            except Exception:
                an_splits = []
        if kalshi_markets is None:
            try:
                kalshi_markets = spine.fetch_kalshi_nba_markets().get("markets") or []
            except Exception:
                kalshi_markets = []

    def _split_matchup_teams(raw_matchup: str) -> Tuple[str, str]:
        if "@" in raw_matchup:
            parts = [spine._norm_team(p.strip()) for p in raw_matchup.split("@", 1)]
            if len(parts) == 2 and parts[0] and parts[1]:
                return parts[0], parts[1]
        toks = [spine._norm_team(t.strip()) for t in re.split(r"[@\s/]+", raw_matchup) if t.strip()]
        toks = [t for t in toks if len(t) in (2, 3, 4) and t.isalpha()]
        if len(toks) >= 2:
            return toks[0], toks[1]
        return "", ""

    for m in dk_markets or []:
        if not isinstance(m, Mapping):
            continue
        fp_a = m.get("fair_prob_a")
        fp_b = m.get("fair_prob_b")
        if fp_a is None or fp_b is None:
            continue
        if m.get("player_key") and m.get("stat_key") and m.get("line") is not None:
            pk_key = f"prop|{normalize_name(str(m['player_key']))}|{str(m['stat_key']).lower()}|{float(m['line'])}"
            by_market.setdefault(pk_key, {}).setdefault("DraftKings_42648", float(fp_a))
            continue

        raw_mkt = str(m.get("market_type") or "").strip().lower()
        if "moneyline" in raw_mkt or raw_mkt == "ml":
            mkt_norm = "moneyline"
        elif "spread" in raw_mkt:
            mkt_norm = "spread"
        elif "total" in raw_mkt:
            mkt_norm = "total"
        else:
            continue

        away_tm, home_tm = _split_matchup_teams(str(m.get("matchup") or "").upper())
        if not away_tm or not home_tm:
            continue
        side_a_low = str(m.get("side_a") or "").strip().lower()
        if mkt_norm in ("moneyline", "spread"):
            if home_tm.lower() in side_a_low or "home" in side_a_low:
                by_market.setdefault(f"{home_tm}|{mkt_norm}", {}).setdefault("DraftKings_42648", float(fp_a))
                by_market.setdefault(f"{away_tm}|{mkt_norm}", {}).setdefault("DraftKings_42648", float(fp_b))
            else:
                by_market.setdefault(f"{away_tm}|{mkt_norm}", {}).setdefault("DraftKings_42648", float(fp_a))
                by_market.setdefault(f"{home_tm}|{mkt_norm}", {}).setdefault("DraftKings_42648", float(fp_b))
        elif mkt_norm == "total":
            over_prob = float(fp_b) if "under" in side_a_low else float(fp_a)
            by_market.setdefault(f"{away_tm}@{home_tm}|total", {}).setdefault("DraftKings_42648", over_prob)

    for sp in an_splits or []:
        if not isinstance(sp, Mapping):
            continue
        raw_mkt = str(sp.get("market_type") or "").strip().lower()
        if "moneyline" in raw_mkt or raw_mkt == "ml":
            mkt_norm = "moneyline"
        elif "spread" in raw_mkt:
            mkt_norm = "spread"
        elif "total" in raw_mkt:
            mkt_norm = "total"
        else:
            continue

        odds = sp.get("odds")
        prob_val: Optional[float] = None
        if odds is not None and float(odds) != 0.0:
            try:
                prob_val = float(spine.american_to_implied_prob(float(odds)))
            except Exception:
                prob_val = None
        if prob_val is None and sp.get("public_money_pct") is not None:
            prob_val = max(0.05, min(0.95, float(sp["public_money_pct"]) / 100.0))
        if prob_val is None:
            continue

        away_tm, home_tm = _split_matchup_teams(str(sp.get("matchup") or "").upper())
        if not away_tm or not home_tm:
            continue
        side_low = str(sp.get("side") or "").strip().lower()
        if mkt_norm in ("moneyline", "spread"):
            if side_low == "away":
                by_market.setdefault(f"{away_tm}|{mkt_norm}", {}).setdefault("ActionNetwork", prob_val)
            elif side_low == "home":
                by_market.setdefault(f"{home_tm}|{mkt_norm}", {}).setdefault("ActionNetwork", prob_val)
        elif mkt_norm == "total" and side_low == "over":
            by_market.setdefault(f"{away_tm}@{home_tm}|total", {}).setdefault("ActionNetwork", prob_val)

    for km in kalshi_markets or []:
        if not isinstance(km, Mapping) or not km.get("ok"):
            continue
        mid_p = km.get("mid_prob")
        if mid_p is None:
            continue
        series = str(km.get("series_ticker") or "").upper()
        ticker = str(km.get("ticker") or "").upper()
        if series == "KXNBAGAME" or ticker.startswith("KXNBAGAME"):
            mkt_norm = "moneyline"
        elif series == "KXNBASPREAD" or ticker.startswith("KXNBASPREAD"):
            mkt_norm = "spread"
        elif series == "KXNBATOTAL" or ticker.startswith("KXNBATOTAL"):
            mkt_norm = "total"
        else:
            continue

        parts = [p for p in ticker.split("-") if p]
        if mkt_norm in ("moneyline", "spread") and parts:
            tail = re.sub(r"[^A-Z]", "", parts[-1])
            if len(tail) == 3:
                tm = spine._norm_team(tail)
                by_market.setdefault(f"{tm}|{mkt_norm}", {}).setdefault("Kalshi", float(mid_p))
        elif mkt_norm == "total" and len(parts) >= 2:
            m_teams = re.search(r"([A-Z]{3})([A-Z]{3})$", parts[1])
            if m_teams:
                away_tm = spine._norm_team(m_teams.group(1))
                home_tm = spine._norm_team(m_teams.group(2))
                by_market.setdefault(f"{away_tm}@{home_tm}|total", {}).setdefault("Kalshi", float(mid_p))

    return by_market


def _attach_nba_wave3_flex_and_sheaf(
    edges: List[Dict[str, Any]],
    nba_venue_probs: Optional[Mapping[str, Mapping[str, float]]] = None,
) -> None:
    """Wire V59 exact multinomial Pick'em Flex DP (PUSH_VOID_DOWNGRADE) and >=3-venue CRC Sheaf H^1 check for NBA."""
    nba_edges = [e for e in edges if str(e.get("sport") or "").upper() == "NBA"]
    if not nba_edges:
        return
    spine = _load_nba_360_spine()
    ext_map = nba_venue_probs or {}
    for e in nba_edges:
        soft_line = float(e.get("soft_line", e.get("line", 0.0)))
        sharp_line = float(e.get("sharp_line", soft_line))
        fair_prob = float(e.get("fair_prob", 0.55))
        p_push_int = float(e.get("p_push_integer", 0.0))
        leg_mult = float(e.get("payout_multiplier") or 1.0)
        leg_spec = {
            "stat_key": str(e.get("stat_key") or "pts"),
            "soft_line": soft_line,
            "sharp_line": sharp_line,
            "direction": str(e.get("direction") or "OVER"),
            "fair_prob": fair_prob,
            "p_push_integer": p_push_int,
            "p_dnp_reboot": 0.01,
        }
        dp5 = spine.evaluate_nba_integer_line_flex_ev([leg_spec] * 5, slip_type="5_flex")
        dp6 = spine.evaluate_nba_integer_line_flex_ev([leg_spec] * 6, slip_type="6_flex")
        roi5 = float(dp5["exact_slip_roi_pct"])
        roi6 = float(dp6["exact_slip_roi_pct"])
        if abs(leg_mult - 1.0) > 1e-6:
            roi5 = round(((1.0 + roi5 / 100.0) * (leg_mult ** 5) - 1.0) * 100.0, 4)
            roi6 = round(((1.0 + roi6 / 100.0) * (leg_mult ** 6) - 1.0) * 100.0, 4)
        e["flex_dp_mode"] = dp5["push_void_downgrade_mode"]
        e["is_integer_line"] = bool(abs(soft_line - round(soft_line)) < 1e-6)
        e["exact_5flex_slip_roi_pct"] = roi5
        e["exact_6flex_slip_roi_pct"] = roi6
        e["push_or_reboot_downgrade_prob"] = dp5["push_or_reboot_downgrade_prob"]

        venue_probs: Dict[str, float] = {
            str(e.get("compare_book") or "Pinnacle"): fair_prob,
        }
        player_k = normalize_name(str(e.get("player_name") or ""))
        stat_k = str(e.get("stat_key") or "").lower()
        prop_lookup_key = f"prop|{player_k}|{stat_k}|{soft_line}"
        tm_key = str(e.get("team") or "").strip().upper()
        matched_ext = ext_map.get(prop_lookup_key)
        if matched_ext is None and tm_key in ext_map:
            matched_ext = ext_map[tm_key]
        for vk, vv in (matched_ext or {}).items():
            if vv is not None:
                venue_probs[str(vk)] = float(vv)
        extra_vp = e.get("extra_venue_probs")
        if isinstance(extra_vp, Mapping):
            for vk, vv in extra_vp.items():
                if vv is not None:
                    venue_probs[str(vk)] = float(vv)

        e["sheaf_venues_count"] = len(venue_probs)
        e["sheaf_venues"] = sorted(venue_probs.keys())
        if len(venue_probs) >= 3:
            sheaf = spine.check_nba_venue_sheaf_consistency(
                venue_probs,
                reference_prob=fair_prob,
                energy_tol=0.05,
                mismatch_tol=0.05,
            )
            e["sheaf_consistency_class"] = sheaf["consistency_class"]
            e["sheaf_h1_dim"] = sheaf["dim_H1"]
            e["sheaf_energy"] = sheaf["energy"]
            e["sheaf_consistent"] = sheaf["passed"]
        else:
            e["sheaf_consistency_class"] = "INSUFFICIENT_VENUES_LT_3"
            e["sheaf_h1_dim"] = 0
            e["sheaf_energy"] = None
            e["sheaf_consistent"] = False


def devig_shin_two_way(over_american: float, under_american: float) -> Tuple[float, float]:
    """Shin (1993) insider-trading devigger correcting heavy-juice FLB on player props."""
    return _load_v59_pickem_kernels().devig_shin_two_way(over_american, under_american)


def build_ev_opportunities(
    prizepicks_rows: Iterable[Dict[str, Any]],
    underdog_rows: Iterable[Dict[str, Any]],
    pinnacle_lookup: Optional[Dict[Any, Dict[str, Any]]] = None,
    now: Optional[datetime] = None,
    require_fresh_minutes: Optional[int] = None,
    sharp_only: bool = False,
    min_ev_5flex_pct: float = MIN_EV_5FLEX_PCT,
    excluded_players: Optional[Set[str]] = None,
    nba_excluded_players: Optional[Set[str]] = None,
    repo_root: Path = REPO_ROOT,
    nba_venue_probs: Optional[Mapping[str, Mapping[str, float]]] = None,
) -> Dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    now_ts = now.timestamp()
    pinnacle_lookup = pinnacle_lookup or {}

    def _parse_ts(raw_iso: Any) -> Optional[float]:
        if not raw_iso:
            return None
        try:
            dt = datetime.fromisoformat(str(raw_iso).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.timestamp()
        except Exception:
            return None

    def _normalize_start_time_iso(*candidates: Any) -> Optional[str]:
        for raw_iso in candidates:
            ts = _parse_ts(raw_iso)
            if ts is not None:
                return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return None

    scratched = set(HARD_EXCLUDED_PLAYERS)
    if excluded_players:
        scratched.update(excluded_players)
    nba_scratched: Set[str] = (
        set(nba_excluded_players)
        if nba_excluded_players is not None
        else load_stage0_nba_excluded_players(
            repo_root=repo_root,
            current_slate_date=_current_us_slate_date(now),
        )
    )
    if excluded_players:
        nba_scratched.update(excluded_players)

    # Never scratch an NBA player who has an active two-way Pinnacle prop in sharp_index
    active_nba_pinnacle_players: Set[str] = set()
    for pk_key, pk_val in pinnacle_lookup.items():
        if not isinstance(pk_key, tuple) or not isinstance(pk_val, Mapping):
            continue
        sp_u = str(pk_key[0]).upper() if len(pk_key) == 3 else str(pk_val.get("sport") or "").upper()
        p_k = str(pk_key[1] if len(pk_key) == 3 else pk_key[0])
        if sp_u == "NBA" and p_k:
            st_ts = _parse_ts(pk_val.get("start_time"))
            if (st_ts is None or st_ts > now_ts) and (
                pk_val.get("fair_over_prob") is not None and pk_val.get("fair_under_prob") is not None
            ):
                active_nba_pinnacle_players.add(p_k)
    nba_scratched.difference_update(active_nba_pinnacle_players)

    v59_pk = _load_v59_pickem_kernels()

    pp_index: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    ud_index: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    for r in prizepicks_rows:
        if (
            r["player_key"] in HARD_EXCLUDED_PLAYERS
            or (r["sport"] == "NFL" and r["player_key"] in scratched)
            or (r["sport"] == "NBA" and r["player_key"] in nba_scratched)
        ):
            continue
        if r["stat_key"] in EXCLUDED_CROSSBOOK_STATS:
            continue
        k = (r["sport"], r["player_key"], r["stat_key"])
        prev = pp_index.get(k)
        if prev is None or ((_parse_ts(r.get("start_time")) or 9e12) < (_parse_ts(prev.get("start_time")) or 9e12)):
            pp_index[k] = r
    for r in underdog_rows:
        if (
            r["player_key"] in HARD_EXCLUDED_PLAYERS
            or (r["sport"] == "NFL" and r["player_key"] in scratched)
            or (r["sport"] == "NBA" and r["player_key"] in nba_scratched)
        ):
            continue
        if r["stat_key"] in EXCLUDED_CROSSBOOK_STATS:
            continue
        k = (r["sport"], r["player_key"], r["stat_key"])
        prev = ud_index.get(k)
        if prev is None or ((_parse_ts(r.get("start_time")) or 9e12) < (_parse_ts(prev.get("start_time")) or 9e12)):
            ud_index[k] = r

    # Build CFB two-way de-vigged Underdog consensus fallback when Pinnacle has 0 CFB props
    has_pinnacle_cfb = any(
        isinstance(k, tuple) and len(k) == 3 and str(k[0]).upper() == "CFB"
        for k in pinnacle_lookup.keys()
    )
    cfb_ud_consensus: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    if not has_pinnacle_cfb:
        for k, ud_row in ud_index.items():
            if k[0] != "CFB":
                continue
            over_am = ud_row.get("higher_american")
            under_am = ud_row.get("lower_american")
            if over_am is None or under_am is None:
                continue
            try:
                p_over_ud, p_under_ud = devig_multiplicative(float(over_am), float(under_am))
                ud_line_val = float(ud_row["line"])
            except (TypeError, ValueError):
                continue
            if not math.isfinite(ud_line_val):
                continue
            cfb_ud_consensus[k] = {
                "sport": "CFB",
                "player_name": ud_row["player_name"],
                "stat_display": ud_row["stat_display"],
                "line": ud_line_val,
                "fair_over_prob": p_over_ud,
                "fair_under_prob": p_under_ud,
                "over_american": int(round(float(over_am))),
                "under_american": int(round(float(under_am))),
                "matchup_id": None,
                "start_time": ud_row.get("start_time"),
                "updated_at": ud_row.get("snapshot_fetched_at") or ud_row.get("updated_at"),
            }

    edges: List[Dict[str, Any]] = []
    fresh_limit = require_fresh_minutes if require_fresh_minutes is not None else STALE_LINE_MAX_MINUTES

    # 1. Sharp vs Soft Pick'em Board (Exact 5/6-Flex DP Slip ROI >= +3.0% + Dynamic Underdog multipliers)
    all_soft = list(pp_index.values()) + list(ud_index.values())
    for row in all_soft:
        team_abbr = str(row.get("team") or "").strip().upper()
        if not team_abbr:
            continue
        soft_start_ts = _parse_ts(row.get("start_time"))
        if soft_start_ts is not None and soft_start_ts <= now_ts:
            continue
        if sharp_only and soft_start_ts is None:
            continue

        sharp = (
            pinnacle_lookup.get((row["sport"], row["player_key"], row["stat_key"]))
            or pinnacle_lookup.get((row["player_key"], row["stat_key"]))
        )
        compare_book = "Pinnacle"
        if not sharp and row["sport"] == "CFB":
            sharp = cfb_ud_consensus.get(("CFB", row["player_key"], row["stat_key"]))
            if sharp:
                compare_book = "Underdog"
        if not sharp:
            continue

        sharp_start_ts = _parse_ts(sharp.get("start_time"))
        if sharp_start_ts is not None:
            if sharp_start_ts <= now_ts:
                continue
            if soft_start_ts is not None and abs(soft_start_ts - sharp_start_ts) > 14 * 3600:
                continue

        soft_ts_iso = row.get("snapshot_fetched_at") or row.get("updated_at")
        sharp_ts_iso = sharp.get("updated_at")
        fresh_soft, age_soft = is_snapshot_fresh(soft_ts_iso, now, fresh_limit)
        fresh_sharp, age_sharp = is_snapshot_fresh(sharp_ts_iso, now, fresh_limit)
        if not (fresh_soft and fresh_sharp) or age_soft is None or age_sharp is None:
            continue
        age = round(max(age_soft, age_sharp), 1)
        if age >= float(STALE_LINE_MAX_MINUTES):
            continue

        try:
            soft_line = float(row["line"])
            sharp_line = float(sharp["line"])
        except (TypeError, ValueError):
            continue
        if not (math.isfinite(soft_line) and math.isfinite(sharp_line)):
            continue

        gap = abs(sharp_line - soft_line)
        is_int = abs(soft_line - round(soft_line)) < 1e-6
        is_underdog = str(row.get("book") or "").lower() == "underdog"
        best_cand: Optional[Dict[str, Any]] = None

        for cand_dir in ("OVER", "UNDER"):
            if is_underdog:
                raw_m = row.get("higher_decimal_mult" if cand_dir == "OVER" else "lower_decimal_mult")
                mult = float(raw_m) if raw_m is not None else 1.0
            else:
                mult = 1.0
            if not (0.85 <= mult <= 1.25):
                continue

            sharp_dir_prob = float(
                sharp["fair_over_prob"] if cand_dir == "OVER" else sharp["fair_under_prob"]
            )
            if gap < 1e-6:
                cand_fair_prob = min(0.68, sharp_dir_prob)
                if is_int:
                    scale_est = v59_pk.compute_scale_aware_prop_prob_and_push(
                        row["stat_key"],
                        soft_line,
                        sharp_line,
                        cand_dir,
                        float(sharp["fair_over_prob"]),
                        sport=row["sport"],
                    )
                    cand_p_push = float(scale_est["p_push_integer"])
                else:
                    cand_p_push = 0.0
            else:
                # Guard integer .0 push-downgrade traps adjacent to .5 sharp lines juiced the opposite way
                if is_int and gap <= 0.5 and sharp_dir_prob < 0.485:
                    continue
                scale_est = v59_pk.compute_scale_aware_prop_prob_and_push(
                    row["stat_key"],
                    soft_line,
                    sharp_line,
                    cand_dir,
                    float(sharp["fair_over_prob"]),
                    sport=row["sport"],
                )
                favorable_gap = (
                    (cand_dir == "OVER" and soft_line < sharp_line)
                    or (cand_dir == "UNDER" and soft_line > sharp_line)
                )
                if favorable_gap:
                    cand_fair_prob = min(0.68, max(sharp_dir_prob, float(scale_est["p_win_given_action"])))
                else:
                    cand_fair_prob = min(0.68, float(scale_est["p_win_given_action"]))
                cand_p_push = float(scale_est["p_push_integer"])

            p_reb = 0.01
            p_win_dp = cand_fair_prob * max(0.0, 1.0 - cand_p_push - p_reb)
            raw_5flex_roi = float(
                v59_pk.compute_exact_pickem_multinomial_slip_ev(
                    [(p_win_dp, cand_p_push, p_reb)] * 5, "5_flex"
                )["slip_roi_pct"]
            )
            raw_6flex_roi = float(
                v59_pk.compute_exact_pickem_multinomial_slip_ev(
                    [(p_win_dp, cand_p_push, p_reb)] * 6, "6_flex"
                )["slip_roi_pct"]
            )
            adj_5flex_roi = ((1.0 + raw_5flex_roi / 100.0) * (mult ** 5) - 1.0) * 100.0
            adj_6flex_roi = ((1.0 + raw_6flex_roi / 100.0) * (mult ** 6) - 1.0) * 100.0
            cand_best_roi = max(adj_5flex_roi, adj_6flex_roi)

            if cand_best_roi < float(min_ev_5flex_pct):
                continue
            if (
                best_cand is None
                or cand_best_roi > best_cand["best_roi"] + 1e-9
                or (abs(cand_best_roi - best_cand["best_roi"]) <= 1e-9 and cand_fair_prob > best_cand["fair_prob"])
            ):
                best_cand = {
                    "direction": cand_dir,
                    "mult": mult,
                    "fair_prob": cand_fair_prob,
                    "p_push_int": cand_p_push,
                    "adj_5flex_roi": adj_5flex_roi,
                    "adj_6flex_roi": adj_6flex_roi,
                    "best_roi": cand_best_roi,
                }

        if best_cand is None:
            continue

        direction = best_cand["direction"]
        fair_prob = best_cand["fair_prob"]
        p_push_int = best_cand["p_push_int"]
        exact_5flex_roi = best_cand["adj_5flex_roi"]
        exact_6flex_roi = best_cand["adj_6flex_roi"]
        best_mult = best_cand["mult"]
        slug_player = row["player_key"].replace(" ", "_")
        edges.append(
            {
                "id": f"sharp_{row['sport']}_{row['book'].lower()}_{slug_player}_{row['stat_key']}",
                "edge_type": "SHARP_VS_SOFT",
                "sport": row["sport"],
                "book": row["book"],
                "compare_book": compare_book,
                "player_name": row["player_name"],
                "team": team_abbr,
                "stat_display": row["stat_display"],
                "stat_key": row["stat_key"],
                "direction": direction,
                "line": soft_line,
                "soft_line": soft_line,
                "sharp_line": sharp_line,
                "line_gap": round(gap, 2),
                "payout_multiplier": round(best_mult, 4),
                "pinnacle_over_odds": sharp.get("over_american"),
                "pinnacle_under_odds": sharp.get("under_american"),
                "pinnacle_matchup_id": sharp.get("matchup_id"),
                "fair_prob": round(fair_prob, 4),
                "p_push_integer": round(p_push_int, 4),
                "conviction_score": min(78, max(56, round(fair_prob * 100))),
                "breakeven_5flex": BREAKEVEN_5_FLEX,
                "ev_5flex_pct": round(exact_5flex_roi, 2),
                "ev_6flex_pct": round(exact_6flex_roi, 2),
                "exact_5flex_slip_roi_pct": round(exact_5flex_roi, 4),
                "exact_6flex_slip_roi_pct": round(exact_6flex_roi, 4),
                "kelly_units": quarter_kelly_stake(fair_prob),
                "snapshot_age_minutes": age,
                "start_time": _normalize_start_time_iso(row.get("start_time"), sharp.get("start_time")),
            }
        )

    # 2. Cross-Book Soft Line Discrepancies (disabled in live sharp_only mode; retained for unit-test harness)
    if not sharp_only:
        for key, pp in pp_index.items():
            if pp["stat_key"] in EXCLUDED_CROSSBOOK_STATS:
                continue
            ud = ud_index.get(key)
            if not ud:
                continue
            ts_pp = _parse_ts(pp.get("start_time"))
            ts_ud = _parse_ts(ud.get("start_time"))
            if ts_pp is not None and ts_ud is not None and abs(ts_pp - ts_ud) > 14 * 3600:
                continue
            if require_fresh_minutes is not None:
                fresh_pp, age_pp = is_snapshot_fresh(pp.get("updated_at"), now, require_fresh_minutes)
                fresh_ud, age_ud = is_snapshot_fresh(ud.get("updated_at"), now, require_fresh_minutes)
                if not (fresh_pp and fresh_ud) or age_pp is None or age_ud is None:
                    continue
                age_x = round(max(age_pp, age_ud), 1)
            else:
                ok_pp, age_pp = is_snapshot_fresh(pp.get("updated_at"), now, STALE_LINE_MAX_MINUTES)
                if not ok_pp or age_pp is None:
                    continue
                age_x = age_pp

            diff = pp["line"] - ud["line"]
            abs_diff = abs(diff)
            if abs_diff < 0.5:
                continue

            rel_gap = abs_diff / max(1.0, min(pp["line"], ud["line"]))
            if abs_diff < 1.0 and rel_gap < 0.04:
                continue

            midpoint_line = 0.5 * (float(pp["line"]) + float(ud["line"]))
            if pp["line"] < ud["line"]:
                target_book, direction, soft_line, compare_book, compare_line = (
                    "PrizePicks",
                    "OVER",
                    float(pp["line"]),
                    "Underdog",
                    float(ud["line"]),
                )
            else:
                target_book, direction, soft_line, compare_book, compare_line = (
                    "Underdog",
                    "OVER",
                    float(ud["line"]),
                    "PrizePicks",
                    float(pp["line"]),
                )

            scale_xbook = v59_pk.compute_scale_aware_prop_prob_and_push(
                pp["stat_key"], soft_line, midpoint_line, direction, 0.50, sport=pp["sport"]
            )
            est_fair_prob = min(0.68, max(0.525, float(scale_xbook["p_win_given_action"])))
            p_push_int = float(scale_xbook["p_push_integer"])
            p_win_dp = est_fair_prob * max(0.0, 1.0 - p_push_int - 0.01)
            exact_5flex = v59_pk.compute_exact_pickem_multinomial_slip_ev(
                [(p_win_dp, p_push_int, 0.01)] * 5, "5_flex"
            )
            exact_6flex = v59_pk.compute_exact_pickem_multinomial_slip_ev(
                [(p_win_dp, p_push_int, 0.01)] * 6, "6_flex"
            )
            if max(exact_5flex["slip_roi_pct"], exact_6flex["slip_roi_pct"]) < 3.0:
                continue
            edges.append(
                {
                    "id": f"xbook_{pp['sport']}_{pp['player_key'].replace(' ', '_')}_{pp['stat_key']}",
                    "edge_type": "CROSS_BOOK_LINE_GAP",
                    "sport": pp["sport"],
                    "book": target_book,
                    "compare_book": compare_book,
                    "player_name": pp["player_name"],
                    "team": pp["team"] or ud["team"],
                    "stat_display": pp["stat_display"],
                    "stat_key": pp["stat_key"],
                    "direction": direction,
                    "line": soft_line,
                    "soft_line": soft_line,
                    "sharp_line": compare_line,
                    "line_gap": round(abs_diff, 2),
                    "line_gap_pct": round(rel_gap * 100.0, 1),
                    "fair_prob": round(est_fair_prob, 4),
                    "p_push_integer": round(p_push_int, 4),
                    "conviction_score": min(78, max(55, round(est_fair_prob * 100))),
                    "breakeven_5flex": BREAKEVEN_5_FLEX,
                    "ev_5flex_pct": round(exact_5flex["slip_roi_pct"], 2),
                    "ev_6flex_pct": round(exact_6flex["slip_roi_pct"], 2),
                    "exact_5flex_slip_roi_pct": exact_5flex["slip_roi_pct"],
                    "exact_6flex_slip_roi_pct": exact_6flex["slip_roi_pct"],
                    "kelly_units": quarter_kelly_stake(est_fair_prob),
                    "snapshot_age_minutes": age_x,
                    "start_time": (
                        _normalize_start_time_iso(pp.get("start_time"), ud.get("start_time"))
                        if target_book == "PrizePicks"
                        else _normalize_start_time_iso(ud.get("start_time"), pp.get("start_time"))
                    ),
                }
            )

    _attach_nba_situational_context(edges, repo_root=repo_root)
    _attach_nba_wave3_flex_and_sheaf(edges, nba_venue_probs=nba_venue_probs)
    edges.sort(
        key=lambda e: (
            -max(float(e.get("ev_5flex_pct") or 0.0), float(e.get("ev_6flex_pct") or 0.0)),
            e["sport"],
            e["player_name"],
        )
    )
    correlated_slips = build_correlated_slips(edges)
    return {
        "generated_at": now.isoformat(),
        "counts": {
            "total_edges": len(edges),
            "sharp_vs_soft": sum(1 for e in edges if e["edge_type"] == "SHARP_VS_SOFT"),
            "cross_book_gaps": sum(1 for e in edges if e["edge_type"] == "CROSS_BOOK_LINE_GAP"),
            "correlated_slips": len(correlated_slips),
            "by_sport": {sp: sum(1 for e in edges if e["sport"] == sp) for sp in LEAGUES},
        },
        "edges": edges,
        "correlated_slips": correlated_slips,
    }


def build_correlated_slips(edges: List[Dict[str, Any]], max_slips: int = 8) -> List[Dict[str, Any]]:
    """Pairs same-team positively correlated legs from top +EV picks while blocking cannibalized pairs."""
    v59_pk = _load_v59_pickem_kernels()
    by_team: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for e in edges:
        team = (e.get("team") or "").strip().upper()
        if team:
            by_team.setdefault((e["sport"], team), []).append(e)

    slips: List[Dict[str, Any]] = []
    for (sport, team), team_edges in by_team.items():
        if len(team_edges) < 2:
            continue
        for i in range(len(team_edges)):
            for j in range(i + 1, len(team_edges)):
                a, b = team_edges[i], team_edges[j]
                if a["player_name"] == b["player_name"] or a["book"] != b["book"]:
                    continue
                corr_chk = v59_pk.evaluate_pair_correlation_and_cannibalization(
                    sport, a["stat_key"], a["direction"], b["stat_key"], b["direction"], same_team=True
                )
                if corr_chk["is_cannibalized_negative_pair"]:
                    continue
                pair = (a["stat_key"], b["stat_key"])
                rev_pair = (b["stat_key"], a["stat_key"])
                rho = SAME_TEAM_CORRELATIONS.get(pair) or SAME_TEAM_CORRELATIONS.get(rev_pair) or corr_chk["effective_directional_rho"]
                if rho and rho > 0.15 and a["direction"] == b["direction"]:
                    avg_ev = (a["ev_5flex_pct"] + b["ev_5flex_pct"]) / 2.0
                    slips.append(
                        {
                            "sport": sport,
                            "team": team,
                            "book": a["book"],
                            "correlation_rho": round(float(rho), 4),
                            "combined_ev_score": round(avg_ev + float(rho) * 8.0, 2),
                            "legs": [
                                f"{a['player_name']} {a['direction']} {a['soft_line']} {a['stat_display']}",
                                f"{b['player_name']} {b['direction']} {b['soft_line']} {b['stat_display']}",
                            ],
                        }
                    )
    slips.sort(key=lambda s: -float(s["combined_ev_score"]))
    return slips[:max_slips]


def _ev_board_canonical_slice(board: Mapping[str, Any]) -> Dict[str, Any]:
    return {
        "counts": board.get("counts"),
        "edges": board.get("edges"),
        "feed_status": board.get("feed_status"),
    }


def run_live_scan(
    leagues: Iterable[str] = ("NFL", "NBA", "NHL", "CFB"),
    write_disk: bool = True,
    force_write: bool = False,
) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    league_list = [sp.upper() for sp in leagues if sp.upper() in LEAGUES]
    allowed_set = set(league_list)
    pp_all: List[Dict[str, Any]] = []
    ud_all: List[Dict[str, Any]] = []
    feed_status: Dict[str, Any] = {}

    # Single multi-sport PrizePicks fetch avoids per-league HTTP 429 rate limiting
    pp_multi_url = f"{PRIZEPICKS_BASE}?single_stat=true&per_page=1000"
    pp_multi_json, pp_multi_ts = fetch_json_with_timestamp(pp_multi_url)
    if isinstance(pp_multi_json, dict) and isinstance(pp_multi_json.get("data"), list):
        pp_all = parse_multi_prizepicks_payload(pp_multi_json, allowed_set, fetched_at_iso=pp_multi_ts)

    for sp in league_list:
        cfg = LEAGUES.get(sp)
        if not cfg:
            continue
        if not pp_multi_json:
            pp_url = f"{PRIZEPICKS_BASE}?league_id={cfg['prizepicks_id']}"
            pp_json, pp_ts = fetch_json_with_timestamp(pp_url)
            sp_pp_rows = parse_prizepicks_payload(pp_json, sp, fetched_at_iso=pp_ts) if pp_json else []
            pp_all.extend(sp_pp_rows)
        else:
            sp_pp_rows = [r for r in pp_all if r["sport"] == sp]

        ud_url = f"{UNDERDOG_BASE}?product=fantasy&sport_id={cfg['underdog_id']}"
        ud_json, ud_ts = fetch_json_with_timestamp(ud_url)
        ud_rows = parse_underdog_payload(ud_json, sp, fetched_at_iso=ud_ts) if ud_json else []
        ud_all.extend(ud_rows)
        feed_status[sp] = {"prizepicks_rows": len(sp_pp_rows), "underdog_rows": len(ud_rows)}

    pinnacle_live, pinnacle_status = fetch_live_pinnacle_arcadia_consensus(leagues=league_list, now=now)
    for sp, pstat in pinnacle_status.items():
        feed_status.setdefault(sp, {})["pinnacle_props"] = pstat.get("props", 0)
        feed_status[sp]["pinnacle_age_minutes"] = pstat.get("snapshot_age_minutes")

    if not pinnacle_live:
        pinnacle_live = load_latest_pinnacle_consensus()

    excluded = load_stage0_excluded_players()
    nba_excluded = load_stage0_nba_excluded_players(current_slate_date=_current_us_slate_date(now))
    nba_venue_probs = _collect_nba_multi_venue_probs(live_fetch=("NBA" in leagues))
    board = build_ev_opportunities(
        pp_all,
        ud_all,
        pinnacle_lookup=pinnacle_live,
        now=now,
        require_fresh_minutes=STALE_LINE_MAX_MINUTES,
        sharp_only=True,
        min_ev_5flex_pct=MIN_EV_5FLEX_PCT,
        excluded_players=excluded,
        nba_excluded_players=nba_excluded,
        nba_venue_probs=nba_venue_probs,
    )
    _enrich_nfl_ev_rows_with_wave_j(board.get("edges") or [])
    board["feed_status"] = feed_status

    if write_disk:
        from intelligence.streaming.intake_change_hash_gate import IntakeChangeHashGate

        gate = IntakeChangeHashGate(cursor_path=EV_CURSOR_PATH)
        gate_res = gate.evaluate(
            source="ev_scanner_disk",
            entity_id="live_ev_board",
            raw_payload=_ev_board_canonical_slice(board),
            slice_extractor=lambda x: x,
        )
        if not force_write and not gate_res.get("db_write_required", True) and EV_OUT_PATH.is_file():
            board["change_hash_skip"] = {
                "skipped": True,
                "tier": gate_res.get("tier"),
                "reason": gate_res.get("reason"),
            }
            return board

        EV_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        EV_OUT_PATH.write_text(json.dumps(board, indent=2) + "\n", encoding="ascii")
        try:
            from scripts.ops.gse_cloud_artifact_bus import (
                is_cloud_bus_auto_enabled,
                publish_artifact_to_cloud,
            )

            if is_cloud_bus_auto_enabled():
                board["cloud_bus"] = publish_artifact_to_cloud(EV_OUT_PATH, "live_ev_board.json")
        except Exception as exc:
            board["cloud_bus"] = {"ok": False, "error": str(exc)}
    return board


def _enrich_nfl_ev_rows_with_wave_j(edges: List[Dict[str, Any]], repo_root: Path = REPO_ROOT) -> None:
    """Optionally attach Wave J Quantile-50 context & snap velocity to live NFL PrizePicks/Underdog edges."""
    nfl_edges = [e for e in edges if str(e.get("sport") or "").upper() == "NFL"]
    if not nfl_edges:
        return
    if not (repo_root / "data" / "nflverse" / "stats_player_week_2026_w1_w10.parquet").is_file():
        return
    try:
        import pandas as _pd
        from intelligence.audit.multi_season_walkforward_harness import norm_player
        from intelligence.features.multi_season_ngs_ftn_qbr_feature_store import (
            build_asof_player_and_defense_snapshots,
            build_causal_player_week_frame,
        )
        from intelligence.models.prop_quantile_matchup_engine import (
            predict_player_prop_quantiles,
            train_quantile_prop_models,
        )

        # Dynamically resolve latest settled NFL week rather than hardcoding Week 10/11
        max_settled_wk = 10
        g_w11 = repo_root / "data" / "nflverse" / "games_2026_w11_settled_nonmarket.parquet"
        if g_w11.is_file():
            gdf = _pd.read_parquet(g_w11)
            settled_wks = gdf[gdf["home_score"].notna()]["week"]
            if len(settled_wks) > 0:
                max_settled_wk = int(settled_wks.max())

        team_env: Dict[str, Dict[str, float]] = {}
        w12_ctx_p = repo_root / "data" / "engine" / "week12_live_multifeed_context_2026_11_25.json"
        if w12_ctx_p.is_file():
            ctx_obj = json.loads(w12_ctx_p.read_text(encoding="utf-8"))
            for gm in ctx_obj.get("games") or []:
                wx = gm.get("weather") or {}
                is_dome = 1.0 if bool(gm.get("is_indoor") or wx.get("is_dome")) else 0.0
                wind_mph = 0.0 if is_dome > 0.5 else float(wx.get("wind_mph") or 5.0)
                for t_abbr in (gm.get("home_team"), gm.get("away_team")):
                    if t_abbr:
                        team_env[str(t_abbr).upper()] = {"is_dome": is_dome, "wind_c": wind_mph}

        df_tr = build_causal_player_week_frame(repo_root, max_season=2026, max_week=max_settled_wk)
        q_models = train_quantile_prop_models(df_tr)
        snaps = build_asof_player_and_defense_snapshots(repo_root, season=2026, as_of_week=max_settled_wk + 1)
        for e in nfl_edges:
            mkt = str(e.get("stat_key") or "")
            if mkt not in q_models:
                continue
            nk = norm_player(str(e.get("player_name") or ""))
            ps = snaps["players"].get(nk)
            if not ps:
                continue
            tm_u = str(e.get("team") or "").upper()
            env = team_env.get(tm_u, {"is_dome": 0.0, "wind_c": 5.0})
            q_out = predict_player_prop_quantiles(
                q_models,
                mkt,
                ps,
                {},
                {},
                {"implied_pts": 22.5, "team_spread": 0.0, "total_line": 45.0, **env},
                line=float(e.get("soft_line") or 0.0),
            )
            if not q_out:
                continue
            ln = float(e.get("soft_line") or 0.0)
            side = str(e.get("direction") or "").upper()
            q50 = float(q_out["q50"])
            e["wave_j_q25"] = q_out["q25"]
            e["wave_j_q50"] = q50
            e["wave_j_q75"] = q_out["q75"]
            e["snap_velocity"] = q_out["snap_velocity"]
            e["wave_j_aligned"] = bool((q50 > ln) if side == "OVER" else (q50 < ln))
    except Exception:
        return


NEON_SLEEP_START_UTC_HM = 830
NEON_SLEEP_END_UTC_HM = 1230
NEON_EV_PACKET_ID = "ev_board_v1_latest"


def is_in_neon_sleep_window(now_utc: Optional[datetime] = None) -> bool:
    """Enforce Neon sleep-window guard (08:30-12:30 UTC -> skip DB calls)."""
    ref = now_utc or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    else:
        ref = ref.astimezone(timezone.utc)
    hm = ref.hour * 100 + ref.minute
    return NEON_SLEEP_START_UTC_HM <= hm < NEON_SLEEP_END_UTC_HM


def _connect_neon(database_url: Optional[str] = None) -> Tuple[Any, Optional[str]]:
    db_url = (database_url if database_url is not None else os.environ.get("DATABASE_URL", "")).strip()
    if not db_url:
        return None, "DATABASE_URL_UNSET"
    try:
        import psycopg  # type: ignore[import-not-found]

        return psycopg.connect(db_url, connect_timeout=10), None
    except ImportError:
        pass
    except Exception as exc:
        return None, f"NEON_CONNECT_ERROR:{type(exc).__name__}"
    try:
        import psycopg2  # type: ignore[import-not-found]

        return psycopg2.connect(db_url, connect_timeout=10), None
    except ImportError:
        return None, "PSYCOPG_UNAVAILABLE"
    except Exception as exc:
        return None, f"NEON_CONNECT_ERROR:{type(exc).__name__}"


def persist_ev_board_to_neon(
    board_payload: Mapping[str, Any],
    now_utc: Optional[datetime] = None,
    database_url: Optional[str] = None,
    force_write: bool = False,
) -> Dict[str, Any]:
    """
    Upsert the full EvBoardPayload JSON into "nba_sealed_slate_packets" (NbaSealedSlatePacket).
    Enforces 08:30-12:30 UTC Neon sleep window and gracefully no-ops when DATABASE_URL
    or psycopg/psycopg2 is unavailable.
    """
    ref_now = now_utc or datetime.now(timezone.utc)
    if ref_now.tzinfo is None:
        ref_now = ref_now.replace(tzinfo=timezone.utc)
    else:
        ref_now = ref_now.astimezone(timezone.utc)

    if is_in_neon_sleep_window(ref_now):
        return {"persisted": False, "skipped_reason": "NEON_SLEEP_WINDOW"}

    if not force_write:
        from intelligence.streaming.intake_change_hash_gate import IntakeChangeHashGate

        gate = IntakeChangeHashGate(cursor_path=EV_CURSOR_PATH)
        gate_res = gate.evaluate(
            source="ev_scanner_neon",
            entity_id=NEON_EV_PACKET_ID,
            raw_payload=_ev_board_canonical_slice(board_payload),
            slice_extractor=lambda x: x,
        )
        if not gate_res.get("db_write_required", True):
            return {
                "persisted": False,
                "skipped_reason": f"UNCHANGED_SLICE_{gate_res.get('tier')}",
            }

    conn, reason = _connect_neon(database_url=database_url)
    if conn is None:
        return {"persisted": False, "skipped_reason": reason}

    payload_json = json.dumps(board_payload, separators=(",", ":"), ensure_ascii=True)
    sha256_receipt = hashlib.sha256(payload_json.encode("utf-8")).hexdigest()

    sql = """
        INSERT INTO "nba_sealed_slate_packets" (
            "id", "slateDate", "windowSlot", "lockVersion", "status", "readinessTier",
            "publishOfficialPicksAllowed", "paperLedgerOnly", "payloadJson",
            "sha256Receipt", "sealedAt", "updatedAt"
        ) VALUES (
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s::jsonb,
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
            "sha256Receipt" = EXCLUDED."sha256Receipt",
            "sealedAt" = EXCLUDED."sealedAt",
            "updatedAt" = EXCLUDED."updatedAt"
    """
    try:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (
                    NEON_EV_PACKET_ID,
                    "EV_LIVE",
                    "ev_board_v1",
                    "v1",
                    "LIVE",
                    "ENGINE_A_LIVE_EV",
                    False,
                    False,
                    payload_json,
                    sha256_receipt,
                    ref_now,
                    ref_now,
                ),
            )
        conn.commit()
        return {
            "persisted": True,
            "id": NEON_EV_PACKET_ID,
            "sha256_receipt": sha256_receipt,
            "sealed_at": ref_now.isoformat(),
        }
    except Exception as exc:
        try:
            conn.rollback()
        except Exception as rb_exc:
            logging.getLogger(__name__).warning("Neon rollback failed: %s", rb_exc)
        return {"persisted": False, "skipped_reason": f"NEON_WRITE_ERROR:{type(exc).__name__}"}
    finally:
        try:
            conn.close()
        except Exception as close_exc:
            logging.getLogger(__name__).warning("Neon close failed: %s", close_exc)


def main() -> None:
    parser = argparse.ArgumentParser(description="GSE Multi-Sport Soft-Book & Pick'em +EV Scanner")
    parser.add_argument("--leagues", default="NFL,NBA,NHL,CFB", help="Comma-separated sport keys")
    parser.add_argument("--dry-run", action="store_true", help="Do not overwrite data/ev/live_ev_board.json")
    parser.add_argument("--upload-cloud", action="store_true", help="Publish live_ev_board.json to GCS/R2 artifact bus")
    parser.add_argument("--persist-neon", action="store_true", help="Persist live EV board snapshot to Neon NbaSealedSlatePacket")
    parser.add_argument("--force-write", action="store_true", help="Bypass change-hash gate and force disk/Neon writes")
    args = parser.parse_args()
    guard = RuntimeGovernanceGuard(
        workflow_name="ev-live-snapshot-publisher",
        max_cost_usd=0.0,
        max_turns=25,
        timeout_seconds=480.0,
        enforce_sleep_window=bool(args.persist_neon),
    )
    if guard.is_killed():
        print(
            json.dumps(
                {
                    "ok": True,
                    "skipped": True,
                    "reason": guard.kill_reason(),
                    "workflow_key": guard.workflow_key,
                },
                indent=2,
            )
        )
        return
    guard.record_turn(cost_usd=0.0, turns=1)
    leagues = [s.strip().upper() for s in args.leagues.split(",") if s.strip()]
    board = run_live_scan(leagues=leagues, write_disk=not args.dry_run, force_write=args.force_write)
    if args.upload_cloud and not args.dry_run and "cloud_bus" not in board:
        from scripts.ops.gse_cloud_artifact_bus import publish_artifact_to_cloud

        board["cloud_bus"] = publish_artifact_to_cloud(EV_OUT_PATH, "live_ev_board.json")
    if args.persist_neon:
        board["neon_persist"] = persist_ev_board_to_neon(board, force_write=args.force_write)
    print(
        json.dumps(
            {
                "counts": board["counts"],
                "feed_status": board["feed_status"],
                "change_hash_skip": board.get("change_hash_skip"),
                "cloud_bus": board.get("cloud_bus"),
                "neon_persist": board.get("neon_persist"),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
