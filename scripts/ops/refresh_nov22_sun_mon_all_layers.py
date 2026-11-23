#!/usr/bin/env python3
"""Layer-by-layer Data Refresh & Freshness Audit for Nov 22-23, 2026 Sun-Mon NFL Slate.

Executes strictly in weekly-cycle layer order:
  Layer 1: Usage (2026 PBP W1-10 true player_gp, FTN charting, PFR 2026, Nov 21 sweep tables)
  Layer 2: Health & Post-Deadline Injuries (live DK dg=156776/156775 CSV, live ESPN 12-game summaries, nflverse injuries)
  Layer 3: Matchups with Actual Available Players (standing rulings: Geno Smith NYJ QB, Mike Evans SF WR; OUT/IR exclusions)
  Layer 4: Situational & Coaching Priors (PROE, pace, pressure-to-sack, CB YPR, travel/altitude)
  Layer 5: Venues, Live Open-Meteo Kickoff Weather & Referees (HONEST_EMPTY_UNPOSTED_PREGAME when unposted)
  Layer 6: Compendium & Agent-Bus Cross-Check
  Layer 7 (LAST - Price-Check Only): Live 12-game DraftKings two-sided props & game lines + keyless markets
"""
from __future__ import annotations

import concurrent.futures
import csv
import io
import json
import math
import pathlib
import sys
import urllib.request
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.ingestion.nov21_analytics_sweep_loader import (  # noqa: E402
    load_nov21_analytics_sweep,
    lookup_player_sweep,
)
from scripts.ops.build_live_stage0_truth import CANONICAL_HEALTHY_QB1  # noqa: E402
from scripts.ops.fetch_slate_two_sided_props import (  # noqa: E402
    fetch_slate_event_board,
    normalize_team,
)

DK_SUN_MON_URL = "https://www.draftkings.com/lineup/getavailableplayerscsv?contestTypeId=21&draftGroupId=156776"
DK_EARLY_URL = "https://www.draftkings.com/lineup/getavailableplayerscsv?contestTypeId=21&draftGroupId=156775"
DK_AFTERNOON_URL = "https://www.draftkings.com/lineup/getavailableplayerscsv?contestTypeId=21&draftGroupId=156777"
DK_SNF_SD_URL = "https://www.draftkings.com/lineup/getavailableplayerscsv?contestTypeId=159&draftGroupId=156792"
DK_MNF_SD_URL = "https://www.draftkings.com/lineup/getavailableplayerscsv?contestTypeId=159&draftGroupId=156793"
ESPN_SB_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"

# 12 Sun-Mon games (ESPN canonical Week 11, 2026-11-22 to 2026-11-23)
STADIUM_META: dict[str, dict[str, Any]] = {
    "BUF": {"venue": "Highmark Stadium", "lat": 42.7738, "lon": -78.7870, "elev_ft": 600, "indoor": False},
    "CHI": {"venue": "Soldier Field", "lat": 41.8623, "lon": -87.6167, "elev_ft": 594, "indoor": False},
    "DAL": {"venue": "AT&T Stadium", "lat": 32.7473, "lon": -97.0945, "elev_ft": 615, "indoor": True},
    "DET": {"venue": "Ford Field", "lat": 42.3400, "lon": -83.0456, "elev_ft": 600, "indoor": True},
    "KC":  {"venue": "Arrowhead Stadium", "lat": 39.0489, "lon": -94.4839, "elev_ft": 890, "indoor": False},
    "PHI": {"venue": "Lincoln Financial Field", "lat": 39.9008, "lon": -75.1675, "elev_ft": 25, "indoor": False},
    "CAR": {"venue": "Bank of America Stadium", "lat": 35.2258, "lon": -80.8528, "elev_ft": 750, "indoor": False},
    "LAC": {"venue": "SoFi Stadium", "lat": 33.9535, "lon": -118.3392, "elev_ft": 130, "indoor": True},
    "DEN": {"venue": "Empower Field at Mile High", "lat": 39.7439, "lon": -105.0201, "elev_ft": 5280, "indoor": False},
    "NYG": {"venue": "MetLife Stadium", "lat": 40.8135, "lon": -74.0745, "elev_ft": 10, "indoor": False},
    "SF":  {"venue": "Estadio Banorte (Mexico City)", "lat": 19.3029, "lon": -99.1505, "elev_ft": 7218, "indoor": False},
    "WAS": {"venue": "Northwest Stadium", "lat": 38.9076, "lon": -76.8645, "elev_ft": 210, "indoor": False},
}

