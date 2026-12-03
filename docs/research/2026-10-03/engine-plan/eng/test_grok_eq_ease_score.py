"""Fail-closed tests for grok_eq_ease_score."""
import math
from grok_eq_ease_score import grok_eq_ease_score


def test_empty():
    assert grok_eq_ease_score([], 0) is None
    assert grok_eq_ease_score([], 1) is None


def test_L_mismatch():
    assert grok_eq_ease_score([0.5], 2) is None
    assert grok_eq_ease_score([0.5, 0.5], 1) is None


def test_non_finite():
    assert grok_eq_ease_score([float("nan")], 1) is None
    assert grok_eq_ease_score([float("inf")], 1) is None
    assert grok_eq_ease_score([0.5, float("-inf")], 2) is None


def test_out_of_bound():
    assert grok_eq_ease_score([-0.1], 1) is None
    assert grok_eq_ease_score([1.1], 1) is None
    assert grok_eq_ease_score([0.0, 1.5], 2) is None


def test_valid():
    assert grok_eq_ease_score([1.0], 1) == 1.0
    assert grok_eq_ease_score([0.0, 1.0], 2) == 0.5
    assert math.isclose(grok_eq_ease_score([0.2, 0.4, 0.6], 3), 0.4)
