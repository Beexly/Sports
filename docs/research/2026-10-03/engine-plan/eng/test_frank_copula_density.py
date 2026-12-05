"""Fail-closed test for frank_copula_density. Bad inputs return None."""
from frank_copula_density import frank_copula_density


def test_independence_limit():
    result = frank_copula_density(0.5, 0.5, 0.0)
    assert result is not None
    assert abs(result - 1.0) < 1e-6


def test_valid_positive():
    result = frank_copula_density(0.5, 0.5, 2.0)
    assert result is not None
    assert result > 1.0  # positive dependence raises center density


def test_fail_closed_none():
    assert frank_copula_density(None, 0.5, 1.0) is None
    assert frank_copula_density(0.5, None, 1.0) is None
    assert frank_copula_density(0.5, 0.5, None) is None


def test_fail_closed_range():
    assert frank_copula_density(0.0, 0.5, 1.0) is None
    assert frank_copula_density(1.0, 0.5, 1.0) is None
    assert frank_copula_density(0.5, 0.5, float("nan")) is None
    assert frank_copula_density(-0.1, 0.5, 1.0) is None
    assert frank_copula_density(0.5, 1.1, 1.0) is None


def test_fail_closed_nonfinite():
    assert frank_copula_density(float("nan"), 0.5, 1.0) is None
    assert frank_copula_density(0.5, float("inf"), 1.0) is None
    assert frank_copula_density(0.5, 0.5, float("inf")) is None
