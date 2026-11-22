"""Fail-closed tests for upper_copula_capacity from Côté & Wang arXiv:2611.25237.

Returns None on invalid or non-2D-convex input.
"""
import pytest
from grok_eq_upper_copula_capacity import upper_copula_capacity


def test_min_of_projections():
    res = upper_copula_capacity(0.4, 0.7, True)
    assert res is not None
    assert res == pytest.approx(0.4)


def test_equal_projections():
    res = upper_copula_capacity(0.5, 0.5, True)
    assert res is not None
    assert res == pytest.approx(0.5)


def test_none_on_missing():
    assert upper_copula_capacity(None, 0.5, True) is None
    assert upper_copula_capacity(0.5, None, True) is None


def test_none_on_invalid_length():
    assert upper_copula_capacity(-0.1, 0.5, True) is None
    assert upper_copula_capacity(1.1, 0.5, True) is None


def test_none_on_non_convex():
    assert upper_copula_capacity(0.4, 0.7, False) is None
    assert upper_copula_capacity(0.4, 0.7, None) is None
