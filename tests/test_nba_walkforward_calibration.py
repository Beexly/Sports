"""Tests for NBA Strictly Causal Walk-Forward Calibration Suite & Model Promotion Gate Contracts.

Covers:
  1. MODEL_PROMOTION_GATE_CONTRACT.md anti-DEC-062 invariants exercised against PRODUCTION
     functions (`evaluate_paired_brier_lcb_leg1`, `evaluate_clv_non_inferiority_leg2`,
     `evaluate_nba_promotion_gate` in `scripts/calibration/run_nba_walkforward_calibration_suite.py`):
     - Identity fixed point (K == C => every d_i == 0, LCB < delta_prac, NOT_ELIGIBLE)
     - Oracle promotes Leg 1 (K = y => LCB(0.05) > delta_prac, Leg 1 passes; scoped to Leg 1)
     - Maurer-Pontil empirical-Bernstein range-width (b - a) = 2 enforcement
     - Leg 2 Welch CLV non-inferiority + zero-variance deterministic rule + row integrity rejection
  2. Strict causal timestamp monotonicity & Walsh-Joshi val_season/oos_season parameterization
  3. End-to-end execution of `run_nba_walkforward_calibration_suite` onto `tmp_path` AND
     verification of committed `multisport_walkforward_heads_2026.json` /
     `nba_walkforward_calibration_report.json` + pure 7-bit ASCII across all owned files.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.calibration.wiring_order_v2_learned_weights_and_gates import (  # noqa: E402
    evaluate_walsh_joshi_two_branch_promotion_gate,
)
from scripts.calibration.run_nba_walkforward_calibration_suite import (  # noqa: E402
    evaluate_clv_non_inferiority_leg2,
    evaluate_nba_promotion_gate,
    evaluate_paired_brier_lcb_leg1,
    run_nba_walkforward_calibration_suite,
)
from scripts.calibration.train_multisport_nhl_nba_walkforward import (  # noqa: E402
    load_causal_nba_lake_chronological_games,
    run_walkforward_nhl_and_nba_calibration,
)


def _assert_report_contract(rep: dict) -> None:
    assert rep["no_fake_data_law"] is True
    assert rep["tier"] == "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING"
    assert rep["publish_official_picks_allowed"] is False
    assert rep["model_version_flipped"] is False
    assert rep["live_pinnacle_487_closing_n"] == 0
    assert rep["required_live_pinnacle_closing_n"] == 150
    assert rep["n_oos_games"] >= 5000
    assert rep["n_oos_props"] >= 120000

    sc = rep["anti_dec_062_promotion_gate_self_check"]
    assert sc["identity_fixed_point_verdict"] == "NOT_ELIGIBLE"
    assert sc["identity_fixed_point_leg1_lcb"] < 0.0
    assert sc["oracle_leg1_passed"] is True
    assert sc["oracle_leg1_lcb"] > 0.002
    assert sc["live_clv_sample_verdict"] == "NOT_ELIGIBLE"

    gc = rep["game_calibration"]
    assert gc["strictly_causal"] is True
    assert gc["timestamp_monotonicity_violations"] == 0
    assert gc["recalibrated_metrics"]["ece_10bin"] <= 0.035
    for r_key in ("B2B", "Rested", "Altitude", "Normal", "HighSpread", "Tight"):
        assert gc["regime_heads"][r_key]["n"] > 0
    ext = gc["external_calibration_bar_reference"]
    assert ext["ref_id"] == "prx1903"
    assert ext["brier_benchmark"] == 0.2045
    assert ext["log_loss_benchmark"] == 0.5943

    pc = rep["prop_calibration"]
    assert pc["aggregate_recalibrated"]["ece_10bin"] <= 0.035
    assert 0.85 <= pc["aggregate_conformal_90_coverage"] <= 0.95
    for m_key in ("PTS", "REB", "AST", "3PM", "PRA"):
        pm = pc["per_market"][m_key]
        assert pm["n_oos"] >= 120000
        assert pm["nba_02_dimensional_law_applied"] is True
        assert pm["publish_official_picks_allowed"] is False
    for r_key in ("Starter", "Bench", "B2B", "Rested", "Altitude", "Normal", "HighSpread", "Tight"):
        assert pc["regime_heads"][r_key]["n"] > 0

    tb1 = pc["trap_blocker_1_selectivity_ledger"]
    assert [row["market"] for row in tb1[:2]] == ["REB", "PTS"]
    assert tb1[0]["selectivity_tier"] == "PRIMARY_ALPHA"
    assert tb1[1]["selectivity_tier"] == "PRIMARY_ALPHA"

    odds = rep["settled_odds_validation"]
    assert odds["train_devig_jsonl"]["present"] is True
    assert odds["train_devig_jsonl"]["n_settled"] == 1706
    assert odds["overnight_pin_snaps_validation"]["present"] is False
    assert odds["overnight_pin_snaps_validation"]["honest_empty"] == "overnight_pin_snaps.db absent on VM"


def test_model_promotion_gate_identity_fixed_point_and_oracle_leg1() -> None:
    rng = np.random.default_rng(20261202)
    n = 600
    p_true = np.clip(0.5 + 0.18 * rng.normal(size=n), 0.10, 0.90)
    y = (rng.random(n) < p_true).astype(np.float64)
    p_champ = np.clip(p_true + 0.08 * rng.normal(size=n), 0.05, 0.95)

    universe = [f"nba_ev_{i:04d}" for i in range(n)]
    champ_rows = [
        {
            "event_id": universe[i],
            "prob": float(p_champ[i]),
            "outcome": int(y[i]),
            "locked_at": "2026-11-20T23:00:00Z",
            "event_lock_at": "2026-11-21T00:00:00Z",
        }
        for i in range(n)
    ]
    oracle_rows = [
        {
            "event_id": universe[i],
            "prob": float(y[i]),
            "outcome": int(y[i]),
            "locked_at": "2026-11-20T23:00:00Z",
            "event_lock_at": "2026-11-21T00:00:00Z",
        }
        for i in range(n)
    ]

    # Passing Leg 2 CLV sample (>= 100 per side) and zero-variance CLV sample
    clv_passing = (
        [{"pick_id": f"c_{i}", "model": "champion", "clv": 0.0020 + 0.005 * float(rng.normal())} for i in range(120)]
        + [{"pick_id": f"k_{i}", "model": "challenger", "clv": 0.0035 + 0.005 * float(rng.normal())} for i in range(120)]
    )

    # Invariant #1: Identity fixed point (K == C => every d_i == 0, LCB < delta_prac, NOT_ELIGIBLE)
    id_gate = evaluate_nba_promotion_gate(
        champ_rows, champ_rows, clv_passing, registered_universe_ids=universe
    )
    assert id_gate["leg1_paired_brier_lcb"]["d_bar"] == 0.0
    assert id_gate["leg1_paired_brier_lcb"]["s_d"] == 0.0
    assert id_gate["leg1_paired_brier_lcb"]["lcb"] < 0.0
    assert id_gate["leg1_paired_brier_lcb"]["lcb"] < id_gate["leg1_paired_brier_lcb"]["delta_prac"]
    assert id_gate["leg1_paired_brier_lcb"]["leg1_pass"] is False
    assert id_gate["verdict"] == "NOT_ELIGIBLE"
    assert id_gate["eligible"] is False
    assert id_gate["model_version_flipped"] is False

    # Verify (b - a) = 2 Maurer-Pontil penalty (approx 0.0287 at n=600, delta=0.05)
    expected_penalty = 2.0 * 7.0 * math.log(2.0 / 0.05) / (3.0 * (n - 1))
    assert abs((-id_gate["leg1_paired_brier_lcb"]["lcb"]) - expected_penalty) < 1e-7

    # Invariant #2: Oracle promotes Leg 1 (K = y => Leg 1 passes, scoped to Leg 1)
    oracle_leg1 = evaluate_paired_brier_lcb_leg1(
        champ_rows, oracle_rows, registered_universe_ids=universe
    )
    assert oracle_leg1["range_width"] == 2.0
    assert oracle_leg1["lcb"] > oracle_leg1["delta_prac"]
    assert oracle_leg1["leg1_pass"] is True

    # Full gate: Oracle + empty CLV stays NOT_ELIGIBLE; Oracle + passing Leg 2 returns ELIGIBLE yet NEVER flips MODEL_VERSION
    oracle_no_clv = evaluate_nba_promotion_gate(
        champ_rows, oracle_rows, [], registered_universe_ids=universe
    )
    assert oracle_no_clv["verdict"] == "NOT_ELIGIBLE"
    oracle_full = evaluate_nba_promotion_gate(
        champ_rows, oracle_rows, clv_passing, registered_universe_ids=universe
    )
    assert oracle_full["verdict"] == "ELIGIBLE"
    assert oracle_full["model_version_flipped"] is False
    assert oracle_full["publish_official_picks_allowed"] is False

    # Sec. 3 zero-variance CLV deterministic rule + Sec. 4 row corruption / TZ / post-lock rejection
    clv_zero_var = (
        [{"pick_id": f"zc_{i}", "model": "champion", "clv": 0.002} for i in range(110)]
        + [{"pick_id": f"zk_{i}", "model": "challenger", "clv": 0.002} for i in range(110)]
    )
    zv_res = evaluate_clv_non_inferiority_leg2(clv_zero_var, epsilon_bps=5.0, min_clv_n=100)
    assert zv_res["zero_variance_rule_used"] is True
    assert zv_res["leg2_pass"] is True

    with pytest.raises(ValueError, match="ROW_CORRUPTION_ERROR"):
        evaluate_clv_non_inferiority_leg2([{"pick_id": "bad", "model": "unknown_model", "clv": 0.01}])

    with pytest.raises(ValueError, match="ROW_CORRUPTION_ERROR"):
        evaluate_paired_brier_lcb_leg1(
            [champ_rows[0], champ_rows[0]], oracle_rows, registered_universe_ids=universe
        )

    with pytest.raises(ValueError, match="PROCEDURAL_INTEGRITY_ERROR"):
        evaluate_paired_brier_lcb_leg1(
            [{"event_id": "not_in_universe", "prob": 0.5, "outcome": 1}],
            oracle_rows,
            registered_universe_ids=universe,
        )

    with pytest.raises(ValueError, match="explicit timezone"):
        evaluate_paired_brier_lcb_leg1(
            [{"event_id": universe[0], "prob": 0.5, "outcome": 1, "locked_at": "2026-11-20T23:00:00", "event_lock_at": "2026-11-21T00:00:00Z"}],
            [oracle_rows[0]],
            registered_universe_ids=universe,
        )

    with pytest.raises(ValueError, match="post-lock"):
        evaluate_paired_brier_lcb_leg1(
            [{"event_id": universe[0], "prob": 0.5, "outcome": 1, "locked_at": "2026-11-21T00:05:00Z", "event_lock_at": "2026-11-21T00:00:00Z"}],
            [oracle_rows[0]],
            registered_universe_ids=universe,
        )


def test_walsh_joshi_optional_season_kwargs_and_nba_lake_causality(tmp_path: Path) -> None:
    rng = np.random.default_rng(42026)
    seasons = np.array(([2022] * 90) + ([2023] * 90) + ([2024] * 90) + ([2025] * 90), dtype=np.int64)
    weeks = np.concatenate([np.repeat(np.arange(1, 10), 10) for _ in range(4)])
    timestamps = seasons * 100000.0 + weeks * 1000.0 + np.arange(seasons.size) * 1e-2
    X = rng.normal(size=(seasons.size, 4))
    logits = 0.65 * X[:, 0] - 0.45 * X[:, 1]
    y = (rng.random(seasons.size) < (1.0 / (1.0 + np.exp(-logits)))).astype(np.float64)
    mkt = np.full(seasons.size, 0.50, dtype=np.float64)
    dh = np.full(seasons.size, 1.91, dtype=np.float64)
    da = np.full(seasons.size, 1.91, dtype=np.float64)

    wj_custom = evaluate_walsh_joshi_two_branch_promotion_gate(
        X, ["f0", "f1", "f2", "f3"], y, mkt, dh, da, seasons, weeks, timestamps,
        val_season=2024, oos_season=2025,
    )
    assert wj_custom["strict_causal_temporal_split"]["initial_train_seasons"] == [2022, 2023]
    assert wj_custom["strict_causal_temporal_split"]["validation_and_ks_screen_season"] == 2024
    assert wj_custom["strict_causal_temporal_split"]["oos_weekly_walk_forward_season"] == 2025
    assert wj_custom["strict_causal_temporal_split"]["max_init_train_ts_lt_min_val_ts"] is True
    assert wj_custom["strict_causal_temporal_split"]["max_val_ts_lt_min_oos_ts"] is True

    no_arg_res = run_walkforward_nhl_and_nba_calibration(out_path=tmp_path / "compat.json")
    assert no_arg_res["sports"]["NBA"]["n_oos"] == 0
    assert no_arg_res["sports"]["NBA"]["eligible_for_play"] is False

    nba_games = load_causal_nba_lake_chronological_games()
    assert len(nba_games) >= 5000
    ts_seq = [float(g["tipoff_ts"]) for g in nba_games]
    assert all(ts_seq[i] <= ts_seq[i + 1] for i in range(len(ts_seq) - 1))


def test_nba_walkforward_calibration_suite_live_execution_and_artifacts(tmp_path: Path) -> None:
    # Execute production pipeline directly onto tmp_path (proves live code, not static JSON only)
    live_out = tmp_path / "nba_wf_report_live.json"
    live_rep = run_nba_walkforward_calibration_suite(out_path=live_out)
    assert live_out.is_file()
    _assert_report_contract(live_rep)

    # Also verify committed G3 artifacts + pure 7-bit ASCII across all owned files
    ms_path = REPO_ROOT / "data" / "calibration" / "multisport_walkforward_heads_2026.json"
    rep_path = REPO_ROOT / "data" / "calibration" / "nba_walkforward_calibration_report.json"
    assert ms_path.is_file(), f"Missing {ms_path}"
    assert rep_path.is_file(), f"Missing {rep_path}"

    owned_files = [
        REPO_ROOT / "intelligence" / "calibration" / "wiring_order_v2_learned_weights_and_gates.py",
        REPO_ROOT / "scripts" / "calibration" / "train_multisport_nhl_nba_walkforward.py",
        REPO_ROOT / "scripts" / "calibration" / "run_nba_walkforward_calibration_suite.py",
        REPO_ROOT / "tests" / "test_nba_walkforward_calibration.py",
        ms_path,
        rep_path,
    ]
    for fp in owned_files:
        raw = fp.read_text(encoding="utf-8")
        assert all(ord(ch) < 128 for ch in raw), f"Non-ASCII byte detected in {fp}"

    ms = json.loads(ms_path.read_text(encoding="utf-8"))
    assert ms["no_fake_data_law"] is True
    assert ms["sports"]["NHL"]["n_oos"] == 2809
    nba_ms = ms["sports"]["NBA"]
    assert nba_ms["strictly_causal"] is True
    assert nba_ms["n_oos"] >= 5000
    assert nba_ms["walkforward_brier"] < nba_ms["market_baseline_brier"]
    assert nba_ms["eligible_for_play"] is False
    assert nba_ms["has_closing_odds"] is False
    assert nba_ms["readiness"]["readiness_tier"] == "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING"
    assert nba_ms["readiness"]["publish_official_picks_allowed"] is False

    committed_rep = json.loads(rep_path.read_text(encoding="utf-8"))
    _assert_report_contract(committed_rep)
