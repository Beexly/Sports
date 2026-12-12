from grok_eq_classical_conformal_fraction import classical_conformal_fraction

def test_printed_example():
    # calib [1,2,3], new=2.5 -> sum 1{>=2.5}=1 (the 3), +1=2, n=3, frac=2/4=0.5
    assert classical_conformal_fraction([1.0, 2.0, 3.0], 2.5) == 0.5

def test_empty_none():
    assert classical_conformal_fraction([], 1.0) is None
    assert classical_conformal_fraction(None, 1.0) is None

def test_non_finite():
    assert classical_conformal_fraction([1.0, float("inf")], 1.0) is None
    assert classical_conformal_fraction([1.0], float("nan")) is None

def test_all_below():
    # all calib < new -> count=1, frac=1/(n+1)
    assert classical_conformal_fraction([1.0, 2.0], 3.0) == 1.0 / 3

def test_all_above():
    # all >= new -> count=1+n, frac=1
    assert classical_conformal_fraction([2.0, 3.0], 1.0) == 1.0
