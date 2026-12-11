from grok_eq_moge_a_nonconformity import moge_a_nonconformity_squared

def test_printed_example():
    # simple numbers: resid2=4, se2=1, sa2=1 -> max(0, (4-1)/1)=3
    assert moge_a_nonconformity_squared(2.0, 0.0, 1.0, 1.0) == 3.0

def test_empty_none():
    assert moge_a_nonconformity_squared(None, 0.0, 1.0, 1.0) is None
    assert moge_a_nonconformity_squared(1.0, None, 1.0, 1.0) is None

def test_non_finite():
    assert moge_a_nonconformity_squared(float("inf"), 0.0, 1.0, 1.0) is None
    assert moge_a_nonconformity_squared(1.0, 0.0, float("nan"), 1.0) is None

def test_outside_bound():
    assert moge_a_nonconformity_squared(1.0, 0.0, 1.0, 0.0) is None
    assert moge_a_nonconformity_squared(1.0, 0.0, 1.0, -1.0) is None

def test_max_zero():
    # resid2 < se2 -> 0
    assert moge_a_nonconformity_squared(0.5, 0.0, 1.0, 1.0) == 0.0
