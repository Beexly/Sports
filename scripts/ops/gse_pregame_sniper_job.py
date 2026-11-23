"""
GSE Pregame Sniper Cloud Run Job (`gse-pregame-sniper-job`).

Runs on Wed/Fri/Sun 10:00 AM CT (16:00 UTC) and T-75m pre-kickoff, strictly
outside the 02:30-06:30 CT Neon sleep window. Verifies fresh rosters/injuries,
runs strict walk-forward HMNN verification + Sniper 5 hard quarantine + weekly
regress kill-switch when local PBP parquet is present (or loads the sealed
walk-forward ledger + live public feed snapshot in slim cloud containers), and
updates `data/published/active_sniper_card.json`.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from intelligence.props.full_market_scanner import (
    resolve_latest_depth_chart_path,
    resolve_latest_injuries_paths,
)
from scripts.ops.gse_sniper_card import ACTIVE_CARD_PATH, build_sniper_card
from scripts.ops.verify_sniper_walkforward_2026 import (
    PBP_2026_PATH,
    REPORT_OUT_PATH,
    run_walkforward_verification,
)


def is_neon_sleep_window(now_utc: datetime | None = None) -> bool:
    ct = (now_utc or datetime.now(timezone.utc)).astimezone(ZoneInfo("America/Chicago"))
    minute_of_day = ct.hour * 60 + ct.minute
    return 150 <= minute_of_day < 390


def main() -> int:
    if is_neon_sleep_window():
        print(json.dumps({"ok": True, "skipped": True, "reason": "neon_sleep_window_0230_0630_ct"}))
        return 0

    depth_path = resolve_latest_depth_chart_path()
    inj_path, live_tx_path, csv_path = resolve_latest_injuries_paths()

    if PBP_2026_PATH.is_file():
        report = run_walkforward_verification(write_outputs=True)
    elif REPORT_OUT_PATH.is_file():
        report = json.loads(REPORT_OUT_PATH.read_text(encoding="utf-8"))
        sniper_wf = report.get("sniper5_filtered") or {}
        verified_pos = bool(sniper_wf.get("walkforward_verified_positive"))
        build_sniper_card(
            candidates=[],
            walkforward_verified=verified_pos,
            walkforward_summary={
                "oos_weeks": report.get("oos_weeks_evaluated", "4-11"),
                "record": f"{sniper_wf.get('wins', 0)}-{sniper_wf.get('losses', 0)}-{sniper_wf.get('pushes', 0)}",
                "win_rate": sniper_wf.get("win_rate", 0.0),
                "net_units": sniper_wf.get("net_units_at_minus_110", 0.0),
                "roi": sniper_wf.get("roi", 0.0),
                "verified_positive": verified_pos,
            },
            output_path=ACTIVE_CARD_PATH,
        )
    else:
        report = {
            "oos_graded_games": 0,
            "overall_brier_model": None,
            "sniper5_filtered": {"walkforward_verified_positive": False, "bets_placed": 0, "net_units_at_minus_110": 0.0, "roi": 0.0},
        }
        build_sniper_card(candidates=[], walkforward_verified=False, walkforward_summary={"verified_positive": False}, output_path=ACTIVE_CARD_PATH)

    payload = {
        "ok": True,
        "job": "gse-pregame-sniper-job",
        "executed_utc": datetime.now(timezone.utc).isoformat(),
        "pbp_local_present": PBP_2026_PATH.is_file(),
        "roster_sources": {
            "depth_chart": depth_path.name if isinstance(depth_path, Path) and depth_path.is_file() else "remote-feed",
            "espn_injuries": inj_path.name if isinstance(inj_path, Path) and inj_path.is_file() else "remote-feed",
            "live_tx": live_tx_path.name if live_tx_path and live_tx_path.is_file() else None,
            "injuries_csv": csv_path.name if csv_path and csv_path.is_file() else None,
        },
        "sniper5_status": (
            "ACTIVE" if (report.get("sniper5_filtered") or {}).get("walkforward_verified_positive") else "PASS_WALKFORWARD_PENDING"
        ),
        "walkforward": {
            "oos_games": report.get("oos_graded_games"),
            "overall_brier_model": report.get("overall_brier_model"),
            "sniper5_bets": (report.get("sniper5_filtered") or {}).get("bets_placed"),
            "sniper5_net_units": (report.get("sniper5_filtered") or {}).get("net_units_at_minus_110"),
            "sniper5_roi": (report.get("sniper5_filtered") or {}).get("roi"),
        },
    }
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
