#!/usr/bin/env python3
"""
Universal 37-Signal Live NFL Breaking News, Transactions, Roster, Coaching,
Schedule & Weather Situational Engine (`gse.team_turbulence_signal.v2`).

Pulls zero-auth live ESPN NFL transactions, team news, and 32-team injuries
(with clean disk cache fallback when offline), combines causal PBP/Stage-0
starter context, schedule rest/OT/travel/divisional/departed-OC lineage, and
weather context, and evaluates all 37 signals across 9 physical families:

  1. QB_AVAILABILITY (5)
  2. COACHING_LOCKER_ROOM (6)
  3. DISCIPLINE_OFF_FIELD (4)
  4. SKILL_TRENCH_SHOCKS (6)
  5. POSITIVE_ACTIVATIONS (3)
  6. SPECIAL_TEAMS (2)
  7. SCHEDULE_TRAVEL_FATIGUE (5)
  8. NARRATIVE_STAKES_REGIME (4)
  9. WEATHER_ATMOSPHERE (2)

Pure 7-bit ASCII. Outputs bounded, directional (offense vs defense vs ST)
simulation priors, conformal CQR interval multipliers, and fail-closed
Stage-5 circuit breakers.
"""
from __future__ import annotations

import csv
import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parents[2]
CACHE_PATH = REPO_ROOT / "data" / "live" / "current_breaking_news_turbulence.json"

ESPN_TRANSACTIONS_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/football/nfl/transactions?limit=100"
)
ESPN_TEAM_NEWS_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/football/nfl/news?team={team_id}&limit=12"
)
ESPN_INJURIES_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries"
)

TEAM_TO_ESPN_ID: dict[str, int] = {
    "ARI": 22, "ATL": 1, "BAL": 33, "BUF": 2, "CAR": 29, "CHI": 3,
    "CIN": 4, "CLE": 5, "DAL": 6, "DEN": 7, "DET": 8, "GB": 9,
    "HOU": 34, "IND": 11, "JAX": 30, "KC": 12, "LV": 13, "LAC": 24,
    "LAR": 14, "LA": 14, "MIA": 15, "MIN": 16, "NE": 17, "NO": 18,
    "NYG": 19, "NYJ": 20, "PHI": 21, "PIT": 23, "SF": 25, "SEA": 26,
    "TB": 27, "TEN": 10, "WAS": 28, "WSH": 28,
}

TEAM_KEYWORDS: dict[str, tuple[str, ...]] = {
    "ARI": ("cardinals", "arizona", "ari"),
    "ATL": ("falcons", "atlanta", "atl"),
    "BAL": ("ravens", "baltimore", "bal"),
    "BUF": ("bills", "buffalo", "buf"),
    "CAR": ("panthers", "carolina", "car"),
    "CHI": ("bears", "chicago", "chi"),
    "CIN": ("bengals", "cincinnati", "cin"),
    "CLE": ("browns", "cleveland", "cle"),
    "DAL": ("cowboys", "dallas", "dal"),
    "DEN": ("broncos", "denver", "den"),
    "DET": ("lions", "detroit", "det"),
    "GB": ("packers", "green bay", "gb"),
    "HOU": ("texans", "houston", "hou"),
    "IND": ("colts", "indianapolis", "ind"),
    "JAX": ("jaguars", "jags", "jacksonville", "jax"),
    "KC": ("chiefs", "kansas city", "kc"),
    "LV": ("raiders", "las vegas", "vegas", "lv"),
    "LAC": ("chargers", "lac"),
    "LAR": ("rams", "lar"),
    "MIA": ("dolphins", "miami", "mia"),
    "MIN": ("vikings", "minnesota", "min"),
    "NE": ("patriots", "pats", "new england", "ne"),
    "NO": ("saints", "new orleans"),
    "NYG": ("giants", "nyg"),
    "NYJ": ("jets", "nyj"),
    "PHI": ("eagles", "philadelphia", "philly", "phi"),
    "PIT": ("steelers", "pittsburgh", "pit"),
    "SF": ("49ers", "niners", "san francisco", "sf"),
    "SEA": ("seahawks", "seattle", "sea"),
    "TB": ("buccaneers", "bucs", "tampa bay", "tb"),
    "TEN": ("titans", "tennessee", "ten"),
    "WAS": ("commanders", "washington", "was", "wsh"),
}

TEAM_DIVISIONS: dict[str, str] = {
    "BUF": "AFCE", "MIA": "AFCE", "NE": "AFCE", "NYJ": "AFCE",
    "BAL": "AFCN", "CIN": "AFCN", "CLE": "AFCN", "PIT": "AFCN",
    "HOU": "AFCS", "IND": "AFCS", "JAX": "AFCS", "TEN": "AFCS",
    "DEN": "AFCW", "KC": "AFCW", "LAC": "AFCW", "LV": "AFCW",
    "DAL": "NFCE", "NYG": "NFCE", "PHI": "NFCE", "WAS": "NFCE",
    "CHI": "NFCN", "DET": "NFCN", "GB": "NFCN", "MIN": "NFCN",
    "ATL": "NFCS", "CAR": "NFCS", "NO": "NFCS", "TB": "NFCS",
    "ARI": "NFCW", "LAR": "NFCW", "SEA": "NFCW", "SF": "NFCW",
}

TEAM_TZ_OFFSET: dict[str, float] = {
    "SEA": -8.0, "SF": -8.0, "LAR": -8.0, "LAC": -8.0, "LV": -8.0,
    "ARI": -7.0, "DEN": -7.0,
    "GB": -6.0, "CHI": -6.0, "MIN": -6.0, "KC": -6.0, "DAL": -6.0,
    "HOU": -6.0, "NO": -6.0, "TEN": -6.0,
    "DET": -5.0, "IND": -5.0, "CIN": -5.0, "CLE": -5.0, "PIT": -5.0,
    "BUF": -5.0, "NYG": -5.0, "NYJ": -5.0, "NE": -5.0, "PHI": -5.0,
    "WAS": -5.0, "BAL": -5.0, "CAR": -5.0, "ATL": -5.0, "TB": -5.0,
    "MIA": -5.0, "JAX": -5.0,
}

# Current/recent HC vs former long-time OC/HC matchup map: (hc_team, former_team, coach_name)
DEPARTED_OC_MATCHUPS: tuple[tuple[str, str, str], ...] = (
    ("CHI", "DET", "Ben Johnson"),
    ("DET", "CHI", "Ben Johnson"),
    ("NO", "PHI", "Kellen Moore"),
    ("JAX", "TB", "Liam Coen"),
    ("SF", "ATL", "Kyle Shanahan"),
    ("SF", "WAS", "Kyle Shanahan"),
    ("LAR", "WAS", "Sean McVay"),
    ("MIN", "LAR", "Kevin O'Connell"),
    ("GB", "TEN", "Matt LaFleur"),
    ("MIA", "SF", "Mike McDaniel"),
    ("DEN", "NO", "Sean Payton"),
    ("IND", "PHI", "Shane Steichen"),
    ("CAR", "TB", "Dave Canales"),
)

# ---------------------------------------------------------------------------
# Canonical 37-Signal Catalog Across 9 Situational & Breaking-News Families
# ---------------------------------------------------------------------------

