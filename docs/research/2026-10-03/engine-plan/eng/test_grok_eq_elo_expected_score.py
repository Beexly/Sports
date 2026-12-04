"""Fail-closed tests for elo_expected_score from Maitra et al. 2512.18013."""
from __future__ import annotations

import math
import pytest

from grok_eq_elo_expected_score import elo_expected_score


def test_equal_ratings_half():
    assert elo_expected_score(1500.0, 1500.0) == pytest.approx(0.5)


def test_stronger_higher_expect():
    e = elo_expected_score(1600.0, 1400.0)
    assert e is not None and e > 0.5


def test_weaker_lower_expect():
    e = elo_expected_score(1400.0, 1600.0)
    assert e is not None and e < 0.5


def test_none_on_none_or_nonfinite():
    assert elo_expected_score(None, 1500.0) is None
    assert elo_expected_score(1500.0, None) is None
    assert elo_expected_score(float("nan"), 1500.0) is None
    assert elo_expected_score(1500.0, float("inf")) is None


def test_none_on_bad_d():
    assert elo_expected_score(1500.0, 1500.0, D=0.0) is None
    assert elo_expected_score(1500.0, 1500.0, D=-1.0) is None
    assert elo_expected_score(1500.0, 1500.0, D=None) is None
