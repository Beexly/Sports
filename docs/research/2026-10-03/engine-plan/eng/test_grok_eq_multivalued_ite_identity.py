"""Fail-closed tests for multivalued_ite_identity (arXiv:2611.32182 eq 1)."""
import math
from grok_eq_multivalued_ite_identity import multivalued_ite_identity


def test_matching_probabilities_return_value():
    assert multivalued_ite_identity(0.7, 0.7) == 0.7
    assert multivalued_ite_identity(0.0, 0.0) == 0.0
    assert multivalued_ite_identity(1.0, 1.0) == 1.0


def test_mismatch_returns_none():
    assert multivalued_ite_identity(0.7, 0.71) is None
    assert multivalued_ite_identity(0.5, 0.5000001) is None


def test_out_of_range_returns_none():
    assert multivalued_ite_identity(-0.1, -0.1) is None
    assert multivalued_ite_identity(1.1, 1.1) is None
    assert multivalued_ite_identity(0.5, 1.5) is None


def test_non_finite_returns_none():
    assert multivalued_ite_identity(float("nan"), 0.5) is None
    assert multivalued_ite_identity(0.5, float("inf")) is None
    assert multivalued_ite_identity("bad", 0.5) is None
    assert multivalued_ite_identity(None, 0.5) is None


def test_tol_respected():
    assert multivalued_ite_identity(0.5, 0.5 + 1e-9) == 0.5
    assert multivalued_ite_identity(0.5, 0.5 + 1e-7, tol=1e-8) is None
