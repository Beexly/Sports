import pytest
from grok_eq_score_driven_rating_update import score_driven_rating_update

def test_basic_update():
    # r=1500, K=16, score=0.25 -> 1504
    assert score_driven_rating_update(1500, 16, 0.25) == pytest.approx(1504.0)

def test_negative_score():
    assert score_driven_rating_update(1200, 32, -0.5) == pytest.approx(1184.0)

def test_fail_k_zero():
    assert score_driven_rating_update(1000, 0, 0.1) is None

def test_fail_k_neg():
    assert score_driven_rating_update(1000, -10, 0.1) is None

def test_fail_bad_type():
    assert score_driven_rating_update("bad", 16, 0.1) is None

def test_fail_none():
    assert score_driven_rating_update(None, 16, 0.1) is None

def test_fail_score_none():
    assert score_driven_rating_update(1000, 16, None) is None
