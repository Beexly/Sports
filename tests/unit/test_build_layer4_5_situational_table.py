"""Unit tests for 2026 NFL Layer 4/5 situational schedule audit builder."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.ops.build_layer4_5_situational_table import (  # noqa: E402
    DEFAULT_SCHEDULE_CSV,
    build_layer4_5_audit,
)


def test_build_layer4_5_audit_synthetic_cover_and_total_math(tmp_path: Path) -> None:
    csv_path = tmp_path / "sched.csv"
    out_path = tmp_path / "audit.json"
    pd.DataFrame(
        [
            {
                "game_id": "2026_10_SEA_NYG",
                "season": 2026,
                "game_type": "REG",
                "week": 10,
                "gameday": "2026-11-08",
                "gametime": "13:00",
                "away_team": "SEA",
                "home_team": "NYG",
                "away_rest": 4,
                "home_rest": 14,
                "div_game": 0,
                "roof": "outdoors",
                "surface": "fieldturf",
                "referee": "Carl Cheffers",
                "spread_line": 2.5,
                "result": 10.0,
                "total_line": 44.5,
                "total": 46.0,
            },
            {
                "game_id": "2026_10_MIA_DEN",
                "season": 2026,
                "game_type": "REG",
                "week": 10,
                "gameday": "2026-11-08",
                "gametime": "16:25",
                "away_team": "MIA",
                "home_team": "DEN",
                "away_rest": 7,
                "home_rest": 7,
                "div_game": 0,
                "roof": "outdoors",
                "surface": "grass",
                "referee": "Shawn Hochuli",
                "spread_line": 6.5,
                "result": 3.0,
                "total_line": 48.0,
                "total": 41.0,
            },
        ]
    ).to_csv(csv_path, index=False)

    rep = build_layer4_5_audit(schedule_csv=csv_path, season=2026, out_json=out_path, write_output=True)
    assert out_path.is_file()
    assert rep["regular_season_games"] == 2
    assert rep["completed_regular_season_games"] == 2
    assert rep["nan_travel_miles_count"] == 0
    assert rep["buckets"]["early_body_clock_penalty"]["home_covers"] == 1
    assert rep["buckets"]["early_body_clock_penalty"]["overs"] == 1
    assert rep["buckets"]["is_high_altitude_venue"]["away_covers"] == 1
    assert rep["buckets"]["is_high_altitude_venue"]["unders"] == 1
    assert rep["buckets"]["home_off_bye"]["home_covers"] == 1


def test_build_layer4_5_audit_real_2026_schedule() -> None:
    if not DEFAULT_SCHEDULE_CSV.is_file():
        return
    rep = build_layer4_5_audit(schedule_csv=DEFAULT_SCHEDULE_CSV, season=2026, write_output=False)
    assert rep["regular_season_games"] == 272
    assert rep["nan_travel_miles_count"] == 0
    assert rep["distinct_stadium_teams_mapped"] == 32
    assert rep["completed_regular_season_games"] >= 140
