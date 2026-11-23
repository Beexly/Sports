import math
import pytest
from grok_eq_long_run_constraint_inst_order import long_run_constraint_inst_order

def test_beta_below_half():
    # beta=0.3 <= 0.5, order T^{0.5}
    assert long_run_constraint_inst_order(100, 0.3) == pytest.approx(10.0)

def test_beta_above_half():
    # beta=0.7 > 0.5, order T^{0.7}
    assert long_run_constraint_inst_order(100, 0.7) == pytest.approx(100 ** 0.7)

def test_beta_exact_half():
    assert long_run_constraint_inst_order(16, 0.5) == pytest.approx(4.0)

def test_fail_none():
    assert long_run_constraint_inst_order(None, 0.5) is None

def test_fail_neg_T():
    assert long_run_constraint_inst_order(-10, 0.5) is None

def test_fail_beta_out():
    assert long_run_constraint_inst_order(100, 1.5) is None
    assert long_run_constraint_inst_order(100, -0.1) is None

def test_fail_inf():
    assert long_run_constraint_inst_order(float('inf'), 0.5) is None

def test_fail_str():
    assert long_run_constraint_inst_order("100", 0.5) is None
