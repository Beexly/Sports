import pytest
from grok_eq_dcp_offset_update import dcp_offset_update

def test_basic_increase():
    # miscoverage e=1, alpha=0.1, eta_b=0.05, b=0.0 -> 0.0 + 0.05*(1-0.1)=0.045
    assert dcp_offset_update(0.0, 0.05, 1, 0.1) == pytest.approx(0.045)

def test_decrease():
    # coverage e=0 -> decrease
    assert dcp_offset_update(0.1, 0.05, 0, 0.1) == pytest.approx(0.095)

def test_zero_eta():
    assert dcp_offset_update(0.2, 0.0, 1, 0.1) == 0.2

def test_fail_none():
    assert dcp_offset_update(None, 0.05, 1, 0.1) is None

def test_fail_str():
    assert dcp_offset_update("a", 0.05, 1, 0.1) is None

def test_fail_bad_e():
    assert dcp_offset_update(0.0, 0.05, 1.5, 0.1) is None

def test_fail_neg_eta():
    assert dcp_offset_update(0.0, -0.05, 1, 0.1) is None