SIGNAL_CATALOG: dict[str, dict[str, Any]] = {
    # Family 1: QB_AVAILABILITY (5)
    "QB1_RELEASED_OR_CUT_MIDWEEK": {
        "family": "QB_AVAILABILITY", "weight": 0.55, "side": "offense",
        "block_eligible": True, "off_epa": -0.050, "def_epa": 0.0,
        "sack_mult": 0.10, "int_mult": 0.12, "def_sack_mult": 0.0,
        "pass_rate": -0.025, "fg_prob": 0.0, "cqr": 0.14,
    },
    "QB1_OUT_OR_IR_MULTI_WEEK": {
        "family": "QB_AVAILABILITY", "weight": 0.42, "side": "offense",
        "block_eligible": True, "off_epa": -0.042, "def_epa": 0.0,
        "sack_mult": 0.08, "int_mult": 0.10, "def_sack_mult": 0.0,
        "pass_rate": -0.020, "fg_prob": 0.0, "cqr": 0.11,
    },
    "QB1_BENCHED_TRANSITION": {
        "family": "QB_AVAILABILITY", "weight": 0.30, "side": "offense",
        "block_eligible": False, "off_epa": -0.028, "def_epa": 0.0,
        "sack_mult": 0.06, "int_mult": 0.08, "def_sack_mult": 0.0,
        "pass_rate": -0.015, "fg_prob": 0.0, "cqr": 0.09,
    },
    "QB1_CONCUSSION_OR_DNP_MIDWEEK": {
        "family": "QB_AVAILABILITY", "weight": 0.22, "side": "offense",
        "block_eligible": False, "off_epa": -0.018, "def_epa": 0.0,
        "sack_mult": 0.04, "int_mult": 0.04, "def_sack_mult": 0.0,
        "pass_rate": -0.010, "fg_prob": 0.0, "cqr": 0.08,
    },
    "QB1_RETURN_OR_DEBUT_TRANSITION": {
        "family": "QB_AVAILABILITY", "weight": 0.10, "side": "offense",
        "block_eligible": False, "off_epa": -0.006, "def_epa": 0.0,
        "sack_mult": 0.02, "int_mult": 0.02, "def_sack_mult": 0.0,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.06,
    },
    # Family 2: COACHING_LOCKER_ROOM (6)
    "HC_FIRED_OR_INTERIM_TAKEOVER": {
        "family": "COACHING_LOCKER_ROOM", "weight": 0.48, "side": "both",
        "block_eligible": True, "off_epa": -0.028, "def_epa": 0.025,
        "sack_mult": 0.05, "int_mult": 0.05, "def_sack_mult": -0.05,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.14,
    },
    "OC_FIRED_OR_PLAYCALLER_STRIPPED": {
        "family": "COACHING_LOCKER_ROOM", "weight": 0.38, "side": "offense",
        "block_eligible": False, "off_epa": -0.032, "def_epa": 0.0,
        "sack_mult": 0.05, "int_mult": 0.04, "def_sack_mult": 0.0,
        "pass_rate": -0.015, "fg_prob": 0.0, "cqr": 0.10,
    },
    "DC_FIRED_OR_INTERIM_DC_TAKEOVER": {
        "family": "COACHING_LOCKER_ROOM", "weight": 0.36, "side": "defense",
        "block_eligible": False, "off_epa": 0.0, "def_epa": 0.034,
        "sack_mult": 0.0, "int_mult": 0.0, "def_sack_mult": -0.08,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.10,
    },
    "COACHING_LOCKER_ROOM_TURBULENCE": {
        "family": "COACHING_LOCKER_ROOM", "weight": 0.35, "side": "both",
        "block_eligible": True, "off_epa": -0.028, "def_epa": 0.014,
        "sack_mult": 0.05, "int_mult": 0.05, "def_sack_mult": -0.04,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.10,
    },
    "SCHEME_SIMPLIFICATION_MIDWEEK": {
        "family": "COACHING_LOCKER_ROOM", "weight": 0.14, "side": "offense",
        "block_eligible": False, "off_epa": -0.010, "def_epa": 0.0,
        "sack_mult": 0.02, "int_mult": 0.0, "def_sack_mult": 0.0,
        "pass_rate": -0.015, "fg_prob": 0.0, "cqr": 0.04,
    },
    "COACHING_HOT_SEAT_OR_LOSING_SKID_SPIRAL": {
        "family": "COACHING_LOCKER_ROOM", "weight": 0.18, "side": "both",
        "block_eligible": False, "off_epa": -0.012, "def_epa": 0.012,
        "sack_mult": 0.03, "int_mult": 0.03, "def_sack_mult": -0.03,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.05,
    },
    # Family 3: DISCIPLINE_OFF_FIELD (4)
    "CONDUCT_DETRIMENTAL_TEAM_SUSPENSION": {
        "family": "DISCIPLINE_OFF_FIELD", "weight": 0.34, "side": "position_routed",
        "block_eligible": False, "off_epa": -0.022, "def_epa": 0.008,
        "sack_mult": 0.02, "int_mult": 0.02, "def_sack_mult": 0.0,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.09,
    },
    "LEAGUE_SUSPENSION_POLICY_VIOLATION": {
        "family": "DISCIPLINE_OFF_FIELD", "weight": 0.26, "side": "position_routed",
        "block_eligible": False, "off_epa": -0.016, "def_epa": 0.008,
        "sack_mult": 0.02, "int_mult": 0.02, "def_sack_mult": 0.0,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.07,
    },
    "OFF_FIELD_LEGAL_OR_PERSONAL_DISTRACTION": {
        "family": "DISCIPLINE_OFF_FIELD", "weight": 0.16, "side": "team_uncertainty",
        "block_eligible": False, "off_epa": -0.008, "def_epa": 0.006,
        "sack_mult": 0.01, "int_mult": 0.01, "def_sack_mult": 0.0,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.06,
    },
    "TRADE_REQUEST_HOLD_IN_OR_DISGRUNTLED_STAR": {
        "family": "DISCIPLINE_OFF_FIELD", "weight": 0.20, "side": "position_routed",
        "block_eligible": False, "off_epa": -0.012, "def_epa": 0.0,
        "sack_mult": 0.02, "int_mult": 0.02, "def_sack_mult": 0.0,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.06,
    },
    # Family 4: SKILL_TRENCH_SHOCKS (6)
    "RB1_OUT_SUSPENDED_OR_CONCUSSION": {
        "family": "SKILL_TRENCH_SHOCKS", "weight": 0.26, "side": "offense_rush",
        "block_eligible": False, "off_epa": -0.016, "def_epa": 0.0,
        "sack_mult": 0.02, "int_mult": 0.01, "def_sack_mult": 0.0,
        "pass_rate": 0.022, "fg_prob": 0.0, "cqr": 0.06,
    },
    "WR1_OR_TE1_OUT_OR_IR_MIDWEEK": {
        "family": "SKILL_TRENCH_SHOCKS", "weight": 0.28, "side": "offense_pass",
        "block_eligible": False, "off_epa": -0.022, "def_epa": 0.0,
        "sack_mult": 0.03, "int_mult": 0.04, "def_sack_mult": 0.0,
        "pass_rate": -0.018, "fg_prob": 0.0, "cqr": 0.07,
    },
    "OL_STARTER_OUT_OR_IR_MIDWEEK": {
        "family": "SKILL_TRENCH_SHOCKS", "weight": 0.24, "side": "offense_trench",
        "block_eligible": False, "off_epa": -0.018, "def_epa": 0.0,
        "sack_mult": 0.11, "int_mult": 0.03, "def_sack_mult": 0.0,
        "pass_rate": -0.012, "fg_prob": 0.0, "cqr": 0.06,
    },
    "DEF_FRONT_EDGE_DL_LB_OUT_OR_IR": {
        "family": "SKILL_TRENCH_SHOCKS", "weight": 0.22, "side": "defense_front",
        "block_eligible": False, "off_epa": 0.0, "def_epa": 0.020,
        "sack_mult": 0.0, "int_mult": 0.0, "def_sack_mult": -0.10,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.05,
    },
    "DEF_SECONDARY_CB_S_OUT_OR_IR": {
        "family": "SKILL_TRENCH_SHOCKS", "weight": 0.24, "side": "defense_secondary",
        "block_eligible": False, "off_epa": 0.0, "def_epa": 0.022,
        "sack_mult": 0.0, "int_mult": 0.0, "def_sack_mult": -0.03,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.06,
    },
    "STARTER_CLUSTER_INJURY_WAVE": {
        "family": "SKILL_TRENCH_SHOCKS", "weight": 0.28, "side": "both",
        "block_eligible": False, "off_epa": -0.016, "def_epa": 0.016,
        "sack_mult": 0.04, "int_mult": 0.03, "def_sack_mult": -0.04,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.09,
    },
    # Family 5: POSITIVE_ACTIVATIONS (3)
    "STARTER_REINSTATED_FROM_IR_PUP": {
        "family": "POSITIVE_ACTIVATIONS", "weight": -0.18, "side": "position_routed",
        "block_eligible": False, "off_epa": 0.014, "def_epa": -0.018,
        "sack_mult": -0.03, "int_mult": -0.02, "def_sack_mult": 0.10,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.03,
    },
    "DESIGNATED_TO_RETURN_PRACTICE_WINDOW": {
        "family": "POSITIVE_ACTIVATIONS", "weight": -0.04, "side": "informational",
        "block_eligible": False, "off_epa": 0.0, "def_epa": 0.0,
        "sack_mult": 0.0, "int_mult": 0.0, "def_sack_mult": 0.0,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.02,
    },
    "HIGH_PROFILE_MIDSEASON_ACQUISITION": {
        "family": "POSITIVE_ACTIVATIONS", "weight": 0.08, "side": "position_routed",
        "block_eligible": False, "off_epa": -0.004, "def_epa": 0.0,
        "sack_mult": 0.0, "int_mult": 0.0, "def_sack_mult": 0.0,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.04,
    },
    # Family 6: SPECIAL_TEAMS (2)
    "KICKER_INJURED_OR_EMERGENCY_SIGNING": {
        "family": "SPECIAL_TEAMS", "weight": 0.20, "side": "special_teams",
        "block_eligible": False, "off_epa": -0.004, "def_epa": 0.0,
        "sack_mult": 0.0, "int_mult": 0.0, "def_sack_mult": 0.0,
        "pass_rate": 0.0, "fg_prob": -0.065, "cqr": 0.04,
    },
    "PUNTER_OR_LONG_SNAPPER_DISRUPTION": {
        "family": "SPECIAL_TEAMS", "weight": 0.14, "side": "special_teams",
        "block_eligible": False, "off_epa": -0.004, "def_epa": 0.004,
        "sack_mult": 0.0, "int_mult": 0.0, "def_sack_mult": 0.0,
        "pass_rate": 0.0, "fg_prob": -0.025, "cqr": 0.03,
    },
    # Family 7: SCHEDULE_TRAVEL_FATIGUE (5)
    "SHORT_WEEK_COMPOUNDING": {
        "family": "SCHEDULE_TRAVEL_FATIGUE", "weight": 0.15, "side": "fatigue_2h",
        "block_eligible": False, "off_epa": -0.010, "def_epa": 0.010,
        "sack_mult": 0.03, "int_mult": 0.02, "def_sack_mult": -0.03,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.05,
    },
    "THREE_GAMES_IN_11_DAYS_COMPRESSION": {
        "family": "SCHEDULE_TRAVEL_FATIGUE", "weight": 0.18, "side": "fatigue_2h",
        "block_eligible": False, "off_epa": -0.012, "def_epa": 0.014,
        "sack_mult": 0.04, "int_mult": 0.02, "def_sack_mult": -0.04,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.05,
    },
    "POST_OVERTIME_SHORT_RECOVERY": {
        "family": "SCHEDULE_TRAVEL_FATIGUE", "weight": 0.14, "side": "fatigue_2h",
        "block_eligible": False, "off_epa": -0.008, "def_epa": 0.012,
        "sack_mult": 0.02, "int_mult": 0.02, "def_sack_mult": -0.03,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.04,
    },
    "CROSS_COUNTRY_CIRCADIAN_OR_ALTITUDE_SHOCK": {
        "family": "SCHEDULE_TRAVEL_FATIGUE", "weight": 0.14, "side": "travel_circadian",
        "block_eligible": False, "off_epa": -0.012, "def_epa": 0.008,
        "sack_mult": 0.02, "int_mult": 0.02, "def_sack_mult": -0.02,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.04,
    },
    "POST_BYE_PREPARATION_BOOST": {
        "family": "SCHEDULE_TRAVEL_FATIGUE", "weight": -0.10, "side": "both",
        "block_eligible": False, "off_epa": 0.012, "def_epa": -0.010,
        "sack_mult": -0.02, "int_mult": -0.02, "def_sack_mult": 0.02,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.0,
    },
    # Family 8: NARRATIVE_STAKES_REGIME (4)
    "REVENGE_OR_DEPARTED_COORDINATOR_GRUDGE": {
        "family": "NARRATIVE_STAKES_REGIME", "weight": -0.10, "side": "targeted_offense",
        "block_eligible": False, "off_epa": 0.010, "def_epa": 0.0,
        "sack_mult": 0.0, "int_mult": 0.0, "def_sack_mult": 0.0,
        "pass_rate": 0.012, "fg_prob": 0.0, "cqr": 0.05,
    },
    "DIVISIONAL_FIRST_PLACE_OR_MUST_WIN_STAKES": {
        "family": "NARRATIVE_STAKES_REGIME", "weight": -0.06, "side": "stakes",
        "block_eligible": False, "off_epa": 0.005, "def_epa": -0.005,
        "sack_mult": 0.0, "int_mult": 0.0, "def_sack_mult": 0.0,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.0,
    },
    "ELIMINATED_TANK_OR_ROOKIE_WALL_REGIME": {
        "family": "NARRATIVE_STAKES_REGIME", "weight": 0.20, "side": "late_season_effort",
        "block_eligible": False, "off_epa": -0.014, "def_epa": 0.014,
        "sack_mult": 0.04, "int_mult": 0.04, "def_sack_mult": -0.04,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.06,
    },
    "CONTRACT_INCENTIVE_OR_MILESTONE_WATCH": {
        "family": "NARRATIVE_STAKES_REGIME", "weight": -0.04, "side": "player_prop_watch",
        "block_eligible": False, "off_epa": 0.0, "def_epa": 0.0,
        "sack_mult": 0.0, "int_mult": 0.0, "def_sack_mult": 0.0,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.02,
    },
    # Family 9: WEATHER_ATMOSPHERE (2)
    "SEVERE_WEATHER_WIND_COLD_PRECIP_SHOCK": {
        "family": "WEATHER_ATMOSPHERE", "weight": 0.22, "side": "weather",
        "block_eligible": False, "off_epa": -0.020, "def_epa": 0.0,
        "sack_mult": 0.0, "int_mult": 0.06, "def_sack_mult": 0.0,
        "pass_rate": -0.045, "fg_prob": -0.055, "cqr": 0.07,
    },
    "HOME_PRIMETIME_ATMOSPHERE_SPOT": {
        "family": "WEATHER_ATMOSPHERE", "weight": -0.06, "side": "home_atmosphere",
        "block_eligible": False, "off_epa": 0.006, "def_epa": -0.006,
        "sack_mult": 0.0, "int_mult": 0.0, "def_sack_mult": 0.03,
        "pass_rate": 0.0, "fg_prob": 0.0, "cqr": 0.0,
    },
}

