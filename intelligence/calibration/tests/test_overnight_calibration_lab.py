"""Non-mocked unit & integration tests for scripts/ops/gse_overnight_calibration_lab.py."""
from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.markets.prop_calibration_v2 import (  # noqa: E402
    KalshiBinaryCalibrator,
    SportsbookTwoWayPropCalibrator,
)
from intelligence.markets.score_dist_v2 import murphy_brier_decomposition  # noqa: E402
from scripts.ops.gse_overnight_calibration_lab import (  # noqa: E402
    capture_pinnacle_live_props,
    compute_clv_deflator,
    compute_selected_slice_ece,
    evaluate_kalshi_holdout_calibration,
    extract_espn_player_stats,
    init_overnight_db,
    ingest_on_disk_real_prop_datasets,
    probe_espn_public_scoreboards,
    run_cycle,
    size_after_calibration,
    time_holdout_split,
)


def test_time_holdout_split_preserves_chronological_order() -> None:
    shuffled_input = [
        {"game_date": "2026-11-20", "ts": 300, "player": "C"},
        {"game_date": "2026-11-10", "ts": 100, "player": "A"},
        {"game_date": "2026-11-25", "ts": 400, "player": "D"},
        {"game_date": "2026-11-15", "ts": 200, "player": "B"},
    ]
    train, test = time_holdout_split(shuffled_input, train_fraction=0.5)
    assert len(train) == 2
    assert len(test) == 2
    assert [r["game_date"] for r in train] == ["2026-11-10", "2026-11-15"]
    assert [r["game_date"] for r in test] == ["2026-11-20", "2026-11-25"]
    assert max(r["game_date"] for r in train) <= min(r["game_date"] for r in test)


def test_sportsbook_two_way_quarantine_below_1000_and_symmetry() -> None:
    cal = SportsbookTwoWayPropCalibrator(a=0.85, b=-0.42, settled_boxscore_n=400, min_settled_for_intercept=1000)
    assert cal.effective_b == 0.0
    assert cal.mode == "SYMMETRIC_TEMP_ONLY"
    pair = cal.calibrate_two_way(0.62)
    assert abs((pair["p_over"] + pair["p_under"]) - 1.0) < 1e-12

    kcal = KalshiBinaryCalibrator()
    with pytest.raises(ValueError, match="KALSHI_BINARY"):
        kcal.calibrate(0.55, market_family="SPORTSBOOK_TWO_WAY")


def test_polymarket_compliance_hold_exclusion(tmp_path: Path) -> None:
    db = sqlite3.connect(str(tmp_path / "test.db"))
    try:
        with pytest.raises(ValueError, match="compliance hold"):
            capture_pinnacle_live_props(db, sports=("polymarket",))
        with pytest.raises(ValueError, match="compliance hold"):
            probe_espn_public_scoreboards(sports=("polymarket",))
    finally:
        db.close()


def test_fractional_kelly_clv_deflator_and_murphy_identity() -> None:
    assert compute_clv_deflator(0) == 0.0
    assert compute_clv_deflator(49) == 0.0
    assert compute_clv_deflator(50) > 0.0

    zero_stake = size_after_calibration(0.60, -110, clv_sample_count=49, limit_usd=500.0, kappa=0.25)
    assert zero_stake["capped_usd"] == 0.0
    assert zero_stake["clv_deflator"] == 0.0

    pos_stake = size_after_calibration(0.60, -110, clv_sample_count=120, limit_usd=250.0, kappa=0.25)
    assert 0.0 < pos_stake["capped_usd"] <= 250.0

    with pytest.raises(ValueError, match="Fractional Kelly kappa"):
        size_after_calibration(0.60, -110, clv_sample_count=120, kappa=0.60)

    probs = [0.22, 0.45, 0.61, 0.78, 0.84, 0.35, 0.52, 0.67]
    outcomes = [0, 0, 1, 1, 1, 0, 1, 1]
    fairs = [0.25, 0.50, 0.55, 0.72, 0.78, 0.40, 0.50, 0.60]
    m = murphy_brier_decomposition(probs, outcomes)
    assert abs(m["brier"] - (m["reliability"] - m["resolution"] + m["uncertainty"])) < 1e-12
    sel = compute_selected_slice_ece(probs, outcomes, fairs)
    assert sel["selected_n"] == 5


