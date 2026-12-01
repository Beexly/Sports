"""Fail-closed tests for exact_conformal_rank from Manokhin arXiv:2611.36063v1 §3.1."""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from grok_eq_exact_conformal_rank import exact_conformal_rank


def test_exact_rank_basic():
    # n=9, alpha=0.1 -> (10)*(0.9)=9, ceil=9
    assert exact_conformal_rank(9, 0.1) == 9
    # n=49, alpha=0.58 should give correct rank (paper example)
    # (50)*(0.42)=21 exactly
    assert exact_conformal_rank(49, 0.58) == 21


def test_fail_closed_none():
    assert exact_conformal_rank(None, 0.1) is None
    assert exact_conformal_rank(10, None) is None
    assert exact_conformal_rank(-1, 0.1) is None
    assert exact_conformal_rank(10, 0.0) is None
    assert exact_conformal_rank(10, 1.0) is None
    assert exact_conformal_rank(10, 1.5) is None
    assert exact_conformal_rank(5, 0.01) is None  # k=ceil(6*0.99)=6 >5


def test_fail_closed_bad_types():
    assert exact_conformal_rank("10", 0.1) is None
    assert exact_conformal_rank(10, "0.1") is None
    assert exact_conformal_rank(10, float("nan")) is None
    assert exact_conformal_rank(10, float("inf")) is None


if __name__ == "__main__":
    test_exact_rank_basic()
    test_fail_closed_none()
    test_fail_closed_bad_types()
    print("all tests passed")
