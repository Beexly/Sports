#!/usr/bin/env python3
"""
scripts/guardrails/wiring-integrity-guard.py

Zero-Orphan End-to-End Wiring Integrity Guardrail (2026-11-25).
Prevents disconnected modules, uncalled firewalls, nested function placement bugs,
or broken Whop entitlement/checkout mappings from ever reaching git commits or prod.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _check_python_wiring(errors: list[str]) -> None:
    wf_path = REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py"
    wf_src = wf_path.read_text(encoding="utf-8")
    for token in (
        "audit_prop_candidate_traps",
        "recent_snap_role_trap_firewall",
        "run_all_5_gates",
        "gse_v50_5gate_continuous_verifier",
        "GSESovereignMasterEngine",
        "_build_sovereign_execution_receipt",
    ):
        if token not in wf_src:
            errors.append(f"workflow missing wiring token: {token}")

    s0_path = REPO_ROOT / "scripts" / "ops" / "build_live_stage0_truth.py"
    s0_src = s0_path.read_text(encoding="utf-8")
    s0_tree = ast.parse(s0_src, filename=str(s0_path))
    s0_fn = next(
        (n for n in s0_tree.body if isinstance(n, ast.FunctionDef) and n.name == "build_live_stage0_truth"),
        None,
    )
    if s0_fn is None:
        errors.append("build_live_stage0_truth function missing")
    else:
        called = {
            (node.func.id if isinstance(node.func, ast.Name) else node.func.attr)
            for node in ast.walk(s0_fn)
            if isinstance(node, ast.Call) and isinstance(node.func, (ast.Name, ast.Attribute))
        }
        for req in ("guard_questionable_active_returners", "detect_book_pulled_stars"):
            if req not in called:
                errors.append(f"build_live_stage0_truth does not call {req}")

    b360_path = REPO_ROOT / "scripts" / "ops" / "build_game_boards_360.py"
    b360_src = b360_path.read_text(encoding="utf-8")
    b360_tree = ast.parse(b360_src, filename=str(b360_path))
    top_fns = {n.name: n for n in b360_tree.body if isinstance(n, ast.FunctionDef)}
    if "extract_live_period_and_team_markets" not in top_fns:
        errors.append("extract_live_period_and_team_markets must be top-level in build_game_boards_360.py")
    hyd = top_fns.get("hydrate_game_360_board")
    if hyd is None:
        errors.append("hydrate_game_360_board missing from build_game_boards_360.py")
    elif not any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(hyd)):
        errors.append("hydrate_game_360_board lacks non-None Return statement")


def _check_web_whop_and_stage5_wiring(errors: list[str]) -> None:
    two_door_src = (REPO_ROOT / "apps" / "web" / "lib" / "packages" / "two-door-offers.ts").read_text(encoding="utf-8")
    ent_src = (REPO_ROOT / "apps" / "web" / "lib" / "integrations" / "whop-v1-entitlements.ts").read_text(encoding="utf-8")
    whop_v1_src = (REPO_ROOT / "apps" / "web" / "app" / "api" / "webhooks" / "whop" / "route.ts").read_text(encoding="utf-8")
    whop_v2_src = (REPO_ROOT / "apps" / "web" / "app" / "api" / "v2" / "webhooks" / "whop" / "route.ts").read_text(encoding="utf-8")
    ledger_src = (REPO_ROOT / "apps" / "web" / "lib" / "packages" / "purchase-ledger.ts").read_text(encoding="utf-8")
    s5_src = (REPO_ROOT / "apps" / "web" / "lib" / "packages" / "stage5-gate.ts").read_text(encoding="utf-8")
    checkout_src = (REPO_ROOT / "apps" / "web" / "app" / "api" / "packages" / "checkout" / "route.ts").read_text(encoding="utf-8")

    for plan_id in re.findall(r"plan_[A-Za-z0-9]+", two_door_src):
        if plan_id not in ent_src:
            errors.append(f"Whop plan '{plan_id}' in two-door-offers.ts missing from WHOP_PLAN_ID_TO_PACK_SLUG")

    if "open-field-pass" not in checkout_src or "plan_vrJX4trKVp9Qs" not in checkout_src:
        errors.append("checkout/route.ts missing open-field-pass -> plan_vrJX4trKVp9Qs alias")

    if 'action === "REVOKE"' not in whop_v1_src or "revokePurchaseLedgerAccess" not in whop_v1_src:
        errors.append("api/webhooks/whop/route.ts must handle REVOKE and revokePurchaseLedgerAccess")

    if "resolveWhopSubscriptionTier" not in whop_v2_src or "free-proof-room" not in whop_v2_src:
        errors.append("api/v2/webhooks/whop/route.ts must enforce resolveWhopSubscriptionTier and block free-proof-room")

    if "where: {\n            kind: \"one_time_pack\",\n            ...(userId" in ledger_src:
        errors.append("purchase-ledger.ts checkPurchaseLedgerAccess must not restrict DB query to NextAuth userId")

    if "isValidExecutionReceipt" not in s5_src:
        errors.append("stage5-gate.ts missing fail-closed isValidExecutionReceipt")

    reconcile_route_src = (
        REPO_ROOT / "apps" / "web" / "app" / "api" / "cron" / "reconcile-entitlements" / "route.ts"
    ).read_text(encoding="utf-8")
    if "reconcileWhopEntitlements" not in reconcile_route_src:
        errors.append("reconcile-entitlements/route.ts must wire reconcileWhopEntitlements")

    master_orch_src = (REPO_ROOT / "scripts" / "ops" / "gse_master_connector_orchestrator.py").read_text(
        encoding="utf-8"
    )
    if "load_gse_env" not in master_orch_src:
        errors.append("gse_master_connector_orchestrator.py must wire gse_env_loader.load_gse_env")

    doctor_src = (REPO_ROOT / "scripts" / "ops" / "platform_health_and_hook_doctor.py").read_text(encoding="utf-8")
    if "load_gse_env" not in doctor_src:
        errors.append("platform_health_and_hook_doctor.py must wire gse_env_loader.load_gse_env")

    for bus_consumer in ("gse_ev_pickem_scanner.py", "gse_live_context_autosync.py"):
        src_txt = (REPO_ROOT / "scripts" / "ops" / bus_consumer).read_text(encoding="utf-8")
        if "publish_artifact_to_cloud" not in src_txt:
            errors.append(f"{bus_consumer} must wire gse_cloud_artifact_bus.publish_artifact_to_cloud")

    wf_src = (REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py").read_text(encoding="utf-8")
    for req_tok in (
        "evaluate_matchup_breaking_news_and_turbulence",
        "STAGE5_TURBULENCE_CIRCUIT_BREAKER",
        'env_cfg.get("home_qb_tier") in {"QB2_BACKUP", "EMERGENCY_QB3_UDFA"}',
    ):
        if req_tok not in wf_src:
            errors.append(f"gse_connected_game_workflow.py missing turbulence/symmetry guard: {req_tok}")


def verify_repo_wiring_integrity() -> None:
    errors: list[str] = []
    _check_python_wiring(errors)
    _check_web_whop_and_stage5_wiring(errors)
    if errors:
        raise RuntimeError("WIRING_INTEGRITY_FAIL: " + " | ".join(errors))


def main() -> int:
    try:
        verify_repo_wiring_integrity()
    except Exception as exc:
        print(f"  FAIL  wiring-integrity-guard -- {exc}", file=sys.stderr)
        return 1
    print("  PASS  wiring-integrity-guard -- zero orphaned engine/Stage0/Whop/Stage5 wiring verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
