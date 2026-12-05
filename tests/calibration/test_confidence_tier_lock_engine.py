"""Unit and regression tests for Confidence-Tier Calibration & Drift Lock Engine."""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.calibration.confidence_tier_lock_engine import (  # noqa: E402
    CANONICAL_MARKET_FAMILIES,
    calibrate_confidence_from_model,
    fit_stratified_confidence_lock_model,
    load_and_calibrate_confidence,
)
from scripts.ops.build_confidence_tier_ledger_and_drift import (  # noqa: E402
    build_confidence_tier_ledger_and_drift,
)
from scripts.ops.compile_official_confidence_card import (  # noqa: E402
    compile_official_card_from_dossier,
)
from scripts.ops.run_post_window_settlement_and_autopsy import (  # noqa: E402
    run_post_window_settlement_and_autopsy,
)


def _assert_ascii_lf(path: Path) -> None:
    raw = path.read_bytes()
    assert b"\r" not in raw, f"CR byte found in {path}"
    assert all(b < 128 for b in raw), f"Non-ASCII byte found in {path}"


def test_monotone_pava_and_drift_lock_calibrated_vs_inverted_and_sparse() -> None:
    records: list[dict[str, object]] = []

    # 1. Well-calibrated MONEYLINE: n=120 at 0.56 (56% hits) and n=120 at 0.84 (84% hits), interleaved
    for i in range(120):
        records.append({
            "market_family": "MONEYLINE",
            "p": 0.56,
            "y": 1 if ((i * 14) % 25) < 14 else 0,  # evenly distributed 56%
        })
        records.append({
            "market_family": "MONEYLINE",
            "p": 0.84,
            "y": 1 if ((i * 21) % 25) < 21 else 0,  # evenly distributed 84%
        })

    # 2. Overconfident inverted SPREAD: claimed 0.55..0.88, hits 44% across all tiers
    for i in range(160):
        p_raw = 0.55 + 0.33 * (i % 8) / 7.0
        records.append({
            "market_family": "SPREAD",
            "p": p_raw,
            "y": 1 if (i % 9) < 4 else 0,  # 44.4%
        })

    # 3. Sparse tail TOTAL: n=60 at 0.55 (55%), only n=6 at 0.88 (100% small-sample noise)
    for i in range(60):
        records.append({
            "market_family": "TOTAL",
            "p": 0.55,
            "y": 1 if (i % 20) < 11 else 0,  # 55%
        })
    for _ in range(6):
        records.append({
            "market_family": "TOTAL",
            "p": 0.88,
            "y": 1,
        })

    model = fit_stratified_confidence_lock_model(records)
    strata = model["strata"]

    # Well-calibrated MONEYLINE unlocks >= 80
    ml_lock = strata["MONEYLINE"]["lock_policy"]
    assert ml_lock["max_allowed_confidence"] >= 80
    assert ml_lock["drift_lock_status"] == "LOCKED_CALIBRATED"
    ml_high = calibrate_confidence_from_model(0.84, "MONEYLINE", model)
    assert ml_high.locked_confidence_score >= 80
    assert ml_high.confidence_tier == "80-89"
    assert ml_high.drift_lock_status == "LOCKED_CALIBRATED"
    assert ml_high.p0_lower <= ml_high.p1_upper

    # Monotonicity check across raw probability grid
    ml_vals = [calibrate_confidence_from_model(p, "MONEYLINE", model).calibrated_p for p in (0.52, 0.56, 0.65, 0.75, 0.84)]
    assert all(ml_vals[i] <= ml_vals[i + 1] + 1e-9 for i in range(len(ml_vals) - 1))

    # Overconfident SPREAD is strictly capped and flagged CAPPED_DRIFT
    sp_lock = strata["SPREAD"]["lock_policy"]
    assert sp_lock["inversion_detected"] is True
    assert sp_lock["max_allowed_confidence"] <= 54
    assert sp_lock["drift_lock_status"] == "CAPPED_DRIFT"
    sp_high = calibrate_confidence_from_model(0.86, "SPREAD", model)
    assert sp_high.calibrated_p < 0.55
    assert sp_high.locked_confidence_score <= 54
    assert sp_high.drift_lock_status == "CAPPED_DRIFT"

    # Sparse TOTAL tail cannot unlock 80+ from n=6
    tot_lock = strata["TOTAL"]["lock_policy"]
    assert tot_lock["max_allowed_confidence"] < 80
    assert tot_lock["drift_lock_status"] == "CAPPED_SAMPLE_SUPPORT"
    tot_high = calibrate_confidence_from_model(0.88, "TOTAL", model)
    assert tot_high.locked_confidence_score < 80


