"""Fail-closed tests for conformal_p_value."""
import math
from grok_eq_cpr_p_value import conformal_p_value

def test_basic_rank():
    scores = [1.0, 2.0, 3.0]
    p = conformal_p_value(2.5, scores)
    # one score >= 2.5 (3.0), so 1+1 / 4 = 0.5
    assert p == 0.5

def test_all_higher():
    scores = [10.0, 11.0]
    p = conformal_p_value(0.0, scores)
    assert p == 1.0

def test_fail_closed_empty():
    try:
        conformal_p_value(1.0, [])
        assert False, "should raise"
    except ValueError:
        pass

def test_fail_closed_non_finite():
    try:
        conformal_p_value(float("inf"), [1.0])
        assert False, "should raise"
    except ValueError:
        pass

def test_fail_closed_observed_nan():
    try:
        conformal_p_value(1.0, [1.0, float("nan")])
        assert False, "should raise"
    except ValueError:
        pass

def test_printed_eq_match():
    scores = [0.5, 1.5, 2.5, 3.5]
    got = conformal_p_value(2.0, scores)
    # two >= 2.0 (2.5, 3.5), 1+2 / 5 = 0.6
    assert abs(got - 0.6) < 1e-12

if __name__ == "__main__":
    test_basic_rank()
    test_all_higher()
    test_fail_closed_empty()
    test_fail_closed_non_finite()
    test_fail_closed_observed_nan()
    test_printed_eq_match()
    print("6 tests passed")
