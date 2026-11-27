"""Tests for GSE Coach-Brain v2 SFT corpus schema, purity, and guardrail floors."""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_coach_brain_v2_sft_outputs_clean_and_compliant() -> None:
    full_path = REPO_ROOT / "data/llm/gse-coach-brain-v1-sft.jsonl"
    train_path = REPO_ROOT / "data/coach-brain/coach-brain-train.jsonl"
    val_path = REPO_ROOT / "data/coach-brain/coach-brain-val.jsonl"
    manifest_path = REPO_ROOT / "data/coach-brain/coach-brain-v2-manifest.json"

    for p in (full_path, train_path, val_path, manifest_path):
        assert p.is_file(), f"Missing generated artifact: {p}"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["clarusc64_null_rows_dropped"] == 80
    assert manifest["openai_verl_strict_messages_only"] is True
    assert manifest["stale_5_2pt_purged"] is True

    counts: dict[str, int] = {}
    for label, path in (("full", full_path), ("train", train_path), ("val", val_path)):
        raw = path.read_text(encoding="utf-8")
        assert all(ord(ch) < 128 for ch in raw), f"Non-ASCII detected in {path}"
        assert "-5.2pt" not in raw, f"Stale -5.2pt prompt found in {path}"
        assert "GSE-COACH-BRAIN-V1" not in raw, f"Stale V1 prompt found in {path}"
        assert "### Coherence Verdict\\nNone" not in raw, f"Null verdict leaked into {path}"

        lines = [line for line in raw.splitlines() if line.strip()]
        counts[label] = len(lines)
        for idx, line in enumerate(lines):
            row = json.loads(line)
            assert set(row.keys()) == {"messages"}, f"Stray keys in {path}:{idx}: {list(row.keys())}"
            msgs = row["messages"]
            assert [m["role"] for m in msgs] == ["system", "user", "assistant"]
            for m in msgs:
                assert isinstance(m["content"], str) and len(m["content"].strip()) > 0
                assert "GSE-COACH-BRAIN-V2" in msgs[0]["content"]

    assert counts["full"] >= 6469
    assert counts["train"] >= 6146
    assert counts["train"] + counts["val"] == counts["full"]