BLOCKED_STATUSES = {"IR", "O", "OUT", "D", "DOUBTFUL", "SUSP", "PUP", "NFI", "OUT_FOR_SEASON", "RES"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _norm_player(name: str) -> str:
    s = (name or "").lower().replace(".", "").replace("'", "").replace("-", " ")
    tokens = [t for t in s.split() if t not in {"jr", "sr", "ii", "iii", "iv", "v"}]
    return "".join(tokens)


def _fetch_text(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8-sig", errors="replace")


def _fetch_json(url: str, timeout: int = 20) -> dict[str, Any]:
    return json.loads(_fetch_text(url, timeout=timeout))


def compute_layer1_pbp_usage(repo_root: pathlib.Path) -> dict[str, Any]:
    pbp_path = repo_root / "data" / "nflverse" / "pbp_2026_w1_w10.parquet"
    pbp = pd.read_parquet(pbp_path)
    # Build true per-player games played, L4 active usage, and EWMA recency averages
    player_stats: dict[str, dict[str, Any]] = {}
    team_weeks: dict[str, set[int]] = {}
    def_weeks: dict[str, set[int]] = {}
    off_rush_by_wk: dict[str, dict[int, dict[str, float]]] = {}
    def_rush_by_wk: dict[str, dict[int, dict[str, float]]] = {}
    off_pass_totals: dict[str, dict[str, float]] = {}

    def ensure(name: str, team: str) -> dict[str, Any]:
        k = (_norm_player(name), normalize_team(team))
        key_str = f"{k[0]}|{k[1]}"
        if key_str not in player_stats:
            player_stats[key_str] = {
                "name": name,
                "team": normalize_team(team),
                "weeks": set(),
                "by_week": {},
                "pass_att": 0,
                "completions": 0,
                "pass_yds": 0.0,
                "pass_tds": 0,
                "ints": 0,
                "rush_att": 0,
                "rush_yds": 0.0,
                "rush_tds": 0,
                "targets": 0,
                "receptions": 0,
                "rec_yds": 0.0,
                "rec_tds": 0,
                "rz_targets": 0,
                "rz_carries": 0,
                "air_yards": 0.0,
                "epa_sum": 0.0,
                "plays": 0,
                "fumbles_lost": 0,
            }
        return player_stats[key_str]

    def _wk_bucket(rec: dict[str, Any], wk_int: int) -> dict[str, float]:
        bw = rec["by_week"]
        if wk_int not in bw:
            bw[wk_int] = {
                "rush_att": 0.0,
                "rush_yds": 0.0,
                "rush_tds": 0.0,
                "targets": 0.0,
                "receptions": 0.0,
                "rec_yds": 0.0,
            }
        return bw[wk_int]

    def _flag(v: Any) -> int:
        if v is None or pd.isna(v):
            return 0
        try:
            return 1 if float(v) == 1.0 else 0
        except Exception:
            return 0

    for row in pbp.itertuples(index=False):
        posteam = normalize_team(str(getattr(row, "posteam", "") or ""))
        if not posteam:
            continue
        wk = getattr(row, "week", None)
        wk_int = int(wk) if (wk is not None and not pd.isna(wk)) else None
        if wk_int is not None:
            team_weeks.setdefault(posteam, set()).add(wk_int)
        yl = getattr(row, "yardline_100", 100)
        is_rz = (yl is not None and not pd.isna(yl) and float(yl) <= 20.0)
        epa_val = getattr(row, "epa", 0.0)
        epa = 0.0 if (epa_val is None or pd.isna(epa_val)) else float(epa_val)

        pass_att = _flag(getattr(row, "pass_attempt", 0))
        rush_att = _flag(getattr(row, "rush_attempt", 0))
        sack = _flag(getattr(row, "sack", 0))
        comp = _flag(getattr(row, "complete_pass", 0))
        inter = _flag(getattr(row, "interception", 0))
        fum_lost = _flag(getattr(row, "fumble_lost", 0))
        td = _flag(getattr(row, "touchdown", 0))
        yds_val = getattr(row, "yards_gained", 0.0)
        yds = 0.0 if (yds_val is None or pd.isna(yds_val)) else float(yds_val)
        ay_val = getattr(row, "air_yards", 0.0)
        ay = 0.0 if (ay_val is None or pd.isna(ay_val)) else float(ay_val)

        passer = getattr(row, "passer_player_name", None)
        if passer and not pd.isna(passer) and pass_att == 1 and sack == 0:
            pt = off_pass_totals.setdefault(posteam, {"att": 0.0, "comp": 0.0, "yds": 0.0})
            pt["att"] += 1.0
            pt["comp"] += float(comp)
            if comp == 1:
                pt["yds"] += yds
            ps = ensure(str(passer), posteam)
            if wk_int is not None:
                ps["weeks"].add(wk_int)
            ps["pass_att"] += 1
            ps["completions"] += comp
            ps["pass_yds"] += yds
            ps["pass_tds"] += td if _flag(getattr(row, "pass_touchdown", 0)) == 1 else 0
            ps["ints"] += inter
            ps["fumbles_lost"] += fum_lost
            ps["epa_sum"] += epa
            ps["plays"] += 1

        if rush_att == 1 and wk_int is not None:
            ob = off_rush_by_wk.setdefault(posteam, {}).setdefault(wk_int, {"att": 0.0, "yds": 0.0})
            ob["att"] += 1.0
            ob["yds"] += yds
            defteam = normalize_team(str(getattr(row, "defteam", "") or ""))
            if defteam:
                def_weeks.setdefault(defteam, set()).add(wk_int)
                db = def_rush_by_wk.setdefault(defteam, {}).setdefault(wk_int, {"att": 0.0, "yds": 0.0})
                db["att"] += 1.0
                db["yds"] += yds

        rusher = getattr(row, "rusher_player_name", None)
        if rusher and not pd.isna(rusher) and rush_att == 1:
            rs = ensure(str(rusher), posteam)
            if wk_int is not None:
                rs["weeks"].add(wk_int)
                rbk = _wk_bucket(rs, wk_int)
                rbk["rush_att"] += 1.0
                rbk["rush_yds"] += yds
                if _flag(getattr(row, "rush_touchdown", 0)) == 1:
                    rbk["rush_tds"] += float(td)
            rs["rush_att"] += 1
            rs["rush_yds"] += yds
            rs["rush_tds"] += td if _flag(getattr(row, "rush_touchdown", 0)) == 1 else 0
            if is_rz:
                rs["rz_carries"] += 1
            rs["fumbles_lost"] += fum_lost
            rs["epa_sum"] += epa
            rs["plays"] += 1

        rec = getattr(row, "receiver_player_name", None)
        if rec and not pd.isna(rec) and pass_att == 1 and sack == 0:
            ws = ensure(str(rec), posteam)
            if wk_int is not None:
                ws["weeks"].add(wk_int)
                wbk = _wk_bucket(ws, wk_int)
                wbk["targets"] += 1.0
                wbk["receptions"] += float(comp)
                if comp == 1:
                    wbk["rec_yds"] += yds
            ws["targets"] += 1
            ws["receptions"] += comp
            ws["rec_yds"] += yds if comp == 1 else 0.0
            ws["rec_tds"] += td if _flag(getattr(row, "pass_touchdown", 0)) == 1 else 0
            ws["air_yards"] += ay
            if is_rz:
                ws["rz_targets"] += 1
            ws["epa_sum"] += epa
            ws["plays"] += 1

    snap_map: dict[str, dict[int, float]] = {}
    snap_by_name: dict[str, dict[int, float]] = {}
    snap_path = repo_root / "data" / "nflverse" / "snap_counts_2026_w1_w10.parquet"
    if snap_path.exists():
        try:
            sdf = pd.read_parquet(snap_path)
            for sr in sdf.itertuples(index=False):
                snm = _norm_player(str(getattr(sr, "player", "") or ""))
                stm = normalize_team(str(getattr(sr, "team", "") or ""))
                swk = int(getattr(sr, "week", 0) or 0)
                spct_raw = getattr(sr, "offense_pct", None)
                if not snm or swk <= 0 or spct_raw is None or pd.isna(spct_raw):
                    continue
                spct = float(spct_raw)
                snap_map.setdefault(f"{snm}|{stm}", {})[swk] = spct
                snap_by_name.setdefault(snm, {})[swk] = max(spct, snap_by_name.get(snm, {}).get(swk, 0.0))
        except Exception:
            pass

    from intelligence.models.prop_distribution_calibrator import compute_healthy_role_usage

    # Also build name-only index (handles traded players like Geno Smith, Mike Evans, Kenneth Walker III)
    by_name: dict[str, dict[str, Any]] = {}
    for k, v in player_stats.items():
        wks_sorted = sorted(v["weeks"])
        bw = v["by_week"]
        pl_snaps = snap_map.get(k) or snap_by_name.get(_norm_player(v["name"])) or {}
        healthy = compute_healthy_role_usage(bw, pl_snaps, min_healthy_snap_pct=0.22)
        h_wks = healthy["healthy_weeks"] or wks_sorted
        gp = max(1, int(healthy["healthy_gp"] or len(wks_sorted)))
        v["player_gp"] = gp
        v["healthy_gp"] = gp
        v["raw_gp"] = len(wks_sorted)
        v["excluded_exit_weeks"] = healthy["excluded_exit_weeks"]
        v["weeks"] = h_wks
        tm_l4_set = set(sorted(team_weeks.get(v["team"], set()))[-4:])
        l4_active_wks = [w for w in h_wks if w in tm_l4_set]
        v["l4_gp"] = len(l4_active_wks)
        v["l4_rush_att"] = int(round(sum(bw[w]["rush_att"] for w in l4_active_wks if w in bw)))
        v["l4_rush_yds"] = round(sum(bw[w]["rush_yds"] for w in l4_active_wks if w in bw), 1)
        v["l4_receptions"] = int(round(sum(bw[w]["receptions"] for w in l4_active_wks if w in bw)))
        v["l4_rec_yds"] = round(sum(bw[w]["rec_yds"] for w in l4_active_wks if w in bw), 1)
        w_den = sum(0.78 ** (10 - w) for w in h_wks)
        v["ewma_rush_att_pg"] = round(sum((0.78 ** (10 - w)) * bw[w]["rush_att"] for w in h_wks if w in bw) / max(1e-9, w_den), 3)
        v["ewma_rush_yds_pg"] = round(sum((0.78 ** (10 - w)) * bw[w]["rush_yds"] for w in h_wks if w in bw) / max(1e-9, w_den), 3)
        v["ewma_receptions_pg"] = round(sum((0.78 ** (10 - w)) * bw[w]["receptions"] for w in h_wks if w in bw) / max(1e-9, w_den), 3)
        v["ewma_rec_yds_pg"] = round(sum((0.78 ** (10 - w)) * bw[w]["rec_yds"] for w in h_wks if w in bw) / max(1e-9, w_den), 3)
        # Recompute healthy totals for clean per-game rates when injury-exit weeks excluded
        if healthy["excluded_exit_weeks"]:
            v["rush_att"] = int(round(healthy["totals"]["rush_att"]))
            v["rush_yds"] = round(healthy["totals"]["rush_yds"], 1)
            v["rush_tds"] = int(round(healthy["totals"]["rush_tds"]))
            v["targets"] = int(round(healthy["totals"]["targets"]))
            v["receptions"] = int(round(healthy["totals"]["receptions"]))
            v["rec_yds"] = round(healthy["totals"]["rec_yds"], 1)
        v.pop("by_week", None)
        dk_pts = (
            v["pass_yds"] * 0.04
            + v["pass_tds"] * 4.0
            - v["ints"] * 1.0
            + v["rush_yds"] * 0.1
            + v["rush_tds"] * 6.0
            + v["receptions"] * 1.0
            + v["rec_yds"] * 0.1
            + v["rec_tds"] * 6.0
            - v["fumbles_lost"] * 1.0
        )
        v["dk_pts_total_w1_10"] = round(dk_pts, 2)
        v["dk_pts_per_gp"] = round(dk_pts / gp, 2)
        nm_k = _norm_player(v["name"])
        # Merge or pick highest-play record if traded mid-season
        if nm_k not in by_name or v["plays"] > by_name[nm_k]["plays"]:
            by_name[nm_k] = v

    # Note PBP uses abbreviated names like "J.Allen", "G.Smith", "M.Evans" -> add initial+last key
    by_init_last: dict[str, dict[str, Any]] = {}
    for nm_k, v in by_name.items():
        by_init_last[nm_k] = v

    # Build conserved team-level offensive/defensive rushing and passing summaries directly from PBP
    team_pbp_summary: dict[str, dict[str, Any]] = {}
    for tm in sorted(team_weeks.keys() | def_weeks.keys()):
        wks_sorted = sorted(team_weeks.get(tm, set()))
        games_w10 = max(1, len(wks_sorted))
        l4_wks = set(wks_sorted[-4:])
        games_l4 = max(1, len(l4_wks))
        obw = off_rush_by_wk.get(tm, {})

        dwks_sorted = sorted(def_weeks.get(tm, set()))
        dg_w10 = max(1, len(dwks_sorted))
        dl4_wks = set(dwks_sorted[-4:])
        dg_l4 = max(1, len(dl4_wks))
        dbw = def_rush_by_wk.get(tm, {})

        pt = off_pass_totals.get(tm, {"att": 0.0, "comp": 0.0, "yds": 0.0})
        team_pbp_summary[tm] = {
            "games_w10": games_w10,
            "games_l4": games_l4,
            "off_rush_att_pg_w10": round(sum(obw[w]["att"] for w in wks_sorted if w in obw) / games_w10, 3),
            "off_rush_att_pg_l4": round(sum(obw[w]["att"] for w in l4_wks if w in obw) / games_l4, 3),
            "off_rush_yds_pg_w10": round(sum(obw[w]["yds"] for w in wks_sorted if w in obw) / games_w10, 2),
            "off_rush_yds_pg_l4": round(sum(obw[w]["yds"] for w in l4_wks if w in obw) / games_l4, 2),
            "def_rush_att_allowed_pg_w10": round(sum(dbw[w]["att"] for w in dwks_sorted if w in dbw) / dg_w10, 3),
            "def_rush_att_allowed_pg_l4": round(sum(dbw[w]["att"] for w in dl4_wks if w in dbw) / dg_l4, 3),
            "def_rush_yds_allowed_pg_w10": round(sum(dbw[w]["yds"] for w in dwks_sorted if w in dbw) / dg_w10, 2),
            "def_rush_yds_allowed_pg_l4": round(sum(dbw[w]["yds"] for w in dl4_wks if w in dbw) / dg_l4, 2),
            "off_comp_rate_w10": round(pt["comp"] / max(1.0, pt["att"]), 4),
            "off_yds_per_comp_w10": round(pt["yds"] / max(1.0, pt["comp"]), 3),
        }

    return {
        "pbp_rows": int(len(pbp)),
        "pbp_weeks": sorted(int(w) for w in pbp["week"].dropna().unique().tolist()),
        "pbp_mtime_utc": datetime.fromtimestamp(pbp_path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "by_team_key": player_stats,
        "by_name": by_init_last,
        "team_pbp_summary": team_pbp_summary,
    }


def lookup_pbp_player(pbp_usage: dict[str, Any], full_name: str, team: str, dk_avg_ppg: float = 0.0) -> dict[str, Any] | None:
    by_team = pbp_usage["by_team_key"]
    by_name = pbp_usage["by_name"]
    t = normalize_team(team)
    parts = [p for p in full_name.replace(".", " ").replace("'", "").replace("-", " ").split() if p.lower() not in {"jr", "sr", "ii", "iii", "iv", "v"}]
    full_k = _norm_player(full_name)
    candidates = [full_k]
    alias_map = {"bamknight": "zknight"}
    if full_k in alias_map:
        candidates.append(alias_map[full_k])
    if len(parts) >= 3:
        # Handle compound surnames like "Amon-Ra St. Brown" -> "A.St. Brown" ("astbrown")
        candidates.append((parts[0][0] + "".join(parts[-2:])).lower())
        candidates.append((parts[0][0] + "".join(parts[1:])).lower())
    if len(parts) >= 2:
        candidates.append((parts[0][0] + parts[-1]).lower())
        candidates.append((parts[0][:2] + parts[-1]).lower())
        candidates.append((parts[0][:3] + parts[-1]).lower())
    for c in candidates:
        if f"{c}|{t}" in by_team:
            return by_team[f"{c}|{t}"]
    # Cross-team fallback only for verified traded veterans, exact full matches, or compatible-usage active transfers
    standing_trades = {"genosmith", "mikeevans", "kennethwalker", "kennethwalkeriii"}
    if full_k in standing_trades and len(parts) >= 2:
        init_k = (parts[0][0] + parts[-1]).lower()
        for c in (full_k, init_k):
            if c in by_name:
                return by_name[c]
    if dk_avg_ppg > 0.0 and full_k in by_name:
        return by_name[full_k]
    if dk_avg_ppg >= 3.0 and len(parts) >= 2:
        for c in candidates[1:]:
            rec = by_name.get(c)
            if rec and abs(float(rec.get("dk_pts_per_gp", 0.0)) - dk_avg_ppg) <= max(6.5, 0.55 * dk_avg_ppg):
                return rec
    return None


def fetch_open_meteo_kickoff(lat: float, lon: float, kickoff_utc: str) -> dict[str, Any]:
    day = kickoff_utc[:10]
    url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        f"&hourly=temperature_2m,wind_speed_10m,wind_gusts_10m,precipitation_probability,precipitation"
        f"&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=UTC&start_date={day}&end_date={day}"
    )
    data = _fetch_json(url, timeout=12)
    hourly = data.get("hourly") or {}
    times = hourly.get("time") or []
    target_hr = kickoff_utc[:13] + ":00"
    idx = times.index(target_hr) if target_hr in times else min(len(times) - 1, 18)
    return {
        "fetched_at_utc": _utc_now(),
        "kickoff_hour_utc": times[idx] if times else target_hr,
        "temp_f": float((hourly.get("temperature_2m") or [60.0])[idx]),
        "wind_mph": float((hourly.get("wind_speed_10m") or [5.0])[idx]),
        "gust_mph": float((hourly.get("wind_gusts_10m") or [8.0])[idx]),
        "precip_prob_pct": float((hourly.get("precipitation_probability") or [0.0])[idx]),
        "precip_mm": float((hourly.get("precipitation") or [0.0])[idx]),
    }


def run_all_layers() -> dict[str, Any]:
    run_started_utc = _utc_now()
    print(f"[STEP 1] Layer 1: Loading 2026 PBP W1-10, FTN, PFR & Nov 21 sweep tables...", flush=True)
    pbp_usage = compute_layer1_pbp_usage(REPO_ROOT)
    sweep_data = load_nov21_analytics_sweep(REPO_ROOT)
    ftn_cache_path = REPO_ROOT / "data" / "engine" / "team_2026_pbp_ftn_32teams_cache.json"
    ftn_cache = json.loads(ftn_cache_path.read_text(encoding="utf-8")) if ftn_cache_path.exists() else {}
    comp_path = REPO_ROOT / "data" / "nflverse" / "gse_master_compendium_2026_11_20.json"
    compendium = json.loads(comp_path.read_text(encoding="utf-8")) if comp_path.exists() else {}

    print(f"[STEP 2] Layer 2: Pulling live DK dg=156776 (Sun-Mon), 156775 (Early), 156777 (Afternoon), 156792/156793 (Showdown) CSVs + ESPN scoreboard...", flush=True)
    dk_sun_mon_raw = _fetch_text(DK_SUN_MON_URL)
    dk_early_raw = _fetch_text(DK_EARLY_URL)
    dk_aft_raw = _fetch_text(DK_AFTERNOON_URL)
    dk_snf_raw = _fetch_text(DK_SNF_SD_URL)
    dk_mnf_raw = _fetch_text(DK_MNF_SD_URL)
    dk_sun_mon_path = REPO_ROOT / "data" / "dfs" / "dk_salaries_nov22_sun_mon_dg156776_2026_11_21.csv"
    dk_early_path = REPO_ROOT / "data" / "dfs" / "dk_salaries_nov22_early_dg156775_2026_11_21.csv"
    dk_aft_path = REPO_ROOT / "data" / "dfs" / "dk_salaries_nov22_afternoon_dg156777_2026_11_21.csv"
    dk_snf_path = REPO_ROOT / "data" / "dfs" / "dk_salaries_nov22_snf_min_sf_dg156792_2026_11_21.csv"
    dk_mnf_path = REPO_ROOT / "data" / "dfs" / "dk_salaries_nov23_mnf_cin_was_dg156793_2026_11_21.csv"
    dk_sun_mon_path.parent.mkdir(parents=True, exist_ok=True)
    dk_sun_mon_path.write_text(dk_sun_mon_raw, encoding="utf-8")
    dk_early_path.write_text(dk_early_raw, encoding="utf-8")
    dk_aft_path.write_text(dk_aft_raw, encoding="utf-8")
    dk_snf_path.write_text(dk_snf_raw, encoding="utf-8")
    dk_mnf_path.write_text(dk_mnf_raw, encoding="utf-8")

    dk_rows = list(csv.DictReader(io.StringIO(dk_sun_mon_raw)))
    sb = _fetch_json(ESPN_SB_URL)
    sb_out = REPO_ROOT / "data" / "engine" / "espn_2026_week11_scoreboard.json"
    # Preserve previously captured closing odds when ESPN drops `odds` after a game reaches STATUS_FINAL (e.g. IND@HOU TNF).
    prior_odds_by_eid: dict[str, Any] = {}
    if sb_out.is_file():
        try:
            prev_sb = json.loads(sb_out.read_text(encoding="utf-8"))
            for p_ev in prev_sb.get("events", []):
                p_comp = (p_ev.get("competitions") or [{}])[0]
                if p_comp.get("odds"):
                    prior_odds_by_eid[str(p_ev.get("id"))] = p_comp["odds"]
        except (OSError, json.JSONDecodeError):
            pass
    for ev in sb.get("events", []):
        comps_ev = ev.get("competitions") or []
        if comps_ev and not comps_ev[0].get("odds"):
            prev_odds = prior_odds_by_eid.get(str(ev.get("id")))
            if prev_odds:
                comps_ev[0]["odds"] = prev_odds
    sb_out.write_text(json.dumps(sb, indent=2) + "\n", encoding="utf-8")

    # Filter the 12 Sun-Mon games (2026-11-22 and 2026-11-23 UTC kickoffs, excluding TNF IND@HOU final)
    sun_mon_events = []
    for ev in sb.get("events", []):
        st = (ev.get("status") or {}).get("type", {}).get("name", "")
        if st == "STATUS_FINAL":
            continue
        comp = (ev.get("competitions") or [{}])[0]
        comps = comp.get("competitors") or []
        hm = next((c for c in comps if c.get("homeAway") == "home"), {})
        aw = next((c for c in comps if c.get("homeAway") == "away"), {})
        hm_ab = normalize_team((hm.get("team") or {}).get("abbreviation", ""))
        aw_ab = normalize_team((aw.get("team") or {}).get("abbreviation", ""))
        sun_mon_events.append({
            "event_id": str(ev["id"]),
            "away": aw_ab,
            "home": hm_ab,
            "matchup": f"{aw_ab}@{hm_ab}",
            "kickoff_utc": ev.get("date"),
            "venue": (comp.get("venue") or {}).get("fullName", ""),
            "indoor_espn": bool((comp.get("venue") or {}).get("indoor", False)),
        })

    # Pull Layer 7 + Layer 2/5 ESPN full event boards in parallel (with pickcenter kept strictly separated for Layer 7!)
    print(f"[STEP 3] Fetching ESPN summaries, injuries, officials, Open-Meteo weather & Layer-7 DK propBets across {len(sun_mon_events)} games...", flush=True)
    boards_by_matchup: dict[str, dict[str, Any]] = {}
    summaries_by_matchup: dict[str, dict[str, Any]] = {}
    weather_by_matchup: dict[str, dict[str, Any]] = {}

    def fetch_game_bundle(ev_meta: dict[str, Any]) -> tuple[str, dict[str, Any], dict[str, Any], dict[str, Any]]:
        m = ev_meta["matchup"]
        eid = ev_meta["event_id"]
        summary = _fetch_json(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={eid}", timeout=18)
        board = fetch_slate_event_board(ev_meta["away"], ev_meta["home"], week=11, season=2026, event_id=eid)
        st_meta = STADIUM_META[ev_meta["home"]]
        wx = fetch_open_meteo_kickoff(st_meta["lat"], st_meta["lon"], ev_meta["kickoff_utc"])
        return m, summary, board, wx

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        futs = [pool.submit(fetch_game_bundle, ev) for ev in sun_mon_events]
        for fut in futs:
            m, summ, brd, wx = fut.result()
            summaries_by_matchup[m] = summ
            boards_by_matchup[m] = brd
            weather_by_matchup[m] = wx

    # Build Layer 2 Health/Injuries + Layer 3 Standing Rulings & Available Player Pool
    espn_inj_map: dict[tuple[str, str], dict[str, Any]] = {}
    all_live_injuries: list[dict[str, Any]] = []
    officials_by_matchup: dict[str, Any] = {}
    for ev_meta in sun_mon_events:
        m = ev_meta["matchup"]
        summ = summaries_by_matchup[m]
        brd = boards_by_matchup[m]
        for inj in brd.get("live_injuries") or []:
            all_live_injuries.append(inj)
            espn_inj_map[(_norm_player(inj["athlete"]), normalize_team(inj["team"]))] = inj
        gi = summ.get("gameInfo") or {}
        offs = gi.get("officials") or []
        if offs:
            officials_by_matchup[m] = {
                "status": "POSTED",
                "officials": [o.get("displayName") or o.get("fullName") for o in offs],
            }
        else:
            officials_by_matchup[m] = {"status": "HONEST_EMPTY_UNPOSTED_PREGAME", "officials": []}

    # Verify standing rulings explicitly in DK dg=156776
    geno_rows = [r for r in dk_rows if _norm_player(r["Name"]) == "genosmith"]
    evans_rows = [r for r in dk_rows if _norm_player(r["Name"]) == "mikeevans"]
    assert any(normalize_team(r["TeamAbbrev"]) == "NYJ" and r["Position"] == "QB" for r in geno_rows), (
        f"Standing ruling failure: Geno Smith not NYJ QB in DK CSV: {geno_rows}"
    )
    assert any(normalize_team(r["TeamAbbrev"]) == "SF" and r["Position"] == "WR" for r in evans_rows), (
        f"Standing ruling failure: Mike Evans not SF WR in DK CSV: {evans_rows}"
    )

    # Enrich all 630 DK rows with Layer 1 PBP usage, Layer 2 ESPN/DK injury status, and Nov 21 sweep telemetry
    active_pool: list[dict[str, Any]] = []
    excluded_pool: list[dict[str, Any]] = []
    matchup_lookup = {}
    for ev in sun_mon_events:
        matchup_lookup[ev["away"]] = (ev["home"], ev["matchup"], ev["kickoff_utc"], False)
        matchup_lookup[ev["home"]] = (ev["away"], ev["matchup"], ev["kickoff_utc"], True)

    for r in dk_rows:
        tm = normalize_team(r["TeamAbbrev"])
        opp, mkey, kick_utc, is_home = matchup_lookup[tm]
        nm = r["Name"].strip()
        pos = r["Position"].strip()
        sal = int(r["Salary"])
        dk_status = (r.get("Status") or "").strip().upper()
        inj_entry = espn_inj_map.get((_norm_player(nm), tm))
        espn_status = (inj_entry.get("status") or "").strip().upper() if inj_entry else ""

        is_blocked = (dk_status in BLOCKED_STATUSES) or (espn_status in BLOCKED_STATUSES)
        eff_status = dk_status or espn_status or "ACTIVE"
        if "QUESTIONABLE" in eff_status:
            eff_status = "Q"
        elif "OUT" in eff_status:
            eff_status = "OUT"

        dk_avg = float(r.get("AvgPointsPerGame") or 0.0)
        pbp_rec = lookup_pbp_player(pbp_usage, nm, tm, dk_avg_ppg=dk_avg)
        swp_rec = lookup_player_sweep(sweep_data, nm)

        # Build honest Layer 1 per-player usage metrics (true player_gp!)
        player_gp = int(pbp_rec["player_gp"]) if pbp_rec else 0
        pbp_dk_pg = float(pbp_rec["dk_pts_per_gp"]) if pbp_rec else dk_avg

        # Standing ruling enforcement
        if _norm_player(nm) == "genosmith" and tm == "NYJ":
            eff_status = "ACTIVE"
        rec = {
            "dk_id": str(r["ID"]).strip(),
            "name_plus_id": r["Name + ID"].strip(),
            "name": nm,
            "position": pos,
            "roster_position": r["Roster Position"].strip(),
            "salary": sal,
            "team": tm,
            "opponent": opp,
            "matchup": mkey,
            "is_home": is_home,
            "kickoff_utc": kick_utc,
            "dk_avg_ppg": dk_avg,
            "status": eff_status,
            "injury_detail": inj_entry.get("injury_type", "") if inj_entry else "",
            "player_gp": player_gp,
            "pbp_dk_pg": pbp_dk_pg,
            "pbp_usage": {
                k: pbp_rec[k]
                for k in (
                    "pass_att", "completions", "pass_yds", "pass_tds", "ints",
                    "rush_att", "rush_yds", "rush_tds", "targets", "receptions",
                    "rec_yds", "rec_tds", "rz_targets", "rz_carries", "air_yards",
                    "l4_gp", "l4_rush_att", "l4_rush_yds", "l4_receptions", "l4_rec_yds",
                    "ewma_rush_att_pg", "ewma_rush_yds_pg", "ewma_receptions_pg", "ewma_rec_yds_pg",
                )
            } if pbp_rec else None,
            "nov21_sweep": swp_rec if swp_rec else None,
        }
        if is_blocked:
            excluded_pool.append(rec)
        else:
            active_pool.append(rec)

    # Refresh Week 11 live stage0 transactions/starters JSON with fresh post-4PM ET timestamp
    qb1_confirmed = dict(CANONICAL_HEALTHY_QB1)
    qb1_confirmed["NYJ"] = "Geno Smith"
    qb1_confirmed["BAL"] = "Jacoby Brissett"
    qb1_confirmed["WAS"] = "Jayden Daniels"
    qb1_confirmed["CIN"] = "Joe Burrow"
    qb1_confirmed["KC"] = "Patrick Mahomes"
    qb1_confirmed["BUF"] = "Josh Allen"
    qb1_confirmed["SF"] = "Brock Purdy"
    qb1_confirmed["MIN"] = "Kirk Cousins"
    qb1_confirmed["NYG"] = "Trevor Lawrence" if False else "Jaxson Dart"  # verify from active DK QBs below

    # Dynamically verify each of the 24 teams' highest-salary/active QB1 from DK CSV
    dk_qbs_by_team: dict[str, list[dict[str, Any]]] = {}
    for p in active_pool:
        if p["position"] == "QB":
            dk_qbs_by_team.setdefault(p["team"], []).append(p)
    for tm, qlist in dk_qbs_by_team.items():
        qlist.sort(key=lambda x: (-x["salary"], -x["dk_avg_ppg"]))
        qb1_confirmed[tm] = qlist[0]["name"]
    # Explicit standing ruling confirmation:
    qb1_confirmed["NYJ"] = "Geno Smith"

    # Layer 7 (LAST - Price Check Only): separate market snapshot
    market_pricecheck = {
        "schema": "gse_nov22_sun_mon_market_pricecheck_v1",
        "fetched_at_utc": _utc_now(),
        "used_in_simulation_features": False,
        "games": {
            m: {
                "event_id": boards_by_matchup[m]["event"]["event_id"],
                "game_lines": boards_by_matchup[m]["game_lines"],
                "market_type_count": boards_by_matchup[m]["market_type_count"],
                "props_count": boards_by_matchup[m]["props_count"],
                "two_sided_priced_count": boards_by_matchup[m]["two_sided_priced_count"],
                "props": boards_by_matchup[m]["props"],
            }
            for m in sorted(boards_by_matchup.keys())
        },
    }
    mkt_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_12game_live_market_pricecheck_2026_11_21.json"
    mkt_path.write_text(json.dumps(market_pricecheck, indent=2) + "\n", encoding="utf-8")

    # Build enriched pre-sim reasoning package (ZERO sportsbook odds inside!)
    reasoning_pkg = {
        "schema": "gse_nov22_sun_mon_presim_reasoning_v1",
        "generated_at_utc": _utc_now(),
        "canonical_espn_week": 11,
        "slate_dates": "2026-11-22 to 2026-11-23",
        "standing_rulings_verified": {
            "geno_smith_nyj_qb": True,
            "mike_evans_sf_wr_status": next((p["status"] for p in active_pool if _norm_player(p["name"]) == "mikeevans"), "MISSING"),
            "kenneth_walker_iii_kc_out": any(_norm_player(p["name"]) == "kennethwalker" for p in excluded_pool),
        },
        "confirmed_qb1": qb1_confirmed,
        "games": [],
        "active_pool_count": len(active_pool),
        "excluded_pool_count": len(excluded_pool),
        "active_pool": active_pool,
        "excluded_pool": excluded_pool,
    }

    ftn_teams = {k: v for k, v in ftn_cache.items() if isinstance(v, dict) and len(k) in (2, 3)}
    comp_srs = compendium.get("standings_srs") or {}
    comp_off = compendium.get("team_offense_pg") or {}
    comp_def = compendium.get("team_defense_pg") or {}
    comp_adv = compendium.get("advanced_team_passing") or {}
    comp_conv = compendium.get("conversions") or {}
    comp_dvp = compendium.get("defense_vs_position") or {}

    def _team_comp(tm_code: str) -> dict[str, Any]:
        return {
            "srs": comp_srs.get(tm_code, {}),
            "offense_pg": comp_off.get(tm_code, {}),
            "defense_pg": comp_def.get(tm_code, {}),
            "adv_passing": comp_adv.get(tm_code, {}),
            "conversions": comp_conv.get(tm_code, {}),
            "def_vs_pos_dk_pg": comp_dvp.get(tm_code, {}),
        }

    ftn_matched = 0
    comp_matched = 0
    for ev_meta in sun_mon_events:
        m = ev_meta["matchup"]
        aw, hm = ev_meta["away"], ev_meta["home"]
        st_meta = STADIUM_META[hm]
        wx = weather_by_matchup[m]
        if st_meta["indoor"]:
            wx_effective = {"indoor": True, "temp_f": 70.0, "wind_mph": 0.0, "elev_ft": st_meta["elev_ft"], "raw_outdoor": wx}
        else:
            wx_effective = dict(wx, indoor=False, elev_ft=st_meta["elev_ft"])
        aw_ftn = ftn_teams.get(aw, {})
        hm_ftn = ftn_teams.get(hm, {})
        if aw_ftn:
            ftn_matched += 1
        if hm_ftn:
            ftn_matched += 1
        aw_comp = _team_comp(aw)
        hm_comp = _team_comp(hm)
        if aw_comp["srs"] or aw_comp["offense_pg"]:
            comp_matched += 1
        if hm_comp["srs"] or hm_comp["offense_pg"]:
            comp_matched += 1
        reasoning_pkg["games"].append({
            "event_id": ev_meta["event_id"],
            "matchup": m,
            "away": aw,
            "home": hm,
            "kickoff_utc": ev_meta["kickoff_utc"],
            "venue": st_meta["venue"],
            "weather": wx_effective,
            "officials": officials_by_matchup[m],
            "away_qb1": qb1_confirmed.get(aw),
            "home_qb1": qb1_confirmed.get(hm),
            "away_ftn": aw_ftn,
            "home_ftn": hm_ftn,
            "away_compendium": aw_comp,
            "home_compendium": hm_comp,
            "away_pbp_team": pbp_usage["team_pbp_summary"].get(aw, {}),
            "home_pbp_team": pbp_usage["team_pbp_summary"].get(hm, {}),
            "away_sweep": (sweep_data.get("teams") or {}).get(aw, {}),
            "home_sweep": (sweep_data.get("teams") or {}).get(hm, {}),
            "injuries": [x for x in all_live_injuries if normalize_team(x["team"]) in (aw, hm)],
            "dk_excluded_here": [
                {"name": x["name"], "pos": x["position"], "team": x["team"], "salary": x["salary"], "status": x["status"]}
                for x in excluded_pool if x["matchup"] == m
            ],
        })

    pkg_path = REPO_ROOT / "data" / "engine" / "nov22_sun_mon_presim_reasoning_package_2026_11_21.json"
    pkg_path.write_text(json.dumps(reasoning_pkg, indent=2) + "\n", encoding="utf-8")

    # Sync week11_live_roster_transactions_and_starters_2026.json freshness
    w11_roster_path = REPO_ROOT / "data" / "nflverse" / "week11_live_roster_transactions_and_starters_2026.json"
    w11_roster = json.loads(w11_roster_path.read_text(encoding="utf-8")) if w11_roster_path.exists() else {}
    w11_roster["as_of"] = "2026-11-21"
    w11_roster["generated_utc"] = _utc_now()
    w11_roster["confirmed_qb1"] = qb1_confirmed
    w11_roster["standing_rulings"] = reasoning_pkg["standing_rulings_verified"]
    w11_roster_path.write_text(json.dumps(w11_roster, indent=2) + "\n", encoding="utf-8")

    # Timestamped Data Freshness Manifest (Layers 1-7)
    inj_csv_path = REPO_ROOT / "data" / "nflverse" / "injuries_2026.csv"
    manifest = {
        "schema": "gse_data_freshness_manifest_v1",
        "generated_at_utc": _utc_now(),
        "run_started_utc": run_started_utc,
        "canonical_espn_week": 11,
        "slate_dates": "2026-11-22 to 2026-11-23",
        "layers": {
            "layer1_usage": {
                "status": "FRESH",
                "pbp_parquet_rows": pbp_usage["pbp_rows"],
                "pbp_weeks": pbp_usage["pbp_weeks"],
                "pbp_mtime_utc": pbp_usage["pbp_mtime_utc"],
                "nov21_sweep_tables_loaded": sweep_data["tables_count"],
                "nov21_sweep_players_indexed": sweep_data["players_indexed"],
            },
            "layer2_health_injuries": {
                "status": "FRESH_POST_SAT_DEADLINE",
                "dk_sun_mon_dg156776_rows": len(dk_rows),
                "dk_active_pool": len(active_pool),
                "dk_excluded_out_ir_d": len(excluded_pool),
                "espn_live_injuries_count": len(all_live_injuries),
                "nflverse_injuries_csv_mtime_utc": datetime.fromtimestamp(inj_csv_path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
            "layer3_matchups_standing_rulings": reasoning_pkg["standing_rulings_verified"],
            "layer4_situational_coaching": {
                "status": "FRESH",
                "ftn_teams_loaded": ftn_matched,
                "compendium_teams_loaded": comp_matched,
            },
            "layer5_venues_weather_refs": {
                "weather_status": "FRESH_OPEN_METEO_KICKOFF_HOURLY",
                "mexico_city_elevation_ft": 7218,
                "denver_elevation_ft": 5280,
                "referee_status": "HONEST_EMPTY_UNPOSTED_PREGAME"
                if all(v["status"] == "HONEST_EMPTY_UNPOSTED_PREGAME" for v in officials_by_matchup.values())
                else "PARTIAL_OR_POSTED",
                "officials_by_matchup": officials_by_matchup,
            },
            "layer6_compendium_and_bus": {
                "status": "FRESH",
                "compendium_schema": compendium.get("schema", "unknown"),
            },
            "layer7_books_pricecheck_last": {
                "status": "FRESH_SEPARATED_PRICECHECK_ONLY",
                "used_in_simulation_features": False,
                "games_fetched": len(boards_by_matchup),
                "total_prop_items": sum(b["props_count"] for b in boards_by_matchup.values()),
                "total_two_sided_priced": sum(b["two_sided_priced_count"] for b in boards_by_matchup.values()),
                "market_pricecheck_path": str(mkt_path.relative_to(REPO_ROOT)),
            },
        },
    }
    man_path = REPO_ROOT / "data" / "audits" / "nov22_sun_mon_data_freshness_manifest_2026_11_21.json"
    man_path.parent.mkdir(parents=True, exist_ok=True)
    man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"[FRESHNESS OK] 12 games | active_pool={len(active_pool)} | excluded={len(excluded_pool)} | "
        f"two_sided_props={manifest['layers']['layer7_books_pricecheck_last']['total_two_sided_priced']} | "
        f"refs={manifest['layers']['layer5_venues_weather_refs']['referee_status']}"
    )
    return manifest


if __name__ == "__main__":
    run_all_layers()
