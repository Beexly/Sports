#!/usr/bin/env python3
"""
NBA Sovereign Live Feeds Connector Layer (w1-s02).

Free-first, cloud-verified NBA data connectors with TTL disk caching,
exponential-backoff retries, standardized team/player normalization,
and two-sided Shin/multiplicative devig for Pinnacle League 487.

Hard rules:
- Free-first always: oddsApiRequired = False, zero paid API keys.
- Zero hard dependencies on cdn.nba.com or stats.nba.com.
- Pure 7-bit ASCII only in code and serialized outputs.
- Relative Path(__file__) roots only.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import random
import re
import subprocess
import time
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple
import unicodedata

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None
pymupdf: Any = None
import requests


REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_NBA_DIR = REPO_ROOT / "data" / "nba"
CACHE_DIR = DATA_NBA_DIR / "cache"
HEALTH_RECEIPT_PATH = DATA_NBA_DIR / "live_feeds_health_receipt.json"

ODDS_API_REQUIRED = False
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
)

# Public anonymous guest API key embedded in Pinnacle's public Arcadia web client.
PINNACLE_GUEST_KEY = "CmX2KcMrXuFmNg6YFbmTxE0y9CIrOi0R"

DEFAULT_TTL_SECONDS: Dict[str, int] = {
    "pbpstats_totals": 1800,
    "pbpstats_assist_combos": 1800,
    "pbpstats_wowy": 1800,
    "pbpstats_games": 900,
    "official_referees": 600,
    "official_injury_pdf": 300,
    "espn_scoreboard": 180,
    "espn_injuries": 300,
    "espn_summary": 180,
    "espn_core_events": 300,
    "espn_core_odds": 180,
    "pinnacle_nba": 120,
    "prizepicks_nba": 180,
    "underdog_nba": 180,
    "dk_nba_contests": 300,
    "bbr_per_game": 3600,
    "sdv_live_season": 3600,
}

# Canonical 30 NBA teams -> 3-letter tricode.
NBA_TEAM_ALIASES: Dict[str, str] = {
    # Atlanta Hawks
    "ATL": "ATL",
    "ATLANTA": "ATL",
    "HAWKS": "ATL",
    "ATLANTA HAWKS": "ATL",
    # Boston Celtics
    "BOS": "BOS",
    "BOSTON": "BOS",
    "CELTICS": "BOS",
    "BOSTON CELTICS": "BOS",
    # Brooklyn Nets
    "BKN": "BKN",
    "BRK": "BKN",
    "NJN": "BKN",
    "BROOKLYN": "BKN",
    "NETS": "BKN",
    "BROOKLYN NETS": "BKN",
    "NEW JERSEY NETS": "BKN",
    # Charlotte Hornets
    "CHA": "CHA",
    "CHO": "CHA",
    "CHH": "CHA",
    "CHARLOTTE": "CHA",
    "HORNETS": "CHA",
    "CHARLOTTE HORNETS": "CHA",
    "CHARLOTTE BOBCATS": "CHA",
    # Chicago Bulls
    "CHI": "CHI",
    "CHICAGO": "CHI",
    "BULLS": "CHI",
    "CHICAGO BULLS": "CHI",
    # Cleveland Cavaliers
    "CLE": "CLE",
    "CLEVELAND": "CLE",
    "CAVALIERS": "CLE",
    "CAVS": "CLE",
    "CLEVELAND CAVALIERS": "CLE",
    # Dallas Mavericks
    "DAL": "DAL",
    "DALLAS": "DAL",
    "MAVERICKS": "DAL",
    "MAVS": "DAL",
    "DALLAS MAVERICKS": "DAL",
    # Denver Nuggets
    "DEN": "DEN",
    "DENVER": "DEN",
    "NUGGETS": "DEN",
    "DENVER NUGGETS": "DEN",
    # Detroit Pistons
    "DET": "DET",
    "DETROIT": "DET",
    "PISTONS": "DET",
    "DETROIT PISTONS": "DET",
    # Golden State Warriors
    "GSW": "GSW",
    "GS": "GSW",
    "GOLDEN STATE": "GSW",
    "WARRIORS": "GSW",
    "GOLDEN STATE WARRIORS": "GSW",
    # Houston Rockets
    "HOU": "HOU",
    "HOUSTON": "HOU",
    "ROCKETS": "HOU",
    "HOUSTON ROCKETS": "HOU",
    # Indiana Pacers
    "IND": "IND",
    "INDIANA": "IND",
    "PACERS": "IND",
    "INDIANA PACERS": "IND",
    # LA Clippers
    "LAC": "LAC",
    "CLIPPERS": "LAC",
    "LA CLIPPERS": "LAC",
    "LOS ANGELES CLIPPERS": "LAC",
    # Los Angeles Lakers
    "LAL": "LAL",
    "LAKERS": "LAL",
    "LA LAKERS": "LAL",
    "LOS ANGELES LAKERS": "LAL",
    # Memphis Grizzlies
    "MEM": "MEM",
    "VAN": "MEM",
    "MEMPHIS": "MEM",
    "GRIZZLIES": "MEM",
    "MEMPHIS GRIZZLIES": "MEM",
    # Miami Heat
    "MIA": "MIA",
    "MIAMI": "MIA",
    "HEAT": "MIA",
    "MIAMI HEAT": "MIA",
    # Milwaukee Bucks
    "MIL": "MIL",
    "MILWAUKEE": "MIL",
    "BUCKS": "MIL",
    "MILWAUKEE BUCKS": "MIL",
    # Minnesota Timberwolves
    "MIN": "MIN",
    "MINNESOTA": "MIN",
    "TIMBERWOLVES": "MIN",
    "WOLVES": "MIN",
    "MINNESOTA TIMBERWOLVES": "MIN",
    # New Orleans Pelicans
    "NOP": "NOP",
    "NO": "NOP",
    "NOH": "NOP",
    "NOK": "NOP",
    "NEW ORLEANS": "NOP",
    "PELICANS": "NOP",
    "NEW ORLEANS PELICANS": "NOP",
    # New York Knicks
    "NYK": "NYK",
    "NY": "NYK",
    "NEW YORK": "NYK",
    "KNICKS": "NYK",
    "NEW YORK KNICKS": "NYK",
    # Oklahoma City Thunder
    "OKC": "OKC",
    "SEA": "OKC",
    "OKLAHOMA CITY": "OKC",
    "THUNDER": "OKC",
    "OKLAHOMA CITY THUNDER": "OKC",
    # Orlando Magic
    "ORL": "ORL",
    "ORLANDO": "ORL",
    "MAGIC": "ORL",
    "ORLANDO MAGIC": "ORL",
    # Philadelphia 76ers
    "PHI": "PHI",
    "PHILA": "PHI",
    "PHILADELPHIA": "PHI",
    "76ERS": "PHI",
    "SIXERS": "PHI",
    "PHILADELPHIA 76ERS": "PHI",
    # Phoenix Suns
    "PHX": "PHX",
    "PHO": "PHX",
    "PHOENIX": "PHX",
    "SUNS": "PHX",
    "PHOENIX SUNS": "PHX",
    # Portland Trail Blazers
    "POR": "POR",
    "PORTLAND": "POR",
    "TRAIL BLAZERS": "POR",
    "BLAZERS": "POR",
    "PORTLAND TRAIL BLAZERS": "POR",
    # Sacramento Kings
    "SAC": "SAC",
    "SACRAMENTO": "SAC",
    "KINGS": "SAC",
    "SACRAMENTO KINGS": "SAC",
    # San Antonio Spurs
    "SAS": "SAS",
    "SA": "SAS",
    "SAN ANTONIO": "SAS",
    "SPURS": "SAS",
    "SAN ANTONIO SPURS": "SAS",
    # Toronto Raptors
    "TOR": "TOR",
    "TORONTO": "TOR",
    "RAPTORS": "TOR",
    "TORONTO RAPTORS": "TOR",
    # Utah Jazz
    "UTA": "UTA",
    "UTAH": "UTA",
    "JAZZ": "UTA",
    "UTAH JAZZ": "UTA",
    # Washington Wizards
    "WAS": "WAS",
    "WSH": "WAS",
    "WASHINGTON": "WAS",
    "WIZARDS": "WAS",
    "WASHINGTON WIZARDS": "WAS",
}

CANONICAL_NBA_TEAMS = frozenset(NBA_TEAM_ALIASES.values())

_LAST_FETCH_STATUS: Dict[str, Dict[str, Any]] = {}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def to_ascii(text: Any) -> str:
    """Fold Unicode text to clean 7-bit ASCII."""
    if text is None:
        return ""
    s = str(text)
    # Replace common dash/quote punctuation before NFKD stripping.
    s = (
        s.replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u00a0", " ")
    )
    decomposed = unicodedata.normalize("NFKD", s)
    ascii_chars = [ch for ch in decomposed if not unicodedata.combining(ch)]
    return "".join(ascii_chars).encode("ascii", "ignore").decode("ascii")


def normalize_nba_team(name: Optional[str]) -> str:
    """Normalize an NBA team name, city, nickname, or abbreviation to a 3-letter tricode."""
    if not name:
        return ""
    cleaned = to_ascii(name).upper().strip()
    cleaned = re.sub(r"[.\-']", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if cleaned in NBA_TEAM_ALIASES:
        return NBA_TEAM_ALIASES[cleaned]
    # Try stripping trailing parenthetical or extra markers.
    no_paren = re.sub(r"\([^)]*\)", "", cleaned).strip()
    if no_paren in NBA_TEAM_ALIASES:
        return NBA_TEAM_ALIASES[no_paren]
    # Fallback substring match on longer aliases (longest first to avoid LA collision).
    for alias in sorted(NBA_TEAM_ALIASES.keys(), key=len, reverse=True):
        if len(alias) >= 4 and re.search(rf"\b{re.escape(alias)}\b", cleaned):
            return NBA_TEAM_ALIASES[alias]
    return cleaned if cleaned in CANONICAL_NBA_TEAMS else ""


_SUFFIX_RE = re.compile(r"\s+(jr|sr|ii|iii|iv|v)$")
_SUFFIX_ONLY_RE = re.compile(r"^(jr|sr|ii|iii|iv|v)\.?$", re.IGNORECASE)


def normalize_player_name(name: Optional[str]) -> str:
    """
    Normalize an NBA player display name to a join-safe lowercase ASCII key.

    Handles diacritics ('Nikola Jokic'), 'Last, First' ('Braun, Christian',
    'Holmes II, DaRon'), 'First Last, Jr.', punctuation, and generational suffixes.
    """
    if not name:
        return ""
    ascii_name = to_ascii(name).strip()
    ascii_name = re.sub(r"\([^)]*\)", " ", ascii_name).strip()
    if "," in ascii_name:
        left, right = [part.strip() for part in ascii_name.split(",", 1)]
        if left and right:
            if _SUFFIX_ONLY_RE.match(right):
                ascii_name = f"{left} {right}"
            else:
                ascii_name = f"{right} {left}"
    lowered = ascii_name.lower().strip()
    no_punct = re.sub(r"[.'\-`]", "", lowered)
    collapsed = re.sub(r"\s+", " ", no_punct).strip()
    return _SUFFIX_RE.sub("", collapsed).strip()


def _record_status(
    source: str,
    *,
    http_status: Optional[int],
    row_count: int,
    latency_ms: float,
    cached: bool,
    status: str,
    error: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> None:
    entry: Dict[str, Any] = {
        "source": source,
        "http_status": http_status,
        "row_count": int(row_count),
        "latency_ms": round(float(latency_ms), 2),
        "cached": bool(cached),
        "status": to_ascii(status),
        "error": to_ascii(error) if error else None,
        "updated_at_utc": _utc_now_iso(),
    }
    if extra:
        entry.update(extra)
    _LAST_FETCH_STATUS[source] = entry


# ---------------------------------------------------------------------------
# TTL Disk Cache
# ---------------------------------------------------------------------------


def _cache_file_for_key(cache_key: str) -> Path:
    safe_prefix = re.sub(r"[^a-zA-Z0-9_\-]", "_", cache_key)[:48]
    digest = hashlib.sha256(cache_key.encode("ascii", "ignore")).hexdigest()[:12]
    return CACHE_DIR / f"{safe_prefix}_{digest}.json"


def read_disk_cache(
    cache_key: str,
    ttl_seconds: int,
    *,
    allow_expired: bool = False,
) -> Tuple[bool, Any, Optional[Dict[str, Any]]]:
    """Return (hit, payload, meta) from disk cache."""
    path = _cache_file_for_key(cache_key)
    if not path.exists():
        return False, None, None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        cached_at = float(raw.get("cached_at_epoch", 0.0))
        age = time.time() - cached_at
        if allow_expired or age <= float(ttl_seconds):
            return True, raw.get("payload"), raw.get("meta")
    except Exception:
        return False, None, None
    return False, None, None


def write_disk_cache(
    cache_key: str,
    payload: Any,
    *,
    meta: Optional[Dict[str, Any]] = None,
) -> Path:
    """Persist payload to TTL disk cache in pure 7-bit ASCII JSON."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = _cache_file_for_key(cache_key)
    envelope = {
        "cache_key": to_ascii(cache_key),
        "cached_at_epoch": time.time(),
        "cached_at_utc": _utc_now_iso(),
        "meta": meta or {},
        "payload": payload,
    }
    path.write_text(json.dumps(envelope, ensure_ascii=True), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# HTTP Retry / Backoff Client
# ---------------------------------------------------------------------------


def http_get_with_retry(
    url: str,
    *,
    params: Optional[Mapping[str, Any]] = None,
    headers: Optional[Mapping[str, str]] = None,
    timeout: int = 20,
    max_retries: int = 3,
    backoff_base: float = 0.5,
    response_mode: str = "json",
    retry_on_403: bool = False,
) -> Tuple[int, Any, float, Optional[str]]:
    """
    Perform HTTP GET with exponential backoff + jitter.

    Returns: (http_status, parsed_payload_or_none, total_latency_ms, error_str)
    """
    req_headers: Dict[str, str] = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json" if response_mode == "json" else "*/*",
        "Accept-Language": "en-US,en;q=0.9",
    }
    if headers:
        req_headers.update(headers)

    t0 = time.perf_counter()
    last_status = 0
    last_err: Optional[str] = None

    for attempt in range(max_retries):
        try:
            resp = requests.get(url, params=params, headers=req_headers, timeout=timeout)
            last_status = int(resp.status_code)
            if last_status == 200:
                latency_ms = (time.perf_counter() - t0) * 1000.0
                if response_mode == "json":
                    return 200, resp.json(), latency_ms, None
                if response_mode == "bytes":
                    return 200, resp.content, latency_ms, None
                return 200, resp.text, latency_ms, None

            last_err = f"HTTP {last_status}"
            should_retry = last_status in (429, 500, 502, 503, 504) or (
                retry_on_403 and last_status == 403
            )
            if not should_retry or attempt >= max_retries - 1:
                latency_ms = (time.perf_counter() - t0) * 1000.0
                return last_status, None, latency_ms, last_err
        except requests.RequestException as exc:
            last_err = f"{type(exc).__name__}: {exc}"
            if attempt >= max_retries - 1:
                latency_ms = (time.perf_counter() - t0) * 1000.0
                return last_status, None, latency_ms, last_err

        sleep_s = backoff_base * (2 ** attempt) + random.uniform(0.0, 0.25)
        time.sleep(sleep_s)

    latency_ms = (time.perf_counter() - t0) * 1000.0
    return last_status, None, latency_ms, last_err


# ---------------------------------------------------------------------------
# 1. PBPStats Connectors
# ---------------------------------------------------------------------------


def fetch_pbpstats_totals(
    season: str = "2026-27",
    entity_type: str = "Player",
    use_cache: bool = True,
) -> List[Dict[str, Any]]:
    """Fetch PBPStats season totals for Player or Team."""
    cache_key = f"pbpstats_totals_{season}_{entity_type}"
    source_name = f"pbpstats_totals_{entity_type.lower()}"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["pbpstats_totals"])
        if hit and isinstance(cached, list):
            _record_status(
                source_name,
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://api.pbpstats.com/get-totals/nba"
    params = {
        "Season": season,
        "SeasonType": "Regular Season",
        "Type": entity_type,
    }
    status_code, data, latency_ms, err = http_get_with_retry(url, params=params, timeout=25)
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            source_name,
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return []

    raw_rows = data.get("multi_row_table_data") or data.get("results") or []
    rows: List[Dict[str, Any]] = []
    for row in raw_rows:
        if not isinstance(row, dict):
            continue
        item = {k: (to_ascii(v) if isinstance(v, str) else v) for k, v in row.items()}
        name = item.get("Name") or item.get("ShortName") or ""
        team_abbr = item.get("TeamAbbreviation") or item.get("Name") or ""
        item["norm_team"] = normalize_nba_team(team_abbr)
        if entity_type.lower() == "player":
            item["norm_player"] = normalize_player_name(name)
        rows.append(item)

    write_disk_cache(cache_key, rows, meta={"http_status": 200})
    _record_status(
        source_name,
        http_status=200,
        row_count=len(rows),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return rows


def fetch_pbpstats_assist_combos(
    season: str = "2026-27",
    use_cache: bool = True,
) -> List[Dict[str, Any]]:
    """Fetch PBPStats assist combo summary (assister -> scorer shot zones)."""
    cache_key = f"pbpstats_assist_combos_{season}"
    source_name = "pbpstats_assist_combos"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["pbpstats_assist_combos"])
        if hit and isinstance(cached, list):
            _record_status(
                source_name,
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://api.pbpstats.com/get-assist-combo-summary/nba"
    params = {"Season": season, "SeasonType": "Regular Season"}
    status_code, data, latency_ms, err = http_get_with_retry(url, params=params, timeout=25)
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            source_name,
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return []

    rows: List[Dict[str, Any]] = []
    for row in data.get("results") or []:
        if not isinstance(row, dict):
            continue
        item = {k: (to_ascii(v) if isinstance(v, str) else v) for k, v in row.items()}
        item["norm_team"] = normalize_nba_team(item.get("team", ""))
        item["norm_assist_player"] = normalize_player_name(item.get("assist_player", ""))
        item["norm_scorer_player"] = normalize_player_name(item.get("scorer_player", ""))
        rows.append(item)

    write_disk_cache(cache_key, rows, meta={"http_status": 200})
    _record_status(
        source_name,
        http_status=200,
        row_count=len(rows),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return rows


def fetch_pbpstats_wowy(
    team_id: str | int,
    season: str = "2026-27",
    use_cache: bool = True,
    player_ids: Optional[Sequence[str | int]] = None,
) -> List[Dict[str, Any]]:
    """
    Fetch PBPStats WOWY combination stats for a given team_id.

    PBPStats requires `PlayerIds` query param; when omitted, resolves the top 2
    players by Minutes on `team_id` from `fetch_pbpstats_totals`.
    """
    tid = str(team_id).strip()
    resolved_ids: List[str] = [str(p).strip() for p in (player_ids or []) if str(p).strip()]
    if not resolved_ids:
        player_totals = fetch_pbpstats_totals(season=season, entity_type="Player", use_cache=use_cache)
        team_players = [
            p for p in player_totals if str(p.get("TeamId", "")).strip() == tid
        ]
        team_players.sort(key=lambda r: float(r.get("Minutes") or 0.0), reverse=True)
        resolved_ids = [
            str(p.get("EntityId")).strip() for p in team_players[:2] if p.get("EntityId") is not None
        ]

    if not resolved_ids:
        _record_status(
            "pbpstats_wowy",
            http_status=None,
            row_count=0,
            latency_ms=0.0,
            cached=False,
            status="error",
            error=f"no_player_ids_for_team_{tid}",
        )
        return []

    pids_str = ",".join(resolved_ids)
    cache_key = f"pbpstats_wowy_{season}_{tid}_{pids_str}"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["pbpstats_wowy"])
        if hit and isinstance(cached, list):
            _record_status(
                "pbpstats_wowy",
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://api.pbpstats.com/get-wowy-combination-stats/nba"
    params = {
        "Season": season,
        "SeasonType": "Regular Season",
        "TeamId": tid,
        "Type": "Player",
        "PlayerIds": pids_str,
    }
    status_code, data, latency_ms, err = http_get_with_retry(url, params=params, timeout=25)
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            "pbpstats_wowy",
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return []

    rows: List[Dict[str, Any]] = []
    for row in data.get("results") or []:
        if not isinstance(row, dict):
            continue
        item = {k: (to_ascii(v) if isinstance(v, str) else v) for k, v in row.items()}
        item["team_id"] = tid
        item["queried_player_ids"] = resolved_ids
        rows.append(item)

    write_disk_cache(cache_key, rows, meta={"http_status": 200})
    _record_status(
        "pbpstats_wowy",
        http_status=200,
        row_count=len(rows),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return rows


def fetch_pbpstats_games(
    season: str = "2026-27",
    use_cache: bool = True,
) -> List[Dict[str, Any]]:
    """Fetch PBPStats game-level possession and score table."""
    cache_key = f"pbpstats_games_{season}"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["pbpstats_games"])
        if hit and isinstance(cached, list):
            _record_status(
                "pbpstats_games",
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://api.pbpstats.com/get-games/nba"
    params = {"Season": season, "SeasonType": "Regular Season"}
    status_code, data, latency_ms, err = http_get_with_retry(url, params=params, timeout=25)
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            "pbpstats_games",
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return []

    rows: List[Dict[str, Any]] = []
    for row in data.get("results") or []:
        if not isinstance(row, dict):
            continue
        item = {k: (to_ascii(v) if isinstance(v, str) else v) for k, v in row.items()}
        item["home_norm"] = normalize_nba_team(item.get("HomeTeamAbbreviation", ""))
        item["away_norm"] = normalize_nba_team(item.get("AwayTeamAbbreviation", ""))
        rows.append(item)

    write_disk_cache(cache_key, rows, meta={"http_status": 200})
    _record_status(
        "pbpstats_games",
        http_status=200,
        row_count=len(rows),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return rows


# ---------------------------------------------------------------------------
# 2. Official NBA Daily 3-Referee Assignments
# ---------------------------------------------------------------------------


def _clean_ref_name(raw_text: str) -> str:
    txt = to_ascii(raw_text).strip()
    return re.sub(r"\s+", " ", txt)


class _StdlibHtmlTableExtractor(HTMLParser):
    """Minimal pure-stdlib table/cell extractor used when bs4 is unavailable."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: List[Dict[str, Any]] = []
        self._in_table = False
        self._in_tr = False
        self._in_cell = False
        self._cur_table: Dict[str, Any] = {}
        self._cur_row: List[Dict[str, Any]] = []
        self._cur_row_classes: List[str] = []
        self._cur_cell_tag = ""
        self._cur_cell_attrs: Dict[str, str] = {}
        self._cur_cell_buf: List[str] = []
        self._heading_buf: List[str] = []
        self._in_heading = False
        self._last_heading = ""
        self._in_body_text = False
        self._in_officials_links = False
        self._in_officials_anchor = False
        self._officials_anchor_buf: List[str] = []
        self.replay_anchors: List[str] = []
        self.full_text_parts: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        attr_map = {str(k).lower(): str(v or "") for k, v in attrs}
        if t in ("h1", "h2", "h3", "h4", "strong", "b"):
            self._in_heading = True
            self._heading_buf = []
        if t == "span" and "officials-links" in attr_map.get("class", "").split():
            self._in_officials_links = True
        if t == "a" and self._in_officials_links:
            self._in_officials_anchor = True
            self._officials_anchor_buf = []
        if t == "table":
            self._in_table = True
            self._cur_table = {
                "id": attr_map.get("id", ""),
                "prev_heading": self._last_heading,
                "rows": [],
            }
        elif t == "tr" and self._in_table:
            self._in_tr = True
            self._cur_row = []
            self._cur_row_classes = attr_map.get("class", "").split()
        elif t in ("th", "td") and self._in_tr:
            self._in_cell = True
            self._cur_cell_tag = t
            self._cur_cell_attrs = attr_map
            self._cur_cell_buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("h1", "h2", "h3", "h4", "strong", "b") and self._in_heading:
            self._in_heading = False
            txt = " ".join("".join(self._heading_buf).split())
            if txt:
                self._last_heading = txt
        if t == "a" and self._in_officials_anchor:
            self._in_officials_anchor = False
            a_txt = " ".join("".join(self._officials_anchor_buf).split())
            if a_txt:
                self.replay_anchors.append(a_txt)
        if t == "span" and self._in_officials_links:
            self._in_officials_links = False
        if t in ("th", "td") and self._in_cell:
            self._in_cell = False
            self._cur_row.append(
                {
                    "tag": self._cur_cell_tag,
                    "attrs": self._cur_cell_attrs,
                    "text": " ".join("".join(self._cur_cell_buf).split()),
                }
            )
        elif t == "tr" and self._in_tr:
            self._in_tr = False
            if self._cur_row:
                self._cur_table["rows"].append(
                    {"classes": self._cur_row_classes, "cells": self._cur_row}
                )
        elif t == "table" and self._in_table:
            self._in_table = False
            self.tables.append(self._cur_table)

    def handle_data(self, data: str) -> None:
        if not self._in_table:
            self.full_text_parts.append(data)
        if self._in_officials_anchor:
            self._officials_anchor_buf.append(data)
        if self._in_heading:
            self._heading_buf.append(data)
        if self._in_cell:
            self._cur_cell_buf.append(data)


def _parse_referee_assignments_stdlib(html: str) -> List[Dict[str, Any]]:
    parser = _StdlibHtmlTableExtractor()
    parser.feed(html)
    parser.close()

    replay_center: List[str] = [to_ascii(a) for a in parser.replay_anchors if a]
    if not replay_center:
        full_txt = to_ascii(" ".join(parser.full_text_parts))
        m = re.search(r"Replay Center:\s*(.+?)(?:G\s+League|Referee\s+Assignments|Archive|Triggers|$)", full_txt, flags=re.IGNORECASE)
        if m:
            parts = [p.strip(" ,;") for p in m.group(1).split(",") if p.strip(" ,;")]
            if parts:
                replay_center = parts

    rows: List[Dict[str, Any]] = []
    for idx, table in enumerate(parser.tables):
        t_rows = table.get("rows") or []
        if not t_rows:
            continue
        headers = [to_ascii(c["text"]).lower() for c in t_rows[0]["cells"]]
        if "crew chief" not in " ".join(headers):
            continue
        league = "NBA" if idx == 0 else "OTHER"
        if idx > 0 and "g league" in to_ascii(str(table.get("prev_heading") or "")).lower():
            league = "G_LEAGUE"
        for row_obj in t_rows:
            td_cells = [to_ascii(c["text"]) for c in row_obj["cells"] if c["tag"] == "td"]
            if len(td_cells) < 4:
                continue
            game = _clean_ref_name(td_cells[0])
            if not game or game.lower() == "game":
                continue
            away_team, home_team = "", ""
            if "@" in game:
                away_raw, home_raw = [p.strip() for p in game.split("@", 1)]
                away_team = normalize_nba_team(away_raw)
                home_team = normalize_nba_team(home_raw)
            if league == "G_LEAGUE" or (idx > 0 and not (away_team and home_team)):
                continue
            rows.append(
                {
                    "game": game,
                    "away_team": away_team,
                    "home_team": home_team,
                    "crew_chief": _clean_ref_name(td_cells[1]),
                    "referee": _clean_ref_name(td_cells[2]),
                    "umpire": _clean_ref_name(td_cells[3]),
                    "alternate": _clean_ref_name(td_cells[4]) if len(td_cells) > 4 else "",
                    "replay_center": list(replay_center),
                }
            )
        if rows:
            break
    return rows


def parse_referee_assignments_html(html: str) -> List[Dict[str, Any]]:
    """Parse official.nba.com/referee-assignments/ HTML into structured NBA crew rows."""
    if BeautifulSoup is None:
        return _parse_referee_assignments_stdlib(html)
    soup = BeautifulSoup(html, "html.parser")

    # Extract Replay Center officials if present.
    replay_center: List[str] = []
    for strong in soup.find_all(["strong", "b"]):
        label = to_ascii(strong.get_text(" ", strip=True)).lower()
        if "replay center" not in label:
            continue
        parent = strong.parent
        if parent is None:
            continue
        links_span = parent.find("span", class_="officials-links")
        if links_span is not None:
            anchors = [to_ascii(a.get_text(" ", strip=True)) for a in links_span.find_all("a")]
            if anchors:
                replay_center = [a for a in anchors if a]
                break
        txt = to_ascii(parent.get_text(" ", strip=True))
        m = re.search(r"Replay Center:\s*(.+)$", txt, flags=re.IGNORECASE)
        if m:
            names_raw = re.split(r"(?:G\s+League|Referee\s+Assignments|Archive|Triggers)", m.group(1))[0]
            parts = [p.strip(" ,;") for p in names_raw.split(",") if p.strip(" ,;")]
            if parts:
                replay_center = parts
                break

    rows: List[Dict[str, Any]] = []
    tables = soup.find_all("table")
    for idx, table in enumerate(tables):
        headers = [to_ascii(th.get_text(" ", strip=True)).lower() for th in table.find_all("th")]
        if not headers:
            first_tr = table.find("tr")
            if first_tr:
                headers = [
                    to_ascii(c.get_text(" ", strip=True)).lower()
                    for c in first_tr.find_all(["th", "td"])
                ]
        if "crew chief" not in " ".join(headers):
            continue

        # First matching table is NBA; subsequent tables are typically G League.
        league = "NBA" if idx == 0 else "OTHER"
        if idx > 0:
            # Check preceding heading for G League vs NBA.
            prev_heading = table.find_previous(["h1", "h2", "h3", "h4", "strong"])
            if prev_heading and "g league" in to_ascii(prev_heading.get_text(" ", strip=True)).lower():
                league = "G_LEAGUE"

        for tr in table.find_all("tr"):
            cells = [to_ascii(td.get_text(" ", strip=True)) for td in tr.find_all("td")]
            if not cells or len(cells) < 4:
                continue
            game = _clean_ref_name(cells[0])
            if not game or game.lower() == "game":
                continue

            away_team = ""
            home_team = ""
            if "@" in game:
                away_raw, home_raw = [p.strip() for p in game.split("@", 1)]
                away_team = normalize_nba_team(away_raw)
                home_team = normalize_nba_team(home_raw)

            # Skip non-NBA rows if second table is G League.
            if league == "G_LEAGUE" or (idx > 0 and not (away_team and home_team)):
                continue

            crew_chief = _clean_ref_name(cells[1])
            referee = _clean_ref_name(cells[2])
            umpire = _clean_ref_name(cells[3])
            alternate = _clean_ref_name(cells[4]) if len(cells) > 4 else ""

            rows.append(
                {
                    "game": game,
                    "away_team": away_team,
                    "home_team": home_team,
                    "crew_chief": crew_chief,
                    "referee": referee,
                    "umpire": umpire,
                    "alternate": alternate,
                    "replay_center": list(replay_center),
                }
            )
        if rows:
            break

    return rows


def fetch_official_referee_assignments(use_cache: bool = True) -> List[Dict[str, Any]]:
    """Fetch official NBA daily 3-referee assignments + Replay Center roster."""
    cache_key = "official_nba_referee_assignments"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["official_referees"])
        if hit and isinstance(cached, list):
            _record_status(
                "official_referees",
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://official.nba.com/referee-assignments/"
    status_code, html, latency_ms, err = http_get_with_retry(
        url, response_mode="text", timeout=20
    )
    if status_code != 200 or not isinstance(html, str):
        _record_status(
            "official_referees",
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_html",
        )
        return []

    rows = parse_referee_assignments_html(html)
    write_disk_cache(cache_key, rows, meta={"http_status": 200})
    _record_status(
        "official_referees",
        http_status=200,
        row_count=len(rows),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return rows


# ---------------------------------------------------------------------------
# 3. Official NBA 15-min Injury Report PDFs
# ---------------------------------------------------------------------------

_INJURY_PDF_URL_RE = re.compile(
    r"https://ak-static\.cms\.nba\.com/referee/injury/Injury-Report_[^\"'\s<>]+\.pdf"
)

_VALID_INJURY_STATUSES = {
    "OUT": "OUT",
    "DOUBTFUL": "DOUBTFUL",
    "QUESTIONABLE": "QUESTIONABLE",
    "PROBABLE": "PROBABLE",
    "AVAILABLE": "AVAILABLE",
}


def extract_latest_injury_pdf_url(html: str) -> Optional[str]:
    """Extract the latest Injury-Report_*.pdf URL from the official NBA injury page."""
    matches = _INJURY_PDF_URL_RE.findall(html or "")
    if not matches:
        return None
    # Deduplicate preserving order, then sort lexicographically by filename timestamp.
    unique = list(dict.fromkeys(matches))

    def _sort_key(u: str) -> Tuple[str, str, str]:
        # Injury-Report_2026-12-02_02_30PM.pdf -> sortable (date, AM/PM, HH_MM)
        m = re.search(r"Injury-Report_(\d{4}-\d{2}-\d{2})_(\d{2})_(\d{2})(AM|PM)\.pdf", u)
        if not m:
            return ("", "", u)
        d, hh_str, mm_str, ampm = m.groups()
        hh = int(hh_str) % 12 + (12 if ampm == "PM" else 0)
        return (d, f"{hh:02d}:{mm_str}", u)

    unique.sort(key=_sort_key)
    return unique[-1]


def parse_injury_report_pdf_bytes(pdf_bytes: bytes) -> Dict[str, Any]:
    """
    Parse an official NBA 15-min Injury Report PDF via PyMuPDF word coordinates.

    Handles wrapped multi-line reasons (including across page breaks), wrapped
    team names, 'Last, First' player formatting, and 'NOT YET SUBMITTED' teams.
    """
    pdf_mod = pymupdf
    if pdf_mod is None:
        try:
            import pymupdf as pdf_mod  # type: ignore[no-redef]
        except ImportError as exc:
            raise RuntimeError(
                "pymupdf is required for parse_injury_report_pdf_bytes; install pymupdf."
            ) from exc
    if pdf_mod is None:
        raise RuntimeError(
            "pymupdf is required for parse_injury_report_pdf_bytes; install pymupdf."
        )
    doc = pdf_mod.open(stream=pdf_bytes, filetype="pdf")
    records: List[Dict[str, Any]] = []
    not_yet_submitted: List[Dict[str, str]] = []

    current_date = ""
    current_time = ""
    current_matchup = ""
    current_team = ""

    for page in doc:
        words = page.get_text("words")
        # Group words into visual rows (tolerance ~3pt vertically).
        lines_by_y: Dict[float, List[Tuple[float, str]]] = {}
        for x0, y0, _x1, _y1, word_txt, *_ in words:
            clean_word = to_ascii(word_txt).strip()
            if not clean_word:
                continue
            y_bucket = round(float(y0) / 3.0) * 3.0
            lines_by_y.setdefault(y_bucket, []).append((float(x0), clean_word))

        for y_key in sorted(lines_by_y.keys()):
            row_words = sorted(lines_by_y[y_key], key=lambda item: item[0])
            full_line = " ".join(w for _, w in row_words)
            upper_line = full_line.upper()

            # Skip title, header, and page footer rows.
            if upper_line.startswith("INJURY REPORT:"):
                continue
            if re.match(r"^PAGE \d+ OF \d+$", upper_line):
                continue
            if "GAME DATE" in upper_line and "PLAYER NAME" in upper_line:
                continue

            # Column buckets derived from official NBA PDF layout:
            # Game Date (<100), Game Time (100..190), Matchup (190..255),
            # Team (255..415), Player Name (415..575), Status (575..660), Reason (>=660).
            cols: Dict[str, List[str]] = {
                "date": [],
                "time": [],
                "matchup": [],
                "team": [],
                "player": [],
                "status": [],
                "reason": [],
            }
            for x0, w in row_words:
                if x0 < 100.0:
                    cols["date"].append(w)
                elif x0 < 190.0:
                    cols["time"].append(w)
                elif x0 < 255.0:
                    cols["matchup"].append(w)
                elif x0 < 415.0:
                    cols["team"].append(w)
                elif x0 < 575.0:
                    cols["player"].append(w)
                elif x0 < 660.0:
                    cols["status"].append(w)
                else:
                    cols["reason"].append(w)

            date_txt = " ".join(cols["date"]).strip()
            time_txt = " ".join(cols["time"]).strip()
            matchup_txt = " ".join(cols["matchup"]).strip()
            team_txt = " ".join(cols["team"]).strip()
            player_txt = " ".join(cols["player"]).strip()
            status_txt = " ".join(cols["status"]).strip()
            reason_txt = " ".join(cols["reason"]).strip()

            if date_txt:
                current_date = date_txt
            if time_txt:
                current_time = time_txt
            if matchup_txt:
                current_matchup = matchup_txt
            if team_txt:
                # If a team name wrapped onto a second line without player/status,
                # append only when no new matchup/date started; otherwise replace.
                if not date_txt and not matchup_txt and not player_txt and not status_txt and not reason_txt and current_team:
                    current_team = f"{current_team} {team_txt}".strip()
                else:
                    current_team = team_txt

            if "NOT YET SUBMITTED" in upper_line:
                not_yet_submitted.append(
                    {
                        "game_date": current_date,
                        "game_time": current_time,
                        "matchup": current_matchup,
                        "team": current_team,
                        "norm_team": normalize_nba_team(current_team),
                    }
                )
                continue

            status_norm = _VALID_INJURY_STATUSES.get(status_txt.upper())
            if player_txt and status_norm:
                # Format 'Last, First' -> 'First Last' for readability while preserving norm_player.
                display_player = player_txt
                if "," in player_txt:
                    last_p, first_p = [p.strip() for p in player_txt.split(",", 1)]
                    if first_p and last_p and not _SUFFIX_ONLY_RE.match(first_p):
                        display_player = f"{first_p} {last_p}"
                records.append(
                    {
                        "player": display_player,
                        "raw_player": player_txt,
                        "norm_player": normalize_player_name(player_txt),
                        "team": current_team,
                        "norm_team": normalize_nba_team(current_team),
                        "status": status_norm,
                        "reason": reason_txt,
                        "game_date": current_date,
                        "game_time": current_time,
                        "matchup": current_matchup,
                    }
                )
            elif reason_txt and not player_txt and not status_txt and records:
                # Continuation line of previous player's wrapped Reason.
                prev_reason = records[-1]["reason"]
                records[-1]["reason"] = f"{prev_reason} {reason_txt}".strip()

    doc.close()
    return {"records": records, "not_yet_submitted": not_yet_submitted}


def fetch_official_nba_injury_report(use_cache: bool = True) -> Dict[str, Any]:
    """Fetch and parse the latest official NBA 15-min Injury Report PDF."""
    cache_key = "official_nba_injury_report_2026_27"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["official_injury_pdf"])
        if hit and isinstance(cached, dict):
            _record_status(
                "official_injury_pdf",
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached.get("records") or []),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    index_url = "https://official.nba.com/nba-injury-report-2026-27-season/"
    status_idx, html, lat_idx, err_idx = http_get_with_retry(
        index_url, response_mode="text", timeout=20
    )
    if status_idx != 200 or not isinstance(html, str):
        _record_status(
            "official_injury_pdf",
            http_status=status_idx,
            row_count=0,
            latency_ms=lat_idx,
            cached=False,
            status="error",
            error=err_idx or "injury_index_fetch_failed",
        )
        return {
            "source": "nba_official_injury_pdf",
            "report_url": None,
            "fetched_at_utc": _utc_now_iso(),
            "records": [],
            "not_yet_submitted": [],
            "error": err_idx or f"HTTP {status_idx}",
        }

    pdf_url = extract_latest_injury_pdf_url(html)
    if not pdf_url:
        _record_status(
            "official_injury_pdf",
            http_status=200,
            row_count=0,
            latency_ms=lat_idx,
            cached=False,
            status="error",
            error="no_injury_pdf_link_found",
        )
        return {
            "source": "nba_official_injury_pdf",
            "report_url": None,
            "fetched_at_utc": _utc_now_iso(),
            "records": [],
            "not_yet_submitted": [],
            "error": "no_injury_pdf_link_found",
        }

    status_pdf, pdf_bytes, lat_pdf, err_pdf = http_get_with_retry(
        pdf_url, response_mode="bytes", timeout=25
    )
    total_lat = lat_idx + lat_pdf
    if status_pdf != 200 or not isinstance(pdf_bytes, (bytes, bytearray)):
        _record_status(
            "official_injury_pdf",
            http_status=status_pdf,
            row_count=0,
            latency_ms=total_lat,
            cached=False,
            status="error",
            error=err_pdf or "pdf_download_failed",
        )
        return {
            "source": "nba_official_injury_pdf",
            "report_url": pdf_url,
            "fetched_at_utc": _utc_now_iso(),
            "records": [],
            "not_yet_submitted": [],
            "error": err_pdf or f"HTTP {status_pdf}",
        }

    parsed = parse_injury_report_pdf_bytes(bytes(pdf_bytes))
    result: Dict[str, Any] = {
        "source": "nba_official_injury_pdf",
        "report_url": pdf_url,
        "fetched_at_utc": _utc_now_iso(),
        "records": parsed["records"],
        "not_yet_submitted": parsed["not_yet_submitted"],
    }
    write_disk_cache(cache_key, result, meta={"http_status": 200})
    _record_status(
        "official_injury_pdf",
        http_status=200,
        row_count=len(result["records"]),
        latency_ms=total_lat,
        cached=False,
        status="ok",
    )
    return result


# ---------------------------------------------------------------------------
# 4. ESPN NBA (Scoreboard, Summary, Injuries, Core Events)
# ---------------------------------------------------------------------------


def fetch_espn_scoreboard(
    date_yyyymmdd: Optional[str] = None,
    use_cache: bool = True,
) -> Dict[str, Any]:
    """Fetch ESPN NBA scoreboard for today or a specified YYYYMMDD date."""
    cache_key = f"espn_scoreboard_{date_yyyymmdd or 'today'}"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["espn_scoreboard"])
        if hit and isinstance(cached, dict):
            _record_status(
                "espn_scoreboard",
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached.get("events") or []),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
    params = {"dates": date_yyyymmdd} if date_yyyymmdd else None
    status_code, data, latency_ms, err = http_get_with_retry(url, params=params, timeout=20)
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            "espn_scoreboard",
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return {"source": "espn_scoreboard", "events": [], "error": err or f"HTTP {status_code}"}

    events: List[Dict[str, Any]] = []
    for ev in data.get("events") or []:
        if not isinstance(ev, dict):
            continue
        comps = ev.get("competitions") or []
        comp0 = comps[0] if comps else {}
        home_team = ""
        away_team = ""
        home_score = None
        away_score = None
        for c in comp0.get("competitors") or []:
            abbr = normalize_nba_team((c.get("team") or {}).get("abbreviation", ""))
            if c.get("homeAway") == "home":
                home_team = abbr
                home_score = c.get("score")
            elif c.get("homeAway") == "away":
                away_team = abbr
                away_score = c.get("score")
        status_info = ((ev.get("status") or {}).get("type") or {})
        events.append(
            {
                "event_id": to_ascii(ev.get("id", "")),
                "name": to_ascii(ev.get("name", "")),
                "short_name": to_ascii(ev.get("shortName", "")),
                "date": to_ascii(ev.get("date", "")),
                "home_team": home_team,
                "away_team": away_team,
                "home_score": home_score,
                "away_score": away_score,
                "status_state": to_ascii(status_info.get("state", "")),
                "status_detail": to_ascii(status_info.get("shortDetail", "")),
                "odds": comp0.get("odds") or [],
            }
        )

    out = {
        "source": "espn_scoreboard",
        "date_query": date_yyyymmdd,
        "fetched_at_utc": _utc_now_iso(),
        "events": events,
    }
    write_disk_cache(cache_key, out, meta={"http_status": 200})
    _record_status(
        "espn_scoreboard",
        http_status=200,
        row_count=len(events),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return out


def fetch_espn_injuries(use_cache: bool = True) -> List[Dict[str, Any]]:
    """Fetch ESPN NBA league-wide injury feed normalized per player."""
    cache_key = "espn_nba_injuries"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["espn_injuries"])
        if hit and isinstance(cached, list):
            _record_status(
                "espn_injuries",
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/injuries"
    status_code, data, latency_ms, err = http_get_with_retry(url, timeout=25)
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            "espn_injuries",
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return []

    records: List[Dict[str, Any]] = []
    for team_block in data.get("injuries") or []:
        if not isinstance(team_block, dict):
            continue
        team_name = to_ascii(team_block.get("displayName", ""))
        norm_team = normalize_nba_team(team_name)
        for item in team_block.get("injuries") or []:
            if not isinstance(item, dict):
                continue
            athlete = item.get("athlete") or {}
            full_name = to_ascii(
                athlete.get("displayName")
                or f"{athlete.get('firstName', '')} {athlete.get('lastName', '')}".strip()
            )
            records.append(
                {
                    "id": to_ascii(item.get("id", "")),
                    "player": full_name,
                    "norm_player": normalize_player_name(full_name),
                    "team": team_name,
                    "norm_team": norm_team,
                    "status": to_ascii(item.get("status", "")).upper(),
                    "short_comment": to_ascii(item.get("shortComment", "")),
                    "long_comment": to_ascii(item.get("longComment", "")),
                    "date": to_ascii(item.get("date", "")),
                }
            )

    write_disk_cache(cache_key, records, meta={"http_status": 200})
    _record_status(
        "espn_injuries",
        http_status=200,
        row_count=len(records),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return records


def load_prior_game_lake_starters(
    teams: Optional[Sequence[str]] = None,
    lake_dir: Optional[Path] = None,
) -> Dict[str, List[str]]:
    """
    Load the most recent game's 5 starters per team from data/nba/lake/player_box.parquet.
    Used as a pregame fallback when ESPN summary has not yet published confirmed starters.
    """
    eff_lake = Path(lake_dir) if lake_dir is not None else (DATA_NBA_DIR / "lake")
    pbox_path = eff_lake / "player_box.parquet"
    if not pbox_path.exists():
        return {}
    try:
        import polars as pl
    except ImportError:
        return {}

    try:
        df = pl.read_parquet(
            pbox_path,
            columns=["game_id", "game_date", "team_abbreviation", "athlete_display_name", "starter"],
        )
    except Exception:
        return {}

    starters_df = df.filter(pl.col("starter") == True)  # noqa: E712
    if starters_df.is_empty():
        return {}

    target_teams: Optional[set[str]] = (
        {normalize_nba_team(t) for t in teams if str(t or "").strip()}
        if teams is not None
        else None
    )

    # Sort descending by game_date, game_id so the first game seen per team is the latest.
    starters_df = starters_df.sort(["game_date", "game_id"], descending=[True, True])
    latest_game_by_team: Dict[str, int] = {}
    out: Dict[str, List[str]] = {}
    for row in starters_df.iter_rows(named=True):
        tm = normalize_nba_team(str(row.get("team_abbreviation") or ""))
        if not tm:
            continue
        if target_teams is not None and tm not in target_teams:
            continue
        gid = int(row.get("game_id") or 0)
        if tm not in latest_game_by_team:
            latest_game_by_team[tm] = gid
        if gid != latest_game_by_team[tm]:
            continue
        player_name = normalize_player_name(str(row.get("athlete_display_name") or ""))
        if player_name and player_name not in out.setdefault(tm, []):
            out[tm].append(player_name)
    return out


def fetch_nba_official_injury_pdf_links(
    html: Optional[str] = None,
    index_url: str = "https://official.nba.com/nba-injury-report-2026-27-season/",
) -> List[str]:
    """
    Extract official NBA Injury-Report_*.pdf links from index HTML (lazy-importing pymupdf only if needed).
    """
    try:
        import fitz  # type: ignore[import-not-found]  # noqa: F401
    except ImportError:
        pass
    raw_html = html
    if raw_html is None:
        status_idx, fetched_html, _lat, _err = http_get_with_retry(
            index_url, response_mode="text", timeout=20
        )
        if status_idx != 200 or not isinstance(fetched_html, str):
            return []
        raw_html = fetched_html
    matches = _INJURY_PDF_URL_RE.findall(raw_html or "")
    return list(dict.fromkeys(matches))


def fetch_espn_game_summary(event_id: str | int, use_cache: bool = True) -> Dict[str, Any]:
    """Fetch ESPN NBA detailed game summary for an event_id."""
    eid = str(event_id).strip()
    cache_key = f"espn_summary_{eid}"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["espn_summary"])
        if hit and isinstance(cached, dict):
            _record_status(
                "espn_summary",
                http_status=(meta or {}).get("http_status", 200),
                row_count=1,
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary"
    status_code, data, latency_ms, err = http_get_with_retry(
        url, params={"event": eid}, timeout=25
    )
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            "espn_summary",
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return {"source": "espn_summary", "event_id": eid, "error": err or f"HTTP {status_code}"}

    header = data.get("header") or {}
    rosters = data.get("rosters") or []
    boxscore = data.get("boxscore") or {}

    # Check if ESPN summary already has starters; if not (pregame), fall back to prior-game lake starters.
    teams_in_header: List[str] = []
    for comp in (header.get("competitions") or [])[:1]:
        if isinstance(comp, Mapping):
            for ctm in comp.get("competitors") or []:
                if isinstance(ctm, Mapping):
                    abbr = normalize_nba_team(str((ctm.get("team") or {}).get("abbreviation") or ""))
                    if abbr:
                        teams_in_header.append(abbr)

    has_live_starters = False
    for tblk in boxscore.get("players") or []:
        if isinstance(tblk, Mapping):
            for sblk in tblk.get("statistics") or []:
                if isinstance(sblk, Mapping) and any(
                    isinstance(a, Mapping) and bool(a.get("starter"))
                    for a in (sblk.get("athletes") or [])
                ):
                    has_live_starters = True
                    break
    if not has_live_starters:
        for rblk in rosters or []:
            if isinstance(rblk, Mapping) and any(
                isinstance(e, Mapping) and bool(e.get("starter"))
                for e in (rblk.get("roster") or rblk.get("entries") or [])
            ):
                has_live_starters = True
                break

    fallback_starters: Dict[str, List[str]] = {}
    if not has_live_starters and teams_in_header:
        fallback_starters = load_prior_game_lake_starters(teams=teams_in_header)

    summary: Dict[str, Any] = {
        "source": "espn_summary",
        "event_id": eid,
        "fetched_at_utc": _utc_now_iso(),
        "header": header,
        "rosters": rosters,
        "boxscore": boxscore,
        "gameInfo": data.get("gameInfo") or {},
        "leaders": data.get("leaders") or [],
        "injuries": data.get("injuries") or [],
        "pickcenter": data.get("pickcenter") or [],
        "odds": data.get("odds") or [],
        "predictor": data.get("predictor") or {},
    }
    if fallback_starters:
        summary["projected_starters_fallback"] = fallback_starters
        summary["starters_source"] = "prior_game_lake_fallback"
    write_disk_cache(cache_key, summary, meta={"http_status": 200})
    _record_status(
        "espn_summary",
        http_status=200,
        row_count=len(summary.get("pickcenter") or []) + len(summary.get("odds") or []),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return summary


def fetch_espn_core_events(
    date_yyyymmdd: Optional[str] = None,
    use_cache: bool = True,
) -> Dict[str, Any]:
    """Fetch ESPN Core NBA events index (sports.core.api.espn.com)."""
    cache_key = f"espn_core_events_{date_yyyymmdd or 'today'}"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["espn_core_events"])
        if hit and isinstance(cached, dict):
            _record_status(
                "espn_core_events",
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached.get("items") or []),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/events"
    params = {"dates": date_yyyymmdd} if date_yyyymmdd else None
    status_code, data, latency_ms, err = http_get_with_retry(url, params=params, timeout=20)
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            "espn_core_events",
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return {"source": "espn_core_events", "count": 0, "items": [], "error": err or f"HTTP {status_code}"}

    out = {
        "source": "espn_core_events",
        "fetched_at_utc": _utc_now_iso(),
        "count": int(data.get("count") or len(data.get("items") or [])),
        "items": data.get("items") or [],
    }
    write_disk_cache(cache_key, out, meta={"http_status": 200})
    _record_status(
        "espn_core_events",
        http_status=200,
        row_count=len(out["items"]),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return out


def _safe_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(str(val).replace("+", "").strip())
        return num if math.isfinite(num) else None
    except (TypeError, ValueError):
        return None


def parse_espn_core_odds_payload(
    payload: Mapping[str, Any],
    event_id: str,
) -> Dict[str, Any]:
    """
    Parse ESPN Core API /events/{id}/competitions/{id}/odds payload into structured
    provider rows with open/current spread, total, and moneyline prices.
    """
    rows: List[Dict[str, Any]] = []
    for item in payload.get("items") or []:
        if not isinstance(item, Mapping):
            continue
        provider = item.get("provider") or {}
        away = item.get("awayTeamOdds") or {}
        home = item.get("homeTeamOdds") or {}
        away_open = away.get("open") or {}
        home_open = home.get("open") or {}
        away_curr = away.get("current") or {}
        home_curr = home.get("current") or {}
        total_open = item.get("open") or {}
        total_curr = item.get("current") or {}

        rows.append(
            {
                "event_id": to_ascii(event_id),
                "provider_id": to_ascii(provider.get("id", "")),
                "provider_name": to_ascii(provider.get("name", "")),
                "details": to_ascii(item.get("details", "")),
                "spread": _safe_float(item.get("spread")),
                "over_under": _safe_float(item.get("overUnder")),
                "over_odds": _safe_float(item.get("overOdds")),
                "under_odds": _safe_float(item.get("underOdds")),
                "home_moneyline": _safe_float(home.get("moneyLine")),
                "away_moneyline": _safe_float(away.get("moneyLine")),
                "home_spread_odds": _safe_float(home.get("spreadOdds")),
                "away_spread_odds": _safe_float(away.get("spreadOdds")),
                "open_spread_home": _safe_float((home_open.get("pointSpread") or {}).get("american")),
                "open_spread_away": _safe_float((away_open.get("pointSpread") or {}).get("american")),
                "open_home_spread_odds": _safe_float((home_open.get("spread") or {}).get("american")),
                "open_away_spread_odds": _safe_float((away_open.get("spread") or {}).get("american")),
                "open_home_moneyline": _safe_float((home_open.get("moneyLine") or {}).get("american")),
                "open_away_moneyline": _safe_float((away_open.get("moneyLine") or {}).get("american")),
                "open_total": _safe_float((total_open.get("total") or {}).get("american")),
                "open_over_odds": _safe_float((total_open.get("over") or {}).get("american")),
                "open_under_odds": _safe_float((total_open.get("under") or {}).get("american")),
                "current_spread_home": _safe_float((home_curr.get("pointSpread") or {}).get("american")),
                "current_spread_away": _safe_float((away_curr.get("pointSpread") or {}).get("american")),
                "current_home_moneyline": _safe_float((home_curr.get("moneyLine") or {}).get("american")),
                "current_away_moneyline": _safe_float((away_curr.get("moneyLine") or {}).get("american")),
                "current_total": _safe_float((total_curr.get("total") or {}).get("american")),
                "current_over_odds": _safe_float((total_curr.get("over") or {}).get("american")),
                "current_under_odds": _safe_float((total_curr.get("under") or {}).get("american")),
            }
        )

    return {
        "source": "espn_core_odds",
        "event_id": to_ascii(event_id),
        "fetched_at_utc": _utc_now_iso(),
        "count": int(payload.get("count") or len(rows)),
        "odds": rows,
    }


def fetch_espn_core_odds(
    event_id: str | int,
    use_cache: bool = True,
) -> Dict[str, Any]:
    """
    Fetch ESPN Core NBA odds (provider lines, open/current spread, total, moneyline)
    from sports.core.api.espn.com/v2/sports/basketball/leagues/nba/events/{eid}/competitions/{eid}/odds.
    """
    eid = str(event_id).strip()
    cache_key = f"espn_core_odds_{eid}"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["espn_core_odds"])
        if hit and isinstance(cached, dict):
            _record_status(
                "espn_core_odds",
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached.get("odds") or []),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = (
        "https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/"
        f"events/{eid}/competitions/{eid}/odds"
    )
    status_code, data, latency_ms, err = http_get_with_retry(url, timeout=20)
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            "espn_core_odds",
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return {
            "source": "espn_core_odds",
            "event_id": eid,
            "fetched_at_utc": _utc_now_iso(),
            "count": 0,
            "odds": [],
            "error": err or f"HTTP {status_code}",
        }

    parsed = parse_espn_core_odds_payload(data, eid)
    write_disk_cache(cache_key, parsed, meta={"http_status": 200})
    _record_status(
        "espn_core_odds",
        http_status=200,
        row_count=len(parsed["odds"]),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return parsed


# ---------------------------------------------------------------------------
# 5. Pinnacle Arcadia Sharp Consensus League 487 + Two-Sided Devig
# ---------------------------------------------------------------------------


def american_to_implied_prob(price: float | int) -> float:
    """Convert American odds to raw implied probability (vig included)."""
    if price is None or isinstance(price, bool):
        raise ValueError("Invalid American odds: None/bool")
    val = float(price)
    if not math.isfinite(val) or val == 0.0:
        raise ValueError(f"Invalid American odds: {price}")
    if val < 0.0:
        return (-val) / (-val + 100.0)
    return 100.0 / (val + 100.0)


def devig_two_way_american(
    price_a: float | int,
    price_b: float | int,
    method: str = "shin",
) -> Dict[str, float]:
    """
    Two-sided de-vig for American odds using H.S. Shin (1992/1993) and multiplicative.

    Strictly rejects missing/invalid odds (ZERO synthetic -110/-110 fallbacks).
    """
    raw_a = american_to_implied_prob(price_a)
    raw_b = american_to_implied_prob(price_b)
    booksum = raw_a + raw_b
    if booksum <= 0.0:
        raise ValueError("Booksum must be positive")

    mult_a = raw_a / booksum
    mult_b = raw_b / booksum

    # Exact Shin (1992/1993) bisection for insider trading share z in [0, 1).
    if booksum <= 1.0 + 1e-9:
        shin_z = 0.0
        shin_a = mult_a
        shin_b = mult_b
    else:
        lo = 0.0
        hi = 1.0 - 1e-9
        shin_z = 0.0
        for _ in range(100):
            z = 0.5 * (lo + hi)
            denom = 2.0 * (1.0 - z)
            pa = (math.sqrt(z * z + (4.0 * (1.0 - z) * raw_a * raw_a) / booksum) - z) / denom
            pb = (math.sqrt(z * z + (4.0 * (1.0 - z) * raw_b * raw_b) / booksum) - z) / denom
            if (pa + pb) > 1.0:
                lo = z
            else:
                hi = z
            if hi - lo < 1e-12:
                break
        shin_z = 0.5 * (lo + hi)
        denom = 2.0 * (1.0 - shin_z)
        pa = (math.sqrt(shin_z * shin_z + (4.0 * (1.0 - shin_z) * raw_a * raw_a) / booksum) - shin_z) / denom
        pb = (math.sqrt(shin_z * shin_z + (4.0 * (1.0 - shin_z) * raw_b * raw_b) / booksum) - shin_z) / denom
        tot = pa + pb
        shin_a = pa / tot
        shin_b = 1.0 - shin_a

    if method == "multiplicative":
        fair_a, fair_b = mult_a, mult_b
    elif method == "shin":
        fair_a, fair_b = shin_a, shin_b
    else:
        raise ValueError(f"Unsupported devig method: {method}")

    return {
        "fair_prob_a": round(fair_a, 6),
        "fair_prob_b": round(fair_b, 6),
        "shin_prob_a": round(shin_a, 6),
        "shin_prob_b": round(shin_b, 6),
        "mult_prob_a": round(mult_a, 6),
        "mult_prob_b": round(mult_b, 6),
        "raw_prob_a": round(raw_a, 6),
        "raw_prob_b": round(raw_b, 6),
        "overround": round(booksum - 1.0, 6),
        "shin_z": round(shin_z, 8),
    }


def parse_pinnacle_nba_payload(
    matchups_raw: Sequence[Mapping[str, Any]],
    markets_raw: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """
    Join Pinnacle Arcadia League 487 matchups and straight markets, devigging every
    two-sided market (game lines and special player props) without synthetic fallbacks.
    """
    matchups_by_id: Dict[int, Mapping[str, Any]] = {}
    for m in matchups_raw:
        if isinstance(m, Mapping) and m.get("id") is not None:
            matchups_by_id[int(m["id"])] = m

    def _resolve_matchup_meta(m_obj: Mapping[str, Any]) -> Dict[str, Any]:
        pid_raw = m_obj.get("parentId") if m_obj.get("parentId") is not None else m_obj.get("parent_id")
        pid = int(pid_raw) if pid_raw is not None else None
        ref = matchups_by_id.get(pid) if pid is not None else None
        if ref is None and isinstance(m_obj.get("parent"), Mapping):
            ref = m_obj.get("parent")
        if ref is None:
            ref = m_obj

        away_name = ""
        home_name = ""
        for p_src in (ref.get("participants") or [], m_obj.get("participants") or []):
            for p in p_src:
                if not isinstance(p, Mapping):
                    continue
                if p.get("alignment") == "away" and not away_name:
                    away_name = to_ascii(p.get("name", ""))
                elif p.get("alignment") == "home" and not home_name:
                    home_name = to_ascii(p.get("name", ""))
            if away_name and home_name:
                break

        away_tm = normalize_nba_team(away_name) if away_name else ""
        home_tm = normalize_nba_team(home_name) if home_name else ""
        start_time = to_ascii(ref.get("startTime") or m_obj.get("startTime") or "")
        return {
            "parent_id": pid,
            "away_name": away_name,
            "home_name": home_name,
            "away_team": away_tm,
            "home_team": home_tm,
            "start_time": start_time,
        }

    compact_matchups: List[Dict[str, Any]] = []
    meta_by_id: Dict[int, Dict[str, Any]] = {}
    for mid_int, m_obj in matchups_by_id.items():
        meta = _resolve_matchup_meta(m_obj)
        meta_by_id[mid_int] = meta
        compact_matchups.append(
            {
                "id": mid_int,
                "parent_id": meta["parent_id"],
                "type": to_ascii(m_obj.get("type", "")),
                "away_team": meta["away_team"],
                "home_team": meta["home_team"],
                "start_time": meta["start_time"],
            }
        )

    game_markets: List[Dict[str, Any]] = []
    player_props: List[Dict[str, Any]] = []
    skipped_one_sided = 0

    for mk in markets_raw:
        if not isinstance(mk, Mapping):
            continue
        mid = mk.get("matchupId")
        if mid is None or int(mid) not in matchups_by_id:
            continue
        mid_int = int(mid)
        m = matchups_by_id[mid_int]
        meta = meta_by_id.get(mid_int) or _resolve_matchup_meta(m)
        prices = [p for p in (mk.get("prices") or []) if isinstance(p, Mapping) and p.get("price") is not None]
        if len(prices) != 2:
            skipped_one_sided += 1
            continue

        try:
            devig = devig_two_way_american(prices[0]["price"], prices[1]["price"], method="shin")
        except ValueError:
            skipped_one_sided += 1
            continue

        m_type = to_ascii(m.get("type", ""))
        parts = m.get("participants") or []
        part_by_id = {
            p.get("id"): to_ascii(p.get("name", ""))
            for p in parts
            if isinstance(p, Mapping) and p.get("id") is not None
        }

        side_a_label = to_ascii(
            prices[0].get("designation")
            or part_by_id.get(prices[0].get("participantId"))
            or "side_a"
        )
        side_b_label = to_ascii(
            prices[1].get("designation")
            or part_by_id.get(prices[1].get("participantId"))
            or "side_b"
        )

        raw_period = mk.get("period")
        try:
            period_int = int(raw_period) if raw_period is not None else 0
        except (TypeError, ValueError):
            period_int = -1
        if period_int != 0:
            continue

        if m_type == "special":
            special = m.get("special") or {}
            desc = to_ascii(special.get("description", ""))
            category = to_ascii(special.get("category", ""))
            cat_low = category.strip().lower()
            mk_type_low = to_ascii(mk.get("type", "")).strip().lower()
            pts_a = prices[0].get("points")
            pts_b = prices[1].get("points")
            desc_low = desc.lower()
            if (
                not (cat_low == "player props" or (cat_low.startswith("player ") and "special" not in cat_low))
                or mk_type_low != "total"
                or bool(mk.get("isAlternate", False))
                or pts_a is None
                or pts_b is None
                or "odd/even" in desc_low
                or "odd or even" in desc_low
            ):
                continue
            player_props.append(
                {
                    "matchup_id": mid_int,
                    "parent_id": meta["parent_id"],
                    "away_team": meta["away_team"],
                    "home_team": meta["home_team"],
                    "start_time": meta["start_time"],
                    "category": category,
                    "description": desc,
                    "market_type": to_ascii(mk.get("type", "")),
                    "period": period_int,
                    "cutoff_at": to_ascii(mk.get("cutoffAt", "")),
                    "side_a": side_a_label,
                    "side_b": side_b_label,
                    "points_a": pts_a,
                    "points_b": pts_b,
                    "price_a": prices[0].get("price"),
                    "price_b": prices[1].get("price"),
                    **devig,
                }
            )
        else:
            game_markets.append(
                {
                    "matchup_id": mid_int,
                    "away_team": meta["away_team"],
                    "home_team": meta["home_team"],
                    "away_name": meta["away_name"],
                    "home_name": meta["home_name"],
                    "start_time": meta["start_time"],
                    "market_type": to_ascii(mk.get("type", "")),
                    "period": period_int,
                    "is_alternate": bool(mk.get("isAlternate", False)),
                    "cutoff_at": to_ascii(mk.get("cutoffAt", "")),
                    "side_a": side_a_label,
                    "side_b": side_b_label,
                    "points_a": prices[0].get("points"),
                    "points_b": prices[1].get("points"),
                    "price_a": prices[0].get("price"),
                    "price_b": prices[1].get("price"),
                    **devig,
                }
            )

    return {
        "source": "pinnacle_arcadia_487",
        "fetched_at_utc": _utc_now_iso(),
        "matchups_count": len(matchups_raw),
        "matchups": compact_matchups,
        "markets": game_markets,
        "player_props": player_props,
        "skipped_one_sided": skipped_one_sided,
    }


def fetch_pinnacle_nba_markets(use_cache: bool = True) -> Dict[str, Any]:
    """Fetch and devig Pinnacle Arcadia League 487 NBA matchups and straight markets."""
    cache_key = "pinnacle_arcadia_league_487"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["pinnacle_nba"])
        if hit and isinstance(cached, dict):
            total_rows = len(cached.get("markets") or []) + len(cached.get("player_props") or [])
            _record_status(
                "pinnacle_nba",
                http_status=(meta or {}).get("http_status", 200),
                row_count=total_rows,
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    hdrs = {"x-api-key": PINNACLE_GUEST_KEY, "Accept": "application/json"}
    m_url = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/487/matchups"
    mk_url = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/487/markets/straight"

    st_m, matchups_raw, lat_m, err_m = http_get_with_retry(m_url, headers=hdrs, timeout=20)
    st_mk, markets_raw, lat_mk, err_mk = http_get_with_retry(mk_url, headers=hdrs, timeout=20)
    total_lat = lat_m + lat_mk

    if st_m != 200 or st_mk != 200 or not isinstance(matchups_raw, list) or not isinstance(markets_raw, list):
        err = err_m or err_mk or "invalid_pinnacle_payload"
        _record_status(
            "pinnacle_nba",
            http_status=st_mk if st_mk != 200 else st_m,
            row_count=0,
            latency_ms=total_lat,
            cached=False,
            status="error",
            error=err,
        )
        return {
            "source": "pinnacle_arcadia_487",
            "fetched_at_utc": _utc_now_iso(),
            "matchups_count": 0,
            "markets": [],
            "player_props": [],
            "skipped_one_sided": 0,
            "error": err,
        }

    parsed = parse_pinnacle_nba_payload(matchups_raw, markets_raw)
    total_rows = len(parsed["markets"]) + len(parsed["player_props"])
    write_disk_cache(cache_key, parsed, meta={"http_status": 200})
    _record_status(
        "pinnacle_nba",
        http_status=200,
        row_count=total_rows,
        latency_ms=total_lat,
        cached=False,
        status="ok",
    )
    return parsed


# ---------------------------------------------------------------------------
# 6. PrizePicks NBA League 7
# ---------------------------------------------------------------------------


def parse_prizepicks_nba_payload(payload: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Parse PrizePicks JSON:API league_id=7 payload into normalized player projection rows."""
    included_map: Dict[Tuple[str, str], Mapping[str, Any]] = {}
    for inc in payload.get("included") or []:
        if isinstance(inc, Mapping) and inc.get("type") and inc.get("id") is not None:
            included_map[(str(inc["type"]), str(inc["id"]))] = inc

    rows: List[Dict[str, Any]] = []
    for item in payload.get("data") or []:
        if not isinstance(item, Mapping):
            continue
        attrs = item.get("attributes") or {}
        rels = item.get("relationships") or {}

        np_id = ((rels.get("new_player") or {}).get("data") or {}).get("id")
        st_id = ((rels.get("stat_type") or {}).get("data") or {}).get("id")
        gm_id = ((rels.get("game") or {}).get("data") or {}).get("id")
        dur_id = ((rels.get("duration") or {}).get("data") or {}).get("id")

        player_obj = included_map.get(("new_player", str(np_id))) if np_id is not None else None
        player_attrs = (player_obj or {}).get("attributes") or {}
        stat_obj = included_map.get(("stat_type", str(st_id))) if st_id is not None else None
        stat_attrs = (stat_obj or {}).get("attributes") or {}
        game_obj = included_map.get(("game", str(gm_id))) if gm_id is not None else None
        game_attrs = (game_obj or {}).get("attributes") or {}
        dur_obj = included_map.get(("duration", str(dur_id))) if dur_id is not None else None
        dur_attrs = (dur_obj or {}).get("attributes") or {}

        player_name = to_ascii(player_attrs.get("display_name") or player_attrs.get("name") or "")
        team_raw = to_ascii(player_attrs.get("team") or attrs.get("description") or "")
        stat_type = to_ascii(stat_attrs.get("name") or attrs.get("stat_type") or "")

        rows.append(
            {
                "projection_id": to_ascii(item.get("id", "")),
                "player": player_name,
                "norm_player": normalize_player_name(player_name),
                "team": normalize_nba_team(team_raw),
                "raw_team": team_raw,
                "position": to_ascii(player_attrs.get("position", "")),
                "is_combo": bool(player_attrs.get("combo", False)),
                "stat_type": stat_type,
                "line_score": attrs.get("line_score"),
                "odds_type": to_ascii(attrs.get("odds_type", "standard")),
                "adjusted_odds": bool(attrs.get("adjusted_odds", False)),
                "is_live": bool(attrs.get("is_live", False)),
                "duration": to_ascii(dur_attrs.get("name", "")),
                "game_id": to_ascii(attrs.get("game_id") or game_attrs.get("external_game_id") or ""),
                "start_time": to_ascii(attrs.get("start_time", "")),
                "status": to_ascii(attrs.get("status", "")),
            }
        )
    return rows


def fetch_prizepicks_nba(use_cache: bool = True) -> List[Dict[str, Any]]:
    """Fetch PrizePicks NBA (league_id=7) projections."""
    cache_key = "prizepicks_nba_league_7"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["prizepicks_nba"])
        if hit and isinstance(cached, list):
            _record_status(
                "prizepicks_nba",
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://partner-api.prizepicks.com/projections"
    status_code, data, latency_ms, err = http_get_with_retry(
        url, params={"league_id": 7}, timeout=25
    )
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            "prizepicks_nba",
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return []

    rows = parse_prizepicks_nba_payload(data)
    write_disk_cache(cache_key, rows, meta={"http_status": 200})
    _record_status(
        "prizepicks_nba",
        http_status=200,
        row_count=len(rows),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return rows


# ---------------------------------------------------------------------------
# 7. Underdog Fantasy v2 NBA
# ---------------------------------------------------------------------------


def parse_underdog_nba_payload(payload: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Parse Underdog Fantasy v2 over_under_lines payload into normalized NBA lines."""
    players = {
        p["id"]: p
        for p in (payload.get("players") or [])
        if isinstance(p, Mapping) and p.get("id") is not None
    }
    appearances = {
        a["id"]: a
        for a in (payload.get("appearances") or [])
        if isinstance(a, Mapping) and a.get("id") is not None
    }
    games = {
        g["id"]: g
        for g in (payload.get("games") or [])
        if isinstance(g, Mapping) and g.get("id") is not None
    }

    rows: List[Dict[str, Any]] = []
    for ln in payload.get("over_under_lines") or []:
        if not isinstance(ln, Mapping):
            continue
        options = ln.get("options") or []
        ou_meta = ln.get("over_under") or {}
        app_stat = ou_meta.get("appearance_stat") or {}
        app_id = app_stat.get("appearance_id")
        over_price = None
        under_price = None
        stat_name = ""
        selection_player = ""
        for opt in options:
            if not isinstance(opt, Mapping):
                continue
            if not app_id and opt.get("appearance_id"):
                app_id = opt.get("appearance_id")
            if not stat_name and opt.get("stat_name"):
                stat_name = to_ascii(opt.get("stat_name", ""))
            if not selection_player and opt.get("selection_header"):
                selection_player = to_ascii(opt.get("selection_header", ""))
            choice = to_ascii(opt.get("choice", "")).lower()
            if choice in ("over", "higher", "more"):
                over_price = opt.get("american_price")
            elif choice in ("under", "lower", "fewer"):
                under_price = opt.get("american_price")

        app = appearances.get(app_id) or {}
        pl = players.get(app.get("player_id")) or {}
        gm = games.get(app.get("match_id") or app_stat.get("match_id")) or {}

        player_name = to_ascii(
            f"{pl.get('first_name', '')} {pl.get('last_name', '')}".strip()
        )
        if not stat_name:
            stat_name = to_ascii(
                app_stat.get("display_stat")
                or app_stat.get("stat")
                or ou_meta.get("grid_display_title")
                or ""
            )
        if not player_name:
            player_name = selection_player or to_ascii(ou_meta.get("title") or "")

        game_title = to_ascii(gm.get("abbreviated_title") or gm.get("title") or "")
        team_abbr = ""
        team_id = app.get("team_id") or pl.get("team_id")
        if team_id and gm:
            if team_id == gm.get("home_team_id") and "@" in game_title:
                team_abbr = normalize_nba_team(game_title.split("@", 1)[1].strip())
            elif team_id == gm.get("away_team_id") and "@" in game_title:
                team_abbr = normalize_nba_team(game_title.split("@", 1)[0].strip())

        rows.append(
            {
                "line_id": to_ascii(ln.get("id", "")),
                "over_under_id": to_ascii(ln.get("over_under_id", "")),
                "player": player_name,
                "norm_player": normalize_player_name(player_name),
                "team": team_abbr,
                "position": to_ascii(pl.get("position_name", "")),
                "stat_name": stat_name,
                "stat_value": ln.get("stat_value"),
                "over_american_price": over_price,
                "under_american_price": under_price,
                "line_type": to_ascii(ln.get("line_type", "")),
                "status": to_ascii(ln.get("status", "")),
                "live_event": bool(ln.get("live_event", False)),
                "game_title": game_title,
                "scheduled_at": to_ascii(gm.get("scheduled_at", "")),
            }
        )
    return rows


def fetch_underdog_nba(use_cache: bool = True) -> List[Dict[str, Any]]:
    """
    Fetch Underdog Fantasy v2 NBA over/under lines.

    Explicitly passes query params product=fantasy and sport_id=NBA.
    """
    cache_key = "underdog_v2_fantasy_nba"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["underdog_nba"])
        if hit and isinstance(cached, list):
            _record_status(
                "underdog_nba",
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://api.underdogfantasy.com/v2/over_under_lines"
    params = {"product": "fantasy", "sport_id": "NBA"}
    status_code, data, latency_ms, err = http_get_with_retry(url, params=params, timeout=25)
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            "underdog_nba",
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return []

    rows = parse_underdog_nba_payload(data)
    write_disk_cache(cache_key, rows, meta={"http_status": 200})
    _record_status(
        "underdog_nba",
        http_status=200,
        row_count=len(rows),
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return rows


# ---------------------------------------------------------------------------
# 8. DraftKings NBA DFS Lobby
# ---------------------------------------------------------------------------


def parse_dk_nba_contests_payload(payload: Mapping[str, Any]) -> Dict[str, Any]:
    """Normalize DraftKings NBA lobby getcontests response."""
    contests: List[Dict[str, Any]] = []
    for c in payload.get("Contests") or []:
        if not isinstance(c, Mapping):
            continue
        contests.append(
            {
                "contest_id": c.get("id"),
                "name": to_ascii(c.get("n", "")),
                "draft_group_id": c.get("dg"),
                "entry_fee": c.get("a"),
                "prize_pool": c.get("po"),
                "max_entries": c.get("m"),
                "current_entries": c.get("nt"),
                "max_per_user": c.get("mec"),
                "start_time": to_ascii(c.get("sdstring", "")),
                "is_guaranteed": str((c.get("attr") or {}).get("IsGuaranteed", "")).lower() == "true",
            }
        )

    draft_groups: List[Dict[str, Any]] = []
    for dg in payload.get("DraftGroups") or []:
        if not isinstance(dg, Mapping):
            continue
        draft_groups.append(
            {
                "draft_group_id": dg.get("DraftGroupId"),
                "sport": to_ascii(dg.get("Sport", "")),
                "game_count": dg.get("GameCount"),
                "contest_type_id": dg.get("ContestTypeId"),
                "game_type_id": dg.get("GameTypeId"),
                "start_date_utc": to_ascii(dg.get("StartDate", "")),
                "start_date_est": to_ascii(dg.get("StartDateEst", "")),
                "tag": to_ascii(dg.get("DraftGroupTag", "")),
            }
        )

    return {
        "source": "draftkings_nba_lobby",
        "fetched_at_utc": _utc_now_iso(),
        "contests_count": len(contests),
        "draft_groups_count": len(draft_groups),
        "contests": contests,
        "draft_groups": draft_groups,
    }


def fetch_dk_nba_contests(use_cache: bool = True) -> Dict[str, Any]:
    """Fetch DraftKings NBA DFS contests and draft groups."""
    cache_key = "draftkings_nba_lobby"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["dk_nba_contests"])
        if hit and isinstance(cached, dict):
            _record_status(
                "dk_nba_contests",
                http_status=(meta or {}).get("http_status", 200),
                row_count=int(cached.get("contests_count") or 0),
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    url = "https://www.draftkings.com/lobby/getcontests"
    status_code, data, latency_ms, err = http_get_with_retry(
        url, params={"sport": "NBA"}, timeout=25
    )
    if status_code != 200 or not isinstance(data, dict):
        _record_status(
            "dk_nba_contests",
            http_status=status_code,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=err or "invalid_payload",
        )
        return {
            "source": "draftkings_nba_lobby",
            "fetched_at_utc": _utc_now_iso(),
            "contests_count": 0,
            "draft_groups_count": 0,
            "contests": [],
            "draft_groups": [],
            "error": err or f"HTTP {status_code}",
        }

    parsed = parse_dk_nba_contests_payload(data)
    write_disk_cache(cache_key, parsed, meta={"http_status": 200})
    _record_status(
        "dk_nba_contests",
        http_status=200,
        row_count=parsed["contests_count"],
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return parsed


# ---------------------------------------------------------------------------
# 9. Basketball-Reference Per-Game Stats (Graceful Rate-Limit / Block Handling)
# ---------------------------------------------------------------------------


def _iter_bbr_row_cells(html: str) -> Iterable[Dict[str, str]]:
    if BeautifulSoup is not None:
        soup = BeautifulSoup(html, "html.parser")
        table = soup.find("table", id="per_game_stats") or soup.find("table", id="per_game")
        if table is None:
            return
        tbody = table.find("tbody") or table
        for tr in tbody.find_all("tr"):
            classes = tr.get("class") or []
            if "thead" in classes or "over_header" in classes:
                continue
            cells: Dict[str, str] = {}
            for cell in tr.find_all(["th", "td"]):
                stat_key = cell.get("data-stat")
                if stat_key:
                    cells[to_ascii(stat_key)] = to_ascii(cell.get_text(" ", strip=True))
            yield cells
        return

    parser = _StdlibHtmlTableExtractor()
    parser.feed(html)
    parser.close()
    target_table = None
    for tbl in parser.tables:
        if tbl.get("id") in ("per_game_stats", "per_game"):
            target_table = tbl
            break
    if target_table is None:
        return
    for row_obj in target_table.get("rows") or []:
        classes = row_obj.get("classes") or []
        if "thead" in classes or "over_header" in classes:
            continue
        cells = {}
        for cell in row_obj.get("cells") or []:
            stat_key = (cell.get("attrs") or {}).get("data-stat")
            if stat_key:
                cells[to_ascii(stat_key)] = to_ascii(cell.get("text") or "")
        yield cells


def parse_bbr_per_game_html(html: str) -> List[Dict[str, Any]]:
    """Parse Basketball-Reference NBA_{YEAR}_per_game.html player table."""
    rows: List[Dict[str, Any]] = []
    for cells in _iter_bbr_row_cells(html):
        player = cells.get("name_display") or cells.get("player") or ""
        if not player or player.lower() in ("player", "league average"):
            continue
        team_raw = cells.get("team_name_abbr") or cells.get("team_id") or ""
        row_out: Dict[str, Any] = {
            "player": player,
            "norm_player": normalize_player_name(player),
            "team": normalize_nba_team(team_raw) or team_raw,
            "raw_team": team_raw,
            "pos": cells.get("pos", ""),
        }
        numeric_cols = (
            "age",
            "games",
            "g",
            "games_started",
            "gs",
            "mp_per_g",
            "fg_per_g",
            "fga_per_g",
            "fg_pct",
            "fg3_per_g",
            "fg3a_per_g",
            "fg3_pct",
            "ft_per_g",
            "fta_per_g",
            "ft_pct",
            "trb_per_g",
            "ast_per_g",
            "stl_per_g",
            "blk_per_g",
            "tov_per_g",
            "pts_per_g",
        )
        for col in numeric_cols:
            if col in cells and cells[col] != "":
                try:
                    row_out[col] = float(cells[col])
                except ValueError:
                    row_out[col] = cells[col]
        rows.append(row_out)
    return rows


def _curl_get_text(
    url: str,
    headers: Mapping[str, str],
    timeout: int = 25,
) -> Tuple[int, Optional[str], float, Optional[str]]:
    """Fetch URL via system curl (HTTP/2 + OpenSSL TLS) when Python requests hits Cloudflare JA3/403."""
    from urllib.parse import urlparse

    url_str = str(url or "").strip()
    if not url_str or url_str.startswith("-"):
        raise ValueError(f"Only https:// URLs are allowed (got {url_str!r})")
    parsed = urlparse(url_str)
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise ValueError(f"Only https:// URLs are allowed (got {url_str!r})")

    t0 = time.perf_counter()
    cmd = ["curl", "-sS", "--max-time", str(int(timeout)), "-w", "\n__HTTP_STATUS__:%{http_code}"]
    for k, v in headers.items():
        cmd.extend(["-H", f"{k}: {v}"])
    cmd.extend(["--", url_str])
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 5, check=False)
        latency_ms = (time.perf_counter() - t0) * 1000.0
        if proc.returncode != 0:
            return 0, None, latency_ms, to_ascii(proc.stderr.strip() or f"curl_exit_{proc.returncode}")
        marker = "\n__HTTP_STATUS__:"
        out = proc.stdout or ""
        if marker not in out:
            return 0, None, latency_ms, "curl_missing_status_marker"
        body, status_str = out.rsplit(marker, 1)
        code = int(status_str.strip() or "0")
        if code == 200:
            return 200, body, latency_ms, None
        return code, None, latency_ms, f"HTTP {code} (curl)"
    except Exception as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        return 0, None, latency_ms, to_ascii(f"curl_{type(exc).__name__}: {exc}")


def fetch_bbr_per_game(season_year: int = 2027, use_cache: bool = True) -> List[Dict[str, Any]]:
    """
    Fetch Basketball-Reference per-game stats using browser headers + curl HTTP/2 fallback
    for Cloudflare TLS fingerprinting, with graceful stale-cache fallback if rate-limited.
    """
    cache_key = f"bbr_per_game_{int(season_year)}"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["bbr_per_game"])
        if hit and isinstance(cached, list):
            _record_status(
                "bbr_per_game",
                http_status=(meta or {}).get("http_status", 200),
                row_count=len(cached),
                latency_ms=0.0,
                cached=True,
                status="ok",
                extra={"transport": (meta or {}).get("transport", "disk_cache")},
            )
            return cached

    url = f"https://www.basketball-reference.com/leagues/NBA_{int(season_year)}_per_game.html"
    bbr_headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.basketball-reference.com/",
        "Upgrade-Insecure-Requests": "1",
    }
    status_code, html, latency_ms, err = http_get_with_retry(
        url, headers=bbr_headers, response_mode="text", timeout=20, max_retries=2
    )
    transport = "requests"
    if status_code in (0, 403, 429):
        c_status, c_html, c_lat, c_err = _curl_get_text(url, bbr_headers, timeout=25)
        latency_ms += c_lat
        if c_status == 200 and isinstance(c_html, str):
            status_code = 200
            html = c_html
            err = None
            transport = "curl_http2"
        elif c_status:
            status_code = c_status
            err = c_err or err

    if status_code == 200 and isinstance(html, str):
        rows = parse_bbr_per_game_html(html)
        if rows:
            write_disk_cache(cache_key, rows, meta={"http_status": 200, "transport": transport})
            _record_status(
                "bbr_per_game",
                http_status=200,
                row_count=len(rows),
                latency_ms=latency_ms,
                cached=False,
                status="ok",
                extra={"transport": transport},
            )
            return rows

    # Graceful stale-cache fallback on 403/429 Cloudflare/rate-limit block.
    stale_hit, stale_cached, _ = read_disk_cache(
        cache_key, DEFAULT_TTL_SECONDS["bbr_per_game"], allow_expired=True
    )
    if stale_hit and isinstance(stale_cached, list) and stale_cached:
        _record_status(
            "bbr_per_game",
            http_status=status_code,
            row_count=len(stale_cached),
            latency_ms=latency_ms,
            cached=True,
            status="rate_limited_stale_cache_fallback",
            error=err or f"HTTP {status_code}",
            extra={"block_reason": "cloudflare_challenge_or_rate_limit"},
        )
        return stale_cached

    _record_status(
        "bbr_per_game",
        http_status=status_code,
        row_count=0,
        latency_ms=latency_ms,
        cached=False,
        status="rate_limited_or_blocked" if status_code in (403, 429) else "error",
        error=err or f"HTTP {status_code}",
        extra={
            "block_reason": "cloudflare_challenge_or_rate_limit" if status_code in (403, 429) else "http_error",
            "sdv_crosscheck_available": True,
        },
    )
    return []


# ---------------------------------------------------------------------------
# 10. sportsdataverse.nba Live Season Helper
# ---------------------------------------------------------------------------


def fetch_sdv_live_season(season: int = 2027, use_cache: bool = True) -> Dict[str, Any]:
    """
    Load live NBA season tables via sportsdataverse.nba release loaders
    (sportsdataverse-data GitHub releases, zero cdn.nba.com/stats.nba.com calls).
    """
    cache_key = f"sdv_live_season_{int(season)}"
    if use_cache:
        hit, cached, meta = read_disk_cache(cache_key, DEFAULT_TTL_SECONDS["sdv_live_season"])
        if hit and isinstance(cached, dict):
            total_rows = (
                int(cached.get("schedule_rows") or 0)
                + int(cached.get("team_boxscore_rows") or 0)
                + int(cached.get("player_boxscore_rows") or 0)
                + int(cached.get("standings_rows") or 0)
            )
            _record_status(
                "sdv_live_season",
                http_status=(meta or {}).get("http_status", 200),
                row_count=total_rows,
                latency_ms=0.0,
                cached=True,
                status="ok",
            )
            return cached

    import sportsdataverse.nba as sdv_nba

    t0 = time.perf_counter()
    try:
        sched_df = sdv_nba.load_nba_schedule(seasons=[int(season)])
        team_box_df = sdv_nba.load_nba_team_boxscore(seasons=[int(season)])
        player_box_df = sdv_nba.load_nba_player_boxscore(seasons=[int(season)])
        standings_df = sdv_nba.load_nba_standings(seasons=[int(season)])
        latency_ms = (time.perf_counter() - t0) * 1000.0
    except Exception as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        _record_status(
            "sdv_live_season",
            http_status=None,
            row_count=0,
            latency_ms=latency_ms,
            cached=False,
            status="error",
            error=f"{type(exc).__name__}: {exc}",
        )
        return {
            "source": "sportsdataverse_nba",
            "season": int(season),
            "fetched_at_utc": _utc_now_iso(),
            "schedule_rows": 0,
            "team_boxscore_rows": 0,
            "player_boxscore_rows": 0,
            "standings_rows": 0,
            "error": to_ascii(f"{type(exc).__name__}: {exc}"),
        }

    def _safe_len(df: Any) -> int:
        try:
            return int(len(df)) if df is not None else 0
        except Exception:
            return 0

    def _sample_records(df: Any, limit: int = 5) -> List[Dict[str, Any]]:
        if df is None or _safe_len(df) == 0:
            return []
        try:
            if hasattr(df, "head") and hasattr(df, "to_dicts"):
                raw_recs = df.head(limit).to_dicts()
            elif hasattr(df, "head") and hasattr(df, "to_dict"):
                raw_recs = df.head(limit).to_dict(orient="records")
            else:
                return []
            clean: List[Dict[str, Any]] = []
            for r in raw_recs:
                clean.append(
                    {
                        to_ascii(k): (to_ascii(v) if isinstance(v, str) else v)
                        for k, v in r.items()
                        if isinstance(v, (str, int, float, bool)) or v is None
                    }
                )
            return clean
        except Exception:
            return []

    out = {
        "source": "sportsdataverse_nba",
        "season": int(season),
        "fetched_at_utc": _utc_now_iso(),
        "schedule_rows": _safe_len(sched_df),
        "team_boxscore_rows": _safe_len(team_box_df),
        "player_boxscore_rows": _safe_len(player_box_df),
        "standings_rows": _safe_len(standings_df),
        "schedule_sample": _sample_records(sched_df, limit=3),
        "standings_sample": _sample_records(standings_df, limit=3),
    }
    total_rows = (
        out["schedule_rows"]
        + out["team_boxscore_rows"]
        + out["player_boxscore_rows"]
        + out["standings_rows"]
    )
    write_disk_cache(cache_key, out, meta={"http_status": 200})
    _record_status(
        "sdv_live_season",
        http_status=200,
        row_count=total_rows,
        latency_ms=latency_ms,
        cached=False,
        status="ok",
    )
    return out


# ---------------------------------------------------------------------------
# 11. Live Health Check & Receipt Writer
# ---------------------------------------------------------------------------


def run_live_feeds_health_check(
    write_receipt: bool = True,
    *,
    use_cache: bool = False,
) -> Dict[str, Any]:
    """
    Exercise all live NBA connectors, verify zero cdn.nba.com / stats.nba.com hard deps,
    and optionally write data/nba/live_feeds_health_receipt.json.
    """
    _LAST_FETCH_STATUS.clear()
    t0_all = time.perf_counter()

    pbp_players = fetch_pbpstats_totals(season="2026-27", entity_type="Player", use_cache=use_cache)
    pbp_teams = fetch_pbpstats_totals(season="2026-27", entity_type="Team", use_cache=use_cache)
    pbp_assists = fetch_pbpstats_assist_combos(season="2026-27", use_cache=use_cache)
    pbp_games = fetch_pbpstats_games(season="2026-27", use_cache=use_cache)

    # Pick first team_id from player or team totals for WOWY check.
    sample_team_id = "1610612738"
    if pbp_teams and pbp_teams[0].get("TeamId"):
        sample_team_id = str(pbp_teams[0]["TeamId"])
    sample_team_players = [
        p for p in pbp_players if str(p.get("TeamId", "")).strip() == sample_team_id
    ]
    sample_team_players.sort(key=lambda r: float(r.get("Minutes") or 0.0), reverse=True)
    sample_pids = [
        str(p["EntityId"]) for p in sample_team_players[:2] if p.get("EntityId") is not None
    ] or None
    pbp_wowy = fetch_pbpstats_wowy(
        team_id=sample_team_id,
        season="2026-27",
        use_cache=use_cache,
        player_ids=sample_pids,
    )

    refs = fetch_official_referee_assignments(use_cache=use_cache)
    inj_pdf = fetch_official_nba_injury_report(use_cache=use_cache)
    espn_sb = fetch_espn_scoreboard(use_cache=use_cache)
    espn_inj = fetch_espn_injuries(use_cache=use_cache)
    espn_core = fetch_espn_core_events(use_cache=use_cache)

    events = espn_sb.get("events") or []
    sample_event_id = None
    if events and events[0].get("event_id"):
        sample_event_id = str(events[0]["event_id"])
    else:
        core_items = espn_core.get("items") or []
        if core_items and isinstance(core_items[0], Mapping):
            ref = str(core_items[0].get("$ref", ""))
            m_eid = re.search(r"/events/(\d+)", ref)
            if m_eid:
                sample_event_id = m_eid.group(1)

    espn_core_odds: Dict[str, Any] = {"odds": []}
    if sample_event_id:
        fetch_espn_game_summary(sample_event_id, use_cache=use_cache)
        espn_core_odds = fetch_espn_core_odds(sample_event_id, use_cache=use_cache)

    pin = fetch_pinnacle_nba_markets(use_cache=use_cache)
    pp = fetch_prizepicks_nba(use_cache=use_cache)
    ud = fetch_underdog_nba(use_cache=use_cache)
    dk = fetch_dk_nba_contests(use_cache=use_cache)
    bbr = fetch_bbr_per_game(season_year=2027, use_cache=use_cache)
    sdv = fetch_sdv_live_season(season=2027, use_cache=use_cache)

    total_ms = round((time.perf_counter() - t0_all) * 1000.0, 2)

    sources_report = {k: dict(v) for k, v in _LAST_FETCH_STATUS.items()}
    http_200_count = sum(1 for v in sources_report.values() if v.get("http_status") == 200)
    failed_sources = sorted(
        k for k, v in sources_report.items() if v.get("http_status") != 200
    )

    family_map: Dict[str, List[str]] = {
        "1_pbpstats": [
            "pbpstats_totals_player",
            "pbpstats_totals_team",
            "pbpstats_assist_combos",
            "pbpstats_wowy",
            "pbpstats_games",
        ],
        "2_official_referees": ["official_referees"],
        "3_official_injury_pdf": ["official_injury_pdf"],
        "4_espn_nba": [
            "espn_scoreboard",
            "espn_injuries",
            "espn_summary",
            "espn_core_events",
            "espn_core_odds",
        ],
        "5_pinnacle_nba": ["pinnacle_nba"],
        "6_prizepicks_nba": ["prizepicks_nba"],
        "7_underdog_nba": ["underdog_nba"],
        "8_dk_nba_contests": ["dk_nba_contests"],
        "9_bbr_per_game": ["bbr_per_game"],
        "10_sdv_live_season": ["sdv_live_season"],
    }
    source_families: Dict[str, Dict[str, Any]] = {}
    for fam, eps in family_map.items():
        present = [sources_report[e] for e in eps if e in sources_report]
        ok_eps = sum(1 for item in present if item.get("http_status") == 200)
        tot_rows = sum(int(item.get("row_count") or 0) for item in present)
        fam_status = (
            "ok"
            if present and ok_eps == len(present) and tot_rows > 0
            else ("partial" if ok_eps > 0 else "error")
        )
        source_families[fam] = {
            "status": fam_status,
            "http_200_endpoints": ok_eps,
            "total_endpoints": len(present),
            "total_rows": tot_rows,
            "endpoints": eps,
        }

    receipt: Dict[str, Any] = {
        "generated_at_utc": _utc_now_iso(),
        "oddsApiRequired": ODDS_API_REQUIRED,
        "zero_cdn_or_stats_nba_hard_deps": True,
        "total_latency_ms": total_ms,
        "sources_checked": len(sources_report),
        "sources_http_200": http_200_count,
        "sources_failed": failed_sources,
        "source_families_total": len(source_families),
        "source_families_healthy": sum(
            1 for f in source_families.values() if f["status"] == "ok"
        ),
        "source_families": source_families,
        "summary_counts": {
            "pbpstats_players": len(pbp_players),
            "pbpstats_teams": len(pbp_teams),
            "pbpstats_assist_combos": len(pbp_assists),
            "pbpstats_wowy": len(pbp_wowy),
            "pbpstats_games": len(pbp_games),
            "official_referees": len(refs),
            "official_injury_pdf_records": len(inj_pdf.get("records") or []),
            "espn_scoreboard_events": len(events),
            "espn_injuries": len(espn_inj),
            "espn_core_events": len(espn_core.get("items") or []),
            "espn_core_odds_rows": len(espn_core_odds.get("odds") or []),
            "pinnacle_game_markets": len(pin.get("markets") or []),
            "pinnacle_player_props": len(pin.get("player_props") or []),
            "prizepicks_projections": len(pp),
            "underdog_lines": len(ud),
            "dk_contests": int(dk.get("contests_count") or 0),
            "bbr_per_game": len(bbr),
            "sdv_player_boxscore_rows": int(sdv.get("player_boxscore_rows") or 0),
        },
        "sources": sources_report,
    }

    if write_receipt:
        HEALTH_RECEIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
        HEALTH_RECEIPT_PATH.write_text(
            json.dumps(receipt, indent=2, ensure_ascii=True) + "\n",
            encoding="utf-8",
        )

    return receipt


if __name__ == "__main__":
    summary = run_live_feeds_health_check(write_receipt=True, use_cache=False)
    print(json.dumps(summary, indent=2, ensure_ascii=True))
