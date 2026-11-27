"""Unit tests for us-east-2 Bedrock Batch Inference dry-run builder and validator."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.ops.bedrock_batch_pipeline import (
    ALLOWED_BATCH_MODELS,
    build_dry_run_batch,
    format_batch_record,
    validate_batch_jsonl,
)


def test_format_and_validate_batch_records(tmp_path: Path) -> None:
    rec_haiku = format_batch_record("r1", "Grade play", model_key="claude-haiku-4-5")
    assert rec_haiku["recordId"] == "r1"
    assert rec_haiku["modelInput"]["anthropic_version"] == "bedrock-2023-05-31"

    rec_nova = format_batch_record("r2", "Grade play", model_key="nova-2-lite")
    assert rec_nova["modelInput"]["schemaVersion"] == "messages-v1"

    too_small = tmp_path / "small.jsonl"
    too_small.write_text(json.dumps(rec_haiku) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        validate_batch_jsonl(too_small)

    receipt = build_dry_run_batch(repo_root=tmp_path, model_key="claude-haiku-4-5", record_count=100)
    assert receipt["dry_run_only"] is True
    assert receipt["selected_region"] == "us-east-2"
    assert receipt["validation"]["valid"] is True
    assert receipt["validation"]["record_count"] == 100
    assert receipt["model_id"] == ALLOWED_BATCH_MODELS["claude-haiku-4-5"]
