import math
from grok_eq_sure_cp_min_group_size import sure_cp_min_group_size

def test_printed_bound():
    assert sure_cp_min_group_size(0.05, 2) == 10

def test_empty_none():
    assert sure_cp_min_group_size(None, 2) is None
    assert sure_cp_min_group_size(0.05, None) is None

def test_non_finite():
    assert sure_cp_min_group_size(float("inf"), 2) is None
    assert sure_cp_min_group_size(0.05, float("nan")) is None

def test_outside_bound():
    assert sure_cp_min_group_size(0, 2) is None
    assert sure_cp_min_group_size(1.0, 2) is None
    assert sure_cp_min_group_size(0.05, 0) is None
    assert sure_cp_min_group_size(-0.1, 2) is None

def test_other_values():
    assert sure_cp_min_group_size(0.1, 1) == 9
    assert sure_cp_min_group_size(0.05, 1) == 19
