"""Fail-closed tests for gaussian_copula_boxscore from Watts arXiv:2611.10152 eq (2).

Returns None on invalid or non-closed-form input.
"""
import math
import pytest
from grok_eq_gaussian_copula_boxscore import gaussian_copula_boxscore


def test_independence():
    res = gaussian_copula_boxscore(0.4, 0.6, 0.0)
    assert res is not None
    assert res == pytest.approx(0.24)


def test_frechet_upper():
    res = gaussian_copula_boxscore(0.4, 0.6, 1.0)
    assert res is not None
    assert res == pytest.approx(0.4)


def test_frechet_lower():
    res = gaussian_copula_boxscore(0.4, 0.6, -1.0)
    assert res is not None
    assert res == pytest.approx(0.0)


def test_midpoint_formula():
    res = gaussian_copula_boxscore(0.5, 0.5, 0.0)
    assert res is not None
    assert res == pytest.approx(0.25)


def test_none_on_missing():
    assert gaussian_copula_boxscore(None, 0.5, 0.0) is None
    assert gaussian_copula_boxscore(0.5, None, 0.0) is None
    assert gaussian_copula_boxscore(0.5, 0.5, None) is None


def test_none_on_invalid_margin():
    assert gaussian_copula_boxscore(-0.1, 0.5, 0.0) is None
    assert gaussian_copula_boxscore(1.1, 0.5, 0.0) is None


def test_none_on_invalid_rho():
    assert gaussian_copula_boxscore(0.5, 0.5, 1.1) is None
    assert gaussian_copula_boxscore(0.5, 0.5, -1.1) is None


def test_none_on_general_case():
    # non-special values require non-elementary CDF
    assert gaussian_copula_boxscore(0.3, 0.7, 0.5) is None
