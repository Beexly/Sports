"""Tests for Rule 103 (DEN@PIT weather-total coherence), Rule 104 (intraday splits), and Neon 6-table counts."""
from __future__ import annotations

import pytest

from intelligence.engine.unified_stack_orchestrator import evaluate_permanent_lessons_firewall
from intelligence.markets.nb2_prop_pricing_and_steam_detector import (
    ACTION_NETWORK_42D_GAP_DISTRIBUTION,
    evaluate_action_network_split_signal,
)
from intelligence.storage.neon_intel_schema_contract import (
    HERMES_LIVE_NEON_INTEL_TABLES,
    PINNACLE_GUEST_BENCHMARK,
)


def test_rule_103_weather_rush_script_blocks_total_over() -> None:
    blocked = evaluate_permanent_lessons_firewall(
        market="TOTAL",
        lean="OVER",
        american_odds=-110.0,
        environment="outdoor",
        closing_total=37.0,
        wind_mph=17.5,
        precipitation_active=True,
        home_rush_script_lean=True,
    )
    assert blocked["blocked"] is True
    assert "RULE_103_WEATHER_RUSH_SCRIPT_OVER_CONTRADICTION" in blocked["vetoes"]

    under_ok = evaluate_permanent_lessons_firewall(
        market="TOTAL",
        lean="UNDER",
        american_odds=-110.0,
        environment="outdoor",
        closing_total=37.0,
        wind_mph=17.5,
        precipitation_active=True,
        home_rush_script_lean=True,
    )
    assert "RULE_103_WEATHER_RUSH_SCRIPT_OVER_CONTRADICTION" not in under_ok["vetoes"]

    dome_ok = evaluate_permanent_lessons_firewall(
        market="TOTAL",
        lean="OVER",
        american_odds=-110.0,
        environment="indoor_dome",
        closing_total=45.0,
        wind_mph=0.0,
        precipitation_active=False,
        home_rush_script_lean=True,
    )
    assert "RULE_103_WEATHER_RUSH_SCRIPT_OVER_CONTRADICTION" not in dome_ok["vetoes"]


def test_action_network_requires_intraday_snapshots() -> None:
    static_42d = evaluate_action_network_split_signal(
        ticket_pct=28.0,
        money_pct=58.0,
        line_move_pts_toward_side=1.0,
        sample_days_verified=42,
        intraday_snapshots_per_event=1,
    )
    assert static_42d["gate_weight_active"] is False
    assert static_42d["epistemic_status"] == "RD_NEEDS_INTRADAY_MULTI_TS"

    intraday_ok = evaluate_action_network_split_signal(
        ticket_pct=28.0,
        money_pct=58.0,
        line_move_pts_toward_side=1.0,
        sample_days_verified=42,
        intraday_snapshots_per_event=3,
    )
    assert intraday_ok["gate_weight_active"] is True
    assert intraday_ok["epistemic_status"] == "OOS_21D_VERIFIED"
    assert ACTION_NETWORK_42D_GAP_DISTRIBUTION["dates"] == 42
    assert ACTION_NETWORK_42D_GAP_DISTRIBUTION["sides"] == 7370


def test_neon_six_table_counts_and_pinnacle_spread_hold() -> None:
    assert HERMES_LIVE_NEON_INTEL_TABLES["intel.ladder"]["live_rows"] == 286010
    assert HERMES_LIVE_NEON_INTEL_TABLES["intel.underdog_props"]["live_rows"] == 11935
    assert HERMES_LIVE_NEON_INTEL_TABLES["intel.steam"]["live_rows"] == 83
    assert HERMES_LIVE_NEON_INTEL_TABLES["intel.splits"]["live_rows"] == 111954
    assert HERMES_LIVE_NEON_INTEL_TABLES["intel.rule"]["live_rows"] == 154
    assert HERMES_LIVE_NEON_INTEL_TABLES["intel.tape"]["local_sqlite_rows"] == 2292600
    assert PINNACLE_GUEST_BENCHMARK["spread_hold_pct"] == pytest.approx(4.7)
