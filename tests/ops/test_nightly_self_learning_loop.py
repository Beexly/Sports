from pathlib import Path
import pytest

from scripts.ops.nightly_self_learning_loop import (
    evaluate_three_leg_promotion_gate,
    run_nightly_self_learning_cycle,
)


def test_three_leg_gate_rejects_overdispersed_challenger_and_promotes_all_green():
    champ = {"brier": 0.215, "clv_roi": 0.018, "iqr_coverage": 0.51}
    bad_iqr = {"brier": 0.211, "clv_roi": 0.022, "iqr_coverage": 0.66}
    rej = evaluate_three_leg_promotion_gate(champ, bad_iqr)
    assert rej["promoted"] is False
    assert "iqr" in rej["failed_legs"]

    good = {"brier": 0.206, "clv_roi": 0.031, "iqr_coverage": 0.502}
    pro = evaluate_three_leg_promotion_gate(champ, good)
    assert pro["promoted"] is True
    assert pro["failed_legs"] == []


def test_nightly_loop_stages_mind_without_touching_single_writer_brain_jsonl(tmp_path):
    repo = Path(__file__).resolve().parents[2]
    # Point output staging to tmp_path so test stays isolated while reading real repo data
    res = run_nightly_self_learning_cycle(
        repo_root=repo,
        staging_dir=tmp_path / "mind_staging",
        telemetry_out=tmp_path / "telemetry.json",
        dry_run=True,
    )
    assert res["single_writer_respected"] is True
    assert res["direct_mind_jsonl_writes"] == 0
    staged_files = list((tmp_path / "mind_staging").glob("*.jsonl"))
    assert len(staged_files) == 1
    assert (tmp_path / "telemetry.json").exists()
    assert res["promotion_gate"]["evaluated"] is True
