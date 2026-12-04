"""Unit tests for zero-cost NFL + NBA hands-off automation orchestrator."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (str(REPO_ROOT / "src"), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from scripts.ops.run_nfl_nba_hands_off_automation import (  # noqa: E402
    execute_automation_mode,
    is_in_neon_sleep_window,
    parse_utc_timestamp,
)


def test_neon_sleep_window_blocks_all_modes_between_0830_and_1230_utc(tmp_path: Path) -> None:
    assert is_in_neon_sleep_window(parse_utc_timestamp("2026-12-04T08:30:00Z")) is True
    assert is_in_neon_sleep_window(parse_utc_timestamp("2026-12-04T10:15:00Z")) is True
    assert is_in_neon_sleep_window(parse_utc_timestamp("2026-12-04T12:29:00Z")) is True
    assert is_in_neon_sleep_window(parse_utc_timestamp("2026-12-04T12:30:00Z")) is False

    called = {"count": 0}

    def _boom(_url: str) -> dict:
        called["count"] += 1
        return {}

    for mode in (
        "nfl-pregame-sync",
        "nfl-postgame-settle",
        "nba-pretip-sync",
        "nba-postgame-settle",
        "health-audit",
    ):
        res = execute_automation_mode(
            mode=mode,
            now_utc="2026-12-04T09:45:00Z",
            output_dir=tmp_path,
            feeds_root=tmp_path / "feeds",
            fetch_json=_boom,
        )
        assert res["status"] == "SKIPPED_NEON_SLEEP_WINDOW"
        assert res["odds_api_credits_used"] == 0
    assert called["count"] == 0


def test_nfl_and_nba_pregame_and_postgame_modes_stage_outputs_and_fail_closed(tmp_path: Path) -> None:
    nba_urls: list[str] = []

    def _mock_fetch(url: str) -> dict:
        if "football/nfl/scoreboard" in url:
            return {
                "events": [
                    {
                        "id": "401772001",
                        "shortName": "KC @ LAR",
                        "date": "2026-12-04T01:15Z",
                        "status": {"type": {"state": "post", "completed": True}},
                        "competitions": [
                            {
                                "competitors": [
                                    {"homeAway": "home", "team": {"abbreviation": "LAR"}, "score": "10"},
                                    {"homeAway": "away", "team": {"abbreviation": "KC"}, "score": "17"},
                                ]
                            }
                        ],
                    }
                ]
            }
        if "basketball/nba/scoreboard" in url:
            nba_urls.append(url)
            return {
                "events": [
                    {
                        "id": "401800001",
                        "shortName": "BOS @ NYK",
                        "date": "2026-12-05T00:30Z",
                        "status": {"type": {"state": "post", "completed": True}},
                        "competitions": [
                            {
                                "competitors": [
                                    {"homeAway": "home", "team": {"abbreviation": "NYK"}, "score": "110"},
                                    {"homeAway": "away", "team": {"abbreviation": "BOS"}, "score": "116"},
                                ]
                            }
                        ],
                    }
                ]
            }
        if "injuries" in url:
            return {"injuries": [{"injuries": [{"id": "1"}, {"id": "2"}]}]}
        if "open-meteo" in url:
            return {"current": {"temperature_2m": 38.5, "wind_speed_10m": 7.2, "precipitation": 0.0}}
        raise AssertionError(f"Unexpected URL: {url}")

    out_dir = tmp_path / "auto"
    feeds_dir = tmp_path / "feeds"

    nfl_pre = execute_automation_mode(
        mode="nfl-pregame-sync",
        now_utc="2026-12-04T16:00:00Z",
        output_dir=out_dir,
        fetch_json=_mock_fetch,
    )
    assert nfl_pre["status"] == "OK"
    assert nfl_pre["quality_tier"] == "TIER_A"
    assert nfl_pre["odds_api_credits_used"] == 0
    assert nfl_pre["games_count"] == 1
    assert nfl_pre["injury_entries_count"] == 2
    assert len(nfl_pre["weather_teams_sampled"]) == 3

    nfl_settle = execute_automation_mode(
        mode="nfl-postgame-settle",
        now_utc="2026-12-04T13:00:00Z",
        output_dir=out_dir,
        feeds_root=feeds_dir,
        fetch_json=_mock_fetch,
    )
    assert nfl_settle["completed_games_count"] == 1
    assert nfl_settle["mind_jsonl_untouched"] is True
    nfl_lines = Path(nfl_settle["feed_path"]).read_text(encoding="ascii").strip().splitlines()
    assert len(nfl_lines) == 1
    assert json.loads(nfl_lines[0])["matchup"] == "KC @ LAR"

    nba_pre = execute_automation_mode(
        mode="nba-pretip-sync",
        now_utc="2026-12-04T22:30:00Z",
        output_dir=out_dir,
        fetch_json=_mock_fetch,
    )
    assert nba_pre["status"] == "OK"
    assert nba_pre["games_count"] == 1
    assert nba_pre["release_flags_mutated"] is False

    nba_settle = execute_automation_mode(
        mode="nba-postgame-settle",
        now_utc="2026-12-05T02:00:00Z",
        output_dir=out_dir,
        feeds_root=feeds_dir,
        fetch_json=_mock_fetch,
    )
    assert nba_settle["completed_games_count"] == 1
    assert len(nba_urls) == 2
    assert all(u.endswith("?dates=20261204") for u in nba_urls)

    # Upstream failure -> fail-closed TIER_B without throwing
    def _down(_url: str) -> dict:
        raise TimeoutError("simulated timeout")

    degraded = execute_automation_mode(
        mode="nba-pretip-sync",
        now_utc="2026-12-04T22:30:00Z",
        output_dir=out_dir,
        fetch_json=_down,
    )
    assert degraded["status"] == "DEGRADED_TIER_B"
    assert degraded["quality_tier"] == "TIER_B"


def test_health_audit_verifies_cron_matrix_and_hygiene_cleanly(tmp_path: Path) -> None:
    res = execute_automation_mode(
        mode="health-audit",
        now_utc="2026-12-04T14:00:00Z",
        output_dir=tmp_path,
        allow_missing_ml_service=True,
    )
    assert res["status"] == "OK"
    assert res["cron_count"] == 19
    assert res["cron_matrix_ok"] is True
    assert res["hygiene_ok"] is True
    assert res["release_flags_mutated"] is False
