"""Fail-closed tests for score_driven_elo_update.

Tests must fail closed: any invalid input yields None; valid inputs produce
finite updates consistent with the printed equations.
"""
import math
import sys
from pathlib import Path

# Allow import from the eng/ directory
sys.path.insert(0, str(Path(__file__).parent))

from score_driven_rating import score_driven_elo_update


def test_fail_closed_invalid_inputs():
    assert score_driven_elo_update(float("nan"), 1200.0, 1.0) is None
    assert score_driven_elo_update(1200.0, float("inf"), 1.0) is None
    assert score_driven_elo_update(1200.0, 1200.0, 0.5) is None  # not binary
    assert score_driven_elo_update(1200.0, 1200.0, 1.0, K=0.0) is None
    assert score_driven_elo_update(1200.0, 1200.0, 1.0, K=-1.0) is None
    assert score_driven_elo_update("1200", 1200.0, 1.0) is None


def test_equal_ratings_win_increases():
    result = score_driven_elo_update(1200.0, 1200.0, 1.0, K=16.0)
    assert result is not None
    r_a, r_b = result
    assert r_a > 1200.0
    assert r_b < 1200.0
    assert math.isclose(r_a + r_b, 2400.0, abs_tol=1e-9)  # sum conserved


def test_matches_classic_elo_direction():
    # When A is stronger and wins, small gain; when weaker and wins, large gain
    strong_win = score_driven_elo_update(1600.0, 1200.0, 1.0, K=16.0)
    weak_win = score_driven_elo_update(1200.0, 1600.0, 1.0, K=16.0)
    assert strong_win is not None and weak_win is not None
    gain_strong = strong_win[0] - 1600.0
    gain_weak = weak_win[0] - 1200.0
    assert gain_weak > gain_strong > 0


def test_zero_score_no_change():
    # Expected outcome: p=0.5 when equal, y=0.5 would be zero score but we reject non-binary.
    # For y matching expectation at extreme, score approaches 0.
    # Use y=1 when r_a >> r_b so p≈1, score≈0
    result = score_driven_elo_update(2000.0, 1000.0, 1.0, K=16.0)
    assert result is not None
    assert math.isclose(result[0], 2000.0, abs_tol=0.1)  # tiny update


if __name__ == "__main__":
    test_fail_closed_invalid_inputs()
    test_equal_ratings_win_increases()
    test_matches_classic_elo_direction()
    test_zero_score_no_change()
    print("ALL TESTS PASSED")
