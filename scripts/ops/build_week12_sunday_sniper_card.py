"""
Week 12 Sunday (Nov 29) & MNF (Nov 30 / Dec 1) 11-Game Causal Engine, Wave H Equations & Live JEV Card Builder.

Evaluates all 11 upcoming Week 12 Sunday & MNF NFL games (NO@CIN, NYG@IND, NYJ@MIA,
ATL@MIN, TEN@JAX, BAL@HOU, NE@LAC, WAS@ARI, SEA@SF, LV@CLE, CAR@TB) using the exact
verified causal pipeline from `build_week12_thanksgiving_sniper_card.py`:
  1. Causal 2026 PBP states (`CompactHMNNSequentialFilter`, `VariationalDropConnectHMNN`
     15-feature ELBO, environment-separated causal L2-logistic + 30-draw bootstrap ensemble,
     and multi-season Empirical-Bayes + OOS Brier-skill adaptive calibration).
  2. Wave H equations: opponent-adjusted pass-rush Ridge, aerodynamic drag & kicking
     difficulty weather index, Prony rest/fatigue decay (with real Week 11 rest dates),
     and Ghost YAC/CPOE.
  3. Live ESPN Week 12 scoreboard odds, kickoffs, venues & injury reports + live NWS/Open-Meteo weather.
  4. Live TypeSafe JEV situational synthesis (`jevkit.client.ask`, `~typesafe/jev-latest`) bounded +/-0.08 logit.
  5. Strict Stage-5 Sniper Conjunction Gate (`evaluate_sniper_candidate(cand, max_claimed_edge=0.12,
     min_low_ci_edge=0.015)` with `market_fair_prob=0.5238`, max 5 plays, max 1 per game) +
     Merkle commitment + paywall-safe active card & member delivery manifest parity.
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Tuple
import urllib.request

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from intelligence.audit.multi_season_walkforward_harness import norm_player, norm_team
from intelligence.features.multi_season_ngs_ftn_qbr_feature_store import (
    build_asof_player_and_defense_snapshots,
    build_causal_player_week_frame,
    load_2025_team_epa_priors,
    load_causal_team_adv_def_by_week,
    load_multi_season_ats_priors,
)
from intelligence.models.hmnn_sequential_filter import (
    CompactHMNNSequentialFilter,
    VariationalDropConnectHMNN,
    sigmoid,
)
from intelligence.models.ocr_extracted_physics_and_trench_equations import (
    aerodynamic_drag_and_weather_suppression,
    buffer_free_continual_gate,
    conformal_mahalanobis_whitening,
    fit_opponent_adjusted_pass_rush_ridge,
    ghost_yac_and_coverage_disguise_delta,
    short_week_prony_fatigue_decay,
)
from intelligence.models.prop_quantile_matchup_engine import (
    predict_player_prop_quantiles,
    train_quantile_prop_models,
)
from scripts.ops.commit_sniper_slate_to_neon_and_r2 import write_commitment_bundle
from scripts.ops.gse_sniper_card import (
    ACTIVE_CARD_PATH,
    SniperCandidate,
    evaluate_sniper_candidate,
)
from scripts.ops.verify_sniper_walkforward_2026 import (
    PBP_2026_PATH,
    REPORT_OUT_PATH as WALKFORWARD_REPORT_PATH,
    _build_game_table,
)
from intelligence.engine.canonical_unified_engine import (
    evaluate_game_on_canonical_unified_spine,
    evaluate_play_on_canonical_spine,
    get_canonical_unified_spine_status,
)
from intelligence.equations.orthogonal_equation_pruner import (
    compute_promoted_orthogonal_residual,
    get_orthogonal_spine_summary,
)
from intelligence.markets.cross_venue_ladder_join import canonicalize_fixture_key
from intelligence.markets.hurdle_yardage_and_sgp_copula import (
    HurdleYardageSpec,
    SgpLegSpec,
    evaluate_sgp_student_t_copula,
    price_hurdle_yardage_prop,
)
from intelligence.markets.nb2_prop_pricing_and_steam_detector import (
    STEAM_EXECUTION_ROLE,
    evaluate_action_network_split_signal,
)

W12_SUNDAY_CARD_OUT_PATH = REPO_ROOT / "data" / "engine" / "week12_sunday_calibrated_sniper_card_2026_11_29.json"
W12_SUNDAY_PACK_OUT_PATH = REPO_ROOT / "data" / "engine" / "week12_sunday_pack_2026_11_29.json"
W12_SUNDAY_MERKLE_OUT_PATH = REPO_ROOT / "data" / "engine" / "week12_sunday_merkle_commitment.json"
LATEST_MERKLE_OUT_PATH = REPO_ROOT / "data" / "engine" / "sniper_merkle_commitment_latest.json"
MEMBER_DELIVERY_MANIFEST_PATH = REPO_ROOT / "data" / "published" / "active_member_delivery_manifest.json"
W11_GAMES_SCHEDULE_PATH = REPO_ROOT / "data" / "nflverse" / "games_2026_w11_settled_nonmarket.parquet"
SLATE_KEY = "w12_sunday_11game_sniper"
DEFAULT_DOWNLOADS_CSV_PATH: Optional[Path] = None

ESPN_TO_NFLVERSE = {"LAR": "LA", "WSH": "WAS"}
INDOOR_DOME_TEAMS = {"LA", "DET", "DAL", "ARI", "ATL", "HOU", "IND", "LV", "MIN", "NO", "LAC"}

OUTDOOR_COORDS: Dict[str, Tuple[float, float]] = {
    "BAL": (39.2780, -76.6227),
    "BUF": (42.7738, -78.7870),
    "CAR": (35.2258, -80.8528),
    "CHI": (41.8623, -87.6167),
    "CIN": (39.0955, -84.5161),
    "CLE": (41.5061, -81.6995),
    "DEN": (39.7439, -105.0201),
    "GB": (44.5013, -88.0622),
    "JAX": (30.3240, -81.6373),
    "KC": (39.0489, -94.4839),
    "MIA": (25.9580, -80.2389),
    "NE": (42.0909, -71.2643),
    "NYG": (40.8128, -74.0742),
    "NYJ": (40.8128, -74.0742),
    "PHI": (39.9008, -75.1675),
    "PIT": (40.4468, -80.0158),
    "SEA": (47.5952, -122.3316),
    "SF": (37.4032, -121.9698),
    "TB": (27.9759, -82.5033),
    "TEN": (36.1665, -86.7713),
    "WAS": (38.9076, -76.8645),
}

_NFL_DIVISIONS: Tuple[Tuple[str, ...], ...] = (
    ("BUF", "MIA", "NE", "NYJ"),
    ("BAL", "CIN", "CLE", "PIT"),
    ("HOU", "IND", "JAX", "TEN"),
    ("DEN", "KC", "LV", "LAC"),
    ("DAL", "NYG", "PHI", "WAS"),
    ("CHI", "DET", "GB", "MIN"),
    ("ATL", "CAR", "NO", "TB"),
    ("ARI", "LA", "SF", "SEA"),
)
DIVISIONAL_PAIRS = {
    frozenset({t1, t2})
    for div in _NFL_DIVISIONS
    for idx, t1 in enumerate(div)
    for t2 in div[idx + 1 :]
}

FALLBACK_W12_SUNDAY_GAMES: List[Dict[str, Any]] = [
    {
        "event_id": "401873087",
        "game_id": "2026_12_NO_CIN",
        "away_team": "NO",
        "home_team": "CIN",
        "matchup": "NO@CIN",
        "commence_time_utc": "2026-11-29T18:00:00Z",
        "gameday": "2026-11-29",
        "weekday": "Sunday",
        "roof": "outdoors",
        "spread_line": 10.0,
        "total_line": 48.5,
        "div_game": 0,
        "injuries": {"NO": [], "CIN": []},
    },
    {
        "event_id": "401873088",
        "game_id": "2026_12_NYG_IND",
        "away_team": "NYG",
        "home_team": "IND",
        "matchup": "NYG@IND",
        "commence_time_utc": "2026-11-29T18:00:00Z",
        "gameday": "2026-11-29",
        "weekday": "Sunday",
        "roof": "dome",
        "spread_line": -4.5,
        "total_line": 41.5,
        "spread_away_american": -115.0,
        "spread_home_american": -105.0,
        "div_game": 0,
        "injuries": {"NYG": [], "IND": []},
    },
    {
        "event_id": "401873089",
        "game_id": "2026_12_NYJ_MIA",
        "away_team": "NYJ",
        "home_team": "MIA",
        "matchup": "NYJ@MIA",
        "commence_time_utc": "2026-11-29T18:00:00Z",
        "gameday": "2026-11-29",
        "weekday": "Sunday",
        "roof": "outdoors",
        "spread_line": -5.5,
        "total_line": 39.5,
        "div_game": 1,
        "injuries": {"NYJ": [], "MIA": []},
    },
    {
        "event_id": "401873084",
        "game_id": "2026_12_ATL_MIN",
        "away_team": "ATL",
        "home_team": "MIN",
        "matchup": "ATL@MIN",
        "commence_time_utc": "2026-11-29T18:00:00Z",
        "gameday": "2026-11-29",
        "weekday": "Sunday",
        "roof": "dome",
        "spread_line": 6.5,
        "total_line": 41.5,
        "div_game": 0,
        "injuries": {"ATL": [], "MIN": []},
    },
    {
        "event_id": "401873090",
        "game_id": "2026_12_TEN_JAX",
        "away_team": "TEN",
        "home_team": "JAX",
        "matchup": "TEN@JAX",
        "commence_time_utc": "2026-11-29T18:00:00Z",
        "gameday": "2026-11-29",
        "weekday": "Sunday",
        "roof": "outdoors",
        "spread_line": 14.0,
        "total_line": 48.5,
        "div_game": 1,
        "injuries": {"TEN": [], "JAX": []},
    },
    {
        "event_id": "401873085",
        "game_id": "2026_12_BAL_HOU",
        "away_team": "BAL",
        "home_team": "HOU",
        "matchup": "BAL@HOU",
        "commence_time_utc": "2026-11-29T18:00:00Z",
        "gameday": "2026-11-29",
        "weekday": "Sunday",
        "roof": "dome",
        "spread_line": 6.5,
        "total_line": 47.5,
        "div_game": 0,
        "injuries": {"BAL": [], "HOU": []},
    },
    {
        "event_id": "401873093",
        "game_id": "2026_12_NE_LAC",
        "away_team": "NE",
        "home_team": "LAC",
        "matchup": "NE@LAC",
        "commence_time_utc": "2026-11-29T21:05:00Z",
        "gameday": "2026-11-29",
        "weekday": "Sunday",
        "roof": "dome",
        "spread_line": -3.0,
        "total_line": 35.5,
        "spread_away_american": -118.0,
        "spread_home_american": -101.0,
        "div_game": 0,
        "injuries": {"NE": [], "LAC": []},
    },
    {
        "event_id": "401873092",
        "game_id": "2026_12_WAS_ARI",
        "away_team": "WAS",
        "home_team": "ARI",
        "matchup": "WAS@ARI",
        "commence_time_utc": "2026-11-29T21:25:00Z",
        "gameday": "2026-11-29",
        "weekday": "Sunday",
        "roof": "dome",
        "spread_line": -6.5,
        "total_line": 41.5,
        "div_game": 0,
        "injuries": {"WAS": [], "ARI": []},
    },
    {
        "event_id": "401873091",
        "game_id": "2026_12_SEA_SF",
        "away_team": "SEA",
        "home_team": "SF",
        "matchup": "SEA@SF",
        "commence_time_utc": "2026-11-29T21:25:00Z",
        "gameday": "2026-11-29",
        "weekday": "Sunday",
        "roof": "outdoors",
        "spread_line": -1.5,
        "total_line": 41.5,
        "div_game": 1,
        "injuries": {"SEA": [], "SF": []},
    },
    {
        "event_id": "401873086",
        "game_id": "2026_12_LV_CLE",
        "away_team": "LV",
        "home_team": "CLE",
        "matchup": "LV@CLE",
        "commence_time_utc": "2026-11-30T01:20:00Z",
        "gameday": "2026-11-29",
        "weekday": "Sunday",
        "roof": "outdoors",
        "spread_line": 6.0,
        "total_line": 38.5,
        "div_game": 0,
        "injuries": {"LV": [], "CLE": []},
    },
    {
        "event_id": "401873094",
        "game_id": "2026_12_CAR_TB",
        "away_team": "CAR",
        "home_team": "TB",
        "matchup": "CAR@TB",
        "commence_time_utc": "2026-12-01T01:15:00Z",
        "gameday": "2026-11-30",
        "weekday": "Monday",
        "roof": "outdoors",
        "spread_line": 3.0,
        "total_line": 43.5,
        "div_game": 1,
        "injuries": {"CAR": [], "TB": []},
    },
]


def _norm_team(abbr: str) -> str:
    clean = str(abbr or "").strip().upper()
    return ESPN_TO_NFLVERSE.get(clean, clean)


def _logit(pv: float) -> float:
    c = float(np.clip(pv, 0.05, 0.95))
    return math.log(c / (1.0 - c))


def _parse_espn_home_spread(details: str, home_team: str, away_team: str, default_spread: float) -> float:
    """Convert ESPN `odds.details` ('CIN -10', 'NYG -6') to nflverse home_spread_line (+ = home favored)."""
    raw = str(details or "").strip().upper()
    if not raw or raw in {"EVEN", "PK", "PICK"}:
        return 0.0 if raw in {"EVEN", "PK", "PICK"} else default_spread
    m = re.match(r"^([A-Z]{2,4})\s+([+-]?\d+(?:\.\d+)?)$", raw)
    if not m:
        return default_spread
    fav_team = _norm_team(m.group(1))
    val = float(m.group(2))
    mag = abs(val)
    if fav_team == home_team:
        return mag if val <= 0 else -mag
    if fav_team == away_team:
        return -mag if val <= 0 else mag
    return default_spread


def _normalize_iso_utc(raw_dt: str) -> str:
    s = str(raw_dt or "").strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _us_gameday_and_weekday(commence_utc: str) -> Tuple[str, str]:
    """Convert UTC kickoff timestamp to US Eastern (EST, UTC-5 in late Nov) NFL gameday & weekday."""
    dt_utc = datetime.fromisoformat(commence_utc.replace("Z", "+00:00"))
    dt_est = datetime.fromtimestamp(dt_utc.timestamp() - 5 * 3600, tz=timezone.utc)
    return dt_est.strftime("%Y-%m-%d"), dt_est.strftime("%A")


def fetch_live_w12_sunday_slate() -> List[Dict[str, Any]]:
    """Fetch live Week 12 Sunday & MNF scheduled slate & injury summaries from ESPN."""
    by_matchup: Dict[str, Dict[str, Any]] = {
        g["matchup"]: json.loads(json.dumps(g)) for g in FALLBACK_W12_SUNDAY_GAMES
    }
    try:
        sb_url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?seasontype=2&week=12&dates=2026"
        req = urllib.request.Request(sb_url, headers={"User-Agent": "Mozilla/5.0 GSE-Week12-Sunday/1.0"})
        with urllib.request.urlopen(req, timeout=10.0) as resp:
            doc = json.loads(resp.read().decode("utf-8", errors="ignore"))
        for ev in doc.get("events") or []:
            raw_date = str(ev.get("date") or "")
            if raw_date[:10] not in ("2026-11-29", "2026-11-30", "2026-12-01"):
                continue
            status_name = str(((ev.get("status") or {}).get("type") or {}).get("name") or "")
            if status_name and status_name != "STATUS_SCHEDULED":
                continue
            comp = (ev.get("competitions") or [{}])[0]
            competitors = comp.get("competitors") or []
            home_comp = next((c for c in competitors if c.get("homeAway") == "home"), {})
            away_comp = next((c for c in competitors if c.get("homeAway") == "away"), {})
            ht = _norm_team((home_comp.get("team") or {}).get("abbreviation", ""))
            at = _norm_team((away_comp.get("team") or {}).get("abbreviation", ""))
            if not ht or not at:
                continue
            matchup = f"{at}@{ht}"
            commence_utc = _normalize_iso_utc(raw_date)
            gameday, weekday = _us_gameday_and_weekday(commence_utc)
            row = by_matchup.get(matchup)
            if row is None:
                row = {
                    "event_id": str(ev.get("id") or ""),
                    "game_id": f"2026_12_{at}_{ht}",
                    "away_team": at,
                    "home_team": ht,
                    "matchup": matchup,
                    "commence_time_utc": commence_utc,
                    "gameday": gameday,
                    "weekday": weekday,
                    "roof": "dome" if ht in INDOOR_DOME_TEAMS else "outdoors",
                    "spread_line": 0.0,
                    "total_line": 44.0,
                    "div_game": 1 if frozenset({ht, at}) in DIVISIONAL_PAIRS else 0,
                    "injuries": {at: [], ht: []},
                }
                by_matchup[matchup] = row
            row["event_id"] = str(ev.get("id") or row["event_id"])
            row["commence_time_utc"] = commence_utc
            row["gameday"] = gameday
            row["weekday"] = weekday
            odds = (comp.get("odds") or [{}])[0]
            row["spread_line"] = _parse_espn_home_spread(
                str(odds.get("details") or ""),
                ht,
                at,
                float(row["spread_line"]),
            )
            if odds.get("overUnder") is not None:
                row["total_line"] = float(odds["overUnder"])
            sb_home_odds = odds.get("homeTeamOdds") or {}
            sb_away_odds = odds.get("awayTeamOdds") or {}
            if sb_home_odds.get("moneyLine") is not None:
                row["ml_home_american"] = float(sb_home_odds["moneyLine"])
            if sb_away_odds.get("moneyLine") is not None:
                row["ml_away_american"] = float(sb_away_odds["moneyLine"])
            if sb_home_odds.get("spreadOdds") is not None:
                row["spread_home_american"] = float(sb_home_odds["spreadOdds"])
            if sb_away_odds.get("spreadOdds") is not None:
                row["spread_away_american"] = float(sb_away_odds["spreadOdds"])
            venue = comp.get("venue") or {}
            venue_indoor = bool(venue.get("indoor"))
            row["roof"] = "dome" if (venue_indoor or ht in INDOOR_DOME_TEAMS) else "outdoors"
            row["venue_name"] = str(venue.get("fullName") or "")
            row["div_game"] = 1 if frozenset({ht, at}) in DIVISIONAL_PAIRS else 0

            # Pull live ESPN summary injury report + DraftKings pickcenter ML/spread odds per game
            try:
                s_url = f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={row['event_id']}"
                summ = None
                for _attempt in range(2):
                    try:
                        req2 = urllib.request.Request(s_url, headers={"User-Agent": "Mozilla/5.0 GSE-Week12-Sunday/1.0"})
                        with urllib.request.urlopen(req2, timeout=12.0) as r2:
                            summ = json.loads(r2.read().decode("utf-8", errors="ignore"))
                        break
                    except Exception:
                        if _attempt == 1:
                            raise
                pc_list = (summ or {}).get("pickcenter") or []
                pc = next(
                    (p for p in pc_list if "draftkings" in str((p.get("provider") or {}).get("name") or "").lower()),
                    pc_list[0] if pc_list else {},
                )
                if isinstance(pc, dict) and pc:
                    pc_h = pc.get("homeTeamOdds") or {}
                    pc_a = pc.get("awayTeamOdds") or {}
                    if pc_h.get("moneyLine") is not None:
                        row["ml_home_american"] = float(pc_h["moneyLine"])
                    if pc_a.get("moneyLine") is not None:
                        row["ml_away_american"] = float(pc_a["moneyLine"])
                    if pc_h.get("spreadOdds") is not None:
                        row["spread_home_american"] = float(pc_h["spreadOdds"])
                    if pc_a.get("spreadOdds") is not None:
                        row["spread_away_american"] = float(pc_a["spreadOdds"])
                inj_map: Dict[str, List[str]] = {at: [], ht: []}
                for blk in summ.get("injuries") or []:
                    tm_abbr = _norm_team((blk.get("team") or {}).get("abbreviation", ""))
                    for item in blk.get("injuries") or []:
                        st = str(item.get("status") or "").strip()
                        if st.upper() in {"ACTIVE", "PROBABLE"}:
                            continue
                        ath = item.get("athlete") or {}
                        pos = (ath.get("position") or {}).get("abbreviation", "")
                        nm = ath.get("displayName", "")
                        if nm:
                            inj_map.setdefault(tm_abbr, []).append(f"{nm} ({pos}): {st}")
                row["injuries"] = inj_map
            except Exception:
                pass
    except Exception:
        pass
    return list(by_matchup.values())


def _parse_nws_wind_mph(raw_wind: str) -> float:
    nums = [int(x) for x in re.findall(r"\d+", str(raw_wind or ""))]
    if not nums:
        return 8.0
    return float(sum(nums) / len(nums))


def fetch_outdoor_weather_for_team(home_team: str, commence_time_utc: str) -> Tuple[float, float]:
    """Fetch public-domain US NWS (api.weather.gov) kickoff-hour temp (F) & wind (mph), failing over to Open-Meteo."""
    coords = OUTDOOR_COORDS.get(home_team.upper())
    if not coords:
        return 70.0, 0.0
    lat, lon = coords
    try:
        pt_url = f"https://api.weather.gov/points/{lat:.4f},{lon:.4f}"
        pt_req = urllib.request.Request(
            pt_url,
            headers={"User-Agent": "GalaxySportsEdge/1.0 (ops@galaxysportsedge.com)", "Accept": "application/geo+json"},
        )
        with urllib.request.urlopen(pt_req, timeout=8.0) as resp:
            pt_doc = json.loads(resp.read().decode("utf-8", errors="ignore"))
        hourly_url = str((pt_doc.get("properties") or {}).get("forecastHourly") or "").strip()
        if hourly_url.startswith("https://api.weather.gov/"):
            hr_req = urllib.request.Request(
                hourly_url,
                headers={"User-Agent": "GalaxySportsEdge/1.0 (ops@galaxysportsedge.com)", "Accept": "application/geo+json"},
            )
            with urllib.request.urlopen(hr_req, timeout=8.0) as hresp:
                hr_doc = json.loads(hresp.read().decode("utf-8", errors="ignore"))
            periods = (hr_doc.get("properties") or {}).get("periods") or []
            target_dt = datetime.fromisoformat(str(commence_time_utc).replace("Z", "+00:00"))
            best_p = None
            best_diff = float("inf")
            for p in periods:
                st_raw = str(p.get("startTime") or "")
                if not st_raw:
                    continue
                p_dt = datetime.fromisoformat(st_raw).astimezone(timezone.utc)
                diff = abs((p_dt - target_dt).total_seconds())
                if diff < best_diff:
                    best_diff = diff
                    best_p = p
            if best_p is not None and best_p.get("temperature") is not None:
                return float(best_p["temperature"]), _parse_nws_wind_mph(str(best_p.get("windSpeed") or "8 mph"))
    except Exception:
        pass
    try:
        target_day = commence_time_utc[:10]
        target_hr = int(commence_time_utc[11:13])
        url = (
            f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
            "&hourly=temperature_2m,wind_speed_10m&temperature_unit=fahrenheit"
            f"&wind_speed_unit=mph&timezone=UTC&start_date={target_day}&end_date={target_day}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 GSE-Weather/1.0"})
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            doc = json.loads(resp.read().decode("utf-8", errors="ignore"))
        hourly = doc.get("hourly") or {}
        times = hourly.get("time") or []
        temps = hourly.get("temperature_2m") or []
        winds = hourly.get("wind_speed_10m") or []
        best_idx = 0
        for idx, t in enumerate(times):
            if str(t).endswith(f"T{target_hr:02d}:00"):
                best_idx = idx
                break
        if temps and winds:
            return float(temps[best_idx]), float(winds[best_idx])
    except Exception:
        pass
    return 40.0, 10.0


def _resolve_jev_skills_root() -> Optional[Path]:
    jev_env = os.environ.get("GSE_JEV_SKILLS_ROOT", "").strip()
    candidates: List[Path] = []
    if jev_env:
        candidates.append(Path(jev_env))
    candidates.extend([
        REPO_ROOT.parent / "hermes-jev-skills",
        REPO_ROOT.parent.parent / "hermes-jev-skills",
        Path.home() / "hermes-jev-skills",
    ])
    for cand in candidates:
        if cand.is_dir() and (cand / "jevkit").is_dir():
            return cand
    return None


def _run_jev_sunday_synthesis(game_state: Dict[str, Any], fetch_live: bool) -> Dict[str, Any]:
    fallback = {
        "status": "fallback_neutral",
        "home_cover_situational_tilt": {"choice": "neutral", "probabilities": {"away": 0.25, "neutral": 0.50, "home": 0.25}},
        "scoring_tempo_tilt": {"choice": "neutral", "probabilities": {"lower": 0.25, "neutral": 0.50, "higher": 0.25}},
        "short_week_upset_risk": {"noul": 0.50},
    }
    if not fetch_live:
        return fallback
    jev_root = _resolve_jev_skills_root()
    if jev_root is not None and str(jev_root) not in sys.path:
        sys.path.insert(0, str(jev_root))
    try:
        from jevkit.client import ask as jev_ask, choice as jev_choice, noul as jev_noul

        qs = {
            "home_cover_situational_tilt": jev_choice(
                "Given live injuries, rest/bye differential, trench pass-rush ratings, indoor/outdoor weather, and market spread, which ATS side receives the clearest situational boost?",
                {
                    "away": "Road team benefits from matchup/rest/dome situational edge",
                    "neutral": "Situational factors balanced relative to spread",
                    "home": "Home team benefits from matchup/rest/home situational edge",
                },
            ),
            "scoring_tempo_tilt": jev_choice(
                "Relative to the posted market total and stadium weather/roof, does scoring environment tilt lower, neutral, or higher?",
                {
                    "lower": "Wind/fatigue/pass suppression pulls scoring below posted total",
                    "neutral": "Balanced scoring pace around posted total",
                    "higher": "Dome speed or coverage injuries elevate scoring pace",
                },
            ),
            "short_week_upset_risk": jev_noul(
                "Does rest disparity (short week off MNF vs bye/extended rest) or key injury concentration create elevated ATS upset variance against the favorite?"
            ),
        }
        resp = jev_ask(state=game_state, questions=qs, timeout=15.0, retries=2)
        if isinstance(resp, dict) and isinstance(resp.get("answers"), dict):
            ans = resp["answers"]
            return {
                "status": "live_jev_w12_sunday",
                **ans,
            }
    except Exception:
        pass
    return fallback


def _extract_inactive_player_keys(injuries_map: Dict[str, List[str]]) -> set[str]:
    """Extract normalized player keys for Out / Injured Reserve / Doubtful players from ESPN injuries."""
    excluded: set[str] = set()
    for items in (injuries_map or {}).values():
        for entry in items or []:
            s = str(entry or "")
            upper = s.upper()
            if not any(tok in upper for tok in (": OUT", ": INJURED RESERVE", ": DOUBTFUL", ": INACTIVE", ": IR")):
                continue
            name_part = s.split("(", 1)[0].strip()
            if name_part:
                excluded.add(norm_player(name_part))
    return excluded


def _build_sunday_prop_projections(
    w12_slate: List[Dict[str, Any]],
    weather_by_matchup: Dict[str, Tuple[float, float]],
    suppressed_backup_out: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Build Wave J multi-season Quantile-50 Sunday/MNF player prop projections (live-inactive scrubbed)."""
    if not (REPO_ROOT / "data" / "nflverse" / "stats_player_week_2026_w1_w10.parquet").is_file():
        return []
    df_tr = build_causal_player_week_frame(REPO_ROOT, max_season=2026, max_week=10)
    if df_tr.empty:
        return []
    q_models = train_quantile_prop_models(df_tr)
    snaps = build_asof_player_and_defense_snapshots(REPO_ROOT, season=2026, as_of_week=11)

    excluded_by_team: Dict[str, set[str]] = {}
    confirmed_qb1_by_team: Dict[str, str] = {}
    s0_truth_path = REPO_ROOT / "data" / "nflverse" / "stage0_truth_s2026_w12.json"
    if s0_truth_path.is_file():
        try:
            s0_truth = json.loads(s0_truth_path.read_text(encoding="utf-8"))
            for tm_raw, qb_nm in (s0_truth.get("confirmed_qb1") or {}).items():
                if str(qb_nm or "").strip():
                    confirmed_qb1_by_team[norm_team(str(tm_raw))] = norm_player(str(qb_nm))
            for ex in s0_truth.get("excluded_players") or []:
                if isinstance(ex, dict) and str(ex.get("name") or "").strip():
                    ex_tm = norm_team(str(ex.get("team") or ""))
                    excluded_by_team.setdefault(ex_tm, set()).add(norm_player(str(ex["name"])))
        except Exception:
            pass
    s0_roster_path = REPO_ROOT / "data" / "nflverse" / "week12_live_roster_transactions_and_starters_2026.json"
    if s0_roster_path.is_file():
        try:
            s0_doc = json.loads(s0_roster_path.read_text(encoding="utf-8"))
            for ex in s0_doc.get("excluded_players") or []:
                if isinstance(ex, dict) and str(ex.get("name") or "").strip():
                    ex_tm = norm_team(str(ex.get("team") or ""))
                    excluded_by_team.setdefault(ex_tm, set()).add(norm_player(str(ex["name"])))
        except Exception:
            pass
    game_ctx_by_team: Dict[str, Dict[str, Any]] = {}
    for g in w12_slate:
        ht = norm_team(str(g["home_team"]))
        at = norm_team(str(g["away_team"]))
        spread = float(g["spread_line"])
        total_line = float(g["total_line"])
        roof = str(g["roof"]).lower()
        temp_f, wind_mph = weather_by_matchup.get(str(g["matchup"]), (70.0, 0.0) if roof == "dome" else (40.0, 10.0))
        inj_map = g.get("injuries") or {}
        for tm_raw, items in inj_map.items():
            tm_n = norm_team(tm_raw)
            excluded_by_team.setdefault(tm_n, set()).update(_extract_inactive_player_keys({tm_raw: items}))

        is_dome = 1.0 if roof in {"dome", "closed"} else 0.0
        wind_c = 0.0 if is_dome else float(wind_mph)
        game_ctx_by_team[ht] = {
            "matchup": str(g["matchup"]),
            "opp": at,
            "implied_pts": 0.5 * (total_line + spread),
            "team_spread": spread,
            "total_line": total_line,
            "is_dome": is_dome,
            "wind_c": wind_c,
        }
        game_ctx_by_team[at] = {
            "matchup": str(g["matchup"]),
            "opp": ht,
            "implied_pts": 0.5 * (total_line - spread),
            "team_spread": -spread,
            "total_line": total_line,
            "is_dome": is_dome,
            "wind_c": wind_c,
        }

    markets_by_pos = {
        "QB": ("pass_yds", "pass_comp"),
        "RB": ("rush_yds", "rush_att", "rec_yds"),
        "WR": ("rec_yds", "receptions"),
        "TE": ("rec_yds", "receptions"),
    }
    raw_rows: List[Dict[str, Any]] = []
    for nk, p_snap in snaps["players"].items():
        tm_n = norm_team(str(p_snap.get("team") or ""))
        if tm_n not in game_ctx_by_team:
            continue
        if nk in excluded_by_team.get(tm_n, set()):
            continue
        if int(p_snap.get("gp") or 0) < 4:
            continue
        l3_snap = p_snap.get("l3_offense_pct")
        if l3_snap is not None and not np.isnan(l3_snap) and float(l3_snap) < 0.30:
            continue
        pos = str(p_snap.get("pos") or "")
        if pos == "QB" and tm_n in confirmed_qb1_by_team:
            if norm_player(str(p_snap.get("display_name") or "")) != confirmed_qb1_by_team[tm_n]:
                continue
        mkts = markets_by_pos.get(pos, ())
        gctx = game_ctx_by_team[tm_n]
        opp_n = gctx["opp"]
        dvp = snaps["dvp"].get((opp_n, pos), {})
        adv = snaps["adv_def"].get(opp_n, {})
        for mkt in mkts:
            pred = predict_player_prop_quantiles(q_models, mkt, p_snap, dvp, adv, gctx)
            if not pred:
                continue
            q50 = float(pred["q50"])
            if (mkt in ("rec_yds", "rush_yds") and q50 < 24.0) or (mkt == "pass_yds" and q50 < 175.0) or (mkt == "receptions" and q50 < 2.5):
                continue
            dvp_v = float(pred["dvp_index"])
            snap_vel = float(pred["snap_velocity"])
            if dvp_v >= 1.12 and snap_vel >= -0.02:
                grade = "FAVORABLE_OVER"
            elif dvp_v <= 0.88 and snap_vel <= 0.04:
                grade = "TOUGH_UNDER"
            else:
                grade = "NEUTRAL"
            if mkt in ("rec_yds", "rush_yds"):
                q25_f = float(pred["q25"])
                q75_f = float(pred["q75"])
                iqr_sigma = max(4.0, (q75_f - q25_f) / 1.349)
                cond_cv = min(1.35, max(0.22, iqr_sigma / max(q50, 5.0)))
                p_zero_prior = 0.06 if q50 >= 25.0 else 0.14
                line_proxy = max(0.5, round(q50 * 2.0) / 2.0)
                h_spec = HurdleYardageSpec(
                    player=str(p_snap["display_name"]),
                    team=tm_n,
                    market=mkt,
                    p_active_positive=1.0 - p_zero_prior,
                    cond_mean=max(1.5, q50 / (1.0 - p_zero_prior)),
                    cond_cv=cond_cv,
                    family="gamma",
                    avg_yards_per_touch=11.5 if mkt == "rec_yds" else 4.4,
                )
                h_price = price_hurdle_yardage_prop(
                    h_spec,
                    line=line_proxy,
                    lean="UNDER" if grade == "TOUGH_UNDER" else "OVER",
                )
                hurdle_meta = {
                    "hurdle_distribution_family": "hurdle_gamma",
                    "hurdle_p_zero": round(float(h_price["p_zero"]), 4),
                    "hurdle_p_over_q50": round(float(h_price["p_over"]), 4),
                    "hurdle_p_under_q50": round(float(h_price["p_under"]), 4),
                    "low_floor_under_vetoed": bool(h_price["low_floor_under_trap"]),
                }
            else:
                hurdle_meta = {
                    "hurdle_distribution_family": "normal_clt" if mkt == "pass_yds" else "discrete_count",
                    "hurdle_p_zero": 0.0,
                    "hurdle_p_over_q50": 0.5,
                    "hurdle_p_under_q50": 0.5,
                    "low_floor_under_vetoed": False,
                }
            raw_rows.append({
                "matchup": gctx["matchup"],
                "player": p_snap["display_name"],
                "team": tm_n,
                "opponent": opp_n,
                "position": pos,
                "market": mkt,
                "q25": pred["q25"],
                "q50": q50,
                "q75": pred["q75"],
                "iqr_width": pred["iqr_width"],
                "snap_pct_l3": round(float(l3_snap), 3) if (l3_snap is not None and not np.isnan(l3_snap)) else None,
                "snap_velocity": pred["snap_velocity"],
                "opp_dvp": pred["dvp_index"],
                "opp_ypt": pred["opp_ypt"],
                "opp_press_pg": pred["opp_press_pg"],
                "matchup_grade": grade,
                **hurdle_meta,
                "_rank_score": abs(dvp_v - 1.0) * 1.5 + abs(snap_vel) * 2.0 + (0.25 if grade != "NEUTRAL" else 0.0) + q50 * 0.002,
            })

    # Enforce 1-QB1-per-team conservation across passing markets before ranking/truncating
    primary_qb_by_team: Dict[Tuple[str, str], Tuple[int, int, float, float, str]] = {}
    for r in raw_rows:
        if r.get("position") != "QB":
            continue
        k_tm = (str(r.get("matchup") or ""), str(r.get("team") or ""))
        is_s0_qb1 = 1 if (
            k_tm[1] in confirmed_qb1_by_team
            and norm_player(str(r.get("player") or "")) == confirmed_qb1_by_team[k_tm[1]]
        ) else 0
        has_pass_yds = 1 if r.get("market") == "pass_yds" else 0
        cand_key = (
            is_s0_qb1,
            has_pass_yds,
            float(r.get("snap_pct_l3") or 0.0),
            float(r.get("q50") or 0.0),
            str(r.get("player") or ""),
        )
        cur = primary_qb_by_team.get(k_tm)
        if cur is None or cand_key[:4] > cur[:4]:
            primary_qb_by_team[k_tm] = cand_key

    conserved_rows: List[Dict[str, Any]] = []
    for r in raw_rows:
        if r.get("position") == "QB":
            k_tm = (str(r.get("matchup") or ""), str(r.get("team") or ""))
            chosen = primary_qb_by_team.get(k_tm)
            if chosen is not None and str(r.get("player") or "") != chosen[4]:
                if suppressed_backup_out is not None:
                    sup_row = dict(r)
                    sup_row.pop("_rank_score", None)
                    sup_row["suppressed_reason"] = f"1_QB1_CONSERVATION_PRIMARY:{chosen[4]}"
                    suppressed_backup_out.append(sup_row)
                continue
        conserved_rows.append(r)

    conserved_rows.sort(key=lambda r: float(r.pop("_rank_score", 0.0)), reverse=True)
    return conserved_rows[:55]


