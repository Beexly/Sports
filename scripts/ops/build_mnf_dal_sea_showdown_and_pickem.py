#!/usr/bin/env python3
"""
scripts/ops/build_mnf_dal_sea_showdown_and_pickem.py

MNF Week 13 (DAL @ SEA, DraftGroup 157416, ESPN Event 401873108) Showdown DFS
& Live Pick'em +EV Builder.

Owned outputs:
  1. data/dfs/week13_mnf_dal_sea_showdown_lineups_2026_12_07.json
  2. data/dfs/week13_mnf_dal_sea_showdown_dk_upload_2026_12_07.csv
  3. docs/dfs/research/2026-12-07/MNF-DAL-AT-SEA-SHOWDOWN-AND-PICKEM-EV-2026-12-07.md
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

import httpx
import numpy as np
import polars as pl
from scipy.optimize import Bounds, LinearConstraint, milp

for _pk in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
    os.environ.pop(_pk, None)

REPO_ROOT = Path(__file__).resolve().parents[2]
OPS_DIR = Path(__file__).resolve().parent
for _p in (str(REPO_ROOT), str(OPS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gse_ev_pickem_scanner as gse
import live_sharp_pickem_scanner as sc

POOL_PATH = REPO_ROOT / "apps" / "web" / "lib" / "fantasy" / "active-dk-nfl-pool.json"
ENGINE_JEV_PATH = REPO_ROOT / "data" / "engine" / "week13_sunday_snf_mnf_5stage_jev_2026_12_06.json"
WEATHER_PATH = REPO_ROOT / "data" / "weather" / "week13_historic_outdoor_verification_2026_12_07.json"
STAGE0_PATH = REPO_ROOT / "data" / "nflverse" / "stage0_truth_s2026_w13.json"
WK13_TX_PATH = REPO_ROOT / "data" / "nflverse" / "week13_live_roster_transactions_and_starters_2026.json"
NFLVERSE_STATS_PATH = REPO_ROOT / "data" / "nflverse" / "stats_player_week_2026.parquet"
NFLVERSE_SNAPS_PATH = REPO_ROOT / "data" / "nflverse" / "snap_counts_2026.parquet"

OUT_JSON = REPO_ROOT / "data" / "dfs" / "week13_mnf_dal_sea_showdown_lineups_2026_12_07.json"
OUT_CSV = REPO_ROOT / "data" / "dfs" / "week13_mnf_dal_sea_showdown_dk_upload_2026_12_07.csv"
OUT_MD = (
    REPO_ROOT
    / "docs"
    / "dfs"
    / "research"
    / "2026-12-07"
    / "MNF-DAL-AT-SEA-SHOWDOWN-AND-PICKEM-EV-2026-12-07.md"
)

DRAFT_GROUP_ID = 157416
ESPN_EVENT_ID = "401873108"
PINNACLE_MNF_PARENT_ID = 1640935540

ESPN_SUMMARY_URL = f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={ESPN_EVENT_ID}"
PP_NFL_URL = "https://partner-api.prizepicks.com/projections?league_id=9&per_page=250"
PP_MULTI_URL = "https://partner-api.prizepicks.com/projections?single_stat=true&per_page=1000"
UD_NFL_URL = "https://api.underdogfantasy.com/v2/over_under_lines?product=fantasy&sport_id=NFL"
UD_NBA_URL = "https://api.underdogfantasy.com/v2/over_under_lines?product=fantasy&sport_id=NBA"
UD_BARE_URL = "https://api.underdogfantasy.com/v2/over_under_lines"
PIN_NFL_MU_URL = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/matchups"
PIN_NFL_MK_URL = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/markets/straight"
PIN_NFL_REL_URL = f"https://guest.api.arcadia.pinnacle.com/0.1/matchups/{PINNACLE_MNF_PARENT_ID}/markets/related/straight"
PIN_NBA_MU_URL = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/487/matchups"
PIN_NBA_MK_URL = "https://guest.api.arcadia.pinnacle.com/0.1/leagues/487/markets/straight"
GSE_EV_URL = "https://www.galaxysportsedge.com/api/ev"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}

OUT_STATUSES = {"O", "OUT", "IR", "INACTIVE", "INJURED RESERVE", "PUP", "SUS", "NFI", "D"}

# Explicit fallback Out/IR floor cross-verified against ESPN 401873108 + Stage 0 Week 13
VERIFIED_INACTIVE_FLOOR_NAMES = {
    "jadarian price",
    "jake ferguson",
    "kavontae turpin",
    "jonathan mingo",
    "cooper kupp",
    "george holani",
    "elijah arroyo",
    "drew lock",
    "nick mullens",
    "malik davis",
    "princeton fant",
    "tyler goodson",
    "jake bobo",
    "robbie ouzts",
    "abraham lucas",
    "chase lundt",
    "jarran reed",
    "elijah klein",
    "devin moore",
}

EMERGENCY_ZERO_SNAP_QBS = {"kyle trask", "sam howell", "jalen milroe", "adrian martinez"}
PS_RESERVE_MINIMAL_NAMES = {
    "anthony smith",
    "jordan hudson",
    "israel abanikanda",
    "michael trigg",
    "ben sims",
    "emmanuel henderson",
    "jacob de jesus",
    "montorie foster",
}

POS_CV = {
    "QB": 0.26,
    "RB": 0.36,
    "WR": 0.42,
    "TE": 0.46,
    "K": 0.32,
    "DST": 0.50,
}


def sanitize_ascii(text: str) -> str:
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00b0": " deg ",
        "\u00b7": "-",
        "\u2192": "->",
        "\u2265": ">=",
        "\u2264": "<=",
    }
    out = text
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out.encode("ascii", errors="replace").decode("ascii")


def assert_pure_ascii_file(path: Path) -> None:
    raw = path.read_bytes()
    bad = [i for i, b in enumerate(raw) if b > 0x7F]
    if bad:
        raise RuntimeError(f"Non-ASCII byte(s) detected in {path}: offsets {bad[:8]}")


def norm_name(raw: str | None) -> str:
    return sc.normalize_player_name(str(raw or ""))


def norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def bonus_300(mu: float, sd: float = 62.0) -> float:
    return 3.0 * (1.0 - norm_cdf((299.5 - mu) / sd)) if mu > 40.0 else 0.0


def bonus_100(mu: float, sd: float = 26.0) -> float:
    return 3.0 * (1.0 - norm_cdf((99.5 - mu) / sd)) if mu > 10.0 else 0.0


def fetch_json_safe(
    url: str,
    *,
    timeout: float = 15.0,
    retries: int = 1,
    sleep_sec: float = 2.0,
) -> tuple[dict[str, Any] | list[Any] | None, dict[str, Any]]:
    telemetry: dict[str, Any] = {
        "url": url,
        "status_code": None,
        "ok": False,
        "bytes": 0,
        "rate_limited_or_blocked": False,
        "fallback_used": False,
        "error": None,
        "fetched_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    for attempt in range(retries + 1):
        try:
            resp = httpx.get(
                url,
                headers=HEADERS,
                timeout=timeout,
                trust_env=False,
                follow_redirects=True,
            )
            telemetry["status_code"] = int(resp.status_code)
            telemetry["bytes"] = len(resp.content)
            if resp.status_code == 200 and resp.content:
                payload = resp.json()
                if isinstance(payload, dict) and "data" in payload and len(payload.get("data") or []) == 0:
                    telemetry["rate_limited_or_blocked"] = True
                    telemetry["error"] = "empty_200_data_rate_limit"
                    if attempt < retries:
                        time.sleep(sleep_sec)
                        continue
                    return payload, telemetry
                telemetry["ok"] = True
                return payload, telemetry
            if resp.status_code in (403, 429):
                telemetry["rate_limited_or_blocked"] = True
                telemetry["error"] = f"HTTP_{resp.status_code}"
                if attempt < retries:
                    time.sleep(sleep_sec)
                    continue
                return None, telemetry
            telemetry["error"] = f"HTTP_{resp.status_code}"
            return None, telemetry
        except (OSError, ValueError, httpx.HTTPError) as exc:
            telemetry["error"] = f"{type(exc).__name__}:{exc}"
            if attempt < retries:
                time.sleep(sleep_sec)
                continue
            return None, telemetry
    return None, telemetry


def load_nflverse_context() -> tuple[dict[tuple[str, str], dict[str, Any]], dict[tuple[str, str], dict[str, Any]]]:
    stats_map: dict[tuple[str, str], dict[str, Any]] = {}
    if NFLVERSE_STATS_PATH.is_file():
        df = pl.read_parquet(NFLVERSE_STATS_PATH).filter(pl.col("team").is_in(["DAL", "SEA"]))
        agg = df.group_by(["player_display_name", "team", "position"]).agg([
            pl.len().alias("gp"),
            pl.col("passing_yards").sum().alias("pass_yds"),
            pl.col("passing_tds").sum().alias("pass_tds"),
            pl.col("passing_interceptions").sum().alias("ints"),
            pl.col("carries").sum().alias("carries"),
            pl.col("rushing_yards").sum().alias("rush_yds"),
            pl.col("rushing_tds").sum().alias("rush_tds"),
            pl.col("targets").sum().alias("targets"),
            pl.col("receptions").sum().alias("receptions"),
            pl.col("receiving_yards").sum().alias("rec_yds"),
            pl.col("receiving_tds").sum().alias("rec_tds"),
            pl.col("fantasy_points_ppr").mean().alias("ppr_avg"),
        ])
        for row in agg.iter_rows(named=True):
            nk = norm_name(row.get("player_display_name"))
            tm = str(row.get("team") or "").upper()
            if nk and tm:
                stats_map[(nk, tm)] = {
                    "gp": int(row["gp"] or 0),
                    "ppr_avg": round(float(row["ppr_avg"] or 0.0), 2),
                    "targets": int(row["targets"] or 0),
                    "receptions": int(row["receptions"] or 0),
                    "rec_yds": int(row["rec_yds"] or 0),
                    "carries": int(row["carries"] or 0),
                    "rush_yds": int(row["rush_yds"] or 0),
                    "pass_yds": int(row["pass_yds"] or 0),
                }

    snaps_map: dict[tuple[str, str], dict[str, Any]] = {}
    if NFLVERSE_SNAPS_PATH.is_file():
        sdf = pl.read_parquet(NFLVERSE_SNAPS_PATH).filter(pl.col("team").is_in(["DAL", "SEA"]))
        sagg = sdf.group_by(["player", "team"]).agg([
            pl.len().alias("gp"),
            pl.col("offense_pct").mean().alias("avg_off_pct"),
            pl.col("week").max().alias("last_week"),
        ])
        for row in sagg.iter_rows(named=True):
            nk = norm_name(row.get("player"))
            tm = str(row.get("team") or "").upper()
            if nk and tm:
                snaps_map[(nk, tm)] = {
                    "snap_gp": int(row["gp"] or 0),
                    "avg_off_pct": round(float(row["avg_off_pct"] or 0.0) * 100.0, 1),
                    "last_week": int(row["last_week"] or 0),
                }
    return stats_map, snaps_map


def parse_espn_live_summary(espn: Mapping[str, Any] | None) -> dict[str, Any]:
    if not isinstance(espn, Mapping):
        return {
            "inactives_by_team": {"DAL": [], "SEA": []},
            "inactive_names_norm": set(),
            "odds": {},
            "weather": {},
            "predictor": {},
        }
    inactives_by_team: dict[str, list[dict[str, Any]]] = {"DAL": [], "SEA": []}
    inactive_names: set[str] = set()
    for blk in espn.get("injuries") or []:
        if not isinstance(blk, Mapping):
            continue
        abbr = str((blk.get("team") or {}).get("abbreviation") or "").upper()
        for inj in blk.get("injuries") or []:
            if not isinstance(inj, Mapping):
                continue
            ath = inj.get("athlete") or {}
            name = str(ath.get("displayName") or "").strip()
            pos = str((ath.get("position") or {}).get("abbreviation") or "").strip()
            status = str(inj.get("status") or "").strip()
            det = inj.get("details") or {}
            fstat = str(((det.get("fantasyStatus") or {}).get("abbreviation")) or "").strip()
            inj_type = str(det.get("type") or "").strip()
            dt_str = str(inj.get("date") or "").strip()
            is_out = status.upper() in OUT_STATUSES or fstat.upper() in OUT_STATUSES
            rec = {
                "name": name,
                "pos": pos,
                "status": status,
                "fantasyStatus": fstat,
                "injury": inj_type,
                "updatedUtc": dt_str,
            }
            if abbr in inactives_by_team:
                inactives_by_team[abbr].append(rec)
            if is_out and name:
                inactive_names.add(norm_name(name))

    pc = (espn.get("pickcenter") or [{}])[0]
    odds = {
        "provider": str((pc.get("provider") or {}).get("name") or "DraftKings"),
        "details": str(pc.get("details") or "SEA -6"),
        "spread": pc.get("spread"),
        "overUnder": pc.get("overUnder"),
        "overOdds": pc.get("overOdds"),
        "underOdds": pc.get("underOdds"),
        "awayMl": (pc.get("awayTeamOdds") or {}).get("moneyLine"),
        "homeMl": (pc.get("homeTeamOdds") or {}).get("moneyLine"),
    }
    gi = espn.get("gameInfo") or {}
    wx = gi.get("weather") or {}
    weather = {
        "displayValue": str(wx.get("displayValue") or "Light rain"),
        "temperatureF": wx.get("temperature", 50),
        "gustMph": wx.get("gust", 21),
        "venue": str((gi.get("venue") or {}).get("fullName") or "Lumen Field"),
    }
    return {
        "inactives_by_team": inactives_by_team,
        "inactive_names_norm": inactive_names,
        "odds": odds,
        "weather": weather,
        "predictor": espn.get("predictor") or {},
    }


def build_conserved_showdown_projections(
    pool_doc: Mapping[str, Any],
    espn_info: Mapping[str, Any],
    jev_game: Mapping[str, Any],
    weather_row: Mapping[str, Any] | None,
    nflverse_stats: Mapping[tuple[str, str], dict[str, Any]],
    nflverse_snaps: Mapping[tuple[str, str], dict[str, Any]],
    pin_props_by_key: Mapping[tuple[str, str], Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Derive conserved T-50m DK PPR projections matching DAL ~23.5 / SEA ~28.0."""
    # Extract Stage-0 / JEV Out lists
    s1_out_dal = set((jev_game.get("stage1_context") or {}).get("out_players_lower", {}).get("DAL", []))
    s1_out_sea = set((jev_game.get("stage1_context") or {}).get("out_players_lower", {}).get("SEA", []))
    s1_out_norm = {norm_name(x) for x in (s1_out_dal | s1_out_sea)}
    espn_out_norm: set[str] = set(espn_info.get("inactive_names_norm") or set())

    # Team conserved budgets calibrated from Sinkhorn 10k (DAL 23.52 / SEA 28.03),
    # Pinnacle sharp game/team lines (SEA -6, O/U 51.5, TT SEA 29.5 / DAL 22.5),
    # and WeatherNext/KBFI outdoor physics (50F, Light rain, wind 13.8 mph / 21 mph gust,
    # totalsDelta=-0.419 pts, passEpaDelta=-0.0101, fg45Delta=-0.0238).
    team_targets = {
        "DAL": {
            "implied_pts": 23.5,
            "pass_yds": 244.1,
            "completions": 23.40,
            "pass_tds": 1.66,
            "ints": 0.81,
            "rush_yds": 110.0,
            "rush_tds": 0.82,
            "fg_made": 1.70,
            "xp_made": 2.45,
            "kicking_pts": 8.40,
            "dst_pts": 4.40,
        },
        "SEA": {
            "implied_pts": 28.0,
            "pass_yds": 237.5,
            "completions": 22.40,
            "pass_tds": 1.85,
            "ints": 0.72,
            "rush_yds": 145.0,
            "rush_tds": 1.13,
            "fg_made": 1.88,
            "xp_made": 3.05,
            "kicking_pts": 9.40,
            "dst_pts": 8.20,
        },
    }

    # Exact conserved player stat allocation anchored to Pinnacle sharp lines + injury redistribution
    # (Cooper Kupp IR, Jadarian Price Out, George Holani IR, Elijah Arroyo IR on SEA;
    #  Jake Ferguson Out, KaVontae Turpin Out, Jonathan Mingo Out on DAL).
    dal_alloc: dict[str, dict[str, float]] = {
        "CeeDee Lamb": {"rec_yds": 92.5, "rec": 7.70, "rec_td": 0.53, "rush_yds": 1.5, "rush_td": 0.00},
        "George Pickens": {"rec_yds": 71.5, "rec": 5.50, "rec_td": 0.39, "rush_yds": 0.0, "rush_td": 0.00},
        "Ryan Flournoy": {"rec_yds": 33.5, "rec": 3.15, "rec_td": 0.23, "rush_yds": 1.5, "rush_td": 0.00},
        "Brevyn Spann-Ford": {"rec_yds": 21.0, "rec": 2.45, "rec_td": 0.17, "rush_yds": 0.0, "rush_td": 0.00},
        "Javonte Williams": {"rec_yds": 14.5, "rec": 2.60, "rec_td": 0.11, "rush_yds": 58.0, "rush_td": 0.55},
        "Kendre Miller": {"rec_yds": 5.0, "rec": 0.85, "rec_td": 0.05, "rush_yds": 26.5, "rush_td": 0.10},
        "Luke Schoonmaker": {"rec_yds": 2.5, "rec": 0.30, "rec_td": 0.05, "rush_yds": 0.0, "rush_td": 0.00},
        "James Mitchell": {"rec_yds": 1.5, "rec": 0.20, "rec_td": 0.04, "rush_yds": 0.0, "rush_td": 0.00},
        "Jashaun Corbin": {"rec_yds": 0.8, "rec": 0.12, "rec_td": 0.02, "rush_yds": 9.5, "rush_td": 0.04},
        "Hunter Luepke": {"rec_yds": 0.7, "rec": 0.10, "rec_td": 0.03, "rush_yds": 2.5, "rush_td": 0.02},
        "Camden Brown": {"rec_yds": 0.3, "rec": 0.04, "rec_td": 0.02, "rush_yds": 0.0, "rush_td": 0.00},
        "Marquez Valdes-Scantling": {"rec_yds": 0.3, "rec": 0.04, "rec_td": 0.02, "rush_yds": 0.0, "rush_td": 0.00},
        "Dak Prescott": {
            "pass_yds": 244.1,
            "pass_tds": 1.66,
            "ints": 0.81,
            "rush_yds": 10.5,
            "rush_td": 0.11,
            "rec_yds": 0.0,
            "rec": 0.0,
            "rec_td": 0.0,
        },
    }
    sea_alloc: dict[str, dict[str, float]] = {
        "Jaxon Smith-Njigba": {"rec_yds": 122.0, "rec": 8.20, "rec_td": 0.66, "rush_yds": 3.5, "rush_td": 0.02},
        "AJ Barner": {"rec_yds": 32.5, "rec": 3.30, "rec_td": 0.33, "rush_yds": 1.5, "rush_td": 0.03},
        "Rashid Shaheed": {"rec_yds": 27.5, "rec": 2.30, "rec_td": 0.25, "rush_yds": 5.5, "rush_td": 0.02},
        "Zach Charbonnet": {"rec_yds": 15.5, "rec": 2.20, "rec_td": 0.12, "rush_yds": 77.5, "rush_td": 0.68},
        "Tory Horton": {"rec_yds": 16.5, "rec": 1.50, "rec_td": 0.14, "rush_yds": 0.0, "rush_td": 0.00},
        "Emanuel Wilson": {"rec_yds": 4.5, "rec": 0.70, "rec_td": 0.04, "rush_yds": 41.5, "rush_td": 0.25},
        "Eric Saubert": {"rec_yds": 8.0, "rec": 1.00, "rec_td": 0.11, "rush_yds": 0.0, "rush_td": 0.00},
        "Brady Russell": {"rec_yds": 4.0, "rec": 0.55, "rec_td": 0.06, "rush_yds": 1.5, "rush_td": 0.02},
        "Nick Kallerup": {"rec_yds": 3.0, "rec": 0.45, "rec_td": 0.06, "rush_yds": 0.0, "rush_td": 0.00},
        "Velus Jones Jr.": {"rec_yds": 2.0, "rec": 0.35, "rec_td": 0.04, "rush_yds": 4.0, "rush_td": 0.02},
        "Irvin Charles": {"rec_yds": 1.0, "rec": 0.15, "rec_td": 0.02, "rush_yds": 0.0, "rush_td": 0.00},
        "Ricky White III": {"rec_yds": 1.0, "rec": 0.15, "rec_td": 0.02, "rush_yds": 0.0, "rush_td": 0.00},
        "Sam Darnold": {
            "pass_yds": 237.5,
            "pass_tds": 1.85,
            "ints": 0.72,
            "rush_yds": 10.0,
            "rush_td": 0.09,
            "rec_yds": 0.0,
            "rec": 0.0,
            "rec_td": 0.0,
        },
    }

    # Normalize exact team sums to match team_targets
    for tm, alloc in (("DAL", dal_alloc), ("SEA", sea_alloc)):
        tgt = team_targets[tm]
        rec_sum = sum(v["rec_yds"] for v in alloc.values())
        assert abs(rec_sum - tgt["pass_yds"]) < 1e-6, f"{tm} rec_yds {rec_sum} != {tgt['pass_yds']}"
        rtd_sum = sum(v["rec_td"] for v in alloc.values())
        assert abs(rtd_sum - tgt["pass_tds"]) < 1e-6, f"{tm} rec_td {rtd_sum} != {tgt['pass_tds']}"
        rush_sum = sum(v["rush_yds"] for v in alloc.values())
        assert abs(rush_sum - tgt["rush_yds"]) < 1e-6, f"{tm} rush_yds {rush_sum} != {tgt['rush_yds']}"
        rushtd_sum = sum(v["rush_td"] for v in alloc.values())
        assert abs(rushtd_sum - tgt["rush_tds"]) < 1e-6, f"{tm} rush_td {rushtd_sum} != {tgt['rush_tds']}"

    dg_players = [
        p
        for p in (pool_doc.get("players") or [])
        if DRAFT_GROUP_ID in (p.get("slateIds") or [])
        or str(DRAFT_GROUP_ID) in (p.get("draftableByDg") or {})
    ]
    if len(dg_players) != 55:
        raise RuntimeError(f"Expected 55 players in DraftGroup {DRAFT_GROUP_ID}, found {len(dg_players)}")

    out_players: list[dict[str, Any]] = []
    enriched_players: list[dict[str, Any]] = []

    for p in dg_players:
        name = str(p.get("name") or "").strip()
        pn = norm_name(name)
        raw_team = str(p.get("team") or "").upper()
        # Nick Mullens is tagged JAX in stale pool JSON but listed on SEA inactive report for ESPN 401873108
        team = "SEA" if pn == "nick mullens" else raw_team
        pos = str(p.get("pos") or "FLEX").upper()
        pool_status = str(p.get("status") or "S").upper()
        dg = (p.get("draftableByDg") or {}).get(str(DRAFT_GROUP_ID), {})
        flex_sal = int(dg.get("salary") or p.get("showdownSalary") or 0)
        cpt_sal = int(dg.get("cptSalary") or p.get("cptSalary") or round(1.5 * flex_sal))
        flex_id = int(dg.get("draftableId") or 0)
        cpt_id = int(dg.get("cptDraftableId") or 0)
        if flex_id <= 0 or cpt_id <= 0 or flex_sal <= 0:
            raise RuntimeError(f"Missing Showdown draftable ID or salary for {name}")
        if cpt_sal != int(round(1.5 * flex_sal)):
            raise RuntimeError(f"CPT salary mismatch for {name}: {cpt_sal} != 1.5*{flex_sal}")

        out_reasons: list[str] = []
        if pool_status in OUT_STATUSES:
            out_reasons.append(f"DK_POOL_STATUS_{pool_status}")
        if pn in espn_out_norm:
            out_reasons.append("ESPN_401873108_INACTIVE_OUT")
        if pn in s1_out_norm:
            out_reasons.append("STAGE1_JEV_OUT_IR")
        if pn in VERIFIED_INACTIVE_FLOOR_NAMES:
            out_reasons.append("VERIFIED_INACTIVE_FLOOR")
        is_out = len(out_reasons) > 0

        conserved_stats: dict[str, float] = {}
        bonus = 0.0
        if is_out:
            proj = 0.0
            effective_status = "IR" if pool_status == "IR" else "O"
            out_players.append(
                {
                    "name": name,
                    "team": team,
                    "pos": pos,
                    "flexSalary": flex_sal,
                    "cptSalary": cpt_sal,
                    "classicSalary": int(p.get("salary") or flex_sal),
                    "reasons": out_reasons,
                }
            )
        elif pn in EMERGENCY_ZERO_SNAP_QBS or pn in PS_RESERVE_MINIMAL_NAMES:
            effective_status = pool_status
            proj = 0.0
        elif pos == "K":
            effective_status = pool_status
            t_cfg = team_targets[team]
            proj = round(float(t_cfg["kicking_pts"]), 2)
            conserved_stats = {
                "fg_made": t_cfg["fg_made"],
                "xp_made": t_cfg["xp_made"],
            }
        elif pos == "DST":
            effective_status = pool_status
            t_cfg = team_targets[team]
            proj = round(float(t_cfg["dst_pts"]), 2)
            conserved_stats = {"dst_pts": proj}
        else:
            effective_status = pool_status
            alloc_map = dal_alloc if team == "DAL" else sea_alloc
            st = alloc_map.get(name)
            if st:
                b_pass = bonus_300(st.get("pass_yds", 0.0))
                b_rush = bonus_100(st.get("rush_yds", 0.0))
                b_rec = bonus_100(st.get("rec_yds", 0.0))
                bonus = round(b_pass + b_rush + b_rec, 2)
                raw_pts = (
                    st.get("pass_yds", 0.0) * 0.04
                    + st.get("pass_tds", 0.0) * 4.0
                    - st.get("ints", 0.0) * 1.0
                    + st.get("rush_yds", 0.0) * 0.10
                    + st.get("rec_yds", 0.0) * 0.10
                    + st.get("rec", 0.0) * 1.0
                    + (st.get("rush_td", 0.0) + st.get("rec_td", 0.0)) * 6.0
                    + bonus
                )
                proj = round(max(0.0, raw_pts), 2)
                conserved_stats = {k: round(float(v), 3) for k, v in st.items()}
                conserved_stats["bonus_pts"] = bonus
            else:
                proj = 0.0

        cv = POS_CV.get(pos, 0.42)
        sd = proj * cv
        floor_pts = round(max(0.0, proj - 0.68 * sd), 2) if proj > 0 else 0.0
        median_pts = round(max(0.0, proj * 0.96), 2) if proj > 0 else 0.0
        p85_pts = round(proj + 1.04 * sd, 2) if proj > 0 else 0.0
        p90_pts = round(proj + 1.28 * sd, 2) if proj > 0 else 0.0
        p95_pts = round(proj + 1.64 * sd, 2) if proj > 0 else 0.0
        ceil_pts = round(proj + 1.95 * sd, 2) if proj > 0 else 0.0

        nv_st = nflverse_stats.get((pn, team))
        nv_sn = nflverse_snaps.get((pn, team))
        pin_snap = {
            k[1]: {"line": v.get("line"), "overOdds": v.get("over_odds"), "underOdds": v.get("under_odds")}
            for k, v in pin_props_by_key.items()
            if k[0] == pn
        }

        enriched_players.append(
            {
                "id": p.get("id"),
                "playerId": int(p.get("playerId") or 0),
                "playerDkId": int(p.get("playerDkId") or 0),
                "name": name,
                "nameNorm": pn,
                "team": team,
                "rawPoolTeam": raw_team,
                "pos": pos,
                "depthRole": p.get("depthRole"),
                "status": effective_status,
                "poolStatus": pool_status,
                "isOutOrInactive": is_out,
                "outReasons": out_reasons,
                "flexSalary": flex_sal,
                "cptSalary": cpt_sal,
                "draftableId": flex_id,
                "cptDraftableId": cpt_id,
                "projPoints": proj,
                "cptProjPoints": round(1.5 * proj, 2),
                "poolProjBefore": round(float(p.get("proj") or 0.0), 2),
                "floor": floor_pts,
                "median": median_pts,
                "p85": p85_pts,
                "p90": p90_pts,
                "p95": p95_pts,
                "ceiling": ceil_pts,
                "projOwn": float(p.get("projOwn") or 0.05),
                "conservedStats": conserved_stats,
                "nflverse2026": {**(nv_st or {}), **(nv_sn or {})},
                "pinnacleSharpProps": pin_snap,
            }
        )

    enriched_players.sort(key=lambda x: (1 if x["isOutOrInactive"] else 0, -x["projPoints"], -x["flexSalary"], x["name"]))
    conservation_summary = {
        "dal_implied_pts": team_targets["DAL"]["implied_pts"],
        "sea_implied_pts": team_targets["SEA"]["implied_pts"],
        "game_total_ou": 51.5,
        "spread_home": -6.0,
        "dal_conserved": {
            "pass_yds": round(team_targets["DAL"]["pass_yds"], 2),
            "sum_rec_yds": round(sum(v["rec_yds"] for v in dal_alloc.values()), 2),
            "rush_yds": round(team_targets["DAL"]["rush_yds"], 2),
            "sum_rush_yds": round(sum(v["rush_yds"] for v in dal_alloc.values()), 2),
            "pass_tds": round(team_targets["DAL"]["pass_tds"], 2),
            "sum_rec_tds": round(sum(v["rec_td"] for v in dal_alloc.values()), 2),
            "rush_tds": round(team_targets["DAL"]["rush_tds"], 2),
            "sum_rush_tds": round(sum(v["rush_td"] for v in dal_alloc.values()), 2),
        },
        "sea_conserved": {
            "pass_yds": round(team_targets["SEA"]["pass_yds"], 2),
            "sum_rec_yds": round(sum(v["rec_yds"] for v in sea_alloc.values()), 2),
            "rush_yds": round(team_targets["SEA"]["rush_yds"], 2),
            "sum_rush_yds": round(sum(v["rush_yds"] for v in sea_alloc.values()), 2),
            "pass_tds": round(team_targets["SEA"]["pass_tds"], 2),
            "sum_rec_tds": round(sum(v["rec_td"] for v in sea_alloc.values()), 2),
            "rush_tds": round(team_targets["SEA"]["rush_tds"], 2),
            "sum_rush_tds": round(sum(v["rush_td"] for v in sea_alloc.values()), 2),
        },
        "weather_context": weather_row or {},
    }
    return enriched_players, {
        "out_players": out_players,
        "conservation": conservation_summary,
    }


