"""GSE 10x Plain-English Dynamic Game Intelligence Blueprint Generator (HTML + JSON + Retina PNG)."""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import html
import io
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import nflreadpy as nrp
import numpy as np
import polars as pl

WT = Path(__file__).resolve().parents[2]
ARCHIVE2_ZIP = (
    Path(os.environ["GSE_ARCHIVE2_ZIP"])
    if os.environ.get("GSE_ARCHIVE2_ZIP")
    else Path.home() / "Downloads" / "archive (2).zip"
)
ML_SERVICE = Path(os.environ.get("GSE_ML_SERVICE_DIR", str(WT.parent / "gse-ml-service")))
if ML_SERVICE.is_dir() and str(ML_SERVICE) not in sys.path:
    sys.path.insert(0, str(ML_SERVICE))


@dataclass(frozen=True)
class _FallbackStadiumSpec:
    team: str
    stadium: str
    lat: float
    lon: float
    roof: str

    @property
    def is_dome(self) -> bool:
        return self.roof == "dome"


def _build_fallback_stadiums() -> dict[str, _FallbackStadiumSpec]:
    rows: tuple[tuple[str, str, float, float, str], ...] = (
        ("ARI", "State Farm Stadium", 33.5276, -112.2626, "retractable"),
        ("ATL", "Mercedes-Benz Stadium", 33.7554, -84.4008, "retractable"),
        ("BAL", "M&T Bank Stadium", 39.2780, -76.6227, "outdoors"),
        ("BUF", "Highmark Stadium", 42.7738, -78.7870, "outdoors"),
        ("CAR", "Bank of America Stadium", 35.2258, -80.8528, "outdoors"),
        ("CHI", "Soldier Field", 41.8623, -87.6167, "outdoors"),
        ("CIN", "Paycor Stadium", 39.0954, -84.5160, "outdoors"),
        ("CLE", "Huntington Bank Field", 41.5061, -81.6995, "outdoors"),
        ("DAL", "AT&T Stadium", 32.7473, -97.0945, "retractable"),
        ("DEN", "Empower Field", 39.7439, -105.0200, "outdoors"),
        ("DET", "Ford Field", 42.3400, -83.0456, "dome"),
        ("GB", "Lambeau Field", 44.5013, -88.0622, "outdoors"),
        ("HOU", "NRG Stadium", 29.6847, -95.4107, "retractable"),
        ("IND", "Lucas Oil Stadium", 39.7601, -86.1639, "retractable"),
        ("JAX", "EverBank Stadium", 30.3239, -81.6373, "outdoors"),
        ("KC", "Arrowhead Stadium", 39.0489, -94.4839, "outdoors"),
        ("LA", "SoFi Stadium", 33.9535, -118.3392, "dome"),
        ("LAR", "SoFi Stadium", 33.9535, -118.3392, "dome"),
        ("LAC", "SoFi Stadium", 33.9535, -118.3392, "dome"),
        ("LV", "Allegiant Stadium", 36.0909, -115.1833, "dome"),
        ("MIA", "Hard Rock Stadium", 25.9580, -80.2389, "outdoors"),
        ("MIN", "U.S. Bank Stadium", 44.9736, -93.2575, "dome"),
        ("NE", "Gillette Stadium", 42.0909, -71.2643, "outdoors"),
        ("NO", "Caesars Superdome", 29.9511, -90.0812, "dome"),
        ("NYG", "MetLife Stadium", 40.8135, -74.0745, "outdoors"),
        ("NYJ", "MetLife Stadium", 40.8135, -74.0745, "outdoors"),
        ("PHI", "Lincoln Financial Field", 39.9008, -75.1675, "outdoors"),
        ("PIT", "Acrisure Stadium", 40.4468, -80.0158, "outdoors"),
        ("SEA", "Lumen Field", 47.5952, -122.3316, "outdoors"),
        ("SF", "Levi's Stadium", 37.4033, -121.9694, "outdoors"),
        ("TB", "Raymond James Stadium", 27.9759, -82.5033, "outdoors"),
        ("TEN", "Nissan Stadium", 36.1665, -86.7713, "outdoors"),
        ("WAS", "Northwest Stadium", 38.9077, -76.8645, "outdoors"),
    )
    return {t: _FallbackStadiumSpec(t, s, lat, lon, roof) for t, s, lat, lon, roof in rows}


try:
    from app.weather.open_meteo_stadium_ensemble import NFL_STADIUMS
except ImportError:
    NFL_STADIUMS = _build_fallback_stadiums()

CLINICAL_BAN_RE = re.compile(
    r"\b(?:concussion|subconcussive|head impact|tbi|traumatic brain|cte|fda 21 cfr|866\.5830|sepsis|hospital|clinical)\b",
    re.IGNORECASE,
)

# Team branding (primary hex, accent hex, full display name, short city/nickname)
TEAM_META: dict[str, tuple[str, str, str]] = {
    "ARI": ("#97233F", "#FFB612", "Arizona Cardinals"),
    "ATL": ("#A71930", "#1C2128", "Atlanta Falcons"),
    "BAL": ("#241773", "#9E7C0C", "Baltimore Ravens"),
    "BUF": ("#00338D", "#C60C30", "Buffalo Bills"),
    "CAR": ("#0085CA", "#101820", "Carolina Panthers"),
    "CHI": ("#0B162A", "#C83803", "Chicago Bears"),
    "CIN": ("#FB4F14", "#1C1C1C", "Cincinnati Bengals"),
    "CLE": ("#311D00", "#FF3C00", "Cleveland Browns"),
    "DAL": ("#041E42", "#869397", "Dallas Cowboys"),
    "DEN": ("#FB4F14", "#002244", "Denver Broncos"),
    "DET": ("#0076B6", "#6D747A", "Detroit Lions"),
    "GB": ("#203731", "#FFB612", "Green Bay Packers"),
    "HOU": ("#03202F", "#A71930", "Houston Texans"),
    "IND": ("#002C5F", "#8A929A", "Indianapolis Colts"),
    "JAX": ("#006778", "#D7A22A", "Jacksonville Jaguars"),
    "KC": ("#E31837", "#FFB81C", "Kansas City Chiefs"),
    "LA": ("#003594", "#FFA300", "Los Angeles Rams"),
    "LAC": ("#0080C6", "#FFC20E", "Los Angeles Chargers"),
    "LV": ("#1C2026", "#787D84", "Las Vegas Raiders"),
    "MIA": ("#008E97", "#FC4C02", "Miami Dolphins"),
    "MIN": ("#4F2683", "#D69E14", "Minnesota Vikings"),
    "NE": ("#002244", "#C60C30", "New England Patriots"),
    "NO": ("#9F8958", "#1C1C1C", "New Orleans Saints"),
    "NYG": ("#0B2265", "#A71930", "New York Giants"),
    "NYJ": ("#125740", "#1C1C1C", "New York Jets"),
    "PHI": ("#004C54", "#6D7678", "Philadelphia Eagles"),
    "PIT": ("#1C2026", "#D9A404", "Pittsburgh Steelers"),
    "SEA": ("#002244", "#4D9A2A", "Seattle Seahawks"),
    "SF": ("#AA0000", "#B3995D", "San Francisco 49ers"),
    "TB": ("#D50A0A", "#34302B", "Tampa Bay Buccaneers"),
    "TEN": ("#0C2340", "#4B92DB", "Tennessee Titans"),
    "WAS": ("#5A1414", "#D89E16", "Washington Commanders"),
}

# Approximate stadium field compass orientation (degrees clockwise from North along endzone-to-endzone axis)
STADIUM_AXIS_DEG: dict[str, tuple[int, str]] = {
    "ARI": (0, "N-S FIELD"),
    "ATL": (90, "W-E FIELD"),
    "BAL": (105, "WNW-ESE FIELD"),
    "BUF": (122, "NW-SE FIELD"),
    "CAR": (120, "NW-SE FIELD"),
    "CHI": (0, "N-S FIELD"),
    "CIN": (132, "NW-SE FIELD"),
    "CLE": (70, "WSW-ENE FIELD"),
    "DAL": (82, "W-E FIELD"),
    "DEN": (0, "N-S FIELD"),
    "DET": (52, "SW-NE FIELD"),
    "GB": (0, "N-S FIELD"),
    "HOU": (0, "N-S FIELD"),
    "IND": (0, "N-S FIELD"),
    "JAX": (0, "N-S FIELD"),
    "KC": (125, "NW-SE FIELD"),
    "LA": (0, "N-S FIELD"),
    "LAC": (0, "N-S FIELD"),
    "LV": (0, "N-S FIELD"),
    "MIA": (92, "W-E FIELD"),
    "MIN": (85, "W-E FIELD"),
    "NE": (165, "NNW-SSE FIELD"),
    "NO": (35, "SW-NE FIELD"),
    "NYG": (140, "NW-SE FIELD"),
    "NYJ": (140, "NW-SE FIELD"),
    "PHI": (0, "N-S FIELD"),
    "PIT": (145, "NW-SE FIELD"),
    "SEA": (0, "N-S FIELD"),
    "SF": (140, "NW-SE FIELD"),
    "TB": (0, "N-S FIELD"),
    "TEN": (145, "NW-SE FIELD"),
    "WAS": (125, "NW-SE FIELD"),
}

TRENCH_LANES: tuple[tuple[str, str, str], ...] = (
    ("left_end", "L Edge", "LT"),
    ("left_tackle", "L Tackle", "LT"),
    ("left_guard", "L Guard", "LG"),
    ("middle", "Middle", "C"),
    ("right_guard", "R Guard", "RG"),
    ("right_tackle", "R Tackle", "RT"),
    ("right_end", "R Edge", "RT"),
)