# Compiled Regex Detectors (7-bit ASCII)
_QB_RELEASE_TX_RE = re.compile(
    r"(?:released|waived|cut)\s+qb\s+([A-Z][A-Za-z'.-]+(?:\s+[A-Z][A-Za-z'.-]+){0,3})(?=\s+(?:from|and)\b|[.,;:]|$)",
    re.IGNORECASE,
)
_SUSPENDED_TX_RE = re.compile(
    r"(?:placed|suspended)\s+(?:([A-Z]{1,4})\s+)?([A-Z][A-Za-z'.-]+(?:\s+[A-Z][A-Za-z'.-]+){0,3})\s+on\s+(?:the\s+)?reserve/suspended|"
    r"suspended\s+(?:([A-Z]{1,4})\s+)?([A-Z][A-Za-z'.-]+(?:\s+[A-Z][A-Za-z'.-]+){0,3}?)(?=\s+(?:one\s+game|1\s+game|two\s+games|four\s+games|for|from|and|without|indefinitely)\b|[.,;:]|$)",
    re.IGNORECASE,
)
_CONDUCT_DETRIMENTAL_RE = re.compile(
    r"conduct\s+detrimental|team\s+suspension|suspended\s+(?:by\s+(?:the\s+)?team|one\s+game|1\s+game)",
    re.IGNORECASE,
)
_LEAGUE_SUSPENSION_RE = re.compile(
    r"reserve/suspended|nfl\s+suspended|violating\s+(?:nfl|league|substance|ped|gambling)|policy\s+violation",
    re.IGNORECASE,
)
_REINSTATED_TX_RE = re.compile(
    r"(?:reinstated|activated)\s+(?:([A-Z]{1,4})\s+)?([A-Z][A-Za-z'.-]+(?:\s+[A-Z][A-Za-z'.-]+){0,3})\s+from\s+(?:the\s+)?(?:physically unable|pup|injured reserve|ir)",
    re.IGNORECASE,
)
_DESIGNATED_RETURN_TX_RE = re.compile(
    r"designated\s+(?:([A-Z]{1,4})\s+)?([A-Z][A-Za-z'.-]+(?:\s+[A-Z][A-Za-z'.-]+){0,3})\s+to\s+return\s+from\s+injured\s+reserve",
    re.IGNORECASE,
)
_IR_PLACED_TX_RE = re.compile(
    r"placed\s+(?:([A-Z]{1,4})\s+)?([A-Z][A-Za-z'.-]+(?:\s+[A-Z][A-Za-z'.-]+){0,3})\s+on\s+injured\s+reserve",
    re.IGNORECASE,
)
_ST_TX_RE = re.compile(
    r"(?:signed|elevated|claimed|placed|waived|released)\s+(K|P|LS)\s+([A-Z][A-Za-z'.-]+(?:\s+[A-Z][A-Za-z'.-]+){0,3})",
    re.IGNORECASE,
)
_HIGH_PROFILE_SIGNING_TX_RE = re.compile(
    r"(?:agreed\s+to\s+terms\s+with|acquired|traded\s+for|claimed)\s+(?:([A-Z]{1,4})\s+)?([A-Z][A-Za-z'.-]+(?:\s+[A-Z][A-Za-z'.-]+){0,3})",
    re.IGNORECASE,
)

_QB_RELEASE_HEADLINE_RE = re.compile(
    r"(?:released|cut|parts?\s+ways|waived).*(?:quarterback|\bqb\b|rodgers)|"
    r"(?:quarterback|\bqb\b|rodgers).*(?:released|cut|parts?\s+ways|waived)",
    re.IGNORECASE,
)
_QB_OUT_IR_HEADLINE_RE = re.compile(
    r"without\s+(?:qb\s+|quarterback\s+)?[A-Z][A-Za-z'.-]+|"
    r"(?:battle\s+of\s+backup\s+qbs|backup\s+qbs?\s+start|qb\s+.*\b(?:out|ir|injured\s+reserve)\b)",
    re.IGNORECASE,
)
_QB_BENCH_RE = re.compile(
    r"\b(?:bench|benched|benching)\b|"
    r"(?:named|names|turn(?:s|ed|ing)?\s+to|starting)\s+.*(?:quarterback|\bqb\b|starter)",
    re.IGNORECASE,
)
_QB_DNP_CONCUSSION_RE = re.compile(
    r"(?:qb|quarterback)\b.*\b(?:ankle|concussion|sits?\s+out|dnp|did\s+not\s+practice|questionable)\b|"
    r"\b(?:purdy|mahomes|allen|love|stafford|prescott|herbert|stroud|nix|goff|daniels|mayfield|burrow)\b.*\b(?:injury|sits?\s+out|dnp|concussion)\b",
    re.IGNORECASE,
)
_QB_RETURN_DEBUT_RE = re.compile(
    r"(?:makes\s+(?:his\s+)?(?:home\s+)?debut|second\s+act|starts?\s+for\s+.*hopes\s+to\s+follow|returns?\s+as\s+starter)",
    re.IGNORECASE,
)
_HC_FIRED_RE = re.compile(
    r"(?:fire[sd]?|dismiss(?:ed)?|parts?\s+ways\s+with)\s+(?:head\s+coach|\bhc\b)|interim\s+head\s+coach",
    re.IGNORECASE,
)
_OC_FIRED_RE = re.compile(
    r"(?:fire[sd]?|dismiss(?:ed)?|relieved|stripped)\s+(?:offensive\s+coordinator|\boc\b|play[\s-]?call(?:ing|er))|"
    r"interim\s+offensive\s+coordinator",
    re.IGNORECASE,
)
_DC_FIRED_RE = re.compile(
    r"(?:fire[sd]?|dismiss(?:ed)?)\s+(?:defensive\s+coordinator|\bdc\b)|interim\s+(?:basis|dc|defensive\s+coordinator).*\b(?:fire|dc)\b",
    re.IGNORECASE,
)
_LOCKER_ROOM_RE = re.compile(
    r"\b(?:accusations|defends?\s+himself|fallout|mcafee|podcast|scorched-earth|"
    r"locker\s+room|rift|mutiny|blasts?\s+coach|criticizes?\s+coach|controversy)\b",
    re.IGNORECASE,
)
_SCHEME_SIMPLIFY_RE = re.compile(
    r"\bsimplifying\s+(?:the\s+)?(?:operation|offense|playbook|scheme)|scaling\s+back\s+playbook\b",
    re.IGNORECASE,
)
_SKID_HOT_SEAT_RE = re.compile(
    r"\b\d+-game\s+(?:losing\s+)?skid\b|\blimp(?:s|ing)?\s+in\b|\bhot\s+seat\b|\bbiggest\s+disappointment",
    re.IGNORECASE,
)
_OFF_FIELD_DISTRACTION_RE = re.compile(
    r"\b(?:insinuations|arrest|lawsuit|legal|harassment|domestic|trying\s+to\s+contact\s+ex|investigation|police)\b",
    re.IGNORECASE,
)
_HOLD_IN_TRADE_REQ_RE = re.compile(
    r"\b(?:trade\s+request|demands?\s+trade|hold[\s-]?in|holdout|disgruntled)\b",
    re.IGNORECASE,
)
_RB_OUT_CONCUSSION_HEADLINE_RE = re.compile(
    r"\brb\s+[A-Z][A-Za-z'.-]+(?:\s+[A-Z][A-Za-z'.-]+){0,3}\b.*?\b(?:out|concussion\s+protocol|groin|suspended)\b",
    re.IGNORECASE,
)
_CLUSTER_STARTERS_RE = re.compile(
    r"\bamong\s+(?:4|5|6|7|several)\s+starters\b|\b(?:5|6|7)\s+starters\b.*\b(?:questionable|out|injured)\b",
    re.IGNORECASE,
)
_ROOKIE_WALL_RE = re.compile(
    r"\brookie\s+wall\b|\beliminated\b|\btank(?:ing)?\b|\bevaluating\s+young\b|\bwoeful\b",
    re.IGNORECASE,
)
_REVENGE_HEADLINE_RE = re.compile(
    r"\b(?:revenge|fittingly\s+against|former\s+(?:team|coach|oc|coordinator)|reunites?\s+with)\b",
    re.IGNORECASE,
)
_STAKES_HEADLINE_RE = re.compile(
    r"\b(?:first\s+place|division\s+lead|must[\s-]win|playoff\s+berth|rival)\b",
    re.IGNORECASE,
)
_INCENTIVE_MILESTONE_RE = re.compile(
    r"\b(?:contract\s+incentive|milestone|bonus|record\s+watch|tracking\s+records)\b",
    re.IGNORECASE,
)

# Caches
_TEAM_CACHE: dict[str, dict[str, Any]] = {}
_TX_LIST_CACHE: list[dict[str, Any]] | None = None
_INJURIES_MAP_CACHE: dict[str, list[dict[str, Any]]] | None = None
_STARTER_CTX_CACHE: dict[str, dict[str, Any]] | None = None
_SCHEDULE_ROWS_CACHE: list[dict[str, Any]] | None = None


def _canon_team(team: str) -> str:
    t = str(team or "").strip().upper()
    if t == "LA":
        return "LAR"
    if t == "WSH":
        return "WAS"
    if t == "JAC":
        return "JAX"
    return t


def _clean_ascii(text: str) -> str:
    return text.encode("ascii", "ignore").decode("ascii").strip()


def _norm_person_name(name: str) -> str:
    s = _clean_ascii(name).lower().replace(".", "").replace("'", "")
    for suf in (" jr", " sr", " iii", " ii", " iv"):
        if s.endswith(suf):
            s = s[: -len(suf)]
    return " ".join(s.split())