def solve_archetype_showdown(
    players: Sequence[Mapping[str, Any]],
    *,
    lineup_id: str,
    label: str,
    archetype: str,
    mode: str,
    pin_cpt: str | None = None,
    must_flex: Sequence[str] = (),
    ban_names: Sequence[str] = (),
    min_salary: int = 48000,
    min_flex_proj: float = 3.5,
    min_cpt_proj: float = 12.0,
    max_rb_per_team: int = 2,
    max_dst: int = 1,
    min_qbs: int = 0,
    prior_vectors: Sequence[np.ndarray] = (),
    min_uniques: int = 2,
    obj_boost: Mapping[str, float] | None = None,
) -> tuple[dict[str, Any], np.ndarray]:
    n = len(players)
    idx_by_name = {str(p["name"]): i for i, p in enumerate(players)}

    u = np.zeros(n, dtype=np.float64)
    for i, p in enumerate(players):
        proj = float(p["projPoints"])
        fl = float(p["floor"])
        p90 = float(p["p90"])
        own = float(p["projOwn"])
        if mode == "cash":
            u[i] = 0.70 * proj + 0.30 * fl
        else:
            u[i] = 0.55 * proj + 0.45 * p90 - 1.5 * own
        if obj_boost and p["name"] in obj_boost:
            u[i] += float(obj_boost[p["name"]])

    c = -np.concatenate([1.5 * u, u])
    lb = np.zeros(2 * n, dtype=np.float64)
    ub = np.ones(2 * n, dtype=np.float64)
    ban_set = set(ban_names)

    for i, p in enumerate(players):
        if p["isOutOrInactive"] or float(p["projPoints"]) <= 0.0 or p["name"] in ban_set:
            ub[i] = 0.0
            ub[n + i] = 0.0
            continue
        if float(p["projPoints"]) < min_flex_proj:
            ub[i] = 0.0
            ub[n + i] = 0.0
            continue
        if float(p["projPoints"]) < min_cpt_proj:
            ub[i] = 0.0
        if mode == "cash" and p["pos"] in ("K", "DST"):
            ub[i] = 0.0

    if pin_cpt:
        if pin_cpt not in idx_by_name:
            raise RuntimeError(f"Pinned CPT not found in pool: {pin_cpt}")
        ci_pin = idx_by_name[pin_cpt]
        lb[ci_pin] = 1.0
        ub[ci_pin] = 1.0

    for mf in must_flex:
        if mf not in idx_by_name:
            raise RuntimeError(f"Pinned FLEX not found in pool: {mf}")
        mi = idx_by_name[mf]
        lb[n + mi] = 1.0
        ub[n + mi] = 1.0

    rows: list[np.ndarray] = []
    lhs: list[float] = []
    rhs: list[float] = []

    r_cpt = np.zeros(2 * n, dtype=np.float64)
    r_cpt[:n] = 1.0
    rows.append(r_cpt)
    lhs.append(1.0)
    rhs.append(1.0)

    r_flx = np.zeros(2 * n, dtype=np.float64)
    r_flx[n:] = 1.0
    rows.append(r_flx)
    lhs.append(5.0)
    rhs.append(5.0)

    for i in range(n):
        r_me = np.zeros(2 * n, dtype=np.float64)
        r_me[i] = 1.0
        r_me[n + i] = 1.0
        rows.append(r_me)
        lhs.append(0.0)
        rhs.append(1.0)

    r_sal = np.zeros(2 * n, dtype=np.float64)
    for i, p in enumerate(players):
        r_sal[i] = float(p["cptSalary"])
        r_sal[n + i] = float(p["flexSalary"])
    rows.append(r_sal)
    lhs.append(float(min_salary))
    rhs.append(50000.0)

    for tm in ("DAL", "SEA"):
        r_tm = np.zeros(2 * n, dtype=np.float64)
        r_rb = np.zeros(2 * n, dtype=np.float64)
        for i, p in enumerate(players):
            if p["team"] == tm:
                r_tm[i] = 1.0
                r_tm[n + i] = 1.0
                if p["pos"] == "RB":
                    r_rb[i] = 1.0
                    r_rb[n + i] = 1.0
        rows.append(r_tm)
        lhs.append(1.0)
        rhs.append(5.0)
        rows.append(r_rb)
        lhs.append(0.0)
        rhs.append(float(max_rb_per_team))

    r_dst = np.zeros(2 * n, dtype=np.float64)
    r_qb = np.zeros(2 * n, dtype=np.float64)
    for i, p in enumerate(players):
        if p["pos"] == "DST":
            r_dst[i] = 1.0
            r_dst[n + i] = 1.0
        if p["pos"] == "QB":
            r_qb[i] = 1.0
            r_qb[n + i] = 1.0
    rows.append(r_dst)
    lhs.append(0.0)
    rhs.append(float(max_dst))
    rows.append(r_qb)
    lhs.append(float(min_qbs))
    rhs.append(2.0)

    for pv in prior_vectors:
        r_cut = np.concatenate([pv, pv]).astype(np.float64)
        rows.append(r_cut)
        lhs.append(0.0)
        rhs.append(float(6 - min_uniques))

    res = milp(
        c=c,
        integrality=np.ones(2 * n, dtype=np.float64),
        bounds=Bounds(lb, ub),
        constraints=LinearConstraint(np.vstack(rows), lhs, rhs),
    )
    if not res.success or res.x is None:
        raise RuntimeError(f"Showdown MILP infeasible for {label}: {res.message}")

    sol = np.round(res.x).astype(int)
    cpt_idxs = [i for i in range(n) if sol[i] == 1]
    flex_idxs = sorted([i for i in range(n) if sol[n + i] == 1], key=lambda k: (-int(players[k]["flexSalary"]), players[k]["name"]))
    assert len(cpt_idxs) == 1 and len(flex_idxs) == 5

    ci = cpt_idxs[0]
    cp = players[ci]
    cpt_obj = {
        "slot": "CPT",
        "name": cp["name"],
        "team": cp["team"],
        "pos": cp["pos"],
        "salary": int(cp["cptSalary"]),
        "baseFlexSalary": int(cp["flexSalary"]),
        "draftableId": int(cp["cptDraftableId"]),
        "projPoints": round(1.5 * float(cp["projPoints"]), 2),
        "floor": round(1.5 * float(cp["floor"]), 2),
        "p90": round(1.5 * float(cp["p90"]), 2),
        "dkCsvToken": f"{cp['name']} ({cp['cptDraftableId']})",
    }
    flex_objs = []
    for fi in flex_idxs:
        fp = players[fi]
        flex_objs.append(
            {
                "slot": "FLEX",
                "name": fp["name"],
                "team": fp["team"],
                "pos": fp["pos"],
                "salary": int(fp["flexSalary"]),
                "draftableId": int(fp["draftableId"]),
                "projPoints": round(float(fp["projPoints"]), 2),
                "floor": round(float(fp["floor"]), 2),
                "p90": round(float(fp["p90"]), 2),
                "dkCsvToken": f"{fp['name']} ({fp['draftableId']})",
            }
        )

    roster = [cpt_obj] + flex_objs
    total_salary = sum(int(x["salary"]) for x in roster)
    total_proj = round(sum(float(x["projPoints"]) for x in roster), 2)
    total_floor = round(sum(float(x["floor"]) for x in roster), 2)
    total_p90 = round(sum(float(x["p90"]) for x in roster), 2)

    dal_cnt = sum(1 for x in roster if x["team"] == "DAL")
    sea_cnt = sum(1 for x in roster if x["team"] == "SEA")
    unique_names = {x["name"] for x in roster}
    out_hits = [
        x["name"]
        for x in ([cp] + [players[k] for k in flex_idxs])
        if x["isOutOrInactive"]
    ]

    assert total_salary <= 50000, f"{label} salary {total_salary} > 50000"
    assert len(unique_names) == 6, f"{label} duplicate player in roster"
    assert dal_cnt >= 1 and sea_cnt >= 1, f"{label} missing team representation DAL={dal_cnt} SEA={sea_cnt}"
    assert not out_hits, f"{label} contains Out/IR players: {out_hits}"

    vec = np.zeros(n, dtype=int)
    vec[ci] = 1
    for fi in flex_idxs:
        vec[fi] = 1

    return {
        "lineup_id": lineup_id,
        "label": label,
        "archetype": archetype,
        "mode": mode,
        "cpt": cpt_obj,
        "flex": flex_objs,
        "total_salary": total_salary,
        "salary_remaining": 50000 - total_salary,
        "projected_dk_points": total_proj,
        "projected_floor": total_floor,
        "projected_p90": total_p90,
        "team_split": {"DAL": dal_cnt, "SEA": sea_cnt},
        "dk_csv_row": [x["dkCsvToken"] for x in roster],
        "invariants_verified": {
            "salary_le_50000": True,
            "zero_out_ir_players": True,
            "both_teams_represented": True,
            "six_unique_players": True,
            "cpt_1_5x_salary_and_pts": True,
        },
    }, vec


