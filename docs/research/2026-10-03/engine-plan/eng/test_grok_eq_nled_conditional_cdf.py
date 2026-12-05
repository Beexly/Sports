"""Fail-closed tests for nled_conditional_cdf from Freitas et al. 2612.02727."""
from __future__ import annotations

import math

from grok_eq_nled_conditional_cdf import nled_conditional_cdf


def logistic_cdf(z: float) -> float:
    """Simple residual CDF for testing: logistic."""
    return 1.0 / (1.0 + math.exp(-z))


def test_shift_matches_definition():
    y, m = 1.5, 0.5
    expected = logistic_cdf(y - m)
    got = nled_conditional_cdf(logistic_cdf, y, m)
    assert got is not None
    assert math.isclose(got, expected, rel_tol=1e-9)


def test_none_on_none_inputs():
    assert nled_conditional_cdf(None, 1.0, 0.0) is None
    assert nled_conditional_cdf(logistic_cdf, None, 0.0) is None
    assert nled_conditional_cdf(logistic_cdf, 1.0, None) is None


def test_none_on_nonfinite():
    assert nled_conditional_cdf(logistic_cdf, float("nan"), 0.0) is None
    assert nled_conditional_cdf(logistic_cdf, 1.0, float("inf")) is None
    assert nled_conditional_cdf(logistic_cdf, float("-inf"), 0.0) is None


def test_none_on_bad_cdf_return():
    def bad_cdf(z: float) -> float:
        return 2.0
    assert nled_conditional_cdf(bad_cdf, 1.0, 0.0) is None

    def nan_cdf(z: float) -> float:
        return float("nan")
    assert nled_conditional_cdf(nan_cdf, 1.0, 0.0) is None


def test_finite_valid_in_range():
    got = nled_conditional_cdf(logistic_cdf, 0.0, 0.0)
    assert got is not None
    assert 0.0 <= got <= 1.0


if __name__ == "__main__":
    test_shift_matches_definition()
    test_none_on_none_inputs()
    test_none_on_nonfinite()
    test_none_on_bad_cdf_return()
    test_finite_valid_in_range()
    print("5 tests passed")
