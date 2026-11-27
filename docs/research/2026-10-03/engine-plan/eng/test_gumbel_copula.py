"""Fail-closed test for gumbel_copula. Bad inputs return None."""
from gumbel_copula import gumbel_copula

def test_independence():
    assert gumbel_copula(0.5, 0.5, 1.0) == 0.25

def test_valid():
    result = gumbel_copula(0.5, 0.5, 2.0)
    assert result is not None
    assert 0.0 < result < 1.0

def test_fail_closed_none():
    assert gumbel_copula(None, 0.5, 2.0) is None
    assert gumbel_copula(0.5, None, 2.0) is None
    assert gumbel_copula(0.5, 0.5, None) is None

def test_fail_closed_range():
    assert gumbel_copula(0.0, 0.5, 2.0) is None
    assert gumbel_copula(1.1, 0.5, 2.0) is None
    assert gumbel_copula(0.5, 0.5, 0.5) is None
    assert gumbel_copula(-1.0, 0.5, 2.0) is None

def test_fail_closed_nonfinite():
    assert gumbel_copula(float("nan"), 0.5, 2.0) is None
    assert gumbel_copula(0.5, float("inf"), 2.0) is None
