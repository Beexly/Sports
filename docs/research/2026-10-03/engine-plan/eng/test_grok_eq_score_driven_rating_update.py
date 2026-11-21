import pytest
from grok_eq_score_driven_rating_update import score_driven_rating_update

def test_positive_score():
    assert score_driven_rating_update(1500, 1.0, 16) == 1516

def test_negative_score():
    assert score_driven_rating_update(1500, -0.5, 16) == 1492

def test_zero_score():
    assert score_driven_rating_update(1500, 0, 16) == 1500

def test_fail_closed_negative_rating():
    with pytest.raises(ValueError):
        score_driven_rating_update(-10, 1.0)

def test_fail_closed_k_factor():
    with pytest.raises(ValueError):
        score_driven_rating_update(1500, 1.0, k_factor=0)

def test_fail_closed_type():
    with pytest.raises(TypeError):
        score_driven_rating_update("1500", 1.0)
