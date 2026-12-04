"""Fail-closed tests for cpr_p_score (eq 1.1, arXiv:2612.04605)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grok_eq_cpr_p_score import cpr_p_score


def test_empty_none():
    assert cpr_p_score([], 0.5) is None
    assert cpr_p_score(None, 0.5) is None
    assert cpr_p_score([1.0], None) is None


def test_nonfinite_none():
    assert cpr_p_score([1.0, float("nan")], 0.5) is None
    assert cpr_p_score([1.0, float("inf")], 0.5) is None
    assert cpr_p_score([1.0], float("nan")) is None


def test_alpha_bounds_none():
    assert cpr_p_score([1.0, 2.0], 1.5, 0.0) is None
    assert cpr_p_score([1.0, 2.0], 1.5, 1.0) is None
    assert cpr_p_score([1.0, 2.0], 1.5, -0.1) is None


def test_printed_p():
    scores = [0.1, 0.3, 0.2, 0.5]
    # n=4, candidate=0.25 -> count of >=0.25 is 2; p=(1+2)/5=0.6
    p = cpr_p_score(scores, 0.25)
    assert abs(p - 0.6) < 1e-9
    # candidate larger than all: count=0, p=1/5=0.2
    p2 = cpr_p_score(scores, 1.0)
    assert abs(p2 - 0.2) < 1e-9
    # candidate smaller than all: count=4, p=5/5=1.0
    p3 = cpr_p_score(scores, 0.0)
    assert abs(p3 - 1.0) < 1e-9


def test_single():
    p = cpr_p_score([2.5], 2.5)
    # count=1, p=2/2=1.0
    assert abs(p - 1.0) < 1e-9
    p_small = cpr_p_score([2.5], 3.0)
    assert abs(p_small - 0.5) < 1e-9


if __name__ == "__main__":
    test_empty_none()
    test_nonfinite_none()
    test_alpha_bounds_none()
    test_printed_p()
    test_single()
    print("5 tests passed")
