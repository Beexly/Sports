#!/usr/bin/env python3
"""
Unit and data-integrity tests for Sovereign NBA Historical Lake & Paired HFA (w1-s01).
Pure 7-bit ASCII. Relative Path(__file__) roots only.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import duckdb
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LAKE_DIR = REPO_ROOT / "data" / "nba" / "lake"
PBP_DIR = LAKE_DIR / "pbp"
MANIFEST_PATH = LAKE_DIR / "nba_lake_manifest.json"
NBA_HFA_JSON = REPO_ROOT / "data" / "nba" / "nba_paired_hfa_2024_2026.json"
LEGACY_V2_HFA_JSON = (
    REPO_ROOT / "data" / "calibration" / "wiring_order_v2_nba_demand_and_hfa_2026_11_29.json"
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def test_nba_lake_manifest_and_sha256_integrity() -> None:
    assert MANIFEST_PATH.is_file(), f"Missing NBA lake manifest: {MANIFEST_PATH}"
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    assert manifest["bitemporal_available_at_utc_enforced"] is True
    assert len(manifest["seasons_sportsdataverse"]) >= 9

    totals = manifest["totals"]
    assert totals["distinct_schedule_games"] >= 9000
    assert totals["team_box_rows"] >= 18000
    assert totals["player_box_rows"] >= 230000
    assert totals["pbp_rows"] >= 4500000
    assert totals["pbpstats_player_cols"] >= 220
    assert totals["pbpstats_team_cols"] >= 220

    files = manifest["files"]
    assert len(files) >= 10
    for entry in files:
        fpath = REPO_ROOT / entry["relative_path"]
        assert fpath.is_file(), f"Missing lake artifact: {fpath}"
        assert fpath.stat().st_size == entry["size_bytes"]
        assert entry["rows"] > 0
        if entry["table"] != "pbp":
            assert _sha256(fpath) == entry["sha256"]


def test_nba_lake_duckdb_row_counts_and_pbpstats_columns() -> None:
    con = duckdb.connect()
    sched_p = (LAKE_DIR / "schedule.parquet").as_posix()
    tbox_p = (LAKE_DIR / "team_box.parquet").as_posix()
    pbox_p = (LAKE_DIR / "player_box.parquet").as_posix()
    pbp_glob = (PBP_DIR / "pbp_*.parquet").as_posix()
    pstat_pl = (LAKE_DIR / "pbpstats_player_totals.parquet").as_posix()
    pstat_tm = (LAKE_DIR / "pbpstats_team_totals.parquet").as_posix()
    pstat_ac = (LAKE_DIR / "pbpstats_assist_combos.parquet").as_posix()

    n_games = con.execute(f"SELECT COUNT(DISTINCT game_id) FROM read_parquet('{sched_p}')").fetchone()[0]
    n_tbox = con.execute(f"SELECT COUNT(*) FROM read_parquet('{tbox_p}')").fetchone()[0]
    n_pbox = con.execute(f"SELECT COUNT(*) FROM read_parquet('{pbox_p}')").fetchone()[0]
    n_pbp = con.execute(
        f"SELECT COUNT(*) FROM read_parquet('{pbp_glob}', union_by_name=true)"
    ).fetchone()[0]

    assert n_games >= 9000
    assert n_tbox >= 18000
    assert n_pbox >= 230000
    assert n_pbp >= 4500000

    pl_desc = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{pstat_pl}')").fetchall()
    tm_desc = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{pstat_tm}')").fetchall()
    assert len(pl_desc) >= 220
    assert len(tm_desc) >= 220

    pl_seasons = con.execute(f"SELECT COUNT(DISTINCT season) FROM read_parquet('{pstat_pl}')").fetchone()[0]
    tm_seasons = con.execute(f"SELECT COUNT(DISTINCT season) FROM read_parquet('{pstat_tm}')").fetchone()[0]
    ac_rows = con.execute(f"SELECT COUNT(*) FROM read_parquet('{pstat_ac}')").fetchone()[0]
    assert pl_seasons >= 5
    assert tm_seasons >= 5
    assert ac_rows >= 1000


def test_nba_lake_bitemporal_available_at_utc_monotonicity() -> None:
    from scripts.data.build_nba_historical_lake import enforce_game_bitemporal_columns

    con = duckdb.connect()
    for fname in (
        "schedule.parquet",
        "team_box.parquet",
        "player_box.parquet",
        "pbpstats_player_totals.parquet",
        "pbpstats_team_totals.parquet",
        "pbpstats_assist_combos.parquet",
    ):
        pq_path = (LAKE_DIR / fname).as_posix()
        null_cnt = con.execute(
            f"SELECT COUNT(*) FROM read_parquet('{pq_path}') WHERE available_at_utc IS NULL"
        ).fetchone()[0]
        assert null_cnt == 0, f"Null available_at_utc in {fname}"

    # Verify exact tipoff + 4h bitemporal lag on game-level tables including partitioned PBP
    pbp_glob = (PBP_DIR / "pbp_*.parquet").as_posix()
    for label, expr in (
        ("schedule", f"read_parquet('{(LAKE_DIR / 'schedule.parquet').as_posix()}')"),
        ("team_box", f"read_parquet('{(LAKE_DIR / 'team_box.parquet').as_posix()}')"),
        ("player_box", f"read_parquet('{(LAKE_DIR / 'player_box.parquet').as_posix()}')"),
        ("pbp", f"read_parquet('{pbp_glob}', union_by_name=true)"),
    ):
        bad_lag = con.execute(
            f"""
            SELECT COUNT(*)
            FROM {expr}
            WHERE ABS(EPOCH(available_at_utc) - EPOCH(tipoff_utc) - 14400.0) > 1.0
            """
        ).fetchone()[0]
        assert bad_lag == 0, f"Bitemporal +4h offset violated in {label}"

    # Verify zero future-leaked boxes/PBP relative to ingested_at_utc
    for label, expr in (
        ("team_box", f"read_parquet('{(LAKE_DIR / 'team_box.parquet').as_posix()}')"),
        ("player_box", f"read_parquet('{(LAKE_DIR / 'player_box.parquet').as_posix()}')"),
        ("pbp", f"read_parquet('{pbp_glob}', union_by_name=true)"),
    ):
        future_cnt = con.execute(
            f"SELECT COUNT(*) FROM {expr} WHERE tipoff_utc > ingested_at_utc"
        ).fetchone()[0]
        assert future_cnt == 0, f"Future-leaked rows found in {label}"

    # Verify seasonal PBPStats available_at_utc monotonicity across seasons
    for fname in ("pbpstats_player_totals.parquet", "pbpstats_team_totals.parquet", "pbpstats_assist_combos.parquet"):
        pq_path = (LAKE_DIR / fname).as_posix()
        rows = con.execute(
            f"""
            SELECT season_year, MIN(available_at_utc), MAX(available_at_utc)
            FROM read_parquet('{pq_path}')
            GROUP BY season_year
            ORDER BY season_year
            """
        ).fetchall()
        avail_seq = [r[1] for r in rows]
        assert avail_seq == sorted(avail_seq), f"Non-monotonic available_at_utc in {fname}"

    # Unit test: synthetic future-leaked boxscore row must be dropped by bitemporal firewall
    now_utc = pd.Timestamp("2026-12-02T19:00:00Z")
    synth = pd.DataFrame(
        {
            "game_id": ["1", "2"],
            "game_date_time": ["2026-11-30T00:00:00Z", "2027-02-15T00:00:00Z"],
        }
    )
    cleaned, dropped = enforce_game_bitemporal_columns(
        synth,
        source_name="unit_test",
        ingested_at_utc=now_utc,
        reject_future_leaks=True,
    )
    assert dropped == 1
    assert len(cleaned) == 1
    assert cleaned["game_id"].iloc[0] == "1"


def test_nba_stars_at_the_gate_paired_hfa_and_empirical_bayes() -> None:
    from intelligence.nba.stars_at_the_gate_and_paired_hfa import (
        build_kvam_sokol_anchor_and_live_paired_hfa,
        compute_empirical_bayes_nba_hfa,
    )

    res = build_kvam_sokol_anchor_and_live_paired_hfa()
    mod = res["modern_paired_reestimation"]
    assert mod["pair_sample_n"] >= 1000
    assert mod["pair_sample_n"] == 1185
    assert 1.5 <= mod["implied_single_venue_hfa"] <= 2.0
    assert abs(mod["implied_single_venue_hfa"] - 1.6359) < 0.02
    assert 1.5 <= mod["paired_margin_team_strength_free_hfa_pts"] <= 2.0
    assert abs(mod["paired_margin_team_strength_free_hfa_pts"] - 1.6722) < 0.02
    assert abs(mod["paired_margin_hfa_se_pts"] - 0.2825) < 0.02

    eb = mod["empirical_bayes_hfa"]
    assert 0.15 <= eb["paired_linear_regression_slope_lambda_hat"] <= 0.50
    assert eb["shrinkage_corrected_kvam_sokol_single_venue_hfa_pts"] < eb["naive_unshrunk_half_breakeven_pts"]
    assert len(eb["team_empirical_bayes_hfa"]) == 30

    # Verify emitted JSON artifact on disk
    assert NBA_HFA_JSON.is_file()
    art = json.loads(NBA_HFA_JSON.read_text(encoding="utf-8"))
    hb = art["home_breakeven_margin"]
    assert hb["pair_sample_n"] == 1185
    assert 1.5 <= hb["reestimated_single_venue_hfa"] <= 2.0
    assert 1.5 <= hb["paired_margin_hfa_pts"] <= 2.0

    # Verify legacy v2 calibration JSON was NOT overwritten
    assert LEGACY_V2_HFA_JSON.is_file()
    leg = json.loads(LEGACY_V2_HFA_JSON.read_text(encoding="utf-8"))
    assert 2.0 <= leg["home_breakeven_margin"]["reestimated_single_venue_hfa"] <= 7.0

    # Unit check on compute_empirical_bayes_nba_hfa shrinkage direction
    eb_unit = compute_empirical_bayes_nba_hfa(
        first_game_home_margins=[10.0, -4.0, 6.0, 14.0, -2.0, 8.0],
        second_game_home_margins=[2.0, 8.0, -2.0, -4.0, 6.0, 0.0],
        logistic_home_breakeven_margin=7.0,
        home_teams_game1=["BOS", "NYK", "BOS", "DEN", "NYK", "DEN"],
        home_teams_game2=["NYK", "BOS", "DEN", "BOS", "DEN", "NYK"],
    )
    assert eb_unit["pair_sample_n"] == 6
    assert eb_unit["shrinkage_corrected_kvam_sokol_single_venue_hfa_pts"] > 0.0


def test_owned_files_pure_7bit_ascii_and_no_hardcoded_home_paths() -> None:
    targets = [
        REPO_ROOT / "intelligence" / "nba" / "stars_at_the_gate_and_paired_hfa.py",
        REPO_ROOT / "scripts" / "data" / "build_nba_historical_lake.py",
        REPO_ROOT / "tests" / "test_nba_data_lake_and_hfa.py",
        NBA_HFA_JSON,
        MANIFEST_PATH,
    ]
    home_prefix = "/" + "home" + "/"
    for p in targets:
        assert p.is_file(), f"Missing owned file: {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(ch) < 128 for ch in txt), f"Non-ASCII byte found in {p}"
        assert home_prefix not in txt, f"Hardcoded home path found in {p}"
