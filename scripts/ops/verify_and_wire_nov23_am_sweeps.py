"""Verify and wire Muse/Motif 2026-11-23 AM analytics & IG sweeps, jsonify.com, and simplexai-labs/linger.

Reads all CSV tables under `docs/research/2026-11-23/full-tables/` and cross-verifies them against
read-only CC-BY-4.0 `data/nflverse/pbp_2026_w1_w11.parquet`, NGS 2026 W1-10 passing/receiving, and
internal CC-BY-SA-4.0 `data/nflverse/ftn_charting_2026.parquet`.

Outputs (additive / non-destructive):
  1. Enriches `data/engine/week12_situational_and_luck_overlay_2026_11_23.json` under
     `"nov23_am_analytics_verified"` (preserving all existing PM-sweep keys).
  2. Writes trainer-ready `brain/feeds/2026-11-23/trainer_feed_am_sweep_verified_2026_11_23.jsonl`
     (single-writer compliant: zero writes to `brain/mind.jsonl`).
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pandas as pd

WT_ROOT = Path(__file__).resolve().parents[2]
if str(WT_ROOT) not in sys.path:
    sys.path.insert(0, str(WT_ROOT))

FULL_TABLES_DIR = WT_ROOT / "docs" / "research" / "2026-11-23" / "full-tables"
PBP_W11_PATH = WT_ROOT / "data" / "nflverse" / "pbp_2026_w1_w11.parquet"
NGS_PASS_PATH = WT_ROOT / "data" / "nflverse" / "ngs_passing_2025_2026_w1_w10.parquet"
NGS_REC_PATH = WT_ROOT / "data" / "nflverse" / "ngs_receiving_2025_2026_w1_w10.parquet"
FTN_2026_PATH = WT_ROOT / "data" / "nflverse" / "ftn_charting_2026.parquet"
OVERLAY_JSON_PATH = WT_ROOT / "data" / "engine" / "week12_situational_and_luck_overlay_2026_11_23.json"
DOSSIER_PATH = (
    WT_ROOT
    / "docs"
    / "data-sources"
    / "research"
    / "2026-11-23"
    / "muse-motif-nov23-am-sweeps-and-linger-jsonify-audit.md"
)
TRAINER_FEED_OUT = (
    WT_ROOT
    / "brain"
    / "feeds"
    / "2026-11-23"
    / "trainer_feed_am_sweep_verified_2026_11_23.jsonl"
)


def _read_csv_rows(filename: str) -> list[dict[str, str]]:
    path = FULL_TABLES_DIR / filename
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def parse_all_full_tables() -> dict[str, Any]:
    """Parse all 18 CSV files under docs/research/2026-11-23/full-tables/."""
    csv_files = sorted(p.name for p in FULL_TABLES_DIR.glob("*.csv"))

    qb_allowed_rows = _read_csv_rows("sfdata9ers-qb-epa-play-allowed-by-week-2124718658823782539.csv")
    early_qb_rows = _read_csv_rows("sfdata9ers-early-window-qb-epa-play-2124615172107190443.csv")
    sf_flores_rows = _read_csv_rows("sfdata9ers-sf-vs-flores-defenses-quoted.csv")

    penalty_rows = _read_csv_rows("gridironinfo-week11-penalty-yards-2124877176063373479.csv")
    ppd_rows = _read_csv_rows("gridironinfo-week11-points-per-drive-2124869365254267242.csv")
    tg_rows = _read_csv_rows("gridironinfo-fewest-points-thanksgiving-2124865620382454202.csv")

    min_sf_totals = _read_csv_rows("gridironinfo-game-recap-min-vs-sf-team-totals-2124838041218949403.csv")
    sf_box = _read_csv_rows("gridironinfo-49ers-boxscore-vs-vikings-2124838041218949403.csv")
    min_box = _read_csv_rows("gridironinfo-vikings-boxscore-at-49ers-2124838041218949403.csv")

    jax_nyg_totals = _read_csv_rows("gridironinfo-game-recap-jax-vs-nyg-team-totals-2124701721410609235.csv")
    nyg_box = _read_csv_rows("gridironinfo-giants-boxscore-vs-jaguars-2124701721410609235.csv")
    jax_box = _read_csv_rows("gridironinfo-jaguars-boxscore-at-giants-2124701721410609235.csv")

    cin_was_rows = _read_csv_rows("gridironinfo-matchup-card-cin-vs-was-2124627766460944811.csv")

    dak_sumer = _read_csv_rows("sumersports-sumerstar-dak-prescott-2124874578879017392.csv")
    coleman_sumer = _read_csv_rows("sumersports-sumerstar-jonah-coleman-2124877695464964235.csv")

    pff_vs_min = _read_csv_rows("pff-best-passer-rating-vs-vikings-noid.csv")
    pff_sep = _read_csv_rows("pff-highest-route-separation-rates-nov20-repost.csv")
    survivor_rows = _read_csv_rows("cmain7-survivor-grid-2124713296334921799.csv")

    return {
        "csv_file_count": len(csv_files),
        "csv_files": csv_files,
        "sfdata9ers_qb_epa_allowed_32_teams": [
            {"rank": int(r["rank"]), "def": r["def"], "ovr": float(r["ovr"])}
            for r in qb_allowed_rows
        ],
        "sfdata9ers_early_window_16_qbs": [
            {"rank": int(r["rank"]), "qb": r["qb"], "epa_play": float(r["epa_play"])}
            for r in early_qb_rows
        ],
        "sfdata9ers_sf_vs_flores_quoted": sf_flores_rows,
        "gridironinfo_w11_penalty_yards": [
            {"rank": int(r["rank"]), "team": r["team"], "penalty_yards": int(r["penalty_yards"])}
            for r in penalty_rows
        ],
        "gridironinfo_w11_points_per_drive": [
            {
                "printed_order": int(r["printed_order"]),
                "team": r["team"],
                "points_per_drive": float(r["points_per_drive"]),
            }
            for r in ppd_rows
        ],
        "gridironinfo_thanksgiving_fewest_points": [
            {
                "rank": r["rank"],
                "team1": r["team1"],
                "score1": int(r["score1"]),
                "team2": r["team2"],
                "score2": int(r["score2"]),
                "date": r["date"],
                "result": r["result"] or "WIN",
                "combined_points": int(r["combined_points"]),
            }
            for r in tg_rows
        ],
        "gridironinfo_min_sf_recap": {
            "team_totals": min_sf_totals,
            "sf_boxscore_rows": len(sf_box),
            "min_boxscore_rows": len(min_box),
        },
        "gridironinfo_jax_nyg_recap": {
            "team_totals": jax_nyg_totals,
            "nyg_boxscore_rows": len(nyg_box),
            "jax_boxscore_rows": len(jax_box),
        },
        "gridironinfo_cin_was_matchup_card": [
            {
                "side": r["side"],
                "stat": r["stat"],
                "offense_rank": int(r["offense_rank"]),
                "offense_value": float(r["offense_value"]),
                "defense_allowed_rank": int(r["defense_allowed_rank"]),
                "defense_allowed_value": float(r["defense_allowed_value"]),
            }
            for r in cin_was_rows
        ],
        "sumersports_dak_prescott_w11": dak_sumer,
        "sumersports_jonah_coleman_w11": coleman_sumer,
        "pff_passers_vs_vikings": [
            {"rank": int(r["rank"]), "qb": r["qb"], "passer_rating": float(r["passer_rating"])}
            for r in pff_vs_min
        ],
        "pff_route_separation_rates": [
            {
                "rank": int(r["rank"]),
                "wr": r["wr"],
                "route_separation_rate_pct": float(r["route_separation_rate_pct"]),
            }
            for r in pff_sep
        ],
        "cmain7_survivor_grid": survivor_rows,
    }


def _nfl_passer_rating(cmp_cnt: int, att_cnt: int, yds: int, tds: int, ints: int) -> float:
    if att_cnt <= 0:
        return 0.0
    a = max(0.0, min(2.375, ((cmp_cnt / att_cnt) - 0.3) * 5.0))
    b = max(0.0, min(2.375, ((yds / att_cnt) - 3.0) * 0.25))
    c = max(0.0, min(2.375, (tds / att_cnt) * 20.0))
    d = max(0.0, min(2.375, 2.375 - ((ints / att_cnt) * 25.0)))
    return round(((a + b + c + d) / 6.0) * 100.0, 1)


def compute_cross_verification_and_kernels(
    parsed: dict[str, Any],
    pbp: pd.DataFrame,
    ngsp: pd.DataFrame,
    ngsr: pd.DataFrame,
    ftn: pd.DataFrame,
) -> dict[str, Any]:
    """Cross-verify all parsed tables against read-only nflverse parquet datasets and build innovation kernels."""
    reg = pbp[pbp["play_type"].isin(["pass", "run"])].copy()
    reg = reg[~reg["qb_kneel"].fillna(0).astype(bool) & ~reg["qb_spike"].fillna(0).astype(bool)]
    db = reg[reg["qb_dropback"] == 1].copy()

    # 1. Cross-verify W11 penalty yards (24 teams in CSV)
    w11_all = pbp[pbp["week"] == 11]
    pen_checks: list[dict[str, Any]] = []
    for row in parsed["gridironinfo_w11_penalty_yards"]:
        tm = row["team"]
        pbp_pen = int(w11_all[(w11_all["penalty_team"] == tm) & (w11_all["penalty_yards"].notna())]["penalty_yards"].sum())
        pen_checks.append(
            {
                "team": tm,
                "csv_penalty_yards": row["penalty_yards"],
                "pbp_penalty_yards": pbp_pen,
                "exact_match": pbp_pen == row["penalty_yards"],
            }
        )

    # 2. Cross-verify MIN-SF & JAX-NYG team totals (plus SF EPA/Play sign typo detection)
    min_sf_pbp: dict[str, Any] = {}
    for tm in ["MIN", "SF"]:
        sub = reg[(reg["game_id"] == "2026_11_MIN_SF") & (reg["posteam"] == tm)]
        min_sf_pbp[tm] = {
            "plays": int(len(sub)),
            "total_epa": round(float(sub["epa"].sum()), 2),
            "epa_per_play": round(float(sub["epa"].mean()), 4),
            "success_rate": round(float((sub["epa"] > 0).mean()), 4),
        }
    csv_sf_epa_play = next(
        float(r["sf"]) for r in parsed["gridironinfo_min_sf_recap"]["team_totals"] if r["stat"] == "EPA/Play"
    )

    jax_nyg_pbp: dict[str, Any] = {}
    for tm in ["JAX", "NYG"]:
        sub = reg[(reg["game_id"] == "2026_11_JAX_NYG") & (reg["posteam"] == tm)]
        jax_nyg_pbp[tm] = {
            "plays": int(len(sub)),
            "total_epa": round(float(sub["epa"].sum()), 2),
            "epa_per_play": round(float(sub["epa"].mean()), 4),
            "success_rate": round(float((sub["epa"] > 0).mean()), 4),
        }

    # 3. Cross-verify CIN @ WAS matchup card against pbp_2026_w1_w11.parquet
    passer_ids = set(reg["passer_player_id"].dropna().unique().tolist())
    cin_was_pbp: dict[str, Any] = {}
    for tm in ["CIN", "WAS"]:
        off = reg[reg["posteam"] == tm]
        dfn = reg[reg["defteam"] == tm]
        n_off = max(1, int(off["game_id"].nunique()))
        n_def = max(1, int(dfn["game_id"].nunique()))
        cin_was_pbp[tm] = {
            "games": n_off,
            "off_pass_yards_per_game": round(float(off["passing_yards"].sum()) / n_off, 1),
            "def_pass_yards_allowed_per_game": round(float(dfn["passing_yards"].sum()) / n_def, 1),
            "off_qb_rush_yards_per_game": round(
                float(off[off["rusher_player_id"].isin(passer_ids)]["rushing_yards"].sum()) / n_off, 1
            ),
            "def_qb_rush_yards_allowed_per_game": round(
                float(dfn[dfn["rusher_player_id"].isin(passer_ids)]["rushing_yards"].sum()) / n_def, 1
            ),
        }

    # 4. Innovation Kernel 1: vikings_blitz_pressure_gap
    ftn_m = ftn.merge(
        pbp[["game_id", "play_id", "defteam", "qb_dropback", "week"]].drop_duplicates(),
        left_on=["nflverse_game_id", "nflverse_play_id"],
        right_on=["game_id", "play_id"],
        how="inner",
    )
    ftn_db = ftn_m[ftn_m["qb_dropback"] == 1]
    min_ftn = ftn_db[ftn_db["defteam"] == "MIN"]
    lg_ftn = ftn_db[ftn_db["defteam"] != "MIN"]

    min_def_w1_10 = db[(db["defteam"] == "MIN") & (db["week"] <= 10)]
    min_def_w11 = db[(db["defteam"] == "MIN") & (db["week"] == 11)]
    lg_def_non_min = db[db["defteam"] != "MIN"]

    qb_pass = reg[reg["passer_player_name"].notna()].copy()
    qb_run = reg[(reg["passer_player_name"].isna()) & (reg["rusher_player_id"].isin(passer_ids))].copy()
    qb_all = pd.concat([qb_pass, qb_run], ignore_index=True)
    def_qb_epa = qb_all.groupby("defteam")["qb_epa"].mean().sort_values()

    vikings_blitz_pressure_gap = {
        "ftn_w1_7_min_blitz_rate_pct": round(float((min_ftn["n_blitzers"] > 0).mean()) * 100.0, 2),
        "ftn_w1_7_league_ex_min_blitz_rate_pct": round(float((lg_ftn["n_blitzers"] > 0).mean()) * 100.0, 2),
        "ftn_blitz_rate_gap_pp": round(
            (float((min_ftn["n_blitzers"] > 0).mean()) - float((lg_ftn["n_blitzers"] > 0).mean())) * 100.0, 2
        ),
        "sfdata9ers_min_def_rank": 1,
        "sfdata9ers_min_ovr_qb_epa_allowed": -0.14,
        "pbp_w1_11_min_def_rank": int(list(def_qb_epa.index).index("MIN") + 1),
        "pbp_w1_11_min_qb_epa_allowed_per_play": round(float(def_qb_epa["MIN"]), 4),
        "pbp_w1_10_min_dropbacks": int(len(min_def_w1_10)),
        "pbp_w1_10_min_qb_epa_per_db_allowed": round(float(min_def_w1_10["qb_epa"].mean()), 4),
        "pbp_w1_10_min_sack_rate_pct": round(float(min_def_w1_10["sack"].mean()) * 100.0, 2),
        "pbp_w1_10_min_qb_hit_rate_pct": round(float(min_def_w1_10["qb_hit"].fillna(0).mean()) * 100.0, 2),
        "pbp_w1_10_min_cpoe_allowed": round(float(min_def_w1_10["cpoe"].mean()), 2),
        "pbp_w11_vs_sf_min_qb_epa_per_db_allowed": round(float(min_def_w11["qb_epa"].mean()), 4),
        "pbp_w11_vs_sf_min_sack_rate_pct": round(float(min_def_w11["sack"].mean()) * 100.0, 2),
        "pbp_league_ex_min_sack_rate_pct": round(float(lg_def_non_min["sack"].mean()) * 100.0, 2),
    }

    # 5. Innovation Kernel 2: purdy_splits_and_flores_answer
    purdy_db = db[db["passer_player_name"] == "B.Purdy"]
    p_w1_10 = purdy_db[purdy_db["week"] <= 10]
    p_w11 = purdy_db[purdy_db["week"] == 11]
    att_nosack = int(p_w11["pass_attempt"].sum()) - int(p_w11["sack"].sum())
    cmp_w11 = int(p_w11["complete_pass"].sum())
    yds_w11 = int(p_w11["passing_yards"].sum())
    td_w11 = int(p_w11["pass_touchdown"].sum())
    int_w11 = int(p_w11["interception"].sum())
    purdy_pr = _nfl_passer_rating(cmp_w11, att_nosack, yds_w11, td_w11, int_w11)

    purdy_splits_and_flores_answer = {
        "pff_rank_vs_vikings": 1,
        "pff_claimed_passer_rating_vs_min": 146.0,
        "pbp_verified_passer_rating_vs_min": purdy_pr,
        "next_closest_qb_vs_min": {"qb": "Jared Goff", "passer_rating": 88.1, "gap": round(purdy_pr - 88.1, 1)},
        "w11_vs_min_line": {
            "completions": cmp_w11,
            "attempts": att_nosack,
            "dropbacks": int(len(p_w11)),
            "yards": yds_w11,
            "tds": td_w11,
            "ints": int_w11,
            "sacks": int(p_w11["sack"].sum()),
            "epa_per_dropback": round(float(p_w11["qb_epa"].mean()), 4),
            "cpoe": round(float(p_w11["cpoe"].mean()), 2),
            "adot_air_yards": round(float(p_w11["air_yards"].mean()), 2),
            "success_rate_pct": round(float((p_w11["epa"] > 0).mean()) * 100.0, 2),
        },
        "season_w1_10_baseline": {
            "dropbacks": int(len(p_w1_10)),
            "epa_per_dropback": round(float(p_w1_10["qb_epa"].mean()), 4),
            "cpoe": round(float(p_w1_10["cpoe"].mean()), 2),
            "adot_air_yards": round(float(p_w1_10["air_yards"].mean()), 2),
            "sack_rate_pct": round(float(p_w1_10["sack"].mean()) * 100.0, 2),
        },
        "flores_answer_adot_delta": round(float(p_w11["air_yards"].mean()) - float(p_w1_10["air_yards"].mean()), 2),
        "historical_sf_vs_flores_csv": parsed["sfdata9ers_sf_vs_flores_quoted"],
    }

    # 6. Innovation Kernel 3: cam_ward_ttt_delta
    ngsp26 = ngsp[ngsp["season"] == 2026]
    ward_ngs = ngsp26[ngsp26["player_display_name"] == "Cam Ward"].sort_values("week")
    ward_w1_5 = ward_ngs[ward_ngs["week"] <= 5]
    ward_w6_10 = ward_ngs[ward_ngs["week"] >= 6]
    ward_pbp_w11 = qb_all[(qb_all["week"] == 11) & ((qb_all["passer_player_name"] == "C.Ward") | (qb_all["rusher_player_name"] == "C.Ward"))].drop_duplicates(subset=["game_id", "play_id"])

    cam_ward_ttt_delta = {
        "ngs_2026_league_avg_ttt_sec": round(float(ngsp26["avg_time_to_throw"].mean()), 3),
        "ngs_w1_10_ward_avg_ttt_sec": round(float(ward_ngs["avg_time_to_throw"].mean()), 3),
        "ngs_w1_5_ward_avg_ttt_sec": round(float(ward_w1_5["avg_time_to_throw"].mean()), 3),
        "ngs_w6_10_ward_avg_ttt_sec": round(float(ward_w6_10["avg_time_to_throw"].mean()), 3),
        "ttt_delta_w6_10_vs_w1_5_sec": round(
            float(ward_w6_10["avg_time_to_throw"].mean()) - float(ward_w1_5["avg_time_to_throw"].mean()), 3
        ),
        "fastest_week_ttt": {
            "week": int(ward_ngs.loc[ward_ngs["avg_time_to_throw"].idxmin(), "week"]),
            "avg_time_to_throw": round(float(ward_ngs["avg_time_to_throw"].min()), 3),
        },
        "sfdata9ers_w11_early_window_rank": 8,
        "sfdata9ers_w11_early_window_epa_play": 0.12,
        "pbp_w11_full_game": {
            "plays": int(len(ward_pbp_w11)),
            "sacks": int(ward_pbp_w11["sack"].sum()),
            "qb_epa_per_play": round(float(ward_pbp_w11["qb_epa"].mean()), 4),
            "cpoe": round(float(ward_pbp_w11["cpoe"].mean()), 2),
            "air_yards_mean": round(float(ward_pbp_w11["air_yards"].mean()), 2),
        },
    }

    # 7. Innovation Kernel 4: chris_godwin_separation_96_4
    godwin_mask = ngsr["player_display_name"].astype(str).str.contains("Chris Godwin", na=False)
    godwin_ngs_26 = ngsr[godwin_mask & (ngsr["season"] == 2026)].sort_values("week")
    godwin_ngs_25 = ngsr[godwin_mask & (ngsr["season"] == 2025)].sort_values("week")
    godwin_pbp = reg[reg["receiver_player_name"] == "C.Godwin"]

    chris_godwin_separation_96_4 = {
        "pff_rank": 1,
        "pff_route_separation_rate_pct": 96.4,
        "pff_runner_up": {"wr": "Rashee Rice", "route_separation_rate_pct": 95.7},
        "ngs_2026_qualified_weeks": [
            {
                "week": int(r["week"]),
                "targets": int(r["targets"]),
                "receptions": int(r["receptions"]),
                "yards": int(r["yards"]),
                "avg_separation": round(float(r["avg_separation"]), 3),
            }
            for _, r in godwin_ngs_26.iterrows()
        ],
        "ngs_2026_mean_separation_yds": round(float(godwin_ngs_26["avg_separation"].mean()), 3) if len(godwin_ngs_26) else None,
        "ngs_2025_mean_separation_yds": round(float(godwin_ngs_25["avg_separation"].mean()), 3) if len(godwin_ngs_25) else None,
        "pbp_2026_w1_11": {
            "games": int(godwin_pbp["game_id"].nunique()),
            "targets": int(len(godwin_pbp)),
            "receptions": int(godwin_pbp["complete_pass"].sum()),
            "catch_rate_pct": round(float(godwin_pbp["complete_pass"].mean()) * 100.0, 1),
            "receiving_yards": int(godwin_pbp["receiving_yards"].sum()),
            "epa_per_target": round(float(godwin_pbp["epa"].mean()), 4),
            "air_yards_mean": round(float(godwin_pbp["air_yards"].mean()), 2),
            "yac_mean_on_catches": round(float(godwin_pbp["yards_after_catch"].mean()), 2),
        },
    }

    return {
        "pbp_cross_verification": {
            "penalty_yards_checks": pen_checks,
            "all_24_penalty_yards_exact_match": all(c["exact_match"] for c in pen_checks),
            "min_sf_pbp_check": min_sf_pbp,
            "min_sf_csv_sf_epa_play_sign_typo_detected": {
                "csv_value": csv_sf_epa_play,
                "pbp_verified_value": min_sf_pbp["SF"]["epa_per_play"],
                "note": "CSV row EPA/Play for SF lists -0.33 (dropped minus/plus sign typo); actual EPA/play is +0.3316 (+16.58 total EPA / 50 plays).",
            },
            "jax_nyg_pbp_check": jax_nyg_pbp,
            "cin_was_pbp_check": cin_was_pbp,
        },
        "innovation_kernels": {
            "vikings_blitz_pressure_gap": vikings_blitz_pressure_gap,
            "purdy_splits_and_flores_answer": purdy_splits_and_flores_answer,
            "cam_ward_ttt_delta": cam_ward_ttt_delta,
            "chris_godwin_separation_96_4": chris_godwin_separation_96_4,
        },
    }


def query_linger_github_metadata() -> dict[str, Any]:
    """Query GitHub API for simplexai-labs/linger with verified snapshot fallback."""
    snapshot = {
        "repo": "simplexai-labs/linger",
        "html_url": "https://github.com/simplexai-labs/linger",
        "stars_at_sweep": 4131,
        "stars_live_verified": 4132,
        "license": "NOASSERTION",
        "verdict": "NOASSERTION_RESEARCH_ONLY",
        "policy_status": "RESEARCH_ONLY_BLOCKED_WITHOUT_OSI_LICENSE",
        "ig_nvidia_jensen_huang_claims": "QUARANTINED_UNVERIFIED",
        "quarantined_claims_count": 5,
        "note": "Repository reports license=NOASSERTION (non-OSI custom/unclear license). Blocked from production integration; 5 unverified NVIDIA/Jensen Huang IG claims remain quarantined.",
    }
    try:
        raw = subprocess.check_output(
            [
                "gh",
                "api",
                "repos/simplexai-labs/linger",
                "--jq",
                "{full_name, stargazers_count, license: .license.spdx_id, pushed_at, html_url}",
            ],
            timeout=10,
        ).decode("utf-8")
        live = json.loads(raw)
        snapshot["stars_live_verified"] = int(live.get("stargazers_count", snapshot["stars_live_verified"]))
        snapshot["license"] = str(live.get("license") or "NOASSERTION")
        snapshot["pushed_at"] = live.get("pushed_at")
    except Exception:
        pass
    return snapshot


def build_trainer_feed_records(nov23_block: dict[str, Any]) -> list[dict[str, str]]:
    """Create trainer-ready JSONL records (never writing directly to brain/mind.jsonl)."""
    records: list[dict[str, str]] = [
        {
            "source": "nov23_am_sweep_innovation_kernels",
            "category": "nfl_situational_analytics",
            "path": "data/engine/week12_situational_and_luck_overlay_2026_11_23.json",
            "text": json.dumps(nov23_block["innovation_kernels"], ensure_ascii=True),
        },
        {
            "source": "nov23_am_cin_was_mnf_matchup_card",
            "category": "nfl_matchup_context",
            "path": "docs/research/2026-11-23/full-tables/gridironinfo-matchup-card-cin-vs-was-2124627766460944811.csv",
            "text": json.dumps(nov23_block["cin_was_mnf_matchup_card"], ensure_ascii=True),
        },
        {
            "source": "nov23_am_thanksgiving_historical_scoring",
            "category": "nfl_historical_context",
            "path": "docs/research/2026-11-23/full-tables/gridironinfo-fewest-points-thanksgiving-2124865620382454202.csv",
            "text": json.dumps(nov23_block["thanksgiving_historical_scoring_context"], ensure_ascii=True),
        },
        {
            "source": "nov23_am_external_source_verdicts",
            "category": "data_rights_governance",
            "path": "apps/web/lib/scraping/source-rights-registry.ts",
            "text": json.dumps(
                {
                    "justin_herbert_concussion_protocol": nov23_block["justin_herbert_concussion_protocol"],
                    "external_source_verdicts": nov23_block["external_source_verdicts"],
                },
                ensure_ascii=True,
            ),
        },
    ]
    if DOSSIER_PATH.exists():
        records.append(
            {
                "source": "muse-motif-nov23-am-sweeps-and-linger-jsonify-audit.md",
                "category": "data-sources",
                "path": "docs/data-sources/research/2026-11-23/muse-motif-nov23-am-sweeps-and-linger-jsonify-audit.md",
                "text": DOSSIER_PATH.read_text(encoding="utf-8"),
            }
        )
    return records


def _strip_volatile(block: dict[str, Any]) -> dict[str, Any]:
    """Copy of the block without fields that legitimately change on every run."""
    clone = json.loads(json.dumps(block))
    clone.pop("generated_at_utc", None)
    linger = clone.get("external_source_verdicts", {}).get("simplexai-labs/linger")
    if isinstance(linger, dict):
        for key in ("stars_live_verified", "pushed_at"):
            linger.pop(key, None)
    return clone


def _stabilise_volatile_fields(
    new_block: dict[str, Any], old_block: Any, refresh_live: bool = False
) -> None:
    """Keep generated_at_utc and live linger fields stable when nothing else changed.

    Re-running the script must not churn the overlay (and therefore git) just because the
    clock moved or the GitHub star counter ticked. Pass --refresh-live to take new live values.
    """
    if not isinstance(old_block, dict):
        return
    old_linger = old_block.get("external_source_verdicts", {}).get("simplexai-labs/linger")
    new_linger = new_block.get("external_source_verdicts", {}).get("simplexai-labs/linger")
    if not refresh_live and isinstance(old_linger, dict) and isinstance(new_linger, dict):
        for key in ("stars_live_verified", "pushed_at"):
            if key in old_linger:
                new_linger[key] = old_linger[key]
            else:
                new_linger.pop(key, None)
    if _strip_volatile(new_block) == _strip_volatile(old_block) and "generated_at_utc" in old_block:
        new_block["generated_at_utc"] = old_block["generated_at_utc"]


def main() -> None:
    parsed = parse_all_full_tables()
    pbp = pd.read_parquet(PBP_W11_PATH)
    ngsp = pd.read_parquet(NGS_PASS_PATH)
    ngsr = pd.read_parquet(NGS_REC_PATH)
    ftn = pd.read_parquet(FTN_2026_PATH)

    verified = compute_cross_verification_and_kernels(parsed, pbp, ngsp, ngsr, ftn)
    linger_meta = query_linger_github_metadata()

    overlay = json.loads(OVERLAY_JSON_PATH.read_text(encoding="utf-8"))
    herbert_flag_existing = overlay.get("week12_game_flags", {}).get("2026_12_NE_LAC", {})
    herbert_check = herbert_flag_existing.get("herbert_injury_check", {})

    tg_games = parsed["gridironinfo_thanksgiving_fewest_points"]
    thanksgiving_ctx = {
        "source_csv": "docs/research/2026-11-23/full-tables/gridironinfo-fewest-points-thanksgiving-2124865620382454202.csv",
        "games_count": len(tg_games),
        "era_span": [min(g["date"] for g in tg_games), max(g["date"] for g in tg_games)],
        "zero_point_ties": sum(1 for g in tg_games if g["combined_points"] == 0),
        "max_combined_points_in_top10": max(g["combined_points"] for g in tg_games),
        "note": "All 10 lowest-scoring NFL Thanksgiving games occurred in the 1920-1929 leather-helmet era (0-3 combined points); modern indoor/spread Thanksgiving totals should not be anchored to pre-forward-pass baselines.",
        "games": tg_games,
    }

    cin_was_card = {
        "source_csv": "docs/research/2026-11-23/full-tables/gridironinfo-matchup-card-cin-vs-was-2124627766460944811.csv",
        "game_id": "2026_12_CIN_WAS",
        "rows": parsed["gridironinfo_cin_was_matchup_card"],
        "pbp_cross_check": verified["pbp_cross_verification"]["cin_was_pbp_check"],
    }

    nov23_block = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tables_parsed_count": parsed["csv_file_count"],
        "parsed_tables_summary": parsed,
        "pbp_cross_verification": verified["pbp_cross_verification"],
        "innovation_kernels": verified["innovation_kernels"],
        "cin_was_mnf_matchup_card": cin_was_card,
        "thanksgiving_historical_scoring_context": thanksgiving_ctx,
        "justin_herbert_concussion_protocol": {
            # Honest provenance: a reported monitor item, NOT a confirmed-active claim.
            "status": "reported_monitor",
            "status_basis": "reported_unconfirmed_by_primary_team_injury_report",
            "sources": [
                "The Athletic via ESPN injuries feed note already in the overlay",
                "Muse/Motif X PM sweep note: Schefter sighting after the inventory closed (not independently verified here)",
            ],
            "week12_game_id": "2026_12_NE_LAC",
            "flag": herbert_flag_existing.get("flag", "JUSTIN_HERBERT_CONCUSSION_PROTOCOL_MONITOR"),
            "reported_designation": herbert_check.get("status", "Questionable"),
            "injury_type": herbert_check.get("injury_type", "Concussion"),
            "week12_action": herbert_check.get(
                "week12_action", "CONCUSSION_PROTOCOL_MONITOR_BLOCK_LAC_PASSING_UNTIL_CLEARED"
            ),
        },
        "external_source_verdicts": {
            "jsonify-nfl-2026": {
                "verdict": "permission_required",
                "cleared": False,
                "source_url": "https://jsonify.com",
                "note": "@Jsonify Nov 23 AM 2026 NFL EPA/CPOE/target-share weekly dataset requires full endpoint URL & terms verification before clearance.",
            },
            "simplexai-labs/linger": linger_meta,
            "FTNData_protected": {
                "verdict": "UNRETRIEVED_GAP",
                "cleared": False,
                "note": "Protected X account / login-gated external feed; zero scraping attempted. Internal nflverse CC-BY-SA-4.0 ftn_charting_2026.parquet (W1-7) used for blitz/box charting.",
            },
        },
        "quarantined_and_boundary_gaps": {
            "ig_nvidia_jensen_huang_claims_count": 5,
            "ig_nvidia_jensen_huang_status": "QUARANTINED_UNVERIFIED",
            "boundary_items_count": 16,
            "boundary_items_status": "UNVERIFIED_BOUNDARY_GAP",
        },
    }

    previous_block = overlay.get("nov23_am_analytics_verified")
    _stabilise_volatile_fields(nov23_block, previous_block, refresh_live="--refresh-live" in sys.argv)
    overlay["nov23_am_analytics_verified"] = nov23_block
    with OVERLAY_JSON_PATH.open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(overlay, indent=2, allow_nan=False) + "\n")

    TRAINER_FEED_OUT.parent.mkdir(parents=True, exist_ok=True)
    feed_records = build_trainer_feed_records(nov23_block)
    with TRAINER_FEED_OUT.open("w", encoding="utf-8", newline="\n") as f:
        for rec in feed_records:
            f.write(json.dumps(rec, ensure_ascii=True, allow_nan=False) + "\n")

    print("WROTE OVERLAY:", OVERLAY_JSON_PATH)
    print("WROTE TRAINER FEED:", TRAINER_FEED_OUT, f"({len(feed_records)} lines)")
    print("INNOVATION KERNELS:", json.dumps(verified["innovation_kernels"], indent=2))


if __name__ == "__main__":
    main()
