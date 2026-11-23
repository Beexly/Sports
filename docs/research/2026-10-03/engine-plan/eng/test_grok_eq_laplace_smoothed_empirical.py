"""Fail-closed tests for laplace_smoothed_empirical. Returns None on invalid input."""
import math
import pytest
from grok_eq_laplace_smoothed_empirical import laplace_smoothed_empirical


def test_known_value():
    res = laplace_smoothed_empirical(1, 1)
    assert res is not None
    assert res == pytest.approx(2.0 / 3.0)


def test_zero_successes():
    res = laplace_smoothed_empirical(0, 10)
    assert res is not None
    assert res == pytest.approx(1.0 / 12.0)


def test_all_successes():
    res = laplace_smoothed_empirical(5, 5)
    assert res is not None
    assert res == pytest.approx(6.0 / 7.0)


def test_none_on_missing():
    assert laplace_smoothed_empirical(None, 10) is None
    assert laplace_smoothed_empirical(1, None) is None


def test_none_on_negative():
    assert laplace_smoothed_empirical(-1, 10) is None
    assert laplace_smoothed_empirical(1, -1) is None


def test_none_on_k_greater_than_n():
    assert laplace_smoothed_empirical(11, 10) is None


def test_none_on_nonfinite():
    assert laplace_smoothed_empirical(float("inf"), 10) is None
    assert laplace_smoothed_empirical(1, float("nan")) is None
