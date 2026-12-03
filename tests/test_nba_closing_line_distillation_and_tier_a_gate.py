#!/usr/bin/env python3
"""
tests/test_nba_closing_line_distillation_and_tier_a_gate.py

Unit & integration tests for NBA Phase-2 closing-line distillation,
offset-logit walk-forward fusion, T-15m..T-1m Pinnacle 487 two-sided capture,
and fail-closed TIER_B -> TIER_A promotion gate.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.calibration.nba_closing_line_distillation_and_fusion import (
    DEFAULT_FUSION_REPORT_PATH,
    DEFAULT_MODEL_HEALTH_PATH,
    TIER_B_LABEL,
    fit_nested_walkforward_fusion,
    load_nba_devig_records,
    offset_logit_fuse,
)
from scripts.ops.capture_nba_pinnacle_closing_and_settle import (
    TIER_A_LABEL,
    capture_pinnacle_487_closing_lines,
    evaluate_tier_a_promotion_gate,
    extract_two_sided_pinnacle_487_closing_quotes,
    main as capture_cli_main,
)


def test_offset_logit_fuse_scalar_and_vector() -> None:
    assert offset_logit_fuse(0.5, 0.0, 1.0) == pytest.approx(0.5, abs=1e-9)
    assert offset_logit_fuse(0.6, 1.5, 0.0) == pytest.approx(0.6, abs=1e-9)
    assert offset_logit_fuse(0.5, 0.4, 1.0) > 0.5
    assert offset_logit_fuse(0.5, -0.4, 1.0) < 0.5

    vec = offset_logit_fuse([0.4, 0.5, 0.6], [0.2, 0.0, -0.2], 0.5)
    assert isinstance(vec, np.ndarray)
    assert vec.shape == (3,)
    assert vec[0] > 0.4
    assert vec[1] == pytest.approx(0.5, abs=1e-9)
    assert vec[2] < 0.6


def test_walkforward_fusion_beats_market_on_train_devig() -> None:
    ml_records = load_nba_devig_records(markets=["moneyline"])
    res_ml = fit_nested_walkforward_fusion(ml_records, min_train_dates=8)
    assert res_ml["strictly_causal"] is True
    assert res_ml["timestamp_monotonicity_violations"] == 0
    assert res_ml["oos_n"] > 300
    assert res_ml["fused_brier"] < res_ml["market_fair_brier"]
    assert res_ml["fused_brier"] < 0.197882

    all_records = load_nba_devig_records()
    res_all = fit_nested_walkforward_fusion(all_records, min_train_dates=8)
    assert res_all["strictly_causal"] is True
    assert res_all["fused_brier"] < res_all["market_fair_brier"]


def test_phase2_reports_exist_and_remain_tier_b() -> None:
    assert DEFAULT_FUSION_REPORT_PATH.exists()
    assert DEFAULT_MODEL_HEALTH_PATH.exists()

    report_raw = DEFAULT_FUSION_REPORT_PATH.read_text(encoding="utf-8")
    health_raw = DEFAULT_MODEL_HEALTH_PATH.read_text(encoding="utf-8")
    assert report_raw.isascii()
    assert health_raw.isascii()

    report = json.loads(report_raw)
    health = json.loads(health_raw)

    assert report["readiness_tier"] == TIER_B_LABEL
    assert report["publish_official_picks_allowed"] is False
    assert report["target_check"]["moneyline_target_passed"] is True
    assert report["target_check"]["all_nba_fused_beats_market"] is True

    assert health["readiness_tier"] == TIER_B_LABEL
    assert health["publish_official_picks_allowed"] is False
    assert health["promotion_gate"]["unlocked"] is False
    assert health["promotion_gate"]["fail_closed"] is True


def test_pinnacle_487_t15_t1_two_sided_capture_and_priority() -> None:
    now = datetime(2026, 12, 3, 23, 50, 0, tzinfo=timezone.utc)
    in_window = (now + timedelta(minutes=7)).isoformat()
    too_early = (now + timedelta(minutes=30)).isoformat()
    too_late = (now + timedelta(seconds=20)).isoformat()

    payload = {
        "source": "pinnacle_arcadia_487",
        "skipped_one_sided": 0,
        "player_props": [
            {
                "matchup_id": 101,
                "category": "Player Assists",
                "description": "Tyrese Haliburton Total Assists",
                "market_type": "total",
                "cutoff_at": in_window,
                "side_a": "over",
                "side_b": "under",
                "points_a": 9.5,
                "points_b": 9.5,
                "price_a": -110,
                "price_b": -120,
            },
            {
                "matchup_id": 101,
                "category": "Player Rebounds",
                "description": "Domantas Sabonis Total Rebounds",
                "market_type": "total",
                "cutoff_at": in_window,
                "side_a": "over",
                "side_b": "under",
                "points_a": 13.5,
                "points_b": 13.5,
                "price_a": -115,
                "price_b": -115,
            },
            {
                "matchup_id": 101,
                "category": "Player Points",
                "description": "One-sided prop must be skipped",
                "market_type": "total",
                "cutoff_at": in_window,
                "side_a": "over",
                "side_b": "under",
                "points_a": 24.5,
                "points_b": 24.5,
                "price_a": -110,
                "price_b": None,
            },
            {
                "matchup_id": 101,
                "category": "Player Points",
                "description": "Outside window T-30m",
                "market_type": "total",
                "cutoff_at": too_early,
                "side_a": "over",
                "side_b": "under",
                "points_a": 24.5,
                "points_b": 24.5,
                "price_a": -110,
                "price_b": -110,
            },
        ],
        "markets": [
            {
                "matchup_id": 101,
                "away_team": "IND",
                "home_team": "SAC",
                "market_type": "moneyline",
                "is_alternate": False,
                "cutoff_at": in_window,
                "side_a": "away",
                "side_b": "home",
                "price_a": 125,
                "price_b": -140,
            },
            {
                "matchup_id": 101,
                "away_team": "IND",
                "home_team": "SAC",
                "market_type": "spread",
                "is_alternate": False,
                "cutoff_at": too_late,
                "side_a": "away",
                "side_b": "home",
                "price_a": -108,
                "price_b": -108,
            },
        ],
    }

    captured = extract_two_sided_pinnacle_487_closing_quotes(
        payload,
        now_utc=now,
        enforce_window=True,
    )
    assert captured["player_props_captured"] == 2
    assert captured["reb_pts_priority_props_captured"] == 1
    assert captured["game_lines_captured"] == 1
    assert captured["skipped_one_sided"] == 1
    assert captured["skipped_outside_window"] == 2
    # REB/PTS priority rank 1 sorts ahead of AST rank 2
    assert captured["player_props"][0]["stat_family"] == "REB"
    assert captured["player_props"][0]["priority_rank"] == 1
    assert captured["player_props"][1]["stat_family"] == "AST"
    assert captured["player_props"][0]["pinnacle_487_priced"] is True


def test_tier_a_gate_rejects_when_n_below_150_and_requires_all_checks() -> None:
    rejected_n = evaluate_tier_a_promotion_gate(
        live_pinnacle_487_paper_n=149,
        model_brier=0.194,
        market_brier=0.200,
        mean_clv=0.015,
        walsh_joshi_two_branch_passed=True,
    )
    assert rejected_n["readiness_tier"] == TIER_B_LABEL
    assert rejected_n["publish_official_picks_allowed"] is False
    assert rejected_n["unlocked"] is False
    assert "INSUFFICIENT_LIVE_PINNACLE_487_N" in rejected_n["rejection_reasons"]

    rejected_clv = evaluate_tier_a_promotion_gate(
        live_pinnacle_487_paper_n=160,
        model_brier=0.194,
        market_brier=0.200,
        mean_clv=0.0,
        walsh_joshi_two_branch_passed=True,
    )
    assert rejected_clv["publish_official_picks_allowed"] is False
    assert "MEAN_CLV_NOT_POSITIVE" in rejected_clv["rejection_reasons"]

    rejected_wj = evaluate_tier_a_promotion_gate(
        live_pinnacle_487_paper_n=160,
        model_brier=0.194,
        market_brier=0.200,
        mean_clv=0.012,
        walsh_joshi_two_branch_passed=False,
    )
    assert rejected_wj["publish_official_picks_allowed"] is False
    assert "WALSH_JOSHI_TWO_BRANCH_NOT_PASSED" in rejected_wj["rejection_reasons"]

    unlocked = evaluate_tier_a_promotion_gate(
        live_pinnacle_487_paper_n=150,
        model_brier=0.194,
        market_brier=0.200,
        mean_clv=0.012,
        walsh_joshi_two_branch_passed=True,
    )
    assert unlocked["readiness_tier"] == TIER_A_LABEL
    assert unlocked["publish_official_picks_allowed"] is True
    assert unlocked["unlocked"] is True


def test_capture_settle_gate_cli_dry_run() -> None:
    dry_cap = capture_pinnacle_487_closing_lines(dry_run=True)
    assert dry_cap["dry_run"] is True
    assert dry_cap["reb_pts_priority_props_captured"] == 2
    assert dry_cap["game_lines_captured"] == 1

    assert capture_cli_main(["--mode", "capture", "--dry-run"]) == 0
    assert capture_cli_main(["--mode", "settle", "--dry-run"]) == 0
    assert capture_cli_main(["--mode", "gate-check", "--dry-run"]) == 0
