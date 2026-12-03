import math
import pytest
from grok_eq_yu_minutes_scale import yu_minutes_scale

def test_valid():
    assert yu_minutes_scale(0.0, 1.0) == 1.0
    assert math.isclose(yu_minutes_scale(1.0, 0.0), 1.0)
    assert math.isclose(yu_minutes_scale(1.0, 1.0), math.exp(-1))

def test_none_empty():
    assert yu_minutes_scale(None, 1.0) is None
    assert yu_minutes_scale(1.0, None) is None
    assert yu_minutes_scale(None, None) is None

def test_non_finite():
    assert yu_minutes_scale(float('nan'), 1.0) is None
    assert yu_minutes_scale(1.0, float('inf')) is None
    assert yu_minutes_scale(float('-inf'), 0.0) is None

def test_outside_bound():
    assert yu_minutes_scale(101, 0.0) is None
    assert yu_minutes_scale(-101, 0.0) is None

def test_overflow():
    assert yu_minutes_scale(100, 100) is None  # exp(-10000) underflows to 0, but guard may catch