def evaluate_pickem_discrepancies(
    now: datetime,
    pp_cache_fallback: Path | None = None,
) -> dict[str, Any]:
    feed_telemetry: dict[str, Any] = {}

    # 1. Fetch PrizePicks: prefer single_stat multi-sport fetch (avoids 429), fallback to league_id=9
    pp_doc, pp_tel = fetch_json_safe(PP_MULTI_URL, timeout=15.0, retries=1, sleep_sec=3.0)
    if not pp_tel["ok"]:
        pp_nfl_doc, pp_nfl_tel = fetch_json_safe(PP_NFL_URL, timeout=15.0, retries=1, sleep_sec=3.0)
        if pp_nfl_tel["ok"] and isinstance(pp_nfl_doc, dict):
            pp_doc = pp_nfl_doc
            pp_tel = pp_nfl_tel
        else:
            pp_tel["nfl_fallback_attempt"] = pp_nfl_tel
            if pp_cache_fallback is not None and pp_cache_fallback.is_file():
                age_sec = time.time() - pp_cache_fallback.stat().st_mtime
                if age_sec <= 900.0:
                    pp_doc = json.loads(pp_cache_fallback.read_text(encoding="utf-8"))
                    pp_tel["fallback_used"] = True
                    pp_tel["fallback_source"] = f"fresh_local_cache ({int(age_sec)}s old)"
    feed_telemetry["prizepicks"] = pp_tel

    # 2. Fetch Underdog v2 NFL & NBA (plus telemetry probe on bare endpoint only if needed)
    ud_nfl_doc, ud_nfl_tel = fetch_json_safe(UD_NFL_URL, timeout=15.0, retries=1)
    ud_nba_doc, ud_nba_tel = fetch_json_safe(UD_NBA_URL, timeout=15.0, retries=1)
    feed_telemetry["underdog_nfl"] = ud_nfl_tel
    feed_telemetry["underdog_nba"] = ud_nba_tel

    # 3. Fetch Pinnacle Arcadia League 889 (NFL + parent 1640935540 related) & League 487 (NBA + upcoming related)
    pin_nfl_mu, pin_nfl_mu_tel = fetch_json_safe(PIN_NFL_MU_URL, timeout=15.0)
    pin_nfl_mk, pin_nfl_mk_tel = fetch_json_safe(PIN_NFL_MK_URL, timeout=15.0)
    pin_nfl_rel, pin_nfl_rel_tel = fetch_json_safe(PIN_NFL_REL_URL, timeout=15.0)
    feed_telemetry["pinnacle_nfl_matchups"] = pin_nfl_mu_tel
    feed_telemetry["pinnacle_nfl_markets"] = pin_nfl_mk_tel
    feed_telemetry["pinnacle_nfl_parent_1640935540_related"] = pin_nfl_rel_tel

    pin_nba_mu, pin_nba_mu_tel = fetch_json_safe(PIN_NBA_MU_URL, timeout=15.0)
    pin_nba_mk, pin_nba_mk_tel = fetch_json_safe(PIN_NBA_MK_URL, timeout=15.0)
    feed_telemetry["pinnacle_nba_matchups"] = pin_nba_mu_tel
    feed_telemetry["pinnacle_nba_markets"] = pin_nba_mk_tel

    # 4. Fetch live https://www.galaxysportsedge.com/api/ev (handle 403/429 cleanly)
    gse_ev_doc, gse_ev_tel = fetch_json_safe(GSE_EV_URL, timeout=15.0)
    feed_telemetry["galaxysportsedge_api_ev"] = gse_ev_tel

    now_iso = now.isoformat()
    now_z = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Parse Pinnacle NFL & NBA including related markets
    pin_nfl_all_mk = list(pin_nfl_mk) if isinstance(pin_nfl_mk, list) else []
    if isinstance(pin_nfl_rel, list):
        seen_k = {(m.get("matchupId"), m.get("key"), m.get("period"), bool(m.get("isAlternate"))) for m in pin_nfl_all_mk if isinstance(m, dict)}
        for rm in pin_nfl_rel:
            if isinstance(rm, dict):
                dk = (rm.get("matchupId"), rm.get("key"), rm.get("period"), bool(rm.get("isAlternate")))
                if dk not in seen_k:
                    seen_k.add(dk)
                    pin_nfl_all_mk.append(rm)
    pin_nfl_props = (
        sc.parse_pinnacle_arcadia_specials(pin_nfl_mu, pin_nfl_all_mk, upcoming_only=True, now_utc=now)
        if isinstance(pin_nfl_mu, list)
        else []
    )

    pin_nba_all_mk = list(pin_nba_mk) if isinstance(pin_nba_mk, list) else []
    pin_nba_rel_parents = []
    if isinstance(pin_nba_mu, list):
        mu_by_id = {m.get("id"): m for m in pin_nba_mu if isinstance(m, dict)}
        seen_nba_k = {(m.get("matchupId"), m.get("key"), m.get("period"), bool(m.get("isAlternate"))) for m in pin_nba_all_mk if isinstance(m, dict)}
        parent_ids = sorted({
            m.get("parentId")
            for m in pin_nba_mu
            if isinstance(m, dict)
            and (m.get("special") or {}).get("category") == "Player Props"
            and isinstance(m.get("parentId"), int)
            and str((mu_by_id.get(m.get("parentId"), {}) or {}).get("startTime") or "") > now_z
        })
        for pid in parent_ids[:10]:
            rel_d, rel_t = fetch_json_safe(
                f"https://guest.api.arcadia.pinnacle.com/0.1/matchups/{pid}/markets/related/straight",
                timeout=12.0,
            )
            pin_nba_rel_parents.append({"parentId": pid, "status_code": rel_t["status_code"], "ok": rel_t["ok"]})
            if isinstance(rel_d, list):
                for rm in rel_d:
                    if isinstance(rm, dict):
                        dk = (rm.get("matchupId"), rm.get("key"), rm.get("period"), bool(rm.get("isAlternate")))
                        if dk not in seen_nba_k:
                            seen_nba_k.add(dk)
                            pin_nba_all_mk.append(rm)
    feed_telemetry["pinnacle_nba_related_parents"] = pin_nba_rel_parents

    pin_nba_props = (
        sc.parse_pinnacle_arcadia_specials(pin_nba_mu, pin_nba_all_mk, upcoming_only=True, now_utc=now)
        if isinstance(pin_nba_mu, list)
        else []
    )

    # Build pinnacle lookup keyed by (SPORT, player_norm, stat_key) for gse_ev_pickem_scanner
    pin_lookup: dict[tuple[str, str, str], dict[str, Any]] = {}
    pin_nfl_by_key: dict[tuple[str, str], Mapping[str, Any]] = {}
    for sp, plist in (("NFL", pin_nfl_props), ("NBA", pin_nba_props)):
        for p in plist:
            sk = "ints" if p["stat"] == "interceptions" else p["stat"]
            if sp == "NFL":
                pin_nfl_by_key[(p["player_norm"], sk)] = p
            if sk == "anytime_td":
                continue
            pin_lookup[(sp, p["player_norm"], sk)] = {
                "sport": sp,
                "player_name": p["player"],
                "stat_display": p["stat_raw"],
                "line": p["line"],
                "fair_over_prob": p["p_fair_over"],
                "fair_under_prob": p["p_fair_under"],
                "over_american": p["over_odds"],
                "under_american": p["under_odds"],
                "matchup_id": PINNACLE_MNF_PARENT_ID if sp == "NFL" else None,
                "start_time": p["start_time"],
                "updated_at": now_iso,
            }

    # Parse PrizePicks standard rows + count standard/goblin/demon on DAL @ SEA
    pp_rows: list[dict[str, Any]] = []
    pp_dal_sea_odds_type_counts = {"standard": 0, "goblin": 0, "demon": 0, "other": 0}
    pp_dal_sea_goblin_demon_samples: list[dict[str, Any]] = []
    if isinstance(pp_doc, dict):
        if any(
            str((((it.get("relationships") or {}).get("league") or {}).get("data") or {}).get("id") or "") == "7"
            for it in (pp_doc.get("data") or [])
        ):
            pp_rows = gse.parse_multi_prizepicks_payload(pp_doc, {"NFL", "NBA"}, fetched_at_iso=now_iso)
        else:
            pp_rows = gse.parse_prizepicks_payload(pp_doc, "NFL", fetched_at_iso=now_iso)

        pp_players = {
            inc["id"]: inc.get("attributes", {})
            for inc in (pp_doc.get("included") or [])
            if isinstance(inc, dict) and inc.get("type") == "new_player"
        }
        for item in pp_doc.get("data") or []:
            if not isinstance(item, dict):
                continue
            lid = str((((item.get("relationships") or {}).get("league") or {}).get("data") or {}).get("id") or "")
            if lid not in ("9", ""):
                continue
            attrs = item.get("attributes") or {}
            pid = ((item.get("relationships") or {}).get("new_player") or {}).get("data", {}).get("id")
            pinfo = pp_players.get(pid, {})
            tm = str(pinfo.get("team") or "").upper()
            desc = str(attrs.get("description") or "")
            if tm in ("DAL", "SEA") or "DAL" in desc or "SEA" in desc:
                ot = str(attrs.get("odds_type") or "standard").lower()
                if ot in pp_dal_sea_odds_type_counts:
                    pp_dal_sea_odds_type_counts[ot] += 1
                else:
                    pp_dal_sea_odds_type_counts["other"] += 1
                pname = str(pinfo.get("display_name") or pinfo.get("name") or "")
                stat_t = str(attrs.get("stat_type") or "")
                if ot in ("goblin", "demon") and stat_t in ("Rush Yards", "Receiving Yards", "Pass Yards", "Pass TDs", "Receptions"):
                    pp_dal_sea_goblin_demon_samples.append(
                        {
                            "team": tm,
                            "player": pname,
                            "stat": stat_t,
                            "line": attrs.get("line_score"),
                            "odds_type": ot,
                            "adjusted_odds": bool(attrs.get("adjusted_odds", True)),
                            "note": "Payout dynamically reduced below 1.0x standard flex multiplier at checkout",
                        }
                    )

    ud_nfl_rows = gse.parse_underdog_payload(ud_nfl_doc, "NFL", fetched_at_iso=now_iso) if isinstance(ud_nfl_doc, dict) else []
    ud_nba_rows = gse.parse_underdog_payload(ud_nba_doc, "NBA", fetched_at_iso=now_iso) if isinstance(ud_nba_doc, dict) else []

    excluded_nfl = gse.load_stage0_excluded_players() | VERIFIED_INACTIVE_FLOOR_NAMES
    board = gse.build_ev_opportunities(
        pp_rows,
        ud_nfl_rows + ud_nba_rows,
        pinnacle_lookup=pin_lookup,
        now=now,
        sharp_only=True,
        min_ev_5flex_pct=3.0,
        excluded_players=excluded_nfl,
    )

    mnf_plus_ev = [e for e in board["edges"] if e["sport"] == "NFL" and e["team"] in ("DAL", "SEA")]
    nba_plus_ev = [e for e in board["edges"] if e["sport"] == "NBA"]

    # Also capture Underdog & PP DAL/SEA near-misses vs Pinnacle (so full transparency is documented)
    v59 = gse._load_v59_pickem_kernels()
    near_misses: list[dict[str, Any]] = []
    for soft_src, soft_list in (("PrizePicks", [r for r in pp_rows if r["sport"] == "NFL" and r["team"] in ("DAL", "SEA")]), ("Underdog", [r for r in ud_nfl_rows if r["team"] in ("DAL", "SEA") or "DAL" in r.get("matchup", "") or "SEA" in r.get("matchup", "")])):
        for r in soft_list:
            if r["player_key"] in excluded_nfl:
                continue
            sharp = pin_lookup.get(("NFL", r["player_key"], r["stat_key"]))
            if not sharp:
                continue
            soft_l = float(r["line"])
            sharp_l = float(sharp["line"])
            for d in ("OVER", "UNDER"):
                mult = float(r.get("higher_decimal_mult" if d == "OVER" else "lower_decimal_mult") or 1.0) if soft_src == "Underdog" else 1.0
                sharp_p = float(sharp["fair_over_prob"] if d == "OVER" else sharp["fair_under_prob"])
                sc_est = v59.compute_scale_aware_prop_prob_and_push(r["stat_key"], soft_l, sharp_l, d, float(sharp["fair_over_prob"]), sport="NFL")
                gap = abs(sharp_l - soft_l)
                fav = (d == "OVER" and soft_l < sharp_l) or (d == "UNDER" and soft_l > sharp_l)
                fp = min(0.68, sharp_p) if gap < 1e-6 else (min(0.68, max(sharp_p, float(sc_est["p_win_given_action"]))) if fav else min(0.68, float(sc_est["p_win_given_action"])))
                ppush = float(sc_est["p_push_integer"]) if (gap > 1e-6 or abs(soft_l - round(soft_l)) < 1e-6) else 0.0
                p_reb = 0.01
                pw_dp = fp * max(0.0, 1.0 - ppush - p_reb)
                r5 = float(v59.compute_exact_pickem_multinomial_slip_ev([(pw_dp, ppush, p_reb)] * 5, "5_flex")["slip_roi_pct"])
                r6 = float(v59.compute_exact_pickem_multinomial_slip_ev([(pw_dp, ppush, p_reb)] * 6, "6_flex")["slip_roi_pct"])
                a5 = round(((1.0 + r5 / 100.0) * (mult ** 5) - 1.0) * 100.0, 2)
                a6 = round(((1.0 + r6 / 100.0) * (mult ** 6) - 1.0) * 100.0, 2)
                if -12.0 <= max(a5, a6) < 3.0:
                    near_misses.append(
                        {
                            "book": soft_src,
                            "player": r["player_name"],
                            "team": r["team"],
                            "stat": r["stat_key"],
                            "direction": d,
                            "soft_line": soft_l,
                            "pinnacle_line": sharp_l,
                            "pinnacle_odds": f"{sharp['over_american']}/{sharp['under_american']}",
                            "payout_multiplier": mult,
                            "fair_prob": round(fp, 4),
                            "p_push_integer": round(ppush, 4),
                            "ev_5flex_pct": a5,
                            "ev_6flex_pct": a6,
                        }
                    )
    near_misses.sort(key=lambda x: -max(x["ev_5flex_pct"], x["ev_6flex_pct"]))

    # Build optimal PrizePicks 5-Flex and 6-Flex slips pairing MNF +EV legs with tonight's NBA Dec 7 legs
    pp_mnf_legs = [e for e in mnf_plus_ev if e["book"] == "PrizePicks"]
    pp_nba_legs = [e for e in nba_plus_ev if e["book"] == "PrizePicks"]
    ud_nba_legs = [e for e in nba_plus_ev if e["book"] == "Underdog"]

    def _pick_unique_players(cands: Sequence[Mapping[str, Any]], max_n: int) -> list[dict[str, Any]]:
        out_l: list[dict[str, Any]] = []
        seen_p: set[str] = set()
        for c in cands:
            pk = norm_name(c["player_name"])
            if pk in seen_p:
                continue
            seen_p.add(pk)
            out_l.append(dict(c))
            if len(out_l) == max_n:
                break
        return out_l

    pp_mnf_unique = _pick_unique_players(pp_mnf_legs, 4)
    pp_nba_unique = _pick_unique_players(pp_nba_legs, 4)

    def _score_slip(slip_legs: Sequence[Mapping[str, Any]], slip_type: str) -> dict[str, Any]:
        dp_in = []
        for lg in slip_legs:
            fp = float(lg["fair_prob"])
            pp = float(lg.get("p_push_integer") or 0.0)
            pr = 0.01
            pw = fp * max(0.0, 1.0 - pp - pr)
            dp_in.append((pw, pp, pr))
        res = v59.compute_exact_pickem_multinomial_slip_ev(dp_in, slip_type)
        mult_prod = 1.0
        for lg in slip_legs:
            mult_prod *= float(lg.get("payout_multiplier") or 1.0)
        adj_roi = round(((1.0 + float(res["slip_roi_pct"]) / 100.0) * mult_prod - 1.0) * 100.0, 2)
        return {
            "slip_type": slip_type,
            "platform": slip_legs[0]["book"] if slip_legs else "PrizePicks",
            "legs_count": len(slip_legs),
            "exact_slip_roi_pct": adj_roi,
            "expected_payout_multiplier": round(float(res["expected_payout_multiplier"]) * mult_prod, 4),
            "profit_probability": round(float(res["profit_probability"]), 4),
            "legs": [
                {
                    "sport": lg["sport"],
                    "player": lg["player_name"],
                    "team": lg["team"],
                    "stat": lg["stat_display"],
                    "direction": lg["direction"],
                    "line": lg["soft_line"],
                    "payout_multiplier": lg.get("payout_multiplier", 1.0),
                    "pinnacle_line": lg["sharp_line"],
                    "pinnacle_odds": f"{lg.get('pinnacle_over_odds')}/{lg.get('pinnacle_under_odds')}",
                    "fair_prob": lg["fair_prob"],
                    "leg_ev_5flex_pct": lg["ev_5flex_pct"],
                    "leg_ev_6flex_pct": lg["ev_6flex_pct"],
                    "start_time": lg.get("start_time"),
                }
                for lg in slip_legs
            ],
        }

    recommended_slips: list[dict[str, Any]] = []
    seen_slip_sigs: set[tuple[str, tuple[tuple[str, str, str], ...]]] = set()

    def _add_unique_slip(slip_legs: Sequence[Mapping[str, Any]], slip_type: str) -> None:
        if len(slip_legs) < (5 if slip_type == "5_flex" else 6):
            return
        sig = (
            slip_type,
            tuple(sorted((str(lg["player_name"]), str(lg["stat_key"]), str(lg["direction"])) for lg in slip_legs)),
        )
        if sig in seen_slip_sigs:
            return
        seen_slip_sigs.add(sig)
        recommended_slips.append(_score_slip(slip_legs, slip_type))

    # Primary 5-Flex: top 3 unique MNF PP legs + top 2 NBA PP legs
    if len(pp_mnf_unique) >= 3 and len(pp_nba_unique) >= 2:
        _add_unique_slip(pp_mnf_unique[:3] + pp_nba_unique[:2], "5_flex")
    # Primary 6-Flex: top 3 unique MNF PP legs + top 3 NBA PP legs
    if len(pp_mnf_unique) >= 3 and len(pp_nba_unique) >= 3:
        _add_unique_slip(pp_mnf_unique[:3] + pp_nba_unique[:3], "6_flex")
    # Alternate 5-Flex: swap Dak Rush/Pass if distinct, else top 2 MNF + top 3 NBA PP legs
    dak_pass_leg = next((e for e in pp_mnf_legs if e["player_name"] == "Dak Prescott" and e["stat_key"] == "pass_yds"), None)
    other_mnf = [e for e in pp_mnf_unique if e["player_name"] != "Dak Prescott"]
    if dak_pass_leg and len(other_mnf) >= 2 and len(pp_nba_unique) >= 2:
        _add_unique_slip(other_mnf[:2] + [dak_pass_leg] + pp_nba_unique[:2], "5_flex")
    if len(pp_mnf_unique) >= 2 and len(pp_nba_unique) >= 3:
        _add_unique_slip(pp_mnf_unique[:2] + pp_nba_unique[:3], "5_flex")

    # Underdog NBA 5-Flex reference (since Underdog has 0 MNF +EV legs, note pure NBA Underdog +EV core)
    ud_nba_unique = _pick_unique_players(ud_nba_legs, 5)
    if len(ud_nba_unique) >= 5:
        _add_unique_slip(ud_nba_unique[:5], "5_flex")

    return {
        "feed_telemetry": feed_telemetry,
        "pinnacle_nfl_props_count": len(pin_nfl_props),
        "pinnacle_nba_props_count": len(pin_nba_props),
        "pp_dal_sea_odds_type_counts": pp_dal_sea_odds_type_counts,
        "pp_dal_sea_goblin_demon_samples": pp_dal_sea_goblin_demon_samples[:16],
        "mnf_plus_ev_legs": mnf_plus_ev,
        "mnf_near_misses": near_misses[:14],
        "nba_dec7_plus_ev_legs": nba_plus_ev,
        "recommended_slips": recommended_slips,
        "gse_api_ev_snapshot": gse_ev_doc if isinstance(gse_ev_doc, dict) else {"status": gse_ev_tel},
        "pin_nfl_by_key": pin_nfl_by_key,
    }


