"""Clean-room public sports data connectors for Galaxy Sports Edge.

Integrates free/public endpoints and local cached mirrors cleanly:
- NFL Next Gen Stats public dashboard feeds (Referer-header polite GET)
- Open-Meteo stadium weather forecast (zero API key)
- Sleeper public NFL players & trending endpoints
- FantasyFootballers public WP-REST UDK tier/consensus & player crosswalk
- ESPN public scoreboard & game summary
- Environment-gated CFBD and The-Odds-API config descriptors (never prints keys)
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import time
from typing import Any
import urllib.parse
import urllib.request


_LAST_REQUEST_TS: dict[str, float] = {}


def _polite_get_json(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: float = 12.0,
    min_interval_sec: float = 0.5,
) -> dict[str, Any] | list[Any]:
    host = urllib.parse.urlparse(url).netloc
    now = time.monotonic()
    prev = _LAST_REQUEST_TS.get(host, 0.0)
    if now - prev < min_interval_sec:
        time.sleep(min_interval_sec - (now - prev))
    req_headers = {"User-Agent": "GSE-Public-Feeds/1.0"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        _LAST_REQUEST_TS[host] = time.monotonic()
        return json.loads(resp.read().decode("utf-8"))


def normalize_ngs_statboard_rows(
    raw: dict[str, Any] | list[Any], category: str
) -> list[dict[str, Any]]:
    """Normalize Next Gen Stats statboard or leaders payloads keyed on gsisId."""
    cat = str(category).lower()
    if cat == "leaders" and isinstance(raw, dict):
        leaders_out: list[dict[str, Any]] = []
        for bucket in (
            "longestCompletions",
            "highestSeparation",
            "rushYardsOverExpected",
            "completionPctAboveExpected",
            "avgYACAboveExpected",
        ):
            for entry in raw.get(bucket) or []:
                player = entry.get("player") or {}
                gsis = str(player.get("gsisId") or "").strip()
                if not gsis:
                    continue
                leaders_out.append(
                    {
                        "bucket": bucket,
                        "gsis_id": gsis,
                        "player_name": str(entry.get("playerName") or player.get("displayName") or ""),
                        "position": str(entry.get("position") or player.get("position") or ""),
                        "value": entry.get("stat") if entry.get("stat") is not None else entry.get("value"),
                    }
                )
        return leaders_out

    stats = raw.get("stats", []) if isinstance(raw, dict) else []
    normalized: list[dict[str, Any]] = []
    for item in stats:
        player = item.get("player") or {}
        gsis = str(player.get("gsisId") or item.get("gsisId") or "").strip()
        if not gsis:
            continue
        row: dict[str, Any] = {
            "gsis_id": gsis,
            "player_name": str(item.get("playerName") or player.get("displayName") or ""),
            "position": str(item.get("position") or player.get("position") or ""),
            "team_id": str(player.get("currentTeamId") or item.get("teamId") or ""),
            "category": cat,
        }
        metric_keys = (
            "avgCushion",
            "avgSeparation",
            "avgIntendedAirYards",
            "percentShareOfIntendedAirYards",
            "catchPercentage",
            "avgYAC",
            "avgExpectedYAC",
            "avgYACAboveExpectation",
            "rushYardsOverExpected",
            "rushYardsOverExpectedPerAtt",
            "efficiency",
            "percentAttemptsGteEightDefenders",
            "avgTimeToThrow",
            "aggressiveness",
            "completionPercentageAboveExpectation",
            "expectedCompletionPercentage",
            "maxCompletedAirDistance",
        )
        for mk in metric_keys:
            if mk in item and item[mk] is not None:
                row[mk] = item[mk]
        normalized.append(row)
    return normalized


def fetch_ngs_statboard(
    category: str = "receiving",
    season: int = 2026,
    season_type: str = "REG",
    local_fallback_dir: str | Path | None = None,
    allow_network: bool = True,
) -> list[dict[str, Any]]:
    """Fetch public Next Gen Stats statboard feed with offline cache fallback."""
    cat = str(category).lower()
    if cat not in ("passing", "receiving", "rushing", "leaders"):
        raise ValueError(f"Unsupported NGS category: {category}")

    if allow_network:
        url = (
            f"https://nextgenstats.nfl.com/api/statboard/{cat}"
            f"?season={int(season)}&seasonType={urllib.parse.quote(season_type)}"
        )
        try:
            raw = _polite_get_json(
                url,
                headers={
                    "Referer": "https://nextgenstats.nfl.com/",
                    "Origin": "https://nextgenstats.nfl.com",
                    "Accept": "application/json",
                },
            )
            return normalize_ngs_statboard_rows(raw, cat)
        except Exception:
            pass

    if local_fallback_dir is not None:
        base = Path(local_fallback_dir)
        file_map = {
            "receiving": "ngs_sb_receiving.json",
            "rushing": "ngs_sb_rushing.json",
            "passing": "ngs_passing_topstat.json",
            "leaders": "ngs_leaders.json",
        }
        cand = base / file_map[cat]
        if cand.is_file():
            raw = json.loads(cand.read_text(encoding="utf-8"))
            return normalize_ngs_statboard_rows(raw, cat)
    return []


def fetch_open_meteo_stadium_weather(
    lat: float,
    lon: float,
    kickoff_iso: str,
    is_dome: bool = False,
    allow_network: bool = True,
) -> dict[str, Any]:
    """Fetch free Open-Meteo hourly stadium weather forecast (zero API key required)."""
    if is_dome:
        return {
            "source": "dome_override",
            "is_dome": True,
            "temp_f": 70.0,
            "wind_mph": 0.0,
            "precip_in": 0.0,
            "kickoff_iso": kickoff_iso,
        }
    if not allow_network:
        return {
            "source": "offline_neutral_baseline",
            "is_dome": False,
            "temp_f": 55.0,
            "wind_mph": 6.0,
            "precip_in": 0.0,
            "kickoff_iso": kickoff_iso,
        }
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat:.4f}&longitude={lon:.4f}"
        "&hourly=temperature_2m,wind_speed_10m,precipitation"
        "&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch"
    )
    try:
        data = _polite_get_json(url, timeout=10.0)
        hourly = data.get("hourly") or {} if isinstance(data, dict) else {}
        times = hourly.get("time") or []
        temps = hourly.get("temperature_2m") or []
        winds = hourly.get("wind_speed_10m") or []
        precips = hourly.get("precipitation") or []
        target_hour = kickoff_iso[:13]
        idx = 0
        for i, t in enumerate(times):
            if str(t).startswith(target_hour):
                idx = i
                break
        return {
            "source": "open-meteo",
            "is_dome": False,
            "temp_f": float(temps[idx]) if idx < len(temps) else 55.0,
            "wind_mph": float(winds[idx]) if idx < len(winds) else 6.0,
            "precip_in": float(precips[idx]) if idx < len(precips) else 0.0,
            "kickoff_iso": kickoff_iso,
        }
    except Exception:
        return {
            "source": "open-meteo-fallback",
            "is_dome": False,
            "temp_f": 55.0,
            "wind_mph": 6.0,
            "precip_in": 0.0,
            "kickoff_iso": kickoff_iso,
        }


def fetch_sleeper_trending(
    sport: str = "nfl",
    trend_type: str = "add",
    lookback_hours: int = 24,
    limit: int = 50,
    allow_network: bool = True,
) -> list[dict[str, Any]]:
    """Fetch public Sleeper trending adds/drops popularity signal."""
    if not allow_network:
        return []
    url = (
        f"https://api.sleeper.app/v1/players/{sport}/trending/{trend_type}"
        f"?lookback_hours={int(lookback_hours)}&limit={int(limit)}"
    )
    try:
        res = _polite_get_json(url, timeout=10.0)
        return res if isinstance(res, list) else []
    except Exception:
        return []


def load_ffb_udk_consensus(
    local_udk_json: str | Path | None = None,
    local_search_json: str | Path | None = None,
    allow_network: bool = False,
) -> dict[str, Any]:
    """Load public FantasyFootballers UDK projections, tier ladders, and player search dimension."""
    udk_payload: dict[str, Any] = {}
    if local_udk_json and Path(local_udk_json).is_file():
        raw = json.loads(Path(local_udk_json).read_text(encoding="utf-8"))
        inner = raw.get("json") if isinstance(raw, dict) else None
        udk_payload = json.loads(inner) if isinstance(inner, str) else (raw if isinstance(raw, dict) else {})
    elif allow_network:
        try:
            raw = _polite_get_json(
                "https://www.thefantasyfootballers.com/wp-json/ffb/v1/udk/projections",
                timeout=15.0,
            )
            inner = raw.get("json") if isinstance(raw, dict) else None
            udk_payload = json.loads(inner) if isinstance(inner, str) else (raw if isinstance(raw, dict) else {})
        except Exception:
            udk_payload = {}

    search_rows: list[dict[str, Any]] = []
    if local_search_json and Path(local_search_json).is_file():
        sr = json.loads(Path(local_search_json).read_text(encoding="utf-8"))
        if isinstance(sr, list):
            search_rows = sr
        elif isinstance(sr, dict):
            search_rows = sr.get("players") or sr.get("data") or []
    elif allow_network:
        try:
            sr = _polite_get_json(
                "https://www.thefantasyfootballers.com/wp-json/ffb/v1/player/search_data",
                timeout=15.0,
            )
            if isinstance(sr, list):
                search_rows = sr
        except Exception:
            search_rows = []

    tiers = udk_payload.get("tiers") or {}
    projections = udk_payload.get("projections") or []
    essentials = udk_payload.get("essentials") or []
    multipliers = {
        "top200_multipliers": udk_payload.get("top200_multipliers") or {},
        "2qb_multipliers": udk_payload.get("2qb_multipliers") or {},
    }
    return {
        "tiers_count": len(tiers),
        "tiers": tiers,
        "multipliers": multipliers,
        "projections_count": len(projections),
        "essentials_count": len(essentials),
        "search_players_count": len(search_rows),
        "sample_projections": projections[:50] if isinstance(projections, list) else [],
        "search_rows": search_rows[:200] if isinstance(search_rows, list) else [],
    }


def fetch_espn_public_scoreboard(week: int | None = None, allow_network: bool = True) -> dict[str, Any]:
    """Fetch public ESPN NFL scoreboard JSON."""
    if not allow_network:
        return {"events": []}
    url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
    if week is not None:
        url = f"{url}?week={int(week)}"
    try:
        res = _polite_get_json(url, timeout=10.0)
        return res if isinstance(res, dict) else {"events": []}
    except Exception:
        return {"events": []}


def get_cfbd_config() -> dict[str, Any]:
    """Return environment-gated CFBD connector status without exposing secrets."""
    configured = bool(os.environ.get("CFBD_API_KEY", "").strip())
    return {
        "provider": "collegefootballdata",
        "base_url": "https://api.collegefootballdata.com",
        "env_var": "CFBD_API_KEY",
        "configured": configured,
    }


def get_odds_api_config() -> dict[str, Any]:
    """Return environment-gated multi-book odds API connector status without exposing secrets."""
    configured = bool(os.environ.get("THE_ODDS_API_KEY", "").strip())
    return {
        "provider": "the_odds_api",
        "base_url": "https://api.the-odds-api.com/v4",
        "env_var": "THE_ODDS_API_KEY",
        "configured": configured,
    }
