"""Fail-closed tests for independent_poisson_joint. Returns None on invalid input."""
import math
import pytest
from grok_eq_independent_poisson_joint import independent_poisson_joint


def test_known_product():
    # 0.3 * 0.4 = 0.12
    res = independent_poisson_joint(0.3, 0.4)
    assert res is not None
    assert res == pytest.approx(0.12)


def test_unit_probs():
    res = independent_poisson_joint(1.0, 1.0)
    assert res is not None
    assert res == pytest.approx(1.0)


def test_zero():
    res = independent_poisson_joint(0.0, 0.5)
    assert res is not None
    assert res == 0.0


def test_none_on_missing():
    assert independent_poisson_joint(None, 0.5) is None
    assert independent_poisson_joint(0.5, None) is None


def test_none_on_out_of_range():
    assert independent_poisson_joint(-0.1, 0.5) is None
    assert independent_poisson_joint(1.1, 0.5) is None
    assert independent_poisson_joint(0.5, 1.5) is None


def test_none_on_nonfinite():
    assert independent_poisson_joint(float("inf"), 0.5) is None
    assert independent_poisson_joint(0.5, float("nan")) is None
