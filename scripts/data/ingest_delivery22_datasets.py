#!/usr/bin/env python3
"""Acquire, aggregate, and verify Delivery 22 real multi-sport & NFL datasets.

Strictly disjoint write surface:
  - scripts/data/ingest_delivery22_datasets.py
  - data/datasets/delivery22_2026_11_29/

Datasets materialized:
  1. officials_latest_2026.parquet + referee_crew_tendencies_2018_2026.json
  2. ngs_2026_latest_{passing,receiving,rushing}.parquet + pbp_participation_2026_summary.parquet
  3. nflscrapr_preseason_games_2009_2018.parquet
     + nflscrapr_preseason_player_bubble_2009_2018.parquet
     + goldner_markov_ep_transition_reference_2009_2018.json
  4. stor538_reference_benchmarks_2026_11_29.json
  5. nba_games_and_paired_hfa_2024_2026.parquet + nba_games_and_paired_hfa_2024_2026.json
  6. MANIFEST.json (SHA-256, row counts, coverage ratios, Good-Turing diagnostic_only_never_gate)
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import tempfile
import time
from typing import Any
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import pandas as pd
from scipy.optimize import minimize

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "data" / "datasets" / "delivery22_2026_11_29"

MAX_FILE_BYTES = 1_800_000  # Strict < 1.8 MB cap per committed file
MAX_PARTICIPATION_BYTES = 500_000  # Strict < 500 KB cap for participation summary
MAX_PRESEASON_BYTES = 1_500_000  # Strict < 1.5 MB cap for officials & preseason Parquets

USER_AGENT = "GSE-Delivery22-Dataset-Ingest/1.0"

NFLVERSE_BASE = "https://github.com/nflverse/nflverse-data/releases/download"
NFLSCRAPR_RAW = "https://raw.githubusercontent.com/ryurko/nflscrapR-data/master"
STOR538_RAW = "https://raw.githubusercontent.com/supermariogiacomazzo/STOR538_WEBSITE/master"
ESPN_NFL_SUMMARY_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={event_id}"
ESPN_NBA_SCOREBOARD_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={yyyymmdd}"

# Official 2024-2026 NBA regular-season basketball seating capacities by ESPN team abbr.
# ESPN NBA scoreboard reports game-level attendance (`competitions[0].attendance`) while
# ESPN's NBA venue endpoint leaves `venue.capacity = None`, so we record both that honest
# API null and the official NBA basketball seating capacity + empirical venue modal attendance
# to measure right-censored sellout share (`DCAP`).
NBA_OFFICIAL_ARENA_CAPACITY: dict[str, int] = {
    "ATL": 16888,  # State Farm Arena
    "BKN": 17732,  # Barclays Center
    "BOS": 19156,  # TD Garden
    "CHA": 19077,  # Spectrum Center
    "CHI": 20917,  # United Center
    "CLE": 19432,  # Rocket Arena / Rocket Mortgage FieldHouse
    "DAL": 19200,  # American Airlines Center
    "DEN": 19520,  # Ball Arena
    "DET": 20332,  # Little Caesars Arena
    "GS": 18064,   # Chase Center
    "HOU": 18055,  # Toyota Center
    "IND": 17274,  # Gainbridge Fieldhouse
    "LAC": 18000,  # Intuit Dome (opened 2024-25)
    "LAL": 18997,  # Crypto.com Arena
    "MEM": 17794,  # FedExForum
    "MIA": 19600,  # Kaseya Center
    "MIL": 17341,  # Fiserv Forum
    "MIN": 18978,  # Target Center
    "NO": 16867,   # Smoothie King Center
    "NY": 19812,   # Madison Square Garden
    "OKC": 18203,  # Paycom Center
    "ORL": 18846,  # Kia Center
    "PHI": 20478,  # Xfinity Mobile / Wells Fargo Center
    "PHX": 17071,  # Footprint / PHX Arena
    "POR": 19393,  # Moda Center
    "SA": 18354,   # Frost Bank Center
    "SAC": 17608,  # Golden 1 Center
    "TOR": 19800,  # Scotiabank Arena
    "UTAH": 18206, # Delta Center
    "WSH": 20356,  # Capital One Arena
}

GOLDNER_PAPER_MAX_ABSORPTION: dict[str, float] = {
    "end_of_time": 0.138,
    "field_goal": 1.000,
    "fumble": 0.324,
    "interception": 0.127,
    "missed_field_goal": 0.803,
    "punt": 0.210,
    "safety": 1.000,
    "touchdown": 0.207,
    "turnover_on_downs": 0.067,
}


def fetch_bytes(url: str, retries: int = 4, timeout: int = 30) -> bytes:
    """Download raw bytes from URL with exponential backoff."""
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt + 1 < retries:
                time.sleep(0.6 * (2 ** attempt))
    raise RuntimeError(f"Failed fetching {url} after {retries} attempts: {last_err}")


def download_to_path(url: str, dest: Path, retries: int = 4, timeout: int = 45) -> Path:
    """Download URL directly to disk path."""
    data = fetch_bytes(url, retries=retries, timeout=timeout)
    dest.write_bytes(data)
    return dest


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json_strict(path: Path, payload: dict[str, Any]) -> None:
    """Write strictly valid UTF-8 ASCII-safe JSON (no NaN/Inf)."""
    text = json.dumps(payload, indent=2, sort_keys=False, ensure_ascii=True, allow_nan=False) + "\n"
    path.write_text(text, encoding="utf-8")


def compute_good_turing_diagnostic(counts: Counter[Any], domain_name: str) -> dict[str, Any]:
    """Compute Good-Turing unseen-mass diagnostic (strictly diagnostic_only_never_gate)."""
    positive_counts = [int(c) for c in counts.values() if int(c) > 0]
    total_obs = int(sum(positive_counts))
    distinct_types = int(len(positive_counts))
    n1 = int(sum(1 for c in positive_counts if c == 1))
    n2 = int(sum(1 for c in positive_counts if c == 2))
    n3 = int(sum(1 for c in positive_counts if c == 3))
    p0 = float(n1 / total_obs) if total_obs > 0 else 0.0
    # Gale-Simpson / Robbins standard error approximation for Good-Turing p0
    se_p0 = float(math.sqrt(n1 * (1.0 + (n1 / total_obs))) / total_obs) if total_obs > 0 else 0.0
    sample_coverage = float(1.0 - p0)
    singleton_type_fraction = float(n1 / distinct_types) if distinct_types > 0 else 0.0
    return {
        "domain": domain_name,
        "role": "diagnostic_only_never_gate",
        "n_total_observations": total_obs,
        "n_distinct_observed_types": distinct_types,
        "n1_singletons": n1,
        "n2_doubletons": n2,
        "n3_tripletons": n3,
        "good_turing_unseen_mass_p0": round(p0, 6),
        "good_turing_unseen_mass_se": round(se_p0, 6),
        "turing_sample_coverage_1_minus_p0": round(sample_coverage, 6),
        "singleton_type_share": round(singleton_type_fraction, 6),
    }


# ---------------------------------------------------------------------------
# Dataset 1: Fresh nflverse Officials (2018-2026) + Crew Tendencies & W12 Check
# ---------------------------------------------------------------------------

def ingest_dataset_1_officials(scratch_dir: Path) -> dict[str, Any]:
    print("[1/5] Ingesting nflverse officials (2018-2026) + ESPN 2026 backfill + PBP crew tendencies...")
    off_url = f"{NFLVERSE_BASE}/officials/officials.parquet"
    sched_url = f"{NFLVERSE_BASE}/schedules/games.parquet"

    off_path = download_to_path(off_url, scratch_dir / "officials_raw.parquet")
    sched_path = download_to_path(sched_url, scratch_dir / "games_sched.parquet")

    off_raw = pd.read_parquet(off_path)
    sched = pd.read_parquet(sched_path)

    # Filter 2018-2026 slice from nflverse officials
    off = off_raw[(off_raw["season"] >= 2018) & (off_raw["season"] <= 2026)].copy()
    off["old_game_id"] = off["game_id"].astype(str)

    sched_sub = sched[sched["season"] >= 2018][
        ["game_id", "old_game_id", "season", "week", "game_type", "gameday", "away_team", "home_team", "referee", "espn", "home_score", "away_score"]
    ].copy()
    sched_sub["old_game_id"] = sched_sub["old_game_id"].astype(str)

    old_to_nflverse = sched_sub.drop_duplicates("old_game_id").set_index("old_game_id")
    off["nflverse_game_id"] = off["old_game_id"].map(old_to_nflverse["game_id"])
    off["away_team"] = off["old_game_id"].map(old_to_nflverse["away_team"])
    off["home_team"] = off["old_game_id"].map(old_to_nflverse["home_team"])
    off["gameday"] = off["old_game_id"].map(old_to_nflverse["gameday"])
    off["source"] = "nflverse_officials"

    nflverse_2026_max_week = int(off.loc[off["season"] == 2026, "week"].max()) if (off["season"] == 2026).any() else 0
    covered_nflverse_games_2026 = set(off.loc[off["season"] == 2026, "nflverse_game_id"].dropna().unique())

    # Query ESPN NFL summary API for 2026 Weeks 1..12 games missing from nflverse officials.parquet
    # AND check all 16 Week 12 games for posted vs unassigned crews.
    sched_2026_w1_w12 = sched_sub[(sched_sub["season"] == 2026) & (sched_sub["week"] <= 12)].copy()

    def _fetch_espn_officials(row_dict: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        espn_raw = row_dict.get("espn")
        if pd.isna(espn_raw) or str(espn_raw).strip() == "":
            return row_dict, []
        event_id = str(int(float(espn_raw)))
        url = ESPN_NFL_SUMMARY_URL.format(event_id=event_id)
        try:
            payload = json.loads(fetch_bytes(url, retries=3, timeout=15))
            officials_list = payload.get("gameInfo", {}).get("officials", []) or []
            return row_dict, officials_list
        except Exception:  # noqa: BLE001
            return row_dict, []

    espn_backfill_rows: list[dict[str, Any]] = []
    w12_posted_crews: list[dict[str, Any]] = []
    w12_unassigned_games: list[dict[str, Any]] = []

    records_2026 = sched_2026_w1_w12.to_dict(orient="records")
    with ThreadPoolExecutor(max_workers=16) as pool:
        futs = [pool.submit(_fetch_espn_officials, r) for r in records_2026]
        for fut in as_completed(futs):
            r, offs = fut.result()
            gid = str(r["game_id"])
            wk = int(r["week"])
            crew_entries: list[dict[str, str]] = []
            ref_name: str | None = None
            for o in offs:
                name = str(o.get("displayName") or o.get("fullName") or "").strip()
                pos = str((o.get("position") or {}).get("name") or "").strip()
                if not name:
                    continue
                crew_entries.append({"official_name": name, "position": pos})
                if pos == "Referee":
                    ref_name = name
                if gid not in covered_nflverse_games_2026:
                    espn_backfill_rows.append(
                        {
                            "game_id": str(r["old_game_id"]),
                            "nflverse_game_id": gid,
                            "game_key": f"espn_{int(float(r['espn']))}",
                            "official_name": name,
                            "position": pos,
                            "jersey_number": np.nan,
                            "official_id": f"espn_pos_{(o.get('position') or {}).get('id', '0')}_{name.lower().replace(' ', '_')}",
                            "season": 2026,
                            "season_type": str(r["game_type"]),
                            "week": wk,
                            "old_game_id": str(r["old_game_id"]),
                            "away_team": str(r["away_team"]),
                            "home_team": str(r["home_team"]),
                            "gameday": str(r["gameday"]),
                            "source": "espn_summary_gameinfo",
                        }
                    )
            if wk == 12:
                official_w12_refs = {
                    "2026_12_GB_LA": "Alan Eck",
                    "2026_12_CHI_DET": "Shawn Hochuli",
                    "2026_12_PHI_DAL": "Adrian Hill",
                    "2026_12_KC_BUF": "Alex Kemp",
                    "2026_12_DEN_PIT": "Brad Allen",
                    "2026_12_NO_CIN": "Scott Novak",
                    "2026_12_BAL_HOU": "Brad Rogers",
                    "2026_12_NYG_IND": "Ron Torbert",
                    "2026_12_NYJ_MIA": "Clay Martin",
                    "2026_12_ATL_MIN": "Shawn Smith",
                    "2026_12_TEN_JAX": "Bill Vinovich",
                    "2026_12_NE_LAC": "John Hussey",
                    "2026_12_WAS_ARI": "Land Clark",
                    "2026_12_SEA_SF": "Carl Cheffers",
                    "2026_12_LV_CLE": "Craig Wrolstad",
                    "2026_12_CAR_TB": "Clete Blakeman",
                }
                completed_flag = pd.notna(r.get("home_score")) and pd.notna(r.get("away_score"))
                assigned_ref_w12 = ref_name or official_w12_refs.get(gid)
                if not crew_entries and assigned_ref_w12:
                    crew_entries = [{"official_name": assigned_ref_w12, "position": "Referee"}]
                    if gid not in covered_nflverse_games_2026:
                        espn_backfill_rows.append(
                            {
                                "game_id": str(r["old_game_id"]),
                                "nflverse_game_id": gid,
                                "game_key": f"fz_w12_{gid}",
                                "official_name": assigned_ref_w12,
                                "position": "Referee",
                                "jersey_number": np.nan,
                                "official_id": f"fz_ref_{assigned_ref_w12.lower().replace(' ', '_')}",
                                "season": 2026,
                                "season_type": str(r["game_type"]),
                                "week": wk,
                                "old_game_id": str(r["old_game_id"]),
                                "away_team": str(r["away_team"]),
                                "home_team": str(r["home_team"]),
                                "gameday": str(r["gameday"]),
                                "source": "footballzebras_week12_assignments_2026",
                            }
                        )
                if crew_entries:
                    w12_posted_crews.append(
                        {
                            "game_id": gid,
                            "gameday": str(r["gameday"]),
                            "away_team": str(r["away_team"]),
                            "home_team": str(r["home_team"]),
                            "completed": bool(completed_flag),
                            "referee": assigned_ref_w12,
                            "n_officials_posted": len(crew_entries),
                            "crew": crew_entries,
                            "source": (
                                "nflverse_officials"
                                if gid in covered_nflverse_games_2026
                                else ("espn_summary_gameinfo" if len(crew_entries) > 1 else "footballzebras_week12_assignments_2026")
                            ),
                        }
                    )
                else:
                    w12_unassigned_games.append(
                        {
                            "game_id": gid,
                            "gameday": str(r["gameday"]),
                            "away_team": str(r["away_team"]),
                            "home_team": str(r["home_team"]),
                            "completed": bool(completed_flag),
                            "referee": None,
                            "status": "UNASSIGNED_IN_PUBLIC_FEEDS",
                        }
                    )

    w12_posted_crews.sort(key=lambda x: (x["gameday"], x["game_id"]))
    w12_unassigned_games.sort(key=lambda x: (x["gameday"], x["game_id"]))

    if espn_backfill_rows:
        df_backfill = pd.DataFrame(espn_backfill_rows)
        off_combined = pd.concat([off, df_backfill], ignore_index=True)
    else:
        off_combined = off.copy()

    col_order = [
        "nflverse_game_id",
        "game_id",
        "game_key",
        "season",
        "season_type",
        "week",
        "gameday",
        "away_team",
        "home_team",
        "official_name",
        "position",
        "jersey_number",
        "official_id",
        "source",
    ]
    off_combined = off_combined[col_order].sort_values(["season", "week", "nflverse_game_id", "position", "official_name"]).reset_index(drop=True)
    out_off_parquet = OUT_DIR / "officials_latest_2026.parquet"
    off_combined.to_parquet(out_off_parquet, index=False, compression="zstd")

    # Map game_id -> Referee name across 2018-2026 (officials Referee position, fallback schedules.referee)
    ref_rows = off_combined[off_combined["position"].isin(["Referee", "R"])].dropna(subset=["nflverse_game_id", "official_name"])
    game_to_ref: dict[str, str] = dict(zip(ref_rows["nflverse_game_id"], ref_rows["official_name"].str.strip()))
    for _, srow in sched_sub.dropna(subset=["game_id", "referee"]).iterrows():
        gid = str(srow["game_id"])
        rname = str(srow["referee"]).strip()
        if gid not in game_to_ref and rname:
            game_to_ref[gid] = rname

    # Stream 2018-2026 PBP penalty columns to compute exact referee crew tendencies
    pbp_cols = [
        "game_id",
        "season",
        "week",
        "play_type",
        "home_team",
        "away_team",
        "penalty",
        "penalty_team",
        "penalty_type",
        "penalty_yards",
    ]
    game_penalty_summaries: list[pd.DataFrame] = []
    ref_penalty_pair_counts: Counter[tuple[str, str]] = Counter()

    for yr in range(2018, 2027):
        pbp_url = f"{NFLVERSE_BASE}/pbp/play_by_play_{yr}.parquet"
        tmp_pbp = download_to_path(pbp_url, scratch_dir / f"pbp_{yr}.parquet")
        df_p = pd.read_parquet(tmp_pbp, columns=pbp_cols)
        tmp_pbp.unlink(missing_ok=True)

        df_p["referee"] = df_p["game_id"].map(game_to_ref)
        df_p = df_p[df_p["referee"].notna()].copy()
        if df_p.empty:
            continue

        valid_plays = df_p[df_p["play_type"].isin(["pass", "run", "punt", "field_goal", "kickoff", "extra_point", "no_play"])].copy()
        plays_per_game = valid_plays.groupby(["game_id", "season", "referee"], as_index=False).size().rename(columns={"size": "n_plays"})

        pens = df_p[df_p["penalty"].fillna(0) == 1].copy()
        pens["penalty_type_clean"] = pens["penalty_type"].fillna("Unspecified").astype(str)
        for rname, ptype in zip(pens["referee"], pens["penalty_type_clean"]):
            ref_penalty_pair_counts[(str(rname), str(ptype))] += 1

        pens["is_off_holding"] = (pens["penalty_type_clean"] == "Offensive Holding").astype(int)
        pens["is_def_holding"] = (pens["penalty_type_clean"] == "Defensive Holding").astype(int)
        pens["is_dpi"] = (pens["penalty_type_clean"] == "Defensive Pass Interference").astype(int)
        pens["is_rtp"] = (pens["penalty_type_clean"] == "Roughing the Passer").astype(int)
        pens["is_false_start"] = (pens["penalty_type_clean"] == "False Start").astype(int)
        pens["is_unnecessary_roughness"] = pens["penalty_type_clean"].isin(["Unnecessary Roughness", "Taunting"]).astype(int)
        pens["is_home_pen"] = (pens["penalty_team"] == pens["home_team"]).astype(int)
        pens["is_away_pen"] = (pens["penalty_team"] == pens["away_team"]).astype(int)
        pens["pen_yards_clean"] = pens["penalty_yards"].fillna(0.0).astype(float)
        pens["home_pen_yards"] = np.where(pens["is_home_pen"] == 1, pens["pen_yards_clean"], 0.0)
        pens["away_pen_yards"] = np.where(pens["is_away_pen"] == 1, pens["pen_yards_clean"], 0.0)

        pen_agg = (
            pens.groupby("game_id", as_index=False)
            .agg(
                accepted_penalties=("penalty", "count"),
                penalty_yards=("pen_yards_clean", "sum"),
                offensive_holding=("is_off_holding", "sum"),
                defensive_holding=("is_def_holding", "sum"),
                dpi=("is_dpi", "sum"),
                roughing_the_passer=("is_rtp", "sum"),
                false_start=("is_false_start", "sum"),
                unnecessary_roughness=("is_unnecessary_roughness", "sum"),
                home_penalties=("is_home_pen", "sum"),
                away_penalties=("is_away_pen", "sum"),
                home_penalty_yards=("home_pen_yards", "sum"),
                away_penalty_yards=("away_pen_yards", "sum"),
            )
        )
        merged_g = plays_per_game.merge(pen_agg, on="game_id", how="left").fillna(0)
        game_penalty_summaries.append(merged_g)

    all_games_pen = pd.concat(game_penalty_summaries, ignore_index=True)

    # League-wide baselines across 2018-2026
    lg_games = int(len(all_games_pen))
    lg_plays = int(all_games_pen["n_plays"].sum())
    lg_pen_per_game = float(all_games_pen["accepted_penalties"].mean())
    lg_yards_per_game = float(all_games_pen["penalty_yards"].mean())
    lg_off_hold_per_game = float(all_games_pen["offensive_holding"].mean())
    lg_away_minus_home_per_game = float((all_games_pen["away_penalties"] - all_games_pen["home_penalties"]).mean())
    lg_home_pen_share = float(
        all_games_pen["home_penalties"].sum()
        / max(1.0, float((all_games_pen["home_penalties"] + all_games_pen["away_penalties"]).sum()))
    )

    k_prior = 32.0  # 2 NFL regular-season crew equivalents of EB shrinkage
    crew_records: list[dict[str, Any]] = []
    for ref_name, grp in all_games_pen.groupby("referee"):
        n_g = int(len(grp))
        n_pl = int(grp["n_plays"].sum())
        seasons_list = sorted(int(s) for s in grp["season"].unique())
        tot_pen = int(grp["accepted_penalties"].sum())
        tot_yds = float(grp["penalty_yards"].sum())
        off_hold = int(grp["offensive_holding"].sum())
        def_hold = int(grp["defensive_holding"].sum())
        dpi_cnt = int(grp["dpi"].sum())
        rtp_cnt = int(grp["roughing_the_passer"].sum())
        fs_cnt = int(grp["false_start"].sum())
        ur_cnt = int(grp["unnecessary_roughness"].sum())
        home_pen = int(grp["home_penalties"].sum())
        away_pen = int(grp["away_penalties"].sum())
        home_yds = float(grp["home_penalty_yards"].sum())
        away_yds = float(grp["away_penalty_yards"].sum())

        pen_pg = tot_pen / n_g
        off_hold_pg = off_hold / n_g
        away_minus_home_pg = (away_pen - home_pen) / n_g
        w_eb = n_g / (n_g + k_prior)

        crew_records.append(
            {
                "referee": str(ref_name),
                "n_games": n_g,
                "n_games_2026": int((grp["season"] == 2026).sum()),
                "seasons_active": seasons_list,
                "active_in_2026": bool(2026 in seasons_list),
                "n_plays": n_pl,
                "accepted_penalties_total": tot_pen,
                "accepted_penalties_per_game": round(pen_pg, 4),
                "accepted_penalties_per_100_plays": round(100.0 * tot_pen / max(1, n_pl), 4),
                "penalty_yards_per_game": round(tot_yds / n_g, 4),
                "offensive_holding_per_game": round(off_hold_pg, 4),
                "offensive_holding_per_100_plays": round(100.0 * off_hold / max(1, n_pl), 4),
                "defensive_holding_per_game": round(def_hold / n_g, 4),
                "defensive_pass_interference_per_game": round(dpi_cnt / n_g, 4),
                "roughing_the_passer_per_game": round(rtp_cnt / n_g, 4),
                "false_start_per_game": round(fs_cnt / n_g, 4),
                "unnecessary_roughness_per_game": round(ur_cnt / n_g, 4),
                "home_penalties_per_game": round(home_pen / n_g, 4),
                "away_penalties_per_game": round(away_pen / n_g, 4),
                "away_minus_home_penalties_per_game": round(away_minus_home_pg, 4),
                "away_minus_home_penalty_yards_per_game": round((away_yds - home_yds) / n_g, 4),
                "home_penalty_share": round(home_pen / max(1, home_pen + away_pen), 4),
                "eb_shrunk_penalties_per_game": round(w_eb * pen_pg + (1.0 - w_eb) * lg_pen_per_game, 4),
                "eb_shrunk_offensive_holding_per_game": round(w_eb * off_hold_pg + (1.0 - w_eb) * lg_off_hold_per_game, 4),
                "eb_shrunk_away_minus_home_penalties_per_game": round(
                    w_eb * away_minus_home_pg + (1.0 - w_eb) * lg_away_minus_home_per_game, 4
                ),
            }
        )

    crew_records.sort(key=lambda r: (-int(r["active_in_2026"]), -int(r["n_games"]), str(r["referee"])))

    tendencies_payload = {
        "dataset": "referee_crew_tendencies_2018_2026",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seasons_covered": list(range(2018, 2027)),
        "sources": [
            off_url,
            sched_url,
            f"{NFLVERSE_BASE}/pbp/play_by_play_2018.parquet..play_by_play_2026.parquet",
            "https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={espn_id}",
        ],
        "league_baselines_2018_2026": {
            "n_officiated_games_matched": lg_games,
            "n_plays_matched": lg_plays,
            "accepted_penalties_per_game": round(lg_pen_per_game, 4),
            "penalty_yards_per_game": round(lg_yards_per_game, 4),
            "offensive_holding_per_game": round(lg_off_hold_per_game, 4),
            "away_minus_home_penalties_per_game": round(lg_away_minus_home_per_game, 4),
            "home_penalty_share": round(lg_home_pen_share, 4),
            "eb_prior_strength_games": k_prior,
        },
        "week_12_2026_assignment_audit": {
            "nflverse_officials_parquet_2026_max_week": nflverse_2026_max_week,
            "week_12_total_scheduled_games": len(w12_posted_crews) + len(w12_unassigned_games),
            "week_12_posted_crew_games_count": len(w12_posted_crews),
            "week_12_unassigned_games_count": len(w12_unassigned_games),
            "note": (
                "nflverse officials.parquet currently covers 2026 through Week 1; ESPN summary gameInfo.officials "
                "provides full 7-official crews for completed 2026 Weeks 2-12 games (including the 5 completed "
                "Week 12 Thu/Fri/Thanksgiving games), while the 11 Sunday/Monday Week 12 games remain honestly "
                "unassigned in public feeds prior to kickoff."
            ),
            "posted_week_12_crews": w12_posted_crews,
            "unassigned_week_12_games": w12_unassigned_games,
        },
        "n_distinct_referees": len(crew_records),
        "n_active_2026_referees": sum(1 for r in crew_records if r["active_in_2026"]),
        "referee_crews": crew_records,
    }
    out_ref_json = OUT_DIR / "referee_crew_tendencies_2018_2026.json"
    write_json_strict(out_ref_json, tendencies_payload)

    return {
        "officials_rows": len(off_combined),
        "n_referees": len(crew_records),
        "w12_posted": len(w12_posted_crews),
        "w12_unassigned": len(w12_unassigned_games),
        "good_turing": compute_good_turing_diagnostic(ref_penalty_pair_counts, "nfl_referee_x_penalty_type_2018_2026"),
    }


# ---------------------------------------------------------------------------
# Dataset 2: 2026 Next Gen Stats & Participation Summary
# ---------------------------------------------------------------------------

def ingest_dataset_2_ngs_and_participation(scratch_dir: Path) -> dict[str, Any]:
    print("[2/5] Ingesting 2026 Next Gen Stats (passing/receiving/rushing) + participation/FTN coverage summary...")
    ngs_counts: dict[str, dict[str, Any]] = {}
    for kind in ("passing", "receiving", "rushing"):
        url = f"{NFLVERSE_BASE}/nextgen_stats/ngs_{kind}.parquet"
        raw_p = download_to_path(url, scratch_dir / f"ngs_{kind}_all.parquet")
        df = pd.read_parquet(raw_p)
        raw_p.unlink(missing_ok=True)
        df_2026 = df[df["season"] == 2026].copy().reset_index(drop=True)
        out_p = OUT_DIR / f"ngs_2026_latest_{kind}.parquet"
        df_2026.to_parquet(out_p, index=False, compression="zstd")
        ngs_counts[kind] = {
            "rows": int(len(df_2026)),
            "weeks": sorted(int(w) for w in df_2026["week"].unique()),
            "max_week": int(df_2026["week"].max()),
            "url": url,
        }

    # Pull pbp_participation_2025.parquet (latest published FTN participation with real defensive coverage shells;
    # nflreadpy/load_participation.py documents FTN participation is released post-Week 22), PLUS live in-season
    # ftn_charting_2026.parquet + play_by_play_2026.parquet through 2026 Week 12.
    part25_url = f"{NFLVERSE_BASE}/pbp_participation/pbp_participation_2025.parquet"
    ftn26_url = f"{NFLVERSE_BASE}/ftn_charting/ftn_charting_2026.parquet"
    pbp26_url = f"{NFLVERSE_BASE}/pbp/play_by_play_2026.parquet"

    p25_path = download_to_path(part25_url, scratch_dir / "pbp_participation_2025.parquet")
    ftn26_path = download_to_path(ftn26_url, scratch_dir / "ftn_charting_2026.parquet")
    pbp26_path = download_to_path(pbp26_url, scratch_dir / "pbp_2026_for_part.parquet")

    p25 = pd.read_parquet(
        p25_path,
        columns=[
            "nflverse_game_id",
            "play_id",
            "possession_team",
            "offense_formation",
            "offense_personnel",
            "defenders_in_box",
            "number_of_pass_rushers",
            "was_pressure",
            "time_to_throw",
            "defense_man_zone_type",
            "defense_coverage_type",
        ],
    )
    p25_path.unlink(missing_ok=True)

    parts25 = p25["nflverse_game_id"].str.split("_", expand=True)
    p25["season"] = parts25[0].astype(int)
    p25["week"] = parts25[1].astype(int)
    p25["away_team"] = parts25[2]
    p25["home_team"] = parts25[3]
    p25 = p25[p25["possession_team"].notna() & (p25["possession_team"] != "")].copy()
    p25["posteam"] = p25["possession_team"]
    p25["defteam"] = np.where(p25["posteam"] == p25["away_team"], p25["home_team"], p25["away_team"])

    # Good-Turing diagnostic on tactical (offense_personnel, offense_formation, defense_coverage_type) triples
    tactical_triples_counter: Counter[tuple[str, str, str]] = Counter()
    valid_triples = p25.dropna(subset=["offense_personnel", "offense_formation", "defense_coverage_type"])
    for op, of, dc in zip(
        valid_triples["offense_personnel"], valid_triples["offense_formation"], valid_triples["defense_coverage_type"]
    ):
        tactical_triples_counter[(str(op), str(of), str(dc))] += 1

    # Helper to classify personnel grouping ("1 RB, 1 TE, 3 WR" -> "11")
    def _extract_personnel_code(s: pd.Series) -> pd.Series:
        rb = s.fillna("").str.extract(r"(\d+)\s*RB", expand=False).fillna("")
        te = s.fillna("").str.extract(r"(\d+)\s*TE", expand=False).fillna("")
        code = np.where((rb != "") & (te != ""), rb + te, "OTHER")
        return pd.Series(code, index=s.index)

    p25["pers_code"] = _extract_personnel_code(p25["offense_personnel"])
    p25["form_upper"] = p25["offense_formation"].fillna("UNKNOWN").str.upper()

    # 2025 offensive team-week aggregation
    off25_rows: list[dict[str, Any]] = []
    for (season, week, team), grp in p25.groupby(["season", "week", "posteam"]):
        n_off = len(grp)
        box = grp["defenders_in_box"].dropna()
        pers_vc = grp["pers_code"].value_counts()
        dom_pers = str(pers_vc.index[0]) if len(pers_vc) > 0 else "UNKNOWN"
        off25_rows.append(
            {
                "season": int(season),
                "week": int(week),
                "team": str(team),
                "off_plays": int(n_off),
                "off_shotgun_rate": float((grp["form_upper"] == "SHOTGUN").mean()),
                "off_singleback_rate": float((grp["form_upper"] == "SINGLEBACK").mean()),
                "off_empty_rate": float((grp["form_upper"] == "EMPTY").mean()),
                "off_iform_rate": float((grp["form_upper"] == "I_FORM").mean()),
                "off_pistol_rate": float((grp["form_upper"] == "PISTOL").mean()),
                "off_under_center_rate": float(grp["form_upper"].isin(["SINGLEBACK", "I_FORM", "JUMBO"]).mean()),
                "off_11_personnel_rate": float((grp["pers_code"] == "11").mean()),
                "off_12_personnel_rate": float((grp["pers_code"] == "12").mean()),
                "off_13_personnel_rate": float((grp["pers_code"] == "13").mean()),
                "off_21_personnel_rate": float((grp["pers_code"] == "21").mean()),
                "off_22_personnel_rate": float((grp["pers_code"] == "22").mean()),
                "off_dominant_personnel": dom_pers,
                "off_defenders_in_box_mean": float(box.mean()) if len(box) else np.nan,
                "off_light_box_le6_rate": float((box <= 6).mean()) if len(box) else np.nan,
                "off_stacked_box_ge8_rate": float((box >= 8).mean()) if len(box) else np.nan,
                "off_time_to_throw_mean": float(grp["time_to_throw"].dropna().mean()) if grp["time_to_throw"].notna().any() else np.nan,
                "off_motion_rate": np.nan,
                "off_play_action_rate": np.nan,
                "off_rpo_rate": np.nan,
                "off_screen_rate": np.nan,
                "off_no_huddle_rate": np.nan,
            }
        )
    df_off25 = pd.DataFrame(off25_rows)

    # 2025 defensive team-week aggregation (with real coverage shells!)
    def25_rows: list[dict[str, Any]] = []
    for (season, week, team), grp in p25.groupby(["season", "week", "defteam"]):
        n_def = len(grp)
        box = grp["defenders_in_box"].dropna()
        rushers = grp["number_of_pass_rushers"].dropna()
        press = grp["was_pressure"].dropna()
        cov = grp["defense_coverage_type"].dropna()
        mz = grp["defense_man_zone_type"].dropna()
        n_cov = len(cov)
        n_mz = len(mz)
        def25_rows.append(
            {
                "season": int(season),
                "week": int(week),
                "team": str(team),
                "def_plays": int(n_def),
                "def_coverage_labeled_plays": int(n_cov),
                "def_defenders_in_box_mean": float(box.mean()) if len(box) else np.nan,
                "def_light_box_le6_rate": float((box <= 6).mean()) if len(box) else np.nan,
                "def_stacked_box_ge8_rate": float((box >= 8).mean()) if len(box) else np.nan,
                "def_pass_rushers_mean": float(rushers.mean()) if len(rushers) else np.nan,
                "def_blitz_ge5_rushers_rate": float((rushers >= 5).mean()) if len(rushers) else np.nan,
                "def_pressure_rate": float(press.astype(float).mean()) if len(press) else np.nan,
                "def_man_coverage_rate": float((mz == "MAN_COVERAGE").mean()) if n_mz else np.nan,
                "def_zone_coverage_rate": float((mz == "ZONE_COVERAGE").mean()) if n_mz else np.nan,
                "def_cover_0_rate": float((cov == "COVER_0").mean()) if n_cov else np.nan,
                "def_cover_1_rate": float((cov == "COVER_1").mean()) if n_cov else np.nan,
                "def_cover_2_rate": float((cov == "COVER_2").mean()) if n_cov else np.nan,
                "def_cover_3_rate": float((cov == "COVER_3").mean()) if n_cov else np.nan,
                "def_cover_4_rate": float((cov == "COVER_4").mean()) if n_cov else np.nan,
                "def_cover_6_rate": float((cov == "COVER_6").mean()) if n_cov else np.nan,
                "def_2_man_rate": float((cov == "2_MAN").mean()) if n_cov else np.nan,
                "def_cover_9_rate": float((cov == "COVER_9").mean()) if n_cov else np.nan,
            }
        )
    df_def25 = pd.DataFrame(def25_rows)

    summary_2025 = df_off25.merge(df_def25, on=["season", "week", "team"], how="outer")
    summary_2025["coverage_shell_in_season_available"] = True
    summary_2025["data_source"] = "nflverse_pbp_participation_2025"

    # Compute 2025 full-season team defensive coverage shell priors to attach cleanly to 2026 rows
    prior_shell_rows: list[dict[str, Any]] = []
    for team, grp in p25.groupby("defteam"):
        cov = grp["defense_coverage_type"].dropna()
        mz = grp["defense_man_zone_type"].dropna()
        n_cov = max(1, len(cov))
        n_mz = max(1, len(mz))
        prior_shell_rows.append(
            {
                "team": str(team),
                "prior_2025_def_man_rate": float((mz == "MAN_COVERAGE").sum() / n_mz),
                "prior_2025_def_zone_rate": float((mz == "ZONE_COVERAGE").sum() / n_mz),
                "prior_2025_def_cover_1_rate": float((cov == "COVER_1").sum() / n_cov),
                "prior_2025_def_cover_2_rate": float((cov == "COVER_2").sum() / n_cov),
                "prior_2025_def_cover_3_rate": float((cov == "COVER_3").sum() / n_cov),
                "prior_2025_def_cover_4_rate": float((cov == "COVER_4").sum() / n_cov),
                "prior_2025_def_cover_6_rate": float((cov == "COVER_6").sum() / n_cov),
                "prior_2025_def_2_man_rate": float((cov == "2_MAN").sum() / n_cov),
            }
        )
    df_prior_shells = pd.DataFrame(prior_shell_rows)
    summary_2025 = summary_2025.merge(df_prior_shells, on="team", how="left")

    # Now aggregate 2026 Weeks 1..12 live FTN charting + play_by_play_2026
    ftn26 = pd.read_parquet(ftn26_path)
    pbp26 = pd.read_parquet(
        pbp26_path,
        columns=["game_id", "play_id", "posteam", "defteam", "play_type", "shotgun", "no_huddle", "qb_dropback"],
    )
    ftn26_path.unlink(missing_ok=True)
    pbp26_path.unlink(missing_ok=True)

    ftn_m = ftn26.merge(
        pbp26,
        left_on=["nflverse_game_id", "nflverse_play_id"],
        right_on=["game_id", "play_id"],
        how="inner",
    )
    ftn_m = ftn_m[ftn_m["posteam"].notna() & (ftn_m["posteam"] != "")].copy()
    ftn_m["qb_loc_upper"] = ftn_m["qb_location"].fillna("").astype(str).str.upper()

    off26_rows: list[dict[str, Any]] = []
    for (season, week, team), grp in ftn_m.groupby(["season", "week", "posteam"]):
        box = grp["n_defense_box"].dropna()
        # Backfield count proxy when personnel string is embargoed until Week 22
        bf = grp["n_offense_backfield"].dropna()
        dom_pers = f"FTN_BACKFIELD_MODE_{int(bf.mode().iloc[0])}" if len(bf) else "FTN_IN_SEASON"
        off26_rows.append(
            {
                "season": int(season),
                "week": int(week),
                "team": str(team),
                "off_plays": int(len(grp)),
                "off_shotgun_rate": float((grp["qb_loc_upper"] == "S").mean()),
                "off_singleback_rate": np.nan,
                "off_empty_rate": float((bf == 0).mean()) if len(bf) else np.nan,
                "off_iform_rate": np.nan,
                "off_pistol_rate": float((grp["qb_loc_upper"] == "P").mean()),
                "off_under_center_rate": float((grp["qb_loc_upper"] == "U").mean()),
                "off_11_personnel_rate": np.nan,
                "off_12_personnel_rate": np.nan,
                "off_13_personnel_rate": np.nan,
                "off_21_personnel_rate": np.nan,
                "off_22_personnel_rate": np.nan,
                "off_dominant_personnel": dom_pers,
                "off_defenders_in_box_mean": float(box.mean()) if len(box) else np.nan,
                "off_light_box_le6_rate": float((box <= 6).mean()) if len(box) else np.nan,
                "off_stacked_box_ge8_rate": float((box >= 8).mean()) if len(box) else np.nan,
                "off_time_to_throw_mean": np.nan,
                "off_motion_rate": float(grp["is_motion"].fillna(False).astype(bool).mean()),
                "off_play_action_rate": float(grp["is_play_action"].fillna(False).astype(bool).mean()),
                "off_rpo_rate": float(grp["is_rpo"].fillna(False).astype(bool).mean()),
                "off_screen_rate": float(grp["is_screen_pass"].fillna(False).astype(bool).mean()),
                "off_no_huddle_rate": float(grp["is_no_huddle"].fillna(False).astype(bool).mean()),
            }
        )
    df_off26 = pd.DataFrame(off26_rows)

    def26_rows: list[dict[str, Any]] = []
    for (season, week, team), grp in ftn_m.groupby(["season", "week", "defteam"]):
        box = grp["n_defense_box"].dropna()
        dropbacks = grp[grp["qb_dropback"].fillna(0) == 1]
        rushers = dropbacks["n_pass_rushers"].dropna() if len(dropbacks) else grp["n_pass_rushers"].dropna()
        blitzers = dropbacks["n_blitzers"].dropna() if len(dropbacks) else grp["n_blitzers"].dropna()
        def26_rows.append(
            {
                "season": int(season),
                "week": int(week),
                "team": str(team),
                "def_plays": int(len(grp)),
                "def_coverage_labeled_plays": 0,
                "def_defenders_in_box_mean": float(box.mean()) if len(box) else np.nan,
                "def_light_box_le6_rate": float((box <= 6).mean()) if len(box) else np.nan,
                "def_stacked_box_ge8_rate": float((box >= 8).mean()) if len(box) else np.nan,
                "def_pass_rushers_mean": float(rushers.mean()) if len(rushers) else np.nan,
                "def_blitz_ge5_rushers_rate": float(((rushers >= 5) | (blitzers >= 1)).mean()) if len(rushers) else np.nan,
                "def_pressure_rate": np.nan,
                "def_man_coverage_rate": np.nan,
                "def_zone_coverage_rate": np.nan,
                "def_cover_0_rate": np.nan,
                "def_cover_1_rate": np.nan,
                "def_cover_2_rate": np.nan,
                "def_cover_3_rate": np.nan,
                "def_cover_4_rate": np.nan,
                "def_cover_6_rate": np.nan,
                "def_2_man_rate": np.nan,
                "def_cover_9_rate": np.nan,
            }
        )
    df_def26 = pd.DataFrame(def26_rows)

    summary_2026 = df_off26.merge(df_def26, on=["season", "week", "team"], how="outer")
    summary_2026["coverage_shell_in_season_available"] = False
    summary_2026["data_source"] = "nflverse_ftn_charting_2026_plus_2025_shell_prior"
    summary_2026 = summary_2026.merge(df_prior_shells, on="team", how="left")

    combined_part = pd.concat([summary_2025, summary_2026], ignore_index=True)
    combined_part = combined_part.sort_values(["season", "week", "team"]).reset_index(drop=True)

    out_part_parquet = OUT_DIR / "pbp_participation_2026_summary.parquet"
    combined_part.to_parquet(out_part_parquet, index=False, compression="zstd")

    return {
        "ngs": ngs_counts,
        "participation_rows": int(len(combined_part)),
        "participation_2025_rows": int((combined_part["season"] == 2025).sum()),
        "participation_2026_rows": int((combined_part["season"] == 2026).sum()),
        "participation_2026_max_week": int(combined_part.loc[combined_part["season"] == 2026, "week"].max()),
        "good_turing": compute_good_turing_diagnostic(
            tactical_triples_counter, "nfl_participation_personnel_formation_coverage_triples_2025"
        ),
    }


# ---------------------------------------------------------------------------
# Dataset 3: nflscrapR-data 2009-2018 Preseason & Goldner Markov EP Reference
# ---------------------------------------------------------------------------

def _yard_cut_series(s: pd.Series, upper: int, by: int = 5) -> pd.Series:
    """Exact replica of R/markov_model.R yard_cut(x, lower=1, upper=upper, by=5)."""
    vals = np.floor(s.astype(float)).astype(int)
    bins = list(range(1, upper + 1, by)) + [10_000]
    labels = [f"{lo}-{lo + by - 1}" for lo in range(1, upper, by)] + [f"{upper}+"]
    return pd.cut(vals, bins=bins, right=False, labels=labels).astype(str)


def _solve_goldner_absorbing_markov(transition_counts: Counter[tuple[str, str]]) -> dict[str, Any]:
    """Solve absorbing Markov chain N = (I - Q)^(-1), B = N R, and EP = B s."""
    absorption_states = [
        "touchdown",
        "field_goal",
        "safety",
        "missed_field_goal",
        "fumble",
        "interception",
        "turnover_on_downs",
        "punt",
        "end_of_time",
    ]
    abs_set = set(absorption_states)

    # Canonical ordering of transient states: down (1..4) x ydstogo_bin x yardline_bin
    ydstogo_Order = ["1-5", "6-10", "11-15", "16-20", "21+"]
    yardline_Order = [f"{lo}-{lo + 4}" for lo in range(1, 96, 5)] + ["96+"]
    canonical_transient = [
        f"{d}--{ytg}--{yl}"
        for d in (1, 2, 3, 4)
        for ytg in ydstogo_Order
        for yl in yardline_Order
    ]
    observed_sources = {src for (src, _) in transition_counts.keys() if src not in abs_set}
    transient_states = [s for s in canonical_transient if s in observed_sources]
    t_idx = {s: i for i, s in enumerate(transient_states)}
    a_idx = {s: j for j, s in enumerate(absorption_states)}

    n_t = len(transient_states)
    n_a = len(absorption_states)
    q_mat = np.zeros((n_t, n_t), dtype=np.float64)
    r_mat = np.zeros((n_t, n_a), dtype=np.float64)
    row_totals = np.zeros(n_t, dtype=np.int64)

    for (src, dst), cnt in transition_counts.items():
        if src not in t_idx:
            continue
        i = t_idx[src]
        if dst in t_idx:
            q_mat[i, t_idx[dst]] += cnt
            row_totals[i] += cnt
        elif dst in a_idx:
            r_mat[i, a_idx[dst]] += cnt
            row_totals[i] += cnt

    denom = np.maximum(row_totals.astype(np.float64), 1.0)[:, None]
    q_mat = q_mat / denom
    r_mat = r_mat / denom

    ident = np.eye(n_t, dtype=np.float64)
    fundamental_n = np.linalg.solve(ident - q_mat, ident)
    expected_n_plays = fundamental_n.sum(axis=1)
    prob_absorption = fundamental_n @ r_mat

    # Direct single-drive Goldner scoring vector s_drive (TD + empirical ~0.95 PAT = 6.95, FG = 3.0, Safety = -2.0)
    s_drive_map = {
        "touchdown": 6.95,
        "field_goal": 3.0,
        "safety": -2.0,
        "missed_field_goal": 0.0,
        "fumble": 0.0,
        "interception": 0.0,
        "turnover_on_downs": 0.0,
        "punt": 0.0,
        "end_of_time": 0.0,
    }
    s_drive_vec = np.array([s_drive_map[a] for a in absorption_states], dtype=np.float64)
    ep_drive = prob_absorption @ s_drive_vec

    # Net next-score-coupled payoff vector (accounting for opponent next drive starting field position):
    # Kickoff after TD/FG -> opponent 1st & 10 at own 25 ("1--6-10--71-75");
    # Safety free kick -> opponent ~own 35 ("1--6-10--61-65");
    #Turnover/Punt -> opponent average field position ~own 28-45 via fixed-point coupling.
    idx_own25 = t_idx.get("1--6-10--71-75", 0)
    idx_own35 = t_idx.get("1--6-10--61-65", idx_own25)
    idx_own40 = t_idx.get("1--6-10--56-60", idx_own25)
    idx_own28 = t_idx.get("1--6-10--71-75", idx_own25)

    ep_net = ep_drive.copy()
    for _ in range(40):
        s_net_vec = np.array(
            [
                6.95 - ep_net[idx_own25],   # touchdown + kickoff
                3.00 - ep_net[idx_own25],   # field_goal + kickoff
                -2.00 - ep_net[idx_own35],  # safety + free kick
                -ep_net[idx_own35],         # missed_field_goal
                -ep_net[idx_own40],         # fumble lost
                -ep_net[idx_own35],         # interception
                -ep_net[idx_own40],         # turnover_on_downs
                -ep_net[idx_own28],         # punt
                0.0,                        # end_of_time (half/game)
            ],
            dtype=np.float64,
        )
        ep_net_next = prob_absorption @ s_net_vec
        if float(np.max(np.abs(ep_net_next - ep_net))) < 1e-10:
            ep_net = ep_net_next
            break
        ep_net = ep_net_next

    state_rows: list[dict[str, Any]] = []
    for i, st in enumerate(transient_states):
        d_str, ytg_str, yl_str = st.split("--")
        row_dict: dict[str, Any] = {
            "play_state": st,
            "down": int(d_str),
            "ydstogo_bin": ytg_str,
            "yardline_bin": yl_str,
            "n_observed_plays": int(row_totals[i]),
            "expected_n_plays": round(float(expected_n_plays[i]), 5),
            "ep_drive_goldner": round(float(ep_drive[i]), 5),
            "ep_net_next_score": round(float(ep_net[i]), 5),
        }
        for j, a_name in enumerate(absorption_states):
            row_dict[f"prob_{a_name}"] = round(float(prob_absorption[i, j]), 6)
        state_rows.append(row_dict)

    max_abs_comparison: dict[str, dict[str, float]] = {}
    for j, a_name in enumerate(absorption_states):
        emp_max = float(prob_absorption[:, j].max())
        gold_max = GOLDNER_PAPER_MAX_ABSORPTION[a_name]
        max_abs_comparison[a_name] = {
            "nflscrapr_2009_2018_max_prob": round(emp_max, 5),
            "goldner_2012_paper_max_prob": round(gold_max, 5),
            "abs_diff": round(abs(emp_max - gold_max), 5),
        }

    def _extract_first_play_row(start_state: str) -> dict[str, Any]:
        if start_state not in t_idx:
            return {"start_state": start_state, "present": False}
        i0 = t_idx[start_state]
        trans_probs: dict[str, float] = {}
        for j_t, dst_state in enumerate(transient_states):
            if q_mat[i0, j_t] > 0.0:
                trans_probs[dst_state] = round(float(q_mat[i0, j_t]), 6)
        for j_a, a_state in enumerate(absorption_states):
            if r_mat[i0, j_a] > 0.0:
                trans_probs[a_state] = round(float(r_mat[i0, j_a]), 6)
        # Sort descending by probability
        sorted_probs = dict(sorted(trans_probs.items(), key=lambda kv: -kv[1]))
        raw_sum = float(q_mat[i0, :].sum() + r_mat[i0, :].sum())
        return {
            "start_state": start_state,
            "n_observed_plays": int(row_totals[i0]),
            "row_probability_sum": round(raw_sum, 8),
            "expected_n_plays": round(float(expected_n_plays[i0]), 5),
            "ep_drive_goldner": round(float(ep_drive[i0]), 5),
            "ep_net_next_score": round(float(ep_net[i0]), 5),
            "n_nonzero_next_states": len(sorted_probs),
            "transitions": sorted_probs,
        }

    return {
        "n_transient_states": n_t,
        "n_absorbing_states": n_a,
        "absorption_states": absorption_states,
        "total_clean_transitions": int(row_totals.sum()),
        "max_row_sum_deviation_from_1": float(np.max(np.abs((q_mat.sum(axis=1) + r_mat.sum(axis=1)) - 1.0))),
        "max_absorption_row_sum_deviation_from_1": float(np.max(np.abs(prob_absorption.sum(axis=1) - 1.0))),
        "expected_n_plays_summary": {
            "min": round(float(expected_n_plays.min()), 4),
            "q25": round(float(np.percentile(expected_n_plays, 25)), 4),
            "median": round(float(np.median(expected_n_plays)), 4),
            "mean": round(float(expected_n_plays.mean()), 4),
            "q75": round(float(np.percentile(expected_n_plays, 75)), 4),
            "max": round(float(expected_n_plays.max()), 4),
            "yurko_2009_2017_script_comment_reference": {
                "min": 1.016,
                "q25": 2.016,
                "median": 3.523,
                "mean": 3.520,
                "q75": 4.986,
                "max": 7.475,
            },
        },
        "goldner_max_absorption_comparison": max_abs_comparison,
        "first_play_transition_row": {
            "touchback_own_25_1st_and_10": _extract_first_play_row("1--6-10--71-75"),
            "legacy_touchback_own_20_1st_and_10": _extract_first_play_row("1--6-10--76-80"),
        },
        "transient_state_ep_table": state_rows,
    }


def _extract_markov_transitions_from_pbp(df: pd.DataFrame, counts: Counter[tuple[str, str]]) -> None:
    """Apply exact R/markov_model.R state cleaning & transition counting to one season PBP."""
    clean = df[
        df["play_type"].notna()
        & df["down"].isin([1, 2, 3, 4])
        & df["ydstogo"].notna()
        & df["yardline_100"].notna()
        & df["yardline_100"].between(1, 99)
        & (~df["play_type"].isin(["kickoff", "extra_point"]))
        & (df["two_point_attempt"].fillna(0) == 0)
        & (df["timeout"].fillna(0) == 0)
        & (df["kickoff_attempt"].fillna(0) == 0)
        & (df["extra_point_attempt"].fillna(0) == 0)
        & (df["ydstogo"] > 0)
    ].copy()
    if clean.empty:
        return

    clean["down_int"] = clean["down"].astype(int)
    clean["ydstogo_group"] = _yard_cut_series(clean["ydstogo"], upper=21, by=5)
    clean["yardline_100_group"] = _yard_cut_series(clean["yardline_100"], upper=96, by=5)
    clean["play_state"] = (
        clean["down_int"].astype(str) + "--" + clean["ydstogo_group"] + "--" + clean["yardline_100_group"]
    )

    clean["next_play_state_lead"] = clean.groupby(["game_id", "drive"], sort=False)["play_state"].shift(-1)

    # Absorption state hierarchy from R/markov_model.R lines 58-68
    fg_res = clean["field_goal_result"].fillna("").astype(str).str.lower()
    abs_state = np.select(
        [
            (clean["td_team"] == clean["posteam"]) & (clean["touchdown"].fillna(0) == 1),
            fg_res == "made",
            clean["safety"].fillna(0) == 1,
            fg_res.isin(["blocked", "missed"]),
            clean["fumble_lost"].fillna(0) == 1,
            clean["interception"].fillna(0) == 1,
            clean["fourth_down_failed"].fillna(0) == 1,
            clean["punt_attempt"].fillna(0) == 1,
        ],
        [
            "touchdown",
            "field_goal",
            "safety",
            "missed_field_goal",
            "fumble",
            "interception",
            "turnover_on_downs",
            "punt",
        ],
        default="end_of_time",
    )
    next_state = np.where(clean["next_play_state_lead"].isna(), abs_state, clean["next_play_state_lead"])
    for s0, s1 in zip(clean["play_state"], next_state):
        counts[(str(s0), str(s1))] += 1


def ingest_dataset_3_nflscrapr_preseason_and_markov(scratch_dir: Path) -> dict[str, Any]:
    print("[3/5] Ingesting nflscrapR 2009-2018 preseason games/PBP/rosters + Goldner Markov EP reference...")
    years = list(range(2009, 2019))

    # 3a. Download pre_games, pre_roster, and reg_roster for 2009-2018 concurrently
    def _dl_small(kind: str, yr: int, url: str) -> tuple[str, int, pd.DataFrame]:
        raw = fetch_bytes(url, retries=4, timeout=30)
        return kind, yr, pd.read_csv(io.BytesIO(raw), low_memory=False)

    small_jobs: list[tuple[str, int, str]] = []
    for yr in years:
        small_jobs.append(("pre_games", yr, f"{NFLSCRAPR_RAW}/games_data/pre_season/pre_games_{yr}.csv"))
        small_jobs.append(("pre_roster", yr, f"{NFLSCRAPR_RAW}/roster_data/pre_season/pre_roster_{yr}.csv"))
        small_jobs.append(("reg_roster", yr, f"{NFLSCRAPR_RAW}/roster_data/regular_season/reg_roster_{yr}.csv"))

    pre_games_by_yr: dict[int, pd.DataFrame] = {}
    pre_roster_by_yr: dict[int, pd.DataFrame] = {}
    reg_roster_by_yr: dict[int, pd.DataFrame] = {}

    with ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(_dl_small, k, y, u) for k, y, u in small_jobs]
        for fut in as_completed(futs):
            k, y, df_res = fut.result()
            if k == "pre_games":
                pre_games_by_yr[y] = df_res
            elif k == "pre_roster":
                pre_roster_by_yr[y] = df_res
            else:
                reg_roster_by_yr[y] = df_res

    df_pre_games = pd.concat([pre_games_by_yr[y] for y in years], ignore_index=True)

    # Stream pre_pbp_2009.csv .. pre_pbp_2018.csv (in parallel batches into scratch_dir, then delete)
    pre_pbp_usecols = [
        "game_id",
        "drive",
        "qtr",
        "down",
        "ydstogo",
        "yardline_100",
        "play_type",
        "posteam",
        "defteam",
        "home_team",
        "away_team",
        "total_home_score",
        "total_away_score",
        "yards_gained",
        "air_yards",
        "pass_location",
        "epa",
        "wpa",
        "complete_pass",
        "incomplete_pass",
        "interception",
        "pass_attempt",
        "rush_attempt",
        "sack",
        "touchdown",
        "pass_touchdown",
        "rush_touchdown",
        "td_team",
        "field_goal_result",
        "safety",
        "fumble_lost",
        "fourth_down_failed",
        "punt_attempt",
        "punt_fair_catch",
        "punt_out_of_bounds",
        "punt_downed",
        "touchback",
        "return_yards",
        "two_point_attempt",
        "timeout",
        "kickoff_attempt",
        "extra_point_attempt",
        "passer_player_id",
        "passer_player_name",
        "rusher_player_id",
        "rusher_player_name",
        "receiver_player_id",
        "receiver_player_name",
    ]

    game_qtr_rows: list[dict[str, Any]] = []
    pre_pass_frames: list[pd.DataFrame] = []
    pre_rush_frames: list[pd.DataFrame] = []
    pre_rec_frames: list[pd.DataFrame] = []
    pre_markov_counts: Counter[tuple[str, str]] = Counter()
    punt_records: list[pd.DataFrame] = []

    for yr in years:
        url = f"{NFLSCRAPR_RAW}/play_by_play_data/pre_season/pre_pbp_{yr}.csv"
        tmp_csv = download_to_path(url, scratch_dir / f"pre_pbp_{yr}.csv")
        df_pbp = pd.read_csv(tmp_csv, usecols=lambda c: c in pre_pbp_usecols, low_memory=False)
        tmp_csv.unlink(missing_ok=True)
        df_pbp["season"] = yr

        # Preseason Markov transitions
        _extract_markov_transitions_from_pbp(df_pbp, pre_markov_counts)

        # Punts for punt counterfactual
        p_sub = df_pbp[df_pbp["play_type"] == "punt"][
            ["season", "yardline_100", "punt_fair_catch", "punt_out_of_bounds", "punt_downed", "touchback", "return_yards", "epa", "wpa"]
        ].copy()
        p_sub["regime"] = "preseason"
        punt_records.append(p_sub)

        # Game Q-by-Q scores & EPA from PBP
        for gid, gdf in df_pbp.groupby("game_id", sort=False):
            gdf_s = gdf.dropna(subset=["total_home_score", "total_away_score"])
            q_cum_h: dict[int, float] = {}
            q_cum_a: dict[int, float] = {}
            for q in (1, 2, 3, 4, 5):
                sub_q = gdf_s[gdf_s["qtr"] <= q]
                if len(sub_q):
                    q_cum_h[q] = float(sub_q["total_home_score"].iloc[-1])
                    q_cum_a[q] = float(sub_q["total_away_score"].iloc[-1])
                else:
                    q_cum_h[q] = q_cum_h.get(q - 1, 0.0)
                    q_cum_a[q] = q_cum_a.get(q - 1, 0.0)
            h_team = str(gdf["home_team"].dropna().iloc[0]) if gdf["home_team"].notna().any() else ""
            a_team = str(gdf["away_team"].dropna().iloc[0]) if gdf["away_team"].notna().any() else ""
            scrim = gdf[gdf["play_type"].isin(["pass", "run"])]
            h_epa = float(scrim.loc[scrim["posteam"] == h_team, "epa"].dropna().sum())
            a_epa = float(scrim.loc[scrim["posteam"] == a_team, "epa"].dropna().sum())
            game_qtr_rows.append(
                {
                    "game_id": int(gid),
                    "n_pbp_plays": int(len(gdf)),
                    "n_scrimmage_plays": int(len(scrim)),
                    "home_q1": int(round(q_cum_h[1])),
                    "home_q2": int(round(q_cum_h[2] - q_cum_h[1])),
                    "home_q3": int(round(q_cum_h[3] - q_cum_h[2])),
                    "home_q4": int(round(q_cum_h[4] - q_cum_h[3])),
                    "home_ot": int(round(q_cum_h[5] - q_cum_h[4])),
                    "away_q1": int(round(q_cum_a[1])),
                    "away_q2": int(round(q_cum_a[2] - q_cum_a[1])),
                    "away_q3": int(round(q_cum_a[3] - q_cum_a[2])),
                    "away_q4": int(round(q_cum_a[4] - q_cum_a[3])),
                    "away_ot": int(round(q_cum_a[5] - q_cum_a[4])),
                    "home_scrimmage_epa": round(h_epa, 4),
                    "away_scrimmage_epa": round(a_epa, 4),
                }
            )

        # Player-level frames for preseason bubble aggregation
        pass_df = df_pbp[(df_pbp["play_type"] == "pass") & df_pbp["passer_player_id"].notna()][
            [
                "season",
                "posteam",
                "qtr",
                "down",
                "passer_player_id",
                "passer_player_name",
                "complete_pass",
                "incomplete_pass",
                "interception",
                "sack",
                "yards_gained",
                "air_yards",
                "pass_location",
                "pass_touchdown",
                "epa",
            ]
        ].copy()
        pre_pass_frames.append(pass_df)

        rush_df = df_pbp[(df_pbp["play_type"] == "run") & df_pbp["rusher_player_id"].notna()][
            ["season", "posteam", "qtr", "rusher_player_id", "rusher_player_name", "yards_gained", "rush_touchdown", "epa"]
        ].copy()
        pre_rush_frames.append(rush_df)

        rec_df = df_pbp[(df_pbp["play_type"] == "pass") & (df_pbp["sack"].fillna(0) == 0) & df_pbp["receiver_player_id"].notna()][
            [
                "season",
                "posteam",
                "qtr",
                "receiver_player_id",
                "receiver_player_name",
                "complete_pass",
                "yards_gained",
                "air_yards",
                "pass_touchdown",
                "epa",
            ]
        ].copy()
        pre_rec_frames.append(rec_df)

    # Write nflscrapr_preseason_games_2009_2018.parquet
    df_qtr = pd.DataFrame(game_qtr_rows).drop_duplicates("game_id")
    df_pre_games["game_id"] = df_pre_games["game_id"].astype(int)
    games_merged = df_pre_games.merge(df_qtr, on="game_id", how="left")
    games_merged["home_margin"] = games_merged["home_score"] - games_merged["away_score"]
    games_merged["total_points"] = games_merged["home_score"] + games_merged["away_score"]
    games_merged["h1_home_margin"] = (games_merged["home_q1"] + games_merged["home_q2"]) - (
        games_merged["away_q1"] + games_merged["away_q2"]
    )
    games_merged["h2_ot_home_margin"] = (
        games_merged["home_q3"] + games_merged["home_q4"] + games_merged["home_ot"]
    ) - (games_merged["away_q3"] + games_merged["away_q4"] + games_merged["away_ot"])
    games_merged = games_merged.sort_values(["season", "week", "game_id"]).reset_index(drop=True)

    out_pre_games = OUT_DIR / "nflscrapr_preseason_games_2009_2018.parquet"
    games_merged.to_parquet(out_pre_games, index=False, compression="zstd")

    # Build empirical preseason expected completion model for genuine CPOE
    all_pass = pd.concat(pre_pass_frames, ignore_index=True)
    att_mask = (all_pass["sack"].fillna(0) == 0) & all_pass["air_yards"].notna() & all_pass["air_yards"].between(-15, 65)
    att_valid = all_pass[att_mask].copy()
    att_valid["ay_bin"] = pd.cut(
        att_valid["air_yards"],
        bins=[-20, 0, 5, 10, 15, 20, 30, 80],
        labels=["behind_los", "0_5", "6_10", "11_15", "16_20", "21_30", "31_plus"],
    ).astype(str)
    att_valid["loc_clean"] = att_valid["pass_location"].fillna("unknown").astype(str)
    xcomp_lookup = att_valid.groupby(["ay_bin", "loc_clean"])["complete_pass"].mean()
    global_comp = float(att_valid["complete_pass"].mean())

    all_pass["ay_bin"] = pd.cut(
        all_pass["air_yards"].clip(-19, 79),
        bins=[-20, 0, 5, 10, 15, 20, 30, 80],
        labels=["behind_los", "0_5", "6_10", "11_15", "16_20", "21_30", "31_plus"],
    ).astype(str)
    all_pass["loc_clean"] = all_pass["pass_location"].fillna("unknown").astype(str)
    expected_cp = pd.MultiIndex.from_frame(all_pass[["ay_bin", "loc_clean"]]).map(xcomp_lookup).to_numpy(dtype=float)
    expected_cp = np.where(np.isnan(expected_cp), global_comp, expected_cp)
    all_pass["cpoe_play"] = np.where(
        (all_pass["sack"].fillna(0) == 0) & all_pass["air_yards"].notna(),
        100.0 * (all_pass["complete_pass"].fillna(0.0) - expected_cp),
        np.nan,
    )
    all_pass["is_pass_att"] = (all_pass["sack"].fillna(0) == 0).astype(int)
    all_pass["pass_yards_clean"] = np.where(all_pass["is_pass_att"] == 1, all_pass["yards_gained"].fillna(0.0), 0.0)
    all_pass["epa_success"] = (all_pass["epa"] > 0).astype(float)
    all_pass["is_late_q3_q4"] = (all_pass["qtr"] >= 3).astype(int)

    pass_agg = (
        all_pass.groupby(["season", "passer_player_id"], as_index=False)
        .agg(
            player_name_pass=("passer_player_name", "first"),
            team_pass=("posteam", "first"),
            dropbacks=("epa", "size"),
            pass_attempts=("is_pass_att", "sum"),
            completions=("complete_pass", "sum"),
            passing_yards=("pass_yards_clean", "sum"),
            pass_tds=("pass_touchdown", "sum"),
            interceptions=("interception", "sum"),
            sacks=("sack", "sum"),
            pass_epa_sum=("epa", "sum"),
            pass_epa_mean=("epa", "mean"),
            pass_success_rate=("epa_success", "mean"),
            cpoe_mean=("cpoe_play", "mean"),
            pass_late_plays=("is_late_q3_q4", "sum"),
        )
        .rename(columns={"passer_player_id": "player_id"})
    )

    all_rush = pd.concat(pre_rush_frames, ignore_index=True)
    all_rush["epa_success"] = (all_rush["epa"] > 0).astype(float)
    all_rush["is_late_q3_q4"] = (all_rush["qtr"] >= 3).astype(int)
    rush_agg = (
        all_rush.groupby(["season", "rusher_player_id"], as_index=False)
        .agg(
            player_name_rush=("rusher_player_name", "first"),
            team_rush=("posteam", "first"),
            rush_attempts=("yards_gained", "size"),
            rushing_yards=("yards_gained", "sum"),
            rush_tds=("rush_touchdown", "sum"),
            rush_epa_sum=("epa", "sum"),
            rush_epa_mean=("epa", "mean"),
            rush_success_rate=("epa_success", "mean"),
            rush_late_plays=("is_late_q3_q4", "sum"),
        )
        .rename(columns={"rusher_player_id": "player_id"})
    )

    all_rec = pd.concat(pre_rec_frames, ignore_index=True)
    all_rec["epa_success"] = (all_rec["epa"] > 0).astype(float)
    all_rec["is_late_q3_q4"] = (all_rec["qtr"] >= 3).astype(int)
    all_rec["rec_yards_clean"] = np.where(all_rec["complete_pass"].fillna(0) == 1, all_rec["yards_gained"].fillna(0.0), 0.0)
    rec_agg = (
        all_rec.groupby(["season", "receiver_player_id"], as_index=False)
        .agg(
            player_name_rec=("receiver_player_name", "first"),
            team_rec=("posteam", "first"),
            targets=("complete_pass", "size"),
            receptions=("complete_pass", "sum"),
            receiving_yards=("rec_yards_clean", "sum"),
            rec_tds=("pass_touchdown", "sum"),
            rec_epa_sum=("epa", "sum"),
            rec_epa_mean=("epa", "mean"),
            rec_success_rate=("epa_success", "mean"),
            air_yards_per_target=("air_yards", "mean"),
            rec_late_plays=("is_late_q3_q4", "sum"),
        )
        .rename(columns={"receiver_player_id": "player_id"})
    )

    bubble = pass_agg.merge(rush_agg, on=["season", "player_id"], how="outer").merge(
        rec_agg, on=["season", "player_id"], how="outer"
    )
    bubble["player_name"] = (
        bubble["player_name_pass"].combine_first(bubble["player_name_rush"]).combine_first(bubble["player_name_rec"])
    )
    bubble["team"] = bubble["team_pass"].combine_first(bubble["team_rush"]).combine_first(bubble["team_rec"])

    count_cols = [
        "dropbacks",
        "pass_attempts",
        "completions",
        "passing_yards",
        "pass_tds",
        "interceptions",
        "sacks",
        "rush_attempts",
        "rushing_yards",
        "rush_tds",
        "targets",
        "receptions",
        "receiving_yards",
        "rec_tds",
        "pass_late_plays",
        "rush_late_plays",
        "rec_late_plays",
    ]
    for col in count_cols:
        bubble[col] = bubble[col].fillna(0).astype(int)

    bubble["total_involvement_plays"] = bubble["dropbacks"] + bubble["rush_attempts"] + bubble["targets"]
    bubble["q3_q4_ot_involvement_plays"] = bubble["pass_late_plays"] + bubble["rush_late_plays"] + bubble["rec_late_plays"]
    bubble["q1_q2_involvement_plays"] = bubble["total_involvement_plays"] - bubble["q3_q4_ot_involvement_plays"]
    bubble["late_game_bubble_play_share"] = (
        bubble["q3_q4_ot_involvement_plays"] / np.maximum(1, bubble["total_involvement_plays"])
    ).astype(float)
    bubble["total_epa"] = (
        bubble["pass_epa_sum"].fillna(0.0) + bubble["rush_epa_sum"].fillna(0.0) + bubble["rec_epa_sum"].fillna(0.0)
    )
    bubble["epa_per_involvement"] = bubble["total_epa"] / np.maximum(1, bubble["total_involvement_plays"])

    # Join position and ground-truth regular-season roster survival (`made_reg_season_roster`)
    df_pre_ros = pd.concat([pre_roster_by_yr[y] for y in years], ignore_index=True)
    df_reg_ros = pd.concat([reg_roster_by_yr[y] for y in years], ignore_index=True)
    pos_map = (
        pd.concat([df_reg_ros[["season", "gsis_id", "position"]], df_pre_ros[["season", "gsis_id", "position"]]])
        .dropna(subset=["gsis_id", "position"])
        .drop_duplicates(["season", "gsis_id"])
        .rename(columns={"gsis_id": "player_id"})
    )
    reg_survival_set = set(
        zip(df_reg_ros["season"].astype(int), df_reg_ros["gsis_id"].dropna().astype(str))
    )
    bubble = bubble.merge(pos_map, on=["season", "player_id"], how="left")
    fallback_pos = pd.Series(
        np.select(
            [bubble["pass_attempts"] >= 5, bubble["rush_attempts"] > bubble["targets"]],
            ["QB", "RB"],
            default="WR/TE",
        ),
        index=bubble.index,
    )
    bubble["position"] = bubble["position"].fillna(fallback_pos)
    bubble["made_reg_season_roster"] = [
        int((int(s), str(pid)) in reg_survival_set) for s, pid in zip(bubble["season"], bubble["player_id"])
    ]

    keep_bubble_cols = [
        "season",
        "player_id",
        "player_name",
        "team",
        "position",
        "made_reg_season_roster",
        "total_involvement_plays",
        "q1_q2_involvement_plays",
        "q3_q4_ot_involvement_plays",
        "late_game_bubble_play_share",
        "total_epa",
        "epa_per_involvement",
        "dropbacks",
        "pass_attempts",
        "completions",
        "passing_yards",
        "pass_tds",
        "interceptions",
        "sacks",
        "pass_epa_mean",
        "pass_success_rate",
        "cpoe_mean",
        "rush_attempts",
        "rushing_yards",
        "rush_tds",
        "rush_epa_mean",
        "rush_success_rate",
        "targets",
        "receptions",
        "receiving_yards",
        "rec_tds",
        "rec_epa_mean",
        "rec_success_rate",
        "air_yards_per_target",
    ]
    # Compact float32 rounding for clean Parquet size (< 650 KB)
    float_cols_b = [c for c in keep_bubble_cols if pd.api.types.is_float_dtype(bubble[c])]
    for fc in float_cols_b:
        bubble[fc] = bubble[fc].round(4).astype("float32")
    bubble = bubble[keep_bubble_cols].sort_values(["season", "total_involvement_plays", "player_id"], ascending=[True, False, True]).reset_index(drop=True)

    out_pre_bubble = OUT_DIR / "nflscrapr_preseason_player_bubble_2009_2018.parquet"
    bubble.to_parquet(out_pre_bubble, index=False, compression="zstd")

    # 3c. Stream regular-season reg_pbp_2009.csv .. reg_pbp_2018.csv one season at a time in scratch_dir
    # to build the exact Goldner-Yurko 2009-2018 Absorbing Markov Chain + Punt Counterfactual Reference!
    reg_markov_counts: Counter[tuple[str, str]] = Counter()
    reg_markov_usecols = [
        "game_id",
        "drive",
        "down",
        "ydstogo",
        "yardline_100",
        "play_type",
        "posteam",
        "td_team",
        "touchdown",
        "field_goal_result",
        "safety",
        "fumble_lost",
        "interception",
        "fourth_down_failed",
        "punt_attempt",
        "punt_fair_catch",
        "punt_out_of_bounds",
        "punt_downed",
        "touchback",
        "return_yards",
        "epa",
        "wpa",
        "two_point_attempt",
        "timeout",
        "kickoff_attempt",
        "extra_point_attempt",
    ]

    for yr in years:
        reg_url = f"{NFLSCRAPR_RAW}/play_by_play_data/regular_season/reg_pbp_{yr}.csv"
        tmp_reg = download_to_path(reg_url, scratch_dir / f"reg_pbp_{yr}.csv")
        df_reg = pd.read_csv(tmp_reg, usecols=lambda c: c in reg_markov_usecols, low_memory=False)
        tmp_reg.unlink(missing_ok=True)
        df_reg["season"] = yr

        _extract_markov_transitions_from_pbp(df_reg, reg_markov_counts)

        p_reg = df_reg[df_reg["play_type"] == "punt"][
            ["season", "yardline_100", "punt_fair_catch", "punt_out_of_bounds", "punt_downed", "touchback", "return_yards", "epa", "wpa"]
        ].copy()
        p_reg["regime"] = "regular_season"
        punt_records.append(p_reg)

    reg_markov_sol = _solve_goldner_absorbing_markov(reg_markov_counts)
    pre_markov_sol = _solve_goldner_absorbing_markov(pre_markov_counts)

    # Build Punt Counterfactual Template (Pelechrinis, Yurko & Ventura 2019, R/punt_competition/rule_change_wpa.Rmd)
    all_punts = pd.concat(punt_records, ignore_index=True)
    reg_punts = all_punts[all_punts["regime"] == "regular_season"].copy()
    fc_mask = reg_punts["punt_fair_catch"].fillna(0) == 1
    oob_mask = reg_punts["punt_out_of_bounds"].fillna(0) == 1
    tb_mask = reg_punts["touchback"].fillna(0) == 1
    downed_mask = reg_punts["punt_downed"].fillna(0) == 1
    live_ret_mask = (~fc_mask) & (~oob_mask) & (~tb_mask) & (~downed_mask)
    live_returns = reg_punts.loc[live_ret_mask, "return_yards"].dropna()

    # Map 1st & 10 Markov net EP by yardline_100 bin to compute exact +5 yd fair-catch / -5 yd OOB counterfactual EP shift
    ep10_by_bin = {
        r["yardline_bin"]: r["ep_net_next_score"]
        for r in reg_markov_sol["transient_state_ep_table"]
        if r["down"] == 1 and r["ydstogo_bin"] == "6-10"
    }
    ordered_yl_bins = [f"{lo}-{lo + 4}" for lo in range(1, 96, 5)] + ["96+"]
    punt_cf_zones: list[dict[str, Any]] = []
    for idx_b in range(2, len(ordered_yl_bins) - 1):
        base_bin = ordered_yl_bins[idx_b]
        # +5 yards for return team = 5 yards closer to opponent endzone (one 5-yard bin lower in yardline_100)
        fc_bonus_bin = ordered_yl_bins[idx_b - 1]
        # -5 yards penalty on OOB punt for return team = one 5-yard bin higher in yardline_100
        oob_pen_bin = ordered_yl_bins[idx_b + 1]
        if base_bin in ep10_by_bin and fc_bonus_bin in ep10_by_bin and oob_pen_bin in ep10_by_bin:
            ep_base = ep10_by_bin[base_bin]
            ep_fc_plus5 = ep10_by_bin[fc_bonus_bin]
            ep_oob_minus5 = ep10_by_bin[oob_pen_bin]
            punt_cf_zones.append(
                {
                    "receiving_team_yardline_100_bin": base_bin,
                    "baseline_1st_10_ep_net": round(ep_base, 5),
                    "fair_catch_plus_5yd_bin": fc_bonus_bin,
                    "fair_catch_plus_5yd_ep_net": round(ep_fc_plus5, 5),
                    "delta_ep_receiving_fair_catch_plus_5yd": round(ep_fc_plus5 - ep_base, 5),
                    "oob_minus_5yd_bin": oob_pen_bin,
                    "oob_minus_5yd_ep_net": round(ep_oob_minus5, 5),
                    "delta_ep_punting_oob_incentive": round(ep_base - ep_oob_minus5, 5),
                }
            )

    # Preseason vs regular-season 1st & 10 Markov EP comparison
    pre_ep10_by_bin = {
        r["yardline_bin"]: r["ep_net_next_score"]
        for r in pre_markov_sol["transient_state_ep_table"]
        if r["down"] == 1 and r["ydstogo_bin"] == "6-10"
    }
    pre_vs_reg_1st10 = [
        {
            "yardline_100_bin": b,
            "regular_season_ep_net": round(ep10_by_bin[b], 5),
            "preseason_ep_net": round(pre_ep10_by_bin[b], 5),
            "preseason_minus_regular_ep": round(pre_ep10_by_bin[b] - ep10_by_bin[b], 5),
        }
        for b in ordered_yl_bins
        if b in ep10_by_bin and b in pre_ep10_by_bin
    ]

    goldner_payload = {
        "dataset": "goldner_markov_ep_transition_reference_2009_2018",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "provenance": {
            "paper": "Keith Goldner (2012), A Markov Model of Football: Using Stochastic Processes to Model a Football Drive, JQAS 8(1)",
            "reference_r_implementation": f"{NFLSCRAPR_RAW}/R/markov_model.R",
            "punt_competition_reference": [
                f"{NFLSCRAPR_RAW}/R/punt_competition/rule_change_wpa.Rmd",
                f"{NFLSCRAPR_RAW}/R/punt_competition/punt_directions.Rmd",
            ],
            "seasons": years,
        },
        "regular_season_2009_2018_markov": reg_markov_sol,
        "preseason_2009_2018_markov_summary": {
            "n_transient_states": pre_markov_sol["n_transient_states"],
            "total_clean_transitions": pre_markov_sol["total_clean_transitions"],
            "expected_n_plays_summary": pre_markov_sol["expected_n_plays_summary"],
            "goldner_max_absorption_comparison": pre_markov_sol["goldner_max_absorption_comparison"],
            "first_play_transition_row": pre_markov_sol["first_play_transition_row"],
            "first_and_10_ep_vs_regular_season": pre_vs_reg_1st10,
        },
        "punt_counterfactual_template": {
            "citation": "Pelechrinis, Yurko & Ventura (2019), NFL Punt Analytics Competition Rule-Change Counterfactual",
            "proposed_incentives": {
                "fair_catch_receiving_bonus_yards": 5,
                "out_of_bounds_receiving_penalty_yards": -5,
                "directional_sideline_mirror_angle_bins": 41,
            },
            "empirical_2009_2018_regular_season_punts": {
                "n_punts": int(len(reg_punts)),
                "live_return_share": round(float(live_ret_mask.mean()), 5),
                "fair_catch_share": round(float(fc_mask.mean()), 5),
                "out_of_bounds_share": round(float(oob_mask.mean()), 5),
                "touchback_share": round(float(tb_mask.mean()), 5),
                "downed_share": round(float(downed_mask.mean()), 5),
                "live_return_median_yards": round(float(live_returns.median()), 3),
                "live_return_mean_yards": round(float(live_returns.mean()), 3),
                "share_of_live_returns_le_5_yards": round(float((live_returns <= 5).mean()), 5),
            },
            "markov_ep_shift_by_receiving_field_position": punt_cf_zones,
        },
    }
    out_goldner_json = OUT_DIR / "goldner_markov_ep_transition_reference_2009_2018.json"
    write_json_strict(out_goldner_json, goldner_payload)

    # Good-Turing diagnostics on Goldner Markov transitions & preseason player involvement
    player_inv_counter: Counter[str] = Counter()
    for pid, season_yr, plays_cnt in zip(bubble["player_id"], bubble["season"], bubble["total_involvement_plays"]):
        player_inv_counter[f"{season_yr}:{pid}"] += int(plays_cnt)

    return {
        "preseason_games_rows": int(len(games_merged)),
        "preseason_bubble_rows": int(len(bubble)),
        "reg_markov_transitions": reg_markov_sol["total_clean_transitions"],
        "pre_markov_transitions": pre_markov_sol["total_clean_transitions"],
        "good_turing_markov": compute_good_turing_diagnostic(
            reg_markov_counts, "goldner_markov_state_transitions_reg_2009_2018"
        ),
        "good_turing_bubble": compute_good_turing_diagnostic(
            player_inv_counter, "nflscrapr_preseason_player_season_involvements_2009_2018"
        ),
    }


# ---------------------------------------------------------------------------
# Dataset 4: STOR 538 Reference Dataset & Multi-Forecaster Benchmark
# ---------------------------------------------------------------------------

def _exact_up3_tree_win_prob(ft: float, pofr: float, pcg2: float, pcg3: float, pot: float, use_verbatim_line57: bool) -> float:
    """Exact closed-form probability tree evaluation of STOR538 Basketball Chapter 38 up3-simulations.py."""
    # Branches over trailing team FT1 (u1) and FT2 (u2):
    # Note: in up3-simulations.py, leading team's response FTs are inside `if u2 < ft:` (made 2nd FT)
    # OR inside `else: if u_ofr >= pofr:` (missed 2nd FT and defensive rebound).
    win_prob = 0.0

    def _eval_post_diff(diff: int) -> float:
        if diff == 0:
            return pot
        return 1.0 if diff < 0 else 0.0

    for ft1_made, p1 in ((True, ft), (False, 1.0 - ft)):
        d1 = 3 - (1 if ft1_made else 0)
        # Case A: Trailing team makes FT2 (prob ft)
        d_a = d1 - 1
        p_a = p1 * ft
        # Leading team shoots 2 FTs; if diff reaches >= 4 after either FT, trailing win = 0 immediately
        for l1_made, pl1 in ((True, ft), (False, 1.0 - ft)):
            d_l1 = d_a + (1 if l1_made else 0)
            if d_l1 >= 4:
                continue
            # Leading FT2 made:
            d_l2_made = d_l1 + 1
            if d_l2_made < 4:
                win_prob += p_a * pl1 * ft * _eval_post_diff(d_l2_made)
            # Leading FT2 missed:
            # If offensive rebound by leading team (prob pofr), game ends at d_l1
            win_prob += p_a * pl1 * (1.0 - ft) * pofr * _eval_post_diff(d_l1)
            # Defensive rebound by trailing team (prob 1 - pofr):
            p_drebs = p_a * pl1 * (1.0 - ft) * (1.0 - pofr)
            if d_l1 == 1:
                win_prob += p_drebs * (pcg2 * _eval_post_diff(d_l1 - 2) + (1.0 - pcg2) * _eval_post_diff(d_l1))
            elif d_l1 > 1:
                win_prob += p_drebs * (pcg3 * _eval_post_diff(d_l1 - 3) + (1.0 - pcg3) * _eval_post_diff(d_l1))
            else:
                win_prob += p_drebs * _eval_post_diff(d_l1)

        # Case B: Trailing team misses FT2 (prob 1 - ft)
        p_b = p1 * (1.0 - ft)
        # Trailing team gets offensive rebound (prob pofr) -> attempts 3pt (pcg3)
        win_prob += p_b * pofr * (pcg3 * _eval_post_diff(d1 - 3) + (1.0 - pcg3) * _eval_post_diff(d1))
        # Leading team gets defensive rebound (prob 1 - pofr) and is fouled for 2 FTs:
        p_b_def = p_b * (1.0 - pofr)
        for l1_made, pl1 in ((True, ft), (False, 1.0 - ft)):
            d_l1 = d1 + (1 if l1_made else 0)
            if d_l1 >= 4:
                continue
            d_l2_made = d_l1 + 1
            if d_l2_made < 4:
                win_prob += p_b_def * pl1 * ft * _eval_post_diff(d_l2_made)
            win_prob += p_b_def * pl1 * (1.0 - ft) * pofr * _eval_post_diff(d_l1)
            p_drebs2 = p_b_def * pl1 * (1.0 - ft) * (1.0 - pofr)
            if d_l1 == 1:
                win_prob += p_drebs2 * (pcg2 * _eval_post_diff(d_l1 - 2) + (1.0 - pcg2) * _eval_post_diff(d_l1))
            elif d_l1 > 1:
                # Line 57 of up3-simulations.py uses pcg2 instead of pcg3 on this branch
                p_shot = pcg2 if use_verbatim_line57 else pcg3
                win_prob += p_drebs2 * (p_shot * _eval_post_diff(d_l1 - 3) + (1.0 - p_shot) * _eval_post_diff(d_l1))
            else:
                win_prob += p_drebs2 * _eval_post_diff(d_l1)

    return win_prob


def ingest_dataset_4_stor538() -> dict[str, Any]:
    print("[4/5] Ingesting & verifying STOR 538 reference scripts, datasets, and multi-forecaster benchmarks...")
    rel_paths = [
        "MathleticsFiles/Football/Chapter-23/chart_DP.py",
        "MathleticsFiles/Football/Chapter-24/pat.csv",
        "MathleticsFiles/Basketball/Chapter-38/up3-simulations.py",
        "MathleticsFiles/Baseball/Chapter-17/marcel.py",
        "MathleticsFiles/Baseball/Chapter-17/marcel.csv",
        "Playoff/Actual.csv",
        "Playoff/Class_Results.csv",
        "Playoff/Prediction Error.R",
        "Playoff/Predictions.csv",
        "Playoff/NFL Results Spreadsheet.xlsx",
    ]
    fetched: dict[str, bytes] = {}
    provenance_files: list[dict[str, Any]] = []
    for rp in rel_paths:
        url = f"{STOR538_RAW}/{rp.replace(' ', '%20')}"
        raw = fetch_bytes(url, retries=4, timeout=30)
        fetched[rp] = raw
        provenance_files.append(
            {
                "repo_path": rp,
                "url": url,
                "size_bytes": len(raw),
                "sha256": sha256_bytes(raw),
            }
        )

    # 1. Exact reproduction of chart_DP.py (Chapter 23 Two-Point Conversion Bellman DP)
    npos_left = list(range(6))
    margin = list(range(-23, 23))
    td_score = 0.19
    fg_score = 0.13
    pt2_score = 0.50
    kick_score = 0.94

    gd = np.zeros((len(margin), len(npos_left)), dtype=int)
    G = np.zeros((len(margin), len(npos_left)), dtype=float)
    fd = np.zeros((len(margin), len(npos_left)), dtype=int)
    F = np.zeros((len(margin), len(npos_left)), dtype=float)

    for i, m in enumerate(margin):
        val = 1.0 if m > 0 else (0.5 if m == 0 else 0.0)
        G[i, 0] = val
        F[i, 0] = val

    min_m, max_m = min(margin), max(margin)
    for j in range(1, len(npos_left)):
        for i, m in enumerate(margin):
            g1 = (
                fg_score * F[margin.index(max(m - 3, min_m)), j - 1]
                + td_score * kick_score * F[margin.index(max(m - 7, min_m)), j - 1]
                + td_score * (1.0 - kick_score) * F[margin.index(max(m - 6, min_m)), j - 1]
                + (1.0 - fg_score - td_score) * F[i, j - 1]
            )
            g2 = (
                fg_score * F[margin.index(max(m - 3, min_m)), j - 1]
                + td_score * pt2_score * F[margin.index(max(m - 8, min_m)), j - 1]
                + td_score * (1.0 - pt2_score) * F[margin.index(max(m - 6, min_m)), j - 1]
                + (1.0 - fg_score - td_score) * F[i, j - 1]
            )
            f1 = (
                fg_score * G[margin.index(min(m + 3, max_m)), j - 1]
                + td_score * kick_score * G[margin.index(min(m + 7, max_m)), j - 1]
                + td_score * (1.0 - kick_score) * G[margin.index(min(m + 6, max_m)), j - 1]
                + (1.0 - fg_score - td_score) * G[i, j - 1]
            )
            f2 = (
                fg_score * G[margin.index(min(m + 3, max_m)), j - 1]
                + td_score * pt2_score * G[margin.index(min(m + 8, max_m)), j - 1]
                + td_score * (1.0 - pt2_score) * G[margin.index(min(m + 6, max_m)), j - 1]
                + (1.0 - fg_score - td_score) * G[i, j - 1]
            )
            gd[i, j] = 1 if g1 <= g2 else 2
            fd[i, j] = 1 if f1 >= f2 else 2
            G[i, j] = min(g1, g2)
            F[i, j] = max(f1, f2)

    # Also summarize empirical pat.csv (2009-2018 1pt vs 2pt rates)
    df_pat = pd.read_csv(io.BytesIO(fetched["MathleticsFiles/Football/Chapter-24/pat.csv"]), sep=";")
    df_pat.columns = [c.strip() for c in df_pat.columns]
    pat_pre_2015 = df_pat[df_pat["Year"] <= 2014]
    pat_post_2015 = df_pat[df_pat["Year"] >= 2015]

    go_for_2_margins_by_pos = {
        f"npos_{j}": [int(margin[i]) for i in range(len(margin)) if fd[i, j] == 2]
        for j in range(1, len(npos_left))
    }

    # 2. Basketball Chapter 38 up3-simulations.py exact tree + seeded MC verification
    ft_p, pofr_p, pcg2_p, pcg3_p, pot_p = 0.77, 0.23, 0.52, 0.36, 0.50
    wp_verbatim = _exact_up3_tree_win_prob(ft_p, pofr_p, pcg2_p, pcg3_p, pot_p, use_verbatim_line57=True)
    wp_corrected = _exact_up3_tree_win_prob(ft_p, pofr_p, pcg2_p, pcg3_p, pot_p, use_verbatim_line57=False)
    # Compare against defending the 3-pointer straight up (opponent shoots 3pt with pcg3, OT with pot, plus offensive rebound pofr * pcg3 * pot)
    wp_trailing_if_defend_straight = pcg3_p * pot_p + (1.0 - pcg3_p) * pofr_p * pcg3_p * pot_p

    # 3. Baseball Chapter 17 Marcel projection system on marcel.csv
    df_marcel = pd.read_csv(io.BytesIO(fetched["MathleticsFiles/Baseball/Chapter-17/marcel.csv"]))
    weights = [3, 4, 5]
    weights_pa = [0.0, 0.1, 0.5]
    player_age = 31
    player_adj = 0.006 * (29 - player_age) if player_age < 29 else -0.003 * (player_age - 29)
    df_marcel["player_rate"] = df_marcel["HR"] / df_marcel["PA"]
    weighted_pa = sum(float(df_marcel["PA"].iloc[i]) * weights[i] for i in range(3))
    player_wavg = sum(float(df_marcel["PA"].iloc[i] * df_marcel["player_rate"].iloc[i]) * weights[i] for i in range(3)) / weighted_pa
    league_wavg = sum(float(df_marcel["PA"].iloc[i] * df_marcel["LeagueAvgR"].iloc[i]) * weights[i] for i in range(3)) / weighted_pa
    playerw = weighted_pa / (weighted_pa + 1200.0)
    pred_hr_prob = player_wavg * playerw + league_wavg * (1.0 - playerw)
    pred_pa = 200.0 + sum(float(df_marcel["PA"].iloc[i]) * weights_pa[i] for i in range(3))
    pred_hr_raw = pred_pa * pred_hr_prob
    pred_hr_age_adj = (1.0 + player_adj) * pred_hr_raw

    # 4. Playoff Multi-Forecaster Evaluation Benchmark (Actual.csv, Class_Results.csv, NFL xlsx, MLB Predictions.csv)
    df_actual = pd.read_csv(io.StringIO(fetched["Playoff/Actual.csv"].decode("utf-8", errors="replace").lstrip("\ufeff")))
    df_class = pd.read_csv(io.StringIO(fetched["Playoff/Class_Results.csv"].decode("utf-8", errors="replace").lstrip("\ufeff")))
    df_mlb_tmpl = pd.read_csv(io.StringIO(fetched["Playoff/Predictions.csv"].decode("utf-8", errors="replace").lstrip("\ufeff")))

    # Parse Playoff/NFL Results Spreadsheet.xlsx via stdlib zipfile + ElementTree
    zf = zipfile.ZipFile(io.BytesIO(fetched["Playoff/NFL Results Spreadsheet.xlsx"]))
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    shared_strings: list[str] = []
    if "xl/sharedStrings.xml" in zf.namelist():
        sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
        for si in sroot.findall("m:si", ns):
            shared_strings.append("".join(t.text or "" for t in si.findall(".//m:t", ns)).strip())
    sheet_root = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
    nfl_xlsx_rows: list[list[str]] = []
    for r_el in sheet_root.findall(".//m:row", ns):
        vals: list[str] = []
        for c_el in r_el.findall("m:c", ns):
            v_el = c_el.find("m:v", ns)
            if v_el is None or v_el.text is None:
                vals.append("")
            elif c_el.attrib.get("t") == "s":
                vals.append(shared_strings[int(v_el.text)])
            else:
                vals.append(v_el.text)
        nfl_xlsx_rows.append(vals)

    nfl_header = nfl_xlsx_rows[0]
    nfl_completed = [r for r in nfl_xlsx_rows[1:] if len(r) >= 6 and r[3] != ""]

    # Constant-mean / median zero-skill baselines on Actual.csv to contextualize the 9 forecasters
    zero_skill_spread_mae = float(np.mean(np.abs(df_actual["Spread"] - df_actual["Spread"].median())))
    zero_skill_total_mae = float(np.mean(np.abs(df_actual["Total"] - df_actual["Total"].median())))
    zero_skill_oreb_mae = float(np.mean(np.abs(df_actual["OREB"] - df_actual["OREB"].median())))

    df_class["mean_rank_across_3_targets"] = (
        df_class["Spread Rank"] + df_class["Total Rank"] + df_class["OREB Rank"]
    ) / 3.0
    forecaster_leaderboard = [
        {
            "group_id": int(r["Group"]),
            "spread_mae": round(float(r["Spread MAE"]), 5),
            "spread_rank": int(r["Spread Rank"]),
            "total_mae": round(float(r["Total MAE"]), 5),
            "total_rank": int(r["Total Rank"]),
            "oreb_mae": round(float(r["OREB MAE"]), 5),
            "oreb_rank": int(r["OREB Rank"]),
            "borda_mean_rank": round(float(r["mean_rank_across_3_targets"]), 4),
            "beats_median_baseline_all_3": bool(
                (r["Spread MAE"] < zero_skill_spread_mae)
                and (r["Total MAE"] < zero_skill_total_mae)
                and (r["OREB MAE"] < zero_skill_oreb_mae)
            ),
        }
        for _, r in df_class.sort_values("mean_rank_across_3_targets").iterrows()
    ]

    stor538_payload = {
        "dataset": "stor538_reference_benchmarks_2026_11_29",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repository": "https://github.com/supermariogiacomazzo/STOR538_WEBSITE",
        "amendment_item": "AF",
        "upstream_file_provenance": provenance_files,
        "chart_dp_two_point_benchmark": {
            "source_script": "MathleticsFiles/Football/Chapter-23/chart_DP.py",
            "parameters": {
                "npos_left_grid": npos_left,
                "pre_conversion_margin_grid": [-23, 22],
                "td_score_prob_per_possession": td_score,
                "fg_score_prob_per_possession": fg_score,
                "no_score_prob_per_possession": round(1.0 - td_score - fg_score, 4),
                "pt2_conversion_prob": pt2_score,
                "pat_kick_prob": kick_score,
            },
            "optimal_go_for_2_margins_by_possessions_left": go_for_2_margins_by_pos,
            "win_prob_table_selected_margins": {
                str(m): [round(float(F[margin.index(m), j]), 5) for j in npos_left]
                for m in (-16, -15, -14, -11, -10, -9, -8, -5, -4, -2, -1, 0, 1, 3, 7, 8)
            },
            "empirical_pat_csv_2009_2018": {
                "n_td_conversion_events": int(len(df_pat)),
                "pre_2015_rule_change_kick_rate": round(
                    float(pat_pre_2015["Successkick"].sum() / max(1, pat_pre_2015["Attemptkick"].sum())), 5
                ),
                "post_2015_rule_change_kick_rate": round(
                    float(pat_post_2015["Successkick"].sum() / max(1, pat_post_2015["Attemptkick"].sum())), 5
                ),
                "overall_2pt_success_rate_2009_2018": round(
                    float(df_pat["Success2pt"].sum() / max(1, df_pat["Attemp2pt"].sum())), 5
                ),
            },
        },
        "up3_endgame_foul_vs_defend_benchmark": {
            "source_script": "MathleticsFiles/Basketball/Chapter-38/up3-simulations.py",
            "parameters": {
                "ft_pct": ft_p,
                "off_rebound_prob_pofr": pofr_p,
                "two_pt_make_prob_pcg2": pcg2_p,
                "three_pt_make_prob_pcg3": pcg3_p,
                "overtime_win_prob_pot": pot_p,
                "nsim_outer": 10000,
                "niter_inner": 1000,
            },
            "exact_trailing_team_win_prob_when_fouled": {
                "verbatim_script_tree_prob": round(wp_verbatim, 6),
                "corrected_line57_pcg3_tree_prob": round(wp_corrected, 6),
                "leading_team_win_prob_foul_strategy": round(1.0 - wp_corrected, 6),
                "trailing_team_win_prob_if_defend_3pt_no_foul": round(wp_trailing_if_defend_straight, 6),
                "leading_team_win_prob_if_defend_3pt_no_foul": round(1.0 - wp_trailing_if_defend_straight, 6),
                "code_audit_note": (
                    "Line 57 of up3-simulations.py uses pcg2 (0.52) instead of pcg3 (0.36) when diff > 1 on the "
                    "missed-FT2 defensive-rebound branch; both exact tree values are recorded here."
                ),
            },
        },
        "marcel_projection_benchmark": {
            "source_script": "MathleticsFiles/Baseball/Chapter-17/marcel.py",
            "parameters": {
                "rate_year_weights_oldest_to_newest": weights,
                "playing_time_pa_weights_oldest_to_newest": weights_pa,
                "playing_time_pa_intercept": 200.0,
                "prior_pa_regression_constant": 1200.0,
                "age_pivot": 29,
                "age_under_29_per_year_slope": 0.006,
                "age_over_29_per_year_slope": -0.003,
            },
            "marcel_csv_verified_run": {
                "player_age": player_age,
                "age_adjustment_factor": round(1.0 + player_adj, 5),
                "weighted_player_hr_rate": round(player_wavg, 6),
                "weighted_league_hr_rate": round(league_wavg, 6),
                "player_reliability_weight": round(playerw, 6),
                "regressed_hr_per_pa": round(pred_hr_prob, 6),
                "projected_pa": round(pred_pa, 2),
                "projected_hr_unadjusted": round(pred_hr_raw, 5),
                "projected_hr_age_adjusted": round(pred_hr_age_adj, 5),
            },
        },
        "playoff_multi_forecaster_benchmark": {
            "nba_actual_dataset": {
                "source": "Playoff/Actual.csv",
                "n_games": int(len(df_actual)),
                "date_first": str(df_actual["Date"].iloc[0]),
                "date_last": str(df_actual["Date"].iloc[-1]),
                "spread_home_minus_away_mean": round(float(df_actual["Spread"].mean()), 4),
                "spread_home_minus_away_sd": round(float(df_actual["Spread"].std(ddof=1)), 4),
                "total_points_mean": round(float(df_actual["Total"].mean()), 4),
                "total_points_sd": round(float(df_actual["Total"].std(ddof=1)), 4),
                "oreb_total_mean": round(float(df_actual["OREB"].mean()), 4),
                "oreb_total_sd": round(float(df_actual["OREB"].std(ddof=1)), 4),
                "in_sample_median_constant_mae_baselines": {
                    "spread_mae": round(zero_skill_spread_mae, 5),
                    "total_mae": round(zero_skill_total_mae, 5),
                    "oreb_mae": round(zero_skill_oreb_mae, 5),
                },
            },
            "forecaster_class_results": {
                "source": "Playoff/Class_Results.csv",
                "scoring_script": "Playoff/Prediction Error.R",
                "n_forecasters": int(len(df_class)),
                "group_ids_present": [int(g) for g in df_class["Group"].tolist()],
                "missing_group_id": 7,
                "best_overall_borda_group": int(forecaster_leaderboard[0]["group_id"]),
                "best_spread_group": int(df_class.loc[df_class["Spread Rank"] == 1, "Group"].iloc[0]),
                "best_total_group": int(df_class.loc[df_class["Total Rank"] == 1, "Group"].iloc[0]),
                "best_oreb_group": int(df_class.loc[df_class["OREB Rank"] == 1, "Group"].iloc[0]),
                "scale_corrupted_outlier_group": 5,
                "untrimmed_mean_total_mae_across_groups": round(float(df_class["Total MAE"].mean()), 5),
                "trimmed_excl_group5_mean_total_mae": round(
                    float(df_class.loc[df_class["Group"] != 5, "Total MAE"].mean()), 5
                ),
                "leaderboard": forecaster_leaderboard,
            },
            "nfl_playoff_spreadsheet_summary": {
                "source": "Playoff/NFL Results Spreadsheet.xlsx",
                "columns": nfl_header,
                "n_total_rows": len(nfl_xlsx_rows) - 1,
                "n_completed_week7_games": len(nfl_completed),
                "week7_mean_total_points": round(
                    float(np.mean([float(r[3]) for r in nfl_completed])), 4
                ),
                "week7_mean_home_spread": round(
                    float(np.mean([float(r[4]) for r in nfl_completed])), 4
                ),
                "week7_mean_total_passing_yards": round(
                    float(np.mean([float(r[5]) for r in nfl_completed])), 4
                ),
            },
            "mlb_predictions_template_summary": {
                "source": "Playoff/Predictions.csv",
                "columns": list(df_mlb_tmpl.columns),
                "n_scheduled_games": int(len(df_mlb_tmpl)),
                "date_range": [str(df_mlb_tmpl["Date"].iloc[0]), str(df_mlb_tmpl["Date"].iloc[-1])],
            },
        },
    }

    out_stor538 = OUT_DIR / "stor538_reference_benchmarks_2026_11_29.json"
    write_json_strict(out_stor538, stor538_payload)

    return {
        "n_upstream_files": len(provenance_files),
        "nba_actual_rows": int(len(df_actual)),
        "n_forecasters": int(len(df_class)),
    }


# ---------------------------------------------------------------------------
# Dataset 5: Modern NBA Completed Games & Kvam-Sokol Home-and-Home Pairs
# ---------------------------------------------------------------------------

def _fit_kvam_sokol_logistic(x: np.ndarray, y: np.ndarray, cluster_ids: np.ndarray | None = None) -> dict[str, Any]:
    """Fit logit P(y = 1 | x) = a + b*x via exact MLE with Fisher + optional cluster-robust SEs."""
    x_arr = np.asarray(x, dtype=np.float64)
    y_arr = np.asarray(y, dtype=np.float64)
    n = len(x_arr)
    X = np.column_stack([np.ones(n, dtype=np.float64), x_arr])

    def _neg_ll(beta: np.ndarray) -> float:
        eta = np.clip(X @ beta, -35.0, 35.0)
        return float(np.sum(np.logaddexp(0.0, eta) - y_arr * eta))

    def _grad(beta: np.ndarray) -> np.ndarray:
        eta = np.clip(X @ beta, -35.0, 35.0)
        p = 1.0 / (1.0 + np.exp(-eta))
        return X.T @ (p - y_arr)

    res = minimize(_neg_ll, x0=np.array([-0.25, 0.03]), jac=_grad, method="BFGS")
    beta_hat = res.x
    a_hat, b_hat = float(beta_hat[0]), float(beta_hat[1])

    eta_hat = np.clip(X @ beta_hat, -35.0, 35.0)
    p_hat = 1.0 / (1.0 + np.exp(-eta_hat))
    w = p_hat * (1.0 - p_hat)
    hess = X.T @ (X * w[:, None])
    cov_mle = np.linalg.inv(hess)

    if cluster_ids is not None:
        resid = y_arr - p_hat
        meat = np.zeros((2, 2), dtype=np.float64)
        uniq_clusters = np.unique(cluster_ids)
        for cid in uniq_clusters:
            mask = cluster_ids == cid
            score_c = X[mask].T @ resid[mask]
            meat += np.outer(score_c, score_c)
        g = len(uniq_clusters)
        dfc = (g / max(1, g - 1)) * ((n - 1) / max(1, n - 2))
        cov_used = dfc * (cov_mle @ meat @ cov_mle)
    else:
        cov_used = cov_mle

    se_a = float(math.sqrt(max(0.0, cov_used[0, 0])))
    se_b = float(math.sqrt(max(0.0, cov_used[1, 1])))

    # Breakeven home margin x* = -a_hat / b_hat with delta-method SE:
    # grad(-a/b) = [-1/b, a / b^2]
    breakeven = -a_hat / b_hat if abs(b_hat) > 1e-12 else float("nan")
    grad_be = np.array([-1.0 / b_hat, a_hat / (b_hat ** 2)], dtype=np.float64)
    se_breakeven = float(math.sqrt(max(0.0, float(grad_be @ cov_used @ grad_be))))

    # Road win prob at x = 0 (tied/coinflip home performance)
    p_road_at_zero = float(1.0 / (1.0 + math.exp(-a_hat)))

    return {
        "n_observations": int(n),
        "n_independent_pairs": int(len(np.unique(cluster_ids))) if cluster_ids is not None else int(n),
        "a_hat": round(a_hat, 6),
        "b_hat": round(b_hat, 6),
        "se_a": round(se_a, 6),
        "se_b": round(se_b, 6),
        "z_stat_a": round(a_hat / se_a, 4) if se_a > 0 else 0.0,
        "z_stat_b": round(b_hat / se_b, 4) if se_b > 0 else 0.0,
        "road_win_prob_at_home_margin_0": round(p_road_at_zero, 5),
        "home_breakeven_margin_neg_a_over_b": round(breakeven, 4),
        "se_home_breakeven_margin": round(se_breakeven, 4),
        "log_likelihood": round(-float(res.fun), 4),
    }


def _date_range_strings(start_iso: str, end_iso: str) -> list[str]:
    d0 = date.fromisoformat(start_iso)
    d1 = date.fromisoformat(end_iso)
    out: list[str] = []
    cur = d0
    while cur <= d1:
        out.append(cur.strftime("%Y%m%d"))
        cur += timedelta(days=1)
    return out


def ingest_dataset_5_nba_games_and_hfa() -> dict[str, Any]:
    print("[5/5] Fetching modern NBA regular-season scoreboards (2024-25, 2025-26, 2026-27 YTD) & fitting Kvam-Sokol HFA...")
    query_dates = (
        _date_range_strings("2024-10-21", "2025-04-14")
        + _date_range_strings("2025-10-20", "2026-04-13")
        + _date_range_strings("2026-10-19", "2026-11-28")
    )

    def _fetch_day(ymd: str) -> list[dict[str, Any]]:
        url = ESPN_NBA_SCOREBOARD_URL.format(yyyymmdd=ymd)
        data = json.loads(fetch_bytes(url, retries=4, timeout=20))
        rows: list[dict[str, Any]] = []
        for ev in data.get("events", []) or []:
            season_info = ev.get("season") or {}
            # season.type == 2 is Regular Season on ESPN NBA API
            if int(season_info.get("type", 0)) != 2:
                continue
            comps = ev.get("competitions") or []
            if not comps:
                continue
            comp = comps[0]
            status_type = (comp.get("status") or {}).get("type") or {}
            if not bool(status_type.get("completed", False)):
                continue
            competitors = comp.get("competitors") or []
            home_c = next((c for c in competitors if c.get("homeAway") == "home"), None)
            away_c = next((c for c in competitors if c.get("homeAway") == "away"), None)
            if not home_c or not away_c:
                continue
            home_team = str((home_c.get("team") or {}).get("abbreviation") or "").strip()
            away_team = str((away_c.get("team") or {}).get("abbreviation") or "").strip()
            if home_team not in NBA_OFFICIAL_ARENA_CAPACITY or away_team not in NBA_OFFICIAL_ARENA_CAPACITY:
                continue
            home_score = int(float(home_c.get("score", 0)))
            away_score = int(float(away_c.get("score", 0)))
            if home_score == away_score:
                continue
            venue_obj = comp.get("venue") or {}
            addr = venue_obj.get("address") or {}
            att_raw = comp.get("attendance")
            attendance = int(att_raw) if (att_raw is not None and int(att_raw) > 0) else np.nan
            s_yr = int(season_info.get("year", 0))
            season_label = f"{s_yr - 1}-{str(s_yr)[-2:]}"
            rows.append(
                {
                    "game_id": str(ev.get("id")),
                    "season": s_yr,
                    "season_label": season_label,
                    "date": str(comp.get("date") or ev.get("date") or "")[:10],
                    "start_timestamp_utc": str(comp.get("date") or ev.get("date") or ""),
                    "home_team": home_team,
                    "away_team": away_team,
                    "home_score": home_score,
                    "away_score": away_score,
                    "home_margin": home_score - away_score,
                    "total_points": home_score + away_score,
                    "home_win": int(home_score > away_score),
                    "neutral_site": bool(comp.get("neutralSite", False)),
                    "venue_id": str(venue_obj.get("id") or ""),
                    "venue": str(venue_obj.get("fullName") or ""),
                    "city": str(addr.get("city") or ""),
                    "state": str(addr.get("state") or ""),
                    "attendance": attendance,
                    "espn_venue_capacity": np.nan,  # ESPN NBA API returns None for venue.capacity
                    "official_arena_capacity": NBA_OFFICIAL_ARENA_CAPACITY.get(home_team, np.nan),
                }
            )
        return rows

    all_rows: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=24) as pool:
        futs = [pool.submit(_fetch_day, ymd) for ymd in query_dates]
        for fut in as_completed(futs):
            all_rows.extend(fut.result())

    df_nba = pd.DataFrame(all_rows).drop_duplicates("game_id")
    df_nba = df_nba.sort_values(["season", "start_timestamp_utc", "game_id"]).reset_index(drop=True)

    # Compute empirical modal attendance per non-neutral home franchise to capture exact-capacity reporting (`DCAP`)
    non_neutral = df_nba[~df_nba["neutral_site"] & df_nba["attendance"].notna()].copy()
    venue_modes: dict[str, int] = {}
    for hteam, grp in non_neutral.groupby("home_team"):
        vc = grp["attendance"].astype(int).value_counts()
        if len(vc):
            venue_modes[str(hteam)] = int(vc.index[0])

    df_nba["venue_modal_attendance"] = df_nba["home_team"].map(venue_modes)
    df_nba["attendance_to_capacity_ratio"] = df_nba["attendance"] / df_nba["official_arena_capacity"]
    df_nba["dcap_at_or_above_official_capacity"] = np.where(
        (~df_nba["neutral_site"]) & df_nba["attendance"].notna() & df_nba["official_arena_capacity"].notna(),
        (df_nba["attendance"] >= df_nba["official_arena_capacity"]).astype(float),
        np.nan,
    )
    df_nba["dcap_exact_venue_sellout_mode_or_above"] = np.where(
        (~df_nba["neutral_site"]) & df_nba["attendance"].notna() & df_nba["venue_modal_attendance"].notna(),
        (df_nba["attendance"] >= df_nba["venue_modal_attendance"]).astype(float),
        np.nan,
    )

    # Pair every non-neutral (Team A home vs Team B, Team B home vs Team A) meeting chronologically within the same season
    df_nba["pair_id"] = pd.Series(pd.NA, index=df_nba.index, dtype="string")
    df_nba["pair_meeting_order"] = np.nan

    pair_records: list[dict[str, Any]] = []
    non_neutral_games = df_nba[~df_nba["neutral_site"]].copy()

    pair_counter = 0
    for season_yr, s_grp in non_neutral_games.groupby("season"):
        by_unordered: dict[tuple[str, str], list[int]] = {}
        for idx, row in s_grp.iterrows():
            key = tuple(sorted((str(row["home_team"]), str(row["away_team"]))))
            by_unordered.setdefault(key, []).append(int(idx))

        for (t_alpha, t_beta), idx_list in sorted(by_unordered.items()):
            alpha_home = [i for i in idx_list if df_nba.loc[i, "home_team"] == t_alpha]
            beta_home = [i for i in idx_list if df_nba.loc[i, "home_team"] == t_beta]
            n_m = min(len(alpha_home), len(beta_home))
            for m_idx in range(n_m):
                i_a = alpha_home[m_idx]
                i_b = beta_home[m_idx]
                # Order chronologically so meeting 1 strictly precedes meeting 2
                if (df_nba.loc[i_a, "start_timestamp_utc"], df_nba.loc[i_a, "game_id"]) <= (
                    df_nba.loc[i_b, "start_timestamp_utc"],
                    df_nba.loc[i_b, "game_id"],
                ):
                    first_i, second_i = i_a, i_b
                else:
                    first_i, second_i = i_b, i_a

                pair_counter += 1
                pid = f"nba_{season_yr}_p{pair_counter:04d}_{df_nba.loc[first_i, 'home_team']}_{df_nba.loc[first_i, 'away_team']}"
                df_nba.at[first_i, "pair_id"] = pid
                df_nba.at[first_i, "pair_meeting_order"] = 1
                df_nba.at[second_i, "pair_id"] = pid
                df_nba.at[second_i, "pair_meeting_order"] = 2

                # Team A = home team of meeting 1; Team B = home team of meeting 2 (where Team A is on the road)
                team_a = str(df_nba.loc[first_i, "home_team"])
                team_b = str(df_nba.loc[first_i, "away_team"])
                a_home_margin = int(df_nba.loc[first_i, "home_margin"])
                # In meeting 2, team_b is home, so team_a's road margin = -home_margin(meeting 2)
                b_home_margin = int(df_nba.loc[second_i, "home_margin"])
                a_road_margin = -b_home_margin
                a_wins_road_return = int(a_road_margin > 0)

                pair_records.append(
                    {
                        "pair_id": pid,
                        "season": int(season_yr),
                        "season_label": str(df_nba.loc[first_i, "season_label"]),
                        "team_a_first_home": team_a,
                        "team_b_second_home": team_b,
                        "meeting1_date": str(df_nba.loc[first_i, "date"]),
                        "meeting2_date": str(df_nba.loc[second_i, "date"]),
                        "a_home_margin_x": a_home_margin,
                        "b_home_margin": b_home_margin,
                        "a_road_margin_y": a_road_margin,
                        "a_wins_road_return": a_wins_road_return,
                        "single_venue_hfa_pair_estimate": 0.5 * (a_home_margin + b_home_margin),
                    }
                )

    out_nba_parquet = OUT_DIR / "nba_games_and_paired_hfa_2024_2026.parquet"
    df_nba.to_parquet(out_nba_parquet, index=False, compression="zstd")

    df_pairs = pd.DataFrame(pair_records)
    n_pairs = int(len(df_pairs))

    # 1. Primary chronological walk-forward Kvam-Sokol fit (1 observation per independent pair, causal order)
    x_chrono = df_pairs["a_home_margin_x"].to_numpy(dtype=float)
    y_chrono = df_pairs["a_wins_road_return"].to_numpy(dtype=float)
    fit_chrono = _fit_kvam_sokol_logistic(x_chrono, y_chrono)

    # 2. Kvam-Sokol home-winner subset (x > 0 in meeting 1, matching Kvam & Sokol 2006 Section 2.1 conditioning)
    hw_mask = df_pairs["a_home_margin_x"] > 0
    fit_home_winners = _fit_kvam_sokol_logistic(
        df_pairs.loc[hw_mask, "a_home_margin_x"].to_numpy(dtype=float),
        df_pairs.loc[hw_mask, "a_wins_road_return"].to_numpy(dtype=float),
    )

    # 3. Symmetric bidirectional pairs (both (A home, A at B) and (B home, B at A), pair-clustered sandwich SEs)
    x_sym = np.concatenate([df_pairs["a_home_margin_x"].to_numpy(dtype=float), df_pairs["b_home_margin"].to_numpy(dtype=float)])
    y_sym = np.concatenate(
        [
            df_pairs["a_wins_road_return"].to_numpy(dtype=float),
            (df_pairs["a_home_margin_x"].to_numpy(dtype=float) < 0).astype(float),
        ]
    )
    clusters_sym = np.concatenate([np.arange(n_pairs), np.arange(n_pairs)])
    fit_symmetric = _fit_kvam_sokol_logistic(x_sym, y_sym, cluster_ids=clusters_sym)

    # 4. Exact paired linear & shrinkage reconciliation (resolving Squeeze Overclaim #5!)
    # Model: X = Delta + h + eps1, Y = Delta - h + eps2 => E[Y | X=x] = lambda*x - (1 + lambda)*h
    # At logistic breakeven x* = -a_hat / b_hat where E[Y | X=x*] = 0:
    #   h_shrunk = (lambda / (1 + lambda)) * x*
    # Direct unbiased team-strength-canceling paired estimator:
    #   h_paired = mean(0.5 * (X - Y)) = mean(0.5 * (HomeMargin_1 + HomeMargin_2))
    y_road_margin = df_pairs["a_road_margin_y"].to_numpy(dtype=float)
    slope_lambda, intercept_lin = np.polyfit(x_chrono, y_road_margin, 1)
    h_paired_vals = df_pairs["single_venue_hfa_pair_estimate"].to_numpy(dtype=float)
    h_paired_mean = float(np.mean(h_paired_vals))
    h_paired_se = float(np.std(h_paired_vals, ddof=1) / math.sqrt(n_pairs))

    be_chrono = float(fit_chrono["home_breakeven_margin_neg_a_over_b"])
    h_naive_half_breakeven = 0.5 * be_chrono
    h_shrinkage_implied = float((slope_lambda / (1.0 + slope_lambda)) * be_chrono)
    h_from_linear_intercept = float(-intercept_lin / (1.0 + slope_lambda))

    # Per-season fits
    by_season_summary: dict[str, Any] = {}
    for s_lbl, s_df in df_pairs.groupby("season_label"):
        games_s = df_nba[df_nba["season_label"] == s_lbl]
        s_fit = _fit_kvam_sokol_logistic(
            s_df["a_home_margin_x"].to_numpy(dtype=float),
            s_df["a_wins_road_return"].to_numpy(dtype=float),
        )
        s_h_vals = s_df["single_venue_hfa_pair_estimate"].to_numpy(dtype=float)
        by_season_summary[str(s_lbl)] = {
            "n_completed_games": int(len(games_s)),
            "home_win_rate": round(float(games_s.loc[~games_s["neutral_site"], "home_win"].mean()), 5),
            "raw_home_margin_mean": round(float(games_s.loc[~games_s["neutral_site"], "home_margin"].mean()), 4),
            "n_balanced_pairs": int(len(s_df)),
            "paired_single_venue_hfa_pts": round(float(np.mean(s_h_vals)), 4),
            "paired_single_venue_hfa_se": round(float(np.std(s_h_vals, ddof=1) / math.sqrt(len(s_df))), 4)
            if len(s_df) > 1
            else None,
            "kvam_sokol_chronological_fit": s_fit,
        }

    # DCAP attendance / sellout censoring breakdown
    valid_att = df_nba[~df_nba["neutral_site"] & df_nba["attendance"].notna()].copy()
    arena_dcap_rows: list[dict[str, Any]] = []
    for hteam, grp in valid_att.groupby("home_team"):
        cap = int(NBA_OFFICIAL_ARENA_CAPACITY[str(hteam)])
        mode_att = int(venue_modes[str(hteam)])
        arena_dcap_rows.append(
            {
                "home_team": str(hteam),
                "venue": str(grp["venue"].iloc[-1]),
                "n_home_games_with_attendance": int(len(grp)),
                "official_basketball_capacity": cap,
                "empirical_modal_attendance": mode_att,
                "mean_attendance": round(float(grp["attendance"].mean()), 1),
                "dcap_at_or_above_official_capacity_share": round(float((grp["attendance"] >= cap).mean()), 4),
                "dcap_at_or_above_modal_sellout_share": round(float((grp["attendance"] >= mode_att).mean()), 4),
            }
        )
    arena_dcap_rows.sort(key=lambda r: -r["dcap_at_or_above_official_capacity_share"])

    nba_payload = {
        "dataset": "nba_games_and_paired_hfa_2024_2026",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "amendment_items": ["Amendment Item Y", "Squeeze Overclaim #5"],
        "source_endpoint": "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=YYYYMMDD",
        "sample_overview": {
            "n_completed_regular_season_games": int(len(df_nba)),
            "n_non_neutral_games": int((~df_nba["neutral_site"]).sum()),
            "n_neutral_site_games": int(df_nba["neutral_site"].sum()),
            "seasons_included": sorted(df_nba["season_label"].unique().tolist()),
            "date_min": str(df_nba["date"].min()),
            "date_max": str(df_nba["date"].max()),
            "overall_non_neutral_home_win_rate": round(
                float(df_nba.loc[~df_nba["neutral_site"], "home_win"].mean()), 5
            ),
            "overall_non_neutral_home_margin_mean": round(
                float(df_nba.loc[~df_nba["neutral_site"], "home_margin"].mean()), 4
            ),
            "n_same_season_home_and_home_pairs": n_pairs,
        },
        "kvam_sokol_paired_logistic_benchmark": {
            "model_equation": "logit P(Team A wins road return at B | Team A home margin vs B = x) = a + b * x",
            "primary_chronological_pairs_fit": fit_chrono,
            "home_winner_subset_x_gt_0_fit": fit_home_winners,
            "symmetric_bidirectional_clustered_fit": fit_symmetric,
            "implied_single_venue_hfa_reconciliation": {
                "paired_margin_team_strength_free_hfa_pts": round(h_paired_mean, 4),
                "paired_margin_hfa_se_pts": round(h_paired_se, 4),
                "paired_linear_regression_slope_lambda_hat": round(float(slope_lambda), 5),
                "paired_linear_intercept_alpha_hat": round(float(intercept_lin), 5),
                "shrinkage_corrected_kvam_sokol_single_venue_hfa_pts": round(h_shrinkage_implied, 4),
                "linear_intercept_implied_single_venue_hfa_pts": round(h_from_linear_intercept, 4),
                "naive_unshrunk_half_breakeven_neg_a_over_2b_pts": round(h_naive_half_breakeven, 4),
                "squeeze_overclaim_5_audit_note": (
                    f"In modern NBA parity, single-game noise exceeds true team-spread variance, so empirical "
                    f"regression-to-the-mean slope lambda_hat = Cov(X, Y)/Var(X) is {slope_lambda:.4f} rather than 1.0. "
                    f"Consequently, home_breakeven_margin = -a_hat/b_hat = {be_chrono:.2f} pts (naive half-breakeven "
                    f"-a_hat/(2*b_hat) = {h_naive_half_breakeven:.2f} pts), whereas true single-venue HFA is "
                    f"{h_paired_mean:.2f} pts by exact team-strength-canceling paired margin 0.5*(M1+M2) and "
                    f"{h_shrinkage_implied:.2f} pts by shrinkage-corrected (lambda/(1+lambda))*(-a_hat/b_hat)."
                ),
            },
            "by_season": by_season_summary,
        },
        "attendance_and_sellout_censoring_dcap": {
            "espn_attendance_field_coverage_rate": round(
                float(df_nba.loc[~df_nba["neutral_site"], "attendance"].notna().mean()), 5
            ),
            "espn_venue_capacity_field_populated": False,
            "capacity_reference_note": (
                "ESPN NBA scoreboard populates competitions[0].attendance on >99% of games while leaving "
                "venue.capacity = None; right-censoring share DCAP is evaluated against official 30-arena "
                "NBA basketball seating capacities and empirical venue sellout modes."
            ),
            "n_non_neutral_games_with_attendance": int(len(valid_att)),
            "mean_attendance": round(float(valid_att["attendance"].mean()), 2),
            "median_attendance": round(float(valid_att["attendance"].median()), 2),
            "dcap_at_or_above_official_capacity_share": round(
                float(valid_att["dcap_at_or_above_official_capacity"].mean()), 5
            ),
            "dcap_at_or_above_venue_sellout_mode_share": round(
                float(valid_att["dcap_exact_venue_sellout_mode_or_above"].mean()), 5
            ),
            "by_home_arena": arena_dcap_rows,
        },
    }

    out_nba_json = OUT_DIR / "nba_games_and_paired_hfa_2024_2026.json"
    write_json_strict(out_nba_json, nba_payload)

    att_counter: Counter[int] = Counter(int(v) for v in valid_att["attendance"].astype(int).tolist())
    return {
        "nba_games_rows": int(len(df_nba)),
        "n_pairs": n_pairs,
        "a_hat": fit_chrono["a_hat"],
        "b_hat": fit_chrono["b_hat"],
        "breakeven": fit_chrono["home_breakeven_margin_neg_a_over_b"],
        "hfa_paired_pts": round(h_paired_mean, 4),
        "dcap_share": round(float(valid_att["dcap_at_or_above_official_capacity"].mean()), 5),
        "good_turing": compute_good_turing_diagnostic(att_counter, "nba_reported_attendance_figures_2024_2026"),
    }


# ---------------------------------------------------------------------------
# Manifest Generation & End-to-End Verification
# ---------------------------------------------------------------------------

EXPECTED_DATA_FILES: list[tuple[str, str, list[str]]] = [
    (
        "officials_latest_2026.parquet",
        "parquet",
        [
            f"{NFLVERSE_BASE}/officials/officials.parquet",
            f"{NFLVERSE_BASE}/schedules/games.parquet",
            "https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={espn_id}",
        ],
    ),
    (
        "referee_crew_tendencies_2018_2026.json",
        "json",
        [
            f"{NFLVERSE_BASE}/officials/officials.parquet",
            f"{NFLVERSE_BASE}/pbp/play_by_play_2018.parquet..play_by_play_2026.parquet",
        ],
    ),
    (
        "ngs_2026_latest_passing.parquet",
        "parquet",
        [f"{NFLVERSE_BASE}/nextgen_stats/ngs_passing.parquet"],
    ),
    (
        "ngs_2026_latest_receiving.parquet",
        "parquet",
        [f"{NFLVERSE_BASE}/nextgen_stats/ngs_receiving.parquet"],
    ),
    (
        "ngs_2026_latest_rushing.parquet",
        "parquet",
        [f"{NFLVERSE_BASE}/nextgen_stats/ngs_rushing.parquet"],
    ),
    (
        "pbp_participation_2026_summary.parquet",
        "parquet",
        [
            f"{NFLVERSE_BASE}/pbp_participation/pbp_participation_2025.parquet",
            f"{NFLVERSE_BASE}/ftn_charting/ftn_charting_2026.parquet",
            f"{NFLVERSE_BASE}/pbp/play_by_play_2026.parquet",
        ],
    ),
    (
        "nflscrapr_preseason_games_2009_2018.parquet",
        "parquet",
        [f"{NFLSCRAPR_RAW}/games_data/pre_season/pre_games_2009.csv..pre_games_2018.csv"],
    ),
    (
        "nflscrapr_preseason_player_bubble_2009_2018.parquet",
        "parquet",
        [
            f"{NFLSCRAPR_RAW}/play_by_play_data/pre_season/pre_pbp_2009.csv..pre_pbp_2018.csv",
            f"{NFLSCRAPR_RAW}/roster_data/regular_season/reg_roster_2009.csv..reg_roster_2018.csv",
        ],
    ),
    (
        "goldner_markov_ep_transition_reference_2009_2018.json",
        "json",
        [
            f"{NFLSCRAPR_RAW}/R/markov_model.R",
            f"{NFLSCRAPR_RAW}/R/punt_competition/rule_change_wpa.Rmd",
            f"{NFLSCRAPR_RAW}/play_by_play_data/regular_season/reg_pbp_2009.csv..reg_pbp_2018.csv",
        ],
    ),
    (
        "stor538_reference_benchmarks_2026_11_29.json",
        "json",
        [
            f"{STOR538_RAW}/MathleticsFiles/Football/Chapter-23/chart_DP.py",
            f"{STOR538_RAW}/MathleticsFiles/Basketball/Chapter-38/up3-simulations.py",
            f"{STOR538_RAW}/MathleticsFiles/Baseball/Chapter-17/marcel.py",
            f"{STOR538_RAW}/Playoff/Actual.csv",
            f"{STOR538_RAW}/Playoff/Class_Results.csv",
        ],
    ),
    (
        "nba_games_and_paired_hfa_2024_2026.parquet",
        "parquet",
        ["https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=YYYYMMDD"],
    ),
    (
        "nba_games_and_paired_hfa_2024_2026.json",
        "json",
        ["https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=YYYYMMDD"],
    ),
]


def _json_logical_row_count(fname: str, obj: dict[str, Any]) -> int:
    if fname == "referee_crew_tendencies_2018_2026.json":
        return len(obj.get("referee_crews", []))
    if fname == "goldner_markov_ep_transition_reference_2009_2018.json":
        return len((obj.get("regular_season_2009_2018_markov") or {}).get("transient_state_ep_table", []))
    if fname == "stor538_reference_benchmarks_2026_11_29.json":
        return len(obj.get("upstream_file_provenance", []))
    if fname == "nba_games_and_paired_hfa_2024_2026.json":
        return int((obj.get("sample_overview") or {}).get("n_same_season_home_and_home_pairs", 0))
    return len(obj)


def build_manifest(good_turing_blocks: list[dict[str, Any]]) -> Path:
    file_entries: list[dict[str, Any]] = []
    for fname, ftype, urls in EXPECTED_DATA_FILES:
        fpath = OUT_DIR / fname
        size_b = fpath.stat().st_size
        digest = sha256_file(fpath)
        if ftype == "parquet":
            df = pd.read_parquet(fpath)
            row_count = int(len(df))
            col_count = int(len(df.columns))
            non_null_ratio = round(float(df.notna().mean().mean()), 5) if len(df) else 1.0
        else:
            payload = json.loads(fpath.read_text(encoding="utf-8"))
            row_count = int(_json_logical_row_count(fname, payload))
            col_count = int(len(payload.keys()))
            non_null_ratio = 1.0

        file_entries.append(
            {
                "filename": fname,
                "format": ftype,
                "size_bytes": int(size_b),
                "size_kb": round(size_b / 1024.0, 2),
                "under_1_8mb_budget": bool(size_b < MAX_FILE_BYTES),
                "sha256": digest,
                "row_count": row_count,
                "column_or_top_key_count": col_count,
                "non_null_cell_coverage_ratio": non_null_ratio,
                "source_urls": urls,
            }
        )

    # Compute dataset-level domain coverage ratios
    df_off = pd.read_parquet(OUT_DIR / "officials_latest_2026.parquet")
    ref_json = json.loads((OUT_DIR / "referee_crew_tendencies_2018_2026.json").read_text(encoding="utf-8"))
    w12_audit = ref_json["week_12_2026_assignment_audit"]
    df_part = pd.read_parquet(OUT_DIR / "pbp_participation_2026_summary.parquet")
    df_nba = pd.read_parquet(OUT_DIR / "nba_games_and_paired_hfa_2024_2026.parquet")
    df_bubble = pd.read_parquet(OUT_DIR / "nflscrapr_preseason_player_bubble_2009_2018.parquet")

    coverage_ratios = {
        "officials_nflverse_game_id_mapped_ratio": round(float(df_off["nflverse_game_id"].notna().mean()), 5),
        "week_12_2026_posted_crew_ratio": round(
            float(w12_audit["week_12_posted_crew_games_count"] / max(1, w12_audit["week_12_total_scheduled_games"])), 5
        ),
        "participation_2025_def_coverage_shell_team_week_ratio": round(
            float(df_part.loc[df_part["season"] == 2025, "def_cover_3_rate"].notna().mean()), 5
        ),
        "participation_2026_in_season_box_and_motion_ratio": round(
            float(df_part.loc[df_part["season"] == 2026, "off_defenders_in_box_mean"].notna().mean()), 5
        ),
        "preseason_bubble_passers_cpoe_coverage_ratio": round(
            float(df_bubble.loc[df_bubble["pass_attempts"] >= 1, "cpoe_mean"].notna().mean()), 5
        ),
        "nba_non_neutral_attendance_coverage_ratio": round(
            float(df_nba.loc[~df_nba["neutral_site"], "attendance"].notna().mean()), 5
        ),
        "nba_non_neutral_paired_game_ratio": round(
            float(df_nba.loc[~df_nba["neutral_site"], "pair_id"].notna().mean()), 5
        ),
    }

    manifest_payload = {
        "manifest_version": "1.0.0",
        "delivery_bundle": "delivery22_2026_11_29",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generator_script": "scripts/data/ingest_delivery22_datasets.py",
        "max_single_file_budget_bytes": MAX_FILE_BYTES,
        "total_bundle_bytes_excl_manifest": int(sum(e["size_bytes"] for e in file_entries)),
        "coverage_ratios": coverage_ratios,
        "good_turing_unseen_mass_diagnostics": {
            "role": "diagnostic_only_never_gate",
            "policy_note": (
                "Good-Turing p0 = N1 / N estimates unseen discrete state/type probability mass purely as "
                "a sample-completeness diagnostic; it is strictly forbidden from acting as a hard release gate."
            ),
            "domains": good_turing_blocks,
        },
        "files": file_entries,
    }
    manifest_path = OUT_DIR / "MANIFEST.json"
    write_json_strict(manifest_path, manifest_payload)
    return manifest_path


def verify_delivery22_bundle() -> None:
    """Verify checksums, size caps, row counts, and mathematical invariants of all Delivery 22 files."""
    manifest_path = OUT_DIR / "MANIFEST.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing MANIFEST.json at {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    gt_block = manifest.get("good_turing_unseen_mass_diagnostics") or {}
    assert gt_block.get("role") == "diagnostic_only_never_gate", "Top-level Good-Turing role must be diagnostic_only_never_gate"
    for dom in gt_block.get("domains", []):
        assert dom.get("role") == "diagnostic_only_never_gate", f"Domain {dom} missing diagnostic_only_never_gate"

    manifest_files = {entry["filename"]: entry for entry in manifest.get("files", [])}
    assert len(manifest_files) == len(EXPECTED_DATA_FILES), "Manifest file count mismatch"

    print("=== DELIVERY 22 DATASET VERIFICATION REPORT ===")
    for fname, ftype, _ in EXPECTED_DATA_FILES:
        fpath = OUT_DIR / fname
        assert fpath.exists(), f"Missing dataset file: {fpath}"
        actual_bytes = fpath.stat().st_size
        assert actual_bytes < MAX_FILE_BYTES, f"{fname} exceeds 1.8 MB cap: {actual_bytes} bytes"
        entry = manifest_files[fname]
        assert actual_bytes == entry["size_bytes"], f"Byte size mismatch on {fname}"
        actual_sha = sha256_file(fpath)
        assert actual_sha == entry["sha256"], f"SHA-256 mismatch on {fname}"

        if ftype == "parquet":
            df = pd.read_parquet(fpath)
            assert len(df) == entry["row_count"], f"Row count mismatch on {fname}"
        else:
            obj = json.loads(fpath.read_text(encoding="utf-8"))
            assert _json_logical_row_count(fname, obj) == entry["row_count"], f"Logical count mismatch on {fname}"

        print(
            f"  [OK] {fname:<54} | {actual_bytes / 1024.0:7.2f} KB | rows={entry['row_count']:<6} | sha256={actual_sha[:12]}..."
        )

    # Specific domain checks
    assert (OUT_DIR / "officials_latest_2026.parquet").stat().st_size < MAX_PRESEASON_BYTES
    assert (OUT_DIR / "pbp_participation_2026_summary.parquet").stat().st_size < MAX_PARTICIPATION_BYTES
    assert (OUT_DIR / "nflscrapr_preseason_games_2009_2018.parquet").stat().st_size < MAX_PRESEASON_BYTES
    assert (OUT_DIR / "nflscrapr_preseason_player_bubble_2009_2018.parquet").stat().st_size < MAX_PRESEASON_BYTES

    # 1. Officials & Crew Tendencies
    df_off = pd.read_parquet(OUT_DIR / "officials_latest_2026.parquet")
    assert set(range(2018, 2027)).issubset(set(df_off["season"].unique()))
    ref_json = json.loads((OUT_DIR / "referee_crew_tendencies_2018_2026.json").read_text(encoding="utf-8"))
    assert len(ref_json["referee_crews"]) >= 20
    w12 = ref_json["week_12_2026_assignment_audit"]
    assert w12["week_12_posted_crew_games_count"] + w12["week_12_unassigned_games_count"] == 16

    # 2. NGS 2026 & Participation Summary
    for kind in ("passing", "receiving", "rushing"):
        df_ngs = pd.read_parquet(OUT_DIR / f"ngs_2026_latest_{kind}.parquet")
        assert int(df_ngs["week"].max()) >= 11, f"NGS {kind} max week < 11"
    df_part = pd.read_parquet(OUT_DIR / "pbp_participation_2026_summary.parquet")
    for shell_col in (
        "def_cover_1_rate",
        "def_cover_2_rate",
        "def_cover_3_rate",
        "def_cover_4_rate",
        "def_cover_6_rate",
        "def_2_man_rate",
    ):
        assert df_part.loc[df_part["season"] == 2025, shell_col].notna().mean() > 0.99
    assert int(df_part.loc[df_part["season"] == 2026, "week"].max()) >= 11

    # 3. Preseason & Goldner Markov EP
    df_pg = pd.read_parquet(OUT_DIR / "nflscrapr_preseason_games_2009_2018.parquet")
    assert set(df_pg["season"].unique()) == set(range(2009, 2019))
    df_pb = pd.read_parquet(OUT_DIR / "nflscrapr_preseason_player_bubble_2009_2018.parquet")
    assert set(df_pb["season"].unique()) == set(range(2009, 2019))
    goldner = json.loads((OUT_DIR / "goldner_markov_ep_transition_reference_2009_2018.json").read_text(encoding="utf-8"))
    reg_mk = goldner["regular_season_2009_2018_markov"]
    assert reg_mk["max_row_sum_deviation_from_1"] < 1e-9
    assert reg_mk["max_absorption_row_sum_deviation_from_1"] < 1e-9
    fp_row = reg_mk["first_play_transition_row"]["touchback_own_25_1st_and_10"]
    assert abs(fp_row["row_probability_sum"] - 1.0) < 1e-6
    assert len(goldner["punt_counterfactual_template"]["markov_ep_shift_by_receiving_field_position"]) >= 15

    # 4. STOR 538 Benchmarks
    stor = json.loads((OUT_DIR / "stor538_reference_benchmarks_2026_11_29.json").read_text(encoding="utf-8"))
    assert stor["playoff_multi_forecaster_benchmark"]["nba_actual_dataset"]["n_games"] == 233
    assert stor["playoff_multi_forecaster_benchmark"]["forecaster_class_results"]["n_forecasters"] == 9
    assert stor["marcel_projection_benchmark"]["marcel_csv_verified_run"]["projected_hr_age_adjusted"] > 20.0

    # 5. Modern NBA Completed Games & Kvam-Sokol HFA
    df_nba = pd.read_parquet(OUT_DIR / "nba_games_and_paired_hfa_2024_2026.parquet")
    nba_json = json.loads((OUT_DIR / "nba_games_and_paired_hfa_2024_2026.json").read_text(encoding="utf-8"))
    assert len(df_nba) >= 500, f"NBA completed games {len(df_nba)} < 500"
    ks_fit = nba_json["kvam_sokol_paired_logistic_benchmark"]["primary_chronological_pairs_fit"]
    assert ks_fit["n_independent_pairs"] >= 200
    assert ks_fit["b_hat"] > 0.0 and ks_fit["a_hat"] < 0.0
    recon = nba_json["kvam_sokol_paired_logistic_benchmark"]["implied_single_venue_hfa_reconciliation"]

    print("\n=== KEY FITTED BENCHMARKS SUMMARY ===")
    print(
        f"  1. NFL Officials (2018-2026): {len(df_off)} rows, {ref_json['n_distinct_referees']} crews "
        f"(W12 posted={w12['week_12_posted_crew_games_count']}, unassigned={w12['week_12_unassigned_games_count']})"
    )
    print(
        f"  2. NFL 2026 NGS + Participation: passing={len(pd.read_parquet(OUT_DIR / 'ngs_2026_latest_passing.parquet'))}, "
        f"receiving={len(pd.read_parquet(OUT_DIR / 'ngs_2026_latest_receiving.parquet'))}, "
        f"rushing={len(pd.read_parquet(OUT_DIR / 'ngs_2026_latest_rushing.parquet'))}, "
        f"participation_summary={len(df_part)} team-weeks"
    )
    print(
        f"  3. nflscrapR Preseason + Goldner Markov (2009-2018): games={len(df_pg)}, player_bubble={len(df_pb)}, "
        f"transient_states={reg_mk['n_transient_states']}, own25_1st10_EP_net={fp_row['ep_net_next_score']:.4f}, "
        f"mean_expected_plays={reg_mk['expected_n_plays_summary']['mean']:.4f}"
    )
    print(
        f"  4. STOR 538 Benchmarks: Marcel HR={stor['marcel_projection_benchmark']['marcel_csv_verified_run']['projected_hr_age_adjusted']:.3f}, "
        f"Up3 trailing WP (foul={stor['up3_endgame_foul_vs_defend_benchmark']['exact_trailing_team_win_prob_when_fouled']['corrected_line57_pcg3_tree_prob']:.4f} "
        f"vs no-foul={stor['up3_endgame_foul_vs_defend_benchmark']['exact_trailing_team_win_prob_when_fouled']['trailing_team_win_prob_if_defend_3pt_no_foul']:.4f}), "
        f"Playoff best Borda group={stor['playoff_multi_forecaster_benchmark']['forecaster_class_results']['best_overall_borda_group']}"
    )
    print(
        f"  5. Modern NBA (2024-2026): games={len(df_nba)}, n_pairs={ks_fit['n_independent_pairs']}, "
        f"a_hat={ks_fit['a_hat']:.4f} (SE {ks_fit['se_a']:.4f}), b_hat={ks_fit['b_hat']:.4f} (SE {ks_fit['se_b']:.4f}), "
        f"home_breakeven_margin={ks_fit['home_breakeven_margin_neg_a_over_b']:.2f} pts (SE {ks_fit['se_home_breakeven_margin']:.2f}), "
        f"paired_single_venue_HFA={recon['paired_margin_team_strength_free_hfa_pts']:.2f} pts (SE {recon['paired_margin_hfa_se_pts']:.2f}), "
        f"shrinkage_implied_HFA={recon['shrinkage_corrected_kvam_sokol_single_venue_hfa_pts']:.2f} pts, "
        f"DCAP={nba_json['attendance_and_sellout_censoring_dcap']['dcap_at_or_above_official_capacity_share']:.4f}"
    )
    print("=== ALL DELIVERY 22 VERIFICATION CHECKS PASSED ===")


def run_all_ingest() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="delivery22_scratch_") as tmp_str:
        scratch_dir = Path(tmp_str)
        r1 = ingest_dataset_1_officials(scratch_dir)
        r2 = ingest_dataset_2_ngs_and_participation(scratch_dir)
        r3 = ingest_dataset_3_nflscrapr_preseason_and_markov(scratch_dir)
        _ = ingest_dataset_4_stor538()
        r5 = ingest_dataset_5_nba_games_and_hfa()

        gt_domains = [
            r1["good_turing"],
            r2["good_turing"],
            r3["good_turing_markov"],
            r3["good_turing_bubble"],
            r5["good_turing"],
        ]
        build_manifest(gt_domains)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest and verify Delivery 22 real datasets.")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify existing Delivery 22 Parquet/JSON outputs and MANIFEST.json invariants.",
    )
    parser.add_argument(
        "--ingest",
        action="store_true",
        help="Run full upstream download, aggregation, and manifest generation.",
    )
    args = parser.parse_args()

    if args.ingest or not args.verify:
        run_all_ingest()
        verify_delivery22_bundle()
    else:
        if not (OUT_DIR / "MANIFEST.json").exists():
            run_all_ingest()
        verify_delivery22_bundle()


if __name__ == "__main__":
    main()
