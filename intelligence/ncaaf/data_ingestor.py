"""
Live and 2026 Season-to-Date NCAAF / FBS Data Harvester (Free-First, Zero Mocks).

Sources:
  1. ESPN Public CFB Scoreboard (`groups=80` FBS, weeks 1..14 + live slate date)
  2. Action Network Public NCAAF Scoreboard (`book_id=15` Pinnacle + US soft books + real % ticket/money splits)
  3. ESPN Team Season Statistics (`/teams/{id}/statistics`) & Event Summary (`pickcenter`, `predictor`, `news`, `venue`)
  4. Open-Meteo Geocoding + Hourly Weather & Elevation API at exact kickoff hour
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FBS_DATA_PATH = REPO_ROOT / "data" / "ncaaf" / "fbs_games_2026_live.json"

_UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
}

_INJURY_KEYWORDS = (
    "out for season",
    "ruled out",
    "will not play",
    "doubtful",
    "questionable",
    "torn acl",
    "backup qb",
    "starting qb",
    "concussion",
    "transfer portal",
    "opt out",
    "opted out",
    "interim coach",
    "fired",
    "suspended",
    "ankle injury",
    "shoulder injury",
)

_HIGH_ALT_CITIES_FT = {
    ("LARAMIE", "WY"): 7220.0,
    ("AIR FORCE ACADEMY", "CO"): 6621.0,
    ("BOULDER", "CO"): 5430.0,
    ("FORT COLLINS", "CO"): 5003.0,
    ("ALBUQUERQUE", "NM"): 5100.0,
    ("PROVO", "UT"): 4649.0,
    ("LOGAN", "UT"): 4775.0,
    ("SALT LAKE CITY", "UT"): 4657.0,
    ("RENO", "NV"): 4610.0,
    ("EL PASO", "TX"): 3740.0,
    ("BOONE", "NC"): 3333.0,
    ("LAS CRUCES", "NM"): 3900.0,
}

_ABBR_ALIASES = {
    "CONN": "UCONN",
    "MASS": "UMASS",
    "ULL": "UL",
    "LOU": "LOU",
    "LVILLE": "LOU",
    "MIAMI": "MIA",
    "SMU": "SMU",
    "SAM": "SHSU",
    "APSU": "APSU",
    "OKST": "OKST",
    "UTSA": "UTSA",
    "UTEP": "UTEP",
    "NMSU": "NMSU",
    "JAXST": "JVST",
    "JST": "JVST",
    "KENN": "KENN",
    "APP": "APP",
    "CCAR": "CCU",
    "GAST": "GAST",
    "GASO": "GASO",
    "SJSU": "SJSU",
    "SDSU": "SDSU",
    "FRES": "FRES",
    "HAW": "HAW",
    "SALA": "USA",
    "ULM": "ULM",
    "USM": "USM",
    "ODU": "ODU",
    "FAU": "FAU",
    "FIU": "FIU",
    "ECU": "ECU",
    "WKU": "WKU",
    "MTU": "MTSU",
    "MTSU": "MTSU",
    "CMU": "CMU",
    "EMU": "EMU",
    "WMU": "WMU",
    "BGSU": "BGSU",
    "NIU": "NIU",
    "KENT": "KENT",
    "TOL": "TOL",
    "OHIO": "OHIO",
    "BUFF": "BUFF",
    "BALL": "BALL",
    "AKR": "AKR",
}


def _fetch_json(url: str, timeout: int = 12) -> Optional[Dict[str, Any]]:
    try:
        req = urllib.request.Request(url, headers=_UA)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _norm_abbr(abbr: str) -> str:
    a = re.sub(r"[^A-Z0-9]", "", str(abbr or "").upper())
    return _ABBR_ALIASES.get(a, a)


def _norm_name(name: str) -> str:
    s = re.sub(r"[^a-z0-9 ]+", " ", str(name or "").lower())
    return " ".join(s.split())


def _parse_int_score(raw: Any) -> Optional[int]:
    try:
        if raw is None or raw == "":
            return None
        return int(float(raw))
    except Exception:
        return None


def _parse_float(raw: Any) -> Optional[float]:
    try:
        if raw is None or raw == "":
            return None
        val = float(raw)
        return val if val == val else None
    except Exception:
        return None


def _parse_record_wins_losses(records: Any) -> Tuple[int, int]:
    if not isinstance(records, list):
        return 0, 0
    for rec in records:
        if rec.get("name") in ("overall", "Total", None) or rec.get("type") == "total":
            summary = str(rec.get("summary") or "")
            m = re.match(r"^\s*(\d+)-(\d+)", summary)
            if m:
                return int(m.group(1)), int(m.group(2))
    return 0, 0


def _extract_espn_game(ev: Dict[str, Any], default_week: int) -> Optional[Dict[str, Any]]:
    comps = ev.get("competitions") or []
    if not comps:
        return None
    comp = comps[0]
    competitors = comp.get("competitors") or []
    if len(competitors) < 2:
        return None
    away = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])
    home = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])

    away_team = away.get("team") or {}
    home_team = home.get("team") or {}
    status_type = (ev.get("status") or {}).get("type") or {}
    completed = bool(status_type.get("completed", False))
    status_name = str(status_type.get("name") or "")

    venue = comp.get("venue") or {}
    addr = venue.get("address") or {}
    odds_list = comp.get("odds") or []
    odds0 = odds_list[0] if odds_list and isinstance(odds_list[0], dict) else {}

    aw_w, aw_l = _parse_record_wins_losses(away.get("records"))
    hm_w, hm_l = _parse_record_wins_losses(home.get("records"))

    week_obj = ev.get("week") or {}
    week_num = int(week_obj.get("number") or default_week)
    away_rank = (away.get("curatedRank") or {}).get("current")
    home_rank = (home.get("curatedRank") or {}).get("current")

    return {
        "game_id": str(ev.get("id") or ""),
        "week": week_num,
        "date_utc": str(ev.get("date") or ""),
        "short_name": str(ev.get("shortName") or ""),
        "status": status_name,
        "completed": completed,
        "neutral_site": bool(comp.get("neutralSite", False)),
        "conference_competition": bool(comp.get("conferenceCompetition", False)),
        "away_id": str(away_team.get("id") or ""),
        "away_abbr": _norm_abbr(away_team.get("abbreviation") or ""),
        "away_name": str(away_team.get("displayName") or away_team.get("name") or ""),
        "away_conference_id": str(away_team.get("conferenceId") or ""),
        "away_rank": int(away_rank) if isinstance(away_rank, int) and 1 <= away_rank <= 25 else None,
        "away_wins": aw_w,
        "away_losses": aw_l,
        "away_score": _parse_int_score(away.get("score")),
        "home_id": str(home_team.get("id") or ""),
        "home_abbr": _norm_abbr(home_team.get("abbreviation") or ""),
        "home_name": str(home_team.get("displayName") or home_team.get("name") or ""),
        "home_conference_id": str(home_team.get("conferenceId") or ""),
        "home_rank": int(home_rank) if isinstance(home_rank, int) and 1 <= home_rank <= 25 else None,
        "home_wins": hm_w,
        "home_losses": hm_l,
        "home_score": _parse_int_score(home.get("score")),
        "venue_name": str(venue.get("fullName") or ""),
        "city": str(addr.get("city") or ""),
        "state": str(addr.get("state") or ""),
        "indoor": bool(venue.get("indoor", False)),
        "espn_odds": {
            "details": str(odds0.get("details") or ""),
            "spread": _parse_float(odds0.get("spread")),
            "over_under": _parse_float(odds0.get("overUnder")),
            "provider": str((odds0.get("provider") or {}).get("name") or ""),
        },
    }


def _fetch_espn_team_stats(team_id: str) -> Tuple[str, Dict[str, Any]]:
    if not team_id:
        return team_id, {}
    data = _fetch_json(
        f"https://site.api.espn.com/apis/site/v2/sports/football/college-football/teams/{team_id}/statistics",
        timeout=10,
    )
    if not data:
        return team_id, {}
    cats = ((data.get("results") or {}).get("stats") or {}).get("categories") or []
    flat: Dict[str, float] = {}
    for cat in cats:
        cname = str(cat.get("name") or "")
        for st in cat.get("stats") or []:
            sname = str(st.get("name") or "")
            val = _parse_float(st.get("value"))
            if val is not None:
                flat[f"{cname}.{sname}"] = val
    gp = max(1.0, flat.get("general.gamesPlayed") or flat.get("miscellaneous.gamesPlayed") or 10.0)
    # Derive normalized per-game / per-play metrics
    pass_att = flat.get("passing.passingAttempts") or 0.0
    pass_yds = flat.get("passing.passingYards") or 0.0
    pass_comp_pct = flat.get("passing.completionPct") or 0.0
    rush_att = flat.get("rushing.rushingAttempts") or 0.0
    rush_yds = flat.get("rushing.rushingYards") or 0.0
    total_plays = max(1.0, flat.get("passing.totalOffensivePlays") or (pass_att + rush_att) or 65.0 * gp)
    total_yds = flat.get("passing.totalYards") or (pass_yds + rush_yds)
    sacks_made = flat.get("defensive.sacks") or 0.0
    sacks_allowed = flat.get("passing.sacks") or 0.0
    ints_thrown = flat.get("passing.interceptions") or 0.0
    fumbles_lost = flat.get("general.fumblesLost") or 0.0
    ints_forced = flat.get("defensiveInterceptions.interceptions") or 0.0
    fumbles_rec = flat.get("defensive.fumblesRecovered") or flat.get("general.fumblesRecovered") or 0.0
    rz_pct = flat.get("miscellaneous.redzoneScoringPct") or 0.0
    third_pct = flat.get("miscellaneous.thirdDownConvPct") or 0.0
    pts_for = flat.get("scoring.totalPoints") or 0.0
    return team_id, {
        "games_played_stat": gp,
        "plays_per_game": round(total_plays / gp, 2),
        "yards_per_play": round(total_yds / total_plays, 3),
        "pass_ypa": round(pass_yds / max(1.0, pass_att), 3),
        "completion_pct": round(pass_comp_pct, 2),
        "rush_ypc": round(rush_yds / max(1.0, rush_att), 3),
        "pass_rate": round(pass_att / total_plays, 4),
        "sacks_made_per_game": round(sacks_made / gp, 3),
        "sacks_allowed_per_game": round(sacks_allowed / gp, 3),
        "turnovers_committed_per_game": round((ints_thrown + fumbles_lost) / gp, 3),
        "turnovers_forced_per_game": round((ints_forced + fumbles_rec) / gp, 3),
        "redzone_scoring_pct": round(rz_pct, 2),
        "third_down_conv_pct": round(third_pct, 2),
        "stat_ppg": round(pts_for / gp, 2),
    }


def _fetch_espn_game_summary(game_id: str) -> Tuple[str, Dict[str, Any]]:
    data = _fetch_json(
        f"https://site.api.espn.com/apis/site/v2/sports/football/college-football/summary?event={game_id}",
        timeout=10,
    )
    if not data:
        return game_id, {}
    news_hits: List[str] = []
    for art in (data.get("news") or {}).get("articles") or []:
        text = f"{art.get('headline', '')} {art.get('description', '')}".strip()
        low = text.lower()
        for kw in _INJURY_KEYWORDS:
            if kw in low:
                news_hits.append(f"[{kw}] {art.get('headline', '')[:120]}")
                break

    pickcenter = data.get("pickcenter") or []
    dk = pickcenter[0] if pickcenter and isinstance(pickcenter[0], dict) else {}
    away_dk = dk.get("awayTeamOdds") or {}
    home_dk = dk.get("homeTeamOdds") or {}

    pred = data.get("predictor") or {}
    home_pred_prob = _parse_float(((pred.get("homeTeam") or {}).get("gameProjection")))
    if home_pred_prob is not None and home_pred_prob > 1.0:
        home_pred_prob /= 100.0

    venue_info = (data.get("gameInfo") or {}).get("venue") or {}
    return game_id, {
        "dk_spread_home": _parse_float(dk.get("spread")),
        "dk_total": _parse_float(dk.get("overUnder")),
        "dk_over_odds": _parse_float(dk.get("overOdds")),
        "dk_under_odds": _parse_float(dk.get("underOdds")),
        "dk_home_spread_odds": _parse_float(home_dk.get("spreadOdds")),
        "dk_away_spread_odds": _parse_float(away_dk.get("spreadOdds")),
        "dk_home_ml": _parse_float(home_dk.get("moneyLine")),
        "dk_away_ml": _parse_float(away_dk.get("moneyLine")),
        "espn_predictor_home_wp": round(home_pred_prob, 4) if home_pred_prob is not None else None,
        "grass": venue_info.get("grass"),
        "indoor": venue_info.get("indoor"),
        "injury_news_flags": news_hits[:8],
    }


def _parse_action_network_games(an_json: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not an_json:
        return []
    out: List[Dict[str, Any]] = []
    for g in an_json.get("games") or []:
        teams = g.get("teams") or []
        if len(teams) < 2:
            continue
        # Action Network teams order matches away/home or uses id against top-level away_team_id/home_team_id
        t_by_id = {t.get("id"): t for t in teams if isinstance(t, dict) and t.get("id") is not None}
        markets = g.get("markets") or {}
        spread_rows_by_book: Dict[str, Dict[str, Any]] = {}
        total_rows_by_book: Dict[str, Dict[str, Any]] = {}
        ml_rows_by_book: Dict[str, Dict[str, Any]] = {}
        away_tid = g.get("away_team_id")
        home_tid = g.get("home_team_id")

        for book_id, bm in markets.items():
            ev_mk = (bm or {}).get("event") or {}
            for row in ev_mk.get("spread") or []:
                side = row.get("side")
                tid = row.get("team_id")
                if not away_tid and side == "away" and tid:
                    away_tid = tid
                elif not home_tid and side == "home" and tid:
                    home_tid = tid
                entry = spread_rows_by_book.setdefault(str(book_id), {})
                bi = row.get("bet_info") or {}
                entry[side] = {
                    "line": _parse_float(row.get("value")),
                    "odds": _parse_float(row.get("odds")),
                    "tickets_pct": _parse_float((bi.get("tickets") or {}).get("percent")),
                    "money_pct": _parse_float((bi.get("money") or {}).get("percent")),
                }
            for row in ev_mk.get("total") or []:
                side = row.get("side")
                entry = total_rows_by_book.setdefault(str(book_id), {})
                bi = row.get("bet_info") or {}
                entry[side] = {
                    "line": _parse_float(row.get("value")),
                    "odds": _parse_float(row.get("odds")),
                    "tickets_pct": _parse_float((bi.get("tickets") or {}).get("percent")),
                    "money_pct": _parse_float((bi.get("money") or {}).get("percent")),
                }
            for row in ev_mk.get("moneyline") or []:
                side = row.get("side")
                entry = ml_rows_by_book.setdefault(str(book_id), {})
                bi = row.get("bet_info") or {}
                entry[side] = {
                    "odds": _parse_float(row.get("odds")),
                    "tickets_pct": _parse_float((bi.get("tickets") or {}).get("percent")),
                    "money_pct": _parse_float((bi.get("money") or {}).get("percent")),
                }

        away_t = t_by_id.get(away_tid) or teams[1]
        home_t = t_by_id.get(home_tid) or teams[0]
        out.append({
            "an_game_id": g.get("id"),
            "status": g.get("status"),
            "start_time": g.get("start_time"),
            "away_abbr": _norm_abbr(away_t.get("abbr") or ""),
            "home_abbr": _norm_abbr(home_t.get("abbr") or ""),
            "away_name": _norm_name(away_t.get("full_name") or away_t.get("display_name") or ""),
            "home_name": _norm_name(home_t.get("full_name") or home_t.get("display_name") or ""),
            "away_display": _norm_name(away_t.get("display_name") or ""),
            "home_display": _norm_name(home_t.get("display_name") or ""),
            "books_count": len(markets),
            "spread_by_book": spread_rows_by_book,
            "total_by_book": total_rows_by_book,
            "ml_by_book": ml_rows_by_book,
        })
    return out


def _match_an_game(espn_g: Dict[str, Any], an_games: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    e_aw_abbr = _norm_abbr(espn_g["away_abbr"])
    e_hm_abbr = _norm_abbr(espn_g["home_abbr"])
    e_aw_name = _norm_name(espn_g["away_name"])
    e_hm_name = _norm_name(espn_g["home_name"])
    e_aw_words = set(e_aw_name.split()) - {"state", "university", "of", "the"}
    e_hm_words = set(e_hm_name.split()) - {"state", "university", "of", "the"}
    for ag in an_games:
        if ag["away_abbr"] == e_aw_abbr and ag["home_abbr"] == e_hm_abbr:
            return ag
        if (ag["away_abbr"] == e_hm_abbr and ag["home_abbr"] == e_aw_abbr) and e_aw_abbr and e_hm_abbr:
            # Guard swapped order in AN team array
            continue
        if ag["away_name"] and ag["home_name"]:
            aw_tok = ag["away_name"].split()[0]
            hm_tok = ag["home_name"].split()[0]
            if aw_tok in e_aw_name and hm_tok in e_hm_name:
                return ag
            a_aw_words = set((ag.get("away_display") or ag["away_name"]).split()) - {"state", "university", "of", "the"}
            a_hm_words = set((ag.get("home_display") or ag["home_name"]).split()) - {"state", "university", "of", "the"}
            if (e_aw_words & a_aw_words) and (e_hm_words & a_hm_words):
                return ag
    return None


def _fetch_nws_hourly_weather(lat: float, lon: float, kickoff_iso: str, elev_ft: float) -> Optional[Dict[str, Any]]:
    """Fallback to US National Weather Service (`api.weather.gov`) when Open-Meteo is unavailable."""
    headers = {"User-Agent": "GalaxySportsEdge/1.0 (ops@galaxysportsedge.com)", "Accept": "application/geo+json, application/json"}
    try:
        req = urllib.request.Request(f"https://api.weather.gov/points/{float(lat):.4f},{float(lon):.4f}", headers=headers)
        with urllib.request.urlopen(req, timeout=8) as resp:
            pts = json.loads(resp.read().decode("utf-8", "replace"))
        forecast_url = (pts.get("properties") or {}).get("forecastHourly")
        if not forecast_url:
            return None
        req2 = urllib.request.Request(forecast_url, headers=headers)
        with urllib.request.urlopen(req2, timeout=8) as resp2:
            fc = json.loads(resp2.read().decode("utf-8", "replace"))
        periods = (fc.get("properties") or {}).get("periods") or []
        if not periods:
            return None
        target_prefix = kickoff_iso[:13] if len(kickoff_iso) >= 13 else ""
        chosen = next((p for p in periods if str(p.get("startTime") or "")[:13] == target_prefix), periods[0])
        wind_raw = str(chosen.get("windSpeed") or "0").split()[0]
        wind_val = _parse_float(wind_raw) or 0.0
        precip_val = _parse_float(((chosen.get("probabilityOfPrecipitation") or {}).get("value"))) or 0.0
        temp_val = _parse_float(chosen.get("temperature")) or 55.0
        return {
            "source": "nws_live",
            "weather_available": True,
            "lat": lat,
            "lon": lon,
            "elevation_ft": elev_ft,
            "forecast_hour_utc": chosen.get("startTime"),
            "temp_f": float(temp_val),
            "wind_mph": float(wind_val),
            "gust_mph": float(wind_val),
            "precip_prob": float(precip_val),
            "precip_mm": 0.4 if precip_val >= 50.0 else 0.0,
        }
    except Exception:
        return None


def _fetch_city_weather(city: str, state: str, kickoff_iso: str) -> Dict[str, Any]:
    if not city:
        return {"source": "none", "weather_available": False, "indoor_assumed": True, "elevation_ft": 600.0, "temp_f": 55.0, "wind_mph": 0.0, "gust_mph": 0.0, "precip_prob": 0.0, "precip_mm": 0.0}
    state_u = state.strip().upper()
    city_u = city.strip().upper()
    fallback_elev_ft = _HIGH_ALT_CITIES_FT.get((city_u, state_u), 600.0)

    q = urllib.parse.quote(city.strip())
    geo = _fetch_json(f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=5&language=en&format=json", timeout=8)
    results = (geo or {}).get("results") or []
    pick = None
    for r in results:
        if str(r.get("country_code") or "").upper() == "US":
            admin1 = str(r.get("admin1") or "").upper()
            if not state_u or state_u in admin1 or admin1.startswith(state_u):
                pick = r
                break
    if pick is None and results:
        pick = next((r for r in results if str(r.get("country_code") or "").upper() == "US"), results[0])
    if not pick:
        return {
            "source": "weather_unavailable_fail_closed",
            "weather_available": False,
            "elevation_ft": fallback_elev_ft,
            "wind_mph": 0.0,
            "gust_mph": 0.0,
            "temp_f": 55.0,
            "precip_prob": 0.0,
            "precip_mm": 0.0,
        }

    lat = pick.get("latitude")
    lon = pick.get("longitude")
    elev_m = _parse_float(pick.get("elevation")) or 0.0
    elev_ft = max(fallback_elev_ft if (city_u, state_u) in _HIGH_ALT_CITIES_FT else 0.0, round(elev_m * 3.28084, 1))
    wx = _fetch_json(
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&hourly=temperature_2m,wind_speed_10m,wind_gusts_10m,precipitation_probability,precipitation"
        "&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=UTC",
        timeout=8,
    )
    hourly = (wx or {}).get("hourly") or {}
    times = hourly.get("time") or []
    target_hour = kickoff_iso[:13] + ":00" if len(kickoff_iso) >= 13 else ""
    idx = times.index(target_hour) if target_hour in times else 0
    if not times:
        if lat is not None and lon is not None:
            nws = _fetch_nws_hourly_weather(float(lat), float(lon), kickoff_iso, elev_ft)
            if nws is not None:
                return nws
        return {
            "source": "weather_unavailable_fail_closed",
            "weather_available": False,
            "lat": lat,
            "lon": lon,
            "elevation_ft": elev_ft,
            "wind_mph": 0.0,
            "gust_mph": 0.0,
            "temp_f": 55.0,
            "precip_prob": 0.0,
            "precip_mm": 0.0,
        }
    return {
        "source": "open_meteo_live",
        "weather_available": True,
        "lat": lat,
        "lon": lon,
        "elevation_ft": elev_ft,
        "forecast_hour_utc": times[idx],
        "temp_f": float((hourly.get("temperature_2m") or [55.0])[idx] or 55.0),
        "wind_mph": float((hourly.get("wind_speed_10m") or [0.0])[idx] or 0.0),
        "gust_mph": float((hourly.get("wind_gusts_10m") or [0.0])[idx] or 0.0),
        "precip_prob": float((hourly.get("precipitation_probability") or [0.0])[idx] or 0.0),
        "precip_mm": float((hourly.get("precipitation") or [0.0])[idx] or 0.0),
    }


def harvest_2026_fbs_and_live_slate(
    *,
    slate_date_yyyymmdd: str = "20261128",
    output_path: Path = DEFAULT_FBS_DATA_PATH,
    max_week: int = 14,
) -> Dict[str, Any]:
    """Harvest real 2026 FBS season games + live Action Network odds/splits + ESPN team stats + Open-Meteo weather."""
    now_utc = datetime.now(timezone.utc)
    games_by_id: Dict[str, Dict[str, Any]] = {}

    urls: List[Tuple[int, str]] = [
        (w, f"https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard?seasontype=2&week={w}&groups=80&limit=100")
        for w in range(1, max_week + 1)
    ]
    urls.append(
        (max_week, f"https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard?dates={slate_date_yyyymmdd}&groups=80&limit=100")
    )

    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = {pool.submit(_fetch_json, u, 14): w for w, u in urls}
        for fut in as_completed(futs):
            w = futs[fut]
            payload = fut.result()
            if not payload:
                continue
            for ev in payload.get("events") or []:
                parsed = _extract_espn_game(ev, w)
                if parsed and parsed["game_id"]:
                    games_by_id[parsed["game_id"]] = parsed

    all_games = sorted(games_by_id.values(), key=lambda g: (g["date_utc"], g["game_id"]))
    scheduled_today = []
    for g in all_games:
        if g["status"] != "STATUS_SCHEDULED":
            continue
        raw_dt = str(g.get("date_utc") or "")
        try:
            gdt = datetime.fromisoformat(raw_dt.replace("Z", "+00:00"))
        except Exception:
            gdt = None
        if gdt is not None and gdt > now_utc:
            scheduled_today.append(g)

    # Action Network live odds + sharp ticket/money splits across slate date & UTC rollover next day
    try:
        an_next_day = (datetime.strptime(slate_date_yyyymmdd, "%Y%m%d") + timedelta(days=1)).strftime("%Y%m%d")
    except Exception:
        an_next_day = (now_utc + timedelta(days=1)).strftime("%Y%m%d")
    an_games: List[Dict[str, Any]] = []
    seen_an_ids = set()
    for d_str in sorted({slate_date_yyyymmdd, now_utc.strftime("%Y%m%d"), an_next_day}):
        an_raw = _fetch_json(f"https://api.actionnetwork.com/web/v2/scoreboard/ncaaf?date={d_str}", timeout=15)
        for ag in _parse_action_network_games(an_raw):
            aid = ag.get("an_game_id") or f"{ag.get('away_abbr')}@{ag.get('home_abbr')}"
            if aid not in seen_an_ids:
                seen_an_ids.add(aid)
                an_games.append(ag)

    # Fetch live ESPN team stats & event summaries + weather for pre-kickoff scheduled games
    team_ids = sorted({gid for g in scheduled_today for gid in (g["away_id"], g["home_id"]) if gid})
    team_stats: Dict[str, Dict[str, Any]] = {}
    game_summaries: Dict[str, Dict[str, Any]] = {}
    weather_by_game: Dict[str, Dict[str, Any]] = {}

    with ThreadPoolExecutor(max_workers=8) as pool:
        stat_futs = [pool.submit(_fetch_espn_team_stats, tid) for tid in team_ids]
        summ_futs = [pool.submit(_fetch_espn_game_summary, g["game_id"]) for g in scheduled_today]
        wx_futs = {
            pool.submit(_fetch_city_weather, g["city"], g["state"], g["date_utc"]): g["game_id"]
            for g in scheduled_today
            if not g["indoor"]
        }
        for f in as_completed(stat_futs):
            tid, st = f.result()
            if st:
                team_stats[tid] = st
        for f in as_completed(summ_futs):
            gid, sm = f.result()
            if sm:
                game_summaries[gid] = sm
        for f in as_completed(wx_futs):
            gid = wx_futs[f]
            weather_by_game[gid] = f.result()

    # Attach live enrichment to today's scheduled games
    for g in scheduled_today:
        gid = g["game_id"]
        an_match = _match_an_game(g, an_games)
        summ = game_summaries.get(gid) or {}
        if g["indoor"] or summ.get("indoor") is True:
            wx = {
                "source": "indoor_dome",
                "elevation_ft": _HIGH_ALT_CITIES_FT.get((g["city"].upper(), g["state"].upper()), 600.0),
                "temp_f": 72.0,
                "wind_mph": 0.0,
                "gust_mph": 0.0,
                "precip_prob": 0.0,
                "precip_mm": 0.0,
            }
        else:
            wx = weather_by_game.get(gid) or {"source": "fallback", "elevation_ft": 600.0, "temp_f": 55.0, "wind_mph": 6.0, "gust_mph": 10.0, "precip_prob": 0.0, "precip_mm": 0.0}
        g["live_enrichment"] = {
            "summary": summ,
            "weather": wx,
            "action_network": an_match,
        }

    bundle = {
        "schema": "gse.ncaaf_fbs_live_harvest.v1",
        "harvested_at_utc": now_utc.isoformat(),
        "slate_date": slate_date_yyyymmdd,
        "total_2026_fbs_games": len(all_games),
        "completed_2026_fbs_games": sum(1 for g in all_games if g["completed"]),
        "scheduled_today_count": len(scheduled_today),
        "action_network_games_matched": sum(1 for g in scheduled_today if (g.get("live_enrichment") or {}).get("action_network") is not None),
        "team_stats_count": len(team_stats),
        "team_stats_by_id": team_stats,
        "games": all_games,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    return bundle
