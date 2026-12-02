"""Automated monorepo wiring drift gate for Beexly/Sports."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

WT = Path(r"C:\Users\Garrett\Sports-worktrees\antigravity-full-rollout-2026-12-01")
MANIFEST = WT / "docs" / "engine" / "research" / "2026-12-02" / "monorepo_wiring_closure_manifest_2026_12_02.json"
AUDITOR = WT / "scripts" / "ops" / "audit_monorepo_wiring_2026_12_02.py"

REQUIRED_WIRED_SUBPATHS: tuple[str, ...] = (
    "nfl/omega-v56-shadow4-fusion.ts",
    "edge-lab/features/log-odds-pool.ts",
    "research/weighting.ts",
    "research/types.ts",
    "backtest/grading.ts",
    "backtest/validate.ts",
    "edge-lab/kernel/numeric.ts",
    "multiple-testing.ts",
)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Enforce non-increasing orphan ceiling in prediction-engine")
    ap.add_argument("--recompute", action="store_true", help="Re-run static wiring audit before checking")
    ap.add_argument("--max-orphans", type=int, default=465)
    args = ap.parse_args(argv)

    if args.recompute:
        res = subprocess.run([sys.executable, str(AUDITOR)], check=False)
        if res.returncode != 0:
            return res.returncode

    if not MANIFEST.is_file():
        print(f"WIRING_DRIFT_FAIL: missing manifest {MANIFEST}", file=sys.stderr)
        return 1

    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    counts = data.get("bucket_counts") or {}
    orphans = int(counts.get("B_HIGH_SIGNAL_ORPHAN", 999999))
    wired = int(counts.get("A_WIRED_ACTIVE", 0))

    by_subpath = {m.get("subpath"): m for m in data.get("modules", [])}
    missing_or_unwired = [
        sp for sp in REQUIRED_WIRED_SUBPATHS
        if (by_subpath.get(sp) or {}).get("bucket") != "A_WIRED_ACTIVE"
    ]

    ok = (orphans <= args.max_orphans) and not missing_or_unwired
    summary = {
        "ok": ok,
        "A_WIRED_ACTIVE": wired,
        "B_HIGH_SIGNAL_ORPHAN": orphans,
        "max_orphans_allowed": args.max_orphans,
        "missing_or_unwired_required": missing_or_unwired,
    }
    print(json.dumps(summary, ensure_ascii=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
