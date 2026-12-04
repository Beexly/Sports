#!/usr/bin/env python3
"""CLI entrypoint for 100% Intelligence Module Accountability Registry (0 unclassified, 0 syntax errors)."""
from __future__ import annotations

import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.engine.master_module_accountability_registry import (  # noqa: E402
    NBA_WAVE0_3_MODULES,
    build_master_module_accountability_ledger,
)


def main() -> int:
    ledger = build_master_module_accountability_ledger(REPO_ROOT)
    unclassified = int(ledger.get("unclassified_modules", 0))
    syntax_errs = int(ledger.get("syntax_errors_count", 0))
    nba_wave_ok = bool(ledger.get("nba_wave0_3_all_ok", False))
    summary = {
        "total_intelligence_modules": ledger.get("total_intelligence_modules"),
        "accounted_modules": ledger.get("accounted_modules"),
        "syntax_errors_count": syntax_errs,
        "unclassified_modules": unclassified,
        "nba_wave0_3_registered_count": len(NBA_WAVE0_3_MODULES),
        "nba_wave0_3_all_ok": nba_wave_ok,
        "nba_wave0_3_registered_modules": ledger.get("nba_wave0_3_registered_modules"),
        "reachability_counts": ledger.get("reachability_counts"),
        "lane_counts": ledger.get("lane_counts"),
        "ledger_sha256": ledger.get("ledger_sha256"),
    }
    print(json.dumps(summary, indent=2, ensure_ascii=True))
    if unclassified != 0 or syntax_errs != 0 or not nba_wave_ok:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
