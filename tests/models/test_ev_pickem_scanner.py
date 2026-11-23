from datetime import datetime, timedelta, timezone

from scripts.ops.gse_ev_pickem_scanner import (
    BREAKEVEN_5_FLEX,
    american_to_implied_prob,
    build_ev_opportunities,
    devig_multiplicative,
    is_snapshot_fresh,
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
