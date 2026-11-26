"""Fail-closed tests for track_rolling_residual. Returns None on invalid input."""
import math
from grok_eq_track_rolling_residual import track_rolling_residual


def test_known_residual():
    res = track_rolling_residual(5.0, 3.0)
    assert res is not None
    assert res == 2.0


def test_none_on_missing():
    assert track_rolling_residual(None, 1.0) is None
    assert track_rolling_residual(1.0, None) is None


def test_none_on_nan():
    assert track_rolling_residual(float("nan"), 1.0) is None
    assert track_rolling_residual(1.0, float("nan")) is None


def test_none_on_inf():
    assert track_rolling_residual(float("inf"), 1.0) is None


def test_zero_residual():
    assert track_rolling_residual(4.0, 4.0) == 0.0


def test_negative_residual():
    assert track_rolling_residual(1.0, 3.0) == -2.0
