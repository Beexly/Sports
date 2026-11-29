"""Tests for WIRING-ORDER Item 5: absent signals computed, grounded, honestly labeled,
and visible in shipped context packets and slate/game board artifacts.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTELLIGENCE = ROOT / "intelligence"
for p in (str(INTELLIGENCE), str(INTELLIGENCE / "qb-behavior" / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from intelligence.reasoning.absent_signals import compute_all_absent_signals
from intelligence.reasoning.layers.layer_registry import build_context_packet
from reasoning_engine.run_game import reason_game


def test_absent_signals_module_computes_all_six_families():
    b = compute_all_absent_signals("DEN", "BUF", season=2026, week=7)
    st_h = b["special_teams_home"]
    assert st_h["status"] == "measured_pbp_2026"
    assert st_h["st_epa_per_play"] is not None
    assert st_h["drive_start_ep"] is not None
    assert st_h["fair_catch_ep_delta_severini_backbone"] is not None

    tr = b["travel_distance"]
    assert tr["travel_miles"] > 1000.0
    assert tr["timezone_delta_hours"] == -2.0

    rlm = b["rivalry_lookahead_momentum"]
    assert isinstance(rlm["is_divisional_rivalry"], bool)
    assert rlm["home_margin_gamma_form"] is not None

    ag = b["aging_home"]
    assert 20.0 <= ag["qb_mean_age"] <= 40.0
    assert 20.0 <= ag["rb_mean_age"] <= 35.0

    hon = b["crowd_and_biometric_honesty"]
    assert "honest-empty" in hon["sleep_recovery"]
    assert "honest-empty" in hon["nutrition_fueling"]


def test_absent_signals_wired_into_packet_and_board():
    pkt = build_context_packet(
        {
            "game_id": "2026_09_BUF_DEN",
            "home_team": "DEN",
            "away_team": "BUF",
            "kickoff_utc": "2026-11-08T21:25:00Z",
            "as_of": "2026-11-08T18:00:00Z",
        },
        write_to_disk=False,
    )
    assert "special_teams_trio_home" in pkt["layers"]["L24_special_teams_and_field_position"]["signals"]
    assert "aging_home" in pkt["layers"]["L10_biomechanics_and_return_to_play"]["signals"]
    assert "home_margin_gamma_form" in pkt["layers"]["L19_pace_and_game_state_clock"]["signals"]

    doc = reason_game(home="DEN", away="BUF", week=7, season=2026)
    ab = doc["ranked_board"]["absent_signals"]
    assert ab["travel_distance"]["travel_miles"] > 1000.0
    assert ab["special_teams_home"]["st_epa_per_play"] is not None
