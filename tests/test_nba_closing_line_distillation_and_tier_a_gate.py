#!/usr/bin/env python3
"""
tests/test_nba_closing_line_distillation_and_tier_a_gate.py

Unit & integration tests for NBA Phase-2 closing-line distillation,
offset-logit walk-forward fusion, T-15m..T-1m Pinnacle 487 two-sided capture,
free-first ESPN settlement, and fail-closed TIER_B -> TIER_A promotion gate.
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

from intelligence.nba.calibration.nba_closing_line_distillation_and_fusion import (  # noqa: E402
    CausalNbaLakeIndex,
    DEFAULT_FUSION_REPORT_PATH,
    DEFAULT_MODEL_HEALTH_PATH,
    TIER_B_LABEL,
    _compute_walsh_joshi_two_branch,
    fit_nested_walkforward_fusion,
    load_nba_devig_records,
    offset_logit_fuse,
    run_phase2_distillation_and_fusion_proof,
    score_pinnacle_487_quote_causal_prob,
    to_nba_us_slate_date,
)
from scripts.ops.capture_nba_pinnacle_closing_and_settle import (  # noqa: E402
    TIER_A_LABEL,
    capture_pinnacle_487_closing_lines,
    classify_prop_priority,
    evaluate_tier_a_promotion_gate,
    extract_two_sided_pinnacle_487_closing_quotes,
    is_in_neon_sleep_window,
    load_captured_snapshots_from_neon,
    main as capture_cli_main,
    merge_captured_snapshots,
    persist_captured_snapshots_to_neon,
    propagate_walsh_joshi_to_model_health,
    settle_nba_closing_paper_ledger,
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


def test_load_nba_devig_records_rejects_malformed_and_corrupted_hold(tmp_path: Path) -> None:
    src = tmp_path / "train_devig.jsonl"
    rows = [
        {"sport": "nba", "date": "20261015", "event": "A at B", "market": "moneyline", "side": "home", "y": 1},
        {"sport": "nba", "date": "20261015", "event": "A at B", "market": "moneyline", "side": "home", "fair": 0.55},
        {"sport": "nba", "date": "20261015", "event": "A at B", "market": "moneyline", "side": "home", "fair": 1.0, "y": 1},
        {"sport": "nba", "date": "20261015", "event": "A at B", "market": "moneyline", "side": "home", "fair": 0.0, "y": 0},
        {"sport": "nba", "date": "20261015", "event": "A at B", "market": "moneyline", "side": "home", "fair": 0.55, "y": 0.5},
        {"sport": "nba", "date": "20261015", "event": "A at B", "market": "spread", "side": "home", "fair": 0.27, "y": 0, "hold": -0.2482},
        {"sport": "nba", "date": "20261015", "event": "A at B", "market": "spread", "side": "home", "fair": 0.50, "y": 1, "hold": 0.30},
        {"sport": "nba", "date": "20261015", "event": "Raptors at Knicks", "market": "moneyline", "side": "home", "fair": 0.59, "y": 1, "hold": 0.0496},
    ]
    src.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    loaded = load_nba_devig_records(src)
    assert len(loaded) == 1
    assert loaded[0]["fair"] == 0.59


def test_walkforward_fusion_beats_market_on_train_devig() -> None:
    ml_records = load_nba_devig_records(markets=["moneyline"])
    res_ml = fit_nested_walkforward_fusion(ml_records, min_train_dates=8, include_market_splits=False)
    assert res_ml["strictly_causal"] is True
    assert res_ml["timestamp_monotonicity_violations"] == 0
    assert res_ml["oos_n"] > 300
    assert res_ml["fused_brier"] <= res_ml["market_fair_brier"]
    assert res_ml["fused_brier"] < 0.197882
    assert res_ml["fused_ece_10bin"] <= 0.035

    all_records = load_nba_devig_records()
    res_all = fit_nested_walkforward_fusion(all_records, min_train_dates=8, include_market_splits=False)
    assert res_all["strictly_causal"] is True
    assert res_all["fused_brier"] <= res_all["market_fair_brier"]
    assert res_all["fused_ece_10bin"] <= 0.035
    for mkt_name in ("moneyline", "spread", "total"):
        assert res_all["per_market"][mkt_name]["fused_brier"] <= res_all["per_market"][mkt_name]["market_fair_brier"]


def test_synthetic_walkforward_neutral_fallback_without_lake() -> None:
    rng = np.random.default_rng(7)
    synth = []
    for d in range(12):
        date_str = f"202611{10 + d:02d}"
        for g in range(6):
            p = float(np.clip(0.2 + 0.6 * rng.random(), 0.05, 0.95))
            y = float(1 if rng.random() < p else 0)
            synth.append(
                {
                    "sport": "nba",
                    "date": date_str,
                    "event": f"Synthetic{g} at Fake{g}",
                    "market": "moneyline",
                    "side": "home",
                    "fair": p,
                    "implied": min(0.99, p + 0.02),
                    "hold": 0.04,
                    "y": y,
                }
            )
    res = fit_nested_walkforward_fusion(
        synth, min_train_dates=8, include_market_splits=False, lake_dir=Path("/nonexistent/lake")
    )
    assert res["strictly_causal"] is True
    assert res["oos_n"] > 0


def test_walsh_joshi_two_branch_pass_and_fail() -> None:
    rng = np.random.default_rng(42)
    probs = np.linspace(0.02, 0.98, 2000)
    y = (rng.random(2000) < probs).astype(np.float64)
    passed = _compute_walsh_joshi_two_branch(probs, y)
    assert passed["pos_non_empty_share"] >= 0.70
    assert passed["neg_non_empty_share"] >= 0.70
    assert passed["pos_ece"] <= 0.035
    assert passed["neg_ece"] <= 0.035
    assert passed["two_branch_passed"] is True

    sparse_probs = np.full(100, 0.52)
    sparse_y = (rng.random(100) < 0.52).astype(np.float64)
    failed = _compute_walsh_joshi_two_branch(sparse_probs, sparse_y)
    assert failed["two_branch_passed"] is False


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
    assert report["target_check"]["all_nba_ece_passed"] is True
    assert report["moneyline_oos"]["mean_selected_weight"] > 0.0
    assert report["moneyline_oos"]["brier_improvement"] > 0.0
    assert report["moneyline_oos"]["fused_ece_10bin"] <= 0.035
    assert report["moneyline_oos"]["timestamp_monotonicity_violations"] == 0
    assert report["all_nba_markets_oos"]["fused_ece_10bin"] <= 0.035

    assert "reb_pts_prop_calibration" in report
    assert "reb_pts_prop_calibration" in health
    for fam in ("REB", "PTS"):
        fam_res = report["reb_pts_prop_calibration"][fam]
        assert fam_res["oos_n"] > 0
        assert fam_res["oos_ece_10bin"] <= 0.035

    assert health["readiness_tier"] == TIER_B_LABEL
    assert health["publish_official_picks_allowed"] is False
    assert health["promotion_gate"]["unlocked"] is False
    assert health["promotion_gate"]["fail_closed"] is True


def test_classify_prop_priority_pra_never_misclassifies_as_reb() -> None:
    for cat, desc in (
        ("Player PRA", "Nikola Jokic PRA"),
        ("Player Combos", "LeBron James PTS+REB+AST"),
        ("Player Props", "Jayson Tatum Points + Rebounds + Assists"),
        ("Player Combos", "Domantas Sabonis Points+Rebounds"),
        ("Player Combos", "Tyrese Haliburton Points+Assists"),
        ("Player Combos", "Josh Hart Rebounds+Assists"),
        ("Player Specials", "Nikola Jokic Double-Double"),
        ("Player Specials", "Nikola Jokic Triple-Double"),
    ):
        fam, rank = classify_prop_priority(cat, desc)
        assert fam not in ("REB", "PTS")
        assert rank == 2

    assert classify_prop_priority("Player Rebounds", "Domantas Sabonis Total Rebounds") == ("REB", 1)
    assert classify_prop_priority("Player Points", "Shai Gilgeous-Alexander Total Points") == ("PTS", 1)


def test_tipoff_anchored_closing_window_rejects_post_tipoff() -> None:
    now = datetime(2026, 12, 3, 23, 50, 0, tzinfo=timezone.utc)
    past_tipoff = (now - timedelta(minutes=2)).isoformat()
    future_cutoff = (now + timedelta(minutes=10)).isoformat()
    valid_tipoff = (now + timedelta(minutes=7)).isoformat()

    payload = {
        "source": "pinnacle_arcadia_487",
        "player_props": [
            {
                "matchup_id": 201,
                "category": "Player Rebounds",
                "description": "Post-tipoff but future cutoff_at must reject",
                "market_type": "total",
                "tipoff_utc": past_tipoff,
                "cutoff_at": future_cutoff,
                "side_a": "over",
                "side_b": "under",
                "points_a": 10.5,
                "points_b": 10.5,
                "price_a": -110,
                "price_b": -110,
            },
            {
                "matchup_id": 202,
                "category": "Player Points",
                "description": "Valid tipoff via tipoff_by_matchup",
                "market_type": "total",
                "cutoff_at": future_cutoff,
                "side_a": "over",
                "side_b": "under",
                "points_a": 25.5,
                "points_b": 25.5,
                "price_a": -112,
                "price_b": -112,
            },
        ],
        "markets": [],
    }
    captured = extract_two_sided_pinnacle_487_closing_quotes(
        payload,
        now_utc=now,
        enforce_window=True,
        tipoff_by_matchup={202: valid_tipoff},
    )
    assert captured["player_props_captured"] == 1
    assert captured["skipped_outside_window"] == 1
    prop = captured["player_props"][0]
    assert prop["tipoff_utc"] == valid_tipoff
    assert prop["cutoff_at"] == future_cutoff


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
    assert captured["player_props"][0]["stat_family"] == "REB"
    assert captured["player_props"][0]["priority_rank"] == 1
    assert captured["player_props"][1]["stat_family"] == "AST"
    assert captured["player_props"][0]["pinnacle_487_priced"] is True
    for q in captured["player_props"] + captured["game_lines"]:
        assert q["p_model"] is not None
        assert 0.0 < float(q["p_model"]) < 1.0
        assert "delta_logit" in q
        assert "causal_feature_version" in q

    scored = score_pinnacle_487_quote_causal_prob(
        {
            "date": "2026-12-03",
            "away_team": "BOS",
            "home_team": "DEN",
            "market_type": "moneyline",
            "side_a": "home",
            "fair_prob_a": 0.56,
        }
    )
    assert 0.02 <= scored["p_model"] <= 0.98
    assert np.isfinite(scored["delta_logit"])


def test_real_espn_settlement_and_date_isolation(tmp_path: Path) -> None:
    feeds_dir = tmp_path / "feeds"
    old_dir = feeds_dir / "2026-12-01"
    old_dir.mkdir(parents=True)
    (old_dir / "nba_pinnacle_487_closing_settled.jsonl").write_text(
        json.dumps({"pinnacle_487_priced": True, "p_model": 0.6, "p_market_close": 0.55, "y": 1.0, "clv": 0.05}) + "\n",
        encoding="utf-8",
    )

    captured_payload = {
        "game_lines": [
            {
                "market_group": "game_line",
                "stat_family": "MONEYLINE",
                "away_team": "BOS",
                "home_team": "DEN",
                "market_type": "moneyline",
                "side_a": "home",
                "side_b": "away",
                "fair_prob_a": 0.55,
                "p_model": 0.60,
                "pinnacle_487_priced": True,
            },
            {
                "market_group": "game_line",
                "stat_family": "SPREAD",
                "away_team": "BOS",
                "home_team": "DEN",
                "market_type": "spread",
                "side_a": "home",
                "side_b": "away",
                "points_a": -5.0,
                "fair_prob_a": 0.50,
                "pinnacle_487_priced": True,
            },
            {
                "market_group": "game_line",
                "stat_family": "TOTAL",
                "away_team": "BOS",
                "home_team": "DEN",
                "market_type": "total",
                "side_a": "over",
                "side_b": "under",
                "points_a": 220.5,
                "fair_prob_a": 0.52,
                "pinnacle_487_priced": True,
            },
        ],
        "player_props": [
            {
                "market_group": "player_prop",
                "stat_family": "PTS",
                "is_reb_or_pts_priority": True,
                "away_team": "BOS",
                "home_team": "DEN",
                "description": "Nikola Jokic Total Points",
                "side_a": "over",
                "points_a": 27.5,
                "fair_prob_a": 0.54,
                "p_model": 0.58,
                "pinnacle_487_priced": True,
            },
            {
                "market_group": "player_prop",
                "stat_family": "PRA",
                "is_reb_or_pts_priority": False,
                "away_team": "BOS",
                "home_team": "DEN",
                "description": "Nikola Jokic PRA",
                "side_a": "over",
                "points_a": 49.5,
                "fair_prob_a": 0.51,
                "pinnacle_487_priced": True,
            },
        ],
    }
    espn_sb = {
        "events": [
            {
                "event_id": "401700001",
                "away_team": "BOS",
                "home_team": "DEN",
                "away_score": "110",
                "home_score": "115",
                "status_state": "post",
                "status_detail": "Final",
            }
        ]
    }
    espn_boxes = {
        "401700001": {
            "Nikola Jokic": {"PTS": 30, "REB": 12, "AST": 10, "3PM": 2},
        }
    }

    res = settle_nba_closing_paper_ledger(
        settlement_date="2026-12-02",
        feeds_dir=feeds_dir,
        captured_payload=captured_payload,
        espn_scoreboard=espn_sb,
        espn_boxscores=espn_boxes,
    )
    # Spread -5.0 with 115-110 = 5 margin is a push and must be skipped -> 4 settled
    assert res["settled_pinnacle_487_n"] == 4
    ml_rec = next(r for r in res["settled_records"] if r["market_type"] == "moneyline")
    assert ml_rec["y"] == 1.0
    assert ml_rec["clv"] == pytest.approx(0.05, abs=1e-6)
    tot_rec = next(r for r in res["settled_records"] if r["market_type"] == "total")
    assert tot_rec["y"] == 1.0
    pra_rec = next(r for r in res["settled_records"] if r["stat_family"] == "PRA")
    assert pra_rec["y"] == 1.0

    # Date isolation: reading 2026-12-02 does not include 2026-12-01
    iso_only = settle_nba_closing_paper_ledger(settlement_date="2026-12-02", feeds_dir=feeds_dir, aggregate_all=False)
    assert iso_only["settled_pinnacle_487_n"] == 4

    # aggregate_all=True includes both dates (4 + 1 = 5)
    agg = settle_nba_closing_paper_ledger(settlement_date="2026-12-02", feeds_dir=feeds_dir, aggregate_all=True)
    assert agg["settled_pinnacle_487_n"] == 5


def test_live_gate_propagation_into_model_health(tmp_path: Path) -> None:
    rng = np.random.default_rng(123)
    probs = np.linspace(0.03, 0.97, 200)
    ys = (rng.random(200) < probs).astype(np.float64)
    records_lt = [
        {
            "pinnacle_487_priced": True,
            "p_model": float(probs[i]),
            "p_market_close": float(np.clip(probs[i] - 0.02, 0.02, 0.98)),
            "y": float(ys[i]),
            "clv": 0.01,
        }
        for i in range(40)
    ]
    out_lt = run_phase2_distillation_and_fusion_proof(
        write_outputs=False,
        live_settled_records=records_lt,
    )
    assert out_lt["health"]["promotion_gate"]["live_pinnacle_487_paper_n"] == 40
    assert out_lt["health"]["promotion_gate"]["unlocked"] is False
    assert out_lt["health"]["readiness_tier"] == TIER_B_LABEL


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


def test_neon_sleep_window_guard_and_unset_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    sleep_dt = datetime(2026, 12, 3, 9, 15, 0, tzinfo=timezone.utc)
    awake_dt = datetime(2026, 12, 3, 23, 50, 0, tzinfo=timezone.utc)
    assert is_in_neon_sleep_window(sleep_dt) is True
    assert is_in_neon_sleep_window(datetime(2026, 12, 3, 8, 30, 0, tzinfo=timezone.utc)) is True
    assert is_in_neon_sleep_window(datetime(2026, 12, 3, 12, 30, 0, tzinfo=timezone.utc)) is False
    assert is_in_neon_sleep_window(awake_dt) is False

    sample_payload = {
        "dry_run": False,
        "player_props": [
            {
                "market_group": "player_prop",
                "stat_family": "PTS",
                "matchup_id": 999,
                "away_team": "BOS",
                "home_team": "DEN",
                "description": "Nikola Jokic Total Points",
                "side_a": "over",
                "points_a": 27.5,
                "price_a": -110,
                "price_b": -110,
                "fair_prob_a": 0.5,
                "pinnacle_487_priced": True,
                "tipoff_utc": awake_dt.isoformat(),
            }
        ],
        "game_lines": [],
    }
    res_sleep = persist_captured_snapshots_to_neon(
        sample_payload, now_utc=sleep_dt, database_url="postgresql://fake:fake@localhost/db"
    )
    assert res_sleep["persisted"] == 0
    assert res_sleep["skipped_reason"] == "NEON_SLEEP_WINDOW"

    load_sleep = load_captured_snapshots_from_neon(
        "2026-12-03", now_utc=sleep_dt, database_url="postgresql://fake:fake@localhost/db"
    )
    assert load_sleep["player_props"] == []
    assert load_sleep["skipped_reason"] == "NEON_SLEEP_WINDOW"

    monkeypatch.delenv("DATABASE_URL", raising=False)
    res_unset = persist_captured_snapshots_to_neon(sample_payload, now_utc=awake_dt)
    assert res_unset["persisted"] == 0
    assert res_unset["skipped_reason"] == "DATABASE_URL_UNSET"

    load_unset = load_captured_snapshots_from_neon("2026-12-03", now_utc=awake_dt)
    assert load_unset["player_props"] == []
    assert load_unset["game_lines"] == []
    assert load_unset["skipped_reason"] == "DATABASE_URL_UNSET"


def test_merge_captured_snapshots_across_artifacts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    art1 = tmp_path / "artifacts" / "101"
    art2 = tmp_path / "artifacts" / "102"
    art1.mkdir(parents=True)
    art2.mkdir(parents=True)
    tip = "2026-12-03T01:00:00+00:00"  # 2026-12-02 US/Eastern slateDate
    p1 = {
        "dry_run": False,
        "captured_at_utc": "2026-12-03T00:50:00+00:00",
        "player_props": [
            {
                "market_group": "player_prop",
                "stat_family": "REB",
                "matchup_id": 501,
                "away_team": "BOS",
                "home_team": "DEN",
                "description": "Nikola Jokic Total Rebounds",
                "side_a": "over",
                "points_a": 12.5,
                "fair_prob_a": 0.52,
                "pinnacle_487_priced": True,
                "tipoff_utc": tip,
            }
        ],
        "game_lines": [],
    }
    p2 = {
        "dry_run": False,
        "captured_at_utc": "2026-12-03T00:55:00+00:00",
        "player_props": p1["player_props"],
        "game_lines": [
            {
                "market_group": "game_line",
                "stat_family": "MONEYLINE",
                "matchup_id": 501,
                "away_team": "BOS",
                "home_team": "DEN",
                "market_type": "moneyline",
                "side_a": "home",
                "side_b": "away",
                "fair_prob_a": 0.58,
                "pinnacle_487_priced": True,
                "tipoff_utc": tip,
            }
        ],
    }
    (art1 / "nba_pinnacle_487_closing_latest.json").write_text(json.dumps(p1), encoding="utf-8")
    (art2 / "nba_pinnacle_487_closing_latest.json").write_text(json.dumps(p2), encoding="utf-8")

    merged = merge_captured_snapshots(
        "2026-12-02",
        captures_dir=tmp_path,
        now_utc=datetime(2026, 12, 3, 7, 25, 0, tzinfo=timezone.utc),
    )
    assert len(merged["player_props"]) == 1
    assert len(merged["game_lines"]) == 1


def test_orthogonal_causal_features_and_strict_cutoff() -> None:
    idx = CausalNbaLakeIndex()
    row_early = {
        "date": "20261120",
        "event": "Boston Celtics at Denver Nuggets",
        "market": "moneyline",
        "side": "home",
        "fair": 0.55,
    }
    orth_early = idx.get_orthogonal_features(row_early)
    for key in (
        "fatigue_3in4_delta",
        "b2b_delta",
        "rest_days_delta",
        "ref_pace_prior",
        "ref_foul_prior",
        "spatial_net_delta",
    ):
        assert key in orth_early
        assert np.isfinite(orth_early[key])
    # Ref EB cutoff is 2026-12-02, so on 2026-11-20 arena_pace_bias must NOT be blended
    assert orth_early["ref_pace_prior"] == 0.0

    # Neutral fallback when lake_dir and nba_data_dir are nonexistent
    empty_idx = CausalNbaLakeIndex(
        lake_dir=Path("/nonexistent/lake"),
        nba_data_dir=Path("/nonexistent/nba"),
    )
    orth_empty = empty_idx.get_orthogonal_features(row_early)
    assert orth_empty["fatigue_3in4_delta"] == 0.0
    assert orth_empty["ref_pace_prior"] == 0.0
    assert orth_empty["spatial_net_delta"] == 0.0


def test_under_sign_not_double_negated_and_pace_monotone() -> None:
    idx = CausalNbaLakeIndex(
        lake_dir=Path("/nonexistent/lake"),
        nba_data_dir=Path("/nonexistent/nba"),
    )
    fast_state = {
        "elo": 1520.0,
        "net_rating": 2.0,
        "pace": 106.0,
        "foul_rate": 21.0,
        "spatial_net": 1.0,
    }
    idx.team_dates["IND"] = ["2026-12-01"]
    idx.team_states["IND"] = [dict(fast_state)]
    idx.team_dates["ATL"] = ["2026-12-01"]
    idx.team_states["ATL"] = [dict(fast_state)]

    over_res = score_pinnacle_487_quote_causal_prob(
        {
            "date": "2026-12-03",
            "away_team": "IND",
            "home_team": "ATL",
            "market_type": "total",
            "side_a": "over",
            "fair_prob_a": 0.52,
        },
        lake_index=idx,
    )
    under_res = score_pinnacle_487_quote_causal_prob(
        {
            "date": "2026-12-03",
            "away_team": "IND",
            "home_team": "ATL",
            "market_type": "total",
            "side_a": "under",
            "fair_prob_a": 0.48,
        },
        lake_index=idx,
    )
    assert over_res["delta_logit"] > 0.0
    assert under_res["delta_logit"] == pytest.approx(-over_res["delta_logit"], abs=1e-6)
    assert over_res["p_model"] > 0.52
    assert under_res["p_model"] < 0.48
    assert over_res["p_model"] + under_res["p_model"] == pytest.approx(1.0, abs=1e-5)


def test_to_nba_us_slate_date_eliminates_post_midnight_utc_leak() -> None:
    assert to_nba_us_slate_date("2026-12-04T00:30:00Z") == "2026-12-03"
    assert to_nba_us_slate_date("2026-12-04T03:30:00+00:00") == "2026-12-03"
    assert to_nba_us_slate_date("2026-12-03T18:00:00Z") == "2026-12-03"
    assert to_nba_us_slate_date("2026-12-04T09:00:00Z") == "2026-12-04"

    idx = CausalNbaLakeIndex(
        lake_dir=Path("/nonexistent/lake"),
        nba_data_dir=Path("/nonexistent/nba"),
    )
    st = {"elo": 1500.0, "net_rating": 0.0, "pace": 98.0, "foul_rate": 20.0, "spatial_net": 0.0}
    idx.team_dates["BOS"] = ["2026-12-02"]
    idx.team_states["BOS"] = [dict(st)]
    idx.team_dates["DEN"] = ["2026-11-30"]
    idx.team_states["DEN"] = [dict(st)]

    # Game at 2026-12-04T01:00:00Z is 2026-12-03 US slate -> BOS is on B2B (1 day rest)
    res = score_pinnacle_487_quote_causal_prob(
        {
            "tipoff_utc": "2026-12-04T01:00:00Z",
            "away_team": "BOS",
            "home_team": "DEN",
            "market_type": "moneyline",
            "side_a": "home",
            "fair_prob_a": 0.50,
        },
        lake_index=idx,
    )
    assert res["delta_logit"] > 0.0


def test_fitted_ridge_beta_and_zero_weight_honored() -> None:
    idx = CausalNbaLakeIndex(
        lake_dir=Path("/nonexistent/lake"),
        nba_data_dir=Path("/nonexistent/nba"),
    )
    idx.team_dates["BOS"] = ["2026-12-01"]
    idx.team_states["BOS"] = [
        {"elo": 1450.0, "net_rating": -2.0, "pace": 98.0, "foul_rate": 20.0, "spatial_net": 0.0}
    ]
    idx.team_dates["DEN"] = ["2026-12-01"]
    idx.team_states["DEN"] = [
        {"elo": 1600.0, "net_rating": 5.0, "pace": 98.0, "foul_rate": 20.0, "spatial_net": 0.0}
    ]
    quote = {
        "date": "2026-12-03",
        "away_team": "BOS",
        "home_team": "DEN",
        "market_type": "moneyline",
        "side_a": "home",
        "fair_prob_a": 0.55,
    }
    res_zero_ridge = score_pinnacle_487_quote_causal_prob(
        quote,
        lake_index=idx,
        model_health={
            "fitted_ridge_params": {
                "moneyline": {
                    "cols": [1, 2],
                    "beta": [0.5, 0.3],
                    "mu": [0.0, 0.0],
                    "sd": [1.0, 1.0],
                    "weight": 0.0,
                    "temperature": 1.0,
                }
            }
        },
    )
    assert res_zero_ridge["weight"] == 0.0
    assert res_zero_ridge["p_model"] == pytest.approx(0.55, abs=1e-6)

    res_zero_promo = score_pinnacle_487_quote_causal_prob(
        quote,
        lake_index=idx,
        model_health={"promotion_gate": {"mean_selected_weight_ml": 0.0}},
    )
    assert res_zero_promo["weight"] == 0.0
    assert res_zero_promo["p_model"] == pytest.approx(0.55, abs=1e-6)

    res_nonzero_ridge = score_pinnacle_487_quote_causal_prob(
        quote,
        lake_index=idx,
        model_health={
            "fitted_ridge_params": {
                "moneyline": {
                    "cols": [1, 2],
                    "beta": [0.5, 0.3],
                    "mu": [0.0, 0.0],
                    "sd": [1.0, 1.0],
                    "weight": 0.20,
                    "temperature": 1.0,
                }
            }
        },
    )
    assert res_nonzero_ridge["weight"] == pytest.approx(0.20, abs=1e-6)
    assert res_nonzero_ridge["p_model"] > 0.55


def test_player_prop_matchup_parent_join_and_empirical_nb_scoring() -> None:
    now = datetime(2026, 12, 3, 23, 50, 0, tzinfo=timezone.utc)
    in_window = (now + timedelta(minutes=8)).isoformat()
    payload = {
        "source": "pinnacle_arcadia_487",
        "matchups": [
            {
                "id": 777000,
                "participants": [
                    {"alignment": "away", "name": "Boston Celtics"},
                    {"alignment": "home", "name": "Denver Nuggets"},
                ],
                "startTime": in_window,
            },
            {
                "id": 777001,
                "parentId": 777000,
                "startTime": in_window,
            },
        ],
        "player_props": [
            {
                "matchup_id": 777001,
                "category": "Player Rebounds",
                "description": "Nikola Jokic Total Rebounds",
                "market_type": "total",
                "cutoff_at": in_window,
                "side_a": "over",
                "side_b": "under",
                "points_a": 10.5,
                "points_b": 10.5,
                "price_a": -110,
                "price_b": -110,
            }
        ],
        "markets": [
            {
                "matchup_id": 777000,
                "away_team": "BOS",
                "home_team": "DEN",
                "market_type": "moneyline",
                "is_alternate": False,
                "cutoff_at": in_window,
                "side_a": "away",
                "side_b": "home",
                "price_a": 120,
                "price_b": -135,
            }
        ],
    }
    l10_players = {
        "nikola jokic": {
            "games": [
                {"game_date": f"2026-11-{10 + i:02d}", "REB": 14 + (i % 3), "PTS": 30}
                for i in range(10)
            ]
        }
    }
    dossier_stats = {
        "nikola jokic": {"reb_mean": 13.5, "reb_sd": 3.2, "pts_mean": 29.0, "pts_sd": 6.0}
    }
    captured = extract_two_sided_pinnacle_487_closing_quotes(
        payload,
        now_utc=now,
        enforce_window=True,
        l10_players=l10_players,
        dossier_stats=dossier_stats,
    )
    assert captured["player_props_captured"] == 1
    prop = captured["player_props"][0]
    assert prop["away_team"] == "BOS"
    assert prop["home_team"] == "DEN"
    assert prop["tipoff_utc"] == in_window
    assert prop["p_model"] is not None
    assert prop["p_model"] != prop["fair_prob_a"]
    assert prop["p_model"] > prop["fair_prob_a"]


def test_propagate_walsh_joshi_to_model_health_keeps_tier_b(tmp_path: Path) -> None:
    health_file = tmp_path / "nba_model_health.json"
    rng = np.random.default_rng(99)
    probs = np.linspace(0.05, 0.95, 80)
    ys = (rng.random(80) < probs).astype(np.float64)
    records = [
        {
            "stat_family": "REB" if i % 2 == 0 else "PTS",
            "p_model": float(probs[i]),
            "y": float(ys[i]),
        }
        for i in range(80)
    ]
    out = propagate_walsh_joshi_to_model_health(records, health_path=health_file)
    assert health_file.exists()
    assert out["readiness_tier"] == TIER_B_LABEL
    assert out["publish_official_picks_allowed"] is False
    wj = out["walsh_joshi_occupancy"]
    assert "two_branch_passed" in wj
    assert "reb_slice" in wj
    assert "pts_slice" in wj
    assert wj["reb_slice"]["n_samples"] == 40
    assert wj["pts_slice"]["n_samples"] == 40


def test_parse_pinnacle_nba_payload_attaches_parent_teams_start_time_and_matchups() -> None:
    from intelligence.nba.nba_live_feeds import parse_pinnacle_nba_payload

    matchups_raw = [
        {
            "id": 1001,
            "type": "matchup",
            "startTime": "2026-12-05T01:00:00Z",
            "participants": [
                {"id": 1, "name": "Boston Celtics", "alignment": "away"},
                {"id": 2, "name": "Denver Nuggets", "alignment": "home"},
            ],
        },
        {
            "id": 2001,
            "parentId": 1001,
            "type": "special",
            "special": {"category": "Player Rebounds", "description": "Nikola Jokic Total Rebounds"},
            "participants": [],
        },
    ]
    markets_raw = [
        {
            "matchupId": 2001,
            "type": "total",
            "period": 0,
            "cutoffAt": "2026-12-05T01:00:00Z",
            "prices": [
                {"designation": "over", "points": 12.5, "price": -115},
                {"designation": "under", "points": 12.5, "price": -105},
            ],
        }
    ]
    parsed = parse_pinnacle_nba_payload(matchups_raw, markets_raw)
    assert len(parsed["player_props"]) == 1
    prop = parsed["player_props"][0]
    assert prop["parent_id"] == 1001
    assert prop["away_team"] == "BOS"
    assert prop["home_team"] == "DEN"
    assert prop["start_time"] == "2026-12-05T01:00:00Z"
    assert isinstance(parsed["matchups"], list)
    assert len(parsed["matchups"]) == 2
    by_id = {m["id"]: m for m in parsed["matchups"]}
    assert by_id[2001]["parent_id"] == 1001
    assert by_id[2001]["away_team"] == "BOS"
    assert by_id[2001]["home_team"] == "DEN"


def test_score_pinnacle_487_applies_ridge_temperature_and_isolates_prop_total() -> None:
    fake_health = {
        "fitted_ridge_params": {
            "moneyline": {
                "cols": [0],
                "beta": [0.0],
                "mu": [0.0],
                "sd": [1.0],
                "weight": 0.15,
                "temperature": 0.5,
            },
            "total": {
                "cols": [0],
                "beta": [0.0],
                "mu": [0.0],
                "sd": [1.0],
                "weight": 0.0,
                "temperature": 1.0,
            },
        },
        "promotion_gate": {"mean_selected_weight_ml": 0.10},
    }
    # Game moneyline quote must apply temperature=0.5 (compresses logit(0.70) by 0.5).
    ml_res = score_pinnacle_487_quote_causal_prob(
        {
            "date": "2026-12-03T00:00:00Z",
            "away_team": "BOS",
            "home_team": "DEN",
            "market_type": "moneyline",
            "side_a": "home",
            "fair_prob_a": 0.70,
        },
        lake_index=CausalNbaLakeIndex(lake_dir=Path("/nonexistent/lake")),
        model_health=fake_health,
    )
    assert ml_res["p_model"] == pytest.approx(
        float(offset_logit_fuse(0.70, 0.0, weight=0.15, temperature=0.5)), abs=1e-5
    )
    assert ml_res["p_model"] < 0.70

    # Player-prop with market_type == "total" must NOT match game "total" ridge weight=0.0.
    prop_res = score_pinnacle_487_quote_causal_prob(
        {
            "date": "2026-12-03T00:00:00Z",
            "away_team": "BOS",
            "home_team": "DEN",
            "market_type": "total",
            "stat_family": "REB",
            "category": "Player Rebounds",
            "description": "Nikola Jokic Total Rebounds",
            "side_a": "over",
            "fair_prob_a": 0.55,
        },
        lake_index=CausalNbaLakeIndex(lake_dir=Path("/nonexistent/lake")),
        model_health=fake_health,
    )
    assert prop_res["weight"] > 0.0


def test_causal_lake_index_uses_us_slate_date_and_health_json_has_ridge_and_wj() -> None:
    idx = CausalNbaLakeIndex(lake_dir=Path("/nonexistent/lake"))
    # Seed synthetic team_states so 2026-12-02 game lookup only sees < 2026-12-02.
    idx.team_dates["BOS"] = ["2026-12-01", "2026-12-02"]
    idx.team_states["BOS"] = [
        {"elo": 1520.0, "net_rating": 3.0, "pace": 99.0, "foul_rate": 20.0, "spatial_net": 1.0},
        {"elo": 1600.0, "net_rating": 12.0, "pace": 105.0, "foul_rate": 22.0, "spatial_net": 5.0},
    ]
    idx.team_dates["DEN"] = ["2026-12-01"]
    idx.team_states["DEN"] = [
        {"elo": 1500.0, "net_rating": 1.0, "pace": 98.0, "foul_rate": 19.0, "spatial_net": 0.5},
    ]
    # 2026-12-03T00:00:00Z is 2026-12-02 US slate date -> strictly causal (< 2026-12-02)
    # must use 2026-12-01 state (elo=1520), NOT 2026-12-02 state (elo=1600).
    orth = idx.get_orthogonal_features(
        {"date": "2026-12-03T00:00:00Z", "away_team": "BOS", "home_team": "DEN", "side": "home"}
    )
    assert orth["elo_delta"] == pytest.approx((1500.0 - 1520.0) / 400.0, abs=1e-6)

    health = json.loads(DEFAULT_MODEL_HEALTH_PATH.read_text(encoding="utf-8"))
    assert health["readiness_tier"] == TIER_B_LABEL
    assert health["publish_official_picks_allowed"] is False
    assert "fitted_ridge_params" in health and isinstance(health["fitted_ridge_params"], dict)
    assert "walsh_joshi_occupancy" in health and isinstance(health["walsh_joshi_occupancy"], dict)


