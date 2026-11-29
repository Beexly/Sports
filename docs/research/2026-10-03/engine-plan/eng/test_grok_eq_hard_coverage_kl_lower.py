import pytest
from grok_eq_hard_coverage_kl_lower import hard_coverage_kl_lower

def test_basic():
    # q=0.5, alpha=0.5 -> 0
    assert hard_coverage_kl_lower(0.5, 0.5) == pytest.approx(0.0)

def test_diff():
    # q=0.6, alpha=0.5 -> 2*(0.1)**2 = 0.02
    assert hard_coverage_kl_lower(0.6, 0.5) == pytest.approx(0.02)

def test_fail_alpha_bound():
    assert hard_coverage_kl_lower(0.5, 0.0) is None
    assert hard_coverage_kl_lower(0.5, 1.0) is None

def test_fail_q_bound():
    assert hard_coverage_kl_lower(1.5, 0.5) is None
    assert hard_coverage_kl_lower(-0.1, 0.5) is None

def test_fail_non_numeric():
    assert hard_coverage_kl_lower("a", 0.5) is None
