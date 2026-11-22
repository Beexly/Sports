"""Fail-closed tests for ra_residual_score."""
from __future__ import annotations

from docs.research.engine_plan_2026_10_03.eng.grok_eq_ra_residual_score import ra_residual_score
# note: adjust import if package layout differs; self-contained check below

def _ra(predicted_rank, candidate_rank):
    from pathlib import Path
    import importlib.util
    p = Path(__file__).with_name("grok_eq_ra_residual_score.py")
    spec = importlib.util.spec_from_file_location("grok_eq_ra_residual_score", p)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod.ra_residual_score(predicted_rank, candidate_rank)


def test_happy_path():
    assert _ra(5, 3) == 2.0
    assert _ra(3, 5) == 2.0
    assert _ra(4.0, 4) == 0.0


def test_none_inputs():
    assert _ra(None, 1) is None
    assert _ra(1, None) is None
    assert _ra(None, None) is None


def test_non_numeric():
    assert _ra("a", 1) is None
    assert _ra(1, "b") is None
    assert _ra(float("nan"), 1) is None


def test_edge():
    assert _ra(0, 0) == 0.0
    assert _ra(-1, 2) == 3.0

if __name__ == "__main__":
    test_happy_path()
    test_none_inputs()
    test_non_numeric()
    test_edge()
    print("4 tests ok")
