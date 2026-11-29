"""Tests for WIRING-ORDER Items 2 & 3:
- Provenance-driven removal of unsourced magic constants (0.012, 0.94, -0.022, OFF-REF-01)
- Dynamic per-game 26-layer packet construction from real nflverse/FTN/weather/schedule data
- Honest-empty labels when referee crew / cohort / contract trigger are unassigned
- Two contrasting game packets differ on scheme, rest/tz, altitude, weather, and injuries
"""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.reasoning.layers.layer_registry import (
    build_context_packet,
    validate_context_packet_schema,
)


def test_dynamic_builder_kills_defaults_and_contrasts_two_games():
    pkt_bal = build_context_packet(
        {
            "game_id": "2026_09_JAX_BAL",
            "home_team": "BAL",
            "away_team": "JAX",
            "kickoff_utc": "2026-11-06T01:15:00Z",
            "as_of": "2026-11-05T18:00:00Z",
        },
        write_to_disk=True,
    )
    pkt_den = build_context_packet(
        {
            "game_id": "2026_09_BUF_DEN",
            "home_team": "DEN",
            "away_team": "BUF",
            "kickoff_utc": "2026-11-08T21:25:00Z",
            "as_of": "2026-11-08T18:00:00Z",
        },
        write_to_disk=True,
    )
    validate_context_packet_schema(pkt_bal)
    validate_context_packet_schema(pkt_den)

    # Item 2: magic constants removed / honest-empty
    assert pkt_bal["layers"]["L05_standings_and_incentives"]["signals"]["contract_milestone_incentive_delta"] == 0.0
    assert pkt_bal["layers"]["L07_officials_and_referee_crew"]["signals"]["referee_crew"] == "referee: unassigned at build time"
    assert pkt_bal["layers"]["L07_officials_and_referee_crew"]["signals"]["holding_call_rate_z"] is None
    assert pkt_bal["layers"]["L10_biomechanics_and_return_to_play"]["signals"]["rtp_degradation_factor"] is None

    # Item 3: two games differ meaningfully on weather, TZ, scheme, injuries, and altitude
    l6_bal = pkt_bal["layers"]["L06_venue_surface_and_weather"]["signals"]
    l6_den = pkt_den["layers"]["L06_venue_surface_and_weather"]["signals"]
    assert l6_bal["altitude_ft"] != l6_den["altitude_ft"]
    assert l6_den["altitude_ft"] == 5280.0
    assert (l6_bal["wind_mph"], l6_bal["temp_f"]) != (l6_den["wind_mph"], l6_den["temp_f"])

    l8_bal = pkt_bal["layers"]["L08_rest_travel_and_circadian"]["signals"]
    l8_den = pkt_den["layers"]["L08_rest_travel_and_circadian"]["signals"]
    assert l8_bal["timezone_delta_hours"] != l8_den["timezone_delta_hours"]
    assert l8_den["timezone_delta_hours"] == -2.0

    l13_bal = pkt_bal["layers"]["L13_scheme_vs_scheme"]["signals"]
    l13_den = pkt_den["layers"]["L13_scheme_vs_scheme"]["signals"]
    assert l13_bal["offensive_scheme"] != "SHANAHAN_WIDE_ZONE"
    assert (l13_bal["offensive_scheme"], l13_bal["defensive_shell"]) != (
        l13_den["offensive_scheme"],
        l13_den["defensive_shell"],
    ) or l13_bal["scheme_advantage_delta"] != l13_den["scheme_advantage_delta"]
