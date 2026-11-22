import pytest
from grok_eq_score_driven_rating_eq6 import score_driven_rating_eq6

def test_basic():
    assert score_driven_rating_eq6([1000.0, 1000.0], [0.5, -0.5], 32.0) == pytest.approx([1016.0, 984.0])

def test_fail_none():
    assert score_driven_rating_eq6(None, [0.5], 32.0) is None

def test_fail_k():
    assert score_driven_rating_eq6([1000.0], [0.5], 0.0) is None

def test_fail_len():
    assert score_driven_rating_eq6([1000.0], [0.5, -0.5], 32.0) is None

def test_fail_str():
    assert score_driven_rating_eq6(["a"], [0.5], 32.0) is None

def test_empty():
    assert score_driven_rating_eq6([], [], 32.0) is None

def test_neg_k():
    assert score_driven_rating_eq6([1000.0], [0.5], -1.0) is None
