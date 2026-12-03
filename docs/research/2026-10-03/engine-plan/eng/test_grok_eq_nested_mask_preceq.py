"""Fail-closed tests for grok_eq_nested_mask_preceq."""
from grok_eq_nested_mask_preceq import grok_eq_nested_mask_preceq


def test_empty():
    assert grok_eq_nested_mask_preceq([], [1]) is None
    assert grok_eq_nested_mask_preceq([1], []) is None
    assert grok_eq_nested_mask_preceq([], []) is None


def test_length_mismatch():
    assert grok_eq_nested_mask_preceq([1], [1, 0]) is None
    assert grok_eq_nested_mask_preceq([1, 0], [1]) is None


def test_non_binary():
    assert grok_eq_nested_mask_preceq([2], [1]) is None
    assert grok_eq_nested_mask_preceq([1], [0.5]) is None
    assert grok_eq_nested_mask_preceq([-1], [1]) is None
    assert grok_eq_nested_mask_preceq([1.0], [1]) is True


def test_non_finite():
    assert grok_eq_nested_mask_preceq([float("nan")], [1]) is None
    assert grok_eq_nested_mask_preceq([1], [float("inf")]) is None


def test_valid():
    assert grok_eq_nested_mask_preceq([0, 1], [1, 1]) is True
    assert grok_eq_nested_mask_preceq([1, 0], [1, 1]) is True
    assert grok_eq_nested_mask_preceq([1, 1], [1, 0]) is False
    assert grok_eq_nested_mask_preceq([0, 0], [1, 0]) is True
    assert grok_eq_nested_mask_preceq([1], [1]) is True
    assert grok_eq_nested_mask_preceq([0], [1]) is True
    assert grok_eq_nested_mask_preceq([1], [0]) is False
