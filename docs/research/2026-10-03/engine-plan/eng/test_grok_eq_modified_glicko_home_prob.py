"""Fail-closed tests for modified_glicko_home_prob.

Does not score, mint, or write mind.jsonl.
"""
import math
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from grok_eq_modified_glicko_home_prob import modified_glicko_home_prob


def test_equal_neutral_zero_params():
    # equal ratings, neutral venue, zero alphas/betas -> 1/3 each roughly
    p = modified_glicko_home_prob(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    assert p is not None
    assert abs(p - 1.0/3.0) < 1e-10


def test_home_advantage_positive():
    # positive alpha0, home venue
    p = modified_glicko_home_prob(0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0)
    assert p is not None
    assert p > 1.0/3.0


def test_stronger_home_higher():
    p = modified_glicko_home_prob(1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    assert p is not None
    assert p > 0.5


def test_non_numeric():
    assert modified_glicko_home_prob("a", 0, 0, 0, 0, 0, 0) is None
    assert modified_glicko_home_prob(0, None, 0, 0, 0, 0, 0) is None


def test_non_finite():
    assert modified_glicko_home_prob(float("nan"), 0, 0, 0, 0, 0, 0) is None
    assert modified_glicko_home_prob(0, float("inf"), 0, 0, 0, 0, 0) is None


def test_extreme_finite():
    p = modified_glicko_home_prob(10.0, -10.0, 1.0, 0.5, 0.1, -1.0, 0.0)
    assert p is not None
    assert 0.0 < p < 1.0


if __name__ == "__main__":
    test_equal_neutral_zero_params()
    test_home_advantage_positive()
    test_stronger_home_higher()
    test_non_numeric()
    test_non_finite()
    test_extreme_finite()
    print("6 tests passed")
