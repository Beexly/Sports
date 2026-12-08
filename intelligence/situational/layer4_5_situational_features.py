"""Free Layer 4/5 NFL Situational Feature Computer.

Computes rest differential, short-week and bye flags, Haversine travel miles,
timezone shift direction, body-clock kickoff time, and Denver high-altitude
venue indicators purely from schedule metadata with zero paid feeds.

References:
- Karmane nfl-rest-advantage-travel-spot schema parity (free eval harness)
- nflverse schedules (CC BY 4.0): gameday, away_rest, home_rest, div_game, roof, surface, referee
- Football Zebras / NFL Savant / RotoWire crew assignment join hooks
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Dict, Optional

import pandas as pd


EARTH_RADIUS_MILES = 3958.7613

TEAM_ALIASES: Dict[str, str] = {
    "LAR": "LA",
    "STL": "LA",
    "SD": "LAC",
    "OAK": "LV",
    "WSH": "WAS",
    "JAC": "JAX",
}


@dataclass(frozen=True)
class StadiumMeta:
    team: str
    stadium: str
    lat: float
    lon: float
    tz_offset_std: int
    altitude_ft: int
    roof_default: str


NFL_STADIUMS: Dict[str, StadiumMeta] = {
    "ARI": StadiumMeta("ARI", "State Farm Stadium", 33.5276, -112.2626, -7, 1070, "retractable"),
    "ATL": StadiumMeta("ATL", "Mercedes-Benz Stadium", 33.7553, -84.4006, -5, 1000, "retractable"),
    "BAL": StadiumMeta("BAL", "M&T Bank Stadium", 39.2780, -76.6227, -5, 30, "outdoors"),
    "BUF": StadiumMeta("BUF", "Highmark Stadium", 42.7738, -78.7870, -5, 810, "outdoors"),
    "CAR": StadiumMeta("CAR", "Bank of America Stadium", 35.2258, -80.8528, -5, 735, "outdoors"),
    "CHI": StadiumMeta("CHI", "Soldier Field", 41.8623, -87.6167, -6, 595, "outdoors"),
    "CIN": StadiumMeta("CIN", "Paycor Stadium", 39.0955, -84.5161, -5, 490, "outdoors"),
    "CLE": StadiumMeta("CLE", "Huntington Bank Field", 41.5061, -81.6995, -5, 585, "outdoors"),
    "DAL": StadiumMeta("DAL", "AT&T Stadium", 32.7473, -97.0945, -6, 610, "retractable"),
    "DEN": StadiumMeta("DEN", "Empower Field at Mile High", 39.7439, -105.0201, -7, 5280, "outdoors"),
    "DET": StadiumMeta("DET", "Ford Field", 42.3400, -83.0456, -5, 600, "dome"),
    "GB": StadiumMeta("GB", "Lambeau Field", 44.5013, -88.0622, -6, 640, "outdoors"),
    "HOU": StadiumMeta("HOU", "NRG Stadium", 29.6847, -95.4107, -6, 45, "retractable"),
    "IND": StadiumMeta("IND", "Lucas Oil Stadium", 39.7601, -86.1639, -5, 715, "retractable"),
    "JAX": StadiumMeta("JAX", "EverBank Stadium", 30.3239, -81.6373, -5, 15, "outdoors"),
    "KC": StadiumMeta("KC", "Arrowhead Stadium", 39.0489, -94.4839, -6, 860, "outdoors"),
    "LV": StadiumMeta("LV", "Allegiant Stadium", 36.0909, -115.1833, -8, 2125, "dome"),
    "LAC": StadiumMeta("LAC", "SoFi Stadium", 33.9535, -118.3392, -8, 125, "dome"),
    "LA": StadiumMeta("LA", "SoFi Stadium", 33.9535, -118.3392, -8, 125, "dome"),
    "MIA": StadiumMeta("MIA", "Hard Rock Stadium", 25.9580, -80.2389, -5, 10, "outdoors"),
    "MIN": StadiumMeta("MIN", "U.S. Bank Stadium", 44.9735, -93.2575, -6, 840, "dome"),
    "NE": StadiumMeta("NE", "Gillette Stadium", 42.0909, -71.2643, -5, 255, "outdoors"),
    "NO": StadiumMeta("NO", "Caesars Superdome", 29.9511, -90.0812, -6, 10, "dome"),
    "NYG": StadiumMeta("NYG", "MetLife Stadium", 40.8128, -74.0742, -5, 7, "outdoors"),
    "NYJ": StadiumMeta("NYJ", "MetLife Stadium", 40.8128, -74.0742, -5, 7, "outdoors"),
    "PHI": StadiumMeta("PHI", "Lincoln Financial Field", 39.9008, -75.1675, -5, 30, "outdoors"),
    "PIT": StadiumMeta("PIT", "Acrisure Stadium", 40.4468, -80.0158, -5, 730, "outdoors"),
    "SF": StadiumMeta("SF", "Levi's Stadium", 37.4033, -121.9694, -8, 45, "outdoors"),
    "SEA": StadiumMeta("SEA", "Lumen Field", 47.5952, -122.3316, -8, 15, "outdoors"),
    "TB": StadiumMeta("TB", "Raymond James Stadium", 27.9759, -82.5033, -5, 40, "outdoors"),
    "TEN": StadiumMeta("TEN", "Nissan Stadium", 36.1665, -86.7713, -6, 400, "outdoors"),
    "WAS": StadiumMeta("WAS", "Northwest Stadium", 38.9076, -76.8645, -5, 145, "outdoors"),
}


def normalize_team_abbr(team: str) -> str:
    clean = str(team or "").strip().upper()
    return TEAM_ALIASES.get(clean, clean)


def get_stadium_meta(team: str) -> StadiumMeta:
    norm = normalize_team_abbr(team)
    if norm not in NFL_STADIUMS:
        raise ValueError(f"Unknown NFL team abbreviation: {team!r}")
    return NFL_STADIUMS[norm]


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in statute miles between two WGS84 coordinates."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * EARTH_RADIUS_MILES * math.asin(min(1.0, math.sqrt(a)))


def compute_situational_spot(
    away_team: str,
    home_team: str,
    kickoff_hour_et: float = 13.0,
    away_rest_days: int = 7,
    home_rest_days: int = 7,
    is_divisional: bool = False,
    roof: Optional[str] = None,
    surface: str = "grass",
    prev_away_margin: Optional[float] = None,
    is_revenge: bool = False,
    ref_crew: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute Layer 4 (schedule/rest/travel) & Layer 5 (venue/altitude/officials) spot features."""
    away_meta = get_stadium_meta(away_team)
    home_meta = get_stadium_meta(home_team)

    away_rest = int(away_rest_days)
    home_rest = int(home_rest_days)
    rest_adv_away = away_rest - home_rest
    rest_adv_home = home_rest - away_rest

    miles = round(
        haversine_miles(away_meta.lat, away_meta.lon, home_meta.lat, home_meta.lon),
        1,
    )
    tz_shift = int(home_meta.tz_offset_std - away_meta.tz_offset_std)
    if tz_shift > 0:
        direction = "EASTWARD"
    elif tz_shift < 0:
        direction = "WESTWARD"
    else:
        direction = "NONE"

    # Body clock converts Eastern kickoff hour (-5) to away team's home timezone.
    away_body_clock_hr = round((float(kickoff_hour_et) + (away_meta.tz_offset_std - (-5))) % 24.0, 2)
    early_body_clock_penalty = bool(
        direction == "EASTWARD" and tz_shift >= 2 and away_body_clock_hr <= 10.5
    )

    resolved_roof = str(roof or home_meta.roof_default).strip().lower()
    is_high_altitude = home_meta.altitude_ft >= 5000

    return {
        "away_team": away_meta.team,
        "home_team": home_meta.team,
        "stadium": home_meta.stadium,
        "rest_days_away": away_rest,
        "rest_days_home": home_rest,
        "rest_advantage_away": rest_adv_away,
        "rest_advantage_home": rest_adv_home,
        "away_short_week": away_rest <= 5,
        "home_short_week": home_rest <= 5,
        "away_off_bye": away_rest >= 12,
        "home_off_bye": home_rest >= 12,
        "travel_miles": miles,
        "timezone_shift_hours": tz_shift,
        "travel_direction": direction,
        "is_high_altitude_venue": is_high_altitude,
        "home_altitude_ft": home_meta.altitude_ft,
        "away_body_clock_kickoff_hour": away_body_clock_hr,
        "early_body_clock_penalty": early_body_clock_penalty,
        "roof_class": resolved_roof,
        "surface": str(surface or "grass").strip().lower(),
        "is_divisional": bool(is_divisional),
        "is_revenge": bool(is_revenge),
        "prev_away_margin": prev_away_margin,
        "ref_crew": str(ref_crew).strip() if ref_crew else None,
    }