def test_load_and_calibrate_confidence_fallback_when_ledger_absent(tmp_path: Path) -> None:
    missing_ledger = tmp_path / "nonexistent_ledger.json"
    dec = load_and_calibrate_confidence(0.85, "SPREAD", ledger_path=missing_ledger)
    assert dec.source == "deterministic_prior_fallback"
    assert dec.locked_confidence_score <= 64
    assert dec.confidence_str.endswith("/100")


def test_build_confidence_tier_ledger_isolated_end_to_end(tmp_path: Path) -> None:
    iso = tmp_path / "repo"
    (iso / "apps" / "web" / "__tests__" / "calibration-audit" / "evidence").mkdir(parents=True)
    (iso / "apps" / "web" / "lib" / "ledger").mkdir(parents=True)
    (iso / "docs" / "predictions" / "research" / "2026-11-23").mkdir(parents=True)
    (iso / "data" / "engine" / "settlements").mkdir(parents=True)
    (iso / "data" / "calibration").mkdir(parents=True)

    # Write minimal prod-settled CSV
    prod_p = iso / "apps" / "web" / "__tests__" / "calibration-audit" / "evidence" / "prod-settled-sample-full.csv"
    with prod_p.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "p", "y", "pick_type", "model_version", "in_play"])
        for i in range(40):
            w.writerow([f"ml_{i}", "0.62", "1" if i % 3 != 0 else "0", "MONEYLINE", "v5", "f"])
            w.writerow([f"sp_{i}", "0.84", "1" if i % 2 == 0 else "0", "SPREAD", "v5", "f"])

    # Write minimal master graded CSV
    master_p = iso / "docs" / "predictions" / "research" / "2026-11-23" / "season_2026_w1_w11_master_graded_ledger.csv"
    with master_p.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["season", "week", "slate", "source_file", "matchup", "entity", "market_family", "model_prob", "confidence", "outcome"])
        for i in range(20):
            w.writerow(["2026", "10", "S1", "master", "A@B", f"P{i}", "rec_yds", "0.65", "65", "WON" if i % 2 == 0 else "LOST"])

    # Write W13 TNF settlement fixture
    w13_p = iso / "data" / "engine" / "settlements" / "week13_tnf_kc_lar_2026-12-03_settlement.json"
    w13_p.write_text(json.dumps({
        "official_play_tickets": [
            {"pickId": "p1", "market": "SPREAD", "selection": "KC -1.5", "p_mean": 0.5429, "outcome": "WIN"},
            {"pickId": "p2", "market": "MONEYLINE", "selection": "KC ML", "p_mean": 0.5985, "outcome": "WIN"},
        ]
    }), encoding="utf-8")

    # Write pin_settled SQLite fixture
    db_p = iso / "data" / "calibration" / "overnight_pin_snaps.db"
    con = sqlite3.connect(str(db_p))
    con.execute("CREATE TABLE pin_settled (fair REAL, over_won INTEGER, stat TEXT)")
    for i in range(30):
        con.execute("INSERT INTO pin_settled VALUES (?, ?, ?)", (0.58, 1 if i % 5 < 3 else 0, "player_rec_yds"))
    con.commit()
    con.close()

    # Write verified-ledger.json with bucket sum mismatch
    vl_p = iso / "apps" / "web" / "lib" / "ledger" / "verified-ledger.json"
    vl_p.write_text(json.dumps({
        "official": {
            "wlp": {"wins": 38, "losses": 13, "pushes": 1, "settled": 52},
            "units": {"coveredPicks": 75},
            "confidenceBuckets": [{"label": "80-89", "count": 75}, {"label": "90-100", "count": 29}],
        }
    }), encoding="utf-8")

    out_ledger = tmp_path / "out" / "ledger.json"
    out_report = tmp_path / "out" / "report.md"
    out_feed = tmp_path / "out" / "feed.jsonl"

    res = build_confidence_tier_ledger_and_drift(
        repo_root=iso,
        out_ledger=out_ledger,
        out_report=out_report,
        out_feed=out_feed,
    )
    assert out_ledger.is_file()
    assert out_report.is_file()
    assert out_feed.is_file()
    _assert_ascii_lf(out_ledger)
    _assert_ascii_lf(out_report)
    _assert_ascii_lf(out_feed)

    assert res["verified_ledger_read_only_audit"]["bucket_sum_mismatch"] is True
    assert res["primary_model"]["strata"]["SPREAD"]["lock_policy"]["max_allowed_confidence"] < 80