def clean_ascii(txt: str) -> str:
    s = (
        (txt or "")
        .replace("\u2014", " - ")
        .replace("\u2013", "-")
        .replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    s = re.sub(r"\bconcussion\b", "head/protocol", s, flags=re.IGNORECASE)
    s = CLINICAL_BAN_RE.sub("protocol", s)
    return "".join(c if 32 <= ord(c) <= 126 else " " for c in s).strip()


def norm_team(abbr: str) -> str:
    a = str(abbr or "").strip().upper()
    return {"LAR": "LA", "STL": "LA", "SD": "LAC", "OAK": "LV", "WSH": "WAS", "JAC": "JAX"}.get(a, a)


_SUFFIX_RE = re.compile(r"\b(?:jr|sr|ii|iii|iv|v)\b\.?$", re.IGNORECASE)
_BLOCKED_INJ_STATUSES: set[str] = {
    "OUT", "O", "INJURED RESERVE", "IR", "DOUBTFUL", "D", "SUSPENDED", "SUSP", "PUP", "NFI", "INACTIVE", "RESERVE",
}


def _norm_player_key(name: str) -> str:
    s = clean_ascii(str(name or "")).lower()
    s = re.sub(r"['.\-,]", " ", s)
    s = " ".join(s.split())
    s = _SUFFIX_RE.sub("", s).strip()
    return s


def _espn_team_slug(abbr: str) -> str:
    a = norm_team(abbr)
    return {"LA": "lar", "WAS": "wsh", "JAX": "jax"}.get(a, a.lower())


def _fetch_json_url(url: str, timeout: int = 12) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (GSE-Stage0/2.0)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_live_espn_stage0_truth(target_week: int = 13, *, ttl_seconds: int = 10800) -> dict[str, Any]:
    """Fetch and cache live ESPN rosters, depth charts, and game-summary injuries for Stage 0 accuracy."""
    cache_path = WT / "data" / "live" / f"week{target_week}_espn_stage0_live_cache.json"
    if cache_path.is_file():
        try:
            age = time.time() - cache_path.stat().st_mtime
            if age < ttl_seconds:
                cached = json.loads(cache_path.read_text(encoding="utf-8"))
                if isinstance(cached, dict) and len(cached.get("teams") or {}) >= 28:
                    return cached
        except Exception:
            pass

    teams_out: dict[str, dict[str, Any]] = {}
    summary_by_team: dict[str, list[dict[str, str]]] = defaultdict(list)

    try:
        sb = _fetch_json_url(
            f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?week={target_week}&seasontype=2&dates=2026"
        )
        event_ids = [str(ev.get("id") or "") for ev in (sb.get("events") or []) if ev.get("id")]
    except Exception:
        event_ids = []

    def _fetch_team_bundle(ab: str) -> tuple[str, dict[str, Any]]:
        slug = _espn_team_slug(ab)
        roster_map: dict[str, dict[str, str]] = {}
        dc_qb: list[str] = []
        dc_wr: list[str] = []
        try:
            ros = _fetch_json_url(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{slug}/roster")
            for grp in (ros.get("athletes") or []):
                for a in (grp.get("items") or []):
                    nm = clean_ascii(str(a.get("fullName") or a.get("displayName") or ""))
                    if not nm:
                        continue
                    pos = clean_ascii(str((a.get("position") or {}).get("abbreviation") or "")).upper()
                    st = clean_ascii(str((a.get("status") or {}).get("name") or "Active"))
                    injs = a.get("injuries") or []
                    inj_st = clean_ascii(str(injs[0].get("status") or "")) if injs else ""
                    inj_dt = clean_ascii(str(injs[0].get("date") or "")) if injs else ""
                    key = _norm_player_key(nm)
                    if key:
                        roster_map[key] = {
                            "name": nm,
                            "pos": pos,
                            "status": st,
                            "inj_status": inj_st,
                            "inj_date": inj_dt,
                        }
        except Exception:
            pass
        try:
            dc_raw = _fetch_json_url(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{slug}/depthcharts")
            for item in (dc_raw.get("depthchart") or []):
                positions = item.get("positions") or {}
                if not dc_qb and positions.get("qb"):
                    dc_qb = [
                        clean_ascii(str(x.get("displayName") or ""))
                        for x in (positions["qb"].get("athletes") or [])
                        if x.get("displayName")
                    ]
                for wk_k in ("wr1", "wr2", "wr3", "wr", "te"):
                    if positions.get(wk_k):
                        for x in (positions[wk_k].get("athletes") or [])[:2]:
                            wn = clean_ascii(str(x.get("displayName") or ""))
                            if wn and wn not in dc_wr:
                                dc_wr.append(wn)
        except Exception:
            pass
        return ab, {"roster": roster_map, "dc_qb": dc_qb, "dc_wr": dc_wr}

    def _fetch_event_summary(ev_id: str) -> list[tuple[str, list[dict[str, str]]]]:
        out_list: list[tuple[str, list[dict[str, str]]]] = []
        try:
            summ = _fetch_json_url(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={ev_id}")
            for tb in (summ.get("injuries") or []):
                tm = norm_team(str((tb.get("team") or {}).get("abbreviation") or ""))
                rows_tm: list[dict[str, str]] = []
                for item in (tb.get("injuries") or []):
                    ath = item.get("athlete") or {}
                    nm = clean_ascii(str(ath.get("displayName") or ath.get("fullName") or ""))
                    pos = clean_ascii(str((ath.get("position") or {}).get("abbreviation") or "")).upper()
                    st = clean_ascii(str(item.get("status") or ""))
                    dt = clean_ascii(str(item.get("date") or ""))
                    if nm and st:
                        rows_tm.append({"name": nm, "pos": pos, "status": st, "date": dt})
                if tm:
                    out_list.append((tm, rows_tm))
        except Exception:
            pass
        return out_list

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for ab, bundle in ex.map(_fetch_team_bundle, sorted(TEAM_META)):
            teams_out[ab] = bundle
        for ev_res in ex.map(_fetch_event_summary, event_ids):
            for tm, rows_tm in ev_res:
                summary_by_team[tm].extend(rows_tm)

    for tm, bundle in teams_out.items():
        bundle["summary_injuries"] = summary_by_team.get(tm, [])

    payload = {
        "schema": "gse_espn_stage0_live_cache_v1",
        "week": target_week,
        "fetched_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "teams": teams_out,
    }
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="ascii")
    except Exception:
        pass
    return payload


def archive2_team(abbr: str) -> str:
    a = str(abbr or "").strip().upper()
    if a == "LA":
        return "LAR"
    return a


def fnum(v: Any, default: float = 0.0) -> float:
    try:
        x = float(v)
        return x if math.isfinite(x) else default
    except (TypeError, ValueError):
        return default


def ordinal(n: int) -> str:
    if 10 <= (n % 100) <= 20:
        sfx = "th"
    else:
        sfx = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{sfx}"


def rank_color(rank: int) -> tuple[str, str]:
    """Return (bg_hex, fg_hex) for 1..32 rank pills."""
    if rank <= 10:
        return ("#1F7A5C", "#FFFFFF")
    if rank <= 22:
        return ("#D99B26", "#141820")
    return ("#C93B2B", "#FFFFFF")


def lane_hex(rank: int) -> str:
    if rank <= 8:
        return "#1F7A5C"
    if rank <= 15:
        return "#4B9475"
    if rank <= 21:
        return "#D99B26"
    if rank <= 27:
        return "#D96B27"
    return "#C93B2B"


def map_run_lane(loc: Any, gap: Any) -> str | None:
    l_str = str(loc or "").lower()
    g_str = str(gap or "").lower()
    if l_str == "middle":
        return "middle"
    if l_str == "left":
        if g_str == "guard":
            return "left_guard"
        if g_str == "tackle":
            return "left_tackle"
        return "left_end"
    if l_str == "right":
        if g_str == "guard":
            return "right_guard"
        if g_str == "tackle":
            return "right_tackle"
        return "right_end"
    return None


def assign_ranks(values_by_team: dict[str, float], higher_is_better: bool = True) -> dict[str, int]:
    ordered = sorted(values_by_team.items(), key=lambda kv: kv[1], reverse=higher_is_better)
    return {t: idx + 1 for idx, (t, _) in enumerate(ordered)}


def assign_grades(values_by_team: dict[str, float], higher_is_better: bool = True, lo: int = 38, hi: int = 96) -> dict[str, int]:
    ranks = assign_ranks(values_by_team, higher_is_better=higher_is_better)
    n = max(1, len(ranks) - 1)
    return {
        t: int(round(lo + ((len(ranks) - r) / n) * (hi - lo)))
        for t, r in ranks.items()
    }


def load_archive2_tables() -> dict[str, Any]:
    out: dict[str, Any] = {
        "clock": {},
        "paid": {},
        "loud_by_team": {},
        "loud_roofs": {},
        "weather_wind": [],
        "weather_sky": [],
    }
    if not ARCHIVE2_ZIP.is_file():
        return out
    with zipfile.ZipFile(ARCHIVE2_ZIP) as zf:
        def rd(fn: str) -> list[dict[str, str]]:
            return list(csv.DictReader(io.StringIO(zf.read(fn).decode("utf-8", errors="ignore"))))

        for r in rd("clock-teams.csv"):
            t = norm_team(r.get("t.abbr", ""))
            out["clock"][t] = {
                "coach": clean_ascii(r.get("coach", "")),
                "iq": int(round(fnum(r.get("iq"), 50))),
                "rank": int(round(fnum(r.get("rank"), 16))),
                "drill_poe": round(fnum(r.get("drill.poe"), 0.0), 1),
            }
        for r in rd("paid-teams.csv"):
            t = norm_team(r.get("t.abbr", ""))
            out["paid"][t] = {
                "on_field_pct": round(fnum(r.get("onFieldPct"), 0.8) * 100.0, 0),
                "ir_cap_m": round(fnum(r.get("ir"), 0.0), 1),
            }
        for r in rd("loud-venues.csv"):
            t = norm_team(r.get("team.abbr", ""))
            n_g = int(fnum(r.get("n"), 0))
            if t and (t not in out["loud_by_team"] or n_g > out["loud_by_team"][t]["n"]):
                out["loud_by_team"][t] = {
                    "stadium": clean_ascii(r.get("stadium", "")),
                    "n": n_g,
                    "noise": round(fnum(r.get("noise"), 0.06), 2),
                    "z": round(fnum(r.get("z"), 0.0), 2),
                    "fs_eff": round(fnum(r.get("fsEff"), 0.0), 2),
                }
        out["weather_wind"] = rd("weather-wind.csv")
        out["weather_sky"] = rd("weather-sky.csv")
    return out


def fetch_hourly_weather(home_team: str, gameday: str, gametime_et: str, roof: str) -> dict[str, Any]:
    spec = NFL_STADIUMS.get(home_team) or NFL_STADIUMS.get(archive2_team(home_team))
    is_dome = str(roof or "").lower() == "dome" or (spec is not None and spec.is_dome)
    try:
        kick_hr = int(str(gametime_et).split(":")[0])
    except (ValueError, IndexError):
        kick_hr = 13

    if is_dome:
        return {
            "is_dome": True,
            "roof_label": "DOME (CLIMATE CONTROLLED)",
            "hours": [],
            "wind_avg_mph": 0.0,
            "wind_dir_deg": 0,
            "precip_max_pct": 0,
            "temp_avg_f": 70.0,
            "sunset_local": None,
            "status": "DOME_ZERO_WEATHER",
        }
    if spec is None:
        return {
            "is_dome": False,
            "roof_label": "OUTDOORS",
            "hours": [],
            "wind_avg_mph": 0.0,
            "wind_dir_deg": 0,
            "precip_max_pct": 0,
            "temp_avg_f": 55.0,
            "sunset_local": None,
            "status": "NO_COORDS",
        }

    # Approximate kickoff hour in stadium local solar timezone relative to ET
    lon_offset = round((spec.lon - (-75.0)) / 15.0)
    local_start_hr = max(10, min(21, kick_hr + lon_offset))
    end_date = (datetime.strptime(gameday, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")

    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={spec.lat:.4f}&longitude={spec.lon:.4f}"
        f"&hourly=temperature_2m,precipitation_probability,wind_speed_10m,wind_gusts_10m,wind_direction_10m"
        f"&daily=sunset&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=auto"
        f"&start_date={gameday}&end_date={end_date}"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "GSE-GameBlueprint/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        hourly = data.get("hourly") or {}
        times = hourly.get("time") or []
        temps = hourly.get("temperature_2m") or []
        precs = hourly.get("precipitation_probability") or []
        winds = hourly.get("wind_speed_10m") or []
        gusts = hourly.get("wind_gusts_10m") or []
        dirs = hourly.get("wind_direction_10m") or []
        daily_sun = (data.get("daily") or {}).get("sunset") or []
        sunset_str = None
        if daily_sun:
            raw_ss = str(daily_sun[0]).split("T")[-1]
            hh, mm = [int(x) for x in raw_ss.split(":")[:2]]
            ampm = "PM" if hh >= 12 else "AM"
            hh12 = hh - 12 if hh > 12 else (12 if hh == 0 else hh)
            sunset_str = f"{hh12}:{mm:02d} {ampm}"

        hours: list[dict[str, Any]] = []
        for offset in range(5):
            idx = local_start_hr + offset
            if idx < 0 or idx >= len(times):
                continue
            hr24 = idx % 24
            ampm = "PM" if hr24 >= 12 else "AM"
            hr12 = hr24 - 12 if hr24 > 12 else (12 if hr24 == 0 else hr24)
            w_dir = int(round(fnum(dirs[idx], 0)))
            hours.append({
                "label": f"{hr12}{ampm}",
                "temp_f": int(round(fnum(temps[idx], 55))),
                "precip_pct": int(round(fnum(precs[idx], 0))),
                "wind_mph": int(round(fnum(winds[idx], 6))),
                "gust_mph": int(round(fnum(gusts[idx], 10))),
                "wind_dir_deg": w_dir,
                "wind_compass": _deg_to_compass(w_dir),
            })

        wind_avg = round(float(np.mean([h["wind_mph"] for h in hours])) if hours else 0.0, 1)
        precip_max = max([h["precip_pct"] for h in hours], default=0)
        temp_avg = round(float(np.mean([h["temp_f"] for h in hours])) if hours else 55.0, 1)

        if spec.roof == "retractable" and (precip_max >= 20 or wind_avg >= 12 or temp_avg <= 55):
            return {
                "is_dome": True,
                "roof_label": "RETRACTABLE ROOF (EXPECTED CLOSED)",
                "hours": [],
                "wind_avg_mph": 0.0,
                "wind_dir_deg": 0,
                "precip_max_pct": 0,
                "temp_avg_f": 70.0,
                "sunset_local": None,
                "status": "RETRACTABLE_CLOSED",
            }

        return {
            "is_dome": False,
            "roof_label": str(roof or spec.roof or "OUTDOORS").upper(),
            "hours": hours,
            "wind_avg_mph": wind_avg,
            "wind_dir_deg": hours[1]["wind_dir_deg"] if len(hours) > 1 else (hours[0]["wind_dir_deg"] if hours else 0),
            "precip_max_pct": precip_max,
            "temp_avg_f": temp_avg,
            "sunset_local": sunset_str,
            "status": "LIVE_OPEN_METEO",
        }
    except (OSError, ValueError, urllib.error.URLError) as exc:
        return {
            "is_dome": False,
            "roof_label": str(roof or "OUTDOORS").upper(),
            "hours": [],
            "wind_avg_mph": 0.0,
            "wind_dir_deg": 0,
            "precip_max_pct": 0,
            "temp_avg_f": 55.0,
            "sunset_local": None,
            "status": f"UNAVAILABLE:{type(exc).__name__}",
        }


def _deg_to_compass(deg: int) -> str:
    dirs = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
    return dirs[int((deg + 22.5) // 45) % 8]


def build_all_team_metrics(target_week: int = 13) -> dict[str, Any]:
    """Compute real 2026 league-wide 32-team efficiency, trench, FTN blitz, NGS, quarter pulse & luck metrics."""
    pbp = nrp.load_pbp([2026]).with_columns(pl.col("play_id").cast(pl.Int32))
    ftn = nrp.load_ftn_charting([2026])
    ngs_pass = nrp.load_nextgen_stats([2026], "passing")
    ngs_pass_prev = nrp.load_nextgen_stats([2025], "passing")
    ngs_rush = nrp.load_nextgen_stats([2026], "rushing")
    ngs_rec = nrp.load_nextgen_stats([2026], "receiving")
    sched_2026 = nrp.load_schedules([2026])
    inj_2026 = nrp.load_injuries([2026])
    arch2 = load_archive2_tables()
    live_espn_payload = load_live_espn_stage0_truth(target_week=target_week)
    live_teams: dict[str, dict[str, Any]] = live_espn_payload.get("teams") or {}

    pbp_reg = pbp.filter(pl.col("season_type") == "REG")
    max_week = int(pbp_reg["week"].max() or 12)
    l4_min = max(1, max_week - 3)

    joined = pbp_reg.join(
        ftn.select([
            "nflverse_game_id", "nflverse_play_id", "is_no_huddle", "is_motion",
            "is_play_action", "is_screen_pass", "is_rpo", "is_qb_out_of_pocket",
            "is_interception_worthy", "is_drop", "n_defense_box", "n_pass_rushers",
            "is_qb_fault_sack",
        ]),
        left_on=["game_id", "play_id"],
        right_on=["nflverse_game_id", "nflverse_play_id"],
        how="left",
    )
    rows = joined.to_dicts()

    # Records from schedules 2026
    records: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])  # W, L, T
    for g in sched_2026.filter(pl.col("game_type") == "REG").to_dicts():
        hs, aws = g.get("home_score"), g.get("away_score")
        if hs is None or aws is None:
            continue
        ht, at = norm_team(g["home_team"]), norm_team(g["away_team"])
        if hs > aws:
            records[ht][0] += 1
            records[at][1] += 1
        elif aws > hs:
            records[at][0] += 1
            records[ht][1] += 1
        else:
            records[ht][2] += 1
            records[at][2] += 1

    # Accumulate per-team offense and defense raw stats
    def blank_side() -> dict[str, Any]:
        return {
            "plays": 0, "epa_sum": 0.0, "succ": 0, "explosive": 0,
            "pass_plays": 0, "pass_epa": 0.0, "pass_yds": 0.0, "pass_att": 0, "ints": 0,
            "rush_plays": 0, "rush_epa": 0.0, "rush_yds": 0.0, "rush_att": 0,
            "third_conv": 0, "third_tot": 0,
            "rz_drives": set(), "rz_td_drives": set(),
            "drives": set(), "drive_pts": 0.0,
            "l4_plays": 0, "l4_epa": 0.0,
            "st_epa": 0.0,
            "lanes": {k: {"car": 0, "yds": 0.0, "epa": 0.0} for k, _, _ in TRENCH_LANES},
            "qtr_pts": {1: [], 2: [], 3: [], 4: []},
            "ftn_dropbacks": 0, "rush_lt4": 0, "rush_4": 0, "rush_5p": 0,
            "blitz_db": 0, "blitz_epa": 0.0, "blitz_sacks": 0,
            "sacks": 0, "qb_fault_sacks": 0, "pressures": 0, "scramble_oob": 0,
            "motion": 0, "pa": 0, "rpo_scr": 0, "no_huddle": 0, "off_ftn_plays": 0,
            "box8_rush": 0, "box_tot_rush": 0,
            "int_worthy": 0, "drops": 0, "pass_targets": 0,
        }

    off: dict[str, dict[str, Any]] = {t: blank_side() for t in TEAM_META}
    dfn: dict[str, dict[str, Any]] = {t: blank_side() for t in TEAM_META}

    # Track per-game drive points & quarter scoring cleanly
    drive_seen_off: set[tuple[str, str, int]] = set()
    drive_seen_def: set[tuple[str, str, int]] = set()
    game_qtr_pts_off: dict[tuple[str, str, int], int] = defaultdict(int)
    game_qtr_pts_def: dict[tuple[str, str, int], int] = defaultdict(int)

    td_results = {"Touchdown"}
    fg_results = {"Field goal"}

    for r in rows:
        pos = norm_team(r.get("posteam") or "")
        deft = norm_team(r.get("defteam") or "")
        if pos not in off or deft not in dfn:
            continue
        gid = str(r.get("game_id") or "")
        wk = int(r.get("week") or 0)
        qtr = int(r.get("qtr") or 0)
        if 1 <= qtr <= 4:
            if r.get("touchdown") == 1 and str(r.get("td_team") or "").upper() == str(r.get("posteam") or "").upper():
                game_qtr_pts_off[(pos, gid, qtr)] += 7
                game_qtr_pts_def[(deft, gid, qtr)] += 7
            elif str(r.get("field_goal_result") or "").lower() == "made":
                game_qtr_pts_off[(pos, gid, qtr)] += 3
                game_qtr_pts_def[(deft, gid, qtr)] += 3

        epa = r.get("epa")
        st_play = bool(r.get("special_teams_play") == 1)
        if st_play and epa is not None:
            off[pos]["st_epa"] += float(epa)
            dfn[deft]["st_epa"] += float(epa)
            continue

        ptype = str(r.get("play_type") or "")
        if ptype not in {"pass", "run"}:
            continue

        epav = float(epa) if epa is not None else 0.0
        succ = 1 if r.get("success") == 1 else 0
        yds = float(r.get("yards_gained") or 0.0)
        is_pass = ptype == "pass"
        is_rush = ptype == "run"
        expl = 1 if ((is_pass and yds >= 20.0) or (is_rush and yds >= 15.0)) else 0

        for side_d in (off[pos], dfn[deft]):
            side_d["plays"] += 1
            side_d["epa_sum"] += epav
            side_d["succ"] += succ
            side_d["explosive"] += expl
            if wk >= l4_min:
                side_d["l4_plays"] += 1
                side_d["l4_epa"] += epav

        if is_pass:
            is_sack = int(r.get("sack") or 0)
            is_int = int(r.get("interception") or 0)
            for side_d in (off[pos], dfn[deft]):
                side_d["pass_plays"] += 1
                side_d["pass_epa"] += epav
                side_d["pass_yds"] += yds
                if not is_sack:
                    side_d["pass_att"] += 1
                side_d["ints"] += is_int
                side_d["sacks"] += is_sack
                if r.get("qb_hit") == 1 or is_sack:
                    side_d["pressures"] += 1

            npr = r.get("n_pass_rushers")
            if npr is not None:
                n_rush = int(npr)
                for side_d in (off[pos], dfn[deft]):
                    side_d["ftn_dropbacks"] += 1
                    if n_rush <= 3:
                        side_d["rush_lt4"] += 1
                    elif n_rush == 4:
                        side_d["rush_4"] += 1
                    else:
                        side_d["rush_5p"] += 1
                        side_d["blitz_db"] += 1
                        side_d["blitz_epa"] += epav
                        side_d["blitz_sacks"] += is_sack
            if r.get("is_qb_fault_sack") is True:
                off[pos]["qb_fault_sacks"] += 1
            if r.get("is_qb_out_of_pocket") is True:
                off[pos]["scramble_oob"] += 1
            if r.get("is_interception_worthy") is True:
                off[pos]["int_worthy"] += 1
                dfn[deft]["int_worthy"] += 1
            if r.get("is_drop") is True:
                off[pos]["drops"] += 1
            if not is_sack:
                off[pos]["pass_targets"] += 1

        if is_rush:
            for side_d in (off[pos], dfn[deft]):
                side_d["rush_plays"] += 1
                side_d["rush_epa"] += epav
                side_d["rush_yds"] += yds
                side_d["rush_att"] += 1
            lane = map_run_lane(r.get("run_location"), r.get("run_gap"))
            if lane:
                for side_d in (off[pos], dfn[deft]):
                    side_d["lanes"][lane]["car"] += 1
                    side_d["lanes"][lane]["yds"] += yds
                    side_d["lanes"][lane]["epa"] += epav
            nbx = r.get("n_defense_box")
            if nbx is not None:
                for side_d in (off[pos], dfn[deft]):
                    side_d["box_tot_rush"] += 1
                    if int(nbx) >= 8:
                        side_d["box8_rush"] += 1

        # FTN play-calling identity
        if r.get("is_motion") is not None:
            for side_d in (off[pos], dfn[deft]):
                side_d["off_ftn_plays"] += 1
                if r.get("is_motion") is True:
                    side_d["motion"] += 1
                if r.get("is_play_action") is True:
                    side_d["pa"] += 1
                if r.get("is_rpo") is True or r.get("is_screen_pass") is True:
                    side_d["rpo_scr"] += 1
                if r.get("is_no_huddle") is True:
                    side_d["no_huddle"] += 1

        # 3rd down
        t_conv = int(r.get("third_down_converted") or 0)
        t_fail = int(r.get("third_down_failed") or 0)
        if t_conv + t_fail > 0:
            for side_d in (off[pos], dfn[deft]):
                side_d["third_conv"] += t_conv
                side_d["third_tot"] += (t_conv + t_fail)

        # Drives & Red Zone
        drv = r.get("drive")
        if drv is not None:
            drv_i = int(drv)
            res = str(r.get("fixed_drive_result") or "")
            yl = r.get("yardline_100")
            if (pos, gid, drv_i) not in drive_seen_off:
                drive_seen_off.add((pos, gid, drv_i))
                off[pos]["drives"].add((gid, drv_i))
                if res in td_results:
                    off[pos]["drive_pts"] += 7.0
                elif res in fg_results:
                    off[pos]["drive_pts"] += 3.0
            if (deft, gid, drv_i) not in drive_seen_def:
                drive_seen_def.add((deft, gid, drv_i))
                dfn[deft]["drives"].add((gid, drv_i))
                if res in td_results:
                    dfn[deft]["drive_pts"] += 7.0
                elif res in fg_results:
                    dfn[deft]["drive_pts"] += 3.0
            if yl is not None and float(yl) <= 20.0:
                off[pos]["rz_drives"].add((gid, drv_i))
                dfn[deft]["rz_drives"].add((gid, drv_i))
                if res in td_results:
                    off[pos]["rz_td_drives"].add((gid, drv_i))
                    dfn[deft]["rz_td_drives"].add((gid, drv_i))

    # Summarize Quarter Scoring averages
    team_games: dict[str, set[str]] = defaultdict(set)
    for t, gid, _ in game_qtr_pts_off:
        team_games[t].add(gid)
    for t in TEAM_META:
        gset = sorted(team_games.get(t, set()))
        ng = max(1, len(gset))
        for q in (1, 2, 3, 4):
            off[t]["qtr_avg"] = off[t].get("qtr_avg", {})
            dfn[t]["qtr_avg"] = dfn[t].get("qtr_avg", {})
            off[t]["qtr_avg"][q] = round(sum(game_qtr_pts_off.get((t, g, q), 0) for g in gset) / ng, 1)
            dfn[t]["qtr_avg"][q] = round(sum(game_qtr_pts_def.get((t, g, q), 0) for g in gset) / ng, 1)

    # Compute raw ratios & percentile grades/ranks
    def ratio(a: float, b: float, default: float = 0.0) -> float:
        return (a / b) if b > 0 else default

    off_epa_map = {t: ratio(off[t]["epa_sum"], off[t]["plays"]) for t in TEAM_META}
    def_epa_map = {t: ratio(dfn[t]["epa_sum"], dfn[t]["plays"]) for t in TEAM_META}
    off_succ_map = {t: ratio(off[t]["succ"], off[t]["plays"]) for t in TEAM_META}
    def_succ_map = {t: ratio(dfn[t]["succ"], dfn[t]["plays"]) for t in TEAM_META}
    off_pass_map = {t: ratio(off[t]["pass_epa"], off[t]["pass_plays"]) for t in TEAM_META}
    def_pass_map = {t: ratio(dfn[t]["pass_epa"], dfn[t]["pass_plays"]) for t in TEAM_META}
    off_rush_map = {t: ratio(off[t]["rush_epa"], off[t]["rush_plays"]) for t in TEAM_META}
    def_rush_map = {t: ratio(dfn[t]["rush_epa"], dfn[t]["rush_plays"]) for t in TEAM_META}
    off_expl_map = {t: ratio(off[t]["explosive"], off[t]["plays"]) for t in TEAM_META}
    def_expl_map = {t: ratio(dfn[t]["explosive"], dfn[t]["plays"]) for t in TEAM_META}
    off_ypp_map = {t: ratio(off[t]["pass_yds"], off[t]["pass_plays"]) for t in TEAM_META}
    def_ypp_map = {t: ratio(dfn[t]["pass_yds"], dfn[t]["pass_plays"]) for t in TEAM_META}
    off_ypc_map = {t: ratio(off[t]["rush_yds"], off[t]["rush_att"]) for t in TEAM_META}
    def_ypc_map = {t: ratio(dfn[t]["rush_yds"], dfn[t]["rush_att"]) for t in TEAM_META}
    off_3d_map = {t: ratio(off[t]["third_conv"], off[t]["third_tot"]) for t in TEAM_META}
    def_3d_map = {t: ratio(dfn[t]["third_conv"], dfn[t]["third_tot"]) for t in TEAM_META}
    off_rz_map = {t: ratio(len(off[t]["rz_td_drives"]), len(off[t]["rz_drives"])) for t in TEAM_META}
    def_rz_map = {t: ratio(len(dfn[t]["rz_td_drives"]), len(dfn[t]["rz_drives"])) for t in TEAM_META}
    off_ppd_map = {t: ratio(off[t]["drive_pts"], len(off[t]["drives"])) for t in TEAM_META}
    def_ppd_map = {t: ratio(dfn[t]["drive_pts"], len(dfn[t]["drives"])) for t in TEAM_META}
    st_map = {t: off[t]["st_epa"] for t in TEAM_META}

    off_blitz_map = {t: ratio(off[t]["blitz_epa"], off[t]["blitz_db"]) for t in TEAM_META}
    def_press_map = {t: ratio(dfn[t]["pressures"], dfn[t]["pass_plays"]) for t in TEAM_META}
    off_sack_map = {t: ratio(off[t]["sacks"], off[t]["pass_plays"]) for t in TEAM_META}
    def_sack_map = {t: ratio(dfn[t]["sacks"], dfn[t]["pass_plays"]) for t in TEAM_META}

    ranks = {
        "off_grade": assign_grades(off_epa_map, True, 42, 95),
        "off_rank": assign_ranks(off_epa_map, True),
        "def_grade": assign_grades(def_epa_map, False, 42, 95),
        "def_rank": assign_ranks(def_epa_map, False),
        "off_succ_rank": assign_ranks(off_succ_map, True),
        "def_succ_rank": assign_ranks(def_succ_map, False),
        "off_pass_rank": assign_ranks(off_pass_map, True),
        "def_pass_rank": assign_ranks(def_pass_map, False),
        "off_rush_rank": assign_ranks(off_rush_map, True),
        "def_rush_rank": assign_ranks(def_rush_map, False),
        "off_expl_rank": assign_ranks(off_expl_map, True),
        "def_expl_rank": assign_ranks(def_expl_map, False),
        "off_ypp_rank": assign_ranks(off_ypp_map, True),
        "def_ypp_rank": assign_ranks(def_ypp_map, False),
        "off_ypc_rank": assign_ranks(off_ypc_map, True),
        "def_ypc_rank": assign_ranks(def_ypc_map, False),
        "off_3d_rank": assign_ranks(off_3d_map, True),
        "def_3d_rank": assign_ranks(def_3d_map, False),
        "off_rz_rank": assign_ranks(off_rz_map, True),
        "def_rz_rank": assign_ranks(def_rz_map, False),
        "off_ppd_rank": assign_ranks(off_ppd_map, True),
        "def_ppd_rank": assign_ranks(def_ppd_map, False),
        "st_grade": assign_grades(st_map, True, 40, 94),
        "st_rank": assign_ranks(st_map, True),
        "off_blitz_grade": assign_grades(off_blitz_map, True, 35, 95),
        "off_blitz_rank": assign_ranks(off_blitz_map, True),
        "def_press_rank": assign_ranks(def_press_map, True),
        "off_sack_rank": assign_ranks(off_sack_map, False),
        "def_sack_rank": assign_ranks(def_sack_map, True),
        "off_lanes": {
            lane: assign_ranks({t: ratio(off[t]["lanes"][lane]["epa"], off[t]["lanes"][lane]["car"]) for t in TEAM_META}, True)
            for lane, _, _ in TRENCH_LANES
        },
        "def_lanes": {
            lane: assign_ranks({t: ratio(dfn[t]["lanes"][lane]["epa"], dfn[t]["lanes"][lane]["car"]) for t in TEAM_META}, False)
            for lane, _, _ in TRENCH_LANES
        },
    }

    # Pre-aggregate 2025 NGS passing once for verified current starters with zero 2026 NGS games (e.g., Spencer Rattler)
    prev_qb_by_key: dict[str, dict[str, Any]] = {}
    for r in ngs_pass_prev.filter(pl.col("season_type") == "REG").to_dicts():
        if int(r.get("week") or 0) <= 0:
            continue
        pname = clean_ascii(str(r.get("player_display_name") or ""))
        pk = _norm_player_key(pname)
        if not pk:
            continue
        v = fnum(r.get("attempts"), 0.0)
        cur = prev_qb_by_key.setdefault(
            pk,
            {
                "name": pname,
                "vol": 0.0,
                "avg_time_to_throw": 0.0,
                "completion_percentage_above_expectation": 0.0,
                "aggressiveness": 0.0,
            },
        )
        cur["vol"] += v
        for f in ("avg_time_to_throw", "completion_percentage_above_expectation", "aggressiveness"):
            cur[f] += fnum(r.get(f), 0.0) * max(1.0, v)

    def _is_active_eligible(team: str, player_name: str) -> tuple[bool, dict[str, str] | None]:
        bundle = live_teams.get(team) or {}
        ros = bundle.get("roster") or {}
        if not ros:
            return (True, None)
        rec = ros.get(_norm_player_key(player_name))
        if rec is None:
            return (False, None)
        st_u = str(rec.get("status") or "").strip().upper()
        inj_u = str(rec.get("inj_status") or "").strip().upper()
        ok = (st_u == "ACTIVE") and (inj_u not in _BLOCKED_INJ_STATUSES)
        return (ok, rec)

    player_vol_map: dict[str, float] = {}

    # Featured QB / RB / WR from NGS + live ESPN roster/depth-chart Stage 0 verification
    def summarize_ngs(
        df_ngs: pl.DataFrame,
        team_col: str,
        vol_col: str,
        fields: list[str],
        *,
        role: str = "",
    ) -> dict[str, dict[str, Any]]:
        by_team: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in df_ngs.filter(pl.col("season_type") == "REG").to_dicts():
            t = norm_team(r.get(team_col, ""))
            if t in TEAM_META:
                by_team[t].append(r)
        out: dict[str, dict[str, Any]] = {}
        for t in TEAM_META:
            items = by_team.get(t, [])
            wk_pos = [x for x in items if int(x.get("week") or 0) > 0]
            pool = wk_pos if wk_pos else items
            agg_by_p: dict[str, dict[str, Any]] = {}
            for x in pool:
                pname = clean_ascii(str(x.get("player_display_name") or "Starter"))
                pk = _norm_player_key(pname)
                cur = agg_by_p.setdefault(pk, {"name": pname, "key": pk, "vol": 0.0, "last_wk": 0, **{f: 0.0 for f in fields}})
                v = fnum(x.get(vol_col), 0.0)
                wk_i = int(x.get("week") or 0)
                cur["vol"] += v
                cur["last_wk"] = max(cur["last_wk"], wk_i)
                player_vol_map[pk] = max(player_vol_map.get(pk, 0.0), cur["vol"])
                for f in fields:
                    cur[f] += fnum(x.get(f), 0.0) * max(1.0, v)

            bundle = live_teams.get(t) or {}
            ros = bundle.get("roster") or {}

            if role == "qb" and ros:
                chosen_rec: dict[str, str] | None = None
                for cand in (bundle.get("dc_qb") or []):
                    ok, rec = _is_active_eligible(t, cand)
                    if ok and rec is not None:
                        chosen_rec = rec
                        break
                if chosen_rec is None:
                    for rec in ros.values():
                        if rec.get("pos") == "QB" and str(rec.get("status") or "").strip().upper() == "ACTIVE" and str(rec.get("inj_status") or "").strip().upper() not in _BLOCKED_INJ_STATUSES:
                            chosen_rec = rec
                            break
                if chosen_rec is not None:
                    ck = _norm_player_key(chosen_rec["name"])
                    matched = agg_by_p.get(ck) or prev_qb_by_key.get(ck)
                    if matched is not None and matched["vol"] > 0:
                        res = {"name": chosen_rec["name"], "vol": int(round(matched["vol"]))}
                        for f in fields:
                            res[f] = round(matched[f] / max(1.0, matched["vol"]), 2)
                    else:
                        res = {
                            "name": chosen_rec["name"],
                            "vol": 1,
                            "avg_time_to_throw": 0.0,
                            "completion_percentage_above_expectation": 0.0,
                            "aggressiveness": 15.0,
                        }
                    out[t] = res
                    continue

            active_list: list[dict[str, Any]] = []
            for z in agg_by_p.values():
                ok, rec = _is_active_eligible(t, z["name"])
                if ok:
                    cand_copy = dict(z)
                    if rec is not None:
                        cand_copy["name"] = rec["name"]
                        cand_copy["_healthy"] = not bool(rec.get("inj_status"))
                    else:
                        cand_copy["_healthy"] = True
                    active_list.append(cand_copy)

            recent_active = [z for z in active_list if z["last_wk"] >= max_week - 2]
            cand_pool = recent_active or active_list
            if role == "wr" and ros and not cand_pool:
                fallback_wr = None
                for dc_w in (bundle.get("dc_wr") or []):
                    ok, rec = _is_active_eligible(t, dc_w)
                    if ok and rec is not None:
                        fallback_wr = rec["name"]
                        break
                if fallback_wr is None:
                    for rec in ros.values():
                        if rec.get("pos") in {"WR", "TE"} and str(rec.get("status") or "").strip().upper() == "ACTIVE" and str(rec.get("inj_status") or "").strip().upper() not in _BLOCKED_INJ_STATUSES:
                            fallback_wr = rec["name"]
                            break
                if fallback_wr is not None:
                    out[t] = {
                        "name": fallback_wr,
                        "vol": 10,
                        "avg_separation": 2.8,
                        "avg_cushion": 5.8,
                        "percent_share_of_intended_air_yards": 24.0,
                    }
                    continue

            if not cand_pool:
                cand_pool = list(agg_by_p.values())
            if cand_pool:
                top_any = max(cand_pool, key=lambda z: z["vol"])
                if role == "wr":
                    healthy_pool = [z for z in cand_pool if z.get("_healthy")]
                    if healthy_pool:
                        best_healthy = max(healthy_pool, key=lambda z: z["vol"])
                        best = best_healthy if best_healthy["vol"] >= 0.75 * max(1.0, top_any["vol"]) else top_any
                    else:
                        best = top_any
                else:
                    best = top_any
                res = {"name": clean_ascii(best["name"]), "vol": int(round(best["vol"]))}
                for f in fields:
                    res[f] = round(best[f] / max(1.0, best["vol"]), 2)
                out[t] = res
        return out

    ngs_qb = summarize_ngs(ngs_pass, "team_abbr", "attempts", ["avg_time_to_throw", "completion_percentage_above_expectation", "aggressiveness"], role="qb")
    ngs_rb = summarize_ngs(ngs_rush, "team_abbr", "rush_attempts", ["rush_yards_over_expected_per_att", "percent_attempts_gte_eight_defenders"], role="rb")
    ngs_wr = summarize_ngs(ngs_rec, "team_abbr", "targets", ["avg_separation", "avg_cushion", "percent_share_of_intended_air_yards"], role="wr")

    # Live ESPN roster + game-summary merged injuries (ranked by severity, NGS star volume & positional impact)
    injuries_by_team: dict[str, list[dict[str, str]]] = defaultdict(list)

    def _canonical_inj_status(raw_st: str) -> str:
        su = raw_st.strip().upper()
        if "OUT" in su or su == "O":
            return "Out"
        if "DOUBT" in su or su == "D":
            return "Doubtful"
        if "INJURED" in su or su == "IR" or "RES" in su:
            return "Injured Reserve"
        if "SUSP" in su:
            return "Suspended"
        if "QUESTION" in su or su == "Q":
            return "Questionable"
        return clean_ascii(raw_st) or "Questionable"

    def _inj_sort_key(x: dict[str, Any]) -> tuple[int, float, int, str]:
        sev = {"Out": 0, "Doubtful": 1, "Injured Reserve": 2, "Suspended": 2, "Questionable": 3}.get(x["status"], 4)
        vol = float(x.get("_vol") or 0.0)
        pos = str(x.get("pos") or "").upper()
        if pos == "QB":
            pos_tier = 0
        elif pos in {"WR", "RB", "TE"} and vol > 0:
            pos_tier = 1
        elif pos in {"OT", "T", "G", "OG", "C", "OL"}:
            pos_tier = 2
        elif pos in {"WR", "RB", "TE"}:
            pos_tier = 3
        elif pos in {"DE", "EDGE", "DT", "CB"}:
            pos_tier = 4
        elif pos in {"LB", "MLB", "OLB", "S", "FS", "SS"}:
            pos_tier = 5
        else:
            pos_tier = 6
        return (sev, -vol, pos_tier, str(x.get("name") or ""))

    inj_rows_all = inj_2026.to_dicts()
    by_team_wk: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in inj_rows_all:
        t = norm_team(r.get("team", ""))
        if t in TEAM_META:
            by_team_wk[t].append(r)

    for t in TEAM_META:
        bundle = live_teams.get(t) or {}
        ros = bundle.get("roster") or {}
        if ros:
            merged: dict[str, dict[str, Any]] = {}
            for s_item in (bundle.get("summary_injuries") or []):
                pk = _norm_player_key(s_item.get("name", ""))
                rec = ros.get(pk)
                if rec is None:
                    continue
                badge = _canonical_inj_status(str(s_item.get("status") or rec.get("inj_status") or ""))
                merged[pk] = {
                    "name": rec["name"],
                    "pos": rec["pos"] or str(s_item.get("pos") or "UNK"),
                    "status": badge,
                    "injury": badge,
                    "_vol": player_vol_map.get(pk, 0.0),
                }
            for pk, rec in ros.items():
                inj_st = str(rec.get("inj_status") or "").strip()
                if not inj_st:
                    continue
                badge = _canonical_inj_status(inj_st)
                if pk not in merged:
                    merged[pk] = {
                        "name": rec["name"],
                        "pos": rec["pos"] or "UNK",
                        "status": badge,
                        "injury": badge,
                        "_vol": player_vol_map.get(pk, 0.0),
                    }
            items_sorted = sorted(merged.values(), key=_inj_sort_key)
            for it in items_sorted:
                it.pop("_vol", None)
            injuries_by_team[t] = items_sorted
        elif t in by_team_wk:
            tr_list = by_team_wk[t]
            top_wk = max(int(r.get("week") or 0) for r in tr_list)
            for r in tr_list:
                if int(r.get("week") or 0) != top_wk:
                    continue
                st = str(r.get("report_status") or "").strip()
                prac = str(r.get("practice_status") or "").strip()
                badge = ""
                if st in {"Out", "Doubtful", "Questionable"}:
                    badge = st
                elif "Did Not Participate" in prac:
                    badge = "DNP"
                elif "Limited" in prac:
                    badge = "Limited"
                if not badge:
                    continue
                inj = clean_ascii(str(r.get("report_primary_injury") or r.get("practice_primary_injury") or "Body"))
                pos_str = str(r.get("position") or "").upper()
                injuries_by_team[t].append({
                    "name": clean_ascii(str(r.get("full_name") or "")),
                    "pos": pos_str,
                    "status": badge,
                    "injury": inj,
                })
            injuries_by_team[t].sort(
                key=lambda x: (
                    {"Out": 0, "Doubtful": 1, "DNP": 2, "Questionable": 3, "Limited": 4}.get(x["status"], 5),
                    0 if x["pos"] in {"QB", "WR", "RB", "TE", "OT", "DE", "CB"} else 1,
                )
            )

    # Hard fail-closed integrity assertion: selected QBs, WRs, and injuries must match live ESPN team rosters
    for t, bundle in live_teams.items():
        ros = bundle.get("roster") or {}
        if not ros:
            continue
        qb_nm = (ngs_qb.get(t) or {}).get("name", "")
        qb_ok, qb_rec = _is_active_eligible(t, qb_nm)
        assert qb_ok and qb_rec is not None, f"Stage 0 fail-closed QB check failed for {t}: {qb_nm!r} ({qb_rec})"
        wr_nm = (ngs_wr.get(t) or {}).get("name", "")
        wr_ok, wr_rec = _is_active_eligible(t, wr_nm)
        assert wr_ok and wr_rec is not None, f"Stage 0 fail-closed WR check failed for {t}: {wr_nm!r} ({wr_rec})"
        for inj_item in injuries_by_team.get(t, []):
            ik = _norm_player_key(inj_item.get("name", ""))
            assert ik in ros, f"Stage 0 ghost injury {inj_item!r} not found on live {t} roster"

    # Historical Weather Twins + H2H
    hist_sched = nrp.load_schedules(list(range(2010, 2026))).filter(pl.col("game_type") == "REG").to_dicts()

    return {
        "max_week": max_week,
        "l4_min": l4_min,
        "records": records,
        "off": off,
        "dfn": dfn,
        "ranks": ranks,
        "ngs_qb": ngs_qb,
        "ngs_rb": ngs_rb,
        "ngs_wr": ngs_wr,
        "injuries": injuries_by_team,
        "arch2": arch2,
        "sched_2026": sched_2026.filter(pl.col("game_type") == "REG").to_dicts(),
        "hist_sched": hist_sched,
        "ratios": {
            "off_succ": off_succ_map, "def_succ": def_succ_map,
            "off_expl": off_expl_map, "def_expl": def_expl_map,
            "off_ypp": off_ypp_map, "def_ypp": def_ypp_map,
            "off_ypc": off_ypc_map, "def_ypc": def_ypc_map,
            "off_3d": off_3d_map, "def_3d": def_3d_map,
            "off_rz": off_rz_map, "def_rz": def_rz_map,
            "off_ppd": off_ppd_map, "def_ppd": def_ppd_map,
            "off_epa": off_epa_map, "def_epa": def_epa_map,
            "off_blitz": off_blitz_map, "def_press": def_press_map,
            "off_sack": off_sack_map, "def_sack": def_sack_map,
        },
    }


def compute_h2h_and_weather_twin(away: str, home: str, wx: dict[str, Any], hist_sched: list[dict[str, Any]]) -> tuple[str, dict[str, Any] | None]:
    aw_wins = 0
    hm_wins = 0
    ties = 0
    for g in hist_sched:
        ha = norm_team(g.get("home_team", ""))
        aa = norm_team(g.get("away_team", ""))
        if {ha, aa} == {away, home} and g.get("home_score") is not None and g.get("away_score") is not None:
            hs, aws = int(g["home_score"]), int(g["away_score"])
            if hs == aws:
                ties += 1
            elif (hs > aws and ha == home) or (aws > hs and aa == home):
                hm_wins += 1
            else:
                aw_wins += 1
    if aw_wins > hm_wins:
        h2h = f"Series since 2010: {away} leads {aw_wins} to {hm_wins}" + (f" ({ties} ties)" if ties else "")
    elif hm_wins > aw_wins:
        h2h = f"Series since 2010: {home} leads {hm_wins} to {aw_wins}" + (f" ({ties} ties)" if ties else "")
    else:
        h2h = f"Series since 2010: Tied {hm_wins} to {aw_wins}"

    if wx["is_dome"]:
        return h2h, None

    t_tgt = fnum(wx.get("temp_avg_f"), 55.0)
    w_tgt = fnum(wx.get("wind_avg_mph"), 6.0)
    best_game = None
    best_dist = 1e9
    for g in hist_sched:
        if str(g.get("roof") or "").lower() == "dome":
            continue
        gt = g.get("temp")
        gw = g.get("wind")
        hs = g.get("home_score")
        aws = g.get("away_score")
        if gt is None or gw is None or hs is None or aws is None:
            continue
        dist = abs(float(gt) - t_tgt) + 1.8 * abs(float(gw) - w_tgt)
        if dist < best_dist:
            best_dist = dist
            best_game = g
    if best_game is None:
        return h2h, None
    twin = {
        "matchup": f"{norm_team(best_game['away_team'])} {int(best_game['away_score'])} | {norm_team(best_game['home_team'])} {int(best_game['home_score'])}",
        "meta": f"{int(best_game['season'])} Wk {int(best_game['week'])} | {int(round(float(best_game['temp'])))} deg | {int(round(float(best_game['wind'])))} mph",
    }
    return h2h, twin


def build_game_packet(game_row: dict[str, Any], ctx: dict[str, Any]) -> dict[str, Any]:
    gid = str(game_row["game_id"])
    away = norm_team(game_row["away_team"])
    home = norm_team(game_row["home_team"])
    gameday = str(game_row["gameday"])
    gametime = str(game_row.get("gametime") or "13:00")
    roof = str(game_row.get("roof") or "outdoors")
    stadium = clean_ascii(str(game_row.get("stadium") or NFL_STADIUMS[home].stadium))
    surface = clean_ascii(str(game_row.get("surface") or "turf").upper())

    wx = fetch_hourly_weather(home, gameday, gametime, roof)
    h2h_str, weather_twin = compute_h2h_and_weather_twin(away, home, wx, ctx["hist_sched"])

    off = ctx["off"]
    dfn = ctx["dfn"]
    ranks = ctx["ranks"]
    ratios = ctx["ratios"]
    arch2 = ctx["arch2"]

    def rec_str(t: str) -> str:
        w, l, ti = ctx["records"][t]
        return f"2026: {w}-{l}" + (f"-{ti}" if ti else "")

    def side_board(atk: str, df_t: str) -> list[dict[str, Any]]:
        return [
            {
                "label": "Overall Efficiency Grade",
                "atk_val": f"{ranks['off_grade'][atk]}/100",
                "atk_rank": ranks["off_rank"][atk],
                "def_rank": ranks["def_rank"][df_t],
                "def_val": f"{ranks['def_grade'][df_t]}/100",
            },
            {
                "label": "Staying On Schedule",
                "atk_val": f"{ratios['off_succ'][atk] * 100:.1f}%",
                "atk_rank": ranks["off_succ_rank"][atk],
                "def_rank": ranks["def_succ_rank"][df_t],
                "def_val": f"{ratios['def_succ'][df_t] * 100:.1f}%",
            },
            {
                "label": "Throwing Yards / Att",
                "atk_val": f"{ratios['off_ypp'][atk]:.2f}",
                "atk_rank": ranks["off_ypp_rank"][atk],
                "def_rank": ranks["def_ypp_rank"][df_t],
                "def_val": f"{ratios['def_ypp'][df_t]:.2f}",
            },
            {
                "label": "Rushing Yards / Carry",
                "atk_val": f"{ratios['off_ypc'][atk]:.2f}",
                "atk_rank": ranks["off_ypc_rank"][atk],
                "def_rank": ranks["def_ypc_rank"][df_t],
                "def_val": f"{ratios['def_ypc'][df_t]:.2f}",
            },
            {
                "label": "Big-Play Spark Rate",
                "atk_val": f"{ratios['off_expl'][atk] * 100:.1f}%",
                "atk_rank": ranks["off_expl_rank"][atk],
                "def_rank": ranks["def_expl_rank"][df_t],
                "def_val": f"{ratios['def_expl'][df_t] * 100:.1f}%",
            },
            {
                "label": "3rd-Down Conversion %",
                "atk_val": f"{ratios['off_3d'][atk] * 100:.1f}%",
                "atk_rank": ranks["off_3d_rank"][atk],
                "def_rank": ranks["def_3d_rank"][df_t],
                "def_val": f"{ratios['def_3d'][df_t] * 100:.1f}%",
            },
            {
                "label": "Red-Zone TD Finish %",
                "atk_val": f"{ratios['off_rz'][atk] * 100:.1f}%",
                "atk_rank": ranks["off_rz_rank"][atk],
                "def_rank": ranks["def_rz_rank"][df_t],
                "def_val": f"{ratios['def_rz'][df_t] * 100:.1f}%",
            },
            {
                "label": "Points / Drive",
                "atk_val": f"{ratios['off_ppd'][atk]:.2f}",
                "atk_rank": ranks["off_ppd_rank"][atk],
                "def_rank": ranks["def_ppd_rank"][df_t],
                "def_val": f"{ratios['def_ppd'][df_t]:.2f}",
            },
        ]

    def build_trench(atk: str, df_t: str) -> dict[str, Any]:
        lanes = []
        best_gap = None
        best_score = -999
        for key, label, anchor in TRENCH_LANES:
            ao = off[atk]["lanes"][key]
            dd = dfn[df_t]["lanes"][key]
            o_car = ao["car"]
            d_car = dd["car"]
            o_ypc = (ao["yds"] / o_car) if o_car else 0.0
            d_ypc = (dd["yds"] / d_car) if d_car else 0.0
            o_rk = ranks["off_lanes"][key][atk]
            d_rk = ranks["def_lanes"][key][df_t]
            edge_score = d_rk - o_rk  # High def rank (weak run stop) + low off rank (strong run O)
            if edge_score > best_score and o_car >= 10:
                best_score = edge_score
                best_gap = f"{label} ({atk} #{o_rk} vs {df_t} #{d_rk})"
            lanes.append({
                "key": key,
                "label": label,
                "anchor": anchor,
                "off_car": o_car,
                "off_ypc": round(o_ypc, 2),
                "off_rank": o_rk,
                "def_car": d_car,
                "def_ypc": round(d_ypc, 2),
                "def_rank": d_rk,
            })
        return {"atk": atk, "def": df_t, "lanes": lanes, "target_lane": best_gap}

    def pass_rush_card(atk: str, df_t: str) -> dict[str, Any]:
        dd = dfn[df_t]
        oo = off[atk]
        tot_db = max(1, dd["ftn_dropbacks"])
        drop8_pct = round(dd["rush_lt4"] / tot_db * 100.0, 1)
        four_pct = round(dd["rush_4"] / tot_db * 100.0, 1)
        blitz_pct = round(dd["rush_5p"] / tot_db * 100.0, 1)
        press_pct = round(ratios["def_press"][df_t] * 100.0, 1)
        sack_pct = round(ratios["def_sack"][df_t] * 100.0, 1)
        o_sack_pct = round(ratios["off_sack"][atk] * 100.0, 1)
        qb_info = ctx["ngs_qb"].get(atk, {"name": f"{atk} QB1", "avg_time_to_throw": 2.7, "completion_percentage_above_expectation": 0.0})
        wr_info = ctx["ngs_wr"].get(atk, {"name": f"{atk} WR1", "avg_separation": 2.9, "percent_share_of_intended_air_yards": 28.0})
        rb_info = ctx["ngs_rb"].get(atk, {"name": f"{atk} RB1", "rush_yards_over_expected_per_att": 0.0, "percent_attempts_gte_eight_defenders": 18.0})

        ftn_tot = max(1, oo["off_ftn_plays"])
        motion_pct = round(oo["motion"] / ftn_tot * 100.0, 1)
        pa_pct = round(oo["pa"] / ftn_tot * 100.0, 1)
        box8_pct = round(dd["box8_rush"] / max(1, dd["box_tot_rush"]) * 100.0, 1)

        qb_blitz_grade = ranks["off_blitz_grade"][atk]
        if qb_blitz_grade >= 75 and press_pct < 38.0:
            edge_note = f"{atk} QB thrives vs blitz ({qb_blitz_grade}/100)"
        elif ranks["def_press_rank"][df_t] <= 8 and ranks["off_sack_rank"][atk] >= 22:
            edge_note = f"{df_t} pass rush heats up vulnerable {atk} pocket"
        elif qb_info["avg_time_to_throw"] <= 2.58 and blitz_pct >= 28.0:
            edge_note = f"Quick release ({qb_info['avg_time_to_throw']:.2f}s) tests {df_t} blitz"
        else:
            edge_note = "Balanced protection vs 4-man rush battle"

        return {
            "atk": atk,
            "def": df_t,
            "qb_name": qb_info["name"],
            "wr_name": wr_info["name"],
            "rb_name": rb_info["name"],
            "ttt": qb_info["avg_time_to_throw"],
            "throws_above_exp": qb_info["completion_percentage_above_expectation"],
            "wr_sep": wr_info["avg_separation"],
            "rb_extra_yds": rb_info["rush_yards_over_expected_per_att"],
            "drop8_pct": drop8_pct,
            "four_pct": four_pct,
            "blitz_pct": blitz_pct,
            "press_pct": press_pct,
            "press_rank": ranks["def_press_rank"][df_t],
            "def_sack_pct": sack_pct,
            "def_sack_rank": ranks["def_sack_rank"][df_t],
            "off_sack_pct": o_sack_pct,
            "off_sack_rank": ranks["off_sack_rank"][atk],
            "qb_blitz_grade": qb_blitz_grade,
            "qb_blitz_rank": ranks["off_blitz_rank"][atk],
            "motion_pct": motion_pct,
            "pa_pct": pa_pct,
            "box8_pct": box8_pct,
            "edge_note": edge_note,
        }

    # L4 vs season momentum
    def l4_badge(t: str) -> str:
        o_seas = ratios["off_epa"][t]
        o_l4 = off[t]["l4_epa"] / max(1, off[t]["l4_plays"])
        diff = o_l4 - o_seas
        if diff >= 0.04:
            return "SURGING L4"
        if diff <= -0.04:
            return "COOLING L4"
        return "STEADY L4"

    # Chaos / Upset Volatility (0-100) from real data signals
    gap_strength = abs(ranks["off_grade"][away] - ranks["def_grade"][home]) + abs(ranks["off_grade"][home] - ranks["def_grade"][away])
    closeness_pts = max(0, 26 - gap_strength)
    wind_chaos = 16 if (not wx["is_dome"] and wx["wind_avg_mph"] >= 15) else (7 if (not wx["is_dome"] and wx["wind_avg_mph"] >= 10) else 0)
    rain_chaos = 12 if (not wx["is_dome"] and wx["precip_max_pct"] >= 45) else 0
    luck_gap = abs(off[away]["int_worthy"] - off[away]["ints"]) + abs(off[home]["int_worthy"] - off[home]["ints"])
    luck_chaos = min(22, luck_gap * 2.5)
    paid_away = arch2["paid"].get(away, {"on_field_pct": 80, "ir_cap_m": 15.0})
    paid_home = arch2["paid"].get(home, {"on_field_pct": 80, "ir_cap_m": 15.0})
    inj_chaos = min(18, max(0, (82 - paid_away["on_field_pct"]) * 0.4) + max(0, (82 - paid_home["on_field_pct"]) * 0.4))
    chaos_score = int(max(24, min(92, round(24 + closeness_pts + wind_chaos + rain_chaos + luck_chaos + inj_chaos))))
    chaos_label = "HIGH CHAOS" if chaos_score >= 65 else ("SWING GAME" if chaos_score >= 45 else "CONTROLLED")

    # Archetype & tempo pills
    avg_pass_rate = 0.5 * (off[away]["pass_plays"] / max(1, off[away]["plays"]) + off[home]["pass_plays"] / max(1, off[home]["plays"]))
    if not wx["is_dome"] and (wx["wind_avg_mph"] >= 15 or wx["precip_max_pct"] >= 50):
        archetype = "WEATHER GRIND"
    elif ranks["off_grade"][away] >= 75 and ranks["off_grade"][home] >= 75:
        archetype = "HIGH-OCTANE SHOWDOWN"
    elif ranks["def_grade"][away] >= 75 and ranks["def_grade"][home] >= 75:
        archetype = "TRENCH CHESS MATCH"
    elif avg_pass_rate >= 0.60:
        archetype = "AIR RAID MATCHUP"
    else:
        archetype = "GROUND & CLOCK CONTROL"

    tempo_nh = 0.5 * (off[away]["no_huddle"] / max(1, off[away]["off_ftn_plays"]) + off[home]["no_huddle"] / max(1, off[home]["off_ftn_plays"]))
    tempo_label = "FAST PACE" if tempo_nh >= 0.14 else ("GRIND PACE" if tempo_nh <= 0.06 else "BALANCED PACE")

    # Weather empirical scoring lookup
    if wx["is_dome"]:
        wx_score_impact = "0.0 pts (Indoor climate control)"
    elif wx["wind_avg_mph"] > 20 or wx["precip_max_pct"] >= 65:
        wx_score_impact = "-3.8 to -7.5 pts (60% historical Under tilt)"
    elif wx["wind_avg_mph"] >= 11:
        wx_score_impact = "-3.3 pts (Breezy 11-15 mph, 56% Under)"
    elif wx["wind_avg_mph"] >= 6:
        wx_score_impact = "-1.5 pts (Light breeze vs calm)"
    else:
        wx_score_impact = "0.0 pts (Calm air, clean kicking)"

    loud_home = arch2["loud_by_team"].get(home, {"stadium": stadium, "noise": 0.11 if wx["is_dome"] else 0.06, "z": 0.0})
    clock_away = arch2["clock"].get(away, {"coach": f"{away} HC", "iq": 50, "rank": 16, "drill_poe": 0.0})
    clock_home = arch2["clock"].get(home, {"coach": f"{home} HC", "iq": 50, "rank": 16, "drill_poe": 0.0})

    # Dynamic introspective plain-English bullets
    aw_tr = build_trench(away, home)
    hm_tr = build_trench(home, away)
    aw_pr = pass_rush_card(away, home)
    hm_pr = pass_rush_card(home, away)

    story_bullets = [
        f"{away} carries a {ranks['off_grade'][away]}/100 attack ({ordinal(ranks['off_rank'][away])}) into {home}'s {ranks['def_grade'][home]}/100 defense ({ordinal(ranks['def_rank'][home])}); watch {aw_pr['qb_name']} ({aw_pr['ttt']:.2f}s release) targeting {aw_pr['wr_name']} ({aw_pr['wr_sep']:.1f} yds avg open space).",
        f"In the run game, {away}'s sharpest crease looks like {aw_tr['target_lane'] or 'the edge'}, while {home}'s ground push focuses on {hm_tr['target_lane'] or 'interior gaps'} against {away}'s {ordinal(ranks['def_rush_rank'][away])} run defense.",
        f"Late-game discipline matters if it stays within one score: {home} coach {clock_home['coach']} grades {clock_home['iq']}/100 on clock IQ (#{clock_home['rank']}) vs {away} coach {clock_away['coach']} at {clock_away['iq']}/100 (#{clock_away['rank']}).",
    ]
    flip_triggers = [
        f"Turnover Luck Reversion: {away} has {off[away]['int_worthy']} risky throws vs {off[away]['ints']} actual INTs; {home} has {off[home]['int_worthy']} vs {off[home]['ints']} actual INTs.",
        f"Protection Breaking Point: {home} creates pressure on {hm_pr['press_pct'] if hm_pr['def']==home else aw_pr['press_pct']}% of dropbacks vs {away} allowing sacks on {aw_pr['off_sack_pct']}% of dropbacks ({ordinal(aw_pr['off_sack_rank'])}).",
        f"Healthy Roster Availability: {away} fields {paid_away['on_field_pct']:.0f}% of payroll (${paid_away['ir_cap_m']}M IR) vs {home} at {paid_home['on_field_pct']:.0f}% (${paid_home['ir_cap_m']}M IR)." if abs(paid_away["on_field_pct"] - paid_home["on_field_pct"]) >= 4 else f"Weather & Kicking Swing: {wx_score_impact} at {stadium}.",
    ]

    kick_ampm = "8:15 PM ET" if gametime.startswith("20:15") else ("8:20 PM ET" if gametime.startswith("20:20") else ("4:25 PM ET" if gametime.startswith("16:25") else ("4:05 PM ET" if gametime.startswith("16:05") else "1:00 PM ET")))
    date_nice = datetime.strptime(gameday, "%Y-%m-%d").strftime("%B %d, %Y").replace(" 0", " ")
    game_week = int(game_row.get("week") or 13)

    return {
        "game_id": gid,
        "week": game_week,
        "max_week": ctx["max_week"],
        "away": away,
        "home": home,
        "away_name": TEAM_META[away][2],
        "home_name": TEAM_META[home][2],
        "away_colors": TEAM_META[away][:2],
        "home_colors": TEAM_META[home][:2],
        "away_record": rec_str(away),
        "home_record": rec_str(home),
        "date_line": f"Week {game_week} | {date_nice} | {kick_ampm} | {stadium} ({surface})",
        "h2h": h2h_str,
        "archetype": archetype,
        "tempo_label": tempo_label,
        "away_l4": l4_badge(away),
        "home_l4": l4_badge(home),
        "away_off_grade": ranks["off_grade"][away],
        "away_def_grade": ranks["def_grade"][away],
        "home_off_grade": ranks["off_grade"][home],
        "home_def_grade": ranks["def_grade"][home],
        "weather": wx,
        "weather_twin": weather_twin,
        "field_axis": STADIUM_AXIS_DEG.get(home, (0, "N-S FIELD")),
        "hidden_edges": {
            "crowd_noise_idx": loud_home["noise"],
            "crowd_z": loud_home["z"],
            "crowd_stadium": loud_home["stadium"],
            "away_clock": clock_away,
            "home_clock": clock_home,
            "away_paid": paid_away,
            "home_paid": paid_home,
            "weather_impact": wx_score_impact,
        },
        "chaos": {"score": chaos_score, "label": chaos_label},
        "story_bullets": [clean_ascii(b) for b in story_bullets],
        "flip_triggers": [clean_ascii(b) for b in flip_triggers],
        "away_atk_board": side_board(away, home),
        "home_atk_board": side_board(home, away),
        "away_trench": aw_tr,
        "home_trench": hm_tr,
        "away_pass_rush": aw_pr,
        "home_pass_rush": hm_pr,
        "quarters": {
            "away_scored": [off[away]["qtr_avg"][q] for q in (1, 2, 3, 4)],
            "away_allowed": [dfn[away]["qtr_avg"][q] for q in (1, 2, 3, 4)],
            "home_scored": [off[home]["qtr_avg"][q] for q in (1, 2, 3, 4)],
            "home_allowed": [dfn[home]["qtr_avg"][q] for q in (1, 2, 3, 4)],
        },
        "luck": {
            "away_int_worthy": off[away]["int_worthy"],
            "away_ints": off[away]["ints"],
            "away_drop_pct": round(off[away]["drops"] / max(1, off[away]["pass_targets"]) * 100.0, 1),
            "home_int_worthy": off[home]["int_worthy"],
            "home_ints": off[home]["ints"],
            "home_drop_pct": round(off[home]["drops"] / max(1, off[home]["pass_targets"]) * 100.0, 1),
        },
        "injuries": {
            "away": ctx["injuries"].get(away, [])[:6],
            "home": ctx["injuries"].get(home, [])[:6],
        },
        "special_teams": {
            "away_grade": ranks["st_grade"][away],
            "away_rank": ranks["st_rank"][away],
            "home_grade": ranks["st_grade"][home],
            "home_rank": ranks["st_rank"][home],
        },
    }


def _hex_rgb(hx: str) -> tuple[int, int, int]:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _distinct_bar_colors(aw_c1: str, hm_c1: str, hm_c2: str) -> tuple[str, str]:
    r1, g1, b1 = _hex_rgb(aw_c1)
    r2, g2, b2 = _hex_rgb(hm_c1)
    dist = math.sqrt((r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2)
    return (aw_c1, hm_c2 if dist < 95 else hm_c1)


def _svg_field_compass(axis_deg: int, axis_label: str, wind_deg: int, wind_mph: float, sunset: str | None) -> str:
    short_axis = axis_label.replace(" FIELD", "")
    return (
        f'<svg width="184" height="86" viewBox="0 0 184 86" xmlns="http://www.w3.org/2000/svg">'
        f'<g transform="translate(46,44)">'
        f'<circle cx="0" cy="0" r="32" fill="#EFECE4" stroke="#B7B2A6" stroke-width="1"/>'
        f'<g transform="rotate({axis_deg})">'
        f'<rect x="-11" y="-23" width="22" height="46" rx="2" fill="#2E6B45" fill-opacity="0.22" stroke="#2E6B45" stroke-width="1.3"/>'
        f'<line x1="-11" y1="0" x2="11" y2="0" stroke="#2E6B45" stroke-width="1" stroke-dasharray="2,2"/>'
        f'</g>'
        f'<g transform="rotate({wind_deg})">'
        f'<line x1="0" y1="22" x2="0" y2="-20" stroke="#C93B2B" stroke-width="2.2"/>'
        f'<polygon points="0,-26 -4.5,-17 4.5,-17" fill="#C93B2B"/>'
        f'</g>'
        f'<text x="0" y="-34" text-anchor="middle" font-size="8" font-weight="700" fill="#5B616E">N</text>'
        f'</g>'
        f'<text x="90" y="26" font-size="9.5" font-weight="800" fill="#141820">{html.escape(short_axis)} AXIS</text>'
        f'<text x="90" y="42" font-size="9" font-weight="600" fill="#C93B2B">Wind {int(round(wind_mph))} mph {_deg_to_compass(wind_deg)}</text>'
        f'<text x="90" y="58" font-size="9" font-weight="600" fill="#5B616E">Sunset: {html.escape(sunset or "5:00 PM")}</text>'
        f'</svg>'
    )


def _svg_chaos_gauge(score: int, label: str) -> str:
    angle = -90 + (score / 100.0) * 180.0
    rad = math.radians(angle)
    r_in = 39.0
    r_out = 56.0
    x1 = 65 + r_in * math.sin(rad)
    y1 = 64 - r_in * math.cos(rad)
    x2 = 65 + r_out * math.sin(rad)
    y2 = 64 - r_out * math.cos(rad)
    col = "#C93B2B" if score >= 65 else ("#D99B26" if score >= 45 else "#1F7A5C")
    return (
        f'<svg width="130" height="84" viewBox="0 0 130 84" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M 17 64 A 48 48 0 0 1 113 64" fill="none" stroke="#E2DFD5" stroke-width="10" stroke-linecap="round"/>'
        f'<path d="M 17 64 A 48 48 0 0 1 49 19" fill="none" stroke="#1F7A5C" stroke-width="10" stroke-linecap="round"/>'
        f'<path d="M 52 18 A 48 48 0 0 1 78 18" fill="none" stroke="#D99B26" stroke-width="10"/>'
        f'<path d="M 81 19 A 48 48 0 0 1 113 64" fill="none" stroke="#C93B2B" stroke-width="10" stroke-linecap="round"/>'
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#141820" stroke-width="3.2" stroke-linecap="round"/>'
        f'<circle cx="{65 + 48 * math.sin(rad):.1f}" cy="{64 - 48 * math.cos(rad):.1f}" r="4.5" fill="#141820" stroke="#FFFFFF" stroke-width="1.5"/>'
        f'<text x="65" y="56" text-anchor="middle" font-size="20" font-weight="900" fill="{col}">{score}</text>'
        f'<text x="65" y="79" text-anchor="middle" font-size="9.5" font-weight="800" fill="{col}">{html.escape(label)}</text>'
        f'</svg>'
    )


def _svg_trench(tr: dict[str, Any]) -> str:
    # 7 lanes across 500x168 canvas
    xs = [38, 108, 178, 250, 322, 392, 462]
    parts = ['<svg width="100%" viewBox="0 0 500 168" xmlns="http://www.w3.org/2000/svg">']
    # Scrimmage line + OL anchors
    parts.append('<line x1="16" y1="84" x2="484" y2="84" stroke="#B7B2A6" stroke-width="1.5" stroke-dasharray="4,3"/>')
    anchors = [(73, "LT"), (143, "LG"), (250, "C"), (357, "RG"), (427, "RT")]
    for ax, al in anchors:
        parts.append(f'<circle cx="{ax}" cy="84" r="10.5" fill="#E36D32" stroke="#141820" stroke-width="1.2"/>')
        parts.append(f'<text x="{ax}" y="87.5" text-anchor="middle" font-size="8.5" font-weight="800" fill="#FFFFFF">{al}</text>')

    max_car = max(max([ln["off_car"] for ln in tr["lanes"]] + [ln["def_car"] for ln in tr["lanes"]]), 1)
    for x, ln in zip(xs, tr["lanes"]):
        d_col = lane_hex(ln["def_rank"])
        o_col = lane_hex(ln["off_rank"])
        d_w = 2.0 + 3.2 * (ln["def_car"] / max_car)
        o_w = 2.0 + 3.2 * (ln["off_car"] / max_car)
        # Lane top header
        parts.append(f'<text x="{x}" y="11" text-anchor="middle" font-size="8.5" font-weight="700" fill="#141820">{ln["label"]}</text>')
        parts.append(f'<rect x="{x - 16}" y="15" width="32" height="13" rx="3" fill="{d_col}"/>')
        parts.append(f'<text x="{x}" y="24.5" text-anchor="middle" font-size="8" font-weight="800" fill="#FFFFFF">{ordinal(ln["def_rank"])}</text>')
        parts.append(f'<text x="{x}" y="38" text-anchor="middle" font-size="8.5" font-weight="700" fill="#141820">{ln["def_ypc"]:.2f} y/c</text>')
        parts.append(f'<text x="{x}" y="47" text-anchor="middle" font-size="7.5" fill="#5B616E">{ln["def_car"]} car</text>')
        # Downward arrow (Defense stop)
        parts.append(f'<line x1="{x}" y1="51" x2="{x}" y2="71" stroke="{d_col}" stroke-width="{d_w:.1f}" stroke-linecap="round"/>')
        parts.append(f'<polygon points="{x},77 {x-4.5},69 {x+4.5},69" fill="{d_col}"/>')

        # Upward arrow (Offense run)
        parts.append(f'<line x1="{x}" y1="118" x2="{x}" y2="97" stroke="{o_col}" stroke-width="{o_w:.1f}" stroke-linecap="round"/>')
        parts.append(f'<polygon points="{x},91 {x-4.5},99 {x+4.5},99" fill="{o_col}"/>')
        parts.append(f'<text x="{x}" y="128" text-anchor="middle" font-size="7.5" fill="#5B616E">{ln["off_car"]} car</text>')
        parts.append(f'<text x="{x}" y="139" text-anchor="middle" font-size="8.5" font-weight="800" fill="{o_col}">{ln["off_ypc"]:.2f} y/c</text>')
        parts.append(f'<rect x="{x - 16}" y="144" width="32" height="13" rx="3" fill="{o_col}"/>')
        parts.append(f'<text x="{x}" y="153.5" text-anchor="middle" font-size="8" font-weight="800" fill="#FFFFFF">{ordinal(ln["off_rank"])}</text>')

    parts.append("</svg>")
    return "".join(parts)


def _svg_quarters(q: dict[str, list[float]], away: str, home: str, away_col: str, home_col: str) -> str:
    max_v = max([10.0] + q["away_scored"] + q["home_scored"])
    parts = ['<svg width="100%" viewBox="0 0 480 105" xmlns="http://www.w3.org/2000/svg">']
    xs = [55, 165, 275, 385]
    for idx, x in enumerate(xs):
        av = q["away_scored"][idx]
        hv = q["home_scored"][idx]
        ah = 56.0 * (av / max_v)
        hh = 56.0 * (hv / max_v)
        parts.append(f'<rect x="{x}" y="{76 - ah:.1f}" width="26" height="{ah:.1f}" rx="3" fill="{away_col}"/>')
        parts.append(f'<text x="{x + 13}" y="{72 - ah:.1f}" text-anchor="middle" font-size="9" font-weight="800" fill="#141820">{av:.1f}</text>')
        parts.append(f'<rect x="{x + 30}" y="{76 - hh:.1f}" width="26" height="{hh:.1f}" rx="3" fill="{home_col}"/>')
        parts.append(f'<text x="{x + 43}" y="{72 - hh:.1f}" text-anchor="middle" font-size="9" font-weight="800" fill="#141820">{hv:.1f}</text>')
        parts.append(f'<text x="{x + 28}" y="92" text-anchor="middle" font-size="10" font-weight="800" fill="#5B616E">Q{idx + 1}</text>')
    parts.append('<line x1="20" y1="76" x2="465" y2="76" stroke="#B7B2A6" stroke-width="1"/>')
    parts.append("</svg>")
    return "".join(parts)


def render_html(pkt: dict[str, Any]) -> str:
    aw = pkt["away"]
    hm = pkt["home"]
    aw_c1, aw_c2 = pkt["away_colors"]
    hm_c1, hm_c2 = pkt["home_colors"]
    wx = pkt["weather"]

    # Weather / Dome Top Strip
    if wx["is_dome"]:
        noise_z = pkt["hidden_edges"]["crowd_z"]
        weather_html = f"""
        <div class="env-strip dome-box">
          <div class="env-cell wide">
            <div class="kicker">DOME ENVIRONMENT</div>
            <div class="big-val">{html.escape(wx['roof_label'])}</div>
            <div class="sub-val">70 deg calm indoor turf - zero wind, zero rain, clean kicking conditions</div>
          </div>
          <div class="env-cell">
            <div class="kicker">ACOUSTICS & CROWD</div>
            <div class="big-val">Noise Index {pkt['hidden_edges']['crowd_noise_idx']:.2f}</div>
            <div class="sub-val">Disruption Z-Score {noise_z:+.2f} at {html.escape(pkt['hidden_edges']['crowd_stadium'])}</div>
          </div>
          <div class="env-cell">
            <div class="kicker">SCORING IMPACT</div>
            <div class="big-val">{html.escape(pkt['hidden_edges']['weather_impact'])}</div>
            <div class="sub-val">Fast track indoor scoring baseline</div>
          </div>
        </div>"""
    else:
        hour_cells = []
        for h in wx.get("hours", []):
            hour_cells.append(f"""
            <div class="wx-hour">
              <div class="wx-t">{html.escape(h['label'])}</div>
              <div class="wx-deg">{h['temp_f']}&deg;</div>
              <div class="wx-sub">{h['precip_pct']}% rain | {h['wind_mph']} mph {html.escape(h['wind_compass'])}</div>
            </div>""")
        twin_html = ""
        if pkt["weather_twin"]:
            twin_html = f"""
            <div class="wx-twin">
              <div class="kicker">WEATHER TWIN</div>
              <div class="twin-score">{html.escape(pkt['weather_twin']['matchup'])}</div>
              <div class="wx-sub">{html.escape(pkt['weather_twin']['meta'])}</div>
            </div>"""
        compass_svg = _svg_field_compass(
            pkt["field_axis"][0],
            pkt["field_axis"][1],
            wx["wind_dir_deg"],
            wx["wind_avg_mph"],
            wx["sunset_local"],
        )
        weather_html = f"""
        <div class="env-strip">
          <div class="wx-hours">{''.join(hour_cells)}</div>
          {twin_html}
          <div class="wx-compass">{compass_svg}</div>
        </div>"""

    def render_board_rows(rows_data: list[dict[str, Any]]) -> str:
        out = []
        for r in rows_data:
            abg, afg = rank_color(r["atk_rank"])
            dbg, dfg = rank_color(r["def_rank"])
            out.append(f"""
            <tr>
              <td class="val-l">{html.escape(r['atk_val'])}</td>
              <td class="rk-c"><span class="rk-pill" style="background:{abg};color:{afg}">{ordinal(r['atk_rank'])}</span></td>
              <td class="lbl-c">{html.escape(r['label'])}</td>
              <td class="rk-c"><span class="rk-pill" style="background:{dbg};color:{dfg}">{ordinal(r['def_rank'])}</span></td>
              <td class="val-r">{html.escape(r['def_val'])}</td>
            </tr>""")
        return "".join(out)

    def render_pr_box(pr: dict[str, Any]) -> str:
        pbg, pfg = rank_color(pr["press_rank"])
        sbg, sfg = rank_color(pr["def_sack_rank"])
        bbg, bfg = rank_color(pr["qb_blitz_rank"])
        obg, ofg = rank_color(pr["off_sack_rank"])
        return f"""
        <div class="card pr-card">
          <div class="card-head">{html.escape(pr['def'])} PASS RUSH vs. {html.escape(pr['atk'])} QB {html.escape(pr['qb_name'])}</div>
          <div class="pr-grid">
            <div class="pr-col">
              <div class="subhead">{html.escape(pr['def'])} DEFENSE</div>
              <div class="kv"><span>QB Hit + Sack Rate</span><b>{pr['press_pct']}% <span class="rk-mini" style="background:{pbg};color:{pfg}">{ordinal(pr['press_rank'])}</span></b></div>
              <div class="kv"><span>Heavy Blitz (5+)</span><b>{pr['blitz_pct']}%</b></div>
              <div class="kv"><span>Sack Rate Forced</span><b>{pr['def_sack_pct']}% <span class="rk-mini" style="background:{sbg};color:{sfg}">{ordinal(pr['def_sack_rank'])}</span></b></div>
              <div class="kv"><span>8-Man Run Box %</span><b>{pr['box8_pct']}%</b></div>
            </div>
            <div class="pr-col">
              <div class="subhead">{html.escape(pr['atk'])} PROTECTION & QB</div>
              <div class="kv"><span>QB vs Blitz Grade</span><b>{pr['qb_blitz_grade']}/100 <span class="rk-mini" style="background:{bbg};color:{bfg}">{ordinal(pr['qb_blitz_rank'])}</span></b></div>
              <div class="kv"><span>Sack Rate Allowed</span><b>{pr['off_sack_pct']}% <span class="rk-mini" style="background:{obg};color:{ofg}">{ordinal(pr['off_sack_rank'])}</span></b></div>
              <div class="kv"><span>Release Speed</span><b>{pr['ttt']:.2f}s</b></div>
              <div class="kv"><span>Motion | Play-Action</span><b>{pr['motion_pct']}% | {pr['pa_pct']}%</b></div>
            </div>
          </div>
          <div class="bar-cap">Pass Rushers Sent: Drop-8 {pr['drop8_pct']}% | Standard-4 {pr['four_pct']}% | Blitz 5+ {pr['blitz_pct']}%</div>
          <div class="rush-bar">
            <div style="width:{pr['drop8_pct']}%;background:#4B9475"></div>
            <div style="width:{pr['four_pct']}%;background:#7F8C99"></div>
            <div style="width:{pr['blitz_pct']}%;background:#C93B2B"></div>
          </div>
          <div class="edge-foot"><b>Playmaker Link:</b> {html.escape(pr['wr_name'])} ({pr['wr_sep']:.1f} yds open space) | {html.escape(pr['edge_note'])}</div>
        </div>"""

    aw_tr = pkt["away_trench"]
    hm_tr = pkt["home_trench"]
    _wk_label = int(pkt.get("week") or 13)
    aw_inj = ", ".join(f"{x['name']} ({x['pos']} - {x['status']})" for x in pkt["injuries"]["away"]) or f"Pending official Week {_wk_label} Wed report"
    hm_inj = ", ".join(f"{x['name']} ({x['pos']} - {x['status']})" for x in pkt["injuries"]["home"]) or f"Pending official Week {_wk_label} Wed report"
    st_abg, st_afg = rank_color(pkt["special_teams"]["away_rank"])
    st_hbg, st_hfg = rank_color(pkt["special_teams"]["home_rank"])

    he = pkt["hidden_edges"]
    q_aw_col, q_hm_col = _distinct_bar_colors(aw_c1, hm_c1, hm_c2)
    q_svg = _svg_quarters(pkt["quarters"], aw, hm, q_aw_col, q_hm_col)
    chaos_svg = _svg_chaos_gauge(pkt["chaos"]["score"], pkt["chaos"]["label"])

    body = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{html.escape(aw)} @ {html.escape(hm)} | GSE Game Blueprint</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1100px;
    background: #F7F5F0;
    color: #141820;
    font-family: "Segoe UI", Arial, sans-serif;
    padding: 18px 22px 16px 22px;
    -webkit-font-smoothing: antialiased;
  }}
  .top-tag {{ display:flex; justify-content:space-between; align-items:center; font-size:10.5px; font-weight:800; letter-spacing:0.8px; color:#5B616E; margin-bottom:8px; }}
  .pills {{ display:flex; gap:6px; }}
  .pill {{ background:#141820; color:#F7F5F0; padding:3px 9px; border-radius:999px; font-size:10px; font-weight:800; }}
  .pill.alt {{ background:#284664; }}
  .hero {{ display:grid; grid-template-columns:1fr auto 1fr; align-items:center; gap:14px; border-bottom:2px solid #D9D4C7; padding-bottom:10px; }}
  .team-blk {{ display:flex; flex-direction:column; gap:3px; }}
  .team-blk.right {{ text-align:right; align-items:flex-end; }}
  .team-city {{ font-size:12px; font-weight:800; letter-spacing:1.6px; text-transform:uppercase; }}
  .team-nick {{ font-size:34px; font-weight:900; line-height:1; letter-spacing:-0.5px; }}
  .team-meta {{ font-size:11.5px; font-weight:700; color:#4A505C; margin-top:2px; }}
  .vs-mid {{ text-align:center; }}
  .vs-at {{ font-size:20px; font-weight:900; color:#5B616E; }}
  .date-sub {{ font-size:11.5px; font-weight:700; color:#141820; text-align:center; margin-top:6px; }}
  .h2h-sub {{ font-size:10.5px; color:#5B616E; text-align:center; margin-bottom:10px; }}

  .env-strip {{ display:flex; align-items:center; gap:10px; background:#FFFFFF; border:1px solid #DCD7CA; border-radius:8px; padding:8px 12px; margin-bottom:10px; }}
  .dome-box {{ justify-content:space-between; }}
  .env-cell {{ flex:1; border-left:1px solid #E8E4DA; padding-left:12px; }}
  .env-cell:first-child {{ border-left:none; padding-left:0; flex:1.5; }}
  .wx-hours {{ display:flex; flex:1; gap:6px; }}
  .wx-hour {{ flex:1; background:#F9F7F2; border:1px solid #E5E0D5; border-radius:6px; padding:6px 7px; text-align:center; }}
  .wx-t {{ font-size:10px; font-weight:800; color:#5B616E; }}
  .wx-deg {{ font-size:18px; font-weight:900; color:#141820; margin:1px 0; }}
  .wx-sub {{ font-size:9.2px; font-weight:600; color:#5B616E; }}
  .wx-twin {{ width:155px; border-left:1px solid #E5E0D5; padding-left:10px; }}
  .twin-score {{ font-size:12.5px; font-weight:900; color:#141820; margin:2px 0; }}
  .kicker {{ font-size:9px; font-weight:800; letter-spacing:0.7px; color:#5B616E; text-transform:uppercase; }}
  .big-val {{ font-size:13.5px; font-weight:900; color:#141820; margin:2px 0; }}
  .sub-val {{ font-size:10px; color:#5B616E; font-weight:600; }}

  .hidden-strip {{ display:grid; grid-template-columns:repeat(4, 1fr); gap:8px; margin-bottom:10px; }}
  .h-card {{ background:#FFFFFF; border:1px solid #DCD7CA; border-radius:7px; padding:7px 10px; }}
  .h-val {{ font-size:11.5px; font-weight:800; color:#141820; margin-top:2px; }}
  .h-sub {{ font-size:9.5px; color:#5B616E; margin-top:1px; }}

  .intel-band {{ display:grid; grid-template-columns:150px 1fr 1fr; gap:10px; background:#FFFFFF; border:1.5px solid #141820; border-radius:8px; padding:10px 12px; margin-bottom:10px; align-items:center; }}
  .chaos-box {{ text-align:center; border-right:1px solid #E5E0D5; padding-right:10px; }}
  .intel-col {{ padding:0 6px; }}
  .intel-col h4 {{ font-size:10.5px; font-weight:900; letter-spacing:0.6px; text-transform:uppercase; color:#141820; margin-bottom:5px; }}
  .intel-col ul {{ padding-left:14px; font-size:10.5px; line-height:1.38; color:#232933; }}
  .intel-col li {{ margin-bottom:3px; }}

  .boards-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-bottom:10px; }}
  .board-card {{ background:#FFFFFF; border:1px solid #DCD7CA; border-radius:8px; overflow:hidden; }}
  .board-hdr {{ display:flex; justify-content:space-between; align-items:center; padding:6px 10px; font-size:11.5px; font-weight:900; background:#EFECE4; border-bottom:1px solid #DCD7CA; }}
  table.stat-tbl {{ width:100%; border-collapse:collapse; font-size:11px; }}
  table.stat-tbl td {{ padding:4.5px 8px; border-bottom:1px solid #F0EDE5; }}
  table.stat-tbl tr:last-child td {{ border-bottom:none; }}
  .val-l {{ font-weight:800; width:64px; font-variant-numeric:tabular-nums; }}
  .val-r {{ font-weight:800; width:64px; text-align:right; font-variant-numeric:tabular-nums; }}
  .rk-c {{ width:46px; text-align:center; }}
  .lbl-c {{ text-align:center; font-weight:700; color:#444A54; }}
  .rk-pill {{ display:inline-block; padding:1.5px 6px; border-radius:4px; font-size:9.5px; font-weight:800; min-width:34px; text-align:center; }}
  .rk-mini {{ display:inline-block; padding:1px 5px; border-radius:3px; font-size:9px; font-weight:800; margin-left:3px; }}

  .mid-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-bottom:10px; }}
  .card {{ background:#FFFFFF; border:1px solid #DCD7CA; border-radius:8px; padding:9px 11px; }}
  .card-head {{ display:flex; justify-content:space-between; align-items:center; font-size:11px; font-weight:900; border-bottom:1px solid #EAE5D9; padding-bottom:5px; margin-bottom:6px; }}
  .target-badge {{ background:#F7E5B7; color:#5C3D00; padding:2px 7px; border-radius:4px; font-size:9px; font-weight:800; }}
  .pr-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; }}
  .subhead {{ font-size:9.5px; font-weight:800; color:#5B616E; margin-bottom:4px; }}
  .kv {{ display:flex; justify-content:space-between; font-size:10.5px; padding:2px 0; }}
  .bar-cap {{ font-size:9.2px; font-weight:700; color:#5B616E; margin-top:7px; margin-bottom:3px; }}
  .rush-bar {{ display:flex; height:10px; border-radius:5px; overflow:hidden; gap:1px; }}
  .edge-foot {{ font-size:10px; font-weight:700; color:#1F7A5C; margin-top:6px; }}

  .bot-grid {{ display:grid; grid-template-columns:1.1fr 1fr; gap:10px; margin-bottom:10px; }}
  .luck-row {{ display:flex; justify-content:space-between; font-size:10.5px; padding:4px 0; border-bottom:1px solid #F0EDE5; }}
  .inj-txt {{ font-size:10px; color:#333944; margin-top:4px; line-height:1.35; }}

  .st-bar {{ display:flex; justify-content:space-between; align-items:center; background:#FFFFFF; border:1px solid #DCD7CA; border-radius:7px; padding:6px 14px; font-size:11.5px; font-weight:800; margin-bottom:8px; }}
  .footer {{ display:flex; justify-content:space-between; font-size:9.5px; color:#5B616E; font-weight:700; border-top:1px solid #DCD7CA; padding-top:6px; }}
</style>
</head>
<body>
  <div class="top-tag">
    <span>GALAXY SPORTS EDGE | GAME INTELLIGENCE BLUEPRINT</span>
    <div class="pills">
      <span class="pill">{html.escape(pkt['archetype'])}</span>
      <span class="pill alt">{html.escape(pkt['tempo_label'])}</span>
      <span class="pill alt">{html.escape(aw)} {html.escape(pkt['away_l4'])}</span>
      <span class="pill alt">{html.escape(hm)} {html.escape(pkt['home_l4'])}</span>
    </div>
  </div>

  <div class="hero">
    <div class="team-blk">
      <div class="team-city" style="color:{aw_c1}">{html.escape(' '.join(pkt['away_name'].split()[:-1]))}</div>
      <div class="team-nick" style="color:{aw_c1}">{html.escape(pkt['away_name'].split()[-1])}</div>
      <div class="team-meta">{html.escape(pkt['away_record'])} | Attack {pkt['away_off_grade']}/100 | Defense {pkt['away_def_grade']}/100</div>
    </div>
    <div class="vs-mid">
      <div class="vs-at">@</div>
    </div>
    <div class="team-blk right">
      <div class="team-city" style="color:{hm_c1}">{html.escape(' '.join(pkt['home_name'].split()[:-1]))}</div>
      <div class="team-nick" style="color:{hm_c1}">{html.escape(pkt['home_name'].split()[-1])}</div>
      <div class="team-meta">{html.escape(pkt['home_record'])} | Attack {pkt['home_off_grade']}/100 | Defense {pkt['home_def_grade']}/100</div>
    </div>
  </div>
  <div class="date-sub">{html.escape(pkt['date_line'])}</div>
  <div class="h2h-sub">{html.escape(pkt['h2h'])}</div>

  {weather_html}

  <div class="hidden-strip">
    <div class="h-card">
      <div class="kicker">CROWD & VENUE</div>
      <div class="h-val">Noise {he['crowd_noise_idx']:.2f} (Z {he['crowd_z']:+.2f})</div>
      <div class="h-sub">{html.escape(he['crowd_stadium'])}</div>
    </div>
    <div class="h-card">
      <div class="kicker">COACH CLOCK IQ</div>
      <div class="h-val">{html.escape(aw)} {he['away_clock']['iq']}/100 vs {html.escape(hm)} {he['home_clock']['iq']}/100</div>
      <div class="h-sub">{html.escape(he['away_clock']['coach'])} (#{he['away_clock']['rank']}) vs {html.escape(he['home_clock']['coach'])} (#{he['home_clock']['rank']})</div>
    </div>
    <div class="h-card">
      <div class="kicker">HEALTHY PAYROLL ON FIELD</div>
      <div class="h-val">{html.escape(aw)} {he['away_paid']['on_field_pct']:.0f}% vs {html.escape(hm)} {he['home_paid']['on_field_pct']:.0f}%</div>
      <div class="h-sub">IR Burden: {html.escape(aw)} ${he['away_paid']['ir_cap_m']}M | {html.escape(hm)} ${he['home_paid']['ir_cap_m']}M</div>
    </div>
    <div class="h-card">
      <div class="kicker">WEATHER SCORING EFFECT</div>
      <div class="h-val">{html.escape(he['weather_impact'].split('(')[0].strip())}</div>
      <div class="h-sub">{html.escape(he['weather_impact'])}</div>
    </div>
  </div>

  <div class="intel-band">
    <div class="chaos-box">
      <div class="kicker">CHAOS VOLATILITY</div>
      {chaos_svg}
    </div>
    <div class="intel-col">
      <h4>How This Game Plays Out</h4>
      <ul>{''.join(f'<li>{html.escape(b)}</li>' for b in pkt['story_bullets'])}</ul>
    </div>
    <div class="intel-col" style="border-left:1px solid #E5E0D5;padding-left:12px;">
      <h4>What Flips This Matchup</h4>
      <ul>{''.join(f'<li>{html.escape(b)}</li>' for b in pkt['flip_triggers'])}</ul>
    </div>
  </div>

  <div class="boards-grid">
    <div class="board-card">
      <div class="board-hdr"><span style="color:{aw_c1}">{html.escape(aw)} ATTACK</span><span>MATCHUP RANK</span><span style="color:{hm_c1}">{html.escape(hm)} DEFENSE</span></div>
      <table class="stat-tbl">{render_board_rows(pkt['away_atk_board'])}</table>
    </div>
    <div class="board-card">
      <div class="board-hdr"><span style="color:{hm_c1}">{html.escape(hm)} ATTACK</span><span>MATCHUP RANK</span><span style="color:{aw_c1}">{html.escape(aw)} DEFENSE</span></div>
      <table class="stat-tbl">{render_board_rows(pkt['home_atk_board'])}</table>
    </div>
  </div>

  <div class="mid-grid">
    <div class="card">
      <div class="card-head">
        <span>{html.escape(aw)} RUN ATTACK vs. {html.escape(hm)} RUN STOP</span>
        <span class="target-badge">BEST LANE: {html.escape(aw_tr['target_lane'] or 'Balanced')}</span>
      </div>
      {_svg_trench(aw_tr)}
    </div>
    {render_pr_box(pkt['away_pass_rush'])}
  </div>

  <div class="mid-grid">
    <div class="card">
      <div class="card-head">
        <span>{html.escape(hm)} RUN ATTACK vs. {html.escape(aw)} RUN STOP</span>
        <span class="target-badge">BEST LANE: {html.escape(hm_tr['target_lane'] or 'Balanced')}</span>
      </div>
      {_svg_trench(hm_tr)}
    </div>
    {render_pr_box(pkt['home_pass_rush'])}
  </div>

  <div class="bot-grid">
    <div class="card">
      <div class="card-head">
        <span>4-QUARTER SCORING PULSE (AVG PTS / QTR)</span>
        <span style="font-size:10px;font-weight:800;"><span style="color:{q_aw_col}">&#9632; {html.escape(aw)}</span> &nbsp; <span style="color:{q_hm_col}">&#9632; {html.escape(hm)}</span></span>
      </div>
      {q_svg}
    </div>
    <div class="card">
      <div class="card-head"><span>TURNOVER LUCK, DROPS & INJURY WATCH</span></div>
      <div class="luck-row"><span><b>{html.escape(aw)}</b> Risky Throws vs Actual INTs:</span><b>{pkt['luck']['away_int_worthy']} risky / {pkt['luck']['away_ints']} INTs | Drops {pkt['luck']['away_drop_pct']}%</b></div>
      <div class="luck-row"><span><b>{html.escape(hm)}</b> Risky Throws vs Actual INTs:</span><b>{pkt['luck']['home_int_worthy']} risky / {pkt['luck']['home_ints']} INTs | Drops {pkt['luck']['home_drop_pct']}%</b></div>
      <div class="inj-txt"><b>{html.escape(aw)} Status:</b> {html.escape(aw_inj)}</div>
      <div class="inj-txt"><b>{html.escape(hm)} Status:</b> {html.escape(hm_inj)}</div>
    </div>
  </div>

  <div class="st-bar">
    <span>{html.escape(aw)} {pkt['special_teams']['away_grade']}/100 <span class="rk-pill" style="background:{st_abg};color:{st_afg}">{ordinal(pkt['special_teams']['away_rank'])}</span></span>
    <span>SPECIAL TEAMS & KICKING UNIT</span>
    <span><span class="rk-pill" style="background:{st_hbg};color:{st_hfg}">{ordinal(pkt['special_teams']['home_rank'])}</span> {pkt['special_teams']['home_grade']}/100 {html.escape(hm)}</span>
  </div>

  <div class="footer">
    <span>2026 Regular Season through Week {pkt['max_week']} | Zero-Jargon Matchup Blueprint | Sources: nflfastR, FTN Charting, Next Gen Stats, Open-Meteo</span>
    <span>Official sides, totals & props are member-gated at galaxysportsedge.com/packages</span>
  </div>
</body>
</html>"""
    return clean_ascii(body)


def render_png(html_path: Path, png_path: Path) -> None:
    from playwright.sync_api import sync_playwright

    chrome_candidates = [
        None,
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    uri = html_path.resolve().as_uri()
    with sync_playwright() as p:
        browser = None
        last_err = None
        for exe in chrome_candidates:
            try:
                if exe is None:
                    browser = p.chromium.launch(headless=True)
                elif Path(exe).is_file():
                    browser = p.chromium.launch(headless=True, executable_path=exe)
                if browser is not None:
                    break
            except Exception as exc:
                last_err = exc
        if browser is None:
            raise RuntimeError(f"Could not launch Chromium/Chrome/Edge: {last_err}")
        try:
            page = browser.new_page(viewport={"width": 1100, "height": 1200}, device_scale_factor=2)
            page.goto(uri, wait_until="load")
            page.wait_for_timeout(150)
            png_path.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(png_path), full_page=True)
        finally:
            browser.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="GSE 10x Plain-English Game Blueprint Generator")
    ap.add_argument("--week", type=int, default=13)
    ap.add_argument("--game", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--png-games", default="")
    ap.add_argument("--all-png", action="store_true")
    ap.add_argument("--out-dir", default="reports/game-blueprints/week13")
    args = ap.parse_args(argv)

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = WT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    ctx = build_all_team_metrics(target_week=args.week)
    week_games = [
        g for g in ctx["sched_2026"]
        if int(g.get("week") or 0) == args.week
    ]
    week_games.sort(key=lambda g: (str(g.get("gameday")), str(g.get("gametime") or ""), str(g.get("game_id"))))

    selected_ids = set(args.game)
    if args.all or not selected_ids:
        target_games = week_games
    else:
        target_games = [g for g in week_games if g["game_id"] in selected_ids]

    png_set = {x.strip() for x in args.png_games.split(",") if x.strip()}
    if args.all_png:
        png_set = {g["game_id"] for g in target_games}

    summary = []
    for g in target_games:
        gid = str(g["game_id"])
        pkt = build_game_packet(g, ctx)
        json_p = out_dir / f"{gid}_blueprint.json"
        html_p = out_dir / f"{gid}_blueprint.html"
        json_p.write_text(json.dumps(pkt, indent=2, ensure_ascii=True), encoding="ascii")
        html_str = render_html(pkt)
        html_p.write_text(html_str, encoding="utf-8")

        png_out = None
        if gid in png_set:
            png_p = out_dir / f"{gid}_blueprint.png"
            render_png(html_p, png_p)
            png_out = png_p.name

        summary.append({
            "game_id": gid,
            "matchup": f"{pkt['away']} @ {pkt['home']}",
            "chaos": pkt["chaos"],
            "archetype": pkt["archetype"],
            "png": png_out,
        })

    print(json.dumps({"week": args.week, "generated": len(summary), "games": summary}, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
