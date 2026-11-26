"""
Autonomous Live NFL Context Auto-Sync (`gse-live-context-sync-job`).

Fetches free, zero-auth live context strictly outside the 02:30-06:30 CT Neon sleep window:
  1. ESPN Scoreboard API (`week`, `matchups`, `status`, `venue/indoor`, `officials`)
  2. ESPN 32-Team Injuries API (`Out`, `Doubtful`, `Questionable`, `Injured Reserve`)
  3. Open-Meteo 48h Weather Forecast for all outdoor upcoming stadiums -> `aerodynamic_drag_and_weather_suppression`
     (indoor domes short-circuit cleanly with `indoor_neutral: 1.0`, zero wasted HTTP requests)
  4. GCP Cloud Run `gse-ml-service` health check

Persists snapshot to `data/live/current_nfl_context_snapshot.json` (never invents odds/picks).
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.models.ocr_extracted_physics_and_trench_equations import (
    aerodynamic_drag_and_weather_suppression,
    referee_crew_tempo_penalty_adjustment,
)
from scripts.ops.gse_pregame_sniper_job import is_neon_sleep_window

SNAPSHOT_OUT_PATH = REPO_ROOT / "data" / "live" / "current_nfl_context_snapshot.json"

ESPN_SCOREBOARD_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
ESPN_INJURIES_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries"
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ML_SERVICE_HEALTH_URL = "https://gse-ml-service-z3nslqwvla-uc.a.run.app/health"

# Static 32-team NFL stadium coordinates & default roof classification
NFL_STADIUMS: Dict[str, Tuple[float, float, str]] = {
    "ARI": (33.5276, -112.2626, "closed"),
    "ATL": (33.7554, -84.4010, "closed"),
    "BAL": (39.2780, -76.6227, "outdoors"),
    "BUF": (42.7738, -78.7870, "outdoors"),
    "CAR": (35.2258, -80.8528, "outdoors"),
    "CHI": (41.8623, -87.6167, "outdoors"),
    "CIN": (39.0955, -84.5161, "outdoors"),
    "CLE": (41.5061, -81.6995, "outdoors"),
    "DAL": (32.7473, -97.0945, "closed"),
    "DEN": (39.7439, -105.0201, "outdoors"),
    "DET": (42.3400, -83.0456, "dome"),
    "GB": (44.5013, -88.0622, "outdoors"),
    "HOU": (29.6847, -95.4107, "closed"),
    "IND": (39.7601, -86.1639, "dome"),
    "JAX": (30.3239, -81.6373, "outdoors"),
    "KC": (39.0489, -94.4839, "outdoors"),
    "LA": (33.9535, -118.3390, "dome"),
    "LAR": (33.9535, -118.3390, "dome"),
    "LAC": (33.9535, -118.3390, "dome"),
    "LV": (36.0909, -115.1833, "dome"),
    "MIA": (25.9580, -80.2389, "outdoors"),
    "MIN": (44.9735, -93.2575, "dome"),
    "NE": (42.0909, -71.2643, "outdoors"),
    "NO": (29.9511, -90.0812, "dome"),
    "NYG": (40.8135, -74.0745, "outdoors"),
    "NYJ": (40.8135, -74.0745, "outdoors"),
    "PHI": (39.9008, -75.1675, "outdoors"),
    "PIT": (40.4468, -80.0158, "outdoors"),
    "SEA": (47.5952, -122.3316, "outdoors"),
    "SF": (37.4030, -121.9700, "outdoors"),
    "TB": (27.9759, -82.5033, "outdoors"),
    "TEN": (36.1665, -86.7713, "outdoors"),
    "WAS": (38.9076, -76.8645, "outdoors"),
    "WSH": (38.9076, -76.8645, "outdoors"),
}

TEAM_ALIAS = {"WSH": "WAS", "LAR": "LA"}
TRACKED_INJURY_STATUSES = {"Out", "Doubtful", "Questionable", "Injured Reserve"}


def _canon_abbr(raw: str) -> str:
    abbr = str(raw or "").strip().upper()
    return TEAM_ALIAS.get(abbr, abbr)


def _fetch_json(url: str, timeout: float = 10.0) -> Optional[Dict[str, Any]]:
    try:
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0 GSE-ContextSync/1.0"}, timeout=timeout)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        return None
    return None


def parse_espn_scoreboard(payload: Dict[str, Any]) -> Dict[str, Any]:
    week = (payload.get("week") or {}).get("number")
    season = (payload.get("season") or {}).get("year")
    games: List[Dict[str, Any]] = []
    status_counts = {"STATUS_SCHEDULED": 0, "STATUS_IN_PROGRESS": 0, "STATUS_FINAL": 0, "OTHER": 0}

    for ev in payload.get("events") or []:
        comps = ev.get("competitions") or []
        if not comps:
            continue
        comp = comps[0]
        competitors = comp.get("competitors") or []
        home = next((c for c in competitors if c.get("homeAway") == "home"), {})
        away = next((c for c in competitors if c.get("homeAway") == "away"), {})
        home_abbr = _canon_abbr((home.get("team") or {}).get("abbreviation", ""))
        away_abbr = _canon_abbr((away.get("team") or {}).get("abbreviation", ""))
        status_name = str(((comp.get("status") or {}).get("type") or {}).get("name") or "OTHER")
        if status_name in status_counts:
            status_counts[status_name] += 1
        else:
            status_counts["OTHER"] += 1

        venue = comp.get("venue") or {}
        indoor_flag = bool(venue.get("indoor"))
        default_coords = NFL_STADIUMS.get(home_abbr) or NFL_STADIUMS.get(
            str((home.get("team") or {}).get("abbreviation", "")).upper(), (39.0, -94.0, "outdoors")
        )
        roof = "dome" if indoor_flag else default_coords[2]

        officials = comp.get("officials") or []
        lead_ref = next(
            (str(o.get("fullName") or o.get("displayName") or "").strip() for o in officials if o.get("fullName") or o.get("displayName")),
            None,
        )
        ref_adj = referee_crew_tempo_penalty_adjustment(crew_name=lead_ref, crew_penalties_per_game=None)

        games.append(
            {
                "event_id": str(ev.get("id") or ""),
                "matchup": f"{away_abbr}@{home_abbr}",
                "home_team": home_abbr,
                "away_team": away_abbr,
                "kickoff_utc": ev.get("date"),
                "status": status_name,
                "home_score": int(home["score"]) if str(home.get("score") or "").isdigit() else None,
                "away_score": int(away["score"]) if str(away.get("score") or "").isdigit() else None,
                "venue": venue.get("fullName"),
                "indoor": indoor_flag,
                "roof": roof,
                "lat": default_coords[0],
                "lon": default_coords[1],
                "referee": ref_adj,
            }
        )

    return {
        "season": season,
        "week": week,
        "game_count": len(games),
        "status_counts": status_counts,
        "games": games,
    }


def parse_espn_injuries(payload: Dict[str, Any]) -> Dict[str, Any]:
    teams_out: Dict[str, List[Dict[str, Any]]] = {}
    counts_by_status: Dict[str, int] = {s: 0 for s in sorted(TRACKED_INJURY_STATUSES)}

    for tm_entry in payload.get("injuries") or []:
        display = str(tm_entry.get("displayName") or "").strip()
        raw_items = tm_entry.get("injuries") or []
        abbr = ""
        parsed_rows: List[Dict[str, Any]] = []
        for inj in raw_items:
            status = str(inj.get("status") or "").strip()
            if status not in TRACKED_INJURY_STATUSES:
                continue
            athlete = inj.get("athlete") or {}
            tm_info = athlete.get("team") or {}
            if not abbr and tm_info.get("abbreviation"):
                abbr = _canon_abbr(tm_info["abbreviation"])
            counts_by_status[status] = counts_by_status.get(status, 0) + 1
            parsed_rows.append(
                {
                    "player": str(athlete.get("displayName") or "").strip(),
                    "position": str((athlete.get("position") or {}).get("abbreviation") or "").strip(),
                    "status": status,
                    "short_comment": str(inj.get("shortComment") or "")[:180],
                }
            )
        team_key = abbr or display
        if team_key and parsed_rows:
            teams_out[team_key] = parsed_rows

    return {
        "teams_tracked": len(teams_out),
        "total_tracked_players": sum(len(v) for v in teams_out.values()),
        "counts_by_status": counts_by_status,
        "by_team": teams_out,
    }


def enrich_games_with_open_meteo(
    games: List[Dict[str, Any]],
    weather_fetcher: Optional[Any] = None,
) -> List[Dict[str, Any]]:
    fetcher = weather_fetcher or _fetch_json
    enriched: List[Dict[str, Any]] = []
    for game in games:
        g_copy = dict(game)
        roof = str(g_copy.get("roof") or "outdoors").lower()
        if roof in ("dome", "closed"):
            g_copy["weather"] = aerodynamic_drag_and_weather_suppression(temp_f=70.0, wind_mph=0.0, roof=roof)
            g_copy["weather_source"] = "indoor_short_circuit"
            enriched.append(g_copy)
            continue

        lat = float(g_copy.get("lat") or 39.0)
        lon = float(g_copy.get("lon") or -94.0)
        url = (
            f"{OPEN_METEO_FORECAST_URL}?latitude={lat:.4f}&longitude={lon:.4f}"
            "&hourly=temperature_2m,wind_speed_10m,precipitation&temperature_unit=fahrenheit"
            "&wind_speed_unit=mph&timezone=UTC&forecast_days=3"
        )
        wx_json = fetcher(url)
        temp_f = 60.0
        wind_mph = 5.0
        precip_in = 0.0
        source = "fallback_neutral"
        if wx_json and isinstance(wx_json.get("hourly"), dict):
            hourly = wx_json["hourly"]
            times = hourly.get("time") or []
            temps = hourly.get("temperature_2m") or []
            winds = hourly.get("wind_speed_10m") or []
            precips = hourly.get("precipitation") or []
            pick_idx = 0
            kickoff = str(g_copy.get("kickoff_utc") or "")
            if kickoff and times:
                prefix = quote(kickoff[:13], safe="-:T")
                for i, t_str in enumerate(times):
                    if str(t_str).startswith(prefix):
                        pick_idx = i
                        break
            if pick_idx < len(temps) and temps[pick_idx] is not None:
                temp_f = float(temps[pick_idx])
            if pick_idx < len(winds) and winds[pick_idx] is not None:
                wind_mph = float(winds[pick_idx])
            if pick_idx < len(precips) and precips[pick_idx] is not None:
                precip_in = float(precips[pick_idx]) / 25.4
            source = "open_meteo_live"

        wx_physics = aerodynamic_drag_and_weather_suppression(
            temp_f=temp_f, wind_mph=wind_mph, roof=roof, precip_inch=precip_in
        )
        wx_physics["temp_f"] = round(temp_f, 1)
        wx_physics["wind_mph"] = round(wind_mph, 1)
        wx_physics["precip_in"] = round(precip_in, 3)
        g_copy["weather"] = wx_physics
        g_copy["weather_source"] = source
        enriched.append(g_copy)
    return enriched


def build_live_context_snapshot(
    write_output: bool = True,
    output_path: Path = SNAPSHOT_OUT_PATH,
    upload_cloud: bool = False,
) -> Dict[str, Any]:
    sb_raw = _fetch_json(ESPN_SCOREBOARD_URL) or {}
    inj_raw = _fetch_json(ESPN_INJURIES_URL) or {}
    ml_health = _fetch_json(ML_SERVICE_HEALTH_URL, timeout=6.0) or {"status": "unreachable"}

    scoreboard = parse_espn_scoreboard(sb_raw)
    scoreboard["games"] = enrich_games_with_open_meteo(scoreboard["games"])
    injuries = parse_espn_injuries(inj_raw)

    try:
        from intelligence.kernels.breaking_news_and_locker_room_turbulence import (
            scan_active_slate_breaking_news,
        )

        wx_by_matchup = {
            str(g.get("matchup") or ""): dict(g.get("weather") or {})
            for g in scoreboard.get("games") or []
            if g.get("matchup")
        }
        turbulence_scan = scan_active_slate_breaking_news(
            write_disk=write_output,
            upload_cloud=bool(upload_cloud),
            scoreboard_payload=sb_raw,
            injuries_payload=inj_raw,
            weather_by_matchup=wx_by_matchup,
        )
    except Exception as exc:
        turbulence_scan = {
            "signal_catalog_count": 37,
            "teams_with_signals": [],
            "critical_teams": [],
            "elevated_teams": [],
            "positive_boost_teams": [],
            "error": str(exc),
        }

    snapshot: Dict[str, Any] = {
        "schema": "gse.live_context_snapshot.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "ml_sidecar": {
            "url": ML_SERVICE_HEALTH_URL,
            "status": ml_health.get("status", "unknown"),
            "consensus_eligible": ml_health.get("consensus_eligible", []),
        },
        "scoreboard": scoreboard,
        "injuries": injuries,
        "breaking_news_turbulence": {
            "signal_catalog_count": turbulence_scan.get("signal_catalog_count", 37),
            "teams_with_signals": turbulence_scan.get("teams_with_signals", []),
            "critical_teams": turbulence_scan.get("critical_teams", []),
            "elevated_teams": turbulence_scan.get("elevated_teams", []),
            "positive_boost_teams": turbulence_scan.get("positive_boost_teams", []),
        },
    }
    if write_output:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        try:
            from scripts.ops.gse_cloud_artifact_bus import (
                is_cloud_bus_auto_enabled,
                publish_artifact_to_cloud,
            )

            if upload_cloud or is_cloud_bus_auto_enabled():
                snapshot["cloud_bus"] = publish_artifact_to_cloud(
                    output_path, "current_nfl_context_snapshot.json"
                )
        except Exception as exc:
            snapshot["cloud_bus"] = {"ok": False, "error": str(exc)}
    return snapshot


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Autonomous Live NFL Context Auto-Sync")
    parser.add_argument("--upload-cloud", action="store_true", help="Publish snapshot to GCS/R2 artifact bus")
    args = parser.parse_args()

    if is_neon_sleep_window():
        print(json.dumps({"ok": True, "skipped": True, "reason": "neon_sleep_window_0230_0630_ct"}))
        return 0
    snap = build_live_context_snapshot(write_output=True, upload_cloud=args.upload_cloud)
    sb = snap["scoreboard"]
    inj = snap["injuries"]
    print(
        json.dumps(
            {
                "ok": True,
                "job": "gse-live-context-sync-job",
                "week": sb.get("week"),
                "games": sb.get("game_count"),
                "status_counts": sb.get("status_counts"),
                "injury_teams": inj.get("teams_tracked"),
                "injury_players": inj.get("total_tracked_players"),
                "ml_sidecar_status": snap["ml_sidecar"]["status"],
                "cloud_bus": snap.get("cloud_bus"),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
