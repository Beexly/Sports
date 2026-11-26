"""Fail-closed tests for score_driven_elo_expected.

Does not score, mint, or write mind.jsonl.
"""
import math
import sys
import os

# Allow import from same dir or parent eng/
sys.path.insert(0, os.path.dirname(__file__))

from grok_eq_score_driven_elo_expected import score_driven_elo_expected


def test_equal_ratings():
    p = score_driven_elo_expected(1500, 1500)
    assert p is not None
    assert abs(p - 0.5) < 1e-12


def test_stronger_higher():
    p = score_driven_elo_expected(1600, 1400)
    assert p is not None
    assert p > 0.5
    assert p < 1.0


def test_weaker_lower():
    p = score_driven_elo_expected(1400, 1600)
    assert p is not None
    assert p < 0.5
    assert p > 0.0


def test_non_numeric():
    assert score_driven_elo_expected("foo", 1500) is None
    assert score_driven_elo_expected(1500, None) is None
    assert score_driven_elo_expected([1500], 1500) is None


def test_non_finite():
    assert score_driven_elo_expected(float("nan"), 1500) is None
    assert score_driven_elo_expected(float("inf"), 1500) is None
    assert score_driven_elo_expected(1500, float("-inf")) is None


def test_extreme_diff_finite():
    p = score_driven_elo_expected(3000, 1000)
    assert p is not None
    assert 0.0 < p < 1.0


if __name__ == "__main__":
    test_equal_ratings()
    test_stronger_higher()
    test_weaker_lower()
    test_non_numeric()
    test_non_finite()
    test_extreme_diff_finite()
    print("6 tests passed")
