"""Fail-closed tests for prescribed_max_gap. Returns None on invalid input."""
import math
from grok_eq_prescribed_max_gap import prescribed_max_gap


def test_valid_positive_residual():
    # G increases by 0.3, two F by 0.2 each -> residual 0.1
    res = prescribed_max_gap(0.5, 0.2, [0.4, 0.3], [0.2, 0.1])
    assert res is not None
    assert abs(res - 0.1) < 1e-9
    assert math.isfinite(res)


def test_none_on_missing():
    assert prescribed_max_gap(None, 0.2, [0.4], [0.2]) is None
    assert prescribed_max_gap(0.5, None, [0.4], [0.2]) is None
    assert prescribed_max_gap(0.5, 0.2, None, [0.2]) is None
    assert prescribed_max_gap(0.5, 0.2, [0.4], None) is None


def test_none_on_length_mismatch():
    assert prescribed_max_gap(0.5, 0.2, [0.4, 0.3], [0.2]) is None


def test_none_on_non_finite():
    assert prescribed_max_gap(float("inf"), 0.2, [0.4], [0.2]) is None
    assert prescribed_max_gap(0.5, 0.2, [float("nan")], [0.2]) is None


def test_none_on_decreasing_g():
    assert prescribed_max_gap(0.2, 0.5, [0.4], [0.2]) is None
