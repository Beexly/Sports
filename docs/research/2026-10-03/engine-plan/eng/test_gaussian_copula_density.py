"""Fail-closed test for gaussian_copula_density. Bad inputs return None."""
from gaussian_copula_density import gaussian_copula_density

def test_independence():
    # density of independence copula is 1
    assert abs(gaussian_copula_density(0.5, 0.5, 0.0) - 1.0) < 1e-6

def test_valid_positive():
    result = gaussian_copula_density(0.5, 0.5, 0.5)
    assert result is not None
    assert result > 1.0  # positive dependence raises density at center

def test_fail_closed_none():
    assert gaussian_copula_density(None, 0.5, 0.3) is None
    assert gaussian_copula_density(0.5, None, 0.3) is None
    assert gaussian_copula_density(0.5, 0.5, None) is None

def test_fail_closed_range():
    assert gaussian_copula_density(0.0, 0.5, 0.3) is None
    assert gaussian_copula_density(1.0, 0.5, 0.3) is None
    assert gaussian_copula_density(0.5, 0.5, 1.0) is None
    assert gaussian_copula_density(0.5, 0.5, -1.0) is None
    assert gaussian_copula_density(-0.1, 0.5, 0.3) is None

def test_fail_closed_nonfinite():
    assert gaussian_copula_density(float("nan"), 0.5, 0.3) is None
    assert gaussian_copula_density(0.5, float("inf"), 0.3) is None
    assert gaussian_copula_density(0.5, 0.5, float("nan")) is None
