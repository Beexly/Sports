"""Fail-closed tests for ensemble_disagreement (Jarboui & Picone eq 22)."""
import math
from grok_eq_ensemble_disagreement import ensemble_disagreement


def test_empty_none():
    assert ensemble_disagreement(None) is None
    assert ensemble_disagreement([]) is None
    assert ensemble_disagreement([[]]) is None


def test_invalid_probs():
    assert ensemble_disagreement([[0.5, 0.6]]) is None  # sum !=1
    assert ensemble_disagreement([[0.5, float("nan")]]) is None
    assert ensemble_disagreement([[-0.1, 1.1]]) is None


def test_identical_members():
    # all same: disagreement 0
    p = [0.7, 0.3]
    u = ensemble_disagreement([p, p, p])
    assert u is not None and abs(u - 0.0) < 1e-8


def test_diverse():
    # two different
    p1 = [0.9, 0.1]
    p2 = [0.1, 0.9]
    u = ensemble_disagreement([p1, p2])
    # H(mean) = H([0.5,0.5]) = log(2)
    # mean H = (H(p1)+H(p2))/2
    h1 = -0.9*math.log(0.9) - 0.1*math.log(0.1)
    h_mean = math.log(2)
    expected = h_mean - h1  # since H(p1)==H(p2)
    assert u is not None and abs(u - expected) < 1e-6
    assert u > 0.0


def test_single_member():
    p = [0.5, 0.5]
    u = ensemble_disagreement([p])
    assert u is not None and abs(u - 0.0) < 1e-8
