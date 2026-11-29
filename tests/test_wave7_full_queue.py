"""Pytest suite for Wave 7 Steps 1-16 (DFS, Forecasting, Ingestion, SQL DDL, Ops & Conformance)."""
from __future__ import annotations

import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.dfs.wave7_dfs_suite import (
    contest_selection_ev,
    salary_left_duplication_factor,
    step1_run_sequential_ip_and_ems,
    step2_verify_internal_gpp_claims,
    step3_cmain7_ownership_calibration,
    step4_dfs_weekly_graded_scoreboard,
    step11_projection_estimator_bakeoff,
    step16_dfs_doctrines_check,
)
from intelligence.forecasting.wave7_forecasting_suite import (
    JudgmentalAdjustmentLedger,
    combine_bates_granger,
    diebold_mariano_test,
    evaluate_forecast_and_payoff,
    rolling_origin_benchmark,
)
from intelligence.ingestion.wave7_ingestion_guard import (
    broder_shingle_jaccard,
    reddi_validate_batch,
    upsert_idempotent_jsonl,
)
from intelligence.ops.wave7_ops_reliability import compute_pcrk, pid_error_budget_step
from intelligence.ops.wave7_process_conformance import (
    CANONICAL_WEEKLY_CYCLE,
    check_trace_conformance,
    detect_pipeline_stall,
)


def test_dfs_steps_1_to_5_11_16():
    s1 = step1_run_sequential_ip_and_ems(num_lineups=3, max_overlap=4)
    assert s1["lineups_built"] == 3
    assert s1["observed_max_pairwise_overlap"] <= 4
    assert s1["ems_summary"]["ems"] > s1["ems_summary"]["mean_lineup_ev"]

    s2 = step2_verify_internal_gpp_claims()
    assert s2["td_vmr_verdict"].startswith("KILLED_OVERDISPERSED_CLAIM")
    assert s2["empirical_2026_pbp_td_vmr"] < 1.0
    assert s2["ems_2407_13438_enabled_false_confirmed"] is True

    s3 = step3_cmain7_ownership_calibration()
    assert s3["n_rows"] == 6
    assert salary_left_duplication_factor(0) > salary_left_duplication_factor(500) > salary_left_duplication_factor(1000)

    sb = step4_dfs_weekly_graded_scoreboard([140.0, 150.0], actual_scores=[190.0, 140.0])
    assert sb["status"] == "SETTLED_GRADED"
    assert sb["cash_rate"] == 1.0 and sb["top1pct_rate"] == 0.5

    cs = contest_selection_ev(field_size=10000, rake=0.15, entry_fee=20.0, paid_pct=0.20, projected_top_edge_multiplier=1.20)
    assert cs["recommend_enter"] is True

    bk = step11_projection_estimator_bakeoff()
    assert bk["n_players"] == 119

    doc = step16_dfs_doctrines_check(contest_ev_roi=0.05, lineup_variance=1.0, minutes_to_lock=30)
    assert doc["margin_gate_pass"] is True and doc["late_swap_window_active"] is True
    assert 0.0 < doc["recommended_bankroll_pct"] <= 0.05


def test_forecasting_steps_6_to_10(tmp_path):
    rng = np.random.default_rng(11)
    y = rng.integers(0, 2, size=100).astype(float)
    pm = np.clip(0.5 + 0.1 * (y - 0.5) + rng.normal(0, 0.05, 100), 0.1, 0.9)
    pb = np.full(100, 0.5)
    ev = evaluate_forecast_and_payoff(pm, pb, y)
    assert ev["brier_model"] < ev["brier_market_naive"]
    dm = diebold_mariano_test(pm - y, pb - y)
    assert "dm_stat" in dm

    bg = combine_bates_granger(np.column_stack([pm[:50], pb[:50]]), y[:50], np.column_stack([pm[50:], pb[50:]]))
    assert abs(sum(bg["weights"]) - 1.0) < 1e-3

    led = JudgmentalAdjustmentLedger(tmp_path / "ledger.jsonl")
    led.record("G1", "ML", 0.50, 0.60, "test", outcome=1.0)
    assert led.summary()["count"] == 1 and led.summary()["net_brier_improvement"] > 0

    ro = rolling_origin_benchmark([2020]*25 + [2021]*25 + [2022]*25 + [2023]*25, pm, pb, y, min_train_seasons=3)
    assert ro["has_naive_benchmark_column"] is True and ro["n_folds"] == 1


def test_ops_ingestion_sql_and_conformance_steps_12_to_15(tmp_path):
    res1 = upsert_idempotent_jsonl([{"id": "a", "val": 1}], ["id"], tmp_path / "up.jsonl")
    res2 = upsert_idempotent_jsonl([{"id": "a", "val": 1}], ["id"], tmp_path / "up.jsonl")
    assert res1["inserted"] == 1 and res2["deduped"] == 1

    assert broder_shingle_jaccard("hello world foo bar", "hello world foo baz") > 0.5
    chk = reddi_validate_batch([{"k": "v", "p": 0.5}], ["k", "p"], {"p": (0.0, 1.0)})
    assert chk["valid"] is True

    sql_txt = (ROOT / "apps/web/prisma/migrations/20261128_wave7_masters_indexes.sql").read_text(encoding="utf-8")
    assert "USING GIN" in sql_txt and "USING BRIN" in sql_txt and "USING GIST" in sql_txt

    assert compute_pcrk([0.20, 0.21, 0.205, 0.202], 0.10, 0.30)["capable_ge_1_33"] is True
    assert pid_error_budget_step(0.05, 0.02, 0.0, 0.0)["slo_breached"] is True

    assert check_trace_conformance(CANONICAL_WEEKLY_CYCLE)["conformant"] is True
    assert check_trace_conformance(["ingest", "grading"])["conformant"] is False
    assert detect_pipeline_stall("2026-11-28T00:00:00Z", "2026-11-28T02:00:00Z", max_stall_minutes=90.0)["stalled"] is True
