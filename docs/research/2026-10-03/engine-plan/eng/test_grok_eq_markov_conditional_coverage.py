"""Fail-closed tests for markov_conditional_coverage_bound. Returns None on invalid input."""
import math
from grok_eq_markov_conditional_coverage import markov_conditional_coverage_bound


def test_valid():
    res = markov_conditional_coverage_bound(0.1, 0.05)
    assert res is not None
    thresh, succ = res
    assert math.isfinite(thresh)
    assert math.isfinite(succ)
    assert thresh == 1.0 - 0.1 / 0.05
    assert succ == 1.0 - 0.05
    assert succ > 0.9


def test_boundary_small():
    res = markov_conditional_coverage_bound(0.01, 0.99)
    assert res is not None
    assert res[1] == 0.01


def test_none_on_missing():
    assert markov_conditional_coverage_bound(None, 0.1) is None
    assert markov_conditional_coverage_bound(0.1, None) is None


def test_none_on_bad_range():
    assert markov_conditional_coverage_bound(0.0, 0.1) is None
    assert markov_conditional_coverage_bound(1.0, 0.1) is None
    assert markov_conditional_coverage_bound(0.1, 0.0) is None
    assert markov_conditional_coverage_bound(0.1, 1.0) is None
    assert markov_conditional_coverage_bound(-0.1, 0.1) is None
    assert markov_conditional_coverage_bound(0.1, 1.5) is None


def test_none_on_nonfinite():
    assert markov_conditional_coverage_bound(float('nan'), 0.1) is None
    assert markov_conditional_coverage_bound(0.1, float('inf')) is None
