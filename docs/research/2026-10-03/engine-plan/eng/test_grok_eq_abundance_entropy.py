"""Fail-closed tests for abundance_entropy (Jarboui & Picone eqs 6-7)."""
import math
from grok_eq_abundance_entropy import abundance_entropy


def test_empty_none():
    assert abundance_entropy(None) is None
    assert abundance_entropy([]) is None


def test_non_finite():
    assert abundance_entropy([0.5, float("nan")]) is None
    assert abundance_entropy([0.5, float("inf")]) is None


def test_out_of_bounds():
    assert abundance_entropy([-0.1, 1.1]) is None
    assert abundance_entropy([0.3, 0.3]) is None  # sum != 1
    assert abundance_entropy([1.0], p=1) is None  # p <=1


def test_pure_endmember():
    # single endmember: H=0, m=0
    m = abundance_entropy([1.0, 0.0, 0.0])
    assert m is not None and abs(m - 0.0) < 1e-8


def test_uniform():
    # uniform over 2: H = log(2), m=1
    m = abundance_entropy([0.5, 0.5])
    assert m is not None and abs(m - 1.0) < 1e-8


def test_partial():
    # known value
    a = [0.7, 0.3]
    h = -0.7*math.log(0.7) - 0.3*math.log(0.3)
    expected = h / math.log(2)
    m = abundance_entropy(a)
    assert m is not None and abs(m - expected) < 1e-8
