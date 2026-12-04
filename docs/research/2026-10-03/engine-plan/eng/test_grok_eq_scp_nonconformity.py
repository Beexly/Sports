import math
from grok_eq_scp_nonconformity import scp_nonconformity_score

def test_none_inputs():
    assert scp_nonconformity_score(None, 10.0, 5.0) is None
    assert scp_nonconformity_score(5.0, None, 5.0) is None
    assert scp_nonconformity_score(5.0, 10.0, None) is None

def test_non_finite():
    assert scp_nonconformity_score(float('nan'), 10.0, 5.0) is None
    assert scp_nonconformity_score(5.0, float('inf'), 5.0) is None
    assert scp_nonconformity_score(5.0, 10.0, float('-inf')) is None

def test_inverted_quantiles():
    assert scp_nonconformity_score(10.0, 5.0, 7.0) is None

def test_valid_inside():
    # t between q_low and q_high -> max of two negatives
    assert scp_nonconformity_score(5.0, 10.0, 7.5) == max(5.0 - 7.5, 7.5 - 10.0)

def test_valid_below():
    # t < q_low -> q_low - t
    assert scp_nonconformity_score(5.0, 10.0, 3.0) == 2.0

def test_valid_above():
    # t > q_high -> t - q_high
    assert scp_nonconformity_score(5.0, 10.0, 12.0) == 2.0
