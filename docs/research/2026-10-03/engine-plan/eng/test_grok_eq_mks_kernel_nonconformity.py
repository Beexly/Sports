"""Fail-closed tests for mks_kernel_nonconformity from Meyer Xu arXiv:2604.21595 eq (4).

Returns None on invalid or non-linear kernel.
"""
import pytest
from grok_eq_mks_kernel_nonconformity import mks_kernel_nonconformity

def test_linear_kernel_basic():
    res = mks_kernel_nonconformity(2.0, 1.0, "linear")
    assert res is not None
    assert res == pytest.approx(4.0 / 2.0)

def test_fail_closed_none():
    assert mks_kernel_nonconformity(None, 1.0) is None
    assert mks_kernel_nonconformity(1.0, None) is None

def test_fail_closed_bad_lambda():
    assert mks_kernel_nonconformity(1.0, 0.0) is None
    assert mks_kernel_nonconformity(1.0, -1.0) is None

def test_fail_closed_non_linear():
    assert mks_kernel_nonconformity(1.0, 1.0, "rbf") is None

def test_fail_closed_non_finite():
    assert mks_kernel_nonconformity(float("inf"), 1.0) is None
    assert mks_kernel_nonconformity("bad", 1.0) is None
