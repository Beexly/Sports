"""Fail-closed tests for score_driven_elo_update."""
from __future__ import annotations

from grok_eq_score_driven_elo_update import score_driven_elo_update


def test_none_on_missing():
    assert score_driven_elo_update(None, 1, 1200) is None
    assert score_driven_elo_update(1200, None, 1200) is None
    assert score_driven_elo_update(1200, 1, None) is None
    assert score_driven_elo_update(1200, 1, 1200, None) is None


def test_none_on_nonfinite():
    assert score_driven_elo_update(float("nan"), 1, 1200) is None
    assert score_driven_elo_update(1200, float("inf"), 1200) is None
    assert score_driven_elo_update(1200, 1, float("-inf")) is None


def test_none_on_bad_k_or_y():
    assert score_driven_elo_update(1200, 1, 1200, 0) is None
    assert score_driven_elo_update(1200, 1, 1200, -1) is None
    assert score_driven_elo_update(1200, 2, 1200) is None
    assert score_driven_elo_update(1200, 0.5, 1200) is None


def test_equal_ratings_win():
    # expected = 0.5; delta = 16 * (1 - 0.5) = 8
    out = score_driven_elo_update(1200, 1, 1200, 16)
    assert out is not None and abs(out - 1208.0) < 1e-6


def test_equal_ratings_loss():
    out = score_driven_elo_update(1200, 0, 1200, 16)
    assert out is not None and abs(out - 1192.0) < 1e-6