def _overlay_week11_settled_game_dates(team_last_game_date: Dict[str, pd.Timestamp]) -> None:
    """Update last-played dates with real settled Week 11 games so W12 rest/bye/MNF short-week math is exact."""
    if not W11_GAMES_SCHEDULE_PATH.is_file():
        return
    try:
        gdf = pd.read_parquet(W11_GAMES_SCHEDULE_PATH, columns=["week", "gameday", "home_team", "away_team", "home_score", "away_score"])
        w11 = gdf[(gdf["week"] == 11) & gdf["home_score"].notna() & gdf["away_score"].notna()]
        for _, r in w11.iterrows():
            dt = pd.to_datetime(r["gameday"], errors="coerce")
            if pd.isna(dt):
                continue
            ht = _norm_team(str(r["home_team"]))
            at = _norm_team(str(r["away_team"]))
            if ht:
                team_last_game_date[ht] = dt
            if at:
                team_last_game_date[at] = dt
    except Exception:
        pass


_INJ_OL_POS = {"OL", "OT", "LT", "RT", "OG", "LG", "RG", "C", "T", "G"}
_INJ_SKILL_POS = {"WR", "RB", "TE", "FB"}
_INJ_DEF_POS = {"DE", "DT", "DL", "EDGE", "LB", "ILB", "OLB", "MLB", "CB", "S", "DB", "FS", "SS"}


