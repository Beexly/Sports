"""Verification tests for the 2026-11-22 PM X/IG sweep outputs, 172-game index, and @yim0e correction."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from intelligence.audit.extremum_selection_correction import compute_sign_flip_max_correction
from intelligence.tracking.neilball_172_tracking_index import (
    RIGHTS_POSTURE,
    fetch_and_verify_neilball_172_index,
    normalize_nfl_team,
)

WT_ROOT = Path(__file__).resolve().parents[2]


def test_neilball_172_tracking_index_offline_join_and_posture(tmp_path: Path) -> None:
    meta = {
        "metadata": {"title": "american-football-player-tracking-data", "publicdate": "2024-04-02 19:20:47"},
        "files": [{"name": "169.7z", "size": "15000000"}],
    }
    csv_text = (
        "archive_file,game_date_et,away,home,game_id,timestamps,11_per_side,11_per_side_pct,"
        "first_timestamp_utc,last_timestamp_utc,median_gap_ms,largest_gap_seconds,timestamped_rows,invalid_time_rows,status,download_url\n"
        "169.7z,2024-02-11,SF,KC,5c1abb83-907f-47b0-b9a8-fb2fa8631f2c,124930,31409,25.141,"
        "2024-02-11T21:50:35.700Z,2024-02-12T04:10:17.700Z,200,65.1,148734,0,indexed,https://archive.org/download/test/169.7z\n"
    )
    out_csv = tmp_path / "idx.csv"
    out_json = tmp_path / "summary.json"
    summary = fetch_and_verify_neilball_172_index(
        WT_ROOT / "data" / "nflverse" / "schedules_2026.csv",
        out_csv,
        out_json,
        metadata_json=meta,
        index_csv_text=csv_text,
    )
    assert summary["rights_posture"] == RIGHTS_POSTURE
    assert summary["cleared_for_commercial_or_bulk_training"] is False
    assert summary["matched_nflverse_games"] == 1
    assert summary["playoff_games_matched"] == 1
    assert normalize_nfl_team("LAR") == "LA"
    with out_csv.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["nflverse_game_id"] == "2023_22_SF_KC"
    assert rows[0]["rights_posture"] == RIGHTS_POSTURE


def test_real_neilball_172_artifact_coverage() -> None:
    summary_path = WT_ROOT / "data" / "tracking" / "neilball_172_verification_summary_2026_11_23.json"
    assert summary_path.exists()
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["matched_nflverse_games"] >= 165
    assert summary["playoff_games_matched"] == 32
    assert summary["rights_posture"] == RIGHTS_POSTURE
    assert summary["cleared_for_commercial_or_bulk_training"] is False


def test_yim0e_sign_flip_correction_penalizes_window_count() -> None:
    # Same raw max (0.65), identical noise scale, but Entity_Many has 3,000 windows vs Entity_Few 150 windows.
    import numpy as np

    rng = np.random.default_rng(7)
    few = np.concatenate(([0.65], rng.normal(0.0, 0.15, size=149))).tolist()
    many = np.concatenate(([0.65], rng.normal(0.0, 0.15, size=2999))).tolist()
    res = compute_sign_flip_max_correction({"Entity_Few": few, "Entity_Many": many}, n_trials=400, seed=11)
    by_name = {r["entity"]: r for r in res}
    assert by_name["Entity_Few"]["null_expected_max"] < by_name["Entity_Many"]["null_expected_max"]
    assert by_name["Entity_Few"]["selection_adjusted_excess"] > by_name["Entity_Many"]["selection_adjusted_excess"]
    assert by_name["Entity_Few"]["p_true_rank_1"] > by_name["Entity_Many"]["p_true_rank_1"]


def test_week12_situational_overlay_and_sfdata_table() -> None:
    overlay_path = WT_ROOT / "data" / "engine" / "week12_situational_and_luck_overlay_2026_11_23.json"
    sf_path = WT_ROOT / "docs" / "data-sources" / "research" / "2026-11-23" / "sfdata9ers_w11_qb_epa_reconstructed.csv"
    assert overlay_path.exists()
    assert sf_path.exists()
    overlay = json.loads(overlay_path.read_text(encoding="utf-8"))
    dtw_map = {r["game_id"]: r for r in overlay["week11_deserve_to_win_verification"]}
    assert "2026_11_BAL_CAR" in dtw_map
    assert dtw_map["2026_11_BAL_CAR"]["home_luck_residual"] > 0.25
    flags = overlay["week12_game_flags"]
    assert flags["2026_12_NE_LAC"]["flag"] == "JUSTIN_HERBERT_CONCUSSION_PROTOCOL_MONITOR"
    assert "2026_12_PHI_DAL" in flags and "2026_12_DEN_PIT" in flags
    assert overlay["provenance_checks"]["claimed_mcp_adapter_repo"]["http_status"] == 404
    assert overlay["provenance_checks"]["anthropic_code_exec_mcp_post"]["http_status"] == 200
