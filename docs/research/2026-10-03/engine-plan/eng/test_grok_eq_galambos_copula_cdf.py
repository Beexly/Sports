"""Fail-closed tests for galambos_copula_cdf. Returns None on invalid input."""
import math
import pytest
from grok_eq_galambos_copula_cdf import galambos_copula_cdf

def test_independence_limit():
    # alpha -> 0+ approaches uv, but for small alpha
    res = galambos_copula_cdf(0.5, 0.5, 0.01)
    assert res is not None
    assert abs(res - 0.25) < 0.05  # approximate

def test_valid_positive():
    res = galambos_copula_cdf(0.3, 0.7, 1.5)
    assert res is not None
    assert 0 < res < 1

def test_none_on_invalid_u():
    assert galambos_copula_cdf(0, 0.5, 1.0) is None
    assert galambos_copula_cdf(1, 0.5, 1.0) is None
    assert galambos_copula_cdf(-0.1, 0.5, 1.0) is None

def test_none_on_invalid_alpha():
    assert galambos_copula_cdf(0.5, 0.5, 0) is None
    assert galambos_copula_cdf(0.5, 0.5, -1) is None

def test_none_on_non_numeric():
    assert galambos_copula_cdf(None, 0.5, 1.0) is None
    assert galambos_copula_cdf(0.5, "a", 1.0) is None