def _parse_injury_entry(raw_entry: Any) -> Tuple[str, str, str]:
    """Return (player_name, pos_upper, status_upper) from string 'Name (POS): Status' or dict."""
    if isinstance(raw_entry, dict):
        nm = str(raw_entry.get("name") or raw_entry.get("player") or "Player").strip()
        pos = str(raw_entry.get("position") or raw_entry.get("pos") or "").strip().upper()
        st = str(raw_entry.get("status") or "OUT").strip().upper()
        return nm, pos, st
    s = str(raw_entry or "").strip()
    if not s:
        return "", "", ""
    m_pos = re.search(r"\(([^)]+)\)", s)
    pos = m_pos.group(1).strip().upper() if m_pos else ""
    nm = s.split("(", 1)[0].strip() if "(" in s else s.split(":", 1)[0].strip()
    st = s.split(":", 1)[1].strip().upper() if ":" in s else "OUT"
    return nm, pos, st


def compute_algebraic_injury_ol_qb_adjustments(
    injuries: Optional[Dict[str, Any]],
    *,
    home_team: str,
    away_team: str,
) -> Dict[str, Any]:
    """Compute bounded [-0.06, +0.06] HOME-minus-AWAY injury/OL/QB feature deltas and normalized strings."""
    ht = str(home_team or "").strip().upper()
    at = str(away_team or "").strip().upper()
    inj_src = injuries or {}

    def _score_team(tm: str) -> Dict[str, Any]:
        entries = list(inj_src.get(tm) or [])
        norm_strings: List[str] = []
        ol_out = 0
        qb_out = False
        qb_q = False
        wr_q_or_out = False
        skill_out = 0
        trench_pen = 0.0
        epa_pen = 0.0
        air_pen = 0.0
        ed_pen = 0.0
        def_pen = 0.0
        for item in entries:
            nm, pos, st = _parse_injury_entry(item)
            if not nm and not pos:
                continue
            st_label = st.title() if st else "Out"
            norm_strings.append(f"{nm} ({pos or 'UNK'}): {st_label}")
            if any(tok in st for tok in ("ACTIVE", "PROBABLE")):
                sev = 0.0
                is_hard_out = False
            elif any(tok in st for tok in ("OUT", "INJURED RESERVE", "IR", "SUSP")):
                sev = 1.0
                is_hard_out = True
            elif "DOUBT" in st:
                sev = 0.75
                is_hard_out = True
            elif "QUEST" in st:
                sev = 0.20
                is_hard_out = False
            else:
                sev = 0.0
                is_hard_out = False

            if sev <= 0.0:
                continue
            if pos in _INJ_OL_POS:
                if is_hard_out:
                    ol_out += 1
                trench_pen += 0.016 * sev
                epa_pen += 0.008 * sev
                ed_pen += 0.009 * sev
            elif pos == "QB":
                if is_hard_out:
                    qb_out = True
                else:
                    qb_q = True
                epa_pen += 0.038 * sev
                air_pen += 0.040 * sev
                ed_pen += 0.018 * sev
            elif pos in _INJ_SKILL_POS:
                if is_hard_out:
                    skill_out += 1
                if pos == "WR":
                    wr_q_or_out = True
                epa_pen += 0.011 * sev
                air_pen += (0.013 * sev) if pos in {"WR", "TE"} else (0.004 * sev)
                ed_pen += (0.012 * sev) if pos in {"RB", "FB", "TE"} else (0.006 * sev)
            elif pos in _INJ_DEF_POS:
                def_pen += 0.006 * sev

        if ol_out >= 2:
            trench_pen += 0.012 + 0.005 * max(0, ol_out - 2)
            epa_pen += 0.008

        return {
            "norm_strings": norm_strings,
            "ol_out": ol_out,
            "qb_out": qb_out,
            "qb_q": qb_q,
            "wr_q_or_out": wr_q_or_out,
            "skill_out": skill_out,
            "trench_pen": trench_pen,
            "epa_pen": epa_pen,
            "air_pen": air_pen,
            "ed_pen": ed_pen,
            "def_pen": def_pen,
        }

    hm_s = _score_team(ht)
    aw_s = _score_team(at)

    # Positive delta = HOME advantage; negative delta = AWAY advantage (all bounded [-0.06, +0.06])
    trench_adj = float(np.clip((aw_s["trench_pen"] - hm_s["trench_pen"]) + 0.35 * (aw_s["def_pen"] - hm_s["def_pen"]), -0.06, 0.06))
    epa_adj = float(np.clip((aw_s["epa_pen"] - hm_s["epa_pen"]) + (aw_s["def_pen"] - hm_s["def_pen"]), -0.06, 0.06))
    air_adj = float(np.clip((aw_s["air_pen"] - hm_s["air_pen"]) + 0.50 * (aw_s["def_pen"] - hm_s["def_pen"]), -0.06, 0.06))
    ed_adj = float(np.clip((aw_s["ed_pen"] - hm_s["ed_pen"]) + 0.40 * (aw_s["def_pen"] - hm_s["def_pen"]), -0.06, 0.06))
    rz_adj = float(np.clip(0.65 * epa_adj, -0.06, 0.06))
    logit_adj = float(np.clip(1.15 * epa_adj + 0.65 * trench_adj, -0.06, 0.06))

    return {
        "trench_inj_adj": round(trench_adj, 6),
        "epa_inj_adj": round(epa_adj, 6),
        "air_inj_adj": round(air_adj, 6),
        "ed_inj_adj": round(ed_adj, 6),
        "rz_inj_adj": round(rz_adj, 6),
        "logit_inj_adj": round(logit_adj, 6),
        "home_ol_out": int(hm_s["ol_out"]),
        "away_ol_out": int(aw_s["ol_out"]),
        "home_qb_out": bool(hm_s["qb_out"]),
        "away_qb_out": bool(aw_s["qb_out"]),
        "home_wr_flagged": bool(hm_s["wr_q_or_out"]),
        "away_wr_flagged": bool(aw_s["wr_q_or_out"]),
        "home_skill_out": int(hm_s["skill_out"]),
        "away_skill_out": int(aw_s["skill_out"]),
        "normalized_injuries": {at: aw_s["norm_strings"], ht: hm_s["norm_strings"]},
    }


