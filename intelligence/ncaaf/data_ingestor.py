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
import logging
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)
_FETCH_WARNINGS: List[str] = []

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
    except Exception as exc:
        msg = f"fetch_json failed for {url[:120]}: {type(exc).__name__}: {exc}"
        logger.warning(msg)
        if len(_FETCH_WARNINGS) < 50:
            _FETCH_WARNINGS.append(msg)
        return None


def _parse_utc_dt(raw: Any) -> Optional[datetime]:
    s = str(raw or "").strip()
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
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
    raw_gp = flat.get("general.gamesPlayed") or flat.get("passing.teamGamesPlayed") or flat.get("miscellaneous.gamesPlayed")
    gp_missing = raw_gp is None or raw_gp <= 0.0
    gp = max(1.0, float(raw_gp) if not gp_missing else 10.0)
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
    rz_pct = flat.get("miscellaneous.redzoneScoringPct")
    third_pct = flat.get("miscellaneous.thirdDownConvPct") or 0.0
    pts_for = flat.get("scoring.totalPoints") or 0.0
    return team_id, {
        "games_played_stat": gp,
        "games_played_missing": gp_missing,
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
        "redzone_scoring_pct": round(float(rz_pct), 2) if (rz_pct is not None and float(rz_pct) > 0.0) else None,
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


_DISCRIMINATING_SCHOOL_WORDS = {
    "state", "tech", "northern", "southern", "eastern", "western", "central",
    "a", "m", "atlantic", "international", "oh", "ohio", "monroe", "north", "south",
    "east", "west", "coastal", "middle", "miss", "pine", "bluff",
}

_US_STATE_NAMES: Dict[str, str] = {
    "AL": "ALABAMA", "AK": "ALASKA", "AZ": "ARIZONA", "AR": "ARKANSAS", "CA": "CALIFORNIA",
    "CO": "COLORADO", "CT": "CONNECTICUT", "DE": "DELAWARE", "FL": "FLORIDA", "GA": "GEORGIA",
    "HI": "HAWAII", "ID": "IDAHO", "IL": "ILLINOIS", "IN": "INDIANA", "IA": "IOWA",
    "KS": "KANSAS", "KY": "KENTUCKY", "LA": "LOUISIANA", "ME": "MAINE", "MD": "MARYLAND",
    "MA": "MASSACHUSETTS", "MI": "MICHIGAN", "MN": "MINNESOTA", "MS": "MISSISSIPPI", "MO": "MISSOURI",
    "MT": "MONTANA", "NE": "NEBRASKA", "NV": "NEVADA", "NH": "NEW HAMPSHIRE", "NJ": "NEW JERSEY",
    "NM": "NEW MEXICO", "NY": "NEW YORK", "NC": "NORTH CAROLINA", "ND": "NORTH DAKOTA", "OH": "OHIO",
    "OK": "OKLAHOMA", "OR": "OREGON", "PA": "PENNSYLVANIA", "RI": "RHODE ISLAND", "SC": "SOUTH CAROLINA",
    "SD": "SOUTH DAKOTA", "TN": "TENNESSEE", "TX": "TEXAS", "UT": "UTAH", "VT": "VERMONT",
    "VA": "VIRGINIA", "WA": "WASHINGTON", "WV": "WEST VIRGINIA", "WI": "WISCONSIN", "WY": "WYOMING",
    "DC": "DISTRICT OF COLUMBIA",
}


def _names_conflict_on_qualifier(name_a: str, name_b: str) -> bool:
    wa = set(_norm_name(name_a).split()) & _DISCRIMINATING_SCHOOL_WORDS
    wb = set(_norm_name(name_b).split()) & _DISCRIMINATING_SCHOOL_WORDS
    return bool(wa != wb)


def _match_an_game(espn_g: Dict[str, Any], an_games: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    e_aw_abbr = _norm_abbr(espn_g.get("away_abbr") or "")
    e_hm_abbr = _norm_abbr(espn_g.get("home_abbr") or "")
    e_aw_name = _norm_name(espn_g.get("away_name") or "")
    e_hm_name = _norm_name(espn_g.get("home_name") or "")
    e_dt = _parse_utc_dt(espn_g.get("date_utc"))
    for ag in an_games:
        # Strict temporal proximity check (prevents matching Week 13 completed games to Week 14 rematches)
        a_dt = _parse_utc_dt(ag.get("start_time"))
        if e_dt is not None and a_dt is not None:
            if abs((a_dt - e_dt).total_seconds()) > 18.0 * 3600.0:
                continue
        if (
            e_aw_abbr
            and e_hm_abbr
            and ag.get("away_abbr") == e_aw_abbr
            and ag.get("home_abbr") == e_hm_abbr
        ):
            if not _names_conflict_on_qualifier(e_aw_name, ag.get("away_name") or "") and not _names_conflict_on_qualifier(
                e_hm_name, ag.get("home_name") or ""
            ):
                return ag
        if (ag.get("away_abbr") == e_hm_abbr and ag.get("home_abbr") == e_aw_abbr) and e_aw_abbr and e_hm_abbr:
            continue
        a_aw_name = _norm_name(ag.get("away_name") or "")
        a_hm_name = _norm_name(ag.get("home_name") or "")
        a_aw_disp = _norm_name(ag.get("away_display") or "")
        a_hm_disp = _norm_name(ag.get("home_display") or "")
        if a_aw_name and a_hm_name:
            if (e_aw_name == a_aw_name or (a_aw_disp and e_aw_name.startswith(a_aw_disp + " ") and not _names_conflict_on_qualifier(e_aw_name, a_aw_disp))) and (
                e_hm_name == a_hm_name or (a_hm_disp and e_hm_name.startswith(a_hm_disp + " ") and not _names_conflict_on_qualifier(e_hm_name, a_hm_disp))
            ):
                return ag
    return None


def _fetch_nws_hourly_weather(lat: float, lon: float, kickoff_iso: str, elev_ft: float) -> Optional[Dict[str, Any]]:
    """Fallback to US National Weather Service (`api.weather.gov`) converting local NWS offset timestamps to UTC."""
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

        k_dt = _parse_utc_dt(kickoff_iso)
        chosen = None
        chosen_dt = None
        if k_dt is not None:
            best_diff = float("inf")
            for p in periods:
                p_dt = _parse_utc_dt(p.get("startTime"))
                if p_dt is None:
                    continue
                diff = abs((p_dt - k_dt).total_seconds())
                if diff < best_diff:
                    best_diff = diff
                    chosen = p
                    chosen_dt = p_dt
            if chosen is None or best_diff > 5400.0:
                return None
        else:
            chosen = periods[0]
            chosen_dt = _parse_utc_dt(chosen.get("startTime"))

        wind_text = str(chosen.get("windSpeed") or "")
        wind_nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", wind_text)]
        if wind_nums:
            wind_val = sum(wind_nums) / len(wind_nums)
            gust_val = max(wind_nums)
        else:
            wind_val = 0.0
            gust_val = 0.0
        raw_precip = _parse_float((chosen.get("probabilityOfPrecipitation") or {}).get("value"))
        precip_val = float(raw_precip) if raw_precip is not None else 0.0
        raw_temp = _parse_float(chosen.get("temperature"))
        temp_val = float(raw_temp) if raw_temp is not None else 55.0
        return {
            "source": "nws_live",
            "weather_available": True,
            "lat": lat,
            "lon": lon,
            "elevation_ft": elev_ft,
            "forecast_hour_utc": chosen_dt.isoformat() if chosen_dt is not None else str(chosen.get("startTime") or ""),
            "temp_f": temp_val,
            "wind_mph": round(wind_val, 2),
            "gust_mph": round(gust_val, 2),
            "precip_prob": precip_val,
            "precip_mm": 0.4 if precip_val >= 50.0 else 0.0,
        }
    except Exception as exc:
        logger.warning("NWS weather fetch failed: %s: %s", type(exc).__name__, exc)
        return None


def _fail_closed_weather(elev_ft: float, *, lat: Optional[float] = None, lon: Optional[float] = None) -> Dict[str, Any]:
    out: Dict[str, Any] = {
        "source": "weather_unavailable_fail_closed",
        "weather_available": False,
        "elevation_ft": elev_ft,
        "wind_mph": 0.0,
        "gust_mph": 0.0,
        "temp_f": 55.0,
        "precip_prob": 0.0,
        "precip_mm": 0.0,
    }
    if lat is not None:
        out["lat"] = lat
    if lon is not None:
        out["lon"] = lon
    return out


_FALLBACK_CITY_COORDS: Dict[Tuple[str, str], Tuple[float, float]] = {
    ("ATHENS", "OH"): (39.329, -82.101),
    ("ATHENS", "GA"): (33.950, -83.373),
    ("BLOOMINGTON", "IN"): (39.165, -86.526),
    ("COLUMBUS", "OH"): (40.001, -83.019),
    ("SALT LAKE CITY", "UT"): (40.760, -111.849),
    ("LOGAN", "UT"): (41.751, -111.812),
    ("STANFORD", "CA"): (37.434, -122.161),
    ("BERKELEY", "CA"): (37.871, -122.251),
    ("HONOLULU", "HI"): (21.296, -157.817),
    ("BOISE", "ID"): (43.603, -116.196),
    ("LAS VEGAS", "NV"): (36.091, -115.183),
    ("ORLANDO", "FL"): (28.609, -81.193),
    ("JACKSONVILLE", "FL"): (30.324, -81.637),
}


def _fetch_city_weather(city: str, state: str, kickoff_iso: str) -> Dict[str, Any]:
    if not city:
        return {"source": "none", "weather_available": False, "indoor_assumed": True, "elevation_ft": 600.0, "temp_f": 55.0, "wind_mph": 0.0, "gust_mph": 0.0, "precip_prob": 0.0, "precip_mm": 0.0}
    state_u = state.strip().upper()
    city_u = city.strip().upper()
    fallback_elev_ft = _HIGH_ALT_CITIES_FT.get((city_u, state_u), 600.0)

    q = urllib.parse.quote(city.strip())
    geo = _fetch_json(f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=10&language=en&format=json", timeout=8)
    results = (geo or {}).get("results") or []
    pick = None
    expected_admin1 = _US_STATE_NAMES.get(state_u, state_u)
    for r in results:
        if str(r.get("country_code") or "").upper() == "US":
            admin1 = str(r.get("admin1") or "").strip().upper()
            if not state_u or admin1 == expected_admin1 or admin1 == state_u:
                pick = r
                break
    # Never fall back to a DIFFERENT US state or foreign country when state_u was explicitly requested!
    if pick is None and not state_u and results:
        pick = next((r for r in results if str(r.get("country_code") or "").upper() == "US"), results[0])

    if pick is not None:
        lat = _parse_float(pick.get("latitude"))
        lon = _parse_float(pick.get("longitude"))
        elev_m = _parse_float(pick.get("elevation")) or 0.0
        elev_ft = max(fallback_elev_ft if (city_u, state_u) in _HIGH_ALT_CITIES_FT else 0.0, round(elev_m * 3.28084, 1))
    else:
        coords = _FALLBACK_CITY_COORDS.get((city_u, state_u))
        lat, lon = (coords[0], coords[1]) if coords else (None, None)
        elev_ft = fallback_elev_ft

    if lat is None or lon is None:
        return _fail_closed_weather(elev_ft)

    wx = _fetch_json(
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&hourly=temperature_2m,wind_speed_10m,wind_gusts_10m,precipitation_probability,precipitation"
        "&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=UTC",
        timeout=8,
    )
    hourly = (wx or {}).get("hourly") or {}
    times = hourly.get("time") or []
    k_dt = _parse_utc_dt(kickoff_iso)
    idx: Optional[int] = None
    if times:
        if k_dt is not None:
            best_i = None
            best_diff = float("inf")
            for i_t, t_raw in enumerate(times):
                t_dt = _parse_utc_dt(str(t_raw))
                if t_dt is None:
                    continue
                diff = abs((t_dt - k_dt).total_seconds())
                if diff < best_diff:
                    best_diff = diff
                    best_i = i_t
            if best_i is not None and best_diff <= 5400.0:
                idx = best_i
        else:
            idx = 0

    if idx is None:
        nws = _fetch_nws_hourly_weather(float(lat), float(lon), kickoff_iso, elev_ft)
        if nws is not None:
            return nws
        return _fail_closed_weather(elev_ft, lat=float(lat), lon=float(lon))

    def _idx_val(arr: Any, default: float) -> float:
        if not isinstance(arr, list) or idx >= len(arr) or arr[idx] is None:
            return default
        return float(arr[idx])

    return {
        "source": "open_meteo_live",
        "weather_available": True,
        "lat": lat,
        "lon": lon,
        "elevation_ft": elev_ft,
        "forecast_hour_utc": times[idx],
        "temp_f": _idx_val(hourly.get("temperature_2m"), 55.0),
        "wind_mph": _idx_val(hourly.get("wind_speed_10m"), 0.0),
        "gust_mph": _idx_val(hourly.get("wind_gusts_10m"), 0.0),
        "precip_prob": _idx_val(hourly.get("precipitation_probability"), 0.0),
        "precip_mm": _idx_val(hourly.get("precipitation"), 0.0),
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

    # Action Network live odds + sharp ticket/money splits across ALL scheduled kickoff dates
    an_dates = {slate_date_yyyymmdd, now_utc.strftime("%Y%m%d")}
    try:
        an_dates.add((datetime.strptime(slate_date_yyyymmdd, "%Y%m%d") + timedelta(days=1)).strftime("%Y%m%d"))
    except Exception:
        pass
    for g in scheduled_today:
        g_dt = _parse_utc_dt(g.get("date_utc"))
        if g_dt is not None:
            an_dates.add(g_dt.strftime("%Y%m%d"))
            an_dates.add((g_dt - timedelta(days=1)).strftime("%Y%m%d"))

    an_games: List[Dict[str, Any]] = []
    seen_an_ids = set()
    for d_str in sorted(an_dates):
        an_raw = _fetch_json(f"https://api.actionnetwork.com/web/v2/scoreboard/ncaaf?date={d_str}", timeout=15)
        for ag in _parse_action_network_games(an_raw):
            aid = ag.get("an_game_id") or f"{ag.get('away_abbr')}@{ag.get('home_abbr')}"
            if aid not in seen_an_ids:
                seen_an_ids.add(aid)
                an_games.append(ag)

    # Fetch live ESPN team stats & event summaries + weather for pre-kickoff scheduled games (skip placeholder TBA team IDs <= 0)
    team_ids = sorted({gid for g in scheduled_today for gid in (g["away_id"], g["home_id"]) if gid and not str(gid).startswith("-")})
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
            elev_fb = _HIGH_ALT_CITIES_FT.get((str(g.get("city") or "").upper(), str(g.get("state") or "").upper()), 600.0)
            wx = weather_by_game.get(gid) or _fail_closed_weather(elev_fb)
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
