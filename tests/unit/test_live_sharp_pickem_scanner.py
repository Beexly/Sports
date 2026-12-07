"""Unit tests for scripts/ops/live_sharp_pickem_scanner.py."""
from __future__ import annotations

import math
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = _REPO_ROOT / "scripts" / "ops"
for _p in (str(_OPS_DIR), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import live_sharp_pickem_scanner as scanner_mod  # noqa: E402
from live_sharp_pickem_scanner import (  # noqa: E402
    build_zero_overlap_slips,
    estimate_calibrated_line_gap_prob,
    estimate_calibrated_line_gap_probs,
    fetch_prizepicks_standard_lines,
    fetch_underdog_v2_lines,
    match_sharp_edges,
    run_scan,
)


def test_integer_line_push_win_separation_and_half_line_zero_push() -> None:
    # Josh Allen pass_tds LOWER 2.0 vs Pinnacle 1.5 (p_fair_over=0.44 => P(X<=1)=0.56).
    probs_int = estimate_calibrated_line_gap_probs(
        p_ref_side=0.56,
        ref_line=1.5,
        app_line=2.0,
        side="LOWER",
        stat_key="pass_tds",
    )
    assert math.isclose(
        probs_int["p_win"] + probs_int["p_push"] + probs_int["p_loss"], 1.0, abs_tol=1e-6
    )
    assert probs_int["p_push"] == pytest.approx(0.250474, abs=1e-3)
    # p_win strictly excludes push mass (cannot include 0.5 * p_push).
    assert probs_int["p_win"] < 0.56
    assert probs_int["p_win_conditional"] == pytest.approx(
        probs_int["p_win"] / (1.0 - probs_int["p_push"]), abs=1e-5
    )
    assert 0.68 <= probs_int["p_win_conditional"] <= 0.72

    # Half-line discrete prop must have exact zero push mass.
    probs_half = estimate_calibrated_line_gap_probs(
        p_ref_side=0.56,
        ref_line=1.5,
        app_line=2.5,
        side="LOWER",
        stat_key="pass_tds",
    )
    assert probs_half["p_push"] == 0.0
    assert probs_half["p_win"] == pytest.approx(probs_half["p_win_conditional"], abs=1e-6)
    assert math.isclose(probs_half["p_win"] + probs_half["p_loss"], 1.0, abs_tol=1e-6)

    # Zero-gap integer symmetry: P(X > 5) == P(X < 5) => p_win_conditional == 0.50.
    probs_even = estimate_calibrated_line_gap_probs(
        p_ref_side=0.50,
        ref_line=5.0,
        app_line=5.0,
        side="OVER",
        stat_key="receptions",
    )
    assert probs_even["p_push"] > 0.15
    assert probs_even["p_win"] == pytest.approx(probs_even["p_loss"], abs=1e-5)
    assert probs_even["p_win_conditional"] == pytest.approx(0.50, abs=1e-4)
    assert estimate_calibrated_line_gap_prob(
        p_ref_side=0.50, ref_line=5.0, app_line=5.0, side="OVER", stat_key="receptions"
    ) == pytest.approx(0.50, abs=1e-4)

    # Continuous yardage props carry 0.0 push mass.
    probs_cont = estimate_calibrated_line_gap_probs(
        p_ref_side=0.52,
        ref_line=70.5,
        app_line=64.5,
        side="HIGHER",
        stat_key="rush_yds",
    )
    assert probs_cont["p_push"] == 0.0
    assert probs_cont["p_win"] == probs_cont["p_win_conditional"]
    assert math.isclose(probs_cont["p_win"] + probs_cont["p_loss"], 1.0, abs_tol=1e-6)


def test_underdog_stat_precedence_prefers_machine_stat_over_display_stat(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = {
        "appearances": [
            {"id": "a1", "player_id": "p1", "match_id": "g1"},
            {"id": "a2", "player_id": "p1", "match_id": "g1"},
            {"id": "a3", "player_id": "p1", "match_id": "g1"},
            {"id": "a4", "player_id": "p1", "match_id": "g1"},
        ],
        "players": [
            {"id": "p1", "sport_id": "NFL", "first_name": "Josh", "last_name": "Allen"}
        ],
        "games": [
            {
                "id": "g1",
                "abbreviated_title": "BUF @ NE",
                "scheduled_at": "2026-12-07T01:20:00Z",
            }
        ],
        "over_under_lines": [
            {
                "status": "active",
                "stat_value": 1.5,
                "over_under": {
                    "appearance_stat": {
                        "appearance_id": "a1",
                        "stat": "passing_tds",
                        "display_stat": "Touchdowns",
                    }
                },
                "options": [
                    {"choice": "higher", "payout_multiplier": 1.0},
                    {"choice": "lower", "payout_multiplier": 1.0},
                ],
            },
            {
                "status": "active",
                "stat_value": 24.5,
                "over_under": {
                    "appearance_stat": {
                        "appearance_id": "a2",
                        "stat": "unmapped_custom_key",
                        "display_stat": "Rushing Yards",
                    }
                },
                "options": [
                    {"choice": "higher", "payout_multiplier": 1.0},
                    {"choice": "lower", "payout_multiplier": 1.0},
                ],
            },
            {
                "status": "active",
                "stat_value": 3.5,
                "over_under": {
                    "appearance_stat": {
                        "appearance_id": "a3",
                        "stat": "",
                        "display_stat": "Completions",
                    }
                },
                "options": [
                    {"choice": "higher", "payout_multiplier": 1.0},
                    {"choice": "lower", "payout_multiplier": 1.0},
                ],
            },
            {
                "status": "active",
                "stat_value": 55.5,
                "over_under": {
                    "appearance_stat": {
                        "appearance_id": "a4",
                        "stat": "1q_passing_yards",
                        "display_stat": "Passing Yards",
                    }
                },
                "options": [
                    {"choice": "higher", "payout_multiplier": 1.0},
                    {"choice": "lower", "payout_multiplier": 1.0},
                ],
            },
        ],
    }

    class _Resp:
        status_code = 200

        def json(self) -> dict[str, object]:
            return payload

    monkeypatch.setattr(httpx, "get", lambda *a, **k: _Resp())
    now = datetime(2026, 12, 6, 18, 0, 0, tzinfo=UTC)
    status, rows = fetch_underdog_v2_lines("NFL", upcoming_only=True, now_utc=now)
    assert status == "OK"
    stats = [r["stat"] for r in rows]
    assert stats == ["pass_tds", "rush_yds", "pass_comp"]
    assert rows[0]["book"] == "Underdog"


def test_fetch_prizepicks_standard_lines_filters_goblins_demons_promos_and_specials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen_urls: list[str] = []
    payload = {
        "included": [
            {
                "type": "new_player",
                "id": "np1",
                "attributes": {"display_name": "Josh Allen", "team": "BUF", "position": "QB"},
            },
            {
                "type": "new_player",
                "id": "np2",
                "attributes": {
                    "display_name": "Josh Allen + Drake Maye",
                    "team": "BUF",
                    "position": "QB",
                },
            },
        ],
        "data": [
            {
                "id": "ok_std",
                "attributes": {
                    "odds_type": "standard",
                    "status": "pre_game",
                    "stat_type": "Passing Yards",
                    "line_score": 255.5,
                    "start_time": "2026-12-07T01:20:00Z",
                    "description": "BUF @ NE",
                },
                "relationships": {"new_player": {"data": {"id": "np1"}}},
            },
            {
                "id": "skip_goblin",
                "attributes": {
                    "odds_type": "goblin",
                    "status": "pre_game",
                    "stat_type": "Passing Yards",
                    "line_score": 200.5,
                    "start_time": "2026-12-07T01:20:00Z",
                },
                "relationships": {"new_player": {"data": {"id": "np1"}}},
            },
            {
                "id": "skip_demon",
                "attributes": {
                    "odds_type": "demon",
                    "status": "pre_game",
                    "stat_type": "Passing TDs",
                    "line_score": 2.5,
                    "start_time": "2026-12-07T01:20:00Z",
                },
                "relationships": {"new_player": {"data": {"id": "np1"}}},
            },
            {
                "id": "skip_promo",
                "attributes": {
                    "odds_type": "standard",
                    "is_promo": True,
                    "status": "pre_game",
                    "stat_type": "Passing Yards",
                    "line_score": 0.5,
                    "start_time": "2026-12-07T01:20:00Z",
                },
                "relationships": {"new_player": {"data": {"id": "np1"}}},
            },
            {
                "id": "skip_1q",
                "attributes": {
                    "odds_type": "standard",
                    "status": "pre_game",
                    "stat_type": "1Q Passing Yards",
                    "line_score": 55.5,
                    "start_time": "2026-12-07T01:20:00Z",
                },
                "relationships": {"new_player": {"data": {"id": "np1"}}},
            },
            {
                "id": "skip_1h",
                "attributes": {
                    "odds_type": "standard",
                    "status": "pre_game",
                    "stat_type": "1H Rush Yards",
                    "line_score": 18.5,
                    "start_time": "2026-12-07T01:20:00Z",
                },
                "relationships": {"new_player": {"data": {"id": "np1"}}},
            },
            {
                "id": "skip_longest",
                "attributes": {
                    "odds_type": "standard",
                    "status": "pre_game",
                    "stat_type": "Longest Rush",
                    "line_score": 14.5,
                    "start_time": "2026-12-07T01:20:00Z",
                },
                "relationships": {"new_player": {"data": {"id": "np1"}}},
            },
            {
                "id": "skip_combo",
                "attributes": {
                    "odds_type": "standard",
                    "status": "pre_game",
                    "stat_type": "Passing Yards",
                    "line_score": 490.5,
                    "start_time": "2026-12-07T01:20:00Z",
                },
                "relationships": {"new_player": {"data": {"id": "np2"}}},
            },
            {
                "id": "skip_started",
                "attributes": {
                    "odds_type": "standard",
                    "status": "pre_game",
                    "stat_type": "Rushing Yards",
                    "line_score": 32.5,
                    "start_time": "2026-12-06T17:00:00Z",
                },
                "relationships": {"new_player": {"data": {"id": "np1"}}},
            },
        ],
    }

    class _Resp:
        status_code = 200

        def json(self) -> dict[str, object]:
            return payload

    def _fake_get(url: str, *a: object, **k: object) -> _Resp:
        seen_urls.append(url)
        return _Resp()

    monkeypatch.setattr(httpx, "get", _fake_get)
    now = datetime(2026, 12, 6, 18, 0, 0, tzinfo=UTC)
    status, rows = fetch_prizepicks_standard_lines("NFL", upcoming_only=True, now_utc=now)
    assert status == "OK"
    assert len(rows) == 1
    assert rows[0]["book"] == "PrizePicks"
    assert rows[0]["player"] == "Josh Allen"
    assert rows[0]["team"] == "BUF"
    assert rows[0]["stat"] == "pass_yds"
    assert rows[0]["line"] == 255.5
    assert rows[0]["is_flat_1x"] is True
    assert "league_id=9" in seen_urls[0]
    assert "per_page=1000" in seen_urls[0]

    fetch_prizepicks_standard_lines("NBA", upcoming_only=True, now_utc=now)
    assert "league_id=7" in seen_urls[1]


def test_multi_book_edge_matching_ev_and_offline_resilient_run_scan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    soft_lines = [
        {
            "book": "Underdog",
            "player": "Josh Allen",
            "player_norm": "josh allen",
            "matchup": "BUF @ NE",
            "scheduled_at": "2026-12-07T01:20:00Z",
            "stat": "pass_tds",
            "line": 2.0,
            "is_flat_1x": True,
        },
        {
            "book": "PrizePicks",
            "player": "Josh Allen",
            "player_norm": "josh allen",
            "matchup": "BUF @ NE",
            "scheduled_at": "2026-12-07T01:20:00Z",
            "stat": "pass_tds",
            "line": 2.5,
            "is_flat_1x": True,
        },
        {
            "book": "PrizePicks",
            "player": "James Cook",
            "player_norm": "james cook",
            "matchup": "BUF @ NE",
            "scheduled_at": "2026-12-07T01:20:00Z",
            "stat": "rush_yds",
            "line": 62.5,
            "is_flat_1x": True,
        },
    ]
    pin_lines = [
        {
            "player": "Josh Allen",
            "player_norm": "josh allen",
            "stat": "pass_tds",
            "line": 1.5,
            "over_odds": 115,
            "under_odds": -145,
            "p_fair_over": 0.44,
            "p_fair_under": 0.56,
        },
        {
            "player": "James Cook",
            "player_norm": "james cook",
            "stat": "rush_yds",
            "line": 74.5,
            "over_odds": -125,
            "under_odds": -105,
            "p_fair_over": 0.54,
            "p_fair_under": 0.46,
        },
    ]
    edges = match_sharp_edges(soft_lines, pin_lines, min_leg_prob=0.545)
    assert len(edges) == 3
    books = {e["book"] for e in edges}
    assert books == {"Underdog", "PrizePicks"}
    for e in edges:
        assert math.isclose(e["p_win"] + e["p_push"] + e["p_loss"], 1.0, abs_tol=1e-3)
        assert "ev_5flex_pct" in e
        assert "ev_6flex_pct" in e
        assert e["ev_5flex_pct"] > 0.0

    # Zero-overlap slips must not duplicate Josh Allen across slips even with 2 books.
    slips = build_zero_overlap_slips(edges, (2, 1), max_ticket_exposure=1)
    slip_players = [leg["player_norm"] for slip in slips for leg in slip["legs"]]
    assert len(slip_players) == len(set(slip_players))

    # Offline / failing Underdog must not prevent PrizePicks edges in run_scan.
    monkeypatch.setattr(
        scanner_mod,
        "fetch_underdog_v2_lines",
        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("UD offline")),
    )
    monkeypatch.setattr(
        scanner_mod,
        "fetch_prizepicks_standard_lines",
        lambda *a, **k: ("OK", [row for row in soft_lines if row["book"] == "PrizePicks"]),
    )
    monkeypatch.setattr(
        scanner_mod,
        "fetch_pinnacle_arcadia_props",
        lambda *a, **k: ("OK", pin_lines),
    )
    res = run_scan(sport="nfl", min_leg_prob=0.545)
    nfl = res["sports"]["NFL"]
    assert nfl["underdog_status"].startswith("ERR:")
    assert nfl["prizepicks_status"] == "OK"
    assert nfl["prizepicks_standard_count"] == 2
    assert nfl["matched_edges_count"] == 2
    assert all(e["book"] == "PrizePicks" for e in nfl["top_edges"])
