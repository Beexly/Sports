"""Tests for the Stage 5 architectural publication fitness gate."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from intelligence.kernels.architecture_fitness import evaluate_board_fitness

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def _board(age_hours: float, props: list[dict]) -> dict:
    return {
        "generated_at_utc": (NOW - timedelta(hours=age_hours)).isoformat().replace("+00:00", "Z"),
        "core_prop_evaluations": props,
    }


def test_fresh_fully_priced_passes():
    props = [{"publishAllowed": True, "final_publish": True, "has_two_sided_price": True} for _ in range(6)]
    r = evaluate_board_fitness(_board(0.5, props), now=NOW)
    assert r["passed"] is True, r
    assert r["metrics"]["priced_ratio"] == 1.0


def test_stale_board_blocked():
    props = [{"publishAllowed": True, "final_publish": True, "has_two_sided_price": True}]
    r = evaluate_board_fitness(_board(2.01, props), now=NOW)
    assert r["passed"] is False
    assert "BOARD_STALE" in r["reasons"]


def test_low_priced_ratio_blocked():
    props = [{"publishAllowed": True, "final_publish": True, "has_two_sided_price": True},
             {"publishAllowed": True, "final_publish": True, "has_two_sided_price": False}]
    r = evaluate_board_fitness(_board(0.5, props), now=NOW)
    assert r["passed"] is False
    assert "PRICED_RATIO_BELOW_FLOOR" in r["reasons"]
    assert r["metrics"]["priced_ratio"] == 0.5


def test_missing_timestamp_fail_closed():
    r = evaluate_board_fitness({"core_prop_evaluations": []}, now=NOW)
    assert r["passed"] is False
    assert "BOARD_TIMESTAMP_MISSING" in r["reasons"]


def test_no_publish_props_passes_with_no_priced_check():
    # Nothing to publish -> nothing to block; staleness still applies.
    r = evaluate_board_fitness(_board(0.5, [{"publishAllowed": False, "final_publish": False}]), now=NOW)
    assert r["passed"] is True, r
    assert r["metrics"]["props_considered"] == 1


def test_malformed_timestamp_fail_closed():
    r = evaluate_board_fitness({"generated_at_utc": "not-a-date", "core_prop_evaluations": []}, now=NOW)
    assert r["passed"] is False
    assert "BOARD_TIMESTAMP_MISSING" in r["reasons"]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
