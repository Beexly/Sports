import pytest
from grok_eq_gaussian_copula_cdf import gaussian_copula_cdf

def test_independent_basic():
    # rho=0, u=[0.5, 0.5] -> 0.25
    assert gaussian_copula_cdf([0.5, 0.5], 0.0) == pytest.approx(0.25)

def test_independent_other():
    assert gaussian_copula_cdf([0.2, 0.8], 0) == pytest.approx(0.16)

def test_fail_bad_u():
    assert gaussian_copula_cdf([1.5, 0.5]) is None

def test_fail_len():
    assert gaussian_copula_cdf([0.5]) is None

def test_fail_rho():
    assert gaussian_copula_cdf([0.5, 0.5], 1.5) is None

def test_fail_nonzero_rho():
    # full Phi not pure-py; fail-closed
    assert gaussian_copula_cdf([0.5, 0.5], 0.5) is None

def test_fail_none():
    assert gaussian_copula_cdf(None) is None
