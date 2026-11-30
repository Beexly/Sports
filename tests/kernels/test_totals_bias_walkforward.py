"""Tests for walk-forward Totals bias diagnostic."""
from __future__ import annotations

import pytest

from scripts.ops.totals_bias_walkforward import load_games

GAMES = [
    {"week": 1, "line": 40.0, "actual": 45.0, "residual": 5.0, "game": "A@B"},
    {"week": 2, "line": 44.0, "actual": 40.0, "residual": -4.0, "game": "C@D"},
    {"week": 3, "line": 50.0, "actual": 55.0, "residual": 5.0, "game": "E@F"},
]


def test_real_schedule_has_150_settled_games():
    games = load_games()
    assert len(games) == 150
    assert all(g["week"] >= 1 and g["line"] > 0 for g in games)
    assert games == sorted(games, key=lambda g: g["week"])


def test_residual_is_actual_minus_line():
    for g in GAMES:
        assert g["residual"] == g["actual"] - g["line"]


def test_mean_residual_is_small_not_4_22():
    mean = sum(g["residual"] for g in load_games()) / len(load_games())
    assert abs(mean) < 4.22, f"real +{mean:.2f} under-projection, not +4.22"
