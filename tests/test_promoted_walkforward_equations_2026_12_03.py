#!/usr/bin/env python3
"""Tests for promoted walk-forward equations and full corpus extraction audit."""
from __future__ import annotations

import json
from pathlib import Path

from intelligence.equations.promoted_walkforward_equations_2026_12_03 import (
    EVALUATED_EQUATION_COUNT,
    PROMOTED_EQUATION_COUNT,
    defensive_margin_suppression_prior,
    list_promoted_equation_ids,
    pythagorean_nfl_win_prior,
    shin_spread_probit_residual_probability,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
AUDIT_PATH = REPO_ROOT / "data" / "engine" / "equation_value_audit_2026_12_03.json"
FEED_PATH = REPO_ROOT / "brain" / "feeds" / "2026-12-03" / "equation_value_extraction_feed_2026_12_03.jsonl"


def test_promoted_functions_behave_sensibly() -> None:
    assert EVALUATED_EQUATION_COUNT >= 15
    assert PROMOTED_EQUATION_COUNT >= 3
    assert len(list_promoted_equation_ids()) >= 3

    p_hi = pythagorean_nfl_win_prior(28.0, 17.0)
    p_lo = pythagorean_nfl_win_prior(17.0, 28.0)
    assert 0.70 < p_hi < 0.90
    assert abs((p_hi + p_lo) - 1.0) < 1e-6

    assert defensive_margin_suppression_prior(25.0, 18.0) > 0.0
    res = shin_spread_probit_residual_probability(2.05, 1.82, 2.5)
    assert 0.50 < res["p_home_shin"] < 0.65


def test_audit_corpus_counts_and_six_families() -> None:
    assert AUDIT_PATH.is_file()
    doc = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    cs = doc["corpus_streamed"]
    assert cs["equations_master"]["rows_streamed"] >= 900000
    assert cs["situational_master"]["rows_streamed"] >= 100000
    assert cs["local_catalogs"]["arxiv_catalog_rows"] >= 60000
    assert doc["summary"]["candidates_evaluated"] >= 15
    assert len(doc["summary"]["families_covered"]) == 6
    assert doc["summary"]["killed_count"] == 0
    assert doc["summary"]["promoted_count"] >= 3
    assert FEED_PATH.is_file()