def _parse_kickoff_hour_et(gametime: Any) -> float:
    txt = str(gametime or "").strip()
    if ":" in txt:
        parts = txt.split(":", 1)
        try:
            return float(parts[0]) + float(parts[1][:2]) / 60.0
        except ValueError:
            return 13.0
    return 13.0


def enrich_schedule_dataframe(schedule_df: pd.DataFrame) -> pd.DataFrame:
    """Enrich an nflverse-shaped schedule DataFrame with Layer 4/5 situational columns."""
    out = schedule_df.copy().reset_index(drop=True)
    rows = []
    for _, row in out.iterrows():
        away_rest = row.get("away_rest", 7)
        home_rest = row.get("home_rest", 7)
        kick_hr = _parse_kickoff_hour_et(row.get("gametime", "13:00"))
        rows.append(
            compute_situational_spot(
                away_team=str(row["away_team"]),
                home_team=str(row["home_team"]),
                kickoff_hour_et=kick_hr,
                away_rest_days=7 if pd.isna(away_rest) else int(away_rest),
                home_rest_days=7 if pd.isna(home_rest) else int(home_rest),
                is_divisional=bool(row.get("div_game", 0)),
                roof=None if pd.isna(row.get("roof")) else str(row.get("roof")),
                surface="grass" if pd.isna(row.get("surface")) else str(row.get("surface")),
                is_revenge=bool(row.get("is_revenge", False)),
                ref_crew=None if pd.isna(row.get("referee")) else str(row.get("referee")),
            )
        )
    feat_df = pd.DataFrame(rows)
    for col in feat_df.columns:
        if col not in out.columns:
            out[col] = feat_df[col]
    return out
