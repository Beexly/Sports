from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from scripts.ops import gse_ev_pickem_scanner as scanner
from scripts.ops.gse_ev_pickem_scanner import (
    BREAKEVEN_5_FLEX,
    american_to_implied_prob,
    build_ev_opportunities,
    devig_multiplicative,
    fetch_live_pinnacle_arcadia_consensus,
    is_snapshot_fresh,
    load_stage0_excluded_players,
    parse_prizepicks_payload,
    parse_underdog_payload,
    pickem_ev_pct,
)


def test_devig_multiplicative_and_ev_math() -> None:
    p_over, p_under = devig_multiplicative(-135, 105)
    assert abs((p_over + p_under) - 1.0) < 1e-9
    assert 0.54 < p_over < 0.56
    assert pickem_ev_pct(0.58, BREAKEVEN_5_FLEX) > 6.0
    assert american_to_implied_prob(-110) > 0.52


def test_cross_book_discrepancy_and_freshness_gate() -> None:
    now = datetime(2026, 11, 23, 20, 0, 0, tzinfo=timezone.utc)
    fresh_ts = (now - timedelta(minutes=4)).isoformat()
    stale_ts = (now - timedelta(minutes=40)).isoformat()

    pp_payload = {
        "data": [
            {
                "id": "1",
                "attributes": {
                    "odds_type": "standard",
                    "stat_type": "Passing Yards",
                    "line_score": 235.5,
                    "updated_at": fresh_ts,
                    "start_time": "2026-11-26T17:30:00Z",
                    "description": "KC/BUF",
                },
                "relationships": {"new_player": {"data": {"id": "p1"}}},
            },
            {
                "id": "2",
                "attributes": {
                    "odds_type": "standard",
                    "stat_type": "Receiving Yards",
                    "line_score": 61.5,
                    "updated_at": stale_ts,
                    "start_time": "2026-11-26T17:30:00Z",
                    "description": "KC/BUF",
                },
                "relationships": {"new_player": {"data": {"id": "p2"}}},
            },
        ],
        "included": [
            {"type": "new_player", "id": "p1", "attributes": {"display_name": "Patrick Mahomes", "team": "KC"}},
            {"type": "new_player", "id": "p2", "attributes": {"display_name": "Xavier Worthy", "team": "KC"}},
        ],
    }

    ud_payload = {
        "over_under_lines": [
            {
                "id": "u1",
                "status": "active",
                "stat_value": 251.5,
                "updated_at": fresh_ts,
                "over_under": {"appearance_stat": {"appearance_id": "a1", "stat": "passing_yds", "display_stat": "Passing Yards"}},
                "options": [{"choice": "higher", "decimal_price": 1.0}, {"choice": "lower", "decimal_price": 1.0}],
            },
            {
                "id": "u2",
                "status": "active",
                "stat_value": 72.5,
                "updated_at": stale_ts,
                "over_under": {"appearance_stat": {"appearance_id": "a2", "stat": "receiving_yds", "display_stat": "Receiving Yards"}},
                "options": [{"choice": "higher", "decimal_price": 1.0}, {"choice": "lower", "decimal_price": 1.0}],
            },
        ],
        "appearances": [
            {"id": "a1", "player_id": "up1"},
            {"id": "a2", "player_id": "up2"},
        ],
        "players": [
            {"id": "up1", "first_name": "Patrick", "last_name": "Mahomes", "team": "KC"},
            {"id": "up2", "first_name": "Xavier", "last_name": "Worthy", "team": "KC"},
        ],
    }

    pp_rows = parse_prizepicks_payload(pp_payload, "NFL")
    ud_rows = parse_underdog_payload(ud_payload, "NFL")
    assert len(pp_rows) == 2
    assert len(ud_rows) == 2

    ok, _ = is_snapshot_fresh(fresh_ts, now, 15)
    assert ok is True
    bad, _ = is_snapshot_fresh(stale_ts, now, 15)
    assert bad is False

    board = build_ev_opportunities(pp_rows, ud_rows, now=now, require_fresh_minutes=15)
    assert board["counts"]["total_edges"] == 1
    assert board["edges"][0]["player_name"] == "Patrick Mahomes"
    assert board["edges"][0]["book"] == "PrizePicks"
    assert board["edges"][0]["line_gap"] == 16.0


