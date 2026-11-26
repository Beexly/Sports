#!/usr/bin/env python3
"""Regression suite for GSE Intelligence Structure, 10-Check Consistency, Team Crosswalk & Closed-Loop Grader."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.audit.multi_season_walkforward_harness import TEAM_ALIASES, norm_team
from scripts.ops.audit_structure_and_consistency import run_structure_consistency_audit
from scripts.ops.gse_closed_loop_slate_grader import (
    compute_murphy_brier_decomposition,
    grade_pick_outcome,
    run_closed_loop_grading,
    update_hedge_ensemble_weights,
    verify_merkle_commitment_integrity,
)

# Import module with hyphens via importlib
import importlib.util

_WIRING_SPEC = importlib.util.spec_from_file_location(
    "wiring_integrity_guard",
    REPO_ROOT / "scripts" / "guardrails" / "wiring-integrity-guard.py",
)
assert _WIRING_SPEC and _WIRING_SPEC.loader
_WIRING_MOD = importlib.util.module_from_spec(_WIRING_SPEC)
_WIRING_SPEC.loader.exec_module(_WIRING_MOD)


def test_structure_consistency_10_checks_pass() -> None:
    audit = run_structure_consistency_audit(REPO_ROOT, write_output=False)
    assert audit["all_passed"] is True, audit
    assert audit["checks_passed"] == audit["checks_total"] == 10


def test_wiring_integrity_guard_zero_orphans() -> None:
    _WIRING_MOD.verify_repo_wiring_integrity()


def test_canonical_nfl_team_aliases() -> None:
    expected = {
        "KAN": "KC",
        "LA": "LAR",
        "LAR": "LAR",
        "WSH": "WAS",
        "JAC": "JAX",
        "LVR": "LV",
        "GBP": "GB",
        "SFO": "SF",
        "TBB": "TB",
    }
    for raw, canon in expected.items():
        assert norm_team(raw) == canon
    assert len(TEAM_ALIASES) >= 15


def test_closed_loop_merkle_verification_and_tamper_rejection() -> None:
    card_p = REPO_ROOT / "data" / "engine" / "week12_thanksgiving_calibrated_sniper_card_2026_11_26.json"
    comm_p = REPO_ROOT / "data" / "engine" / "week12_thanksgiving_merkle_commitment.json"
    card = json.loads(card_p.read_text(encoding="utf-8"))
    comm = json.loads(comm_p.read_text(encoding="utf-8"))

    res = verify_merkle_commitment_integrity(card, comm)
    assert res["verified"] is True
    assert res["committed_count"] == 2
    assert res["merkle_root"].startswith("efc819cd")

    tampered = copy.deepcopy(card)
    tampered["sniper_card"][0]["selection"] = "DET +1.5"
    with pytest.raises(ValueError, match="tamper"):
        verify_merkle_commitment_integrity(tampered, comm)


def test_grade_pick_outcomes_and_closed_loop_workflow() -> None:
    # 1. Spread WIN + Total PUSH + Prop LOSS
    g_spread = grade_pick_outcome(
        {"pickId": "s1", "market": "SPREAD", "selection": "CHI -1.5", "line": -1.5, "american_odds": -110, "units": "0.5u"},
        {"away_team": "CHI", "home_team": "DET", "away_score": 27, "home_score": 24, "status": "FINAL"},
    )
    assert g_spread["result"] == "WIN"
    assert g_spread["net_units"] == pytest.approx(0.4545, abs=1e-4)

    g_push = grade_pick_outcome(
        {"pickId": "t1", "market": "TOTAL", "selection": "OVER 48.0", "line": 48.0, "american_odds": -110, "units": "1.0u"},
        {"away_team": "PHI", "home_team": "DAL", "away_score": 28, "home_score": 20, "status": "FINAL"},
    )
    assert g_push["result"] == "PUSH"
    assert g_push["net_units"] == 0.0

    g_prop = grade_pick_outcome(
        {"pickId": "p1", "market": "PLAYER_PROP", "selection": "OVER 42.5", "line": 42.5, "american_odds": 115, "units": "0.5u"},
        {"actual_stat": 39.0, "status": "FINAL"},
    )
    assert g_prop["result"] == "LOSS"
    assert g_prop["net_units"] == -0.5

    # 2. Closed-loop grading over Thanksgiving card with simulated settled outcomes
    actuals = {
        "2026_12_CHI_DET": {"away_team": "CHI", "home_team": "DET", "away_score": 27, "home_score": 24, "status": "FINAL"},
        "2026_12_PHI_DAL": {"away_team": "PHI", "home_team": "DAL", "away_score": 20, "home_score": 27, "status": "FINAL"},
    }
    report = run_closed_loop_grading(
        actuals_by_game=actuals,
        prior_model_weights={"V61": 0.5, "V65": 0.5},
        model_brier_scores={"V61": 0.2955, "V65": 0.1855},
    )
    assert report["merkle_verification"]["verified"] is True
    assert report["summary"]["record"] == "2-0-0"
    assert report["updated_model_weights"]["V65"] > report["updated_model_weights"]["V61"]
    assert report["updated_model_weights"]["V61"] >= 0.05


def test_murphy_brier_identity_and_hedge_diversity_floor() -> None:
    probs = [0.62, 0.62, 0.41, 0.41, 0.78, 0.78]
    outcomes = [1.0, 0.0, 0.0, 1.0, 1.0, 1.0]
    m = compute_murphy_brier_decomposition(probs, outcomes, n_bins=10)
    assert abs(m["brier"] - (m["reliability"] - m["resolution"] + m["uncertainty"])) < 1e-5

    w = update_hedge_ensemble_weights({"A": 0.9, "B": 0.1}, {"A": 0.01, "B": 2.0}, eta=4.0, min_weight=0.05)
    assert w["B"] >= 0.05
    assert sum(w.values()) == pytest.approx(1.0, abs=1e-5)