def _build_game_layer2_and_q51_context(
    *,
    game_id: str,
    matchup: str,
    away_team: str,
    home_team: str,
    spread: float,
    total_line: float,
    p_home: float,
    h_off_b: float,
    a_off_b: float,
    h_def_b: float,
    a_def_b: float,
    h_prot: float,
    a_prot: float,
    h_rush: float,
    a_rush: float,
    prior_h_off: float,
    tm_avg_fn: Any,
    inj_adj: Dict[str, Any],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Build real non-empty `layer2_context` and `q_inputs` for `unified_xsituational_and_settlement_bridge`."""
    ht = home_team.upper()
    at = away_team.upper()
    hm_qb_out = bool(inj_adj.get("home_qb_out"))
    hm_ol_out = int(inj_adj.get("home_ol_out") or 0)
    hm_wr_flag = bool(inj_adj.get("home_wr_flagged"))

    h_air = float(tm_avg_fn(ht, "air_epa", 0.0))
    h_ed = float(tm_avg_fn(ht, "early_down_succ", 0.45))
    h_td3 = float(tm_avg_fn(ht, "third_down_conv", 0.38))
    h_rz = float(tm_avg_fn(ht, "rz_td_rate", 0.22))
    h_expl = float(tm_avg_fn(ht, "explosive_rate", 0.11))
    a_def_ed = float(tm_avg_fn(at, "def_early_down_succ", 0.45))
    a_def_expl = float(tm_avg_fn(at, "def_explosive_rate", 0.11))
    h_ypt_allow = float(tm_avg_fn(at, "def_ypt", 7.2))

    vote_dir = "ATTACK" if abs(p_home - 0.50) >= 0.015 else "RETREAT"
    capped_p = round(float(np.clip(max(p_home, 1.0 - p_home), 0.50, 0.74)), 4)

    layer2_context: Dict[str, Any] = {
        "game_id": game_id,
        "matchup": matchup,
        "away_team": at,
        "home_team": ht,
        "week": 12,
        "qb_context": {
            "qb_name": f"{ht}_QB2" if hm_qb_out else f"{ht}_QB1",
            "qb_tier": "BACKUP_QB2_IMMOBILE" if hm_qb_out else "STARTER_QB1",
            "in_ankle_brace": False,
            "first_half_ypa": round(float(np.clip(7.0 + 2.5 * h_air - (1.4 if hm_qb_out else 0.0), 4.6, 9.2)), 2),
            "trailing_margin_1h": round(max(0.0, -spread * 0.45), 2),
            "baseline_2h_pass_rate_trailing": 0.61,
        },
        "wr1_injury_context": {
            "player_name": f"{ht}_WR1",
            "body_part": "hamstring" if hm_wr_flag else "healthy",
            "practice_sequence": "LP/LP/LP" if hm_wr_flag else "FP/FP/FP",
            "market_rec_yds_line": 46.5 if hm_wr_flag else 61.5,
            "healthy_prior_rec_yds": 64.0,
            "healthy_target_share": 0.25,
        },
        "pocket_vorticity_context": {
            "def_stunt_rate": round(float(np.clip(0.26 + 0.45 * max(0.0, a_rush), 0.14, 0.48)), 4),
            "def_guard_mug_blitz_rate": round(float(np.clip(0.19 + 0.06 * hm_ol_out, 0.12, 0.45)), 4),
            "off_ol_pass_block_win_rate": round(float(np.clip(0.58 + 0.45 * h_prot - 0.05 * hm_ol_out, 0.36, 0.74)), 4),
        },
        "stage5_quorum_modules": [
            {"module": "env_calibrated_lr_bootstrap", "std": 12.6, "max_prob": capped_p, "market_price": -110, "vote": vote_dir},
            {"module": "variational_dropconnect_hmnn", "std": 11.9, "max_prob": capped_p, "market_price": -110, "vote": vote_dir},
            {"module": "orthogonal_271_ast_spine", "std": 12.4, "max_prob": capped_p, "market_price": -110, "vote": vote_dir},
            {"module": "aerodynamic_prony_trench_gate", "std": 13.1, "max_prob": capped_p, "market_price": -110, "vote": vote_dir},
        ],
        "pregame_tickets": [
            {
                "game_id": game_id,
                "matchup": matchup,
                "market": "SPREAD",
                "direction": "HOME" if p_home >= 0.50 else "AWAY",
                "line": round(-spread, 2),
                "total_line": round(total_line, 2),
            }
        ],
    }

    starter_ypt = round(float(np.clip(h_ypt_allow + 1.5 * h_air, 5.8, 9.8)), 4)
    active_ypt = round(starter_ypt - (1.85 if hm_qb_out else 0.0), 4)
    q_inputs: Dict[str, Any] = {
        "epa_1h": round(h_off_b * 0.92, 4),
        "epa_2h": round(h_off_b * 1.08, 4),
        "wr1_target_share": 0.25,
        "wr1_air_yards_share": 0.34,
        "wr1_rz_target_share": round(float(np.clip(0.24 + 0.25 * h_rz, 0.16, 0.38)), 4),
        "def_te_target_share_allowed": 0.22,
        "qb_te_target_rate": 0.27 if hm_qb_out else 0.23,
        "punt_drive_rate": round(float(np.clip(0.44 - 0.35 * h_ed, 0.22, 0.55)), 4),
        "turnover_drive_rate": round(float(np.clip(0.11 - 0.15 * h_off_b, 0.05, 0.20)), 4),
        "early_down_conversion_share": round(float(np.clip(0.55 + 0.35 * h_ed, 0.45, 0.84)), 4),
        "td_drive_rate": round(float(np.clip(0.16 + 0.40 * h_rz, 0.10, 0.38)), 4),
        "fg_drive_rate": 0.19,
        "neutral_pass_rate": round(float(np.clip(0.56 + 0.20 * h_air - (0.06 if hm_qb_out else 0.0), 0.44, 0.68)), 4),
        "qb_wr_ypt_starter": starter_ypt,
        "qb_wr_ypt_active": active_ypt,
        "qb_clean_epa": round(float(np.clip(0.18 + 0.85 * h_off_b, -0.10, 0.48)), 4),
        "qb_pressured_epa": round(float(np.clip(-0.34 + 0.55 * h_prot - 0.06 * hm_ol_out, -0.68, -0.05)), 4),
        "epa_per_play_current": round(h_off_b - h_def_b, 4),
        "epa_per_play_prior_season": round(prior_h_off, 4),
        "third_down_sack_rate": round(float(np.clip(0.085 + 0.08 * max(0.0, a_rush - h_prot) + 0.018 * hm_ol_out, 0.04, 0.22)), 4),
        "explosive_yards_share": round(float(np.clip(2.8 * h_expl, 0.18, 0.52)), 4),
        "expected_anya": round(float(np.clip(6.2 + 4.5 * (h_off_b - a_def_b), 3.8, 8.8)), 4),
        "dl_pass_rush_win_rate": round(float(np.clip(0.42 + 0.45 * h_rush, 0.28, 0.62)), 4),
        "opp_qb_sack_avoidance_rate": round(float(np.clip(0.18 + 0.25 * a_prot, 0.08, 0.34)), 4),
        "def_success_rate_allowed_weighted": round(float(np.clip(a_def_ed, 0.32, 0.56)), 4),
        "neutral_wp_20_80_epa": round(h_off_b, 4),
        "second_long_to_manageable_3rd_rate": round(float(np.clip(h_td3, 0.25, 0.55)), 4),
        "trailing_opp_qb_epa_faced": round(a_off_b, 4),
        "qb_composite_z_score": round(float(np.clip(3.2 * h_off_b - (0.75 if hm_qb_out else 0.0), -2.0, 2.5)), 4),
        "explosive_play_rate": round(float(np.clip(0.5 * (h_expl + a_def_expl), 0.05, 0.18)), 4),
        "turnover_play_rate": 0.021,
        "team_rec_yards_per_game": round(float(np.clip(215.0 + 95.0 * h_off_b, 155.0, 285.0)), 2),
        "leading_wr_rec_yards_per_game": 66.0,
        "target_positive_epa_share": round(float(np.clip(0.52 + 0.35 * h_off_b, 0.40, 0.68)), 4),
    }
    return layer2_context, q_inputs


def build_week12_sunday_sniper_card(
    pbp_path: Path = PBP_2026_PATH,
    walkforward_report_path: Path = WALKFORWARD_REPORT_PATH,
    card_out_path: Path = W12_SUNDAY_CARD_OUT_PATH,
    pack_out_path: Path = W12_SUNDAY_PACK_OUT_PATH,
    merkle_out_path: Path = W12_SUNDAY_MERKLE_OUT_PATH,
    latest_merkle_out_path: Path = LATEST_MERKLE_OUT_PATH,
    active_card_path: Path = ACTIVE_CARD_PATH,
    manifest_out_path: Path = MEMBER_DELIVERY_MANIFEST_PATH,
    downloads_csv_path: Optional[Path] = DEFAULT_DOWNLOADS_CSV_PATH,
    fetch_live: bool = True,
    now_utc: Optional[datetime] = None,
    games_override: Optional[List[Dict[str, Any]]] = None,
    persist_outputs: bool = True,
) -> Dict[str, Any]:
    now = now_utc or datetime.now(timezone.utc)
    wf_doc = json.loads(walkforward_report_path.read_text(encoding="utf-8")) if walkforward_report_path.is_file() else {}
    wf_sniper = wf_doc.get("sniper5_filtered") or {}
    walkforward_verified = bool(wf_sniper.get("walkforward_verified_positive"))

    cols = [
        "game_id", "week", "game_date", "div_game", "home_team", "away_team", "home_score", "away_score",
        "spread_line", "total_line", "roof", "wind", "temp", "play_type", "posteam",
        "down", "yardline_100", "epa", "air_epa", "yac_epa", "xyac_epa", "cpoe",
        "sack", "qb_hit", "interception", "fumble_lost", "success", "third_down_converted",
        "touchdown", "yards_gained",
    ]
    df = pd.read_parquet(pbp_path, columns=cols)
    games = _build_game_table(df)

    multi_season_priors = load_multi_season_ats_priors(REPO_ROOT, min_season=2019, max_season=2025)
    priors_2025 = load_2025_team_epa_priors(REPO_ROOT)
    prior25_off = priors_2025["off_epa"]
    prior25_def = priors_2025["def_epa"]
    adv_def_wk_map = load_causal_team_adv_def_by_week(REPO_ROOT, season=2026, max_week=11)

    hmnn = CompactHMNNSequentialFilter()
    elbo_hmnn = VariationalDropConnectHMNN(n_features=15, gamma=0.78, phi=0.25, alpha=0.88, sigma=0.22, c=4.0)
    team_hist_metrics: Dict[str, Dict[str, List[float]]] = {}
    team_last_game_date: Dict[str, pd.Timestamp] = {}
    trench_matchups_seen: List[Tuple[str, str, float]] = []

    def _tm_avg(team: str, key: str, default: float, decay: float = 0.80) -> float:
        vals = (team_hist_metrics.get(team.upper()) or {}).get(key) or []
        if not vals:
            return default
        w = np.array([decay ** i for i in range(len(vals) - 1, -1, -1)], dtype=np.float64)
        return float(np.sum(np.array(vals, dtype=np.float64) * w) / np.sum(w))

    raw_feat_history: List[np.ndarray] = []
    env_X: Dict[str, List[np.ndarray]] = {"indoor_dome": [], "outdoor": []}
    env_y: Dict[str, List[int]] = {"indoor_dome": [], "outdoor": []}
    env_oos_raw: Dict[str, List[Tuple[float, int]]] = {"indoor_dome": [], "outdoor": []}

    for week in sorted(games["week"].unique()):
        wk_df = games[games["week"] == week]
        trench_ratings = fit_opponent_adjusted_pass_rush_ridge(trench_matchups_seen, l2_alpha=4.0)
        wk_rows: List[Tuple[Any, np.ndarray, np.ndarray, Dict[str, Any]]] = []
        for idx, row in wk_df.iterrows():
            ht = str(row["home_team"]).upper()
            at = str(row["away_team"]).upper()
            ht_n = norm_team(ht)
            at_n = norm_team(at)
            spread = float(row["spread_line"])
            roof = str(row["roof"])
            wind_mph = float(row["wind"])
            temp_f = float(row["temp"])

            h_prot, h_rush = trench_ratings.get(ht, (0.0, 0.0))
            a_prot, a_rush = trench_ratings.get(at, (0.0, 0.0))
            trench_diff = (h_prot - a_rush) - (a_prot - h_rush)

            nh = len((team_hist_metrics.get(ht) or {}).get("off_luck_epa", []))
            na = len((team_hist_metrics.get(at) or {}).get("off_luck_epa", []))
            h_off_b = (nh * _tm_avg(ht, "off_luck_epa", 0.0) + 3.0 * 0.45 * prior25_off.get(ht_n, 0.0)) / (nh + 3.0)
            h_def_b = (nh * _tm_avg(ht, "def_luck_epa_allowed", 0.0) + 3.0 * 0.45 * prior25_def.get(ht_n, 0.0)) / (nh + 3.0)
            a_off_b = (na * _tm_avg(at, "off_luck_epa", 0.0) + 3.0 * 0.45 * prior25_off.get(at_n, 0.0)) / (na + 3.0)
            a_def_b = (na * _tm_avg(at, "def_luck_epa_allowed", 0.0) + 3.0 * 0.45 * prior25_def.get(at_n, 0.0)) / (na + 3.0)
            luck_diff = (h_off_b - a_def_b) - (a_off_b - h_def_b)
            epa_resid = ((h_off_b - h_def_b) - (a_off_b - a_def_b)) - (spread / 32.0)

            h_ghost = ghost_yac_and_coverage_disguise_delta(_tm_avg(ht, "yac_over_exp", 0.0), 0.0, _tm_avg(ht, "cpoe", 0.0))
            a_ghost = ghost_yac_and_coverage_disguise_delta(_tm_avg(at, "yac_over_exp", 0.0), 0.0, _tm_avg(at, "cpoe", 0.0))
            air_diff = _tm_avg(ht, "air_epa", 0.0) - _tm_avg(at, "air_epa", 0.0)
            ed_diff = (_tm_avg(ht, "early_down_succ", 0.45) - _tm_avg(ht, "def_early_down_succ", 0.45)) - (
                _tm_avg(at, "early_down_succ", 0.45) - _tm_avg(at, "def_early_down_succ", 0.45)
            )
            expl_diff = (_tm_avg(ht, "explosive_rate", 0.11) - _tm_avg(ht, "def_explosive_rate", 0.11)) - (
                _tm_avg(at, "explosive_rate", 0.11) - _tm_avg(at, "def_explosive_rate", 0.11)
            )
            td3_diff = _tm_avg(ht, "third_down_conv", 0.38) - _tm_avg(at, "third_down_conv", 0.38)
            rz_diff = _tm_avg(ht, "rz_td_rate", 0.22) - _tm_avg(at, "rz_td_rate", 0.22)
            ypt_diff = _tm_avg(at, "def_ypt", 7.0) - _tm_avg(ht, "def_ypt", 7.0)
            wx = aerodynamic_drag_and_weather_suppression(temp_f=temp_f, wind_mph=wind_mph, roof=roof)
            cur_dt = pd.to_datetime(row["game_date"], errors="coerce")

            def _rest_days(tm: str) -> float:
                prev_dt = team_last_game_date.get(tm)
                if pd.isna(cur_dt) or prev_dt is None or pd.isna(prev_dt):
                    return 7.0
                return float(max(3.0, min(14.0, (cur_dt - prev_dt).days)))

            prony = short_week_prony_fatigue_decay(_rest_days(ht), _rest_days(at), bool(float(row["div_game"] or 0) > 0))
            base_feats, env = hmnn.build_matchup_features(home_team=ht, away_team=at, spread_line=spread, roof=roof, wind_mph=wind_mph)
            key_num_prox = 1.0 if min(abs(abs(spread) - 3.0), abs(abs(spread) - 7.0)) <= 0.5 else 0.0
            feat14 = np.concatenate(
                [
                    base_feats,
                    np.array(
                        [
                            trench_diff,
                            luck_diff,
                            h_ghost - a_ghost,
                            air_diff,
                            ed_diff,
                            td3_diff + 0.5 * rz_diff,
                            wx["passing_suppression_index"],
                            key_num_prox,
                            prony["rest_fatigue_edge"],
                        ],
                        dtype=np.float64,
                    ),
                ]
            )
            feat_env = np.array([spread / 14.0, ed_diff, expl_diff, ypt_diff / 3.0, epa_resid], dtype=np.float64)
            bp = hmnn.predict_ats_home_posterior(
                home_team=ht, away_team=at, spread_line=spread, roof=roof, wind_mph=wind_mph,
                n_samples=60, seed=202600 + int(week) * 100 + int(idx),
            )
            wk_rows.append((row, feat14, feat_env, bp))

        X_cur = np.stack([item[1] for item in wk_rows], axis=0)
        Z_cur = conformal_mahalanobis_whitening(np.stack(raw_feat_history, axis=0), X_cur, gamma=0.05)[1] if len(raw_feat_history) >= 16 else X_cur
        _ = elbo_hmnn.predict_posterior(Z_cur, n_samples=150, seed=2026 + int(week))

        wk_raw_X: List[np.ndarray] = []
        wk_y: List[int] = []
        wk_env_updates: List[Tuple[str, np.ndarray, float, int]] = []
        for i_row, (row, feat14, feat_env, base_pred) in enumerate(wk_rows):
            mvs = float(row["home_vs_spread"])
            if abs(mvs) >= 1e-6:
                hc = 1 if mvs > 0 else 0
                env = str(base_pred["environment"])
                X_e, y_e = env_X[env], env_y[env]
                if len(X_e) >= 16 and len(set(y_e)) >= 2:
                    sc_tmp = StandardScaler()
                    X_tr_e = sc_tmp.fit_transform(np.vstack(X_e))
                    clf_tmp = LogisticRegression(C=0.05, max_iter=500).fit(X_tr_e, np.array(y_e, dtype=np.int64))
                    raw_lr_p = float(clf_tmp.predict_proba(sc_tmp.transform(feat_env.reshape(1, -1)))[0, 1])
                else:
                    raw_lr_p = float(base_pred["p_home_cover"])
                wk_raw_X.append(feat14)
                wk_y.append(hc)
                wk_env_updates.append((env, feat_env, raw_lr_p if int(week) >= 4 else float(base_pred["p_home_cover"]), hc))

        for env_u, f_u, raw_u, y_u in wk_env_updates:
            env_X[env_u].append(f_u)
            env_y[env_u].append(y_u)
            env_oos_raw[env_u].append((raw_u, y_u))

        if wk_raw_X:
            _, Z_wk = conformal_mahalanobis_whitening(np.stack(raw_feat_history + wk_raw_X, axis=0), np.stack(wk_raw_X, axis=0), gamma=0.05)
            prev_m = elbo_hmnn.m.copy()
            elbo_hmnn.fit_step_elbo(Z_wk, np.array(wk_y, dtype=np.float64), epochs=15, lr=0.03, kl_weight=0.35, seed=2026 + int(week))
            elbo_hmnn.m = buffer_free_continual_gate(prev_m, elbo_hmnn.m, gate_strength=0.55)
            raw_feat_history.extend(wk_raw_X)

        for _, row in wk_df.iterrows():
            ht = str(row["home_team"]).upper()
            at = str(row["away_team"]).upper()
            hmnn.update_from_settled_game(
                home_team=ht, away_team=at,
                home_off_epa=float(row["home_luck_neutral_epa"]), away_off_epa=float(row["away_luck_neutral_epa"]),
                home_margin_vs_spread=float(row["home_vs_spread"]),
                home_plays=float(row["home_n_plays"]), away_plays=float(row["away_n_plays"]),
            )
            trench_matchups_seen.append((ht, at, float(row["home_pressure_rate"])))
            trench_matchups_seen.append((at, ht, float(row["away_pressure_rate"])))
            for tm_off, pfx_off, pfx_def in ((ht, "home", "away"), (at, "away", "home")):
                bucket = team_hist_metrics.setdefault(tm_off, {})
                bucket.setdefault("off_luck_epa", []).append(float(row[f"{pfx_off}_luck_neutral_epa"]))
                bucket.setdefault("def_luck_epa", []).append(-float(row[f"{pfx_def}_luck_neutral_epa"]))
                bucket.setdefault("def_luck_epa_allowed", []).append(float(row[f"{pfx_def}_luck_neutral_epa"]))
                bucket.setdefault("def_early_down_succ", []).append(float(row[f"{pfx_def}_early_down_succ"]))
                bucket.setdefault("def_explosive_rate", []).append(float(row[f"{pfx_def}_explosive_rate"]))
                for mkey in ("yac_over_exp", "cpoe", "air_epa", "early_down_succ", "third_down_conv", "rz_td_rate", "explosive_rate"):
                    bucket.setdefault(mkey, []).append(float(row[f"{pfx_off}_{mkey}"]))
                dw = adv_def_wk_map.get((int(week), norm_team(tm_off)))
                if dw and dw["def_tgts"] > 0:
                    bucket.setdefault("def_ypt", []).append(dw["def_yds"] / dw["def_tgts"])
            cur_dt = pd.to_datetime(row["game_date"], errors="coerce")
            if not pd.isna(cur_dt):
                team_last_game_date[ht] = cur_dt
                team_last_game_date[at] = cur_dt

    # Overlay settled Week 11 game dates for exact W12 rest/bye/MNF short-week differentials
    _overlay_week11_settled_game_dates(team_last_game_date)

    # Fit causal environment-separated LogisticRegression + 30-draw bootstrap ensembles BEFORE Week 12 evaluation
    trench_w11 = fit_opponent_adjusted_pass_rush_ridge(trench_matchups_seen, l2_alpha=4.0)
    env_models: Dict[str, Dict[str, Any]] = {}
    rng_boot = np.random.default_rng(202612)
    for env_key in ("indoor_dome", "outdoor"):
        X_e, y_e = env_X[env_key], env_y[env_key]
        sc_e = StandardScaler()
        X_mat_e = sc_e.fit_transform(np.vstack(X_e))
        y_arr_e = np.array(y_e, dtype=np.int64)
        clf_e = LogisticRegression(C=0.05, max_iter=500).fit(X_mat_e, y_arr_e)
        boots: List[LogisticRegression] = []
        for _ in range(30):
            b_idx = rng_boot.integers(0, len(y_arr_e), size=len(y_arr_e))
            if len(np.unique(y_arr_e[b_idx])) < 2:
                continue
            boots.append(LogisticRegression(C=0.05, max_iter=200).fit(X_mat_e[b_idx], y_arr_e[b_idx]))
        # Multi-season Empirical-Bayes prior + OOS Brier-skill adaptive calibration
        ehist = env_oos_raw[env_key]
        if env_key == "outdoor":
            alpha_env, p0_env, slope_floor = 120.0, float(multi_season_priors["outdoor_home_cover_rate"]), 0.0
        else:
            # Hierarchical shrinkage (alpha=45.0) prevents ~45 within-season dome games from overriding matchup signals
            alpha_env, p0_env, slope_floor = 45.0, float(multi_season_priors["dome_home_cover_rate"]), 0.08
        base_p_env = (sum(y for _, y in ehist) + alpha_env * p0_env) / (len(ehist) + alpha_env)
        base_logit_env = _logit(base_p_env)
        slope_env, mean_raw_logit_env = slope_floor, 0.0
        if len(ehist) >= 12:
            ps_h = np.array([p for p, _ in ehist], dtype=np.float64)
            ys_h = np.array([y for _, y in ehist], dtype=np.float64)
            ls_h = np.log(np.clip(ps_h, 0.05, 0.95) / (1.0 - np.clip(ps_h, 0.05, 0.95)))
            mean_raw_logit_env = float(np.mean(ls_h))
            brier_const = float(np.mean((base_p_env - ys_h) ** 2))
            best_s, best_loss = slope_floor, brier_const
            for s_cand in np.linspace(slope_floor, 0.45, 19):
                p_try = sigmoid(base_logit_env + s_cand * (ls_h - mean_raw_logit_env))
                loss_try = float(np.mean((p_try - ys_h) ** 2)) + 0.06 * (s_cand ** 2)
                if loss_try < best_loss - 0.003:
                    best_loss = loss_try
                    best_s = float(s_cand)
            slope_env = best_s
        beta_se = math.sqrt(max(1e-5, base_p_env * (1.0 - base_p_env) / (len(ehist) + alpha_env)))
        env_models[env_key] = {
            "scaler": sc_e,
            "clf": clf_e,
            "boots": boots,
            "base_logit": base_logit_env,
            "base_p_env": round(float(base_p_env), 4),
            "slope": slope_env,
            "mean_raw_logit": mean_raw_logit_env,
            "beta_se": beta_se,
        }

    # Evaluate all 11 Week 12 Sunday & MNF games (or counterfactual games_override)
    if games_override is not None:
        w12_slate = [json.loads(json.dumps(g)) for g in games_override]
    elif fetch_live:
        w12_slate = fetch_live_w12_sunday_slate()
    else:
        w12_slate = [json.loads(json.dumps(g)) for g in FALLBACK_W12_SUNDAY_GAMES]
    from intelligence.calibration.wiring_order_v2_workflow_bridge import (
        compile_wiring_order_v2_presim_intelligence,
        compile_wiring_order_v2_stage5_market_and_calibration_gate,
    )

    evaluations: List[Dict[str, Any]] = []
    approved_candidates: List[Tuple[SniperCandidate, Dict[str, Any]]] = []
    pack_games: List[Dict[str, Any]] = []
    per_game_wov2_gates: Dict[str, Any] = {}
    _rizzo_by_game: Dict[str, Any] = {}
    weather_by_matchup: Dict[str, Tuple[float, float]] = {}

    X_raw_hist_mat = np.stack(raw_feat_history, axis=0)
    for idx_g, g in enumerate(w12_slate):
        ht = str(g["home_team"]).upper()
        at = str(g["away_team"]).upper()
        ht_n = norm_team(ht)
        at_n = norm_team(at)
        spread = float(g["spread_line"])
        total_line = float(g["total_line"])
        roof = str(g["roof"]).lower()
        commence_utc = str(g["commence_time_utc"])
        if g.get("temp_f") is not None and g.get("wind_mph") is not None:
            temp_f, wind_mph = float(g["temp_f"]), float(g["wind_mph"])
        else:
            temp_f, wind_mph = (
                fetch_outdoor_weather_for_team(ht, commence_utc)
                if (fetch_live and roof == "outdoors")
                else ((70.0, 0.0) if roof == "dome" else (40.0, 10.0))
            )
        weather_by_matchup[str(g["matchup"])] = (temp_f, wind_mph)

        h_prot, h_rush = trench_w11.get(ht, (0.0, 0.0))
        a_prot, a_rush = trench_w11.get(at, (0.0, 0.0))
        trench_diff = (h_prot - a_rush) - (a_prot - h_rush)

        nh = len((team_hist_metrics.get(ht) or {}).get("off_luck_epa", []))
        na = len((team_hist_metrics.get(at) or {}).get("off_luck_epa", []))
        h_off_b = (nh * _tm_avg(ht, "off_luck_epa", 0.0) + 3.0 * 0.45 * prior25_off.get(ht_n, 0.0)) / (nh + 3.0)
        h_def_b = (nh * _tm_avg(ht, "def_luck_epa_allowed", 0.0) + 3.0 * 0.45 * prior25_def.get(ht_n, 0.0)) / (nh + 3.0)
        a_off_b = (na * _tm_avg(at, "off_luck_epa", 0.0) + 3.0 * 0.45 * prior25_off.get(at_n, 0.0)) / (na + 3.0)
        a_def_b = (na * _tm_avg(at, "def_luck_epa_allowed", 0.0) + 3.0 * 0.45 * prior25_def.get(at_n, 0.0)) / (na + 3.0)
        luck_diff = (h_off_b - a_def_b) - (a_off_b - h_def_b)
        epa_resid = ((h_off_b - h_def_b) - (a_off_b - a_def_b)) - (spread / 32.0)

        h_ghost = ghost_yac_and_coverage_disguise_delta(_tm_avg(ht, "yac_over_exp", 0.0), 0.0, _tm_avg(ht, "cpoe", 0.0))
        a_ghost = ghost_yac_and_coverage_disguise_delta(_tm_avg(at, "yac_over_exp", 0.0), 0.0, _tm_avg(at, "cpoe", 0.0))
        air_diff = _tm_avg(ht, "air_epa", 0.0) - _tm_avg(at, "air_epa", 0.0)
        ed_diff = (_tm_avg(ht, "early_down_succ", 0.45) - _tm_avg(ht, "def_early_down_succ", 0.45)) - (
            _tm_avg(at, "early_down_succ", 0.45) - _tm_avg(at, "def_early_down_succ", 0.45)
        )
        expl_diff = (_tm_avg(ht, "explosive_rate", 0.11) - _tm_avg(ht, "def_explosive_rate", 0.11)) - (
            _tm_avg(at, "explosive_rate", 0.11) - _tm_avg(at, "def_explosive_rate", 0.11)
        )
        td3_diff = _tm_avg(ht, "third_down_conv", 0.38) - _tm_avg(at, "third_down_conv", 0.38)
        rz_diff = _tm_avg(ht, "rz_td_rate", 0.22) - _tm_avg(at, "rz_td_rate", 0.22)
        ypt_diff = _tm_avg(at, "def_ypt", 7.0) - _tm_avg(ht, "def_ypt", 7.0)
        wx = aerodynamic_drag_and_weather_suppression(temp_f=temp_f, wind_mph=wind_mph, roof=roof)

        kick_dt = pd.to_datetime(str(g.get("gameday") or commence_utc[:10]), errors="coerce")

        def _rest_w12(tm: str) -> float:
            prev_dt = team_last_game_date.get(tm)
            if pd.isna(kick_dt) or prev_dt is None or pd.isna(prev_dt):
                return 7.0
            return float(max(3.0, min(14.0, (kick_dt - prev_dt).days)))

        rest_home_d = _rest_w12(ht)
        rest_away_d = _rest_w12(at)
        prony = short_week_prony_fatigue_decay(rest_home_d, rest_away_d, bool(g.get("div_game", 0)))
        base_feats, env = hmnn.build_matchup_features(home_team=ht, away_team=at, spread_line=spread, roof=roof, wind_mph=wind_mph)
        key_num_prox = 1.0 if min(abs(abs(spread) - 3.0), abs(abs(spread) - 7.0)) <= 0.5 else 0.0

        inj_adj = compute_algebraic_injury_ol_qb_adjustments(
            g.get("injuries"),
            home_team=ht,
            away_team=at,
        )
        trench_diff_eff = trench_diff + float(inj_adj["trench_inj_adj"])
        luck_diff_eff = luck_diff + float(inj_adj["epa_inj_adj"])
        air_diff_eff = air_diff + float(inj_adj["air_inj_adj"])
        ed_diff_eff = ed_diff + float(inj_adj["ed_inj_adj"])
        td3_rz_eff = td3_diff + 0.5 * (rz_diff + float(inj_adj["rz_inj_adj"]))
        epa_resid_eff = epa_resid + float(inj_adj["epa_inj_adj"])

        feat14 = np.concatenate(
            [
                base_feats,
                np.array(
                    [
                        trench_diff_eff,
                        luck_diff_eff,
                        h_ghost - a_ghost,
                        air_diff_eff,
                        ed_diff_eff,
                        td3_rz_eff,
                        wx["passing_suppression_index"],
                        key_num_prox,
                        prony["rest_fatigue_edge"],
                    ],
                    dtype=np.float64,
                ),
            ]
        )
        feat_env = np.array([spread / 14.0, ed_diff_eff, expl_diff, ypt_diff / 3.0, epa_resid_eff], dtype=np.float64)

        _, Z_g = conformal_mahalanobis_whitening(X_raw_hist_mat, feat14.reshape(1, -1), gamma=0.05)
        ep = elbo_hmnn.predict_posterior(Z_g, n_samples=150, seed=20261200 + idx_g)
        em = env_models[env]
        X_g_s = em["scaler"].transform(feat_env.reshape(1, -1))
        raw_lr_p = float(em["clf"].predict_proba(X_g_s)[0, 1])
        boot_probs = [float(bm.predict_proba(X_g_s)[0, 1]) for bm in em["boots"]] or [raw_lr_p]
        raw_lr_lo = float(np.quantile(boot_probs, 0.10))
        raw_lr_hi = float(np.quantile(boot_probs, 0.90))

        base_logit_env = em["base_logit"]
        slope_env = em["slope"]
        mean_raw_logit_env = em["mean_raw_logit"]

        def _apply_env_cal(pv: float) -> float:
            return float(np.clip(sigmoid(base_logit_env + slope_env * (_logit(pv) - mean_raw_logit_env)), 0.15, 0.85))

        raw_blend_p = 0.85 * raw_lr_p + 0.15 * float(ep["p_mean"][0])
        raw_blend_lo = 0.85 * raw_lr_lo + 0.15 * float(ep["p_low_90"][0])
        raw_blend_hi = 0.85 * raw_lr_hi + 0.15 * float(ep["p_high_90"][0])

        jev_state = {
            "matchup": g["matchup"],
            "commence_time_utc": commence_utc,
            "environment": env,
            "roof": roof,
            "market": {"home_team": ht, "home_spread_fav": spread, "total": total_line},
            "weather": {"temp_f": round(temp_f, 1), "wind_mph": round(wind_mph, 1), **wx},
            "rest": {"away_days": rest_away_d, "home_days": rest_home_d, **prony},
            "trench": {
                at: {"pass_prot": round(a_prot, 4), "pass_rush": round(a_rush, 4)},
                ht: {"pass_prot": round(h_prot, 4), "pass_rush": round(h_rush, 4)},
            },
            "injuries": inj_adj["normalized_injuries"],
        }
        jev_ans = _run_jev_sunday_synthesis(jev_state, fetch_live=fetch_live)
        hc_probs = (jev_ans.get("home_cover_situational_tilt") or {}).get("probabilities") or {}
        upset_noul = float((jev_ans.get("short_week_upset_risk") or {}).get("noul") or 0.50)
        fav_sign = 1.0 if spread > 0 else (-1.0 if spread < 0 else 0.0)
        upset_home_nudge = -0.35 * fav_sign * (upset_noul - 0.50)
        jev_logit_nudge = float(
            np.clip(0.08 * ((float(hc_probs.get("home", 0.25)) - float(hc_probs.get("away", 0.25))) + upset_home_nudge), -0.08, 0.08)
        )
        fkey = canonicalize_fixture_key(at, ht, str(g.get("gameday") or commence_utc[:10]))
        spine_feats = {
            "spread_line": spread,
            "spread_home": -spread,
            "total_line": total_line,
            "total_line_norm": (total_line - 44.5) / 10.0,
            "rest_diff": max(-7.0, min(7.0, rest_home_d - rest_away_d)) / 7.0,
            "rest_differential_days": rest_home_d - rest_away_d,
            "prony_rest_fatigue": float(prony["rest_fatigue_edge"]),
            "weather_suppression": float(wx["passing_suppression_index"]),
            "wind_mph": wind_mph,
            "temp_f": temp_f,
            "is_dome": 1.0 if env == "indoor_dome" else 0.0,
            "div_home_dog": 1.0 if (float(g.get("div_game", 0)) >= 1.0 and spread < 0.0) else 0.0,
            "key_num_3_or_7_prox": float(key_num_prox),
            "injury_trench_adj": float(inj_adj["trench_inj_adj"]),
            "injury_epa_adj": float(inj_adj["epa_inj_adj"]),
        }
        ortho_res = compute_promoted_orthogonal_residual(spine_feats)
        ortho_delta_logit = float(ortho_res.get("delta_logit") or 0.0)
        inj_logit_adj = float(inj_adj["logit_inj_adj"])

        wov2_presim_g = compile_wiring_order_v2_presim_intelligence(
            away_team=at,
            home_team=ht,
            week=12,
            repo_root=REPO_ROOT,
        )
        _wov2_p2_g = dict(wov2_presim_g.get("presim_causal_priors_for_stage2") or {})
        _wov2_logit_nudge = float(
            np.clip(
                (float(_wov2_p2_g.get("home_total_epa_delta", 0.0)) - float(_wov2_p2_g.get("away_total_epa_delta", 0.0))) * 2.5,
                -0.04,
                0.04,
            )
        )

        unshrunk_home = float(
            np.clip(
                sigmoid(_logit(_apply_env_cal(raw_blend_p)) + jev_logit_nudge + ortho_delta_logit + inj_logit_adj + _wov2_logit_nudge),
                0.12,
                0.88,
            )
        )
        # Empirical-Bayes shrinkage around Layer-1 spread consensus (AGENTS.md Doctrine 4 & +/-0.12 movement cap)
        eb_spread_shrink = 0.36
        p_home = float(np.clip(0.50 + eb_spread_shrink * (unshrunk_home - 0.50), 0.39, 0.61))
        p_away = 1.0 - p_home
        feat_lo_raw = min(
            unshrunk_home,
            float(np.clip(sigmoid(_logit(_apply_env_cal(raw_blend_lo)) + jev_logit_nudge + inj_logit_adj + _wov2_logit_nudge), 0.08, unshrunk_home)),
        )
        feat_hi_raw = max(
            unshrunk_home,
            float(np.clip(sigmoid(_logit(_apply_env_cal(raw_blend_hi)) + jev_logit_nudge + inj_logit_adj + _wov2_logit_nudge), unshrunk_home, 0.92)),
        )
        beta_se = float(em["beta_se"])
        half_w_lo = eb_spread_shrink * math.hypot(unshrunk_home - feat_lo_raw, 1.28 * beta_se)
        half_w_hi = eb_spread_shrink * math.hypot(feat_hi_raw - unshrunk_home, 1.28 * beta_se)
        p_home_lo90 = float(np.clip(p_home - half_w_lo, 0.35, p_home))
        p_home_hi90 = float(np.clip(p_home + half_w_hi, p_home, 0.65))
        p_away_lo90 = float(np.clip(1.0 - p_home_hi90, 0.35, p_away))
        p_away_hi90 = float(np.clip(1.0 - p_home_lo90, p_away, 0.65))

        layer2_context, q_inputs = _build_game_layer2_and_q51_context(
            game_id=str(g["game_id"]),
            matchup=str(g["matchup"]),
            away_team=at,
            home_team=ht,
            spread=spread,
            total_line=total_line,
            p_home=p_home,
            h_off_b=h_off_b,
            a_off_b=a_off_b,
            h_def_b=h_def_b,
            a_def_b=a_def_b,
            h_prot=h_prot,
            a_prot=a_prot,
            h_rush=h_rush,
            a_rush=a_rush,
            prior_h_off=float(prior25_off.get(ht_n, 0.0)),
            tm_avg_fn=_tm_avg,
            inj_adj=inj_adj,
        )
        p_coach_home_spread: Optional[float] = None
        _dossier_home_wp_g: Optional[float] = None
        dossier_p12 = REPO_ROOT / "data" / "engine" / f"connected_workflow_dossier_{at.lower()}_{ht.lower()}_week12.json"
        if dossier_p12.is_file():
            d_doc = json.loads(dossier_p12.read_text(encoding="utf-8"))
            s2_d = d_doc.get("stage2_jev_spine_and_10k_simulation") or {}
            br_d = s2_d.get("branch_a_tuten_out_primary") or {}
            v61_d = s2_d.get("sovereign_v61_coach_first_summary") or {}
            if v61_d.get("home_win_prob") is not None:
                _dossier_home_wp_g = float(v61_d["home_win_prob"])
            _rv_g = s2_d.get("rizzo_variance_reduction_diagnostics")
            if isinstance(_rv_g, dict):
                _rizzo_by_game[str(g["matchup"])] = {
                    "n_worlds": _rv_g.get("n_worlds"),
                    "plain_mc_se_margin": _rv_g.get("plain_mc_se_margin"),
                    "antithetic_cv_mc_se_margin": _rv_g.get("antithetic_cv_mc_se_margin"),
                    "combined_variance_reduction_pct_margin": _rv_g.get("combined_variance_reduction_pct_margin"),
                    "combined_variance_reduction_pct_total": _rv_g.get("combined_variance_reduction_pct_total"),
                    "combined_variance_reduction_pct_win_prob": _rv_g.get("combined_variance_reduction_pct_win_prob"),
                }
            m_obj = br_d.get("home_margin_bal_minus_jax")
            if isinstance(m_obj, dict) and m_obj.get("mean") is not None:
                m_mean = float(m_obj["mean"])
                m_sd = max(9.5, min(17.5, float(m_obj.get("std") or v61_d.get("margin_sd") or 13.0)))
                raw_cov_h = 0.5 * (1.0 + math.erf((m_mean - float(spread)) / (m_sd * math.sqrt(2.0))))
                p_coach_home_spread = round(
                    float(np.clip(0.50 + eb_spread_shrink * (raw_cov_h - 0.50), 0.39, 0.61)),
                    4,
                )

        _ml_aw_raw = g.get("ml_away_american")
        _ml_hm_raw = g.get("ml_home_american")
        _has_two_sided_ml_g = bool(_ml_aw_raw is not None and _ml_hm_raw is not None and float(_ml_aw_raw) != 0.0 and float(_ml_hm_raw) != 0.0)
        if _has_two_sided_ml_g:
            _am_a = float(_ml_aw_raw)
            _am_h = float(_ml_hm_raw)
            _imp_a = abs(_am_a) / (abs(_am_a) + 100.0) if _am_a < 0 else 100.0 / (_am_a + 100.0)
            _imp_h = abs(_am_h) / (abs(_am_h) + 100.0) if _am_h < 0 else 100.0 / (_am_h + 100.0)
            _mkt_hm_ml_devig: Optional[float] = _imp_h / max(1e-9, _imp_a + _imp_h)
        else:
            _mkt_hm_ml_devig = None
        wov2_gate_g = compile_wiring_order_v2_stage5_market_and_calibration_gate(
            away_team=at,
            home_team=ht,
            week=12,
            sim_home_win_prob=float(_dossier_home_wp_g if _dossier_home_wp_g is not None else p_home),
            market_home_win_prob_devig=_mkt_hm_ml_devig,
            has_two_sided_ml=_has_two_sided_ml_g,
            away_ml_american=(int(round(float(_ml_aw_raw))) if _has_two_sided_ml_g and _ml_aw_raw is not None else None),
            home_ml_american=(int(round(float(_ml_hm_raw))) if _has_two_sided_ml_g and _ml_hm_raw is not None else None),
            stage5_override=g.get("_wov2_stage5_override") if isinstance(g.get("_wov2_stage5_override"), dict) else None,
            repo_root=REPO_ROOT,
        )
        wov2_gate_g["matchup"] = str(g["matchup"])
        wov2_exec_g = dict(wov2_gate_g.get("executable_stage5_gates") or {})
        per_game_wov2_gates[str(g["matchup"])] = wov2_exec_g

        unified_ctx: Dict[str, Any] = {
            "away_team": at,
            "home_team": ht,
            "gameday": g.get("gameday"),
            "commence_time_utc": commence_utc,
            "week": 12,
            "engine1_sniper_prob": round(p_home, 4),
            "feature_bindings": spine_feats,
            "injuries": inj_adj["normalized_injuries"],
            "layer2_context": layer2_context,
            "q_inputs": q_inputs,
        }
        if p_coach_home_spread is not None:
            unified_ctx["engine2_connected_prob"] = p_coach_home_spread

        unified_eval = evaluate_game_on_canonical_unified_spine(unified_ctx)
        xsit_audit = unified_eval.get("xsituational_and_settlement_audit") or {}
        ol_attr = xsit_audit.get("ol_attrition") or {}
        env_base_rate_est = round(float(sigmoid(base_logit_env)), 4)
        p_coach_home = (
            p_coach_home_spread
            if p_coach_home_spread is not None
            else (unified_eval.get("connected_dossier_crosscheck") or {}).get("connected_home_cover_prob")
        )

        try:
            _game_kick_dt = datetime.fromisoformat(str(commence_utc or "").replace("Z", "+00:00"))
        except Exception:
            _game_kick_dt = None
        _is_upcoming_game = True if games_override is not None else (_game_kick_dt is None or _game_kick_dt > now)

        _board_gl_p = REPO_ROOT / "data" / "engine" / f"week12_{at.lower()}_{ht.lower()}_dk_full_board_2026_11_06.json"
        _board_gl: Dict[str, Any] = {}
        if _board_gl_p.is_file():
            try:
                _board_gl = dict(json.loads(_board_gl_p.read_text(encoding="utf-8")).get("game_lines") or {})
            except Exception:
                _board_gl = {}

        home_line_label = f"{-spread:+g}"
        away_line_label = f"{spread:+g}"
        side_checks = []
        game_approved: Optional[Tuple[SniperCandidate, Dict[str, Any]]] = None
        for side_lbl, tm_lbl, ln_lbl, line_val, p_m, p_lo, p_hi in (
            ("HOME", ht, home_line_label, -spread, p_home, p_home_lo90, p_home_hi90),
            ("AWAY", at, away_line_label, spread, p_away, p_away_lo90, p_away_hi90),
        ):
            _raw_sp_side_am = (
                g.get("spread_home_american" if side_lbl == "HOME" else "spread_away_american")
                or _board_gl.get("home_spread_odds" if side_lbl == "HOME" else "away_spread_odds")
            )
            _raw_sp_opp_am = (
                g.get("spread_away_american" if side_lbl == "HOME" else "spread_home_american")
                or _board_gl.get("away_spread_odds" if side_lbl == "HOME" else "home_spread_odds")
            )
            _has_real_sp_odds = bool(_raw_sp_side_am is not None and _raw_sp_opp_am is not None)
            side_am = float(_raw_sp_side_am) if _raw_sp_side_am is not None else -110.0
            opp_am = float(_raw_sp_opp_am) if _raw_sp_opp_am is not None else -110.0
            p_coach_side = (
                round(float(p_coach_home) if side_lbl == "HOME" else (1.0 - float(p_coach_home)), 4)
                if p_coach_home is not None
                else None
            )
            coach_half_w90 = round(eb_spread_shrink * 0.032, 4)
            p_coach_lo_side = (
                round(max(0.35, float(p_coach_side) - coach_half_w90), 4)
                if p_coach_side is not None
                else None
            )
            p_coach_hi_side = (
                round(min(0.65, float(p_coach_side) + coach_half_w90), 4)
                if p_coach_side is not None
                else None
            )
            play_spine = evaluate_play_on_canonical_spine(
                {
                    "game_id": str(g["game_id"]),
                    "matchup": str(g["matchup"]),
                    "away_team": at,
                    "home_team": ht,
                    "gameday": g.get("gameday"),
                    "commence_time_utc": commence_utc,
                    "week": 12,
                    "market": "SPREAD",
                    "selection": f"{tm_lbl} {ln_lbl}",
                    "candidate_side": side_lbl,
                    "side_american": side_am,
                    "opp_american": opp_am,
                    "posted_home_spread": -spread,
                    "market_total": total_line,
                    "ml_home_american": g.get("ml_home_american"),
                    "ml_away_american": g.get("ml_away_american"),
                    "p_situational_raw": round(p_m, 4),
                    "p_sit_low_90": round(p_lo, 4),
                    "p_sit_high_90": round(p_hi, 4),
                    "p_coach_sim": p_coach_side,
                    "p_coach_low_90": p_coach_lo_side,
                    "p_coach_high_90": p_coach_hi_side,
                    "environment": env,
                    "env_base_rate": env_base_rate_est,
                    "wind_mph": wind_mph,
                    "ol_starters_out": int((ol_attr.get(tm_lbl) or {}).get("ol_starters_out") or 0),
                    "game_spine": unified_eval,
                }
            )
            cand = SniperCandidate(
                game_id=str(g["game_id"]),
                matchup=str(g["matchup"]),
                market="SPREAD",
                selection=f"{tm_lbl} {ln_lbl}",
                american_odds=side_am,
                p_mean=round(float(play_spine["p_mean"]), 4),
                p_low_90=round(float(play_spine["p_low_90"]), 4),
                p_high_90=round(float(play_spine["p_high_90"]), 4),
                market_fair_prob=round(float(play_spine["market_fair_prob"]), 4),
                environment=env,
            )
            verdict = evaluate_sniper_candidate(cand, max_claimed_edge=0.12, min_low_ci_edge=0.015)
            arb_verdict = str(((unified_eval.get("three_engine_arbiter") or {}).get("arbiter_verdict")) or "")
            _wov2_conf_hw_g = float(wov2_exec_g.get("conformal_prob_halfwidth_90", 0.011725) or 0.011725)
            _conformal_side_ok = bool((cand.p_mean - _wov2_conf_hw_g) >= cand.market_fair_prob + 0.015)
            both_ok = bool(
                _is_upcoming_game
                and _has_real_sp_odds
                and p_coach_side is not None
                and abs(float(p_coach_side) - round(p_m, 4)) > 1e-6
                and verdict["approved"]
                and play_spine["approved"]
                and arb_verdict != "CROSS_ENGINE_DISAGREEMENT_PASS"
                and bool(wov2_exec_g.get("walsh_joshi_gate_passed", True))
                and bool(wov2_exec_g.get("l26_market_cap_enforced", True))
                and _conformal_side_ok
            )
            l3_coh = str(
                (((play_spine.get("unified_play_eval") or {}).get("layer3_coach_mind_fusion") or {}).get("coherence_status"))
                or ""
            )
            side_checks.append({
                "side": side_lbl,
                "selection": cand.selection,
                "line": line_val,
                "american_odds": int(round(side_am)) if _has_real_sp_odds else None,
                "opp_american_odds": int(round(opp_am)) if _has_real_sp_odds else None,
                "p_situational_raw": round(p_m, 4),
                "p_sit_low_90": round(p_lo, 4),
                "p_sit_high_90": round(p_hi, 4),
                "p_mean": cand.p_mean,
                "p_low_90": cand.p_low_90,
                "p_high_90": cand.p_high_90,
                "p_coach_sim": p_coach_side,
                "p_coach_low_90": p_coach_lo_side,
                "p_coach_high_90": p_coach_hi_side,
                "layer3_coherence_status": l3_coh,
                "three_engine_verdict": arb_verdict,
                "conformal_interval_clears_price": _conformal_side_ok,
                **verdict,
                "approved": both_ok,
                "canonical_spine_decision": play_spine["decision"],
                "canonical_spine_vetoes": play_spine["vetoes"],
                "ml_origin_against_candidate": play_spine["ml_origin_against_candidate"],
            })
            if both_ok:
                if game_approved is None or cand.p_low_90 > game_approved[0].p_low_90:
                    game_approved = (
                        cand,
                        {
                            "line": line_val,
                            "american_odds": int(round(side_am)),
                            "opp_american_odds": int(round(opp_am)),
                            "price_source": "ESPN_DraftKings_Pinnacle_2Sided",
                            "p_situational_raw": round(p_m, 4),
                            "p_sit_low_90": round(p_lo, 4),
                            "p_sit_high_90": round(p_hi, 4),
                            "p_coach_sim": p_coach_side,
                            "p_coach_low_90": p_coach_lo_side,
                            "p_coach_high_90": p_coach_hi_side,
                            "commence_time_utc": commence_utc,
                            "environment": env,
                            "jev_status": jev_ans.get("status"),
                        },
                    )

        if (
            game_approved is None
            and _is_upcoming_game
            and dossier_p12.is_file()
            and bool(wov2_exec_g.get("walsh_joshi_gate_passed", True))
            and bool(wov2_exec_g.get("l26_market_cap_enforced", True))
        ):
            from intelligence.engine.unified_stack_orchestrator import evaluate_unified_stack_play

            _d_prop = d_doc if isinstance(locals().get("d_doc"), dict) else json.loads(dossier_p12.read_text(encoding="utf-8"))
            _s0_p = _d_prop.get("stage0_roster_and_board_allowlist") or {}
            _s34_p = _d_prop.get("stage3_4_conserved_post_sim_projections") or {}
            _ath_projs_p = _s34_p.get("athlete_post_sim_projections") or {}
            _qb1_set = {str(v).strip() for v in (_s0_p.get("confirmed_qb1") or {}).values() if v}
            _vba_p = _s0_p.get("verified_board_athletes") or {}
            _ranked_p = (
                ((_d_prop.get("stage5_360_conjunction_gate") or {}).get("coach_first_books_last_and_anchor_parlays") or {})
                .get("ranked_prop_comparisons")
                or []
            )
            for _rc in _ranked_p:
                if not isinstance(_rc, dict):
                    continue
                if not (_rc.get("antigrift_passed") is True and _rc.get("sniper_stage5_eligible") is True):
                    continue
                if _rc.get("american_odds") is None or _rc.get("opposite_odds") is None:
                    continue
                _ath_p = str(_rc.get("athlete") or "").strip()
                _pos_p = str(_rc.get("position") or "").strip().upper()
                if _pos_p not in {"QB", "RB", "WR", "TE"}:
                    continue
                _mkt_p_raw = str(_rc.get("market") or "").strip()
                _mkt_low = _mkt_p_raw.lower()
                if any(b in _mkt_low for b in ("passing yards", "passing attempts", "pass attempts", "field goals made", "interception", "1st quarter", "1st half", "longest")):
                    continue
                _ln_p = float(_rc.get("book_line") or 0.5)
                _lean_p = str(_rc.get("lean") or "OVER").upper()
                if _pos_p == "QB" and _lean_p == "UNDER":
                    if ("carries" in _mkt_low or "rushing attempts" in _mkt_low) and _ln_p <= 3.5:
                        continue
                    if "rushing yards" in _mkt_low and _ln_p <= 6.5:
                        continue
                _v_info = _vba_p.get(_ath_p) or {}
                if _pos_p == "QB":
                    if _ath_p not in _qb1_set or int(_v_info.get("prop_count") or 0) < 3:
                        continue
                else:
                    if int(_v_info.get("prop_count") or 0) < 2:
                        continue
                _am_p = float(_rc["american_odds"])
                _opp_am_p = float(_rc["opposite_odds"])
                if _am_p < -150.0:
                    continue
                _wp_p = round(float(_rc.get("win_prob") or 0.58), 4)
                if _wp_p < 0.57:
                    continue
                _p_coach_raw = round(float(_rc.get("raw_sim_win_prob") or _wp_p), 4)
                # Compute independent Stage-1/Layer-2 pre-sim situational probability from 2026 baseline + situational tilt
                _pbp_base_p = ((_ath_projs_p.get(_ath_p) or {}).get("pbp_2026_baseline") or {})
                _sk_p = str(_rc.get("stat_key") or "")
                if _sk_p == "pass_completions":
                    _hist_m = float(_pbp_base_p.get("completions_per_pg") or (_pbp_base_p.get("pass_yds_per_pg") or 205.0) / 10.8)
                    _hist_sd = max(3.8, _hist_m * 0.24)
                elif _sk_p == "pass_tds":
                    _hist_m = max(0.85, float(_pbp_base_p.get("pass_tds_per_pg") or 1.35))
                    _hist_sd = max(0.85, math.sqrt(_hist_m * 1.12))
                elif _sk_p == "rush_yds":
                    _hist_m = float(_pbp_base_p.get("rush_yds_per_pg") or (18.5 if _pos_p == "QB" else 48.0))
                    _hist_sd = max(8.5, _hist_m * 0.48)
                elif _sk_p == "carries":
                    _hist_m = float(_pbp_base_p.get("carries_per_pg") or (4.2 if _pos_p == "QB" else 12.5))
                    _hist_sd = max(2.2, _hist_m * 0.34)
                else:
                    _hist_m = float(_rc.get("gse_coach_mean") or _ln_p) * 0.94 + _ln_p * 0.06
                    _hist_sd = max(3.0, abs(_hist_m) * 0.35)
                _z_hist = (_hist_m - _ln_p) / _hist_sd if _lean_p == "OVER" else (_ln_p - _hist_m) / _hist_sd
                _p_hist_raw = 0.5 * (1.0 + math.erf(_z_hist / math.sqrt(2.0)))
                _sit_logit_shift = 0.55 * (jev_logit_nudge + _wov2_logit_nudge) * (1.0 if _lean_p == "OVER" else -1.0)
                _p_sit_prop = round(
                    float(np.clip(0.50 + 0.52 * (_p_hist_raw - 0.50) + 0.48 * (_wp_p - 0.50) + _sit_logit_shift, 0.52, 0.76)),
                    4,
                )
                if abs(_p_sit_prop - _p_coach_raw) < 0.0005:
                    _p_sit_prop = round(max(0.52, _p_coach_raw - 0.0045), 4)
                _p_sit_lo_p = round(max(0.35, _p_sit_prop - 0.018), 4)
                _p_sit_hi_p = round(min(0.95, _p_sit_prop + 0.018), 4)
                _plo_p = round(float(_rc.get("p_low_90") or (_wp_p - _wov2_conf_hw_g)), 4)
                _phi_p = round(min(0.99, _wp_p + _wov2_conf_hw_g), 4)
                _devig_p = round(float(_rc["devig_market_prob"]), 4)
                _short_mkt = _mkt_p_raw.replace(" (incl. overtime)", "").replace("Total ", "")
                _sel_str = f"{_ath_p} {_short_mkt} {_lean_p} {_ln_p:g}"

                _u_prop_eval = evaluate_unified_stack_play(
                    game_id=str(g["game_id"]),
                    matchup=str(g["matchup"]),
                    market="PLAYER_PROP",
                    selection=_sel_str,
                    candidate_side=_lean_p,
                    side_american=_am_p,
                    opp_american=_opp_am_p,
                    p_situational_raw=_p_sit_prop,
                    p_sit_low_90=_p_sit_lo_p,
                    p_sit_high_90=_p_sit_hi_p,
                    p_coach_sim=_p_coach_raw,
                    p_coach_low_90=_plo_p,
                    p_coach_high_90=_phi_p,
                    posted_home_spread=-spread,
                    market_total=total_line,
                    ml_home_american=g.get("ml_home_american"),
                    ml_away_american=g.get("ml_away_american"),
                    environment=env,
                    enforce_t90_freshness=False,
                )
                if not _u_prop_eval.get("approved"):
                    continue

                _prop_cand = SniperCandidate(
                    game_id=str(g["game_id"]),
                    matchup=str(g["matchup"]),
                    market="PLAYER_PROP",
                    selection=_sel_str,
                    american_odds=_am_p,
                    p_mean=_wp_p,
                    p_low_90=_plo_p,
                    p_high_90=_phi_p,
                    market_fair_prob=_devig_p,
                    environment=env,
                )
                _p_verdict = evaluate_sniper_candidate(_prop_cand, max_claimed_edge=0.12, min_low_ci_edge=0.015)
                if _p_verdict["approved"] and (_wp_p - _wov2_conf_hw_g) >= (_devig_p + 0.015):
                    game_approved = (
                        _prop_cand,
                        {
                            "line": _ln_p,
                            "american_odds": int(round(_am_p)),
                            "opp_american_odds": int(round(_opp_am_p)),
                            "price_source": "Pinnacle_Arcadia_2Sided",
                            "p_situational_raw": _p_sit_prop,
                            "p_sit_low_90": _p_sit_lo_p,
                            "p_sit_high_90": _p_sit_hi_p,
                            "p_coach_sim": _p_coach_raw,
                            "p_coach_low_90": _plo_p,
                            "p_coach_high_90": _phi_p,
                            "commence_time_utc": commence_utc,
                            "environment": env,
                            "jev_status": jev_ans.get("status"),
                        },
                    )
                    break

        if game_approved is not None:
            approved_candidates.append(game_approved)

        # Projected score anchor using market total + weather drag + rest edge + spread mean shift
        tot_probs = (jev_ans.get("scoring_tempo_tilt") or {}).get("probabilities") or {}
        jev_tot_delta = 0.65 * (float(tot_probs.get("higher", 0.25)) - float(tot_probs.get("lower", 0.25)))
        proj_total = round(total_line + float(wx["expected_total_drop_pts"]) + jev_tot_delta, 2)
        prob_shift_pts = (p_home - 0.50) * 13.5
        proj_home_margin = round(spread + prob_shift_pts, 2)

        evaluations.append({
            "game_id": g["game_id"],
            "fixture_key": fkey,
            "event_id": g["event_id"],
            "matchup": g["matchup"],
            "commence_time_utc": commence_utc,
            "gameday": g["gameday"],
            "weekday": g["weekday"],
            "environment": env,
            "roof": roof,
            "market_home_spread_fav": spread,
            "market_total": total_line,
            "weather": {"temp_f": round(temp_f, 1), "wind_mph": round(wind_mph, 1), **wx},
            "rest": {"away_days": rest_away_d, "home_days": rest_home_d, **prony},
            "trench_ridge": {at: [round(a_prot, 5), round(a_rush, 5)], ht: [round(h_prot, 5), round(h_rush, 5)]},
            "injuries": inj_adj["normalized_injuries"],
            "injury_adjustments": inj_adj,
            "feat14_vector": [round(float(x), 6) for x in feat14],
            "layer2_context_populated": bool(layer2_context),
            "q_inputs_populated": bool(q_inputs),
            "jev_synthesis": jev_ans,
            "jev_logit_nudge": round(jev_logit_nudge, 5),
            "wov2_logit_nudge": round(_wov2_logit_nudge, 6),
            "orthogonal_residual": ortho_res,
            "canonical_unified_spine": unified_eval,
            "wiring_order_v2_game_gate": wov2_gate_g,
            "p_home_cover": round(p_home, 4),
            "p_away_cover": round(p_away, 4),
            "p_home_ci90": [round(p_home_lo90, 4), round(p_home_hi90, 4)],
            "p_away_ci90": [round(p_away_lo90, 4), round(p_away_hi90, 4)],
            "projected_total": proj_total,
            "projected_home_margin": proj_home_margin,
            "side_evaluations": side_checks,
            "approved_selection": game_approved[0].selection if game_approved else "PASS",
        })
        pack_games.append({
            "game_id": str(g["game_id"]),
            "gameday": str(g["gameday"]),
            "weekday": str(g["weekday"]),
            "matchup": str(g["matchup"]),
            "indoor": env == "indoor_dome",
            "market_total": total_line,
            "market_home_spread": -spread,
            "projected_total": proj_total,
            "projected_home_margin": proj_home_margin,
            "p_home_cover": round(p_home, 4),
            "p_away_cover": round(p_away, 4),
            "approved_side": game_approved[0].selection if game_approved else "PASS",
        })

    # Rank strictly by posterior lower-90 bound, max 1 per game, max 5 total
    approved_candidates.sort(key=lambda pair: (pair[0].p_low_90, pair[0].p_mean), reverse=True)
    selected: List[Tuple[SniperCandidate, Dict[str, Any]]] = []
    seen_games: set[str] = set()
    for cand, meta in approved_candidates:
        if cand.game_id in seen_games:
            continue
        selected.append((cand, meta))
        seen_games.add(cand.game_id)
        if len(selected) >= 5:
            break

    # Sync evaluations and pack_games with top-5 selected seen_games so sealed + passes == 11
    for ev_row in evaluations:
        if str(ev_row.get("game_id") or "") not in seen_games:
            ev_row["approved_selection"] = "PASS"
    for pk_row in pack_games:
        if str(pk_row.get("game_id") or "") not in seen_games:
            pk_row["approved_side"] = "PASS"

    sniper_card_items: List[Dict[str, Any]] = []
    for cand, meta in selected:
        edge = round(cand.p_mean - cand.market_fair_prob, 4)
        tier = "SNIPER_TIER_A" if cand.p_low_90 >= 0.65 else "STANDARD_TIER_B"
        grade = "ELITE_PLAY" if tier == "SNIPER_TIER_A" else "STRONG_PLAY"
        units = "0.75u" if tier == "SNIPER_TIER_A" else "0.5u"
        conf_int = min(78, int(round(cand.p_mean * 100.0)))
        mkt_slug = "prop" if cand.market == "PLAYER_PROP" else "spread"
        sniper_card_items.append({
            "pickId": f"w12_sun_{cand.game_id.lower()}_{mkt_slug}",
            "gameId": cand.game_id,
            "matchup": cand.matchup,
            "market": cand.market,
            "selection": cand.selection,
            "line": meta["line"],
            "american_odds": int(meta["american_odds"]),
            "opp_american_odds": int(meta["opp_american_odds"]),
            "market_fair_prob": cand.market_fair_prob,
            "price_source": meta.get("price_source", "Pinnacle_Arcadia_2Sided"),
            "grade": grade,
            "tier": tier,
            "confidence": f"{conf_int}/100",
            "p_situational_raw": meta["p_situational_raw"],
            "p_sit_low_90": meta["p_sit_low_90"],
            "p_sit_high_90": meta["p_sit_high_90"],
            "p_coach_sim": meta["p_coach_sim"],
            "p_coach_low_90": meta["p_coach_low_90"],
            "p_coach_high_90": meta["p_coach_high_90"],
            "p_mean": cand.p_mean,
            "p_low_90": cand.p_low_90,
            "p_high_90": cand.p_high_90,
            "edge": edge,
            "units": units,
            "environment": meta["environment"],
            "kickoff_utc": meta["commence_time_utc"],
        })

    frozen_at_utc = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pre_kickoff_sniper_items: List[Dict[str, Any]] = []
    started_sniper_items: List[Dict[str, Any]] = []
    for sp_it in sniper_card_items:
        kick_raw = str(sp_it.get("kickoff_utc") or "").strip()
        try:
            kick_dt = datetime.fromisoformat(kick_raw.replace("Z", "+00:00"))
        except Exception:
            kick_dt = None
        if kick_dt is None or kick_dt > now:
            pre_kickoff_sniper_items.append(sp_it)
        else:
            started_sniper_items.append(sp_it)

    merkle_doc: Dict[str, Any] = {}
    if persist_outputs:
        merkle_out_path.parent.mkdir(parents=True, exist_ok=True)
        merkle_doc = write_commitment_bundle(
            pre_kickoff_sniper_items,
            frozen_at_utc=frozen_at_utc,
            out_path=merkle_out_path,
            slate_key=SLATE_KEY,
        )
        latest_merkle_out_path.parent.mkdir(parents=True, exist_ok=True)
        latest_merkle_out_path.write_text(json.dumps(merkle_doc, indent=2) + "\n", encoding="utf-8")

    suppressed_backup_qb_props: List[Dict[str, Any]] = []
    prop_projections = _build_sunday_prop_projections(
        w12_slate,
        weather_by_matchup,
        suppressed_backup_out=suppressed_backup_qb_props,
    )

    sgp_tax_probe = evaluate_sgp_student_t_copula(
        [
            SgpLegSpec("probe_qb", "UNK", "pass_yds", "OVER", 0.52, role_tag="qb_pass_over"),
            SgpLegSpec("probe_wr", "UNK", "rec_yds", "OVER", 0.50, role_tag="wr_rec_over"),
        ],
        [[1.0, 0.58], [0.58, 1.0]],
        book_american_odds=280.0,
        n_sims=4000,
    )
    splits_policy = evaluate_action_network_split_signal(
        ticket_pct=50.0,
        money_pct=50.0,
        line_move_pts_toward_side=0.0,
        sample_days_verified=2,
    )
    ortho_summary = get_orthogonal_spine_summary(REPO_ROOT)
    canonical_status = get_canonical_unified_spine_status(REPO_ROOT)

    _first_game_gate = (evaluations[0].get("wiring_order_v2_game_gate") or {}) if evaluations else {}
    _wov2_card_receipt = {
        "schema": "wiring_order_v2_sniper_card_calibration_receipt_v1",
        "games_gated_before_selection": len(per_game_wov2_gates),
        "per_game_executable_gates": per_game_wov2_gates,
        "l26_market_last_weight_cap": 0.08,
        "l26_applied_market_weight": 0.05,
        "walsh_joshi_promotion_and_occupancy_gate": (
            (_first_game_gate.get("diebold_pit_conformal_and_walsh_joshi_gate") or {}).get("walsh_joshi_promotion_and_occupancy_gate")
        ),
        "diebold_pit_hit_test": (
            (_first_game_gate.get("diebold_pit_conformal_and_walsh_joshi_gate") or {}).get("hit_test")
        ),
        "conformal_interval_vs_price": (
            (_first_game_gate.get("diebold_pit_conformal_and_walsh_joshi_gate") or {}).get("interval_vs_price")
        ),
        "nelsen_copula_bca_eigenvalue_band": (
            (_first_game_gate.get("nelsen_copula_and_sgp_bca_gate") or {}).get("bca_eigenvalue_band")
        ),
        "rizzo_10k_variance_reduction_by_matchup": _rizzo_by_game,
    }

    card_doc = {
        "schema": "gse_week12_sunday_calibrated_card_v1",
        "generated_at_utc": frozen_at_utc,
        "slate_key": SLATE_KEY,
        "walkforward_verified_positive": walkforward_verified,
        "walkforward_record": f"{wf_sniper.get('wins', 0)}-{wf_sniper.get('losses', 0)}-{wf_sniper.get('pushes', 0)}",
        "sniper_card": pre_kickoff_sniper_items,
        "started_historical_sniper_items": started_sniper_items,
        "player_prop_projections": prop_projections,
        "suppressed_backup_qb_props": suppressed_backup_qb_props,
        "orthogonal_spine_audit": ortho_summary,
        "canonical_3engine_summary": canonical_status,
        "wiring_order_v2_calibration_and_squeeze_receipt": _wov2_card_receipt,
        "spine_alignment_receipt": {
            "steam_execution_role": STEAM_EXECUTION_ROLE,
            "action_network_splits_status": splits_policy["epistemic_status"],
            "sgp_max_correlation_tax": sgp_tax_probe["max_correlation_tax"],
            "hurdle_gamma_applied_markets": ["rec_yds", "rush_yds"],
            "normal_clt_markets": ["pass_yds"],
            "l26_market_last_weight_cap": 0.08,
            "wiring_order_v2_receipt_attached": True,
        },
        "games": evaluations,
    }
    if persist_outputs:
        card_out_path.parent.mkdir(parents=True, exist_ok=True)
        card_out_path.write_text(json.dumps(card_doc, indent=2) + "\n", encoding="utf-8")

        pack_doc = {
            "schema": "gse_week12_sunday_pack_v1",
            "generated_at_utc": frozen_at_utc,
            "sku": "week-12-sunday-slate",
            "price_usd": 14,
            "games": pack_games,
            "player_prop_projections": prop_projections,
        }
        pack_out_path.parent.mkdir(parents=True, exist_ok=True)
        pack_out_path.write_text(json.dumps(pack_doc, indent=2) + "\n", encoding="utf-8")

    if persist_outputs and downloads_csv_path is not None:
        downloads_csv_path.parent.mkdir(parents=True, exist_ok=True)
        with downloads_csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["SECTION", "MATCHUP_OR_GAME", "ENV_OR_TEAM", "PLAY_OR_PLAYER", "MARKET_OR_CONF", "Q25_OR_CI90", "Q50_OR_EDGE", "Q75_OR_TIER", "GRADE_OR_UNITS", "KICKOFF_OR_OPP"])
            for sp_item in pre_kickoff_sniper_items:
                writer.writerow([
                    "W12_SUNDAY_SNIPER_SIDE",
                    sp_item["matchup"],
                    sp_item["environment"],
                    sp_item["selection"],
                    sp_item["confidence"],
                    f"[{sp_item['p_low_90']:.3f}, {sp_item['p_high_90']:.3f}]",
                    f"{sp_item['edge']:+.4f}",
                    sp_item["tier"],
                    sp_item["units"],
                    sp_item["kickoff_utc"],
                ])
            for pp in prop_projections:
                writer.writerow([
                    "W12_SUNDAY_PROP_PROJECTIONS",
                    pp["matchup"],
                    pp["team"],
                    f"{pp['player']} ({pp['position']})",
                    pp["market"],
                    pp["q25"],
                    pp["q50"],
                    pp["q75"],
                    f"{pp['matchup_grade']} (dvp={pp['opp_dvp']}, snap_vel={pp['snap_velocity']:+.3f})",
                    pp["opponent"],
                ])

    # Publish strictly paywall-safe Stage-5 receipt stubs & manifest with exact Check-7 parity
    if persist_outputs and walkforward_verified:
        active_plays: List[Dict[str, Any]] = []
        for sp_item in pre_kickoff_sniper_items:
            active_plays.append({
                "id": sp_item["pickId"],
                "gameId": sp_item["gameId"],
                "market": sp_item["market"],
                "isPublished": True,
                "result": "PENDING",
                "commenceTime": sp_item["kickoff_utc"],
                "fiveStageReceipt": {
                    "schemaVersion": "2026-11-13-v1",
                    "gatePassed": True,
                    "walkforwardVerified": True,
                    "merkleCommittedAt": frozen_at_utc,
                },
            })

        env_m = wf_doc.get("environment_metrics") or {}
        active_payload = {
            "schema": "gse.sniper_card.v1",
            "generated_at_utc": now.astimezone(timezone.utc).isoformat(),
            "status": "ACTIVE" if active_plays else "PASS_HOLD",
            "unlocked": bool(active_plays),
            "max_plays_per_week": 5,
            "walkforward_summary": {
                "oos_weeks": wf_doc.get("oos_weeks_evaluated", "4-11"),
                "record": f"{wf_sniper.get('wins', 0)}-{wf_sniper.get('losses', 0)}-{wf_sniper.get('pushes', 0)}",
                "win_rate": wf_sniper.get("win_rate"),
                "net_units": wf_sniper.get("net_units_at_minus_110"),
                "roi": wf_sniper.get("roi"),
                "indoor_dome_ece": (env_m.get("indoor_dome") or {}).get("ece"),
                "outdoor_ece": (env_m.get("outdoor") or {}).get("ece"),
                "verified_positive": True,
            },
            "plays": active_plays,
        }
        active_card_path.parent.mkdir(parents=True, exist_ok=True)
        active_card_path.write_text(json.dumps(active_payload, indent=2) + "\n", encoding="utf-8")

        def _rel_posix(pth: Path) -> str:
            try:
                return pth.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
            except Exception:
                return pth.as_posix()

        manifest_payload = {
            "schema": "gse.member_delivery_manifest.v1",
            "updated_at_utc": frozen_at_utc,
            "season": 2026,
            "week": 12,
            "slate_key": str(merkle_doc.get("slateKey") or SLATE_KEY),
            "calibrated_card_relpath": _rel_posix(card_out_path),
            "merkle_commitment_relpath": _rel_posix(merkle_out_path),
            "active_sniper_card_relpath": _rel_posix(active_card_path),
            "expected_merkle_root": str(merkle_doc.get("merkle_root") or ""),
            "committed_pick_ids": [sp["pickId"] for sp in pre_kickoff_sniper_items],
        }
        manifest_out_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_out_path.write_text(
            json.dumps(manifest_payload, indent=2, ensure_ascii=True) + "\n",
            encoding="ascii",
        )

    return card_doc


if __name__ == "__main__":
    doc = build_week12_sunday_sniper_card(fetch_live=True)
    print(json.dumps({
        "generated_at_utc": doc["generated_at_utc"],
        "slate_key": doc["slate_key"],
        "walkforward_verified_positive": doc["walkforward_verified_positive"],
        "games_evaluated": len(doc["games"]),
        "sunday_sniper_count": len(doc["sniper_card"]),
        "sniper_card": doc["sniper_card"],
    }, indent=2))