def test_real_generated_artifacts_and_w13_tnf_settlement() -> None:
    w13_path = REPO_ROOT / "data" / "engine" / "settlements" / "week13_tnf_kc_lar_2026-12-03_settlement.json"
    ledger_path = REPO_ROOT / "data" / "calibration" / "confidence_tier_calibration_ledger.json"
    report_path = (
        REPO_ROOT
        / "docs"
        / "engine"
        / "research"
        / "2026-12-05"
        / "CONFIDENCE-TIER-EMPIRICAL-AUDIT-AND-LOCK-2026-12-05.md"
    )
    feed_path = (
        REPO_ROOT
        / "brain"
        / "feeds"
        / "2026-12-05"
        / "confidence_tier_empirical_calibration_2026_12_05.jsonl"
    )

    for p in (w13_path, ledger_path, report_path, feed_path):
        assert p.is_file(), f"Missing generated artifact: {p}"
        _assert_ascii_lf(p)

    w13 = json.loads(w13_path.read_text(encoding="ascii"))
    assert w13["final_score"]["KC"] == 17
    assert w13["final_score"]["LAR"] == 10
    assert w13["stage5_official_plays_summary"]["record"] == "4-1-0"
    assert len(w13["official_play_tickets"]) == 5

    ledger = json.loads(ledger_path.read_text(encoding="ascii"))
    assert ledger["verified_ledger_read_only_audit"]["bucket_sum_mismatch"] is True
    assert ledger["verified_ledger_read_only_audit"]["official_settled"] == 52
    assert ledger["verified_ledger_read_only_audit"]["confidence_buckets_sum"] == 125

    strata = ledger["primary_model"]["strata"]
    for fam in CANONICAL_MARKET_FAMILIES:
        assert fam in strata
        curve = strata[fam]["calibration_curve"]
        cals = [pt["calibrated_p"] for pt in curve]
        assert all(cals[i] <= cals[i + 1] + 1e-9 for i in range(len(cals) - 1))

    # Empirical real data proves SPREAD/TOTAL/MONEYLINE/PROP cannot emit 80+
    assert strata["SPREAD"]["lock_policy"]["max_allowed_confidence"] <= 59
    assert strata["TOTAL"]["lock_policy"]["max_allowed_confidence"] < 80
    assert strata["MONEYLINE"]["lock_policy"]["max_allowed_confidence"] < 80
    assert strata["PROP"]["lock_policy"]["max_allowed_confidence"] < 80

    feed_lines = [ln for ln in feed_path.read_text(encoding="ascii").splitlines() if ln.strip()]
    assert len(feed_lines) == len(CANONICAL_MARKET_FAMILIES)
    for ln in feed_lines:
        row = json.loads(ln)
        assert row["schema"] == "gse_confidence_tier_calibration_feed_v1"


def test_compile_card_and_post_window_settlement_integration(tmp_path: Path) -> None:
    dossier_p = REPO_ROOT / "data" / "engine" / "connected_workflow_dossier_chi_det_week12.json"
    card = compile_official_card_from_dossier(dossier_p, dry_run=True)
    singles = card["official_tracked_single_confidence_picks"]
    assert len(singles) == 2
    for s in singles:
        assert "calibrated_confidence" in s
        assert "confidence_tier_lock" in s
        assert int(s["calibrated_confidence"]) <= 78
        assert s["confidence"] == f"{s['calibrated_confidence']}/100"

    # Guard must still verify compiled card with new metadata fields
    out_card = tmp_path / "week12_chi_det_official_confidence_card_2026_11_26.json"
    out_card.write_text(json.dumps(card, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    guard_path = REPO_ROOT / "scripts" / "guardrails" / "connected-workflow-dossier-guard.py"
    spec = importlib.util.spec_from_file_location("guard_mod_conf_lock", guard_path)
    assert spec and spec.loader
    guard_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard_mod)
    guard_mod.verify_official_confidence_cards([out_card])

    # Non-blocking settlement refresh hook on isolated empty repo never crashes
    iso = tmp_path / "iso_settle"
    (iso / "data" / "engine").mkdir(parents=True)
    sb_path = iso / "data" / "engine" / "espn_2026_week12_scoreboard.json"
    sb_path.write_text(json.dumps({"events": []}), encoding="utf-8")
    res = run_post_window_settlement_and_autopsy(
        season=2026,
        week=12,
        window="tnf",
        scoreboard_path=sb_path,
        output_feed_path=iso / "brain" / "feeds" / "2026-12-05" / "feed.jsonl",
        repo_root=iso,
        live_refresh=False,
        fetch_boxscore=False,
        sync_grading_corpus=False,
        sync_multigrain_priors=False,
        refresh_confidence_tier_ledger=True,
    )
    assert res["status"] == "PASS"
    assert "confidence_tier_ledger_refresh" in res
    assert res["confidence_tier_ledger_refresh"]["refreshed"] is True
