import sys
sys.path.insert(0, ".")
from grok_eq_chc_accounting import chc_accounting

def test_valid_accounting():
    result = chc_accounting(0.374, 0.700, 0.300, 0.326, 0.000)
    assert abs(result["shortfall"] - 0.626) < 1e-6
    assert result["attacker"] == 0.300
    assert result["loose"] == 0.326

def test_fail_closed_on_mismatch():
    try:
        chc_accounting(0.5, 0.8, 0.2, 0.2, 0.1)
        assert False, "should raise"
    except ValueError:
        pass

def test_fail_closed_on_invalid_prob():
    try:
        chc_accounting(1.5, 0.8, 0.1, 0.1, 0.0)
        assert False, "should raise"
    except ValueError:
        pass

def test_ceiling_identity():
    result = chc_accounting(0.6, 0.9, 0.1, 0.3, 0.0)
    assert abs(result["ceiling_diff"] - 0.3) < 1e-6

def test_zero_error_budget():
    result = chc_accounting(0.7, 0.9, 0.1, 0.2, 0.0)
    assert result["error_budget"] == 0.0

if __name__ == "__main__":
    test_valid_accounting()
    test_fail_closed_on_mismatch()
    test_fail_closed_on_invalid_prob()
    test_ceiling_identity()
    test_zero_error_budget()
    print("5 tests passed")
