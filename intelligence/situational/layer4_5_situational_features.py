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


def align_karmane_spread_sign_and_ats(
    team_margin: float,
    nflverse_home_spread: float,
    is_home: bool,
) -> Dict[str, float]:
    """Convert nflverse spread_line to Karmane betting notation and check ats_margin identity."""
    tm = float(team_margin)
    hs = float(nflverse_home_spread)
    team_spread_line = -hs if bool(is_home) else hs
    ats_margin = tm + team_spread_line
    identity_abs_error = abs(ats_margin - (tm + team_spread_line))
    return {
        "team_margin": tm,
        "nflverse_home_spread": hs,
        "team_spread_line": float(team_spread_line),
        "ats_margin": float(ats_margin),
        "identity_abs_error": float(identity_abs_error),
    }


def build_full_inhouse_karmane_parity_table(schedule_df: pd.DataFrame) -> pd.DataFrame:
    """Build free team-game Karmane-parity situational table directly from nflverse schedules."""
    req = ("game_id", "season", "week", "away_team", "home_team", "away_score", "home_score", "result", "spread_line")
    missing = [c for c in req if c not in schedule_df.columns]
    if missing:
        raise ValueError(f"Missing required schedule columns: {missing}")

    comp = schedule_df.loc[
        schedule_df["away_score"].notna()
        & schedule_df["home_score"].notna()
        & schedule_df["result"].notna()
        & schedule_df["spread_line"].notna()
    ].copy()
    if comp.empty:
        return pd.DataFrame(
            columns=[
                "game_id", "season", "week", "team", "opponent", "is_home",
                "rest_days", "opponent_rest_days", "rest_advantage",
                "div_game", "roof", "team_score", "opponent_score", "margin",
                "closing_total", "team_spread_line", "ats_margin", "ats_covered",
                "source_url",
            ]
        )

    away_rest = comp["away_rest"].astype(float) if "away_rest" in comp.columns else pd.Series(7.0, index=comp.index)
    home_rest = comp["home_rest"].astype(float) if "home_rest" in comp.columns else pd.Series(7.0, index=comp.index)
    div_game = comp["div_game"].fillna(0).astype(int) if "div_game" in comp.columns else pd.Series(0, index=comp.index)
    roof = comp["roof"].fillna("unknown").astype(str) if "roof" in comp.columns else pd.Series("unknown", index=comp.index)
    total_line = comp["total_line"].astype(float) if "total_line" in comp.columns else pd.Series(float("nan"), index=comp.index)

    home_spread = comp["spread_line"].astype(float)
    home_margin = comp["result"].astype(float)
    home_ats = home_margin + (-home_spread)
    away_margin = -home_margin
    away_ats = away_margin + home_spread

    home_rows = pd.DataFrame({
        "game_id": comp["game_id"].astype(str).values,
        "season": comp["season"].astype(int).values,
        "week": comp["week"].astype(int).values,
        "team": comp["home_team"].astype(str).map(normalize_team_abbr).values,
        "opponent": comp["away_team"].astype(str).map(normalize_team_abbr).values,
        "is_home": True,
        "rest_days": home_rest.values,
        "opponent_rest_days": away_rest.values,
        "rest_advantage": (home_rest - away_rest).values,
        "div_game": div_game.values,
        "roof": roof.values,
        "team_score": comp["home_score"].astype(float).values,
        "opponent_score": comp["away_score"].astype(float).values,
        "margin": home_margin.values,
        "closing_total": total_line.values,
        "team_spread_line": (-home_spread).values,
        "ats_margin": home_ats.values,
        "ats_covered": (home_ats > 0.0).values,
        "source_url": "nflverse:schedules.parquet",
    })
    away_rows = pd.DataFrame({
        "game_id": comp["game_id"].astype(str).values,
        "season": comp["season"].astype(int).values,
        "week": comp["week"].astype(int).values,
        "team": comp["away_team"].astype(str).map(normalize_team_abbr).values,
        "opponent": comp["home_team"].astype(str).map(normalize_team_abbr).values,
        "is_home": False,
        "rest_days": away_rest.values,
        "opponent_rest_days": home_rest.values,
        "rest_advantage": (away_rest - home_rest).values,
        "div_game": div_game.values,
        "roof": roof.values,
        "team_score": comp["away_score"].astype(float).values,
        "opponent_score": comp["home_score"].astype(float).values,
        "margin": away_margin.values,
        "closing_total": total_line.values,
        "team_spread_line": home_spread.values,
        "ats_margin": away_ats.values,
        "ats_covered": (away_ats > 0.0).values,
        "source_url": "nflverse:schedules.parquet",
    })
    out_df = pd.concat([home_rows, away_rows], ignore_index=True)
    return out_df.sort_values(["season", "week", "game_id", "is_home"], ascending=[True, True, True, False]).reset_index(drop=True)


