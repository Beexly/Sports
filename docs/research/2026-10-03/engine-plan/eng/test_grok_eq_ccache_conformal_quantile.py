"""Fail-closed tests for ccache_conformal_quantile (eq 8, arXiv:2611.37574)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grok_eq_ccache_conformal_quantile import ccache_conformal_quantile


def test_empty_none():
    assert ccache_conformal_quantile([], 0.1) is None
    assert ccache_conformal_quantile(None, 0.1) is None


def test_nonfinite_none():
    assert ccache_conformal_quantile([1.0, float("nan")], 0.1) is None
    assert ccache_conformal_quantile([1.0, float("inf")], 0.1) is None


def test_alpha_bounds_none():
    assert ccache_conformal_quantile([1.0, 2.0], 0.0) is None
    assert ccache_conformal_quantile([1.0, 2.0], 1.0) is None
    assert ccache_conformal_quantile([1.0, 2.0], -0.1) is None
    assert ccache_conformal_quantile([1.0, 2.0], 1.5) is None
    assert ccache_conformal_quantile([1.0, 2.0], float("nan")) is None


def test_printed_quantile():
    scores = [0.1, 0.3, 0.2, 0.5]
    # N=4, alpha=0.25 -> (1-0.25)*(4+1)=3.75 -> ceil=4 -> 4th smallest = 0.5
    q = ccache_conformal_quantile(scores, 0.25)
    assert q == 0.5
    # alpha=0.1 -> 0.9*5=4.5 -> ceil=5 -> +inf
    qinf = ccache_conformal_quantile(scores, 0.1)
    assert math.isinf(qinf) and qinf > 0


def test_single():
    q = ccache_conformal_quantile([2.5], 0.5)
    # N=1, (0.5)*2=1 -> ceil=1 -> 2.5
    assert q == 2.5


if __name__ == "__main__":
    test_empty_none()
    test_nonfinite_none()
    test_alpha_bounds_none()
    test_printed_quantile()
    test_single()
    print("5 tests passed")