def _names_match(a: str, b: str) -> bool:
    na = _norm_person_name(a)
    nb = _norm_person_name(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    pa = na.split()
    pb = nb.split()
    # Match abbreviated PBP form like "A.Rodgers" -> "a rodgers" against "Aaron Rodgers"
    if len(pa) >= 2 and len(pb) >= 2 and pa[-1] == pb[-1]:
        if pa[0][0] == pb[0][0] and (len(pa[0]) == 1 or len(pb[0]) == 1):
            return True
    # Last-name-only headline reference when corroborated by context
    if len(pa) == 1 and len(pb) >= 2 and pa[0] == pb[-1]:
        return True
    if len(pb) == 1 and len(pa) >= 2 and pb[0] == pa[-1]:
        return True
    return False


def _parse_iso_utc(raw: str | None) -> datetime | None:
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def is_short_week_kickoff(kickoff_utc: str | None) -> bool:
    """Return True if kickoff falls on Thursday (weekday 3) or Friday (weekday 4) US/Eastern."""
    dt = _parse_iso_utc(kickoff_utc)
    if dt is None:
        return False
    et = dt.astimezone(ZoneInfo("America/New_York"))
    return et.weekday() in (3, 4)


def _fetch_json(url: str, timeout: float = 8.0) -> dict[str, Any] | None:
    req = urllib.request.Request(url, headers={"User-Agent": "GSE-BreakingNewsRadar/2.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def _load_cached_snapshot() -> dict[str, Any]:
    if not CACHE_PATH.is_file():
        return {}
    try:
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _is_within_window(raw_ts: str | None, ref_utc: datetime, max_days: int = 7) -> bool:
    if not raw_ts:
        return True
    dt = _parse_iso_utc(raw_ts)
    if dt is None:
        return True
    delta = ref_utc - dt
    return timedelta(days=-1) <= delta <= timedelta(days=max_days)


def _load_team_starter_context() -> dict[str, dict[str, Any]]:
    """Load cached causal QB1 + primary starter context from stage0 truth & PBP."""
    global _STARTER_CTX_CACHE
    if _STARTER_CTX_CACHE is not None:
        return _STARTER_CTX_CACHE

    ctx: dict[str, dict[str, Any]] = {
        tm: {"qb1": "", "pbp_qb1": "", "starters": set()}
        for tm in TEAM_KEYWORDS
    }

    def _stage0_week_num(path_obj: Path) -> int:
        m = re.search(r"_w(\d+)\.json$", path_obj.name)
        return int(m.group(1)) if m else 0

    stage0_files = sorted(
        (REPO_ROOT / "data" / "nflverse").glob("stage0_truth_s2026_w*.json"),
        key=_stage0_week_num,
        reverse=True,
    )
    if stage0_files:
        try:
            s0 = json.loads(stage0_files[0].read_text(encoding="utf-8"))
            for tm, qnm in (s0.get("confirmed_qb1") or {}).items():
                ctm = _canon_team(tm)
                if ctm in ctx and qnm:
                    ctx[ctm]["qb1"] = str(qnm).strip()
        except Exception:
            pass

    pbp_path = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "play_by_play_2026.parquet"
    if not pbp_path.is_file():
        pbp_path = REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w10.parquet"
    if pbp_path.is_file():
        try:
            import duckdb

            con = duckdb.connect()
            rows = con.execute(
                f"""
                SELECT posteam, passer_player_name, MAX(week) AS last_wk, COUNT(*) AS n_db
                FROM read_parquet('{pbp_path.as_posix()}')
                WHERE season_type = 'REG' AND qb_dropback = 1 AND passer_player_name IS NOT NULL
                GROUP BY 1, 2
                ORDER BY 1, 3 DESC, 4 DESC
                """
            ).fetchall()
            con.close()
            seen_qb: set[str] = set()
            for tm_raw, pnm, _lw, _n in rows:
                ctm = _canon_team(str(tm_raw or ""))
                if ctm in ctx and ctm not in seen_qb and pnm:
                    seen_qb.add(ctm)
                    ctx[ctm]["pbp_qb1"] = str(pnm).strip()
        except Exception:
            pass

    _STARTER_CTX_CACHE = ctx
    return ctx


def _load_schedule_rows() -> list[dict[str, Any]]:
    global _SCHEDULE_ROWS_CACHE
    if _SCHEDULE_ROWS_CACHE is not None:
        return _SCHEDULE_ROWS_CACHE
    sched_csv = REPO_ROOT / "data" / "nflverse" / "schedules_2026.csv"
    if not sched_csv.is_file():
        _SCHEDULE_ROWS_CACHE = []
        return []
    rows: list[dict[str, Any]] = []
    try:
        with sched_csv.open("r", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if str(r.get("season") or "") == "2026" and str(r.get("game_type") or "") == "REG":
                    rows.append(dict(r))
    except Exception:
        rows = []

    # Enrich missing Week 11+ scores / OT flags from settled non-market parquet and live PBP
    missing_idx: dict[tuple[int, str, str], dict[str, Any]] = {}
    for r in rows:
        hs = str(r.get("home_score") or "").strip()
        if hs in ("", "NA", "nan", "None"):
            try:
                wk = int(float(r.get("week") or 0))
            except Exception:
                continue
            hm = _canon_team(r.get("home_team", ""))
            aw = _canon_team(r.get("away_team", ""))
            if wk > 0 and hm and aw:
                missing_idx[(wk, aw, hm)] = r

    if missing_idx:
        try:
            import duckdb

            con = duckdb.connect()
            try:
                games_pq = REPO_ROOT / "data" / "nflverse" / "games_2026_w11_settled_nonmarket.parquet"
                if games_pq.is_file():
                    g_rows = con.execute(
                        f"SELECT week, away_team, home_team, away_score, home_score, overtime "
                        f"FROM read_parquet('{games_pq.as_posix()}') "
                        f"WHERE season = 2026 AND game_type = 'REG' AND home_score IS NOT NULL"
                    ).fetchall()
                    for wk, aw_raw, hm_raw, aw_s, hm_s, ot in g_rows:
                        key = (int(wk), _canon_team(str(aw_raw or "")), _canon_team(str(hm_raw or "")))
                        if key in missing_idx and hm_s is not None and aw_s is not None:
                            rec = missing_idx[key]
                            rec["home_score"] = str(float(hm_s))
                            rec["away_score"] = str(float(aw_s))
                            rec["overtime"] = str(float(ot or 0.0))

                still_missing = {
                    k: v
                    for k, v in missing_idx.items()
                    if str(v.get("home_score") or "").strip() in ("", "NA", "nan", "None")
                }
                pbp_pq = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "play_by_play_2026.parquet"
                if still_missing and pbp_pq.is_file():
                    p_rows = con.execute(
                        f"SELECT week, away_team, home_team, MAX(total_away_score), MAX(total_home_score), MAX(qtr) "
                        f"FROM read_parquet('{pbp_pq.as_posix()}') "
                        f"WHERE season_type = 'REG' AND week >= 11 "
                        f"GROUP BY 1, 2, 3"
                    ).fetchall()
                    for wk, aw_raw, hm_raw, aw_s, hm_s, max_qtr in p_rows:
                        key = (int(wk), _canon_team(str(aw_raw or "")), _canon_team(str(hm_raw or "")))
                        if key in still_missing and hm_s is not None and aw_s is not None:
                            rec = still_missing[key]
                            rec["home_score"] = str(float(hm_s))
                            rec["away_score"] = str(float(aw_s))
                            rec["overtime"] = "1.0" if float(max_qtr or 4.0) >= 5.0 else "0.0"
            finally:
                con.close()
        except Exception:
            pass

    _SCHEDULE_ROWS_CACHE = rows
    return rows


def compute_team_schedule_context(
    team: str,
    opponent: str | None = None,
    kickoff_utc: str | None = None,
    week: int | None = None,
) -> dict[str, Any]:
    """Compute real schedule rest days, 3-in-11 compression, prev OT, travel & OC grudge."""
    tm = _canon_team(team)
    opp = _canon_team(opponent) if opponent else ""
    rows = _load_schedule_rows()

    team_games: list[dict[str, Any]] = []
    target_game: dict[str, Any] | None = None

    for r in rows:
        hm = _canon_team(r.get("home_team", ""))
        aw = _canon_team(r.get("away_team", ""))
        if tm not in (hm, aw):
            continue
        wk_val = int(float(r["week"])) if str(r.get("week") or "").strip() else 0
        hs = r.get("home_score")
        has_score = hs is not None and str(hs).strip() not in ("", "NA", "nan", "None")
        rec = {
            "week": wk_val,
            "gameday": str(r.get("gameday") or "").strip(),
            "weekday": str(r.get("weekday") or "").strip(),
            "home_team": hm,
            "away_team": aw,
            "is_home": (hm == tm),
            "opp": aw if hm == tm else hm,
            "has_score": has_score,
            "home_score": float(hs) if has_score else None,
            "away_score": float(r.get("away_score")) if has_score else None,
            "overtime": (float(r.get("overtime") or 0) > 0) if str(r.get("overtime") or "").strip() not in ("", "NA") else False,
            "away_rest": float(r["away_rest"]) if str(r.get("away_rest") or "").strip() not in ("", "NA") else 7.0,
            "home_rest": float(r["home_rest"]) if str(r.get("home_rest") or "").strip() not in ("", "NA") else 7.0,
            "div_game": str(r.get("div_game") or "0").strip() == "1",
        }
        team_games.append(rec)

    team_games.sort(key=lambda g: (g["week"], g["gameday"]))

    # Identify target upcoming game
    if week is not None:
        target_game = next((g for g in team_games if g["week"] == int(week)), None)
    if target_game is None and opp:
        target_game = next((g for g in team_games if g["opp"] == opp and not g["has_score"]), None)
    if target_game is None:
        target_game = next((g for g in team_games if not g["has_score"]), None)

    completed = [g for g in team_games if g["has_score"] and (target_game is None or g["week"] < target_game["week"])]
    wins = 0
    losses = 0
    for g in completed:
        hs = float(g["home_score"] or 0.0)
        as_ = float(g["away_score"] or 0.0)
        tm_pts, opp_pts = (hs, as_) if g["is_home"] else (as_, hs)
        if tm_pts > opp_pts:
            wins += 1
        elif tm_pts < opp_pts:
            losses += 1

    rest_days = 7.0
    prev_ot = False
    span_3_days = 14.0
    is_home = False
    is_divisional = False
    target_week = int(week or (target_game["week"] if target_game else 12))
    resolved_opp = opp or (target_game["opp"] if target_game else "")

    if target_game is not None:
        rest_days = target_game["home_rest"] if target_game["is_home"] else target_game["away_rest"]
        is_home = bool(target_game["is_home"])
        is_divisional = bool(target_game["div_game"])
        if completed:
            prev_ot = bool(completed[-1]["overtime"])
        if len(completed) >= 2:
            try:
                d_cur = datetime.strptime(target_game["gameday"], "%Y-%m-%d")
                d_prev2 = datetime.strptime(completed[-2]["gameday"], "%Y-%m-%d")
                span_3_days = float((d_cur - d_prev2).days)
            except Exception:
                pass
    elif resolved_opp and resolved_opp in TEAM_DIVISIONS and tm in TEAM_DIVISIONS:
        is_divisional = TEAM_DIVISIONS[tm] == TEAM_DIVISIONS[resolved_opp]

    venue_tm = tm if is_home else resolved_opp
    tz_shift = abs(TEAM_TZ_OFFSET.get(tm, -6.0) - TEAM_TZ_OFFSET.get(venue_tm, -6.0)) if venue_tm else 0.0
    altitude_m = 1609.0 if venue_tm == "DEN" else 150.0
    if not is_home and venue_tm == "DEN":
        altitude_shock = True
    else:
        altitude_shock = False

    grudge_match = any(
        (tm == c_tm and resolved_opp == f_tm) or (resolved_opp == c_tm and tm == f_tm)
        for c_tm, f_tm, _cname in DEPARTED_OC_MATCHUPS
    )

    is_short_week = bool(rest_days <= 5.5 or is_short_week_kickoff(kickoff_utc))

    return {
        "team": tm,
        "opponent": resolved_opp,
        "week": target_week,
        "is_home": is_home,
        "rest_days": rest_days,
        "days_span_last_3_games": span_3_days,
        "prev_game_went_ot": prev_ot,
        "is_short_week": is_short_week,
        "three_in_11_days": bool(span_3_days <= 11.5),
        "is_divisional": is_divisional,
        "tz_shift_hours": tz_shift,
        "altitude_m": altitude_m,
        "altitude_shock": altitude_shock,
        "wins": wins,
        "losses": losses,
        "win_pct": round(wins / max(1, wins + losses), 4),
        "departed_oc_grudge": grudge_match,
    }


def _headline_mentions_team(team: str, text: str) -> bool:
    tlow = text.lower()
    kws = TEAM_KEYWORDS.get(_canon_team(team), ())
    return any(re.search(rf"\b{re.escape(kw)}\b", tlow) for kw in kws)


def _headline_mentions_other_team(team: str, text: str) -> bool:
    tlow = text.lower()
    ctm = _canon_team(team)
    for other, kws in TEAM_KEYWORDS.items():
        if other == ctm:
            continue
        if any(re.search(rf"\b{re.escape(kw)}\b", tlow) for kw in kws):
            return True
    return False


def _headline_subject_matches_team(team: str, text: str) -> bool:
    """Ensure cross-team preview headlines attribute events only to the affected team."""
    if _headline_mentions_team(team, text):
        return True
    # Single-team headline returned from ESPN team endpoint that omits club name
    if not _headline_mentions_other_team(team, text):
        return True
    return False


def _route_position_group(pos: str) -> str:
    p = str(pos or "").strip().upper()
    if p in ("QB",):
        return "QB"
    if p in ("RB", "FB"):
        return "RB"
    if p in ("WR", "TE"):
        return "WR_TE"
    if p in ("LT", "RT", "OT", "T"):
        return "OL_TACKLE"
    if p in ("C", "G", "OG", "LG", "RG", "OL"):
        return "OL_INTERIOR"
    if p in ("DE", "DT", "DL", "EDGE", "NT", "LB", "OLB", "ILB", "MLB"):
        return "DEF_FRONT"
    if p in ("CB", "S", "FS", "SS", "DB"):
        return "DEF_SECONDARY"
    if p in ("K",):
        return "K"
    if p in ("P", "LS"):
        return "ST_P_LS"
    return "OTHER"


def score_team_turbulence_signals(
    team: str,
    transactions: Sequence[dict[str, Any]],
    headlines: Sequence[dict[str, Any]],
    *,
    kickoff_utc: str | None = None,
    as_of_utc: datetime | None = None,
    injuries: Sequence[dict[str, Any]] | None = None,
    schedule_ctx: Mapping[str, Any] | None = None,
    weather_ctx: Mapping[str, Any] | None = None,
    opponent: str | None = None,
    known_qb1: str | None = None,
    known_starters: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Universal 37-signal classifier across transactions, news, injuries, schedule & weather."""
    tm = _canon_team(team)
    ref_dt = as_of_utc or datetime.now(timezone.utc)
    starter_ctx = _load_team_starter_context().get(tm, {})
    resolved_qb1 = str(known_qb1 or starter_ctx.get("qb1") or "").strip()
    pbp_qb1 = str(starter_ctx.get("pbp_qb1") or "").strip()
    starter_pool = [s for s in (known_starters or []) if s]

    sched = dict(schedule_ctx) if schedule_ctx is not None else (
        compute_team_schedule_context(tm, opponent=opponent, kickoff_utc=kickoff_utc)
        if opponent is not None
        else {}
    )

    triggered: dict[str, dict[str, Any]] = {}
    released_players: list[dict[str, str]] = []
    suspended_players: list[dict[str, str]] = []
    reinstated_players: list[dict[str, str]] = []
    acute_out_players: list[dict[str, str]] = []
    questionable_cluster_players: list[dict[str, str]] = []
    audit_ignored_transactions: list[str] = []
    player_usage_alerts: list[str] = []
    matched_tx: list[str] = []
    matched_headlines: list[str] = []

    def _trigger(
        sig_id: str,
        *,
        evidence: str,
        scale: float = 1.0,
        players: Sequence[str] = (),
        override_side_deltas: Mapping[str, float] | None = None,
    ) -> None:
        meta = SIGNAL_CATALOG[sig_id]
        existing = triggered.get(sig_id)
        if existing is not None:
            if scale > existing["scale"]:
                existing["scale"] = scale
            for pl in players:
                if pl and pl not in existing["players"]:
                    existing["players"].append(pl)
            return
        entry: dict[str, Any] = {
            "id": sig_id,
            "family": meta["family"],
            "side": meta["side"],
            "weight": round(float(meta["weight"]) * float(scale), 4),
            "scale": float(scale),
            "block_eligible": bool(meta["block_eligible"]),
            "evidence": _clean_ascii(evidence)[:180],
            "players": [str(p) for p in players if p],
            "off_epa": float(override_side_deltas.get("off_epa", meta["off_epa"])) * float(scale)
            if override_side_deltas
            else float(meta["off_epa"]) * float(scale),
            "def_epa": float(override_side_deltas.get("def_epa", meta["def_epa"])) * float(scale)
            if override_side_deltas
            else float(meta["def_epa"]) * float(scale),
            "sack_mult": float(override_side_deltas.get("sack_mult", meta["sack_mult"])) * float(scale)
            if override_side_deltas
            else float(meta["sack_mult"]) * float(scale),
            "int_mult": float(override_side_deltas.get("int_mult", meta["int_mult"])) * float(scale)
            if override_side_deltas
            else float(meta["int_mult"]) * float(scale),
            "def_sack_mult": float(override_side_deltas.get("def_sack_mult", meta["def_sack_mult"])) * float(scale)
            if override_side_deltas
            else float(meta["def_sack_mult"]) * float(scale),
            "pass_rate": float(override_side_deltas.get("pass_rate", meta["pass_rate"])) * float(scale)
            if override_side_deltas
            else float(meta["pass_rate"]) * float(scale),
            "fg_prob": float(override_side_deltas.get("fg_prob", meta["fg_prob"])) * float(scale)
            if override_side_deltas
            else float(meta["fg_prob"]) * float(scale),
            "cqr": float(meta["cqr"]) * float(scale),
        }
        triggered[sig_id] = entry

    # Pre-scan team headlines for QB release/cut corroboration
    team_headline_texts: list[tuple[str, str]] = []
    for h in headlines:
        ts_val = h.get("published") or h.get("date")
        if not _is_within_window(str(ts_val) if ts_val else None, ref_dt):
            continue
        title = _clean_ascii(str(h.get("headline") or h.get("title") or ""))
        desc = _clean_ascii(str(h.get("description") or h.get("summary") or ""))
        combined = f"{title} {desc}".strip()
        if combined:
            team_headline_texts.append((title, combined))

    # 1. Inspect NFL Transactions for team `tm`
    for tx in transactions:
        tx_team = _canon_team(
            str((tx.get("team") or {}).get("abbreviation") or tx.get("team_abbr") or "")
        )
        if tx_team and tx_team != tm:
            continue
        ts_val = tx.get("date") or tx.get("timestamp")
        if not _is_within_window(str(ts_val) if ts_val else None, ref_dt):
            continue
        desc = _clean_ascii(str(tx.get("description") or tx.get("text") or ""))
        if not desc:
            continue

        desc_low = desc.lower()
        is_ps_move = "practice squad" in desc_low

        # 1a. Released/Waived QB -> Verify QB1 vs Depth QB!
        m_qb_rel = _QB_RELEASE_TX_RE.search(desc)
        if m_qb_rel and not is_ps_move:
            q_name = _clean_ascii(m_qb_rel.group(1)).rstrip(".,;:")
            is_known_qb1 = (
                (resolved_qb1 and _names_match(q_name, resolved_qb1))
                or (pbp_qb1 and _names_match(q_name, pbp_qb1))
            )
            last_tok = _norm_person_name(q_name).split()[-1] if _norm_person_name(q_name) else ""
            headline_corroborates = any(
                _headline_subject_matches_team(tm, c_txt)
                and (
                    (last_tok and last_tok in c_txt.lower() and _QB_RELEASE_HEADLINE_RE.search(c_txt))
                    or (last_tok and last_tok in c_txt.lower() and _QB_BENCH_RE.search(c_txt))
                    or (last_tok and last_tok in c_txt.lower() and _LOCKER_ROOM_RE.search(c_txt))
                )
                for _t, c_txt in team_headline_texts
            )
            if is_known_qb1 or headline_corroborates or (not resolved_qb1 and not pbp_qb1):
                matched_tx.append(desc[:180])
                if not any(r["name"].lower() == q_name.lower() for r in released_players):
                    released_players.append({"name": q_name, "team": tm, "position": "QB", "status": "RELEASED_MIDWEEK"})
                _trigger("QB1_RELEASED_OR_CUT_MIDWEEK", evidence=desc, players=(q_name,))
            else:
                audit_ignored_transactions.append(f"DEPTH_QB_TRANSACTION: {desc[:140]}")
            continue

        # 1b. Reserve/Suspended or Conduct Detrimental Suspension
        m_susp = _SUSPENDED_TX_RE.search(desc)
        if m_susp and not is_ps_move:
            s_pos = str(m_susp.group(1) or m_susp.group(3) or "").upper()
            s_name = _clean_ascii(str(m_susp.group(2) or m_susp.group(4) or "")).rstrip(".,;:")
            if s_name:
                matched_tx.append(desc[:180])
                suspended_players.append({"name": s_name, "team": tm, "position": s_pos or "UNK", "status": "SUSPENDED"})
                # Also look in headlines for conduct detrimental note
                has_conduct = bool(_CONDUCT_DETRIMENTAL_RE.search(desc)) or any(
                    _headline_subject_matches_team(tm, c) and _CONDUCT_DETRIMENTAL_RE.search(c)
                    for _t, c in team_headline_texts
                )
                pos_grp = _route_position_group(s_pos)
                if has_conduct:
                    _trigger("CONDUCT_DETRIMENTAL_TEAM_SUSPENSION", evidence=desc, players=(s_name,))
                else:
                    _trigger("LEAGUE_SUSPENSION_POLICY_VIOLATION", evidence=desc, players=(s_name,))
                if pos_grp == "RB":
                    _trigger("RB1_OUT_SUSPENDED_OR_CONCUSSION", evidence=desc, players=(s_name,))
                elif pos_grp == "WR_TE":
                    _trigger("WR1_OR_TE1_OUT_OR_IR_MIDWEEK", evidence=desc, players=(s_name,))
                elif pos_grp == "OL_TACKLE":
                    _trigger("OL_STARTER_OUT_OR_IR_MIDWEEK", evidence=desc, scale=1.0, players=(s_name,))
                elif pos_grp == "OL_INTERIOR":
                    _trigger("OL_STARTER_OUT_OR_IR_MIDWEEK", evidence=desc, scale=0.5, players=(s_name,))
                elif pos_grp == "DEF_FRONT":
                    _trigger("DEF_FRONT_EDGE_DL_LB_OUT_OR_IR", evidence=desc, players=(s_name,))
                elif pos_grp == "DEF_SECONDARY":
                    _trigger("DEF_SECONDARY_CB_S_OUT_OR_IR", evidence=desc, players=(s_name,))
            continue

        # 1c. Reinstated from IR / PUP (POSITIVE activation!)
        m_reinst = _REINSTATED_TX_RE.search(desc)
        if m_reinst and not is_ps_move:
            r_pos = str(m_reinst.group(1) or "").upper()
            r_name = _clean_ascii(str(m_reinst.group(2) or "")).rstrip(".,;:")
            if r_name:
                matched_tx.append(desc[:180])
                reinstated_players.append({"name": r_name, "team": tm, "position": r_pos or "UNK", "status": "REINSTATED_ACTIVE"})
                pos_grp = _route_position_group(r_pos)
                if pos_grp == "DEF_FRONT":
                    overrides = {"off_epa": 0.0, "def_epa": -0.020, "def_sack_mult": 0.10, "sack_mult": 0.0, "int_mult": 0.0}
                elif pos_grp == "DEF_SECONDARY":
                    overrides = {"off_epa": 0.0, "def_epa": -0.016, "def_sack_mult": 0.03, "sack_mult": 0.0, "int_mult": 0.0}
                else:
                    overrides = {"off_epa": 0.014, "def_epa": 0.0, "def_sack_mult": 0.0, "sack_mult": -0.04, "int_mult": -0.02}
                _trigger(
                    "STARTER_REINSTATED_FROM_IR_PUP",
                    evidence=desc,
                    players=(f"{r_pos} {r_name}".strip(),),
                    override_side_deltas=overrides,
                )
            continue

        # 1d. Designated to Return from IR (Practice Window only — informational, zero active EPA inflation)
        m_dtr = _DESIGNATED_RETURN_TX_RE.search(desc)
        if m_dtr:
            d_pos = str(m_dtr.group(1) or "").upper()
            d_name = _clean_ascii(str(m_dtr.group(2) or "")).rstrip(".,;:")
            _trigger("DESIGNATED_TO_RETURN_PRACTICE_WINDOW", evidence=desc, players=(d_name,))
            continue

        # 1e. Midweek Placement on IR
        m_ir = _IR_PLACED_TX_RE.search(desc)
        if m_ir and not is_ps_move:
            i_pos = str(m_ir.group(1) or "").upper()
            i_name = _clean_ascii(str(m_ir.group(2) or "")).rstrip(".,;:")
            pos_grp = _route_position_group(i_pos)
            is_known_qb = (
                pos_grp == "QB"
                and (
                    (resolved_qb1 and _names_match(i_name, resolved_qb1))
                    or (pbp_qb1 and _names_match(i_name, pbp_qb1))
                )
            )
            if is_known_qb:
                matched_tx.append(desc[:180])
                acute_out_players.append({"name": i_name, "team": tm, "position": "QB", "status": "PLACED_ON_IR"})
                _trigger("QB1_OUT_OR_IR_MULTI_WEEK", evidence=desc, players=(i_name,))
            elif pos_grp == "OL_TACKLE":
                matched_tx.append(desc[:180])
                acute_out_players.append({"name": i_name, "team": tm, "position": i_pos, "status": "PLACED_ON_IR"})
                _trigger("OL_STARTER_OUT_OR_IR_MIDWEEK", evidence=desc, scale=1.0, players=(i_name,))
            elif pos_grp == "OL_INTERIOR":
                matched_tx.append(desc[:180])
                acute_out_players.append({"name": i_name, "team": tm, "position": i_pos, "status": "PLACED_ON_IR"})
                _trigger("OL_STARTER_OUT_OR_IR_MIDWEEK", evidence=desc, scale=0.5, players=(i_name,))
            elif pos_grp in ("RB", "WR_TE", "DEF_FRONT", "DEF_SECONDARY") and i_name in starter_pool:
                matched_tx.append(desc[:180])
                acute_out_players.append({"name": i_name, "team": tm, "position": i_pos, "status": "PLACED_ON_IR"})
                sig = (
                    "RB1_OUT_SUSPENDED_OR_CONCUSSION"
                    if pos_grp == "RB"
                    else ("WR1_OR_TE1_OUT_OR_IR_MIDWEEK" if pos_grp == "WR_TE" else (
                        "DEF_FRONT_EDGE_DL_LB_OUT_OR_IR" if pos_grp == "DEF_FRONT" else "DEF_SECONDARY_CB_S_OUT_OR_IR"
                    ))
                )
                _trigger(sig, evidence=desc, players=(i_name,))
            else:
                audit_ignored_transactions.append(f"DEPTH_IR_MOVE: {desc[:140]}")
            continue

        # 1f. Special Teams K / P / LS Disruption
        m_st = _ST_TX_RE.search(desc)
        if m_st and not ("from the active roster" in desc_low and is_ps_move):
            st_pos = str(m_st.group(1) or "").upper()
            st_name = _clean_ascii(str(m_st.group(2) or "")).rstrip(".,;:")
            if "injured reserve" in desc_low or "signed" in desc_low or "elevated" in desc_low or "claimed" in desc_low:
                matched_tx.append(desc[:180])
                if st_pos == "K":
                    _trigger("KICKER_INJURED_OR_EMERGENCY_SIGNING", evidence=desc, players=(st_name,))
                else:
                    _trigger("PUNTER_OR_LONG_SNAPPER_DISRUPTION", evidence=desc, players=(st_name,))
                continue

        # 1g. High-profile free agent / trade / waiver acquisition (skip routine PS/OL depth churn)
        m_acq = _HIGH_PROFILE_SIGNING_TX_RE.search(desc)
        if m_acq and any(w in desc_low for w in ("agreed to terms", "traded for", "claimed qb")):
            a_pos = str(m_acq.group(1) or "").upper()
            a_name = _clean_ascii(str(m_acq.group(2) or "")).rstrip(".,;:")
            matched_tx.append(desc[:180])
            _trigger("HIGH_PROFILE_MIDSEASON_ACQUISITION", evidence=desc, players=(f"{a_pos} {a_name}".strip(),))
            continue

        if is_ps_move:
            audit_ignored_transactions.append(f"PRACTICE_SQUAD_CHURN: {desc[:140]}")

    # 2. Inspect ESPN Team News Headlines (subject-attributed to `tm`)
    for title, combined in team_headline_texts:
        if not _headline_subject_matches_team(tm, combined):
            continue
        hit = False
        comb_low = combined.lower()

        if _QB_RELEASE_HEADLINE_RE.search(combined) and "practice squad" not in comb_low:
            # Verify whether headline is specifically about this club's starter releasing/cutting QB
            if any(
                any(re.search(rf"\b{re.escape(kw)}\b", comb_low) for kw in TEAM_KEYWORDS.get(tm, ()))
                and any(w in comb_low for w in ("cut", "released", "waived", "parts ways"))
                for _ in (0,)
            ) or not _headline_mentions_other_team(tm, combined):
                _trigger("QB1_RELEASED_OR_CUT_MIDWEEK", evidence=title)
                hit = True

        if _QB_OUT_IR_HEADLINE_RE.search(combined):
            _trigger("QB1_OUT_OR_IR_MULTI_WEEK", evidence=title)
            hit = True

        if _QB_BENCH_RE.search(combined):
            _trigger("QB1_BENCHED_TRANSITION", evidence=title)
            hit = True

        if _QB_DNP_CONCUSSION_RE.search(combined):
            _trigger("QB1_CONCUSSION_OR_DNP_MIDWEEK", evidence=title)
            hit = True

        if _QB_RETURN_DEBUT_RE.search(combined):
            _trigger("QB1_RETURN_OR_DEBUT_TRANSITION", evidence=title)
            hit = True

        if _HC_FIRED_RE.search(combined):
            _trigger("HC_FIRED_OR_INTERIM_TAKEOVER", evidence=title)
            hit = True
        elif _OC_FIRED_RE.search(combined):
            _trigger("OC_FIRED_OR_PLAYCALLER_STRIPPED", evidence=title)
            hit = True
        elif _DC_FIRED_RE.search(combined):
            _trigger("DC_FIRED_OR_INTERIM_DC_TAKEOVER", evidence=title)
            hit = True

        if _LOCKER_ROOM_RE.search(combined):
            _trigger("COACHING_LOCKER_ROOM_TURBULENCE", evidence=title)
            hit = True

        if _SCHEME_SIMPLIFY_RE.search(combined):
            _trigger("SCHEME_SIMPLIFICATION_MIDWEEK", evidence=title)
            hit = True

        if _SKID_HOT_SEAT_RE.search(combined):
            _trigger("COACHING_HOT_SEAT_OR_LOSING_SKID_SPIRAL", evidence=title)
            hit = True

        if _CONDUCT_DETRIMENTAL_RE.search(combined):
            _trigger("CONDUCT_DETRIMENTAL_TEAM_SUSPENSION", evidence=title)
            hit = True
        elif _LEAGUE_SUSPENSION_RE.search(combined):
            _trigger("LEAGUE_SUSPENSION_POLICY_VIOLATION", evidence=title)
            hit = True

        if _OFF_FIELD_DISTRACTION_RE.search(combined):
            _trigger("OFF_FIELD_LEGAL_OR_PERSONAL_DISTRACTION", evidence=title)
            hit = True

        if _HOLD_IN_TRADE_REQ_RE.search(combined):
            _trigger("TRADE_REQUEST_HOLD_IN_OR_DISGRUNTLED_STAR", evidence=title)
            hit = True

        m_rb_hl = _RB_OUT_CONCUSSION_HEADLINE_RE.search(combined)
        if m_rb_hl:
            # Only attribute to team if team keyword appears or no opponent club does
            expects_play = "expect" in comb_low and "to play" in comb_low
            scale_rb = 0.50 if expects_play else 1.0
            _trigger("RB1_OUT_SUSPENDED_OR_CONCUSSION", evidence=title, scale=scale_rb)
            if not expects_play:
                rb_m = re.search(r"\bRB\s+([A-Z][A-Za-z'.-]+(?:\s+[A-Z][A-Za-z'.-]+){0,3})", combined)
                if rb_m:
                    r_n = _clean_ascii(rb_m.group(1)).rstrip(".,;:")
                    acute_out_players.append({"name": r_n, "team": tm, "position": "RB", "status": "HEADLINE_OUT"})
            hit = True

        if _CLUSTER_STARTERS_RE.search(combined):
            _trigger("STARTER_CLUSTER_INJURY_WAVE", evidence=title)
            hit = True

        if _ROOKIE_WALL_RE.search(combined):
            _trigger("ELIMINATED_TANK_OR_ROOKIE_WALL_REGIME", evidence=title)
            hit = True

        if _REVENGE_HEADLINE_RE.search(combined):
            _trigger("REVENGE_OR_DEPARTED_COORDINATOR_GRUDGE", evidence=title)
            hit = True

        if _STAKES_HEADLINE_RE.search(combined):
            _trigger("DIVISIONAL_FIRST_PLACE_OR_MUST_WIN_STAKES", evidence=title)
            hit = True

        if _INCENTIVE_MILESTONE_RE.search(combined):
            _trigger("CONTRACT_INCENTIVE_OR_MILESTONE_WATCH", evidence=title)
            hit = True

        if hit and title:
            matched_headlines.append(title[:160])

    # 3. Inspect Structured Team Injury Report (if supplied)
    if injuries:
        q_count = 0
        out_count = 0
        for inj in injuries:
            pname = _clean_ascii(str(inj.get("player") or inj.get("full_name") or inj.get("name") or "")).strip()
            ppos = str(inj.get("position") or "").strip().upper()
            st_raw = str(inj.get("status") or inj.get("report_status") or "").strip()
            st_low = st_raw.lower()
            comment = _clean_ascii(str(inj.get("short_comment") or inj.get("injury") or "")).strip()
            pos_grp = _route_position_group(ppos)

            is_out_acute = st_low in ("out", "doubtful", "suspended")
            is_quest = st_low == "questionable"
            if is_out_acute:
                out_count += 1
                if pname:
                    acute_out_players.append({"name": pname, "team": tm, "position": ppos, "status": st_raw.upper()})
            elif is_quest:
                q_count += 1
                if pname:
                    questionable_cluster_players.append({"name": pname, "team": tm, "position": ppos, "status": "QUESTIONABLE"})

            is_qb1_hit = (
                pos_grp == "QB"
                and (
                    (resolved_qb1 and _names_match(pname, resolved_qb1))
                    or (pbp_qb1 and _names_match(pname, pbp_qb1))
                )
            )
            if is_qb1_hit and (is_out_acute or "injured reserve" in st_low):
                _trigger("QB1_OUT_OR_IR_MULTI_WEEK", evidence=f"{pname} ({st_raw}): {comment}", players=(pname,))
            elif is_qb1_hit and (is_quest or "concussion" in comment.lower() or "ankle" in comment.lower()):
                _trigger("QB1_CONCUSSION_OR_DNP_MIDWEEK", evidence=f"{pname} ({st_raw}): {comment}", players=(pname,))
            elif is_out_acute and pos_grp == "RB" and (not starter_pool or pname in starter_pool):
                _trigger("RB1_OUT_SUSPENDED_OR_CONCUSSION", evidence=f"{pname} ({st_raw})", players=(pname,))
            elif is_out_acute and pos_grp == "WR_TE" and (not starter_pool or pname in starter_pool):
                _trigger("WR1_OR_TE1_OUT_OR_IR_MIDWEEK", evidence=f"{pname} ({st_raw})", players=(pname,))
            elif is_out_acute and pos_grp == "OL_TACKLE":
                _trigger("OL_STARTER_OUT_OR_IR_MIDWEEK", evidence=f"{pname} ({ppos} {st_raw})", scale=1.0, players=(pname,))
            elif is_out_acute and pos_grp == "OL_INTERIOR":
                _trigger("OL_STARTER_OUT_OR_IR_MIDWEEK", evidence=f"{pname} ({ppos} {st_raw})", scale=0.5, players=(pname,))
            elif is_out_acute and pos_grp == "DEF_FRONT" and (not starter_pool or pname in starter_pool):
                _trigger("DEF_FRONT_EDGE_DL_LB_OUT_OR_IR", evidence=f"{pname} ({ppos} {st_raw})", players=(pname,))
            elif is_out_acute and pos_grp == "DEF_SECONDARY":
                note_s = f"{pname} ({ppos} {st_raw}; safety deep-shell nuance applied)" if ppos in ("S", "FS", "SS") else f"{pname} ({ppos} {st_raw})"
                _trigger("DEF_SECONDARY_CB_S_OUT_OR_IR", evidence=note_s, players=(pname,))
            elif (is_out_acute or is_quest) and pos_grp == "K":
                _trigger("KICKER_INJURED_OR_EMERGENCY_SIGNING", evidence=f"{pname} (K {st_raw})", players=(pname,))

        if (q_count + out_count) >= 4:
            _trigger(
                "STARTER_CLUSTER_INJURY_WAVE",
                evidence=f"{out_count} Out/Doubtful + {q_count} Questionable on active report",
            )

    # 4. Inspect Schedule / Travel / Fatigue / Stakes / Grudge
    if sched:
        if sched.get("three_in_11_days") or float(sched.get("days_span_last_3_games", 14.0)) <= 11.5:
            _trigger(
                "THREE_GAMES_IN_11_DAYS_COMPRESSION",
                evidence=f"3 games in {sched.get('days_span_last_3_games', 11)} days compression",
            )
        if sched.get("prev_game_went_ot"):
            _trigger("POST_OVERTIME_SHORT_RECOVERY", evidence="Previous game went to Overtime")
        if float(sched.get("tz_shift_hours", 0.0)) >= 2.0 or sched.get("altitude_shock"):
            _trigger(
                "CROSS_COUNTRY_CIRCADIAN_OR_ALTITUDE_SHOCK",
                evidence=f"tz_shift={sched.get('tz_shift_hours', 0)}h altitude_m={sched.get('altitude_m', 150)}",
            )
        if float(sched.get("rest_days", 7.0)) >= 10.0:
            _trigger("POST_BYE_PREPARATION_BOOST", evidence=f"rest_days={sched.get('rest_days')}")
        if sched.get("departed_oc_grudge"):
            _trigger("REVENGE_OR_DEPARTED_COORDINATOR_GRUDGE", evidence=f"Departed-OC matchup vs {sched.get('opponent')}")
        if sched.get("is_divisional") and float(sched.get("win_pct", 0.5)) >= 0.45:
            _trigger("DIVISIONAL_FIRST_PLACE_OR_MUST_WIN_STAKES", evidence=f"Divisional stakes vs {sched.get('opponent')}")
        if int(sched.get("week", 0)) >= 12 and (int(sched.get("wins", 0)) + int(sched.get("losses", 0))) >= 10 and float(sched.get("win_pct", 0.5)) <= 0.275:
            _trigger("ELIMINATED_TANK_OR_ROOKIE_WALL_REGIME", evidence=f"Eliminated late-season win_pct={sched.get('win_pct')}")

    # 5. Inspect Weather / Atmosphere Context
    wx = dict(weather_ctx or {})
    if wx:
        is_indoor = bool(wx.get("is_indoor") or str(wx.get("roof") or "").lower() in ("dome", "closed"))
        wind_mph = float(wx.get("wind_mph", 0.0) or 0.0)
        temp_f = float(wx.get("temp_f", 65.0) or 65.0)
        precip_in = float(wx.get("precip_in", 0.0) or 0.0)
        if not is_indoor and (wind_mph >= 16.0 or temp_f <= 26.0 or precip_in >= 0.12):
            _trigger(
                "SEVERE_WEATHER_WIND_COLD_PRECIP_SHOCK",
                evidence=f"Outdoor wind={wind_mph:.1f}mph temp={temp_f:.1f}F precip={precip_in:.2f}in",
            )
        if (bool(sched.get("is_home")) or bool(wx.get("is_home"))) and is_short_week_kickoff(kickoff_utc):
            _trigger("HOME_PRIMETIME_ATMOSPHERE_SPOT", evidence="Home primetime holiday/night kickoff spot")

    # 6. Short-Week Compounding (`SHORT_WEEK_COMPOUNDING`)
    pos_raw_score = sum(max(0.0, float(t["weight"])) for t in triggered.values())
    short_wk = is_short_week_kickoff(kickoff_utc) or bool(sched.get("is_short_week"))
    if short_wk and pos_raw_score > 0.0:
        _trigger("SHORT_WEEK_COMPOUNDING", evidence="Short-week kickoff compounding active disruption", scale=1.0)
    elif short_wk and sched and not sched.get("is_home") and float(sched.get("rest_days", 7.0)) <= 4.5:
        _trigger("SHORT_WEEK_COMPOUNDING", evidence="Road 4-day short week physical deficit", scale=0.55)

    # 7. Deduplicate overlapping QB-shock headline stacking, then Aggregate Asymmetric Physics
    qb_hierarchy = (
        "QB1_RELEASED_OR_CUT_MIDWEEK",
        "QB1_OUT_OR_IR_MULTI_WEEK",
        "QB1_BENCHED_TRANSITION",
        "QB1_CONCUSSION_OR_DNP_MIDWEEK",
    )
    seen_primary_qb = False
    for qb_sig in qb_hierarchy:
        if qb_sig in triggered:
            if seen_primary_qb:
                triggered.pop(qb_sig, None)
            else:
                seen_primary_qb = True
    if "QB1_RELEASED_OR_CUT_MIDWEEK" in triggered and "COACHING_LOCKER_ROOM_TURBULENCE" in triggered:
        triggered.pop("COACHING_LOCKER_ROOM_TURBULENCE", None)

    raw_disruption_sum = sum(max(0.0, float(t["weight"])) for t in triggered.values())
    raw_net_sum = sum(float(t["weight"]) for t in triggered.values())
    turbulence_score = min(1.0, round(raw_disruption_sum, 4))
    net_turbulence_score = round(max(-0.35, min(1.0, raw_net_sum)), 4)

    off_epa_delta = round(max(-0.095, min(0.045, sum(t["off_epa"] for t in triggered.values()))), 4)
    def_epa_delta = round(max(-0.045, min(0.065, sum(t["def_epa"] for t in triggered.values()))), 4)
    sack_rate_mult_delta = round(max(-0.10, min(0.24, sum(t["sack_mult"] for t in triggered.values()))), 4)
    int_rate_mult_delta = round(max(-0.05, min(0.24, sum(t["int_mult"] for t in triggered.values()))), 4)
    def_sack_rate_mult_delta = round(max(-0.22, min(0.20, sum(t["def_sack_mult"] for t in triggered.values()))), 4)
    pass_rate_delta = round(max(-0.07, min(0.05, sum(t["pass_rate"] for t in triggered.values()))), 4)
    fg_make_prob_delta = round(max(-0.10, min(0.02, sum(t["fg_prob"] for t in triggered.values()))), 4)
    cqr_interval_width_mult = round(min(1.38, 1.0 + sum(t["cqr"] for t in triggered.values())), 4)

    flags = list(triggered.keys())
    has_block_eligible = any(bool(t["block_eligible"]) for t in triggered.values())
    block_backing = bool((turbulence_score >= 0.70 and has_block_eligible) or off_epa_delta <= -0.055)
    block_backing_reason = ""
    if block_backing:
        blk_flags = [t["id"] for t in triggered.values() if t["block_eligible"]]
        block_backing_reason = (
            f"STAGE5_TURBULENCE_CIRCUIT_BREAKER: CRITICAL midweek shock on {tm} "
            f"(score={turbulence_score:.2f}, triggers={','.join(blk_flags[:3]) or 'COMBINED_EPA'})"
        )

    if block_backing or turbulence_score >= 0.70:
        severity = "CRITICAL"
    elif turbulence_score >= 0.30 or any(t["weight"] < 0 for t in triggered.values() if t["id"] == "STARTER_REINSTATED_FROM_IR_PUP"):
        severity = "POSITIVE_BOOST" if turbulence_score == 0.0 and any(t["weight"] < 0 for t in triggered.values()) else "ELEVATED"
    else:
        severity = "NORMAL"

    brief_parts: list[str] = []
    if released_players:
        brief_parts.append(f"{tm} released midweek QB(s): {', '.join(r['name'] for r in released_players)}.")
    if suspended_players:
        brief_parts.append(f"{tm} suspended: {', '.join(s['name'] for s in suspended_players)}.")
    if reinstated_players:
        brief_parts.append(f"{tm} reinstated active: {', '.join(r['name'] for r in reinstated_players)}.")
    if acute_out_players:
        brief_parts.append(f"{tm} acute out/IR: {', '.join(a['name'] for a in acute_out_players[:4])}.")
    if matched_headlines:
        brief_parts.append(f"{tm} news: {'; '.join(matched_headlines[:2])}.")
    if block_backing:
        brief_parts.append(
            f"Severity CRITICAL (score={turbulence_score:.2f}): off_epa {off_epa_delta:+.4f}, "
            f"def_epa {def_epa_delta:+.4f}, CQR {cqr_interval_width_mult:.2f}x, block backing {tm}."
        )
    elif triggered:
        brief_parts.append(
            f"Severity {severity} ({len(triggered)} signals: {', '.join(flags[:4])}): "
            f"off_epa {off_epa_delta:+.4f}, def_epa {def_epa_delta:+.4f}."
        )
    live_context_brief = _clean_ascii(" ".join(brief_parts)) or f"{tm} breaking news & situational status NORMAL."

    return {
        "schema": "gse.team_turbulence_signal.v2",
        "signal_catalog_version": "v2.0_37_signals",
        "signals_evaluated_count": len(SIGNAL_CATALOG),
        "team": tm,
        "turbulence_score": turbulence_score,
        "net_turbulence_score": net_turbulence_score,
        "severity": severity,
        "flags": flags,
        "triggered_signals": list(triggered.values()),
        "released_players": released_players,
        "suspended_players": suspended_players,
        "reinstated_players": reinstated_players,
        "acute_out_players": acute_out_players,
        "questionable_cluster_players": questionable_cluster_players,
        "audit_ignored_transactions": audit_ignored_transactions[:8],
        "player_usage_alerts": player_usage_alerts[:8],
        "matched_transactions": matched_tx[:8],
        "matched_headlines": matched_headlines[:6],
        "off_epa_penalty": off_epa_delta,
        "off_epa_delta": off_epa_delta,
        "def_epa_delta": def_epa_delta,
        "sack_rate_mult_delta": sack_rate_mult_delta,
        "int_rate_mult_delta": int_rate_mult_delta,
        "def_sack_rate_mult_delta": def_sack_rate_mult_delta,
        "pass_rate_delta": pass_rate_delta,
        "fg_make_prob_delta": fg_make_prob_delta,
        "cqr_interval_width_mult": cqr_interval_width_mult,
        "block_backing_turbulent_team": block_backing,
        "block_backing_reason": block_backing_reason,
        "schedule_context": sched,
        "live_context_brief": live_context_brief,
    }


def _get_live_transactions(*, fetch_live: bool = True) -> list[dict[str, Any]]:
    global _TX_LIST_CACHE
    if _TX_LIST_CACHE is not None:
        return _TX_LIST_CACHE
    if fetch_live:
        data = _fetch_json(ESPN_TRANSACTIONS_URL, timeout=8.0)
        if data and isinstance(data.get("transactions"), list):
            _TX_LIST_CACHE = list(data["transactions"])
            return _TX_LIST_CACHE
    cached = _load_cached_snapshot()
    tx_cached = cached.get("transactions")
    return list(tx_cached) if isinstance(tx_cached, list) else []


def _get_live_team_headlines(team: str, *, fetch_live: bool = True) -> list[dict[str, Any]]:
    tm = _canon_team(team)
    espn_id = TEAM_TO_ESPN_ID.get(tm)
    if fetch_live and espn_id is not None:
        data = _fetch_json(ESPN_TEAM_NEWS_URL.format(team_id=espn_id), timeout=8.0)
        if data and isinstance(data.get("articles"), list):
            return list(data["articles"])
    cached = _load_cached_snapshot()
    team_news = ((cached.get("teams") or {}).get(tm) or {}).get("matched_headlines") or []
    return [{"headline": h} for h in team_news]


def _parse_espn_injuries_by_team(payload: Mapping[str, Any]) -> dict[str, list[dict[str, Any]]]:
    by_team: dict[str, list[dict[str, Any]]] = {}
    for tm_entry in payload.get("injuries") or []:
        raw_items = tm_entry.get("injuries") or []
        abbr = ""
        parsed: list[dict[str, Any]] = []
        for inj in raw_items:
            status = str(inj.get("status") or "").strip()
            athlete = inj.get("athlete") or {}
            tm_info = athlete.get("team") or {}
            if not abbr and tm_info.get("abbreviation"):
                abbr = _canon_team(str(tm_info["abbreviation"]))
            if not status:
                continue
            parsed.append(
                {
                    "player": str(athlete.get("displayName") or "").strip(),
                    "position": str((athlete.get("position") or {}).get("abbreviation") or "").strip(),
                    "status": status,
                    "short_comment": str(inj.get("shortComment") or "")[:180],
                }
            )
        if abbr and parsed:
            by_team[abbr] = parsed
    return by_team


def _get_live_injuries_map(*, fetch_live: bool = True) -> dict[str, list[dict[str, Any]]]:
    global _INJURIES_MAP_CACHE
    if _INJURIES_MAP_CACHE is not None:
        return _INJURIES_MAP_CACHE
    if fetch_live:
        data = _fetch_json(ESPN_INJURIES_URL, timeout=8.0)
        if data and isinstance(data.get("injuries"), list):
            _INJURIES_MAP_CACHE = _parse_espn_injuries_by_team(data)
            return _INJURIES_MAP_CACHE
    _INJURIES_MAP_CACHE = {}
    return _INJURIES_MAP_CACHE


def evaluate_team_breaking_news_and_turbulence(
    team: str,
    *,
    kickoff_utc: str | None = None,
    opponent: str | None = None,
    injuries: Sequence[dict[str, Any]] | None = None,
    weather_ctx: Mapping[str, Any] | None = None,
    fetch_live: bool = True,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Evaluate all 37 signals for a single NFL club."""
    tm = _canon_team(team)
    opp = _canon_team(opponent) if opponent else ""
    cache_key = f"{tm}|{opp}|{kickoff_utc or ''}|{int(fetch_live)}"
    if use_cache and weather_ctx is None and injuries is None and cache_key in _TEAM_CACHE:
        return _TEAM_CACHE[cache_key]

    txs = _get_live_transactions(fetch_live=fetch_live)
    headlines = _get_live_team_headlines(tm, fetch_live=fetch_live)
    inj_list = injuries if injuries is not None else _get_live_injuries_map(fetch_live=fetch_live).get(tm)
    sched_ctx = compute_team_schedule_context(tm, opponent=opp or None, kickoff_utc=kickoff_utc)
    res = score_team_turbulence_signals(
        tm,
        txs,
        headlines,
        kickoff_utc=kickoff_utc,
        injuries=inj_list,
        schedule_ctx=sched_ctx,
        weather_ctx=weather_ctx,
        opponent=opp or None,
    )
    if use_cache and weather_ctx is None and injuries is None:
        _TEAM_CACHE[cache_key] = res
    return res


def evaluate_matchup_breaking_news_and_turbulence(
    away: str,
    home: str,
    *,
    kickoff_utc: str | None = None,
    injuries_by_team: Mapping[str, Sequence[dict[str, Any]]] | None = None,
    weather_ctx: Mapping[str, Any] | None = None,
    fetch_live: bool = True,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Evaluate all 37 signals across both teams in a matchup."""
    aw = _canon_team(away)
    hm = _canon_team(home)
    inj_map = dict(injuries_by_team) if injuries_by_team is not None else _get_live_injuries_map(fetch_live=fetch_live)
    aw_wx = dict(weather_ctx or {})
    hm_wx = dict(weather_ctx or {})
    if aw_wx:
        aw_wx["is_home"] = False
        hm_wx["is_home"] = True

    aw_res = evaluate_team_breaking_news_and_turbulence(
        aw,
        kickoff_utc=kickoff_utc,
        opponent=hm,
        injuries=inj_map.get(aw),
        weather_ctx=aw_wx or None,
        fetch_live=fetch_live,
        use_cache=use_cache,
    )
    hm_res = evaluate_team_breaking_news_and_turbulence(
        hm,
        kickoff_utc=kickoff_utc,
        opponent=aw,
        injuries=inj_map.get(hm),
        weather_ctx=hm_wx or None,
        fetch_live=fetch_live,
        use_cache=use_cache,
    )
    briefs = [b for b in (aw_res.get("live_context_brief"), hm_res.get("live_context_brief")) if b]
    return {
        "schema": "gse.breaking_news_turbulence.v2",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "matchup": f"{aw} @ {hm}",
        "away": aw_res,
        "home": hm_res,
        "away_flags": aw_res.get("flags", []),
        "home_flags": hm_res.get("flags", []),
        "all_released_players": list(aw_res.get("released_players", [])) + list(hm_res.get("released_players", [])),
        "all_suspended_players": list(aw_res.get("suspended_players", [])) + list(hm_res.get("suspended_players", [])),
        "all_reinstated_players": list(aw_res.get("reinstated_players", [])) + list(hm_res.get("reinstated_players", [])),
        "any_critical": bool(
            aw_res["block_backing_turbulent_team"] or hm_res["block_backing_turbulent_team"]
        ),
        "combined_brief": _clean_ascii(" | ".join(briefs)),
    }


def scan_active_slate_breaking_news(
    *,
    write_disk: bool = True,
    upload_cloud: bool = False,
    scoreboard_payload: Mapping[str, Any] | None = None,
    injuries_payload: Mapping[str, Any] | None = None,
    weather_by_matchup: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Scan all 32 NFL clubs for midweek breaking news, injuries, schedule & weather signals."""
    sb = dict(scoreboard_payload) if scoreboard_payload is not None else (
        _fetch_json("https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard", timeout=8.0) or {}
    )
    txs = _get_live_transactions(fetch_live=True)
    inj_map = _parse_espn_injuries_by_team(injuries_payload) if injuries_payload is not None else _get_live_injuries_map(fetch_live=True)

    team_matchup_meta: dict[str, dict[str, Any]] = {}
    for ev in sb.get("events") or []:
        ko = str(ev.get("date") or "")
        comp = (ev.get("competitions") or [{}])[0]
        comps = comp.get("competitors") or []
        home_t = next((_canon_team(str((c.get("team") or {}).get("abbreviation") or "")) for c in comps if c.get("homeAway") == "home"), "")
        away_t = next((_canon_team(str((c.get("team") or {}).get("abbreviation") or "")) for c in comps if c.get("homeAway") == "away"), "")
        m_key = f"{away_t}@{home_t}"
        wx_m = dict((weather_by_matchup or {}).get(m_key) or {})
        if away_t:
            team_matchup_meta[away_t] = {"opponent": home_t, "kickoff_utc": ko, "weather": {**wx_m, "is_home": False} if wx_m else None}
        if home_t:
            team_matchup_meta[home_t] = {"opponent": away_t, "kickoff_utc": ko, "weather": {**wx_m, "is_home": True} if wx_m else None}

    all_teams = sorted(set(TEAM_TO_ESPN_ID) - {"LA", "WSH"})
    team_results: dict[str, Any] = {}
    critical_teams: list[str] = []
    elevated_teams: list[str] = []
    positive_boost_teams: list[str] = []
    teams_with_signals: list[str] = []

    for tm in all_teams:
        meta = team_matchup_meta.get(tm) or {}
        ko = meta.get("kickoff_utc")
        opp = meta.get("opponent")
        sched_ctx = compute_team_schedule_context(tm, opponent=opp, kickoff_utc=ko)
        sig = score_team_turbulence_signals(
            tm,
            txs,
            _get_live_team_headlines(tm, fetch_live=True),
            kickoff_utc=ko,
            injuries=inj_map.get(tm),
            schedule_ctx=sched_ctx,
            weather_ctx=meta.get("weather"),
            opponent=opp,
        )
        team_results[tm] = sig
        if sig["flags"]:
            teams_with_signals.append(tm)
        if sig["severity"] == "CRITICAL":
            critical_teams.append(tm)
        elif sig["severity"] == "ELEVATED":
            elevated_teams.append(tm)
        elif sig["severity"] == "POSITIVE_BOOST":
            positive_boost_teams.append(tm)

    bundle: dict[str, Any] = {
        "schema": "gse.slate_breaking_news_turbulence.v2",
        "signal_catalog_version": "v2.0_37_signals",
        "signal_catalog_count": len(SIGNAL_CATALOG),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "teams_scanned": len(team_results),
        "teams_with_signals": teams_with_signals,
        "critical_teams": critical_teams,
        "elevated_teams": elevated_teams,
        "positive_boost_teams": positive_boost_teams,
        "teams": team_results,
    }
    if write_disk:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(bundle, indent=2, ensure_ascii=True) + "\n", encoding="ascii")
        if upload_cloud:
            try:
                from scripts.ops.gse_cloud_artifact_bus import publish_artifact_to_cloud

                bundle["cloud_bus"] = publish_artifact_to_cloud(
                    CACHE_PATH, "current_breaking_news_turbulence.json"
                )
            except Exception as exc:
                bundle["cloud_bus"] = {"ok": False, "error": str(exc)}
    return bundle


__all__ = [
    "CACHE_PATH",
    "DEPARTED_OC_MATCHUPS",
    "SIGNAL_CATALOG",
    "compute_team_schedule_context",
    "evaluate_matchup_breaking_news_and_turbulence",
    "evaluate_team_breaking_news_and_turbulence",
    "is_short_week_kickoff",
    "scan_active_slate_breaking_news",
    "score_team_turbulence_signals",
]
