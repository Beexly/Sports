#!/usr/bin/env python3
"""Refresh live 2026 W1-W11 nflverse feeds, `ff_opportunity`, and `ff_playerids` via `nflreadpy`."""
from __future__ import annotations

import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.ingest.nflreadpy_adapter import refresh_nflreadpy_w11_and_opportunity_cache

OUT_MANIFEST = REPO_ROOT / "data" / "engine" / "nflreadpy_live_sync_manifest_2026_11_23.json"


def main() -> int:
    manifest = refresh_nflreadpy_w11_and_opportunity_cache(REPO_ROOT, season=2026)
    OUT_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="ascii", errors="replace")
    print(json.dumps({
        "ok": True,
        "manifest_path": str(OUT_MANIFEST),
        "w11_max_weeks": {
            k: v.get("max_week")
            for k, v in manifest["tables"].items()
            if "2026" in k and v.get("ok")
        },
        "row_counts": {k: v.get("rows", 0) for k, v in manifest["tables"].items()},
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
