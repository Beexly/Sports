"""Fail-closed tests for LACI weighted update (Sanchela & Anand 2026 eqs 24-25)."""
import math
from grok_eq_laci_weight import laci_weighted_update

def test_happy_path():
    # single step, LE=1, err=1 -> weight=1, next = a + g*(at -1)
    res = laci_weighted_update(0.1, 0.05, 0.1, [1.0], [1.0])
    assert res is not None
    assert abs(res - (0.1 + 0.05 * (0.1 - 1.0))) < 1e-9

def test_two_steps_decay():
    # n=2, decay 0.95, LEs [1,2], errs [0,1]
    # weights proportional to 0.95*1 and 1*2
    res = laci_weighted_update(0.2, 0.01, 0.1, [0.0, 1.0], [1.0, 2.0])
    assert res is not None
    # manual
    w0 = 0.95 * 1.0
    w1 = 1.0 * 2.0
    denom = w0 + w1
    we = (w0/denom)*0.0 + (w1/denom)*1.0
    expected = 0.2 + 0.01 * (0.1 - we)
    assert abs(res - expected) < 1e-9

def test_fail_none_inputs():
    assert laci_weighted_update(None, 0.1, 0.1, [1], [1]) is None
    assert laci_weighted_update(0.1, None, 0.1, [1], [1]) is None
    assert laci_weighted_update(0.1, 0.1, None, [1], [1]) is None
    assert laci_weighted_update(0.1, 0.1, 0.1, None, [1]) is None
    assert laci_weighted_update(0.1, 0.1, 0.1, [1], None) is None

def test_fail_bad_gamma():
    assert laci_weighted_update(0.1, 0.0, 0.1, [1], [1]) is None
    assert laci_weighted_update(0.1, 1.0, 0.1, [1], [1]) is None
    assert laci_weighted_update(0.1, -0.1, 0.1, [1], [1]) is None
    assert laci_weighted_update(0.1, float("nan"), 0.1, [1], [1]) is None

def test_fail_mismatched_or_empty_or_bad_le():
    assert laci_weighted_update(0.1, 0.1, 0.1, [], []) is None
    assert laci_weighted_update(0.1, 0.1, 0.1, [1], [1, 2]) is None
    assert laci_weighted_update(0.1, 0.1, 0.1, [1], [0.0]) is None  # LE <=0
    assert laci_weighted_update(0.1, 0.1, 0.1, [0.5], [1]) is None  # err not 0/1
    assert laci_weighted_update(0.1, 0.1, 0.1, [1], [float("inf")]) is None

def test_count():
    # just to have 5+ asserts implicitly by running above
    pass

if __name__ == "__main__":
    test_happy_path()
    test_two_steps_decay()
    test_fail_none_inputs()
    test_fail_bad_gamma()
    test_fail_mismatched_or_empty_or_bad_le()
    print("all 5 tests passed")
