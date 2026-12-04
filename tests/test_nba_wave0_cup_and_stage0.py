#!/usr/bin/env python3
"""
Wave 0 tests for NBA live Cup/boxscore sync, Stage-0 fail-closed freshness,
header/rosters preservation, prior-game starter fallback, and lazy fitz import.
"""
from __future__ import annotations

import builtins
import json
from pathlib import Path
import subprocess
import sys
from typing import Any, Dict

import polars as pl
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba import nba_live_feeds as nlf  # noqa: E402
from intelligence.nba import nba_stage0_roster_and_lineup_gate as s0  # noqa: E402
from scripts.ops import sync_nba_live_cup_and_boxscores as cup_sync  # noqa: E402


def _mock_scoreboard_payload(
    *,
    event_id: str,
    date_iso: str,
    home_abbr: str,
    away_abbr: str,
    home_id: str = "1",
    away_id: str = "2",
    home_score: str = "112",
    away_score: str = "105",
    completed: bool = True,
    neutral_site: bool = False,
    headline: str = "",
    venue_city: str = "Boston",
) -> Dict[str, Any]:
    return {
        "events": [
            {
                "id": event_id,
                "uid": f"s:40~l:46~e:{event_id}",
                "date": date_iso,
                "season": {"year": 2027, "type": 2},
                "competitions": [
                    {
                        "id": event_id,
                        "date": date_iso,
                        "neutralSite": neutral_site,
                        "notes": [{"headline": headline}] if headline else [],
                        "venue": {"id": "10", "fullName": "Arena", "address": {"city": venue_city}},
                        "status": {
                            "clock": 0.0,
                            "displayClock": "0.0",
                            "period": 4,
                            "type": {
                                "id": "3",
                                "name": "STATUS_FINAL" if completed else "STATUS_SCHEDULED",
                                "state": "post" if completed else "pre",
                                "completed": completed,
                                "description": "Final" if completed else "Scheduled",
                            },
                        },
                        "competitors": [
                            {
                                "homeAway": "home",
                                "score": home_score,
                                "winner": True if completed else False,
                                "team": {
                                    "id": home_id,
                                    "abbreviation": home_abbr,
                                    "displayName": f"{home_abbr} Team",
                                    "shortDisplayName": home_abbr,
                                    "location": home_abbr,
                                    "name": home_abbr,
                                },
                            },
                            {
                                "homeAway": "away",
                                "score": away_score,
                                "winner": False,
                                "team": {
                                    "id": away_id,
                                    "abbreviation": away_abbr,
                                    "displayName": f"{away_abbr} Team",
                                    "shortDisplayName": away_abbr,
                                    "location": away_abbr,
                                    "name": away_abbr,
                                },
                            },
                        ],
                    }
                ],
            }
        ]
    }


