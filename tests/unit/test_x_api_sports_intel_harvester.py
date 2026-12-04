"""Unit tests for the metered X API v2 NFL & NBA situational harvester and reader."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from intelligence.context.x_api_situational_feed import (
    load_x_api_situational_pack,
    summarize_team_situational_flags,
)
from scripts.ops.x_api_sports_intel_harvester import (
    HARD_SAFETY_CEILING_USD,
    MAX_QUERY_CHARS,
    QUERY_LANES,
    BudgetLedger,
    compile_harvest_payload,
    run_harvest,
    to_pure_ascii,
    write_ascii_outputs,
)


def test_query_lanes_within_x_api_limits_and_cost_ceiling() -> None:
    assert len(QUERY_LANES) == 8
    for lane in QUERY_LANES:
        assert len(lane.query) <= MAX_QUERY_CHARS
        assert "-is:retweet" in lane.query
        assert "-is:reply" in lane.query

    dry = run_harvest(
        env_file=None,
        max_budget_usd=2.75,
        allow_higher_budget=False,
        dry_run=True,
        json_out=Path("unused.json"),
        feed_out=Path("unused.jsonl"),
    )
    assert dry["mode"] == "dry_run"
    assert dry["projected_worst_case_usd"] == 4.65
    assert dry["projected_worst_case_usd"] > HARD_SAFETY_CEILING_USD


def test_budget_ledger_enforces_hard_cap_and_deduplication() -> None:
    ledger = BudgetLedger(max_budget_usd=0.65)
    assert ledger.can_afford_lane(QUERY_LANES[0]) is True

    ledger.record_response(["p1", "p2", "p3"], ["u1", "u2"])
    ledger.record_response(["p2", "p3", "p4"], ["u2"])
    assert ledger.estimated_spend_usd == round((4 * 0.005) + (2 * 0.010), 4)
    assert ledger.worst_case_gross_usd == round((6 * 0.005) + (3 * 0.010), 4)
    # Next 40-post lane worst-case = 40 * (0.005 + 0.010) = 0.60; total 0.64 <= 0.65
    assert ledger.can_afford_lane(QUERY_LANES[0]) is True

    # Spend more so next 40-post lane (0.06 + 0.60 = 0.66) exceeds 0.65
    ledger.record_response(["p5", "p6"], ["u3"])
    assert ledger.can_afford_lane(QUERY_LANES[0]) is False
    # Verify >15 discovery users are counted in full worst-case marginal cost
    large_lane = QUERY_LANES[4]  # max_results = 45 -> 45 * 0.015 = 0.675
    assert BudgetLedger(max_budget_usd=0.67).can_afford_lane(large_lane) is False
    assert BudgetLedger(max_budget_usd=0.68).can_afford_lane(large_lane) is True


def test_pure_ascii_compiler_feed_persistence_and_loader(tmp_path: Path) -> None:
    emoji_text = (
        "BUF \u2014 OL injury update\U0001f525: "
        "Left tackle questionable with ankle; EPA/play drops."
    )
    assert to_pure_ascii(emoji_text) == (
        "BUF - OL injury update: Left tackle questionable with ankle; EPA/play drops."
    )
    # Confirm substring noise ('practice window') does not trigger WeatherWind
    from scripts.ops.x_api_sports_intel_harvester import _extract_mentions_and_teams

    _, practice_metrics, practice_fams, _ = _extract_mentions_and_teams(
        "Lions opened the practice window for RB Isiah Pacheco.", "NFL"
    )
    assert "WeatherWind" not in practice_metrics
    assert "weather_or_travel_rest" not in practice_fams

    nfl_raw = {
        "data": [
            {
                "id": "1001",
                "author_id": "u_new",
                "created_at": "2026-12-04T15:00:00Z",
                "text": (
                    "BUF OL pressure rate jumps when LT is questionable \u2014 "
                    "EPA/play drops 0.14."
                ),
                "public_metrics": {
                    "like_count": 42,
                    "retweet_count": 9,
                    "reply_count": 3,
                    "bookmark_count": 5,
                },
            }
        ],
        "includes": {
            "users": [
                {
                    "id": "u_new",
                    "username": "new_nfl_chartist",
                    "name": "New NFL Chartist",
                    "description": "NFL trench & NGS tracking \u2026",
                    "public_metrics": {"followers_count": 12400},
                }
            ]
        },
    }
    nba_raw = {
        "data": [
            {
                "id": "2002",
                "author_id": "u_nba",
                "created_at": "2026-12-04T15:30:00Z",
                "text": (
                    "BOS on a back-to-back vs MIL; "
                    "drop coverage vs high rim frequency + minutes limit."
                ),
                "public_metrics": {
                    "like_count": 60,
                    "retweet_count": 12,
                    "reply_count": 4,
                    "bookmark_count": 8,
                },
            }
        ],
        "includes": {
            "users": [
                {
                    "id": "u_nba",
                    "username": "bball_index",
                    "name": "BBall Index",
                    "description": "NBA tracking",
                    "public_metrics": {"followers_count": 90000},
                }
            ]
        },
    }

    ledger = BudgetLedger(max_budget_usd=2.75)
    ledger.record_response(["1001"], ["u_new"])
    ledger.record_response(["2002"], ["u_nba"])

    pack = compile_harvest_payload(
        lane_responses=[(QUERY_LANES[1], nfl_raw), (QUERY_LANES[4], nba_raw)],
        budget_ledger=ledger,
        usage_before={"data": {"project_usage": "0", "project_cap": "3000000"}},
        usage_after={"data": {"project_usage": "2", "project_cap": "3000000"}},
        stopped_reason="all_lanes_completed",
        generated_at="2026-12-04T18:00:00Z",
    )
    assert pack["counts"]["total_unique_posts"] == 2
    assert pack["counts"]["newly_discovered_analysts"] == 1

    json_path = tmp_path / "intel.json"
    feed_path = tmp_path / "intel.jsonl"
    write_ascii_outputs(pack, json_out=json_path, feed_out=feed_path)

    raw_json = json_path.read_bytes()
    raw_feed = feed_path.read_bytes()
    assert b"\r" not in raw_json
    assert b"\r" not in raw_feed
    raw_json.decode("ascii")
    lines = [json.loads(line) for line in raw_feed.decode("ascii").splitlines() if line.strip()]
    assert len(lines) == 2

    loaded = load_x_api_situational_pack(
        json_path,
        sport="NFL",
        max_age_hours=6.0,
        now_utc=datetime(2026, 12, 4, 20, 0, tzinfo=UTC),
    )
    assert len(loaded["signals"]) == 1
    buf_flags = summarize_team_situational_flags(loaded, "BUF")
    assert buf_flags["signal_count"] == 1
    assert "ol_trench_or_pressure" in buf_flags["signal_families"]

    with pytest.raises(ValueError, match="stale"):
        load_x_api_situational_pack(
            json_path,
            max_age_hours=1.0,
            now_utc=datetime(2026, 12, 5, 0, 0, tzinfo=UTC),
        )


def test_classification_quarantine_staleness_and_reader_validation(tmp_path: Path) -> None:
    from scripts.ops.x_api_sports_intel_harvester import (
        _extract_mentions_and_teams,
        _wire_targets_for_post,
    )

    # Word-boundary CROSS_SPORT check: "crimson"/"sprint" must not match "rim"
    sport, metrics, families, teams = _extract_mentions_and_teams(
        "Crimson sprint workout completed cleanly.", "CROSS_SPORT"
    )
    assert sport == "CROSS_SPORT"
    assert metrics == []
    assert families == []
    assert teams == []
    assert _wire_targets_for_post("CROSS_SPORT", []) == [
        "intelligence/context/x_api_situational_feed.py"
    ]

    # Full league alias coverage (Rams -> LAR, Heat -> MIA, Nuggets -> DEN NBA)
    nfl_sport, _, _, nfl_teams = _extract_mentions_and_teams(
        "Rams LT limited at practice; pressure rate concern.", "NFL"
    )
    nba_sport, _, _, nba_teams = _extract_mentions_and_teams(
        "Heat on a back-to-back vs Nuggets; rim frequency spike.", "NBA"
    )
    assert nfl_sport == "NFL" and nfl_teams == ["LAR"]
    assert nba_sport == "NBA" and sorted(nba_teams) == ["DEN", "MIA"]

    # Stale, missing-timestamp, and unclassified posts are dropped/quarantined
    mixed_raw = {
        "data": [
            {
                "id": "valid_den_nfl",
                "author_id": "u1",
                "created_at": "2026-12-04T14:00:00Z",
                "text": "Broncos OL pressure rate climbs on third down.",
                "public_metrics": {"like_count": 10},
            },
            {
                "id": "valid_den_nba",
                "author_id": "u1",
                "created_at": "2026-12-04T14:30:00Z",
                "text": "Nuggets drop coverage vulnerable at the rim.",
                "public_metrics": {"like_count": 10},
            },
            {
                "id": "chatter_only",
                "author_id": "u1",
                "created_at": "2026-12-04T15:00:00Z",
                "text": "Great vibes on Sunday afternoon football!",
                "public_metrics": {"like_count": 5},
            },
            {
                "id": "missing_ts",
                "author_id": "u1",
                "text": "Broncos EPA/play efficiency update.",
                "public_metrics": {"like_count": 5},
            },
            {
                "id": "stale_ts",
                "author_id": "u1",
                "created_at": "2026-11-01T00:00:00Z",
                "text": "Broncos EPA/play from last month.",
                "public_metrics": {"like_count": 5},
            },
        ],
        "includes": {
            "users": [
                {
                    "id": "u1",
                    "username": "test_analyst",
                    "name": "Test Analyst",
                    "public_metrics": {"followers_count": 100},
                }
            ]
        },
    }
    ledger = BudgetLedger(max_budget_usd=2.75)
    ledger.record_response(
        ["valid_den_nfl", "valid_den_nba", "chatter_only", "missing_ts", "stale_ts"],
        ["u1"],
    )
    pack = compile_harvest_payload(
        lane_responses=[(QUERY_LANES[7], mixed_raw)],
        budget_ledger=ledger,
        usage_before={"data": {"project_usage": "0", "project_cap": "3000000"}},
        usage_after={"data": {"project_usage": "5", "project_cap": "3000000"}},
        stopped_reason="all_lanes_completed",
        generated_at="2026-12-04T18:00:00Z",
        lane_errors=["http_500_on_dummy"],
    )
    assert pack["counts"]["total_unique_posts"] == 2
    assert pack["counts"]["dropped_stale_or_invalid_posts"] == 2
    assert pack["counts"]["quarantined_unclassified_posts"] == 1
    assert pack["budget_receipt"]["lane_errors"] == ["http_500_on_dummy"]

    out_json = tmp_path / "pack.json"
    out_feed = tmp_path / "pack.jsonl"
    write_ascii_outputs(pack, json_out=out_json, feed_out=out_feed)

    loaded_all = load_x_api_situational_pack(
        out_json,
        max_age_hours=24.0,
        now_utc=datetime(2026, 12, 4, 20, 0, tzinfo=UTC),
    )
    loaded_nfl = load_x_api_situational_pack(
        out_json,
        sport="NFL",
        max_age_hours=24.0,
        now_utc=datetime(2026, 12, 4, 20, 0, tzinfo=UTC),
    )
    assert loaded_nfl["counts"]["total_unique_posts"] == 1
    assert loaded_nfl["counts"]["nfl_posts"] == 1
    assert loaded_nfl["counts"]["nba_posts"] == 0

    dup_json = tmp_path / "dup.json"
    dup_payload = {**pack, "signals": [pack["signals"][0], pack["signals"][0]]}
    dup_json.write_text(json.dumps(dup_payload), encoding="ascii")
    with pytest.raises(ValueError, match="Duplicate signal post_id"):
        load_x_api_situational_pack(dup_json, max_age_hours=None)
    den_nfl = summarize_team_situational_flags(loaded_all, "DEN", sport="NFL")
    den_nba = summarize_team_situational_flags(loaded_all, "DEN", sport="NBA")
    assert den_nfl["signal_count"] == 1 and "PressureRate" in den_nfl["metrics_mentioned"]
    assert den_nba["signal_count"] == 1 and "DropCoverage" in den_nba["metrics_mentioned"]

    with pytest.raises(ValueError, match="Invalid sport filter"):
        load_x_api_situational_pack(out_json, sport="MLB", max_age_hours=None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="timezone-aware"):
        load_x_api_situational_pack(out_json, now_utc=datetime(2026, 12, 4, 20, 0))
    with pytest.raises(ValueError, match="future"):
        load_x_api_situational_pack(
            out_json, now_utc=datetime(2026, 12, 4, 17, 0, tzinfo=UTC)
        )
    with pytest.raises(ValueError, match="Invalid sport filter"):
        summarize_team_situational_flags(loaded_all, "DEN", sport="NHL")  # type: ignore[arg-type]
