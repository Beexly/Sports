import math
from grok_eq_classwise_conformal_set import classwise_conformal_set

def test_empty_scores():
    assert classwise_conformal_set({}, {1: 0.5}) is None

def test_empty_thresholds():
    assert classwise_conformal_set({1: 0.3}, {}) is None

def test_none_input():
    assert classwise_conformal_set(None, {1: 0.5}) is None
    assert classwise_conformal_set({1: 0.3}, None) is None

def test_non_finite():
    assert classwise_conformal_set({1: float('nan')}, {1: 0.5}) is None
    assert classwise_conformal_set({1: float('inf')}, {1: 0.5}) is None
    assert classwise_conformal_set({1: 0.3}, {1: float('nan')}) is None

def test_out_of_bound():
    assert classwise_conformal_set({1: 1.5}, {1: 0.5}) is None
    assert classwise_conformal_set({1: -0.1}, {1: 0.5}) is None
    assert classwise_conformal_set({1: 0.3}, {1: 1.2}) is None

def test_valid_set():
    scores = {0: 0.2, 1: 0.8, 2: 0.4}
    thresholds = {0: 0.5, 1: 0.5, 2: 0.3}
    result = classwise_conformal_set(scores, thresholds)
    assert result == {0}
