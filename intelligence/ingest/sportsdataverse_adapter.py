"""Multi-sport scoreboard/schedule adapter backed by sportsdataverse with ESPN JSON fallback."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any
import urllib.request

try:
    import sportsdataverse  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    sportsdataverse = None  # type: ignore[assignment]

_ESPN_SPORT_PATHS: dict[str, tuple[str, str]] = {
    "nfl": ("football", "nfl"),
    "cfb": ("football", "college-football"),
    "nba": ("basketball", "nba"),
    "wnba": ("basketball", "wnba"),
    "mlb": ("baseball", "mlb"),
    "nhl": ("hockey", "nhl"),
}


def normalize_scoreboard_events(raw_events: list[dict[str, Any]], sport: str, source: str) -> list[dict[str, Any]]:
    """Normalize heterogeneous ESPN/sportsdataverse scoreboard events into GSE schema."""
    out: list[dict[str, Any]] = []
    sp_low = sport.strip().lower()
    for ev in raw_events or []:
        comps = ev.get("competitions") or []
        comp = comps[0] if comps else ev
        competitors = comp.get("competitors") or []
        home = next((c for c in competitors if str(c.get("homeAway", "")).lower() == "home"), {})
        away = next((c for c in competitors if str(c.get("homeAway", "")).lower() == "away"), {})
        home_tm = ((home.get("team") or {}).get("abbreviation") or home.get("team_abbreviation") or ev.get("home_team") or "")
        away_tm = ((away.get("team") or {}).get("abbreviation") or away.get("team_abbreviation") or ev.get("away_team") or "")
        status_obj = comp.get("status") or ev.get("status") or {}
        if isinstance(status_obj, dict):
            status_name = str(((status_obj.get("type") or {}).get("name")) or status_obj.get("state") or "UNKNOWN")
        else:
            status_name = str(status_obj or "UNKNOWN")

        def _score(val: Any) -> int | None:
            try:
                return int(val) if val is not None and str(val).strip() != "" else None
            except (TypeError, ValueError):
                return None

        out.append({
            "sport": sp_low,
            "event_id": str(ev.get("id") or ev.get("event_id") or ""),
            "home_team": str(home_tm).upper(),
            "away_team": str(away_tm).upper(),
            "status": status_name,
            "home_score": _score(home.get("score") if home else ev.get("home_score")),
            "away_score": _score(away.get("score") if away else ev.get("away_score")),
            "kickoff_utc": str(ev.get("date") or ev.get("kickoff_utc") or ""),
            "source": source,
        })
    return out


def fetch_multisport_scoreboard(sport: str = "nfl", timeout_s: float = 12.0) -> list[dict[str, Any]]:
    """Fetch normalized scoreboard rows via sportsdataverse if available or ESPN public API."""
    sp_low = sport.strip().lower()
    if sp_low not in _ESPN_SPORT_PATHS:
        raise ValueError(f"Unsupported sport '{sport}'; expected one of {sorted(_ESPN_SPORT_PATHS)}")

    if sportsdataverse is not None:
        mod_map = {"nfl": "nfl", "cfb": "cfb", "nba": "nba", "wnba": "wnba"}
        sub_name = mod_map.get(sp_low)
        if sub_name and hasattr(sportsdataverse, sub_name):
            sub_mod = getattr(sportsdataverse, sub_name)
            for fn_name in (f"espn_{sub_name}_scoreboard", f"load_{sub_name}_scoreboard"):
                fn = getattr(sub_mod, fn_name, None)
                if callable(fn):
                    try:
                        res = fn()
                        if isinstance(res, dict) and isinstance(res.get("events"), list):
                            return normalize_scoreboard_events(res["events"], sp_low, f"sportsdataverse.{fn_name}")
                    except Exception:
                        break

    espn_sport, espn_league = _ESPN_SPORT_PATHS[sp_low]
    url = f"https://site.api.espn.com/apis/site/v2/sports/{espn_sport}/{espn_league}/scoreboard"
    req = urllib.request.Request(url, headers={"User-Agent": "GSE-SportsDataVerse-Adapter/1.0"})
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    events = payload.get("events") if isinstance(payload, dict) else []
    rows = normalize_scoreboard_events(events or [], sp_low, "espn_public_scoreboard")
    for r in rows:
        r.setdefault("fetched_at_utc", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    return rows
