"""Tests for audit-only kicker derivative projections."""
from __future__ import annotations

import pytest

from intelligence.kernels.kicker_derivative_projection import oos_gate, project_kicker_derivatives

OOS = {
    "n_fg_attempts": 436,
    "brier_distance_baseline": 0.120132,
    "brier_stream_15r_physics": 0.119948,
    "log_loss_distance_baseline": 0.383614,
    "log_loss_stream_15r_physics": 0.383116,
}
MATCH = {
    "available": True, "away_team": "SEA", "home_team": "SF",
    "air_density_ratio": 0.98205,
    "stream_15r_away_kicker_edge": -0.001265,
    "stream_15r_home_kicker_edge": -0.003581,
}


def test_real_oos_gate_passes():
    ok, reason = oos_gate(OOS)
    assert ok is True and reason == "OOS_GATE_PASS"


def test_no_lift_gate_fails():
    bad = {**OOS, "brier_stream_15r_physics": 0.13}
    ok, reason = oos_gate(bad)
    assert ok is False and reason == "NO_OOS_LIFT"


def test_small_sample_gate_fails():
    ok, reason = oos_gate({**OOS, "n_fg_attempts": 12})
    assert ok is False and reason == "INSUFFICIENT_OOS_FG"


def test_real_sea_sf_no_derivative():
    r = project_kicker_derivatives(MATCH, OOS)
    assert r["eligible"] is False
    assert r["derivatives"] == {}
    assert "NO_EDGE" in r["reasons"][0]
    assert r["market_weight"] == 0.0


def test_large_edge_surfaces_derivative():
    m = {**MATCH, "stream_15r_away_kicker_edge": 0.025}
    r = project_kicker_derivatives(m, OOS)
    assert r["eligible"] is True
    assert r["derivatives"]["SEA"]["direction"] == "positive"


def test_unavailable_model_fails_closed():
    r = project_kicker_derivatives({**MATCH, "available": False}, OOS)
    assert r["eligible"] is False and r["gate"] == "MODEL_UNAVAILABLE"