def _mock_completed_summary_payload(
    event_id: str,
    date_iso: str,
    home_abbr: str,
    away_abbr: str,
    home_id: str = "1",
    away_id: str = "2",
) -> Dict[str, Any]:
    return {
        "header": {
            "id": event_id,
            "competitions": [
                {
                    "date": date_iso,
                    "competitors": [
                        {"homeAway": "home", "score": "112", "winner": True, "team": {"id": home_id, "abbreviation": home_abbr}},
                        {"homeAway": "away", "score": "105", "winner": False, "team": {"id": away_id, "abbreviation": away_abbr}},
                    ],
                }
            ],
        },
        "boxscore": {
            "teams": [
                {
                    "team": {"id": home_id, "abbreviation": home_abbr, "displayName": f"{home_abbr} Team"},
                    "statistics": [
                        {"name": "fieldGoalsMade-fieldGoalsAttempted", "displayValue": "40-85"},
                        {"name": "threePointFieldGoalsMade-threePointFieldGoalsAttempted", "displayValue": "12-32"},
                        {"name": "freeThrowsMade-freeThrowsAttempted", "displayValue": "20-24"},
                        {"name": "totalRebounds", "displayValue": "44"},
                        {"name": "assists", "displayValue": "26"},
                        {"name": "turnovers", "displayValue": "11"},
                    ],
                },
                {
                    "team": {"id": away_id, "abbreviation": away_abbr, "displayName": f"{away_abbr} Team"},
                    "statistics": [
                        {"name": "fieldGoalsMade-fieldGoalsAttempted", "displayValue": "38-88"},
                        {"name": "threePointFieldGoalsMade-threePointFieldGoalsAttempted", "displayValue": "11-34"},
                        {"name": "freeThrowsMade-freeThrowsAttempted", "displayValue": "18-22"},
                        {"name": "totalRebounds", "displayValue": "40"},
                        {"name": "assists", "displayValue": "22"},
                        {"name": "turnovers", "displayValue": "14"},
                    ],
                },
            ],
            "players": [
                {
                    "team": {"id": home_id, "abbreviation": home_abbr, "displayName": f"{home_abbr} Team"},
                    "statistics": [
                        {
                            "names": ["MIN", "FG", "3PT", "FT", "OREB", "DREB", "REB", "AST", "STL", "BLK", "TO", "PF", "+/-", "PTS"],
                            "athletes": [
                                {
                                    "starter": True,
                                    "didNotPlay": False,
                                    "athlete": {"id": "101", "displayName": f"{home_abbr} Starter1", "shortName": "H. Starter1", "jersey": "1", "position": {"abbreviation": "G"}},
                                    "stats": ["34", "10-18", "3-7", "5-6", "1", "5", "6", "7", "2", "0", "2", "2", "+9", "28"],
                                }
                            ],
                        }
                    ],
                },
                {
                    "team": {"id": away_id, "abbreviation": away_abbr, "displayName": f"{away_abbr} Team"},
                    "statistics": [
                        {
                            "names": ["MIN", "FG", "3PT", "FT", "OREB", "DREB", "REB", "AST", "STL", "BLK", "TO", "PF", "+/-", "PTS"],
                            "athletes": [
                                {
                                    "starter": True,
                                    "didNotPlay": False,
                                    "athlete": {"id": "201", "displayName": f"{away_abbr} Starter1", "shortName": "A. Starter1", "jersey": "2", "position": {"abbreviation": "F"}},
                                    "stats": ["36", "9-20", "2-6", "4-4", "2", "6", "8", "4", "1", "1", "3", "3", "-7", "24"],
                                }
                            ],
                        }
                    ],
                },
            ],
        },
    }


def test_sync_incremental_boxscores_and_dry_run(tmp_path: Path) -> None:
    lake_dir = tmp_path / "lake"
    mock_sb = {
        "2026-12-03": _mock_scoreboard_payload(
            event_id="401990001",
            date_iso="2026-12-03T23:00:00Z",
            home_abbr="BOS",
            away_abbr="NY",
            completed=True,
        )
    }
    mock_sum = {
        "401990001": _mock_completed_summary_payload(
            "401990001", "2026-12-03T23:00:00Z", "BOS", "NY"
        )
    }

    dry_res = cup_sync.sync_nba_live_cup_and_boxscores(
        lake_dir=lake_dir,
        start_date="2026-12-03",
        end_date="2026-12-03",
        dry_run=True,
        mock_scoreboards=mock_sb,
        mock_summaries=mock_sum,
    )
    assert dry_res["dry_run"] is True
    assert dry_res["games_synced"] == 1
    assert dry_res["team_box_rows_added"] == 2
    assert dry_res["player_box_rows_added"] == 2
    assert not (lake_dir / "schedule.parquet").exists()

    live_res = cup_sync.sync_nba_live_cup_and_boxscores(
        lake_dir=lake_dir,
        start_date="2026-12-03",
        end_date="2026-12-03",
        dry_run=False,
        mock_scoreboards=mock_sb,
        mock_summaries=mock_sum,
    )
    assert live_res["games_synced"] == 1
    assert (lake_dir / "schedule.parquet").exists()
    assert (lake_dir / "team_box.parquet").exists()
    assert (lake_dir / "player_box.parquet").exists()

    # Re-running incrementally skips already-ingested game_id.
    second_res = cup_sync.sync_nba_live_cup_and_boxscores(
        lake_dir=lake_dir,
        start_date="2026-12-03",
        end_date="2026-12-03",
        dry_run=False,
        mock_scoreboards=mock_sb,
        mock_summaries=mock_sum,
    )
    assert second_res["games_synced"] == 0


