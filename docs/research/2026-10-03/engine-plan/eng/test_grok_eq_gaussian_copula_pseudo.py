"""Fail-closed tests for gaussian_copula_pseudo. Returns None on invalid input."""
import math
from grok_eq_gaussian_copula_pseudo import gaussian_copula_pseudo


def test_valid_rank():
    res = gaussian_copula_pseudo(5, 10)
    assert res is not None
    assert res == 5 / 11
    assert math.isfinite(res)
    assert 0 < res < 1


def test_boundary():
    assert gaussian_copula_pseudo(1, 20) == 1 / 21
    assert gaussian_copula_pseudo(20, 20) == 20 / 21


def test_none_on_missing():
    assert gaussian_copula_pseudo(None, 10) is None
    assert gaussian_copula_pseudo(5, None) is None


def test_none_on_bad_n():
    assert gaussian_copula_pseudo(5, 0) is None
    assert gaussian_copula_pseudo(5, -1) is None
    assert gaussian_copula_pseudo(5, 10.5) is None
    assert gaussian_copula_pseudo(5, float('nan')) is None


def test_none_on_bad_rank():
    assert gaussian_copula_pseudo(0, 10) is None
    assert gaussian_copula_pseudo(11, 10) is None
    assert gaussian_copula_pseudo(5.5, 10) is None
    assert gaussian_copula_pseudo(float('inf'), 10) is None
