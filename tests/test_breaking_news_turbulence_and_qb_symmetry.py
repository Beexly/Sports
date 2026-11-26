"""Tests for Live Breaking News & Locker-Room Turbulence Kernel and Home/Away QB2 Symmetry."""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.kernels.breaking_news_and_locker_room_turbulence import (  # noqa: E402
    is_short_week_kickoff,
    score_team_turbulence_signals,
)


def test_steelers_rodgers_release_podcast_fallout_triggers_critical_circuit_breaker() -> None:
    now = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)
    txs = [
        {
            "date": "2026-11-25T08:00Z",
            "team": {"abbreviation": "PIT"},
            "description": "PIT: Released QB Aaron Rodgers.",
        }
    ]
    headlines = [
        {
            "published": "2026-11-25T22:59:05Z",
            "headline": "Mike McCarthy defends himself amid accusations from Aaron Rodgers",
        },
        {
            "published": "2026-11-25T22:28:19Z",
            "headline": "Aaron Rodgers' comments on 'The Pat McAfee Show' draw NFL reaction",
        },
        {
            "published": "2026-11-25T23:10:11Z",
            "headline": "Steelers turn to Mason Rudolph as starting quarterback after benching Rodgers",
        },
    ]
    res = score_team_turbulence_signals(
        "PIT", txs, headlines, kickoff_utc="2026-11-27T20:00Z", as_of_utc=now
    )
    assert res["severity"] == "CRITICAL"
    assert res["turbulence_score"] >= 0.85
    assert res["block_backing_turbulent_team"] is True
    assert res["off_epa_penalty"] < -0.06
    assert res["cqr_interval_width_mult"] >= 1.18
    assert any("Aaron Rodgers" in p["name"] for p in res["released_players"])
    assert "QB1_RELEASED_OR_CUT_MIDWEEK" in res["flags"]
    assert "COACHING_LOCKER_ROOM_TURBULENCE" in res["flags"]
    assert "SHORT_WEEK_COMPOUNDING" in res["flags"]


def test_routine_team_news_returns_normal_zero_penalty() -> None:
    now = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)
    res = score_team_turbulence_signals(
        "CHI",
        [
            {"date": "2026-11-25T08:00Z", "team": {"abbreviation": "CHI"}, "description": "Released QB Miller Moss from the practice squad."},
            {"date": "2026-11-25T08:00Z", "team": {"abbreviation": "CHI"}, "description": "Signed WR to practice squad."},
        ],
        [{"published": "2026-11-25T18:00Z", "headline": "Bears hold crisp Wednesday walkthrough ahead of Detroit Thanksgiving"}],
        kickoff_utc="2026-11-26T17:30Z",
        as_of_utc=now,
    )
    assert res["severity"] == "NORMAL"
    assert res["turbulence_score"] == 0.0
    assert res["block_backing_turbulent_team"] is False
    assert res["off_epa_penalty"] == 0.0
    assert res["cqr_interval_width_mult"] == 1.0


def test_short_week_kickoff_helper_thursday_and_friday_vs_sunday() -> None:
    assert is_short_week_kickoff("2026-11-27T20:00Z") is True   # Black Friday
    assert is_short_week_kickoff("2026-11-26T17:30Z") is True   # Thanksgiving Thursday
    assert is_short_week_kickoff("2026-11-29T18:00Z") is False  # Sunday


def test_workflow_enforces_home_and_away_qb2_backup_symmetry() -> None:
    wf_src = (REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py").read_text(encoding="utf-8")
    assert 'env_cfg.get("away_qb_tier") in {"QB2_BACKUP", "EMERGENCY_QB3_UDFA"}' in wf_src
    assert 'env_cfg.get("home_qb_tier") in {"QB2_BACKUP", "EMERGENCY_QB3_UDFA"}' in wf_src
    assert "STAGE5_TURBULENCE_CIRCUIT_BREAKER" in wf_src