def test_cup_overlay_tbd_resolution_neutral_site_83rd_game_and_consolation(tmp_path: Path) -> None:
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir(parents=True, exist_ok=True)

    # Seed existing schedule with TBD @ TBD Semis (neutral_site=False) & Final.
    seed_sched = pl.from_dicts(
        [
            {
                "game_id": 401937079,
                "game_date": "2026-12-08",
                "home_abbreviation": "TBD",
                "away_abbreviation": "TBD",
                "neutral_site": False,
                "notes_headline": "NBA Cup - Semifinals",
                "venue_address_city": "Las Vegas",
                "status_type_completed": False,
            },
            {
                "game_id": 401909456,
                "game_date": "2026-12-11",
                "home_abbreviation": "TBD",
                "away_abbreviation": "TBD",
                "neutral_site": False,
                "notes_headline": "NBA Cup Championship",
                "venue_address_city": "Las Vegas",
                "status_type_completed": False,
            },
        ]
    )
    seed_sched.write_parquet(lake_dir / "schedule.parquet")

    mock_sb = {
        "2026-12-08": _mock_scoreboard_payload(
            event_id="401937079",
            date_iso="2026-12-08T21:00:00Z",
            home_abbr="MIL",
            away_abbr="OKC",
            completed=False,
            neutral_site=False,
            headline="NBA Cup - Semifinals",
            venue_city="Las Vegas",
        ),
        "2026-12-10": _mock_scoreboard_payload(
            event_id="401990099",
            date_iso="2026-12-10T20:00:00Z",
            home_abbr="ATL",
            away_abbr="BOS",
            completed=True,
            neutral_site=False,
            headline="Regular Season - Cup Consolation",
            venue_city="Atlanta",
        ),
        "2026-12-11": _mock_scoreboard_payload(
            event_id="401909456",
            date_iso="2026-12-11T21:30:00Z",
            home_abbr="OKC",
            away_abbr="CLE",
            completed=False,
            neutral_site=False,
            headline="NBA Cup Championship",
            venue_city="Las Vegas",
        ),
    }
    mock_sum = {
        "401990099": _mock_completed_summary_payload(
            "401990099", "2026-12-10T20:00:00Z", "ATL", "BOS"
        )
    }

    res = cup_sync.sync_nba_live_cup_and_boxscores(
        lake_dir=lake_dir,
        start_date="2026-12-08",
        end_date="2026-12-11",
        dry_run=False,
        mock_scoreboards=mock_sb,
        mock_summaries=mock_sum,
    )
    assert res["cup_tbd_resolved"] >= 2
    assert res["cup_neutral_enforced"] == 2
    assert res["cup_83rd_game_tagged"] == 1
    assert res["cup_consolation_games"] == 1

    out_sched = pl.read_parquet(lake_dir / "schedule.parquet")
    semi = out_sched.filter(pl.col("game_id") == 401937079).to_dicts()[0]
    assert semi["home_abbreviation"] == "MIL"
    assert semi["away_abbreviation"] == "OKC"
    assert semi["neutral_site"] is True
    assert semi["hfa"] == 0.0
    assert semi["is_cup_championship_83rd_game"] is False

    final = out_sched.filter(pl.col("game_id") == 401909456).to_dicts()[0]
    assert final["home_abbreviation"] == "OKC"
    assert final["away_abbreviation"] == "CLE"
    assert final["neutral_site"] is True
    assert final["hfa"] == 0.0
    assert final["is_cup_championship_83rd_game"] is True

    consol = out_sched.filter(pl.col("game_id") == 401990099).to_dicts()[0]
    assert consol["is_cup_consolation_game"] is True
    assert consol["cup_stage"] == "QF_CONSOLATION"


def test_stage0_get_live_feeds_module_fail_closed_raises_freshness_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import importlib

    def _boom(name: str) -> Any:
        raise ImportError(f"cannot import {name}")

    monkeypatch.setattr(importlib, "import_module", _boom)
    with pytest.raises(s0.NbaRosterFreshnessError, match="unavailable"):
        s0._get_live_feeds_module()