def write_outputs(
    *,
    generated_utc: str,
    espn_info: Mapping[str, Any],
    jev_game: Mapping[str, Any],
    enriched_players: Sequence[Mapping[str, Any]],
    proj_meta: Mapping[str, Any],
    lineups: Sequence[Mapping[str, Any]],
    pickem_data: Mapping[str, Any],
) -> None:
    proj_by_id = {str(p["playerId"]): p["projPoints"] for p in enriched_players}
    proj_by_name = {str(p["name"]): p["projPoints"] for p in enriched_players}

    json_payload = {
        "schema": "gse_mnf_dal_sea_showdown_and_pickem_v1",
        "generated_at_utc": generated_utc,
        "season": 2026,
        "week": 13,
        "draftGroupId": DRAFT_GROUP_ID,
        "espnEventId": ESPN_EVENT_ID,
        "pinnacleMatchupId": PINNACLE_MNF_PARENT_ID,
        "matchup": "DAL @ SEA",
        "kickoffUtc": "2026-12-08T01:15:00Z",
        "market_and_weather": {
            "espn_odds": espn_info.get("odds") or {},
            "espn_weather": espn_info.get("weather") or {},
            "espn_predictor": espn_info.get("predictor") or {},
            "sinkhorn_10k": jev_game.get("stage3b_sinkhorn_10k") or {},
        },
        "team_conservation": proj_meta["conservation"],
        "out_ir_inactive_players": proj_meta["out_players"],
        "espn_live_inactives": espn_info.get("inactives_by_team") or {},
        "projPointsByPlayerId": proj_by_id,
        "projPointsByName": proj_by_name,
        "player_projections": list(enriched_players),
        "showdown_lineups": list(lineups),
        "pickem_ev": {
            "feed_telemetry": pickem_data["feed_telemetry"],
            "pinnacle_nfl_props_count": pickem_data["pinnacle_nfl_props_count"],
            "pinnacle_nba_props_count": pickem_data["pinnacle_nba_props_count"],
            "pp_dal_sea_odds_type_counts": pickem_data["pp_dal_sea_odds_type_counts"],
            "pp_dal_sea_goblin_demon_samples": pickem_data["pp_dal_sea_goblin_demon_samples"],
            "mnf_plus_ev_legs": pickem_data["mnf_plus_ev_legs"],
            "mnf_near_misses": pickem_data["mnf_near_misses"],
            "nba_dec7_plus_ev_legs": pickem_data["nba_dec7_plus_ev_legs"],
            "recommended_slips": pickem_data["recommended_slips"],
            "gse_api_ev_snapshot": pickem_data["gse_api_ev_snapshot"],
        },
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    json_txt = sanitize_ascii(json.dumps(json_payload, indent=2, ensure_ascii=True) + "\n")
    OUT_JSON.write_bytes(json_txt.encode("ascii"))

    # Write valid DraftKings Showdown CSV (CPT,FLEX,FLEX,FLEX,FLEX,FLEX)
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="ascii", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["CPT", "FLEX", "FLEX", "FLEX", "FLEX", "FLEX"])
        for lu in lineups:
            writer.writerow([sanitize_ascii(tok) for tok in lu["dk_csv_row"]])

    # Build Markdown Research Dossier (pure 7-bit ASCII)
    wx = espn_info.get("weather") or {}
    odds = espn_info.get("odds") or {}
    lines: list[str] = [
        "# MNF DAL @ SEA Showdown DFS & Live Pick'em +EV Report (2026-12-07)",
        "",
        f"- **Generated UTC:** `{generated_utc}` (T-50m pre-kickoff slate build)",
        f"- **Game:** `DAL @ SEA` | **Kickoff:** `2026-12-08T01:15:00Z` | **DraftKings DraftGroup:** `{DRAFT_GROUP_ID}` | **ESPN Event:** `{ESPN_EVENT_ID}`",
        f"- **Market & Weather:** `{odds.get('details', 'SEA -6')}`, `O/U {odds.get('overUnder', 51.5)}` (O `{odds.get('overOdds')}` / U `{odds.get('underOdds')}`), ML `DAL {odds.get('awayMl')}` / `SEA {odds.get('homeMl')}` | `{wx.get('venue', 'Lumen Field')}`: `{wx.get('displayValue', 'Light rain')}`, `{wx.get('temperatureF', 50)}F`, `wind 13.8 mph / gust {wx.get('gustMph', 21)} mph`",
        f"- **Conserved Team Projection Targets:** `DAL {proj_meta['conservation']['dal_implied_pts']:.1f}` (`pass={proj_meta['conservation']['dal_conserved']['pass_yds']}`, `rush={proj_meta['conservation']['dal_conserved']['rush_yds']}`) vs `SEA {proj_meta['conservation']['sea_implied_pts']:.1f}` (`pass={proj_meta['conservation']['sea_conserved']['pass_yds']}`, `rush={proj_meta['conservation']['sea_conserved']['rush_yds']}`)",
        "",
        "## 1. Stage-0 Inactive / Out / IR Exclusions (Hard-Zeroed)",
        "",
        "Cross-referenced `apps/web/lib/fantasy/active-dk-nfl-pool.json` (55 DAL/SEA players), live ESPN summary `401873108`, Stage-0 Week 13 truth, and `week13_sunday_snf_mnf_5stage_jev_2026_12_06.json`.",
        "",
        "| Player | Team | Pos | Flex Sal | CPT Sal | Hard-Zero Reason(s) |",
        "|---|---|---|---:|---:|---|",
    ]
    for op in sorted(proj_meta["out_players"], key=lambda x: (-x["flexSalary"], x["team"], x["name"])):
        lines.append(
            f"| {op['name']} | {op['team']} | {op['pos']} | ${op['flexSalary']:,} | ${op['cptSalary']:,} | {', '.join(op['reasons'])} |"
        )
    lines.append("")
    ew = next((p for p in enriched_players if p["name"] == "Emanuel Wilson"), None)
    if ew:
        ew_st = ew.get("conservedStats") or {}
        ew_tds = float(ew_st.get("rush_td") or 0.0) + float(ew_st.get("rec_td") or 0.0)
        lines.append(
            f"- **Active RB2 Check:** `Emanuel Wilson` (SEA RB, Classic `$4,200`, Showdown FLEX `$2,800` / CPT `$4,200`) is ACTIVE behind `Zach Charbonnet` (`Jadarian Price Out`, `George Holani IR`) and projected at `{ew['projPoints']:.2f}` DK PPR pts (`{ew_st.get('rush_yds', 0.0):.1f}` rush yds, `{ew_st.get('rec_yds', 0.0):.1f}` rec yds, `{ew_tds:.2f}` total TDs)."
        )
    lines.append("- **Stale Pool Catch:** `Nick Mullens` (`$6,000` FLEX, tagged `JAX` in stale pool JSON) is confirmed `Out / INACTIVE` for `SEA` on live ESPN `401873108` (`2026-12-08T00:02Z`) and hard-zeroed (`0.0`).")
    lines.append("")
    lines.append("## 2. Conserved T-50m DraftKings Showdown Projections (All Active Conserved Players)")
    lines.append("")
    lines.append("| Player | Team | Pos | Flex Sal | CPT Sal | Pool Before | T-50m Proj | Floor | P90 |")
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|")
    for p in enriched_players:
        if p["projPoints"] > 0:
            lines.append(
                f"| {p['name']} | {p['team']} | {p['pos']} | ${p['flexSalary']:,} | ${p['cptSalary']:,} | {p['poolProjBefore']:.1f} | {p['projPoints']:.2f} | {p['floor']:.2f} | {p['p90']:.2f} |"
            )
    lines.append("")
    lines.append("## 3. Five Verified DraftKings MNF Showdown Lineups (`CPT + 5 FLEX <= $50,000`)")
    lines.append("")
    for lu in lineups:
        lines.append(
            f"### {lu['label']} (`${lu['total_salary']:,}` / `${lu['salary_remaining']:,}` rem | Proj `{lu['projected_dk_points']:.2f}` | Split `DAL {lu['team_split']['DAL']} - SEA {lu['team_split']['SEA']}`)"
        )
        lines.append("")
        lines.append("| Slot | Player | Team | Pos | Salary | Proj Pts | Draftable ID |")
        lines.append("|---|---|---|---|---:|---:|---:|")
        lines.append(
            f"| CPT (1.5x) | {lu['cpt']['name']} | {lu['cpt']['team']} | {lu['cpt']['pos']} | ${lu['cpt']['salary']:,} | {lu['cpt']['projPoints']:.2f} | {lu['cpt']['draftableId']} |"
        )
        for fx in lu["flex"]:
            lines.append(
                f"| FLEX | {fx['name']} | {fx['team']} | {fx['pos']} | ${fx['salary']:,} | {fx['projPoints']:.2f} | {fx['draftableId']} |"
            )
        lines.append("")

    lines.append("## 4. Live MNF (`DAL @ SEA`) Pick'em +EV Discrepancies vs Pinnacle (`>= +3.0%`)")
    lines.append("")
    ft = pickem_data["feed_telemetry"]
    lines.append(
        f"- **Feed Telemetry:** PrizePicks=`{ft['prizepicks']['status_code']}` (fallback=`{ft['prizepicks']['fallback_used']}`), "
        f"Underdog NFL=`{ft['underdog_nfl']['status_code']}`, Underdog NBA=`{ft['underdog_nba']['status_code']}`, "
        f"Pinnacle NFL=`{ft['pinnacle_nfl_markets']['status_code']}` (`{pickem_data['pinnacle_nfl_props_count']}` props), "
        f"Pinnacle NBA=`{ft['pinnacle_nba_markets']['status_code']}` (`{pickem_data['pinnacle_nba_props_count']}` props), "
        f"GSE `/api/ev`=`{ft['galaxysportsedge_api_ev']['status_code']}`."
    )
    pp_cnts = pickem_data["pp_dal_sea_odds_type_counts"]
    lines.append(
        f"- **PrizePicks Payout Flagging (`DAL @ SEA`):** `{pp_cnts['standard']}` standard `1.0x` lines (`10x/2x/0.4x` 5-flex, `25x/2x/0.4x` 6-flex) vs `{pp_cnts['goblin']}` goblin and `{pp_cnts['demon']}` demon `adjusted_odds=true` lines (excluded from `1.0x` +EV claims because checkout flex payouts are dynamically compressed)."
    )
    lines.append("")
    lines.append("### MNF (`DAL @ SEA`) Qualifying +EV Legs (`>= +3.0%` 5-Flex / 6-Flex EV)")
    lines.append("")
    if pickem_data["mnf_plus_ev_legs"]:
        lines.append("| Book | Player | Team | Stat | Dir | Soft Line | Mult | Pinnacle Line (Odds) | Class B Cal Fair Prob | 5-Flex EV | 6-Flex EV |")
        lines.append("|---|---|---|---|---|---:|---:|---|---:|---:|---:|")
        for e in pickem_data["mnf_plus_ev_legs"]:
            lines.append(
                f"| {e['book']} | {e['player_name']} | {e['team']} | {e['stat_display']} | {e['direction']} | {e['soft_line']} | {e['payout_multiplier']}x | {e['sharp_line']} ({e['pinnacle_over_odds']}/{e['pinnacle_under_odds']}) | {e['fair_prob']:.4f} | +{e['ev_5flex_pct']:.2f}% | +{e['ev_6flex_pct']:.2f}% |"
            )
    else:
        lines.append("- Zero qualifying MNF Pick'em +EV legs found in current feed.")
    lines.append("")
    lines.append("### MNF Underdog / Integer-Push / Multiplier Near-Miss Audit")
    lines.append("")
    lines.append("| Book | Player | Stat | Dir | Soft Line | Mult | Pinnacle Line (Odds) | Cal Fair Prob | Push Prob | 5-Flex EV | 6-Flex EV |")
    lines.append("|---|---|---|---|---:|---:|---|---:|---:|---:|---:|")
    for nm in pickem_data["mnf_near_misses"][:10]:
        lines.append(
            f"| {nm['book']} | {nm['player']} | {nm['stat']} | {nm['direction']} | {nm['soft_line']} | {nm['payout_multiplier']}x | {nm['pinnacle_line']} ({nm['pinnacle_odds']}) | {nm['fair_prob']:.4f} | {nm['p_push_integer']:.4f} | {nm['ev_5flex_pct']:+.2f}% | {nm['ev_6flex_pct']:+.2f}% |"
        )
    lines.append("")
    lines.append("## 5. Tonight's NBA Dec 7 +EV Legs & Combined 5-Flex / 6-Flex Slip Pairings")
    lines.append("")
    if pickem_data["nba_dec7_plus_ev_legs"]:
        lines.append("| Book | Player | Team | Stat | Dir | Soft Line | Mult | Pinnacle Line (Odds) | Fair Prob | 5-Flex EV | 6-Flex EV | Tipoff UTC |")
        lines.append("|---|---|---|---|---|---:|---:|---|---:|---:|---:|---|")
        for e in pickem_data["nba_dec7_plus_ev_legs"]:
            lines.append(
                f"| {e['book']} | {e['player_name']} | {e['team']} | {e['stat_display']} | {e['direction']} | {e['soft_line']} | {e['payout_multiplier']}x | {e['sharp_line']} ({e['pinnacle_over_odds']}/{e['pinnacle_under_odds']}) | {e['fair_prob']:.4f} | {e['ev_5flex_pct']:+.2f}% | {e['ev_6flex_pct']:+.2f}% | {e.get('start_time', '')} |"
            )
    lines.append("")
    lines.append("### Optimal Combined MNF + NBA Dec 7 Slips (Zero Player Overlap)")
    lines.append("")
    for idx_s, sl in enumerate(pickem_data["recommended_slips"], start=1):
        lines.append(
            f"#### Slip {idx_s}: {sl['platform']} {sl['slip_type']} (`ROI = +{sl['exact_slip_roi_pct']:.2f}%` | Exp Return `{sl['expected_payout_multiplier']:.4f}x` | Profit Prob `{sl['profit_probability']:.4f}`)"
        )
        lines.append("")
        lines.append("| # | Sport | Player (Team) | Prop | Line (Mult) | Pinnacle Ref | Fair Prob |")
        lines.append("|---:|---|---|---|---|---|---:|")
        for j, lg in enumerate(sl["legs"], start=1):
            lines.append(
                f"| {j} | {lg['sport']} | {lg['player']} ({lg['team']}) | {lg['stat']} {lg['direction']} | {lg['line']} ({lg['payout_multiplier']}x) | {lg['pinnacle_line']} ({lg['pinnacle_odds']}) | {lg['fair_prob']:.4f} |"
            )
        lines.append("")

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_bytes(sanitize_ascii("\n".join(lines) + "\n").encode("ascii"))

    assert_pure_ascii_file(OUT_JSON)
    assert_pure_ascii_file(OUT_CSV)
    assert_pure_ascii_file(OUT_MD)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build MNF DAL @ SEA Showdown lineups and live Pick'em +EV")
    parser.add_argument(
        "--pp-cache",
        type=Path,
        default=None,
        help="Optional fresh (<15m) PrizePicks JSON cache used only if live PP returns 429/403.",
    )
    args = parser.parse_args(argv)

    now = datetime.now(UTC)
    generated_utc = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    pool_doc = json.loads(POOL_PATH.read_text(encoding="utf-8"))
    jev_doc = json.loads(ENGINE_JEV_PATH.read_text(encoding="utf-8"))
    jev_game = next(
        g for g in (jev_doc.get("games") or []) if g.get("game_id") == "2026_13_DAL_SEA"
    )
    wx_doc = json.loads(WEATHER_PATH.read_text(encoding="utf-8"))
    wx_row = next((r for r in (wx_doc.get("rows") or []) if r.get("matchup") == "DAL @ SEA"), None)

    espn_doc, espn_tel = fetch_json_safe(ESPN_SUMMARY_URL, timeout=15.0)
    espn_info = parse_espn_live_summary(espn_doc if isinstance(espn_doc, dict) else None)
    nflverse_stats, nflverse_snaps = load_nflverse_context()

    pickem_data = evaluate_pickem_discrepancies(now, pp_cache_fallback=args.pp_cache)
    pickem_data["feed_telemetry"]["espn_summary_401873108"] = espn_tel

    enriched_players, proj_meta = build_conserved_showdown_projections(
        pool_doc=pool_doc,
        espn_info=espn_info,
        jev_game=jev_game,
        weather_row=wx_row,
        nflverse_stats=nflverse_stats,
        nflverse_snaps=nflverse_snaps,
        pin_props_by_key=pickem_data["pin_nfl_by_key"],
    )

    # Programmatically assert every Out/IR player is hard-zeroed
    for p in enriched_players:
        if p["isOutOrInactive"]:
            assert p["projPoints"] == 0.0, f"Inactive player {p['name']} has non-zero proj {p['projPoints']}"

    prior_vecs: list[np.ndarray] = []
    lineups: list[dict[str, Any]] = []

    lu1, v1 = solve_archetype_showdown(
        enriched_players,
        lineup_id="lineup_1_cash",
        label="Lineup 1: CASH / Single-Entry Optimal",
        archetype="CASH_SINGLE_ENTRY_OPTIMAL",
        mode="cash",
        min_salary=48500,
        min_flex_proj=4.5,
        min_cpt_proj=14.0,
        max_rb_per_team=1,
        min_qbs=1,
        prior_vectors=prior_vecs,
        min_uniques=2,
    )
    prior_vecs.append(v1)
    lineups.append(lu1)

    lu2, v2 = solve_archetype_showdown(
        enriched_players,
        lineup_id="lineup_2_gpp_sea_rain_ground_control",
        label="Lineup 2: GPP SEA Rain/Ground Control (Zach Charbonnet CPT)",
        archetype="GPP_SEA_RAIN_GROUND_CONTROL",
        mode="gpp",
        pin_cpt="Zach Charbonnet",
        must_flex=("Seahawks",),
        ban_names=("Cowboys",),
        min_salary=48000,
        min_flex_proj=3.5,
        max_rb_per_team=2,
        obj_boost={"Jason Myers": 1.2, "Emanuel Wilson": 1.2, "Sam Darnold": 0.8},
        prior_vectors=prior_vecs,
        min_uniques=2,
    )
    prior_vecs.append(v2)
    lineups.append(lu2)

    lu3, v3 = solve_archetype_showdown(
        enriched_players,
        lineup_id="lineup_3_gpp_sea_alpha_target_funnel",
        label="Lineup 3: GPP SEA Alpha Target Funnel (Jaxon Smith-Njigba CPT)",
        archetype="GPP_SEA_ALPHA_TARGET_FUNNEL",
        mode="gpp",
        pin_cpt="Jaxon Smith-Njigba",
        must_flex=("Sam Darnold",),
        ban_names=("Cowboys", "Seahawks", "Zach Charbonnet"),
        min_salary=48000,
        min_flex_proj=3.5,
        max_rb_per_team=1,
        obj_boost={"CeeDee Lamb": 1.0, "AJ Barner": 1.2, "Rashid Shaheed": 1.2, "Ryan Flournoy": 0.8},
        prior_vectors=prior_vecs,
        min_uniques=2,
    )
    prior_vecs.append(v3)
    lineups.append(lu3)

    lu4, v4 = solve_archetype_showdown(
        enriched_players,
        lineup_id="lineup_4_gpp_dal_trailing_shootout",
        label="Lineup 4: GPP DAL Trailing Shootout (CeeDee Lamb CPT + Dak Prescott)",
        archetype="GPP_DAL_TRAILING_SHOOTOUT",
        mode="gpp",
        pin_cpt="CeeDee Lamb",
        must_flex=("Dak Prescott",),
        ban_names=("Seahawks", "Cowboys"),
        min_salary=48000,
        min_flex_proj=3.5,
        max_rb_per_team=1,
        obj_boost={"George Pickens": 1.2, "Sam Darnold": 1.0, "Jaxon Smith-Njigba": 0.8, "Ryan Flournoy": 0.8},
        prior_vectors=prior_vecs,
        min_uniques=2,
    )
    prior_vecs.append(v4)
    lineups.append(lu4)

    lu5, v5 = solve_archetype_showdown(
        enriched_players,
        lineup_id="lineup_5_gpp_leverage_pivot",
        label="Lineup 5: GPP Leverage Pivot (George Pickens CPT + Sam Darnold bring-back)",
        archetype="GPP_LEVERAGE_PIVOT",
        mode="gpp",
        pin_cpt="George Pickens",
        must_flex=("Sam Darnold", "Dak Prescott"),
        ban_names=("Seahawks", "Cowboys"),
        min_salary=48000,
        min_flex_proj=3.5,
        max_rb_per_team=1,
        obj_boost={"Jaxon Smith-Njigba": 0.6, "Tory Horton": 1.0, "Brevyn Spann-Ford": 1.0},
        prior_vectors=prior_vecs,
        min_uniques=2,
    )
    prior_vecs.append(v5)
    lineups.append(lu5)

    # Final programmatic assertions across all 5 lineups
    assert len(lineups) == 5
    for lu in lineups:
        assert lu["total_salary"] <= 50000
        assert lu["invariants_verified"]["zero_out_ir_players"] is True
        assert lu["invariants_verified"]["both_teams_represented"] is True
        assert len(lu["dk_csv_row"]) == 6

    write_outputs(
        generated_utc=generated_utc,
        espn_info=espn_info,
        jev_game=jev_game,
        enriched_players=enriched_players,
        proj_meta=proj_meta,
        lineups=lineups,
        pickem_data=pickem_data,
    )

    print(f"WROTE_JSON: {OUT_JSON}")
    print(f"WROTE_CSV:  {OUT_CSV}")
    print(f"WROTE_MD:   {OUT_MD}")
    print(f"ZEROED_OUT_IR: {len(proj_meta['out_players'])} players")
    for lu in lineups:
        print(
            f"  {lu['label']} | Sal=${lu['total_salary']} | Proj={lu['projected_dk_points']:.2f} | "
            f"CPT={lu['cpt']['name']} | FLEX={[x['name'] for x in lu['flex']]}"
        )
    print(f"MNF_PLUS_EV_LEGS: {len(pickem_data['mnf_plus_ev_legs'])} | NBA_PLUS_EV_LEGS: {len(pickem_data['nba_dec7_plus_ev_legs'])} | SLIPS: {len(pickem_data['recommended_slips'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