def test_offline_selftest_end_to_end_creates_artifacts_without_mind_jsonl(tmp_path: Path) -> None:
    db_path = tmp_path / "overnight_pin_snaps.db"
    log_md = tmp_path / "overnight-calibration-lab-log.md"
    feed_jsonl = tmp_path / "2026-11-28-overnight-calibration-lab.jsonl"
    mind_path = REPO_ROOT / "brain" / "mind.jsonl"
    mind_mtime_before = mind_path.stat().st_mtime if mind_path.is_file() else None

    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "ops" / "gse_overnight_calibration_lab.py"),
            "--offline-selftest",
            "--db-path",
            str(db_path),
            "--log-md",
            str(log_md),
            "--feed-jsonl",
            str(feed_jsonl),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["track1"]["settled_n"] == 120
    assert payload["track1"]["effective_b"] == 0.0
    assert payload["track1"]["promotion_status"] == "QUARANTINED_SHADOW_BELOW_1000"
    assert payload["track1"]["polymarket_excluded"] is True
    assert payload["track2"]["glm_rated_teams"] == 32
    assert payload["track2"]["injury_shock_w_eff"] == 0.0
    assert payload["track2"]["placebo_passed"] is True

    assert db_path.is_file()
    assert log_md.with_suffix(".receipt.json").is_file()
    md_text = log_md.read_text(encoding="utf-8")
    assert "\u2014" not in md_text
    assert "\u2013" not in md_text
    assert all(ord(ch) < 128 for ch in md_text)
    assert "QUARANTINED_SHADOW_BELOW_1000" in md_text

    rows = [json.loads(line) for line in feed_jsonl.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 1
    assert rows[0]["polymarket_excluded"] is True

    if mind_mtime_before is not None:
        assert mind_path.stat().st_mtime == mind_mtime_before


def test_real_on_disk_datasets_5sport_fusion_and_strict_settled_clv(tmp_path: Path) -> None:
    db_path = tmp_path / "real_datasets.db"
    log_md = tmp_path / "real-overnight-log.md"
    feed_jsonl = tmp_path / "real-feed.jsonl"

    conn = init_overnight_db(db_path)
    try:
        ing = ingest_on_disk_real_prop_datasets(conn)
        assert ing["total_settled_in_db"] >= 6800
        assert ing["source_counts"]["firstandthirty_reception_yds_backtest_rows.csv"] > 600
        assert ing["source_counts"]["firstandthirty_rush_yds_backtest_rows.csv"] >= 14
        assert ing["pin_props_ingested"] == 2876
    finally:
        conn.close()

    kalshi_res = evaluate_kalshi_holdout_calibration()
    assert kalshi_res["total_settled_rows"] == 1200
    assert kalshi_res["settled_n"] == 573
    assert kalshi_res["untraded_null_price_skipped"] == 627
    assert kalshi_res["fitted_on_train_split"] is True
    assert kalshi_res["murphy_after_brier"] <= kalshi_res["murphy_before_brier"] + 1e-4
    assert kalshi_res["market_family"] == "KALSHI_BINARY"
    assert kalshi_res["decoupled_from_sportsbook_two_way"] is True

    report = run_cycle(
        offline_selftest=False,
        db_path=db_path,
        log_md_path=log_md,
        feed_jsonl_path=feed_jsonl,
    )
    t1 = report["track1"]
    t2 = report["track2"]
    q_meta = report["license_and_provenance_quarantine"]

    assert report["calibration_adjustments_enabled"] == "false"
    assert q_meta["COMMERCIAL_USE_BLOCKED"] is True
    assert q_meta["LEARN_AND_REASON_ONLY"] is True
    assert t1["settled_n"] >= 6800
    assert t1["train_n"] >= 4700
    assert t1["mode"] == "FULL_LOGIT_TEMP_INTERCEPT"
    assert t1["a_sb"] > 0.0
    assert t1["effective_b"] != 0.0
    expected_promo = (
        "READY_FOR_PROMOTION_REVIEW"
        if t1["oos_strictly_improved"]
        else "SHADOW_HOLD_OOS_NON_IMPROVEMENT"
    )
    assert t1["promotion_status"] == expected_promo
    assert t1["two_way_max_sum_error"] < 1e-12
    assert t1["settled_clv_sample_count_used"] == 0
    assert t1["sample_kelly"]["clv_deflator"] == 0.0
    assert t1["sample_kelly"]["capped_usd"] == 0.0

    assert t2["glm_rated_teams"] == 32
    assert t2["nfl_completed_games_used"] >= 250
    assert t2["rule_114_per_sport_isolation"] is True
    assert t2["train_devig_total_rows"] == 6504
    expected_sports = {"ncaaf", "nba", "nhl", "ncaab", "nfl"}
    assert set(t2["per_sport_calibration"].keys()) == expected_sports
    assert set(t2["per_sport_fusion"].keys()) == expected_sports
    for sp, f_info in t2["per_sport_fusion"].items():
        assert f_info["uses_vigged_implied_odds"] is False, sp
        assert f_info["elo_updated_strictly_from_moneyline_only"] is True, sp
        assert 0.0 <= f_info["fusion_final_weight"] <= 0.45, sp

    assert t2["period_train_summary"]["n_total"] == 6491
    assert t2["period_train_summary"]["is_sorted_by_close_ts"] is True
    assert t2["period_train_summary"]["fitted_on_train_split"] is True
    assert t2["clv_csv_total_rows"] == 192
    assert t2["clv_csv_settled_rows"] == 0
    assert t2["clv_deflator"] == 0.0
    assert t2["period_nonzero_clv_moves_n"] == 6195
    assert t2["pregame_pinnacle_open_close_total_n"] >= 6000
    assert t2["pregame_pinnacle_open_close_oos_n"] >= 1800
    assert t2["pregame_nfl_open_close_total_n"] >= 250
    assert t2["zero_demeaning_applied"] is True
    assert t2["leaked_signal_unshuffled_clv"] > 0.02
    assert t2["nfl_placebo_passed"] is True
    assert t2["placebo_passed"] is True
    assert t2["placebo_std_clv"] > 0.0

    md_bytes = log_md.read_bytes()
    assert all(b < 128 for b in md_bytes)
    assert log_md.with_suffix(".receipt.json").is_file()


def test_extract_espn_player_stats_parses_boxscore_correctly() -> None:
    sample_summary = {
        "boxscore": {
            "players": [
                {
                    "statistics": [
                        {
                            "name": "skaters",
                            "labels": ["G", "A", "S"],
                            "athletes": [
                                {"athlete": {"displayName": "Connor McDavid"}, "stats": ["1", "2", "5"]}
                            ],
                        }
                    ]
                }
            ]
        }
    }
    stats = extract_espn_player_stats(sample_summary)
    assert stats["connor mcdavid"]["g"] == 1.0
    assert stats["connor mcdavid"]["a"] == 2.0
    assert stats["connor mcdavid"]["s"] == 5.0
    assert stats["connor mcdavid"]["points"] == 3.0
