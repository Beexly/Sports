from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

OPS_DIR = Path(__file__).resolve().parents[2] / "scripts" / "ops"
sys.path.insert(0, str(OPS_DIR))
import validate_router_config as vrc  # noqa: E402
import headroom_compress_bench as hcb  # noqa: E402


def test_repo_router_config_valid_offline():
    cfg_path = Path(__file__).resolve().parents[2] / "config" / "gse_model_router_config.yaml"
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    violations = vrc.validate(cfg, online_ids=None)
    assert violations == [], f"Unexpected router config violations: {violations}"


def test_validator_rejects_bedrock_unapproved_genie4_and_high_grounding_cap():
    cfg_path = Path(__file__).resolve().parents[2] / "config" / "gse_model_router_config.yaml"
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    cfg["guardrails"]["blocked_providers"] = []
    cfg["routes"]["genie4_manual_stress_sim"]["manual_approval_required"] = False
    cfg["routes"]["aistudio_free_search_grounding"]["hard_daily_request_cap"] = 500
    cfg["routes"]["bad_bedrock"] = {"provider": "aws-bedrock", "base_url": "https://bedrock-runtime.us-east-1.amazonaws.com"}
    violations = vrc.validate(cfg, online_ids=None)
    joined = "\n".join(violations)
    assert "aws-bedrock" in joined
    assert "alibaba-qwen4-max-free" in joined
    assert "genie-4" in joined
    assert "hard_daily_request_cap" in joined
    assert "forbidden host/provider" in joined


def test_headroom_json_compaction_saves_bytes_and_preserves_rows(tmp_path: Path):
    sample = {
        "empty": None,
        "blank": "",
        "records": [
            {"team": "CAR", "epa": 0.14, "unused": None},
            {"team": "TB", "epa": 0.08, "unused": None},
            {"team": "KC", "epa": 0.21, "unused": None},
            {"team": "DET", "epa": 0.19, "unused": None},
        ],
    }
    p = tmp_path / "sample.json"
    p.write_text(json.dumps(sample, indent=2), encoding="utf-8")
    res = hcb.benchmark_json_files([p])
    assert res["files_benchmarked"] == 1
    assert res["total_compressed_bytes"] < res["total_raw_bytes"]
    assert res["overall_reduction_pct"] > 20.0
    comp = hcb.compact_json_payload(sample)
    assert "empty" not in comp and "blank" not in comp
    rec = comp["records"]
    assert rec["_cols"] == ["epa", "team"]
    assert len(rec["_rows"]) == 4
    reconstructed = [dict(zip(rec["_cols"], r)) for r in rec["_rows"]]
    assert [x["team"] for x in reconstructed] == ["CAR", "TB", "KC", "DET"]
    assert [x["epa"] for x in reconstructed] == [0.14, 0.08, 0.21, 0.19]
