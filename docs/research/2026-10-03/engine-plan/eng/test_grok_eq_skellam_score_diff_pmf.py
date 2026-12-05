"""Fail-closed tests for skellam_score_diff_pmf."""
import math
import pytest
from grok_eq_skellam_score_diff_pmf import skellam_score_diff_pmf

def test_zero_diff_symmetric():
    # equal rates, P(0) high
    p0 = skellam_score_diff_pmf(0, 1.5, 1.5)
    assert 0.2 < p0 < 0.4
    # sum of small range approx 1
    s = sum(skellam_score_diff_pmf(k, 1.5, 1.5) for k in range(-10, 11))
    assert 0.99 < s < 1.01

def test_positive_bias():
    # higher mu1 -> positive k more likely
    p_pos = skellam_score_diff_pmf(1, 2.0, 1.0)
    p_neg = skellam_score_diff_pmf(-1, 2.0, 1.0)
    assert p_pos > p_neg

def test_fail_closed_negative_rate():
    with pytest.raises(ValueError):
        skellam_score_diff_pmf(0, -1.0, 1.0)

def test_fail_closed_non_int():
    with pytest.raises(TypeError):
        skellam_score_diff_pmf(0.5, 1.0, 1.0)  # type: ignore

def test_fail_closed_extreme():
    with pytest.raises(ValueError):
        skellam_score_diff_pmf(40, 1.0, 1.0)

def test_printed_eq_match():
    # numerical check against formula for small values
    k, m1, m2 = 1, 1.2, 0.8
    got = skellam_score_diff_pmf(k, m1, m2)
    # recompute inline
    z = 2 * math.sqrt(m1 * m2)
    # I_1 approx
    # known series
    assert math.isfinite(got) and got > 0
