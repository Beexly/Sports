"""Fail-closed tests for multivalued_ite_identification (Ge et al. eq 1)."""
import math
from grok_eq_multivalued_ite_identification import multivalued_ite_identification


def test_empty_none():
    assert multivalued_ite_identification(None, 0.5, 0.5) is None
    assert multivalued_ite_identification(0.5, None, 0.5) is None
    assert multivalued_ite_identification(0.5, 0.5, None) is None


def test_non_finite():
    assert multivalued_ite_identification(float("nan"), 0.5, 0.5) is None
    assert multivalued_ite_identification(0.5, float("inf"), 0.5) is None


def test_out_of_bounds():
    assert multivalued_ite_identification(-0.1, 0.5, 0.5) is None
    assert multivalued_ite_identification(1.1, 0.5, 0.5) is None
    assert multivalued_ite_identification(0.5, 0.5, 0.5, tolerance=-0.1) is None
    assert multivalued_ite_identification(0.5, 0.5, 0.5, tolerance=0.2) is None


def test_equality_holds():
    assert multivalued_ite_identification(0.6, 0.6, 0.6) is True
    assert multivalued_ite_identification(0.3, 0.300000001, 0.3) is True


def test_equality_fails():
    assert multivalued_ite_identification(0.4, 0.5, 0.5) is False
    assert multivalued_ite_identification(0.5, 0.5, 0.6) is False


def test_boundary():
    assert multivalued_ite_identification(0.0, 0.0, 0.0) is True
    assert multivalued_ite_identification(1.0, 1.0, 1.0) is True
