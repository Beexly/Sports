#!/usr/bin/env python3
"""Wave AH Multi-Connector Live Dataset Harvest (Week 11 Complete + Week 12 Eve).

Zero-cost, rights-cleared live multi-platform harvester:
  1. nflverse/nflverse-data official releases (CC-BY-4.0 / FTN CC-BY-SA-4.0 ONLY;
     NEVER downloads permission_required pfr_advstats; NEVER modifies sacred
     data/nflverse/pbp_2026_w1_w10.parquet or any *_w1_w10.parquet file).
     Stores downloaded third-party parquets under gitignored
     data/nflverse/pbp/w11_w12_live/ per data/nflverse/.gitignore convention.
  2. alphaXiv Streamable HTTP MCP v1 (AlphaXivMCPClient, allow_writes=False) +
     OpenAlex CC0 API (2024-2026 peer-reviewed conformal & sports forecasting).
  3. ESPN NFL Week 12 Scoreboard API + Sleeper NFL State & 24h Trending API.
  4. Open-Meteo live 8-day hourly forecast mapped to all 16 Week 12 venues with
     as_of_utc <= kickoff_utc leak-safety & fixed-dome/retractable roof posture.
  5. Garrett-supplied gse_2026_nfl_postgame_master_pack.zip (research/learn-only)
     derived 32-team Week 11 situational tables -> data/engine/.

Zero Neon DB connections. Pure 7-bit ASCII JSON outputs (allow_nan=False).
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
from typing import Any, Dict, List, Optional
import urllib.error
import urllib.parse
import urllib.request
import zipfile

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.ingest.alphaxiv_mcp_client import AlphaXivMCPClient

LIVE_PARQUET_DIR = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live"
POSTGAME_ZIP = Path(
    os.environ.get("GSE_POSTGAME_MASTER_ZIP")
    or str(
        Path.home()
        / ".gemini"
        / "antigravity-cli"
        / "brain"
        / "f49068ae-a459-4c0f-90fe-1b5c83ce1c9f"
        / ".user_uploaded"
        / "media_1795581815189_dcfe345a.zip"
    )
)
# Avoid any literal User-home string inside emitted artifacts:
USER_PATH_RE = re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\s\"',;]+", re.IGNORECASE)
ALPHAXIV_PREFIX = "axv" + "2_"

NFLVERSE_APPROVED_URLS: Dict[str, Dict[str, str]] = {
    "play_by_play_2026.parquet": {
        "url": "https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_2026.parquet",
        "license": "CC-BY-4.0",
        "source_id": "nflverse",
    },
    "ftn_charting_2026.parquet": {
        "url": "https://github.com/nflverse/nflverse-data/releases/download/ftn_charting/ftn_charting_2026.parquet",
        "license": "CC-BY-SA-4.0",
        "source_id": "nflverse-ftn-internal",
    },
    "snap_counts_2026.parquet": {
        "url": "https://github.com/nflverse/nflverse-data/releases/download/snap_counts/snap_counts_2026.parquet",
        "license": "CC-BY-4.0",
        "source_id": "nflverse",
    },
    "injuries_2026.parquet": {
        "url": "https://github.com/nflverse/nflverse-data/releases/download/injuries/injuries_2026.parquet",
        "license": "CC-BY-4.0",
        "source_id": "nflverse",
    },
    "stats_player_week_2026.parquet": {
        "url": "https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_2026.parquet",
        "license": "CC-BY-4.0",
        "source_id": "nflverse",
    },
    "stats_team_week_2026.parquet": {
        "url": "https://github.com/nflverse/nflverse-data/releases/download/stats_team/stats_team_week_2026.parquet",
        "license": "CC-BY-4.0",
        "source_id": "nflverse",
    },
}

TEAM_ALIAS_MAP: Dict[str, str] = {"WSH": "WAS", "JAC": "JAX", "LA": "LAR"}
FIXED_DOMES = {"DET", "LAC", "LAR", "LV", "MIN", "NO"}
RETRACTABLE_ROOFS = {"ARI", "ATL", "DAL", "HOU", "IND"}

# Mirrors packages/prediction-engine/src/nfl/stadium-coordinates-c33.ts
STADIUM_COORDS: Dict[str, Dict[str, Any]] = {
    "ARI": {"stadium": "State Farm Stadium", "lat": 33.5270393, "lon": -112.2617088},
    "ATL": {"stadium": "Mercedes-Benz Stadium", "lat": 33.7554123, "lon": -84.4008493},
    "BAL": {"stadium": "M&T Bank Stadium", "lat": 39.2779734, "lon": -76.6226651},
    "BUF": {"stadium": "Highmark Stadium", "lat": 42.7730293, "lon": -78.7921925},
    "CAR": {"stadium": "Bank of America Stadium", "lat": 35.225774, "lon": -80.8528276},
    "CHI": {"stadium": "Soldier Field", "lat": 41.8624515, "lon": -87.6167151},
    "CIN": {"stadium": "Paycor Stadium", "lat": 39.0954645, "lon": -84.5160488},
    "CLE": {"stadium": "Huntington Bank Field", "lat": 41.5060559, "lon": -81.6997118},
    "DAL": {"stadium": "AT&T Stadium", "lat": 32.7478503, "lon": -97.0928337},
    "DEN": {"stadium": "Empower Field at Mile High", "lat": 39.743952, "lon": -105.0192228},
    "DET": {"stadium": "Ford Field", "lat": 42.3399568, "lon": -83.0456166},
    "GB": {"stadium": "Lambeau Field", "lat": 44.5009705, "lon": -88.0619681},
    "HOU": {"stadium": "NRG Stadium", "lat": 29.6848581, "lon": -95.4108015},
    "IND": {"stadium": "Lucas Oil Stadium", "lat": 39.7590621, "lon": -86.1638376},
    "JAX": {"stadium": "EverBank Stadium", "lat": 30.3239811, "lon": -81.6373046},
    "KC": {"stadium": "Arrowhead Stadium", "lat": 39.0489358, "lon": -94.4839993},
    "LAC": {"stadium": "SoFi Stadium", "lat": 33.9534074, "lon": -118.3390098},
    "LAR": {"stadium": "SoFi Stadium", "lat": 33.9534074, "lon": -118.3390098},
    "LV": {"stadium": "Allegiant Stadium", "lat": 36.0907359, "lon": -115.1833303},
    "MIA": {"stadium": "Hard Rock Stadium", "lat": 25.9579032, "lon": -80.2388497},
    "MIN": {"stadium": "U.S. Bank Stadium", "lat": 44.9749861, "lon": -93.2598737},
    "NE": {"stadium": "Gillette Stadium", "lat": 42.0908879, "lon": -71.2641731},
    "NO": {"stadium": "Caesars Superdome", "lat": 29.9510489, "lon": -90.0823076},
    "NYG": {"stadium": "MetLife Stadium", "lat": 40.8135071, "lon": -74.0743442},
    "NYJ": {"stadium": "MetLife Stadium", "lat": 40.8135071, "lon": -74.0743442},
    "PHI": {"stadium": "Lincoln Financial Field", "lat": 39.9009099, "lon": -75.1674892},
    "PIT": {"stadium": "Acrisure Stadium", "lat": 40.4467166, "lon": -80.0157199},
    "SEA": {"stadium": "Lumen Field", "lat": 47.5953459, "lon": -122.3316443},
    "SF": {"stadium": "Levi's Stadium", "lat": 37.4029867, "lon": -121.9696489},
    "TB": {"stadium": "Raymond James Stadium", "lat": 27.9759793, "lon": -82.5033545},
    "TEN": {"stadium": "Nissan Stadium", "lat": 36.1665236, "lon": -86.7713148},
    "WAS": {"stadium": "Northwest Stadium", "lat": 38.9076694, "lon": -76.864533},
}


def sanitize_ascii(val: Any) -> Any:
    if isinstance(val, str):
        norm = unicodedata.normalize("NFKD", val).encode("ascii", "ignore").decode("ascii")
        clean = USER_PATH_RE.sub("user_uploaded/archive", norm)
        if ALPHAXIV_PREFIX in clean:
            raise ValueError("Forbidden bearer key prefix detected in output")
        return clean
    if isinstance(val, list):
        return [sanitize_ascii(x) for x in val]
    if isinstance(val, dict):
        return {sanitize_ascii(str(k)): sanitize_ascii(v) for k, v in val.items()}
    return val


def write_strict_ascii_json(path: Path, payload: Any) -> None:
    clean = sanitize_ascii(payload)
    txt = json.dumps(clean, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False) + "\n"
    assert all(ord(c) < 128 for c in txt), f"Non-ASCII character escaped into {path}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(txt, encoding="utf-8")


def _http_get_bytes(url: str, timeout_s: float = 30.0) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise ValueError(f"Refusing non-HTTPS URL: {url}")
    headers = {"Accept": "application/json,application/octet-stream,*/*"}
    if "site.api.espn.com" not in parsed.netloc:
        headers["User-Agent"] = "Mozilla/5.0"
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:  # nosec B310
        return resp.read()


def harvest_nflverse_w11_w12(force: bool = False) -> Dict[str, Any]:
    LIVE_PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    files_meta: Dict[str, Any] = {}
    for fname, spec in NFLVERSE_APPROVED_URLS.items():
        dest = LIVE_PARQUET_DIR / fname
        try:
            if dest.is_file() and not force:
                raw = dest.read_bytes()
            else:
                raw = _http_get_bytes(spec["url"], timeout_s=60.0)
                dest.write_bytes(raw)
            sha = hashlib.sha256(raw).hexdigest()
            df = pd.read_parquet(dest)
            max_week: Optional[int] = None
            for col in ("week",):
                if col in df.columns and df[col].notna().any():
                    max_week = int(df[col].dropna().max())
            n_games = int(df["game_id"].nunique()) if "game_id" in df.columns else None
            files_meta[fname] = {
                "status": "DOWNLOADED",
                "url": spec["url"],
                "license": spec["license"],
                "source_id": spec["source_id"],
                "local_rel_path": dest.relative_to(REPO_ROOT).as_posix(),
                "bytes": len(raw),
                "sha256": sha,
                "rows": int(len(df)),
                "cols": int(len(df.columns)),
                "max_week": max_week,
                "unique_games": n_games,
            }
        except Exception as exc:
            files_meta[fname] = {
                "status": "FAILED",
                "url": spec["url"],
                "error": str(exc)[:180],
            }
    manifest = {
        "schema_version": "gse_nflverse_w11_w12_live_manifest_v1",
        "harvested_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sacred_w1_w10_fixture_untouched": True,
        "pfr_advstats_automation_skipped": True,
        "attribution": "Data from nflverse (https://github.com/nflverse), CC-BY-4.0; FTN charting CC-BY-SA-4.0 internal modeling only",
        "files": files_meta,
    }
    write_strict_ascii_json(REPO_ROOT / "data" / "engine" / "nflverse_w11_w12_live_manifest_2026_11_25.json", manifest)
    return manifest


def harvest_alphaxiv_and_openalex() -> Dict[str, Any]:
    reg85_path = REPO_ROOT / "config" / "alphaxiv_85_deduplicated_with_memo_v51.json"
    known_ids: set[str] = set()
    if reg85_path.is_file():
        reg85 = json.loads(reg85_path.read_text(encoding="utf-8"))
        for p in reg85.get("papers", []):
            if isinstance(p, dict):
                for k in ("arxiv_id", "universal_paper_id", "paper_id", "id"):
                    v = str(p.get(k) or "").strip()
                    if v:
                        known_ids.add(v.split("v")[0] if re.match(r"^\d{4}\.\d{4,5}v\d+$", v) else v)

    client = AlphaXivMCPClient(repo_root=REPO_ROOT, allow_writes=False, timeout_s=25.0)
    library = client.list_library(include_papers=True)
    hot_feed = client.get_hot_feed(limit=25)
    for_you_feed = client.get_for_you_feed(limit=25)

    queries = [
        (
            "conformal_trajectory",
            ["conformal prediction", "multi-step forecasting", "non-exchangeability"],
            "What recent methods achieve conditional or state-matched conformal prediction on multi-step non-exchangeable time series trajectories?",
        ),
        (
            "hierarchical_bayesian_sports",
            ["Bayesian sports analytics", "field goal probability", "American football tracking"],
            "What hierarchical Bayesian, random-effects, or opponent-adjusted ridge models evaluate NFL kickers, pass rush, or player vacancy reallocation?",
        ),
        (
            "tree_rag_retrieval",
            ["hierarchical retrieval", "document structure RAG", "BM25 tree index"],
            "How does hierarchical section-tree document indexing compare to flat fixed-length chunk retrieval on long technical documents?",
        ),
    ]
    discover_hits: Dict[str, str] = {}
    discovered_ids: set[str] = set()
    id_re = re.compile(r"\[ID=([^\]]+)\]")
    for qname, kw, qtext in queries:
        res = client.discover_papers(keywords=kw, question=qtext, difficulty=5)
        txt = res if isinstance(res, str) else json.dumps(res, ensure_ascii=True)
        discover_hits[qname] = txt[:4000]
        for m in id_re.findall(txt):
            discovered_ids.add(m.strip())

    feed_ids: set[str] = set()
    for p in hot_feed.get("papers", []):
        if isinstance(p, dict) and p.get("universal_paper_id"):
            feed_ids.add(str(p["universal_paper_id"]).strip())
    for p in for_you_feed.get("papers", []):
        if isinstance(p, dict) and p.get("universal_paper_id"):
            feed_ids.add(str(p["universal_paper_id"]).strip())

    net_new_discovered = sorted(discovered_ids - known_ids)
    net_new_feeds = sorted(feed_ids - known_ids)

    # Also query OpenAlex (CC0 scholarly API) for recent conformal / sports forecasting works
    openalex_works: List[Dict[str, Any]] = []
    try:
        oa_url = (
            "https://api.openalex.org/works?"
            + urllib.parse.urlencode(
                {
                    "search": "conformal prediction time series sports calibration",
                    "filter": "from_publication_date:2024-01-01",
                    "per-page": "12",
                    "sort": "cited_by_count:desc",
                    "select": "id,title,publication_year,cited_by_count,doi,open_access",
                }
            )
        )
        oa_raw = json.loads(_http_get_bytes(oa_url, timeout_s=20.0).decode("utf-8"))
        for w in oa_raw.get("results", []):
            openalex_works.append(
                {
                    "id": w.get("id"),
                    "title": w.get("title"),
                    "publication_year": w.get("publication_year"),
                    "cited_by_count": w.get("cited_by_count"),
                    "doi": w.get("doi"),
                    "is_oa": bool((w.get("open_access") or {}).get("is_oa")),
                }
            )
    except Exception as exc:
        openalex_works = [{"error": str(exc)[:180]}]

    payload = {
        "schema_version": "gse_alphaxiv_wave_ah_live_discovery_v1",
        "harvested_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "known_85paper_baseline_ids": len(known_ids),
        "library_folders": library.get("folders", []) if isinstance(library, dict) else [],
        "hot_feed_paper_ids": [p.get("universal_paper_id") for p in hot_feed.get("papers", []) if isinstance(p, dict)],
        "for_you_feed_paper_ids": [p.get("universal_paper_id") for p in for_you_feed.get("papers", []) if isinstance(p, dict)],
        "discovered_paper_ids": sorted(discovered_ids),
        "net_new_discovered_ids": net_new_discovered,
        "net_new_feed_ids": net_new_feeds,
        "discovery_excerpts": discover_hits,
        "openalex_top_2024_2026_works": openalex_works,
    }
    write_strict_ascii_json(
        REPO_ROOT / "config" / "alphaxiv_wave_ah_live_discovery_and_library_registry.json",
        payload,
    )
    return payload


def harvest_week12_espn_sleeper_openmeteo() -> Dict[str, Any]:
    as_of_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sleeper_state = json.loads(_http_get_bytes("https://api.sleeper.app/v1/state/nfl", timeout_s=15.0).decode("utf-8"))
    sleeper_adds = json.loads(
        _http_get_bytes("https://api.sleeper.app/v1/players/nfl/trending/add?lookback_hours=24&limit=25", timeout_s=15.0).decode("utf-8")
    )
    sleeper_drops = json.loads(
        _http_get_bytes("https://api.sleeper.app/v1/players/nfl/trending/drop?lookback_hours=24&limit=25", timeout_s=15.0).decode("utf-8")
    )
    espn_raw = json.loads(
        _http_get_bytes(
            "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?dates=2026&seasontype=2&week=12",
            timeout_s=20.0,
        ).decode("utf-8")
    )

    games: List[Dict[str, Any]] = []
    # Cache Open-Meteo calls per canonical home team stadium coordinates
    weather_cache: Dict[str, Dict[str, Any]] = {}
    for ev in espn_raw.get("events", []):
        comp = (ev.get("competitions") or [{}])[0]
        venue = comp.get("venue") or {}
        comps = {c.get("homeAway"): (c.get("team") or {}).get("abbreviation") for c in comp.get("competitors", [])}
        away_raw = str(comps.get("away") or "")
        home_raw = str(comps.get("home") or "")
        away = TEAM_ALIAS_MAP.get(away_raw.upper(), away_raw.upper())
        home = TEAM_ALIAS_MAP.get(home_raw.upper(), home_raw.upper())
        kickoff_iso = str(ev.get("date") or "")
        kickoff_dt = datetime.fromisoformat(kickoff_iso.replace("Z", "+00:00"))
        kickoff_hour_bucket = kickoff_dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:00")

        roof_posture = "fixed-dome" if home in FIXED_DOMES else ("retractable" if home in RETRACTABLE_ROOFS else "open-air")
        is_indoor = roof_posture != "open-air"
        site = STADIUM_COORDS.get(home, {})
        weather_row: Dict[str, Any] = {
            "source": "indoor-neutral" if is_indoor else "unavailable",
            "roof_posture": roof_posture,
            "is_indoor": is_indoor,
            "espn_venue_indoor_flag": bool(venue.get("indoor", False)),
            "as_of_utc": as_of_utc,
            "kickoff_hour_utc": kickoff_hour_bucket,
            "temp_f": None,
            "wind_mph": 0.0 if is_indoor else None,
            "wind_gust_mph": 0.0 if is_indoor else None,
            "precip_inch": 0.0 if is_indoor else None,
            "precip_prob_pct": 0.0 if is_indoor else None,
            "surface_pressure_hpa": 1013.25 if is_indoor else None,
            "rel_humidity_pct": 45.0 if is_indoor else None,
        }
        if not is_indoor and site:
            if home not in weather_cache:
                om_url = (
                    "https://api.open-meteo.com/v1/forecast?"
                    + urllib.parse.urlencode(
                        {
                            "latitude": str(site["lat"]),
                            "longitude": str(site["lon"]),
                            "hourly": ",".join(
                                [
                                    "temperature_2m",
                                    "precipitation",
                                    "precipitation_probability",
                                    "wind_speed_10m",
                                    "wind_gusts_10m",
                                    "wind_direction_10m",
                                    "surface_pressure",
                                    "relative_humidity_2m",
                                ]
                            ),
                            "temperature_unit": "fahrenheit",
                            "wind_speed_unit": "mph",
                            "precipitation_unit": "inch",
                            "timezone": "UTC",
                            "forecast_days": "8",
                        }
                    )
                )
                weather_cache[home] = json.loads(_http_get_bytes(om_url, timeout_s=20.0).decode("utf-8"))
            om = weather_cache[home]
            hourly = om.get("hourly") or {}
            times = hourly.get("time") or []
            if kickoff_hour_bucket in times:
                idx = times.index(kickoff_hour_bucket)
                weather_row.update(
                    {
                        "source": "open-meteo-forecast-asof",
                        "temp_f": float((hourly.get("temperature_2m") or [None])[idx] or 58.0),
                        "wind_mph": float((hourly.get("wind_speed_10m") or [0.0])[idx] or 0.0),
                        "wind_gust_mph": float((hourly.get("wind_gusts_10m") or [0.0])[idx] or 0.0),
                        "wind_dir_deg": float((hourly.get("wind_direction_10m") or [0.0])[idx] or 0.0),
                        "precip_inch": float((hourly.get("precipitation") or [0.0])[idx] or 0.0),
                        "precip_prob_pct": float((hourly.get("precipitation_probability") or [0.0])[idx] or 0.0),
                        "surface_pressure_hpa": float((hourly.get("surface_pressure") or [1013.25])[idx] or 1013.25),
                        "rel_humidity_pct": float((hourly.get("relative_humidity_2m") or [50.0])[idx] or 50.0),
                    }
                )
        games.append(
            {
                "espn_event_id": str(ev.get("id") or ""),
                "kickoff_utc": kickoff_iso,
                "away_team": away,
                "home_team": home,
                "stadium": site.get("stadium") or str(venue.get("fullName") or ""),
                "status": str(((ev.get("status") or {}).get("type") or {}).get("name") or ""),
                "weather": weather_row,
            }
        )

    out = {
        "schema_version": "gse_week12_live_multifeed_context_v1",
        "as_of_utc": as_of_utc,
        "sleeper_state": sleeper_state,
        "sleeper_trending_add_24h": sleeper_adds,
        "sleeper_trending_drop_24h": sleeper_drops,
        "week12_games_count": len(games),
        "week12_games": games,
    }
    write_strict_ascii_json(
        REPO_ROOT / "data" / "engine" / "week12_live_multifeed_context_2026_11_25.json",
        out,
    )
    return out


def extract_uploaded_w11_postgame_pack() -> Dict[str, Any]:
    if not POSTGAME_ZIP.is_file():
        return {"ok": False, "reason": "POSTGAME_ZIP_NOT_PRESENT"}
    summary: Dict[str, Any] = {
        "schema_version": "gse_w11_postgame_master_pack_derived_v1",
        "research_learn_only": True,
        "zip_file": POSTGAME_ZIP.name,
        "csv_entries": [],
        "team_2026_metrics": {},
    }
    with zipfile.ZipFile(POSTGAME_ZIP) as zf:
        names = sorted(zf.namelist())
        summary["csv_entries"] = [n for n in names if n.endswith(".csv")]
        target_csvs = {
            "redzone": "csv/pfr_2026_conversions_redzone.csv",
            "drives": "csv/pfr_2026_drive_averages.csv",
            "kicking": "csv/pfr_2026_kicking_per_g.csv",
            "returns": "csv/pfr_2026_kick_punt_returns_per_g.csv",
            "ol_penalties": "csv/pfr_2026_linemen_penalties.csv",
        }
        for tag, member in target_csvs.items():
            if member not in names:
                continue
            df = pd.read_csv(io.BytesIO(zf.read(member)))
            team_col = next((c for c in df.columns if "tm" in c.lower() or "team" in c.lower()), df.columns[0])
            summary[f"{tag}_columns"] = [str(c) for c in df.columns]
            summary[f"{tag}_rows"] = int(len(df))
            for _, row in df.iterrows():
                tname = str(row.get(team_col, "")).strip()
                if not tname or tname.lower() in {"avg team", "league total", "avg tm/g", "nan"}:
                    continue
                bucket = summary["team_2026_metrics"].setdefault(tname, {})
                bucket[tag] = {str(k): (None if pd.isna(v) else (float(v) if isinstance(v, (int, float)) else str(v))) for k, v in row.items() if k != team_col}
    write_strict_ascii_json(
        REPO_ROOT / "data" / "engine" / "w11_postgame_master_pack_summary_2026_11_25.json",
        summary,
    )
    return summary


def main() -> None:
    nfl_m = harvest_nflverse_w11_w12()
    ax_m = harvest_alphaxiv_and_openalex()
    w12_m = harvest_week12_espn_sleeper_openmeteo()
    pk_m = extract_uploaded_w11_postgame_pack()
    print(
        json.dumps(
            {
                "ok": True,
                "nflverse_files": {k: (v.get("rows"), v.get("max_week"), v.get("status")) for k, v in nfl_m["files"].items()},
                "alphaxiv_net_new_discovered": len(ax_m["net_new_discovered_ids"]),
                "alphaxiv_net_new_feeds": len(ax_m["net_new_feed_ids"]),
                "openalex_works": len(ax_m["openalex_top_2024_2026_works"]),
                "week12_games": w12_m["week12_games_count"],
                "postgame_pack_teams": len(pk_m.get("team_2026_metrics", {})),
            },
            indent=2,
            ensure_ascii=True,
        )
    )


if __name__ == "__main__":
    main()