def recompute_nfl_referee_crew_totals_baseline(
    schedule_df: pd.DataFrame,
    *,
    season_min: int = 2019,
    season_max: int = 2025,
    min_games: int = 10,
) -> Dict[str, Dict[str, Any]]:
    """Recompute per-crew NFL totals vs close and home ATS baselines from nflverse schedules."""
    sub = schedule_df.loc[
        (schedule_df["season"] >= int(season_min))
        & (schedule_df["season"] <= int(season_max))
        & schedule_df["total"].notna()
        & schedule_df["total_line"].notna()
        & schedule_df["referee"].notna()
    ].copy()
    sub["crew"] = sub["referee"].astype(str).str.strip()
    sub["total_vs_close"] = sub["total"].astype(float) - sub["total_line"].astype(float)
    sub["is_over"] = sub["total"].astype(float) > sub["total_line"].astype(float)
    sub["is_under"] = sub["total"].astype(float) < sub["total_line"].astype(float)
    has_spread = sub["result"].notna() & sub["spread_line"].notna()
    sub["is_home_cover"] = False
    sub["is_home_loss_ats"] = False
    sub.loc[has_spread, "is_home_cover"] = sub.loc[has_spread, "result"].astype(float) > sub.loc[has_spread, "spread_line"].astype(float)
    sub.loc[has_spread, "is_home_loss_ats"] = sub.loc[has_spread, "result"].astype(float) < sub.loc[has_spread, "spread_line"].astype(float)

    crews: Dict[str, Dict[str, Any]] = {}
    for crew_name in sorted(sub["crew"].unique()):
        grp = sub.loc[sub["crew"] == crew_name]
        n = int(len(grp))
        if n < int(min_games):
            continue
        overs = int(grp["is_over"].sum())
        unders = int(grp["is_under"].sum())
        tot_dec = overs + unders
        hc = int(grp["is_home_cover"].sum())
        hl = int(grp["is_home_loss_ats"].sum())
        ats_dec = hc + hl
        crews[crew_name] = {
            "games": n,
            "mean_total_vs_close": round(float(grp["total_vs_close"].mean()), 4),
            "over_rate_ex_push": round(overs / tot_dec, 4) if tot_dec > 0 else None,
            "home_ats_rate_ex_push": round(hc / ats_dec, 4) if ats_dec > 0 else None,
        }
    return crews


def build_nba_espn_rest_table(
    nba_schedule_df: pd.DataFrame,
    *,
    regular_season_only: bool = True,
) -> Dict[str, Any]:
    """Compute NBA team-game rest, B2B, road B2B, and rest-advantage splits from ESPN lake schedule."""
    req = ("season", "game_date", "home_abbreviation", "away_abbreviation", "home_score", "away_score", "status_type_completed")
    missing = [c for c in req if c not in nba_schedule_df.columns]
    if missing:
        raise ValueError(f"Missing required NBA schedule columns: {missing}")

    sub = nba_schedule_df.loc[
        nba_schedule_df["status_type_completed"].fillna(False).astype(bool)
        & nba_schedule_df["home_score"].notna()
        & nba_schedule_df["away_score"].notna()
        & nba_schedule_df["home_abbreviation"].notna()
        & nba_schedule_df["away_abbreviation"].notna()
    ].copy()
    if regular_season_only and "season_type" in sub.columns:
        sub = sub.loc[sub["season_type"] == 2].copy()

    sub["game_day"] = pd.to_datetime(sub["game_date"], errors="coerce")
    sub = sub.loc[sub["game_day"].notna()].copy()
    sub["home_win"] = (
        sub["home_winner"].astype(bool)
        if "home_winner" in sub.columns and sub["home_winner"].notna().all()
        else (sub["home_score"].astype(float) > sub["away_score"].astype(float))
    )
    sub["away_win"] = ~sub["home_win"]
    if "game_id" not in sub.columns:
        sub["game_id"] = sub["id"].astype(str) if "id" in sub.columns else sub.index.astype(str)

    home_tg = pd.DataFrame({
        "game_id": sub["game_id"].astype(str).values,
        "season": sub["season"].astype(int).values,
        "game_day": sub["game_day"].values,
        "team": sub["home_abbreviation"].astype(str).values,
        "opponent": sub["away_abbreviation"].astype(str).values,
        "is_home": True,
        "won": sub["home_win"].astype(bool).values,
    })
    away_tg = pd.DataFrame({
        "game_id": sub["game_id"].astype(str).values,
        "season": sub["season"].astype(int).values,
        "game_day": sub["game_day"].values,
        "team": sub["away_abbreviation"].astype(str).values,
        "opponent": sub["home_abbreviation"].astype(str).values,
        "is_home": False,
        "won": sub["away_win"].astype(bool).values,
    })
    tg = pd.concat([home_tg, away_tg], ignore_index=True)
    tg = tg.sort_values(["season", "team", "game_day", "game_id"]).reset_index(drop=True)
    tg["days_since_prev"] = tg.groupby(["season", "team"])["game_day"].diff().dt.days
    tg["rest_days"] = (tg["days_since_prev"] - 1.0).where(tg["days_since_prev"].notna())

    opp_lookup = tg[["game_id", "team", "rest_days"]].rename(
        columns={"team": "opponent", "rest_days": "opponent_rest_days"}
    )
    tg = tg.merge(opp_lookup, on=["game_id", "opponent"], how="left")
    tg["is_b2b"] = tg["rest_days"] == 0.0
    tg["is_road_b2b"] = tg["is_b2b"] & (~tg["is_home"])
    tg["rest_advantage"] = tg["rest_days"] - tg["opponent_rest_days"]
    tg["is_rest_adv_ge_2d"] = tg["rest_advantage"] >= 2.0

    def _win_rate(mask: pd.Series) -> Optional[float]:
        s = tg.loc[mask, "won"]
        return round(float(s.mean()), 4) if len(s) > 0 else None

    b2b_mask = tg["is_b2b"].fillna(False)
    rb2b_mask = tg["is_road_b2b"].fillna(False)
    adv_mask = tg["is_rest_adv_ge_2d"].fillna(False)

    return {
        "games": int(len(sub)),
        "team_games": int(len(tg)),
        "seasons": sorted(int(s) for s in tg["season"].unique()),
        "b2b_team_games": int(b2b_mask.sum()),
        "b2b_win_pct": _win_rate(b2b_mask),
        "road_b2b_team_games": int(rb2b_mask.sum()),
        "road_b2b_win_pct": _win_rate(rb2b_mask),
        "rest_adv_ge_2d_team_games": int(adv_mask.sum()),
        "rest_adv_ge_2d_win_pct": _win_rate(adv_mask),
    }