def test_espn_summary_preserves_header_rosters_and_falls_back_to_lake_starters(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Build a synthetic prior-game player_box.parquet with 5 starters each for LAL & BOS.
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for i in range(1, 6):
        rows.append(
            {
                "game_id": 401900010,
                "game_date": "2026-12-01",
                "team_abbreviation": "LAL",
                "athlete_display_name": f"LAL Starter {i}",
                "starter": True,
            }
        )
        rows.append(
            {
                "game_id": 401900011,
                "game_date": "2026-12-01",
                "team_abbreviation": "BOS",
                "athlete_display_name": f"BOS Starter {i}",
                "starter": True,
            }
        )
    pl.from_dicts(rows).write_parquet(lake_dir / "player_box.parquet")

    orig_loader = nlf.load_prior_game_lake_starters
    monkeypatch.setattr(
        nlf,
        "load_prior_game_lake_starters",
        lambda teams=None, lake_dir=lake_dir: orig_loader(teams=teams, lake_dir=lake_dir),
    )

    pregame_espn_payload = {
        "header": {
            "id": "401999111",
            "competitions": [
                {
                    "date": "2026-12-04T23:00:00Z",
                    "competitors": [
                        {"homeAway": "away", "team": {"abbreviation": "LAL"}},
                        {"homeAway": "home", "team": {"abbreviation": "BOS"}},
                    ],
                }
            ],
        },
        "rosters": [
            {
                "team": {"abbreviation": "LAL"},
                "roster": [{"athlete": {"displayName": "LAL Bench"}, "starter": False, "active": True}],
            }
        ],
        "boxscore": {},
    }
    monkeypatch.setattr(
        nlf,
        "http_get_with_retry",
        lambda *args, **kwargs: (200, pregame_espn_payload, 5.0, None),
    )

    summary = nlf.fetch_espn_game_summary("401999111", use_cache=False)
    assert summary["header"]["id"] == "401999111"
    assert len(summary["rosters"]) == 1
    assert summary["starters_source"] == "prior_game_lake_fallback"
    assert "starters" not in summary
    assert len(summary["projected_starters_fallback"]["LAL"]) == 5
    assert len(summary["projected_starters_fallback"]["BOS"]) == 5

    # Confirmed starters must NOT be contaminated by prior_game_lake_fallback.
    parsed = s0.extract_confirmed_starters_from_espn_summary(summary)
    assert parsed.get("LAL", {}).get("starters", []) == []
    assert parsed.get("BOS", {}).get("starters", []) == []

    # Verify detect_nba_book_pulled_stars audits all 10 projected fallback starters.
    expected = {
        "LAL": [{"name": nm, "team": "LAL", "is_starter": True} for nm in summary["projected_starters_fallback"]["LAL"]],
        "BOS": [{"name": nm, "team": "BOS", "is_starter": True} for nm in summary["projected_starters_fallback"]["BOS"]],
    }
    pp_lines = [
        {"player": f"LAL Starter {i}", "team": "LAL", "stat": "PTS"}
        for i in range(2, 6)  # LAL Starter 1 missing -> book-pulled!
    ]
    pulled = s0.detect_nba_book_pulled_stars(expected, prizepicks_lines=pp_lines)
    assert any(p["normalized_name"] == "lal starter 1" for p in pulled)


def test_lazy_fitz_import_when_fitz_and_pymupdf_absent() -> None:
    code = (
        "import sys; "
        "sys.modules['fitz'] = None; "
        "sys.modules['pymupdf'] = None; "
        "import intelligence.nba.nba_live_feeds as nlf; "
        "links = nlf.fetch_nba_official_injury_pdf_links("
        "html='<a href=\"https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-04_01_30PM.pdf\">pdf</a>'"
        "); "
        "assert len(links) == 1; "
        "print('LAZY_FITZ_OK')"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"stderr={proc.stderr}"
    assert "LAZY_FITZ_OK" in proc.stdout


def test_us_slate_date_prevents_b2b_hallucination_and_cup_date_drift(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import datetime, timezone

    # Dec 2 7:00 PM ET = 2026-12-03T00:00:00Z -> must stamp 2026-12-02, not 2026-12-03.
    # Dec 11 8:30 PM ET = 2026-12-12T01:30:00Z -> must stamp 2026-12-11, not 2026-12-12.
    assert cup_sync.to_nba_us_slate_date("2026-12-03T00:00:00Z") == "2026-12-02"
    assert cup_sync.to_nba_us_slate_date("2026-12-12T01:30:00Z") == "2026-12-11"

    sb_dec2 = _mock_scoreboard_payload(
        event_id="401990501",
        date_iso="2026-12-03T00:00:00Z",
        home_abbr="PHI",
        away_abbr="DEN",
        completed=True,
    )
    rows = cup_sync.parse_espn_scoreboard_to_schedule_rows(sb_dec2)
    assert len(rows) == 1
    assert rows[0]["game_date"] == "2026-12-02"

    # Default end_date during Dec 4-17 resolves to max(today_us, "2026-12-17").
    monkeypatch.setattr(
        cup_sync,
        "_utc_now",
        lambda: datetime(2026, 12, 5, 16, 0, 0, tzinfo=timezone.utc),
    )
    res = cup_sync.sync_nba_live_cup_and_boxscores(
        lake_dir=tmp_path / "lake",
        start_date="2026-12-05",
        end_date=None,
        dry_run=True,
        mock_scoreboards={},
        mock_summaries={},
    )
    assert res["end_date"] == "2026-12-17"


def test_cup_overlay_no_fabricated_standings_pairs_and_restricted_consolation() -> None:
    seed = [
        {
            "game_id": 401990601,
            "game_date": "2026-12-08",
            "home_abbreviation": "TBD",
            "away_abbreviation": "TBD",
            "notes_headline": "NBA Cup - Semifinals",
            "venue_address_city": "Las Vegas",
            "status_type_completed": False,
        },
        {
            "game_id": 401990602,
            "game_date": "2026-12-10",
            "home_abbreviation": "BOS",
            "away_abbreviation": "PHI",
            "notes_headline": "",
            "venue_address_city": "Boston",
            "status_type_completed": False,
        },
    ]
    mock_standings = {
        "children": [
            {
                "standings": {
                    "entries": [
                        {"team": {"abbreviation": "CLE"}},
                        {"team": {"abbreviation": "NYK"}},
                    ]
                }
            }
        ]
    }
    updated, stats = cup_sync.apply_cup_overlay_to_schedule_rows(
        seed, scoreboard_rows=[], standings_payload=mock_standings
    )
    by_id = {r["game_id"]: r for r in updated}
    assert by_id[401990601]["home_abbreviation"] == "TBD"
    assert by_id[401990601]["away_abbreviation"] == "TBD"
    assert stats["cup_tbd_resolved"] == 0
    assert by_id[401990602]["is_cup_consolation_game"] is False


def test_stage0_fetch_live_bundle_fail_closed_and_offline_normalizers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import importlib

    # Offline normalizers must still work when nba_live_feeds is unavailable.
    def _boom(name: str) -> Any:
        raise ImportError(f"cannot import {name}")

    monkeypatch.setattr(importlib, "import_module", _boom)
    assert s0.normalize_nba_team("lal") == "LAL"
    assert s0.normalize_nba_team("PHO") == "PHX"
    assert s0.normalize_player_name("Nikola Jokic") == "nikola jokic"
    monkeypatch.undo()

    # _fetch_live_bundle must fail closed when a required live feed raises.
    class _BrokenMod:
        @staticmethod
        def fetch_official_nba_injury_report(use_cache: bool = True) -> Any:
            raise RuntimeError("injury pdf endpoint down")

        @staticmethod
        def fetch_espn_scoreboard(date_yyyymmdd: str = "", use_cache: bool = True) -> Any:
            return {"events": []}

        @staticmethod
        def fetch_espn_injuries(use_cache: bool = True) -> Any:
            return []

    monkeypatch.setattr(s0, "_get_live_feeds_module", lambda: _BrokenMod())
    with pytest.raises(s0.NbaRosterFreshnessError, match="unreachable"):
        s0._fetch_live_feeds_bundle(date_yyyymmdd="20261204", use_cache=False, offline=False)

    # _fetch_live_feeds_bundle must fail closed when a required feed is stale.
    class _StaleMod:
        @staticmethod
        def fetch_official_nba_injury_report(use_cache: bool = True) -> Any:
            return {"status": "ok", "fetched_at_utc": "2020-01-01T00:00:00+00:00", "records": []}

        @staticmethod
        def fetch_espn_scoreboard(date_yyyymmdd: str = "", use_cache: bool = True) -> Any:
            return {"events": []}

        @staticmethod
        def fetch_espn_injuries(use_cache: bool = True) -> Any:
            return []

    monkeypatch.setattr(s0, "_get_live_feeds_module", lambda: _StaleMod())
    with pytest.raises(s0.NbaRosterFreshnessError, match="stale"):
        s0._fetch_live_feeds_bundle(date_yyyymmdd="20261204", use_cache=False, offline=False)
