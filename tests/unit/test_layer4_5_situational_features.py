"""Unit tests for Free Layer 4/5 NFL Situational Feature Computer."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.situational.layer4_5_situational_features import (  # noqa: E402
    NFL_STADIUMS,
    compute_situational_spot,
    enrich_schedule_dataframe,
)


def test_all_32_teams_mapped_and_west_to_east_body_clock() -> None:
    assert len(NFL_STADIUMS) == 32
    spot = compute_situational_spot(
        away_team="SEA",
        home_team="NYG",
        kickoff_hour_et=13.0,
        away_rest_days=4,
        home_rest_days=14,
        is_divisional=False,
        ref_crew="Carl Cheffers",
    )
    assert spot["travel_direction"] == "EASTWARD"
    assert spot["timezone_shift_hours"] == 3
    assert spot["travel_miles"] > 2300.0
    assert spot["away_body_clock_kickoff_hour"] == 10.0
    assert spot["early_body_clock_penalty"] is True
    assert spot["away_short_week"] is True
    assert spot["home_off_bye"] is True
    assert spot["rest_advantage_home"] == 10
    assert spot["rest_advantage_away"] == -10
    assert spot["is_high_altitude_venue"] is False
    assert spot["ref_crew"] == "Carl Cheffers"


def test_denver_altitude_and_late_window_clears_early_body_clock() -> None:
    spot = compute_situational_spot(
        away_team="LAR",
        home_team="DEN",
        kickoff_hour_et=16.25,
        away_rest_days=7,
        home_rest_days=7,
        is_divisional=False,
        is_revenge=True,
    )
    assert spot["away_team"] == "LA"
    assert spot["is_high_altitude_venue"] is True
    assert spot["home_altitude_ft"] == 5280
    assert spot["travel_direction"] == "EASTWARD"
    assert spot["timezone_shift_hours"] == 1
    assert spot["away_body_clock_kickoff_hour"] == 13.25
    assert spot["early_body_clock_penalty"] is False
    assert spot["is_revenge"] is True


def test_enrich_schedule_dataframe_preserves_existing_columns() -> None:
    df = pd.DataFrame(
        [
            {
                "game_id": "2026_14_BUF_LA",
                "away_team": "BUF",
                "home_team": "LAR",
                "gametime": "16:25",
                "away_rest": 7,
                "home_rest": 7,
                "div_game": 0,
                "roof": "dome",
                "surface": "matrixturf",
                "referee": "Shawn Hochuli",
            }
        ]
    )
    enriched = enrich_schedule_dataframe(df)
    assert len(enriched) == 1
    assert enriched.loc[0, "travel_direction"] == "WESTWARD"
    assert enriched.loc[0, "timezone_shift_hours"] == -3
    assert enriched.loc[0, "travel_miles"] > 2100.0
    assert enriched.loc[0, "ref_crew"] == "Shawn Hochuli"
