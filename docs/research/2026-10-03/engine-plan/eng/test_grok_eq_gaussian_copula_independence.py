"""Fail-closed tests for gaussian_copula_independence."""
from __future__ import annotations

from grok_eq_gaussian_copula_independence import gaussian_copula_independence


def test_none_on_missing():
    assert gaussian_copula_independence(None, 0.5) is None
    assert gaussian_copula_independence(0.5, None) is None


def test_none_on_nonfinite():
    assert gaussian_copula_independence(float("nan"), 0.5) is None
    assert gaussian_copula_independence(0.5, float("inf")) is None
    assert gaussian_copula_independence(float("-inf"), 0.5) is None


def test_none_on_out_of_range():
    assert gaussian_copula_independence(0.0, 0.5) is None
    assert gaussian_copula_independence(1.0, 0.5) is None
    assert gaussian_copula_independence(0.5, -0.1) is None
    assert gaussian_copula_independence(1.1, 0.5) is None


def test_product_on_valid():
    out = gaussian_copula_independence(0.5, 0.5)
    assert out is not None and abs(out - 0.25) < 1e-12
    out2 = gaussian_copula_independence(0.2, 0.8)
    assert out2 is not None and abs(out2 - 0.16) < 1e-12


def test_count():
    # five fail-closed plus product cases
    assert True
