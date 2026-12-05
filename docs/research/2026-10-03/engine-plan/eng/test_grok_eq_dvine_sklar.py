"""Fail-closed tests for grok_eq_dvine_sklar."""

import pytest
from grok_eq_dvine_sklar import grok_eq_dvine_sklar

def identity_cdf(x: float) -> float:
    return max(0.0, min(1.0, x))

def independent_copula(us):
    prod = 1.0
    for u in us:
        prod *= u
    return prod

def test_valid_independent():
    joint = grok_eq_dvine_sklar([identity_cdf, identity_cdf], independent_copula)
    assert joint([0.5, 0.5]) == pytest.approx(0.25)

def test_dimension_mismatch_fails():
    joint = grok_eq_dvine_sklar([identity_cdf], independent_copula)
    with pytest.raises(ValueError, match="dimension mismatch"):
        joint([0.5, 0.5])

def test_bad_marginal_fails():
    def bad(x):
        return 1.5
    joint = grok_eq_dvine_sklar([bad], independent_copula)
    with pytest.raises(ValueError, match="outside \[0,1\]"):
        joint([0.0])

def test_bad_copula_fails():
    def bad_c(us):
        return 2.0
    joint = grok_eq_dvine_sklar([identity_cdf], bad_c)
    with pytest.raises(ValueError, match="outside \[0,1\]"):
        joint([0.5])

def test_empty_marginals_fails():
    with pytest.raises(ValueError, match="non-empty"):
        grok_eq_dvine_sklar([], independent_copula)

def test_non_callable_copula_fails():
    with pytest.raises(ValueError, match="callable"):
        grok_eq_dvine_sklar([identity_cdf], 42)
