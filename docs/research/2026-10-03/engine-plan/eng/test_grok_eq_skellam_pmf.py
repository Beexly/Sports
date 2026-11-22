"""Fail-closed tests for skellam_pmf from arXiv:2611.15378 eq (1)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from grok_eq_skellam_pmf import skellam_pmf

def test_positive_small():
    # For equal mu, k=0 should be positive
    result = skellam_pmf(0, 1.0, 1.0)
    assert result is not None and result > 0

def test_symmetry():
    # p(k, mu1, mu2) == p(-k, mu2, mu1)
    p1 = skellam_pmf(1, 2.0, 1.0)
    p2 = skellam_pmf(-1, 1.0, 2.0)
    assert p1 is not None and p2 is not None and abs(p1 - p2) < 1e-8

def test_none_on_none():
    assert skellam_pmf(None, 1.0, 1.0) is None
    assert skellam_pmf(0, None, 1.0) is None
    assert skellam_pmf(0, 1.0, None) is None

def test_none_on_nonpositive():
    assert skellam_pmf(0, 0.0, 1.0) is None
    assert skellam_pmf(0, 1.0, -1.0) is None

def test_none_on_nan():
    assert skellam_pmf(0, float("nan"), 1.0) is None
    assert skellam_pmf(0, 1.0, float("nan")) is None

def test_none_on_str():
    assert skellam_pmf("0", 1.0, 1.0) is None
    assert skellam_pmf(0, "1.0", 1.0) is None

def test_none_on_float_k():
    assert skellam_pmf(0.5, 1.0, 1.0) is None

if __name__ == "__main__":
    test_positive_small()
    test_symmetry()
    test_none_on_none()
    test_none_on_nonpositive()
    test_none_on_nan()
    test_none_on_str()
    test_none_on_float_k()
    print("7 tests passed")
