import pytest
from grok_eq_aci_quantile_update import aci_quantile_update

def test_basic_increase():
    # miscoverage e=1, alpha=0.1, eta=0.1, q=0.5 -> 0.5 + 0.1*(1-0.1)=0.59
    assert aci_quantile_update(0.5, 0.1, 1, 0.1) == pytest.approx(0.59)

def test_decrease():
    # coverage e=0 -> decrease
    assert aci_quantile_update(0.5, 0.1, 0, 0.1) == pytest.approx(0.49)

def test_zero_eta():
    assert aci_quantile_update(0.5, 0.0, 1, 0.1) == 0.5

def test_fail_none():
    assert aci_quantile_update(None, 0.1, 1, 0.1) is None

def test_fail_str():
    assert aci_quantile_update("a", 0.1, 1, 0.1) is None

def test_fail_bad_e():
    assert aci_quantile_update(0.5, 0.1, 2, 0.1) is None

def test_fail_neg_eta():
    assert aci_quantile_update(0.5, -0.1, 1, 0.1) is None
