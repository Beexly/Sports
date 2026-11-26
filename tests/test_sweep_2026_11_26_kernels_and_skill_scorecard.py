"""Tests for 2026-11-26 AM sweep verified kernels and F3 skill evaluation scorecard."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.kernels.sweep_2026_11_26_clean_pocket_escape_rest_kernels import (
    compute_clean_pocket_cpoe_allowed,
    compute_cumulative_net_rest_differential,
    compute_qb_pocket_escape_epa,
    evaluate_matchquarters_chi_det_hypothesis,
)
from scripts.ops.skill_eval_scorecard import (
    compute_skill_scorecard,
    log_skill_invocation,
)


def test_w2_cumulative_net_rest_matches_real_2026_schedule() -> None:
    res = compute_cumulative_net_rest_differential()
    assert res["w2_claim_check"]["LAC_full_season"] == pytest.approx(-24.0)
    assert res["w2_claim_check"]["PHI_full_season"] == pytest.approx(-15.0)
    assert res["w2_claim_check"]["PHI_through_w12"] == pytest.approx(-15.0)
    matchups = {m["matchup"]: m for m in res["thanksgiving_matchups"]}
    assert set(matchups) == {"CHI@DET", "PHI@DAL", "KC@BUF"}
    assert matchups["PHI@DAL"]["cum_through_w12_home_minus_away_gap"] == pytest.approx(17.0)


def test_nflmcp_clean_pocket_cpoe_and_w1_escape_on_real_pbp() -> None:
    cpoe_res = compute_clean_pocket_cpoe_allowed()
    assert cpoe_res["team_count"] == 32
    la = cpoe_res["rams_la_verification"]
    assert la is not None
    assert la["clean_dropbacks"] > 100
    assert 0.0 < la["qb_hit_rate"] < 0.30
    assert la["clean_cpoe_allowed"] is not None

    esc_res = compute_qb_pocket_escape_epa(min_dropbacks=100)
    assert esc_res["qualified_qbs"] >= 20
    t_qbs = esc_res["thanksgiving_qbs"]
    assert t_qbs["J.Allen"] is not None
    assert t_qbs["C.Williams"] is not None
    allen = t_qbs["J.Allen"]
    assert 0.0 <= allen["escape_rate"] <= 0.25
    assert allen["escape_rate_x_epa"] == pytest.approx(
        allen["escape_rate"] * allen["mean_escape_epa"], abs=1e-4
    )


def test_f1_matchquarters_chi_det_hypothesis_hook() -> None:
    confirmed = evaluate_matchquarters_chi_det_hypothesis(
        {
            "chi_pass_epa": -0.09,
            "chi_cpoe": -2.4,
            "chi_rush_yards": 134,
            "det_rush_yards": 148,
            "combined_explosive_runs_10plus": 10,
        }
    )
    assert confirmed["verdict"] == "CONFIRMED"

    mixed = evaluate_matchquarters_chi_det_hypothesis(
        {
            "chi_pass_epa": -0.05,
            "chi_cpoe": 1.0,
            "chi_rush_yards": 75,
            "det_rush_yards": 88,
            "combined_explosive_runs_10plus": 3,
        }
    )
    assert mixed["verdict"] == "MIXED"

    refuted = evaluate_matchquarters_chi_det_hypothesis(
        {
            "chi_pass_epa": 0.24,
            "chi_cpoe": 6.1,
            "chi_rush_yards": 82,
            "det_rush_yards": 90,
            "combined_explosive_runs_10plus": 2,
        }
    )
    assert refuted["verdict"] == "REFUTED"


def test_f3_skill_eval_scorecard_wilson_ci_and_external_verification(tmp_path: Path) -> None:
    tel = tmp_path / "skill_tel.jsonl"
    for i in range(5):
        log_skill_invocation(
            skill_name="tao-setup",
            entrypoint="python scripts/ops/tao_setup_preflight.py --check",
            status="pass",
            latency_ms=120.0 + i * 10.0,
            external_proof_type="preflight",
            external_proof_passed=True,
            expected_outcome="ok",
            realized_outcome="rc=0",
            telemetry_path=tel,
        )
    log_skill_invocation(
        skill_name="unverified-skill",
        entrypoint="manual",
        status="pass",
        latency_ms=50.0,
        external_proof_type="none",
        external_proof_passed=False,
        expected_outcome="self",
        realized_outcome="self",
        telemetry_path=tel,
    )

    card = compute_skill_scorecard(tel)
    assert card["total_invocations"] == 6
    by_skill = {s["skill_name"]: s for s in card["skills"]}

    tao = by_skill["tao-setup"]
    assert tao["health_band"] == "HEALTHY"
    assert tao["external_verified_ratio"] == 1.0
    assert tao["wilson_ci_95"][0] > 0.50
    assert tao["p50_latency_ms"] == 140.0

    unv = by_skill["unverified-skill"]
    assert unv["health_band"] == "INSUFFICIENT_N"
    assert unv["external_verified_ratio"] == 0.0
    assert json.loads(json.dumps(card))["skill_count"] == 2
