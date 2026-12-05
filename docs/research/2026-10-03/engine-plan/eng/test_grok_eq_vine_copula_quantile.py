"""Fail-closed tests for vine_copula_quantile (Park et al. arXiv:2411.02114).

Printed: F^{-1}(p) = inf { s : F(s) >= p }
Empty, non-finite, or alpha outside [0,1) -> None.
"""
import math
import pytest
from grok_eq_vine_copula_quantile import vine_copula_quantile


def test_none_on_none():
    assert vine_copula_quantile(None, 0.1) is None
    assert vine_copula_quantile([1.0], None) is None


def test_none_on_empty():
    assert vine_copula_quantile([], 0.1) is None


def test_none_on_nonfinite():
    assert vine_copula_quantile([1.0, float("nan")], 0.1) is None
    assert vine_copula_quantile([1.0, float("inf")], 0.1) is None


def test_none_on_bad_alpha():
    assert vine_copula_quantile([1.0, 2.0], -0.1) is None
    assert vine_copula_quantile([1.0, 2.0], 1.0) is None


def test_quantile_order():
    scores = [1.0, 3.0, 2.0, 5.0, 4.0]
    q = vine_copula_quantile(scores, 0.2)
    assert q is not None
    assert 1.0 <= q <= 5.0
    assert math.isfinite(q)


def test_higher_alpha_lower_or_equal():
    scores = [1.0, 2.0, 3.0, 4.0, 5.0]
    q_low = vine_copula_quantile(scores, 0.1)
    q_high = vine_copula_quantile(scores, 0.4)
    assert q_low is not None
    assert q_high is not None
    assert q_low >= q_high
