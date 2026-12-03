"""Fail-closed tests for sample_crps.
"""
import math
from grok_eq_sample_crps import sample_crps

def test_empty():
    assert sample_crps([], 0.0) is None

def test_nonfinite_y():
    assert sample_crps([1.0], float('nan')) is None
    assert sample_crps([1.0], float('inf')) is None

def test_nonfinite_f():
    assert sample_crps([1.0, float('nan')], 0.0) is None

def test_single():
    # K=1: CRPS = |f-y| - 0.5 * |f-f| = |f-y|
    assert sample_crps([5.0], 3.0) == 2.0

def test_two_point():
    # f = [1, 3], y=2
    # abs_sum = |1-2| + |3-2| = 2
    # pair_sum = |1-1| + |1-3| + |3-1| + |3-3| = 0+2+2+0=4
    # CRPS = 1/2 * 2 - 1/(2*4) * 4 = 1 - 0.5 = 0.5
    assert math.isclose(sample_crps([1.0, 3.0], 2.0), 0.5)

if __name__ == '__main__':
    test_empty()
    test_nonfinite_y()
    test_nonfinite_f()
    test_single()
    test_two_point()
    print('all passed')
