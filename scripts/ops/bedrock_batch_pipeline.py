#!/usr/bin/env python3
"""Bedrock Batch Inference pipeline builder and validator for AWS us-east-2.

Targets GSE AWS project 034220092205 in selected Region us-east-2 (Ohio).
Enforces AWS Service Quotas for Bedrock Batch Inference:
  - Minimum 100 records per job
  - Maximum 100,000 records per input file
  - Maximum 1.0 GB per input file
  - Uses quota-safe inference profiles (Claude Haiku 4.5 / Nova 2 Lite) at 50% batch discount.

Default --dry-run executes locally at $0 with zero AWS/S3 mutations.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]

ALLOWED_BATCH_MODELS: dict[str, str] = {
    "claude-haiku-4-5": "us.anthropic.claude-haiku-4-5-20251001-v1:0",
    "nova-2-lite": "us.amazon.nova-2-lite-v1:0",
}

MIN_BATCH_RECORDS = 100
MAX_BATCH_RECORDS = 100_000
MAX_INPUT_BYTES = 1_000_000_000
TARGET_REGION = "us-east-2"
TARGET_BUCKET = "gse-bedrock-batch-034220092205-use2"


def _to_ascii(text: Any) -> str:
    return unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode("ascii").strip()


def format_batch_record(
    record_id: str,
    prompt_text: str,
    model_key: str = "claude-haiku-4-5",
    *,
    system_text: str = "You are a concise GSE NFL post-game and corpus verification analyst. Return strict JSON.",
    max_tokens: int = 256,
) -> dict[str, Any]:
    if model_key not in ALLOWED_BATCH_MODELS:
        raise ValueError(f"Unsupported model_key={model_key}; choose from {sorted(ALLOWED_BATCH_MODELS)}")
    rid = _to_ascii(record_id)[:64]
    prompt_clean = _to_ascii(prompt_text)
    sys_clean = _to_ascii(system_text)

    if model_key.startswith("claude"):
        model_input: dict[str, Any] = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": int(max_tokens),
            "temperature": 0,
            "system": sys_clean,
            "messages": [{"role": "user", "content": [{"type": "text", "text": prompt_clean}]}],
        }
    else:
        model_input = {
            "schemaVersion": "messages-v1",
            "system": [{"text": sys_clean}],
            "messages": [{"role": "user", "content": [{"text": prompt_clean}]}],
            "inferenceConfig": {"maxTokens": int(max_tokens), "temperature": 0.0},
        }
    return {"recordId": rid, "modelInput": model_input}


def validate_batch_jsonl(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    if not all(ord(c) < 128 for c in raw):
        raise ValueError(f"Batch file {path} contains non-ASCII characters.")
    size_bytes = path.stat().st_size
    if size_bytes > MAX_INPUT_BYTES:
        raise ValueError(f"Batch file {path} exceeds 1.0 GB limit ({size_bytes} bytes).")

    lines = [l for l in raw.splitlines() if l.strip()]
    if len(lines) < MIN_BATCH_RECORDS:
        raise ValueError(f"Bedrock batch requires >= {MIN_BATCH_RECORDS} records, got {len(lines)}.")
    if len(lines) > MAX_BATCH_RECORDS:
        raise ValueError(f"Bedrock batch limit is <= {MAX_BATCH_RECORDS} records, got {len(lines)}.")

    seen_ids: set[str] = set()
    est_chars = 0
    for idx, line in enumerate(lines):
        obj = json.loads(line)
        rid = str(obj.get("recordId", ""))
        if not rid or rid in seen_ids:
            raise ValueError(f"Duplicate or empty recordId at line {idx}")
        seen_ids.add(rid)
        if not isinstance(obj.get("modelInput"), dict):
            raise ValueError(f"Missing modelInput dict at line {idx}")
        est_chars += len(line)

    return {
        "valid": True,
        "record_count": len(lines),
        "size_bytes": size_bytes,
        "estimated_input_tokens": max(1, est_chars // 4),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def build_dry_run_batch(
    repo_root: Path | None = None,
    *,
    model_key: str = "claude-haiku-4-5",
    record_count: int = 100,
) -> dict[str, Any]:
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    if record_count < MIN_BATCH_RECORDS:
        raise ValueError(f"record_count must be >= {MIN_BATCH_RECORDS}")

    rlvr_test = root / "data/rlvr/gse_nfl_rlvr_test.jsonl"
    if rlvr_test.is_file():
        src_rows = [json.loads(l) for l in rlvr_test.read_text(encoding="utf-8").splitlines() if l.strip()]
    else:
        src_rows = [
            {"prompt": [{"role": "user", "content": f"Dry-run verification item {i}"}]}
            for i in range(record_count)
        ]

    selected = src_rows[:record_count]
    while len(selected) < record_count:
        selected.append(src_rows[len(selected) % len(src_rows)])

    out_dir = root / "data/ops"
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / f"bedrock_batch_dry_run_{model_key}_100.jsonl"

    with jsonl_path.open("w", encoding="utf-8", newline="\n") as f:
        for idx, row in enumerate(selected):
            prompt_msg = row["prompt"][0]["content"] if isinstance(row.get("prompt"), list) and row["prompt"] else str(row)
            rec = format_batch_record(f"gse-b-{idx:04d}", prompt_msg, model_key=model_key)
            f.write(json.dumps(rec, ensure_ascii=True) + "\n")

    validation = validate_batch_jsonl(jsonl_path)
    model_id = ALLOWED_BATCH_MODELS[model_key]
    job_name = f"gse-batch-{model_key}-dryrun"
    cli_preview = (
        f"aws bedrock create-model-invocation-job --profile gse --region {TARGET_REGION} "
        f"--job-name {job_name} --model-id {model_id} "
        "--role-arn arn:aws:iam::034220092205:role/GSEBedrockBatchRole "
        f"--input-data-config 's3InputDataConfig={{s3Uri=s3://{TARGET_BUCKET}/input/{jsonl_path.name}}}' "
        f"--output-data-config 's3OutputDataConfig={{s3Uri=s3://{TARGET_BUCKET}/output/{job_name}/}}' "
        "--tags key=Project,value=GSE key=Owner,value=Garrett key=CostCenter,value=GSE-Core"
    )

    receipt = {
        "schema_version": "gse.bedrock_batch_dry_run.2026_11_26",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "aws_project_id": "034220092205",
        "selected_region": TARGET_REGION,
        "dry_run_only": True,
        "cloud_mutations_executed": False,
        "model_key": model_key,
        "model_id": model_id,
        "batch_discount_note": "50% Bedrock Batch token discount vs On-Demand; requires S3 bucket + service role approval.",
        "payload_path": str(jsonl_path.relative_to(root)).replace("\\", "/"),
        "validation": validation,
        "cli_command_preview": cli_preview,
    }
    receipt_path = out_dir / "bedrock_batch_dry_run_2026_11_26.json"
    receipt_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="GSE Bedrock Batch Inference pipeline builder (us-east-2).")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Validate locally without AWS/S3 mutations.")
    parser.add_argument("--model", choices=sorted(ALLOWED_BATCH_MODELS), default="claude-haiku-4-5")
    parser.add_argument("--count", type=int, default=100)
    args = parser.parse_args()
    receipt = build_dry_run_batch(model_key=args.model, record_count=args.count)
    print(json.dumps({"ok": receipt["validation"]["valid"], "records": receipt["validation"]["record_count"], "model_id": receipt["model_id"], "dry_run": receipt["dry_run_only"]}))


if __name__ == "__main__":
    main()
