#!/usr/bin/env python3
"""Unit tests for scripts/ops/publish_nfl_slate_to_neon.py (Week-agnostic 1..22 Neon publisher)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops import publish_nfl_slate_to_neon as pub


def _fake_w13_completed_scoreboard() -> dict:
    return {
        "season": {"year": 2026, "type": 2},
        "week": {"number": 13},
        "events": [
            {
                "id": "401873108",
                "date": "2026-12-08T01:15Z",
                "status": {"type": {"name": "STATUS_FINAL", "completed": True}},
                "competitions": [
                    {
                        "venue": {"fullName": "Lumen Field", "indoor": False},
                        "competitors": [
                            {"homeAway": "away", "score": "24", "team": {"abbreviation": "DAL", "displayName": "Dallas Cowboys"}},
                            {"homeAway": "home", "score": "27", "team": {"abbreviation": "SEA", "displayName": "Seattle Seahawks"}},
                        ],
                    }
                ],
            }
        ],
    }


def _fake_w14_scoreboard() -> dict:
    return {
        "season": {"year": 2026, "type": 2},
        "week": {"number": 14},
        "events": [
            {
                "id": "401873120",
                "date": "2026-12-11T01:15Z",
                "status": {"type": {"name": "STATUS_SCHEDULED", "completed": False}},
                "competitions": [
                    {
                        "venue": {"fullName": "Gillette Stadium", "indoor": False},
                        "odds": [{"details": "MIN -3.5", "overUnder": 45.5}],
                        "competitors": [
                            {"homeAway": "away", "team": {"abbreviation": "MIN", "displayName": "Minnesota Vikings"}},
                            {"homeAway": "home", "team": {"abbreviation": "NE", "displayName": "New England Patriots"}},
                        ],
                    }
                ],
            },
            {
                "id": "401873121",
                "date": "2026-12-13T18:00Z",
                "status": {"type": {"name": "STATUS_SCHEDULED", "completed": False}},
                "competitions": [
                    {
                        "venue": {"fullName": "Ford Field", "indoor": True},
                        "odds": [{"details": "DET -9.5", "overUnder": 48.5}],
                        "competitors": [
                            {"homeAway": "away", "team": {"abbreviation": "TEN", "displayName": "Tennessee Titans"}},
                            {"homeAway": "home", "team": {"abbreviation": "DET", "displayName": "Detroit Lions"}},
                        ],
                    }
                ],
            },
        ],
    }


def _fake_standings_32() -> dict:
    afc_abbrs = ["BUF", "MIA", "NE", "NYJ", "BAL", "CIN", "CLE", "PIT", "HOU", "IND", "JAX", "TEN", "DEN", "KC", "LAC", "LV"]
    nfc_abbrs = ["DAL", "NYG", "PHI", "WAS", "CHI", "DET", "GB", "MIN", "ATL", "CAR", "NO", "TB", "ARI", "LAR", "SEA", "SF"]

    def _entries(abbrs: list[str], offset: int) -> list[dict]:
        rows = []
        for idx, ab in enumerate(abbrs):
            wins = max(1, 11 - (idx % 10))
            losses = 12 - wins
            pf = 250 + wins * 14 + offset
            pa = 240 + losses * 11
            rows.append(
                {
                    "team": {"abbreviation": ab},
                    "stats": [
                        {"name": "wins", "value": float(wins)},
                        {"name": "losses", "value": float(losses)},
                        {"name": "ties", "value": 0.0},
                        {"name": "pointsFor", "value": float(pf)},
                        {"name": "pointsAgainst", "value": float(pa)},
                    ],
                }
            )
        return rows

    return {
        "children": [
            {"abbreviation": "AFC", "standings": {"entries": _entries(afc_abbrs, 5)}},
            {"abbreviation": "NFC", "standings": {"entries": _entries(nfc_abbrs, 0)}},
        ]
    }


def test_canonical_week_mapping_and_tuesday_rollover() -> None:
    assert pub.canonical_nfl_week(14, 2) == 14
    assert pub.canonical_nfl_week(1, 3) == 19
    assert pub.canonical_nfl_week(5, 3) == 22

    # 12 hours after W13 MNF finished -> automatically rolls forward into W14
    now_tue = datetime(2026, 12, 8, 13, 30, tzinfo=timezone.utc)
    fetched_urls: list[str] = []

    def fake_fetch(url: str):
        fetched_urls.append(url)
        if "week=14" in url:
            return _fake_w14_scoreboard()
        return _fake_w13_completed_scoreboard()

    cal = pub.resolve_espn_calendar_and_games(
        _fake_w13_completed_scoreboard(),
        now_utc=now_tue,
        fetch_fn=fake_fetch,
    )
    assert cal["week"] == 14
    assert len(cal["slate_games"]) == 2
    assert any("week=14" in u for u in fetched_urls)


def test_parse_espn_standings_32_sorted() -> None:
    res = pub.parse_espn_standings_32(_fake_standings_32())
    assert len(res["afc"]) == 16
    assert len(res["nfc"]) == 16
    assert res["afc"][0]["winPctNum"] >= res["afc"][-1]["winPctNum"]
    assert res["nfc"][0]["winPctNum"] >= res["nfc"][-1]["winPctNum"]


def test_conserved_sim_public_safety_and_stage5_bounds() -> None:
    cal = pub.resolve_espn_calendar_and_games(
        _fake_w14_scoreboard(),
        now_utc=datetime(2026, 12, 9, 18, 0, tzinfo=timezone.utc),
        explicit_week=14,
    )
    sim = pub.simulate_conserved_matchup_10k(cal["game_specs"][0], excluded_players={"injured player"})
    assert sim["conservation_l1_residual"] < 1e-6

    pinnacle_lines = {
        "MIN @ NE": {
            "away": "MIN",
            "home": "NE",
            "spread_home": 3.5,
            "home_spread_odds": -108,
            "away_spread_odds": -112,
            "home_fair_p": 0.42,
            "away_fair_p": 0.58,
            "total_points": 45.5,
        }
    }
    compiled = pub.compile_nfl_sniper_and_sealed_board(
        cal,
        repo_root=REPO_ROOT,
        pinnacle_lines=pinnacle_lines,
        excluded_players=set(),
        now_utc=datetime(2026, 12, 9, 18, 0, tzinfo=timezone.utc),
    )

    gate = compiled["public_sniper_gate_card"]
    assert gate["status"] == "PASS_ONLY"
    assert gate["unlocked"] is False
    assert gate["plays"] == []
    assert compiled["member_packet"]["publish_official_picks_allowed"] is False
    assert compiled["member_packet"]["public_commitment"]["committed_count"] == 0
    assert compiled["member_packet"]["payload_json"]["sniper_card"] == []

    board = compiled["sealed_board"]
    assert board["counts"]["abstain"] == 0
    assert board["counts"]["publish"] == 0
    for row in [*board["main"], *board["passes"]]:
        assert row["publishAllowed"] is False
        conf_n = int(str(row["confidence_display"]).split("/")[0])
        assert conf_n <= 78
        assert not pub.PUBLIC_BANNED_TERMS_RE.search(row["rationale"])
        row["rationale"].encode("ascii")


def test_week14_dk_live_pool_stage0_zero_and_showdown_solver() -> None:
    cal = pub.resolve_espn_calendar_and_games(
        _fake_w14_scoreboard(),
        now_utc=datetime(2026, 12, 9, 18, 0, tzinfo=timezone.utc),
        explicit_week=14,
    )

    def fake_fetch(url: str):
        if "getcontests" in url:
            return {
                "Contests": [{"id": 1, "dg": 157848}, {"id": 2, "dg": 157854}],
                "DraftGroups": [
                    {
                        "DraftGroupId": 157848,
                        "GameTypeId": 1,
                        "GameCount": 12,
                        "StartDate": "2026-12-13T18:00:00Z",
                        "StartDateEst": "2026-12-13T13:00:00",
                    },
                    {
                        "DraftGroupId": 157854,
                        "GameTypeId": 96,
                        "GameCount": 1,
                        "ContestStartTimeSuffix": " (MIN @ NE)",
                        "StartDate": "2026-12-11T01:15:00Z",
                        "StartDateEst": "2026-12-10T20:15:00",
                    },
                ],
            }
        if "draftGroupId=157848" in url:
            return {
                "teamList": {"617": {"at": "TEN", "ht": "DET", "atid": 336, "htid": 334, "tz": "/Date(1797166800000)/"}},
                "playerList": [
                    {"pid": 101, "pdkid": 101, "did": 501, "fn": "Jahmyr", "ln": "Gibbs", "pn": "RB", "s": 9700, "ppg": "31.1", "tid": 334, "atabbr": "TEN", "htabbr": "DET", "i": "Q"}
                ],
            }
        if "draftGroupId=157854" in url:
            return {
                "teamList": {"618": {"at": "MIN", "ht": "NE", "atid": 347, "htid": 348, "tz": "/Date(1796933700000)/"}},
                "playerList": [
                    {"pid": 201, "pdkid": 201, "did": 601, "fn": "Justin", "ln": "Jefferson", "pn": "WR", "s": 11000, "ppg": "19.5", "tid": 347, "atabbr": "MIN", "htabbr": "NE", "i": ""},
                    {"pid": 202, "pdkid": 202, "did": 602, "fn": "Kirk", "ln": "Cousins", "pn": "QB", "s": 9600, "ppg": "18.2", "tid": 347, "atabbr": "MIN", "htabbr": "NE", "i": ""},
                    {"pid": 203, "pdkid": 203, "did": 603, "fn": "Jordan", "ln": "Addison", "pn": "WR", "s": 7400, "ppg": "13.1", "tid": 347, "atabbr": "MIN", "htabbr": "NE", "i": ""},
                    {"pid": 204, "pdkid": 204, "did": 604, "fn": "Out", "ln": "Player", "pn": "WR", "s": 6800, "ppg": "12.0", "tid": 348, "atabbr": "MIN", "htabbr": "NE", "i": ""},
                    {"pid": 205, "pdkid": 205, "did": 605, "fn": "Rhamondre", "ln": "Stevenson", "pn": "RB", "s": 8800, "ppg": "15.4", "tid": 348, "atabbr": "MIN", "htabbr": "NE", "i": ""},
                    {"pid": 206, "pdkid": 206, "did": 606, "fn": "Tommy", "ln": "DeVito", "pn": "QB", "s": 7000, "ppg": "14.2", "tid": 348, "atabbr": "MIN", "htabbr": "NE", "i": ""},
                    {"pid": 207, "pdkid": 207, "did": 607, "fn": "Hunter", "ln": "Henry", "pn": "TE", "s": 4200, "ppg": "8.4", "tid": 348, "atabbr": "MIN", "htabbr": "NE", "i": ""},
                    {"pid": 208, "pdkid": 208, "did": 608, "fn": "Patriots", "ln": "DST", "pn": "DST", "s": 3200, "ppg": "6.0", "tid": 348, "atabbr": "MIN", "htabbr": "NE", "i": ""},
                    {"pid": 209, "pdkid": 209, "did": 609, "fn": "Vikings", "ln": "DST", "pn": "DST", "s": 3400, "ppg": "6.5", "tid": 347, "atabbr": "MIN", "htabbr": "NE", "i": ""},
                ],
            }
        return {}

    pool = pub.build_or_refresh_active_dk_pool(
        cal,
        repo_root=REPO_ROOT,
        excluded_players={"out player"},
        confirmed_qb1={"MIN": "Kirk Cousins", "NE": "Tommy DeVito"},
        fetch_fn=fake_fetch,
        now_utc=datetime(2026, 12, 9, 18, 0, tzinfo=timezone.utc),
    )
    assert pool["week"] == 14
    out_p = next(p for p in pool["players"] if p["name"] == "Out Player")
    assert out_p["status"] == "O"
    assert out_p["proj"] == 0.0
    assert len(pool["showdownLineups"]) >= 1
    for lu in pool["showdownLineups"]:
        assert lu["totalSalary"] <= 50000
        teams = {lu["captain"]["team"]} | {f["team"] for f in lu["flex"]}
        assert len(teams) == 2


def test_neon_sleep_window_skips_db_connect() -> None:
    sleep_utc = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)
    with patch.object(pub, "_connect_neon") as mock_conn:
        res = pub.publish_nfl_slate_to_neon(
            repo_root=REPO_ROOT,
            skip_network=True,
            now_utc=sleep_utc,
        )
    mock_conn.assert_not_called()
    assert res["sleep_window_active"] is True
    assert res["persisted"] is False
    assert res["skipped_reason"] == "NEON_SLEEP_WINDOW_0830_1230_UTC"
