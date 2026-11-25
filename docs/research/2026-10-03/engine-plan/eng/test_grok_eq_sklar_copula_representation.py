"""Fail-closed tests for sklar_copula_representation. Returns None on invalid input."""
import math
from grok_eq_sklar_copula_representation import sklar_copula_representation


def independence_copula(us: list[float]) -> float:
    prod = 1.0
    for u in us:
        prod *= u
    return prod


def test_known_independence():
    res = sklar_copula_representation([0.5, 0.4], independence_copula)
    assert res is not None
    assert res == 0.2


def test_none_on_missing():
    assert sklar_copula_representation(None, independence_copula) is None
    assert sklar_copula_representation([0.5], None) is None


def test_none_on_out_of_bounds():
    assert sklar_copula_representation([1.1, 0.5], independence_copula) is None
    assert sklar_copula_representation([-0.1, 0.5], independence_copula) is None


def test_none_on_empty():
    assert sklar_copula_representation([], independence_copula) is None


def test_none_on_bad_copula():
    def bad(us):
        return 1.5
    assert sklar_copula_representation([0.5, 0.5], bad) is None


def test_none_on_exception():
    def raises(us):
        raise ValueError("bad")
    assert sklar_copula_representation([0.5], raises) is None
