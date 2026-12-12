"""Fail-closed tests for modified Glicko home-win numerator, arXiv:2611.15378 eq (10)."""
from __future__ import annotations

import math
import pytest

from grok_eq_modified_glicko_home_win_num import modified_glicko_home_win_num


def test_happy_path_home():
    # simple numbers: theta_i=0, theta_j=0, x=1, alphas=0, g=0 -> exp(0)=1
    out = modified_glicko_home_win_num(0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    assert out is not None and math.isclose(out, 1.0)


def test_neutral_venue():
    # x=0 -> exponent = theta_i only
    out = modified_glicko_home_win_num(1.0, 0.0, 0.0, 0.1, 0.1, 0.0, 0.0, 0.0)
    assert out is not None and math.isclose(out, math.exp(1.0))


def test_none_on_none_input():
    assert modified_glicko_home_win_num(None, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0) is None


def test_none_on_nonfinite():
    assert modified_glicko_home_win_num(float("nan"), 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0) is None
    assert modified_glicko_home_win_num(0.0, 0.0, 1.0, float("inf"), 0.0, 0.0, 0.0, 0.0) is None


def test_none_on_bad_venue():
    assert modified_glicko_home_win_num(0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 0.0, 0.0) is None
    assert modified_glicko_home_win_num(0.0, 0.0, -2.0, 0.0, 0.0, 0.0, 0.0, 0.0) is None


def test_none_on_extreme():
    assert modified_glicko_home_win_num(1e7, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0) is None
