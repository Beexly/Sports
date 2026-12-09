import math
from grok_eq_elo_update import elo_update

def test_elo_update_basic():
    assert elo_update(1500, 32, 1, 0.5) == 1516

def test_elo_update_none_empty():
    assert elo_update(None, 32, 1, 0.5) is None

def test_elo_update_non_finite():
    assert elo_update(1500, float('inf'), 1, 0.5) is None

def test_elo_update_k_nonpositive():
    assert elo_update(1500, 0, 1, 0.5) is None
    assert elo_update(1500, -10, 1, 0.5) is None

def test_elo_update_bounds():
    assert elo_update(1500, 32, 1.1, 0.5) is None
    assert elo_update(1500, 32, 1, -0.1) is None
