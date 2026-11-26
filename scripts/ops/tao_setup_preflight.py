#!/usr/bin/env python3
"""Preflight & validation CLI for NVIDIA TAO Toolkit + GSI Biomechanics Pose Pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.biomechanics.tao_pose_pipeline import (
    build_tao_container_plan,
    check_tao_environment,
    evaluate_gsi_pose_benchmark_gate,
    validate_coco_keypoint_dataset,
    verify_roster_and_ledger_truth,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GSE NVIDIA TAO Toolkit pose setup preflight")
    parser.add_argument("--check", action="store_true", help="Run full host/roster/ledger preflight")
    parser.add_argument("--precision", choices=["fp16", "int8"], default="fp16")
    parser.add_argument("--experiments-dir", default=None, help="Host dir mounted to /workspace/tao-experiments")
    parser.add_argument("--validate-coco", default=None, help="Optional COCO keypoint JSON path to validate")
    parser.add_argument("--expected-kps", type=int, default=17, choices=[17, 18])
    parser.add_argument("--validate-eval-log", default=None, help="Optional held-out TAO eval JSON log path")
    args = parser.parse_args(argv)

    env_report = check_tao_environment(experiments_dir=args.experiments_dir)
    truth_report = verify_roster_and_ledger_truth()
    container_plan = build_tao_container_plan(
        experiments_dir=args.experiments_dir,
        precision=args.precision,
    )

    spec_paths = [
        REPO_ROOT / "intelligence" / "biomechanics" / "specs" / "tao_bodyposenet_qat_spec.yaml",
        REPO_ROOT / "intelligence" / "biomechanics" / "specs" / "tao_pose_classification_stgcn_spec.yaml",
    ]
    specs_status = {str(p.relative_to(REPO_ROOT)).replace("\\", "/"): p.exists() for p in spec_paths}

    out: dict[str, object] = {
        "ok": bool(truth_report["ok"]) and all(specs_status.values()),
        "environment": env_report,
        "truth": truth_report,
        "specs_present": specs_status,
        "container_plan": container_plan,
    }

    if args.validate_coco:
        coco_payload = json.loads(Path(args.validate_coco).read_text(encoding="utf-8"))
        out["coco_validation"] = validate_coco_keypoint_dataset(coco_payload, expected_keypoints=args.expected_kps)

    if args.validate_eval_log:
        eval_payload = json.loads(Path(args.validate_eval_log).read_text(encoding="utf-8"))
        out["benchmark_gate"] = evaluate_gsi_pose_benchmark_gate(
            eval_payload,
            truth_report["roster_truth"],
            truth_report["ledger_truth"],
        )

    print(json.dumps(out, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