def test_fetch_pinnacle_related_straight_unlocks_nfl_player_props(monkeypatch) -> None:
    now = datetime(2026, 12, 7, 13, 0, 0, tzinfo=timezone.utc)
    now_iso = now.isoformat()
    future_iso = (now + timedelta(hours=10)).isoformat()
    past_iso = (now - timedelta(hours=2)).isoformat()

    matchups_payload = [
        {"id": 1640935540, "parentId": None, "type": "matchup", "startTime": future_iso},
        {"id": 9990001, "parentId": None, "type": "matchup", "startTime": past_iso},
        {
            "id": 1641572140,
            "parentId": 1640935540,
            "type": "special",
            "startTime": future_iso,
            "special": {"category": "Player Props", "description": "CeeDee Lamb Total Receptions"},
            "participants": [{"id": 1, "name": "Over"}, {"id": 2, "name": "Under"}],
        },
        {
            "id": 9990002,
            "parentId": 9990001,
            "type": "special",
            "startTime": past_iso,
            "special": {"category": "Player Props", "description": "Started Player Total Receiving Yards"},
            "participants": [{"id": 3, "name": "Over"}, {"id": 4, "name": "Under"}],
        },
    ]
    related_payload = [
        {
            "matchupId": 1641572140,
            "key": "s;0;ou",
            "period": 0,
            "type": "total",
            "isAlternate": False,
            "prices": [
                {"participantId": 1, "points": 7.5, "price": 105},
                {"participantId": 2, "points": 7.5, "price": -132},
            ],
        },
        {
            "matchupId": 1641572140,
            "key": "s;0;ou;alt",
            "period": 0,
            "type": "total",
            "isAlternate": True,
            "prices": [
                {"participantId": 1, "points": 8.5, "price": 180},
                {"participantId": 2, "points": 8.5, "price": -240},
            ],
        },
    ]

    called_urls: list[str] = []

    def fake_fetch(url: str, timeout: int = 12):
        called_urls.append(url)
        if url.endswith("/leagues/889/matchups"):
            return matchups_payload, now_iso
        if url.endswith("/leagues/889/markets/straight"):
            return [], now_iso
        if url.endswith("/matchups/1640935540/markets/related/straight"):
            return related_payload, now_iso
        raise AssertionError(f"Unexpected URL fetched: {url}")

    monkeypatch.setattr(scanner, "fetch_json_with_timestamp", fake_fetch)

    lookup, status = fetch_live_pinnacle_arcadia_consensus(leagues=("NFL",), now=now)
    assert ("NFL", "ceedee lamb", "receptions") in lookup
    entry = lookup[("NFL", "ceedee lamb", "receptions")]
    assert entry["line"] == 7.5
    assert entry["over_american"] == 105
    assert entry["under_american"] == -132
    assert 0.5 < entry["fair_under_prob"] < 0.65
    assert status["NFL"]["props"] == 1
    assert status["NFL"]["related_parents_fetched"] == 1
    assert not any("9990001" in u for u in called_urls)


def test_load_stage0_excluded_players_prefers_active_then_newest_week(tmp_path: Path) -> None:
    (tmp_path / "data" / "nflverse").mkdir(parents=True)
    (tmp_path / "data" / "published").mkdir(parents=True)
    (tmp_path / "data" / "nflverse" / "stage0_truth_s2026_w12.json").write_text(
        json.dumps({"excluded_players": ["Old W12 Guy"]}), encoding="utf-8"
    )
    (tmp_path / "data" / "nflverse" / "stage0_truth_s2026_w13.json").write_text(
        json.dumps({"excluded_players": ["W13 Player"]}), encoding="utf-8"
    )
    (tmp_path / "data" / "published" / "stage0_truth_active.json").write_text(
        json.dumps({
            "excluded_players": [{"name": "Active Scratch"}],
            "excluded_players_union": ["Union Scratch"],
        }),
        encoding="utf-8",
    )

    excl = load_stage0_excluded_players(repo_root=tmp_path)
    assert "active scratch" in excl
    assert "union scratch" in excl
    assert "tee higgins" in excl
    assert "old w12 guy" not in excl

    (tmp_path / "data" / "published" / "stage0_truth_active.json").unlink()
    excl_w13 = load_stage0_excluded_players(repo_root=tmp_path)
    assert "w13 player" in excl_w13
    assert "old w12 guy" not in excl_w13
