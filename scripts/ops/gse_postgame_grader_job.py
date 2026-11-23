"""
GSE Post-Game Grader Cloud Run Job (`gse-postgame-grader-job`).

Scheduled Mon/Tue/Fri 08:00 AM CT (14:00 UTC) -- strictly outside Neon 02:30-06:30 CT sleep window.
Re-runs W1-W11 causal walk-forward validation, checks weekly regress kill-switch, and builds
the 1-page Founder Scorecard report.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json

from scripts.ops.generate_founder_scorecard import build_scorecard
from scripts.ops.gse_pregame_sniper_job import is_neon_sleep_window


def main() -> int:
    if is_neon_sleep_window():
        print(json.dumps({"ok": True, "skipped": True, "reason": "neon_sleep_window_0230_0630_ct"}))
        return 0

    scorecard = build_scorecard()
    print(
        json.dumps(
            {
                "ok": True,
                "job": "gse-postgame-grader-job",
                "executed_utc": datetime.now(timezone.utc).isoformat(),
                "scorecard": scorecard,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
