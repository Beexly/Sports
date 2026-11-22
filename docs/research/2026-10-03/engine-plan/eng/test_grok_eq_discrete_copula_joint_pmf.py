"""Fail-closed tests for discrete_copula_joint_pmf. Returns None on invalid input."""
import math
from grok_eq_discrete_copula_joint_pmf import discrete_copula_joint_pmf


def poisson_cdf(k: int, lam: float) -> float:
    if k < 0:
        return 0.0
    # simple cumulative for small k; exact for test
    p = math.exp(-lam)
    cdf = 0.0
    for i in range(k + 1):
        cdf += p
        p *= lam / (i + 1)
    return min(1.0, max(0.0, cdf))


def independence_C(u: float, v: float) -> float:
    return u * v


def test_independence_poisson():
    F1 = lambda k: poisson_cdf(k, 1.5)
    F2 = lambda k: poisson_cdf(k, 1.2)
    res = discrete_copula_joint_pmf(1, 1, F1, F2, independence_C)
    assert res is not None
    assert math.isfinite(res)
    assert 0.0 <= res <= 1.0


def test_none_on_missing():
    F = lambda k: 0.5
    C = lambda u, v: u * v
    assert discrete_copula_joint_pmf(None, 1, F, F, C) is None
    assert discrete_copula_joint_pmf(1, None, F, F, C) is None
    assert discrete_copula_joint_pmf(1, 1, None, F, C) is None
    assert discrete_copula_joint_pmf(1, 1, F, None, C) is None
    assert discrete_copula_joint_pmf(1, 1, F, F, None) is None


def test_none_on_negative():
    F = lambda k: 0.5
    C = lambda u, v: u * v
    assert discrete_copula_joint_pmf(-1, 1, F, F, C) is None


def test_none_on_bad_F():
    def bad_F(k: int) -> float:
        return 1.5
    C = lambda u, v: u * v
    assert discrete_copula_joint_pmf(1, 1, bad_F, bad_F, C) is None


def test_none_on_bad_C():
    F = lambda k: 0.5
    def bad_C(u: float, v: float) -> float:
        raise ValueError("bad")
    assert discrete_copula_joint_pmf(1, 1, F, F, bad_C) is None


def test_zero_zero():
    F = lambda k: 0.0 if k < 0 else 1.0
    C = lambda u, v: u * v
    res = discrete_copula_joint_pmf(0, 0, F, F, C)
    assert res is not None
    assert abs(res - 1.0) < 1e-6
