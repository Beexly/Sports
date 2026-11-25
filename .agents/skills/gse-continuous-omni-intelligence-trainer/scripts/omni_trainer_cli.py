#!/usr/bin/env python3
"""
CLI runner for `.agents/skills/gse-continuous-omni-intelligence-trainer`.
Writes structured JSON summaries to `--output` (avoiding large stdout dumps) and checks
the Neon sleep window (`08:30-12:30 UTC`) before any external DB-adjacent action.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _in_neon_sleep_window_utc(now_utc: datetime) -> bool:
    minutes = now_utc.hour * 60 + now_utc.minute
    return (8 * 60 + 30) <= minutes < (12 * 60 + 30)


def main() -> None:
    ap = argparse.ArgumentParser(description="GSE Continuous Omni-Intelligence Trainer CLI")
    ap.add_argument(
        "--action",
        choices=[
            "status",
            "audit-sheaf",
            "omega-v4-selftest",
            "pareto-scoreboard",
            "motif-falsifier-lab",
            "v44-coupled-scoreboard",
            "v46-universal-scoreboard",
            "v48-master-scoreboard",
            "v49-master-scoreboard",
            "v50-lockstep-audit",
            "v51-master-scoreboard",
            "v52-master-scoreboard",
            "v55-master-scoreboard",
        ],
        default="status",
    )
    ap.add_argument("--output", type=Path, required=True, help="Destination JSON file path")
    args = ap.parse_args()

    now_utc = datetime.now(timezone.utc)
    sleep_active = _in_neon_sleep_window_utc(now_utc)

    payload: Dict[str, Any]
    if args.action == "status":
        from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
        from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

        snap = GSESovereignMasterEngine().system_readiness_snapshot()
        tools = [t["name"] for t in GSEIntelligenceMCPServer.list_tools()]
        payload = {
            "checked_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "neon_sleep_window_active_local_parquet_only": sleep_active,
            "readiness": snap,
            "mcp_tool_count": len(tools),
        }
    elif args.action == "audit-sheaf":
        from intelligence.warehouse.phase53_multimodal_60table_and_sheaf_reconciler_v21 import run_phase53_audit

        payload = run_phase53_audit()
    elif args.action == "omega-v4-selftest":
        from intelligence.models.gse_omega_v4_dynamic_engine import STANDALONE_V4_BUNDLE_JSON, run_self_test

        bundle = json.loads(STANDALONE_V4_BUNDLE_JSON.read_text(encoding="utf-8"))
        payload = run_self_test(bundle)
    elif args.action == "motif-falsifier-lab":
        p66 = REPO_ROOT / "data" / "engine" / "phase66_motif_6item_falsifier_verdicts_2026_11_24.json"
        payload = json.loads(p66.read_text(encoding="utf-8"))
    elif args.action == "v44-coupled-scoreboard":
        p96 = REPO_ROOT / "data" / "engine" / "phase96_v44_coupled_equilibrium_master_scoreboard_2026_11_24.json"
        payload = json.loads(p96.read_text(encoding="utf-8"))
    elif args.action == "v46-universal-scoreboard":
        p101 = REPO_ROOT / "data" / "engine" / "phase101_v46_universal_coupled_master_scoreboard_2026_11_24.json"
        payload = json.loads(p101.read_text(encoding="utf-8"))
    elif args.action == "v48-master-scoreboard":
        p107 = REPO_ROOT / "data" / "engine" / "phase107_v48_master_scoreboard_2026_11_24.json"
        payload = json.loads(p107.read_text(encoding="utf-8"))
    elif args.action == "v49-master-scoreboard":
        p111 = REPO_ROOT / "data" / "engine" / "phase111_v49_master_scoreboard_2026_11_24.json"
        payload = json.loads(p111.read_text(encoding="utf-8"))
    elif args.action == "v50-lockstep-audit":
        p112 = REPO_ROOT / "data" / "engine" / "phase112_v50_84paper_5gate_lockstep_audit_2026_11_24.json"
        payload = json.loads(p112.read_text(encoding="utf-8"))
    elif args.action == "v51-master-scoreboard":
        p115 = REPO_ROOT / "data" / "engine" / "phase115_v51_master_scoreboard_2026_11_24.json"
        payload = json.loads(p115.read_text(encoding="utf-8"))
    elif args.action == "v52-master-scoreboard":
        p118 = REPO_ROOT / "data" / "engine" / "phase118_v52_master_scoreboard_2026_11_24.json"
        payload = json.loads(p118.read_text(encoding="utf-8"))
    elif args.action == "v55-master-scoreboard":
        p123 = REPO_ROOT / "data" / "engine" / "phase123_v55_master_scoreboard_2026_11_25.json"
        payload = json.loads(p123.read_text(encoding="utf-8"))
    else:
        p75 = REPO_ROOT / "data" / "engine" / "phase75_v35_credal_blackwell_master_scoreboard_2026_11_24.json"
        p67 = REPO_ROOT / "data" / "engine" / "phase67_v30_pareto_spci_master_scoreboard_2026_11_24.json"
        p59 = REPO_ROOT / "data" / "engine" / "phase59_v25_pareto_ville_master_scoreboard_2026_11_24.json"
        target = p75 if p75.exists() else (p67 if p67.exists() else p59)
        payload = json.loads(target.read_text(encoding="utf-8"))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "action": args.action, "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
