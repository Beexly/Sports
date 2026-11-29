#!/usr/bin/env python3
"""
Unified GSE Pre-Game / Pre-Simulation Structure, Consistency & Quarantine Auditor.

Verifies cross-system invariants across the Master DAG manifest, Master Pre-Sim Graph,
Harvester offensive-quarantine boundaries, Engine/MCP lockstep, Stage-5 Card Compiler +
Guardrail contracts, and Unified T-85m Gameday Cadence. Pure 7-bit ASCII.
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DEFAULT_OUT_PATH = REPO_ROOT / "data" / "audits" / "structure_consistency_latest.json"

SENTINEL_OFFENSIVE_REPOS: tuple[str, ...] = (
    "Hawkar-usls/Janus-Demiurge",
    "LimerBoy/Adamantium-Thief",
    "mategol/PySilon",
    "kgretzky/evilginx2",
    "MatrixTM/MHDDoS",
    "ustayready/CredSniper",
    "byt3bl33d3r/CrackMapExec",
    "KatrielMoses/MailAccess",
    "morluto/rea",
    "scito/extract_otp_secrets",
    "research-virus/stuxnet",
    "ParrotSec/mimikatz",
    "datawhores/OF-Scraper",
    "devine-dl/pywidevine",
    "soxoj/maigret",
    "LycaonIndustries/Regin",
)

SENTINEL_BENIGN_ALLOWLISTED: tuple[str, ...] = (
    "ConorWilliams/libfork",
    "ory/hydra",
    "ashleve/lightning-hydra-template",
    "projectdiscovery/katana",
    "ThreatDefence/agentic-attack-detections",
    "ZupIT/horusec",
    "fla-org/flame",
    "caiuswang/regin",
    "tesseract-ocr/tesseract",
)


def run_structure_consistency_audit(
    repo_root: Path = REPO_ROOT,
    *,
    write_output: bool = True,
) -> dict[str, Any]:
    """Run all 10 hard structural/consistency checks + storefront advisory."""
    checks: dict[str, dict[str, Any]] = {}
    advisories: list[str] = []

    # 1. Pre-Sim Master DAG Manifest Integrity
    man_path = repo_root / "data" / "engine" / "pregame_presim_master_dag_manifest_2026_11_26.json"
    if man_path.is_file():
        man = json.loads(man_path.read_text(encoding="ascii"))
        man_sha = str(man.get("manifest_sha256") or "")
        canon = json.dumps({k: v for k, v in man.items() if k != "manifest_sha256"}, sort_keys=True, separators=(",", ":")).encode("ascii")
        sha_ok = hashlib.sha256(canon).hexdigest() == man_sha
        cnts = man.get("counts") or {}
        sigs = man.get("live_37_breaking_news_signals") or []
        nonzero_sigs = sum(
            1
            for s in sigs
            if abs(float(s.get("off_epa_delta", 0.0))) > 0.0 or abs(float(s.get("def_epa_delta", 0.0))) > 0.0
        )
        ver = str(man.get("sovereign_version") or "")
        ok1 = (
            sha_ok
            and any(tag in ver for tag in ("V66", "V67", "V68", "V69", "V7"))
            and int(cnts.get("active_sovereign_kernels", 0)) >= 599
            and int(cnts.get("live_breaking_news_radar_signals", 0)) == 37
            and nonzero_sigs >= 30
        )
        checks["presim_manifest_integrity"] = {
            "passed": ok1,
            "sha_verified": sha_ok,
            "sovereign_version": ver,
            "active_sovereign_kernels": int(cnts.get("active_sovereign_kernels", 0)),
            "signals_count": len(sigs),
            "signals_nonzero_epa_count": nonzero_sigs,
        }
    else:
        checks["presim_manifest_integrity"] = {"passed": False, "error": "manifest missing"}

    # 2. Master Pre-Sim Graph & Quarantine Eviction Parity
    graph_path = repo_root / "data" / "audits" / "master_presim_graph_latest.json"
    if graph_path.is_file():
        graph = json.loads(graph_path.read_text(encoding="utf-8"))
        max_bk = int(((graph.get("equations_and_kernels") or {}).get("max_bk_id")) or 0)
        fa = graph.get("frontier_repo_inspection") or graph.get("frontier_repo_audit") or {}
        inspected_lower = {
            str(r.get("repo") if isinstance(r, dict) else r).strip().lower()
            for r in (fa.get("inspected_repos") or [])
            if (r.get("repo") if isinstance(r, dict) else r)
        }
        quarantined_lower = {
            str(r.get("repo") if isinstance(r, dict) else r).strip().lower()
            for r in (fa.get("quarantined_repos") or [])
            if (r.get("repo") if isinstance(r, dict) else r)
        }
        leaked = sorted(r.lower() for r in SENTINEL_OFFENSIVE_REPOS if r.lower() in inspected_lower)
        ok2 = (max_bk >= 586) and (len(leaked) == 0) and ("hawkar-usls/janus-demiurge" in quarantined_lower)
        checks["master_graph_and_quarantine_parity"] = {
            "passed": ok2,
            "max_bk_id": max_bk,
            "inspected_count": len(inspected_lower),
            "quarantined_count": len(quarantined_lower),
            "leaked_offensive_repos": leaked,
        }
    else:
        checks["master_graph_and_quarantine_parity"] = {"passed": False, "error": "master_presim_graph_latest.json missing"}

    # 3. Unified Harvester Quarantine Parity
    from scripts.ops.gse_autonomous_frontier_harvester import is_quarantined_offensive_item
    from scripts.ops.gse_omni_research_harvester import classify_repo_safety_and_license

    mismatches: list[str] = []
    for bad_repo in SENTINEL_OFFENSIVE_REPOS:
        f_blk, _ = is_quarantined_offensive_item(bad_repo, "")
        o_res = classify_repo_safety_and_license(bad_repo, "", "MIT")
        if not (f_blk and o_res.get("offensive_or_malware_quarantined") is True):
            mismatches.append(f"missed_quarantine:{bad_repo}")
    for good_repo in SENTINEL_BENIGN_ALLOWLISTED:
        f_blk, _ = is_quarantined_offensive_item(good_repo, "")
        o_res = classify_repo_safety_and_license(good_repo, "", "MIT")
        if f_blk or o_res.get("offensive_or_malware_quarantined") is True:
            mismatches.append(f"false_positive_quarantine:{good_repo}")
    checks["unified_harvester_quarantine_parity"] = {
        "passed": len(mismatches) == 0,
        "offensive_tested": len(SENTINEL_OFFENSIVE_REPOS),
        "benign_tested": len(SENTINEL_BENIGN_ALLOWLISTED),
        "mismatches": mismatches,
    }

    # 4. Engine & MCP Lockstep
    from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
    from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

    eng_snap = GSESovereignMasterEngine().system_readiness_snapshot_v69()
    k_v66 = int(eng_snap.get("active_kernels_through_v66") or 0)
    k_v69 = int(eng_snap.get("active_kernels_through_v69") or 0)
    list_sig = inspect.signature(GSEIntelligenceMCPServer.list_tools)
    all_ext_kwargs = {
        k: True for k in list_sig.parameters if k.startswith("include_")
    }
    mcp_cnt = len(GSEIntelligenceMCPServer().list_tools(**all_ext_kwargs))
    checks["engine_and_mcp_lockstep"] = {
        "passed": (k_v69 >= 639 and mcp_cnt >= 128),
        "active_kernels_through_v66": k_v66,
        "active_kernels_through_v69": k_v69,
        "mcp_tools_count": mcp_cnt,
    }

    # 5. Fail-Closed Card Compiler & Guardrail Contracts
    comp_src = (repo_root / "scripts" / "ops" / "compile_official_confidence_card.py").read_text(encoding="utf-8")
    guard_src = (repo_root / "scripts" / "guardrails" / "connected-workflow-dossier-guard.py").read_text(encoding="utf-8")
    wf_src = (repo_root / "scripts" / "ops" / "gse_connected_game_workflow.py").read_text(encoding="utf-8")
    ok5 = (
        "gse_official_tracked_confidence_card_v2" in comp_src
        and "compiler_card_sha256" in guard_src
        and "top_15_antigrift_enforced" in wf_src
    )
    checks["fail_closed_card_compiler_and_guard"] = {"passed": ok5}

    # 6. Gameday Cadence Schedule Integrity
    sched_path = repo_root / "data" / "ops" / "gameday_cadence_schedule_s2026_w12.json"
    from scripts.ops.run_gameday_cadence_pipeline import build_matchup_command_chain

    chain = build_matchup_command_chain("CHI", "DET", season=2026, week=12)
    wf_cmd_str = " ".join(chain[1]) if len(chain) >= 2 else ""
    if sched_path.is_file():
        sched = json.loads(sched_path.read_text(encoding="ascii"))
        win_cnt = int(sched.get("windows_count") or 0)
        ok6 = (win_cnt >= 8) and ("--coach-first" in wf_cmd_str) and ("--season" not in wf_cmd_str)
    else:
        win_cnt = 0
        ok6 = False
    checks["gameday_cadence_schedule_integrity"] = {
        "passed": ok6,
        "windows_count": win_cnt,
        "workflow_cmd_ok": ("--coach-first" in wf_cmd_str and "--season" not in wf_cmd_str),
    }

    # 7. Member Delivery Manifest, Active Sniper Card & Merkle Commitment Parity
    manifest_p = repo_root / "data" / "published" / "active_member_delivery_manifest.json"
    active_card_p = repo_root / "data" / "published" / "active_sniper_card.json"
    ok7 = False
    chk7: dict[str, Any] = {"passed": False}
    expected_card_trace = "week12_thanksgiving_calibrated_sniper_card_2026_11_26.json"
    expected_comm_trace = "week12_thanksgiving_merkle_commitment.json"
    if manifest_p.is_file() and active_card_p.is_file():
        m_raw = manifest_p.read_text(encoding="utf-8")
        a_raw = active_card_p.read_text(encoding="utf-8")
        m_doc = json.loads(m_raw)
        a_doc = json.loads(a_raw)
        card_rel = str(m_doc.get("calibrated_card_relpath") or "")
        comm_rel = str(m_doc.get("merkle_commitment_relpath") or "")
        card_p = repo_root / card_rel if card_rel.startswith("data/") and ".." not in card_rel else None
        comm_p = repo_root / comm_rel if comm_rel.startswith("data/") and ".." not in comm_rel else None
        if card_p and card_p.is_file() and comm_p and comm_p.is_file():
            expected_card_trace = card_p.name
            expected_comm_trace = comm_p.name
            c_doc = json.loads(card_p.read_text(encoding="utf-8"))
            k_doc = json.loads(comm_p.read_text(encoding="utf-8"))
            live_selections = {
                str(sp.get("selection") or "").strip()
                for sp in (c_doc.get("sniper_card") or [])
                if str(sp.get("selection") or "").strip()
            }
            leak_tokens = ('"selection"', "CHI -1.5", "PHI +8.5", *sorted(live_selections))
            no_leak_manifest = not any(tok in m_raw for tok in leak_tokens)
            no_leak_active = not any(tok in a_raw for tok in leak_tokens)
            expected_root = str(m_doc.get("expected_merkle_root") or "")
            actual_root = str(k_doc.get("merkle_root") or "")
            frozen_utc = str(k_doc.get("frozenAtUtc") or "")
            manifest_ids = set(str(x) for x in (m_doc.get("committed_pick_ids") or []))
            active_plays = a_doc.get("plays") or []
            active_ids = {str(p.get("id") or "") for p in active_plays}
            card_ids = {str(p.get("pickId") or "") for p in (c_doc.get("sniper_card") or [])}
            empty_pass_parity = (
                len(card_ids) == 0
                and len(active_plays) == 0
                and len(manifest_ids) == 0
                and int(k_doc.get("committed_count") or 0) == 0
            )
            ts_match = empty_pass_parity or (
                bool(active_plays)
                and all(
                    str((p.get("fiveStageReceipt") or {}).get("merkleCommittedAt") or "") == frozen_utc
                    for p in active_plays
                )
            )
            ok7 = (
                no_leak_manifest
                and no_leak_active
                and bool(expected_root)
                and expected_root == actual_root
                and (empty_pass_parity or bool(manifest_ids))
                and manifest_ids == active_ids == card_ids
                and ts_match
            )
            chk7 = {
                "passed": ok7,
                "no_leak_manifest": no_leak_manifest,
                "no_leak_active": no_leak_active,
                "merkle_root_match": bool(expected_root) and expected_root == actual_root,
                "pick_ids_match": manifest_ids == active_ids == card_ids,
                "merkle_timestamps_match": ts_match,
                "committed_count": len(manifest_ids),
            }
    checks["member_delivery_manifest_and_merkle_parity"] = chk7

    # 8. Storefront Checkout CTA, forSale:false Gate & Bundle Tracing Integrity
    two_door_src = (repo_root / "apps" / "web" / "lib" / "packages" / "two-door-offers.ts").read_text(encoding="utf-8")
    primetime_closed = 'badge: "Midweek Primetime - Closed"' in two_door_src
    cta_files = (
        "apps/web/components/redline/redline-world.tsx",
        "apps/web/components/conversion/TonightPrimetimeFastDoors.tsx",
        "apps/web/app/packages/page.tsx",
        "apps/web/app/pricing/page.tsx",
    )
    stale_cta_hits: list[str] = []
    for rel in cta_files:
        txt = (repo_root / rel).read_text(encoding="utf-8")
        if "packageSlug=tnf-all-in-pack" in txt:
            stale_cta_hits.append(f"{rel}:tnf-all-in-pack")
        if primetime_closed and re.search(r'href=["\'][^"\']*packageSlug=primetime-showdown-pack', txt):
            stale_cta_hits.append(f"{rel}:primetime-showdown-pack")
    checkout_src = (repo_root / "apps" / "web" / "app" / "api" / "packages" / "checkout" / "route.ts").read_text(encoding="utf-8")
    next_cfg_src = (repo_root / "apps" / "web" / "next.config.mjs").read_text(encoding="utf-8")
    forsale_gated = "pkg.forSale === false" in checkout_src
    traced_all = all(
        tok in next_cfg_src
        for tok in (
            "active_member_delivery_manifest.json",
            "active_sniper_card.json",
            expected_card_trace,
            expected_comm_trace,
        )
    )
    ok8 = (len(stale_cta_hits) == 0) and forsale_gated and traced_all
    checks["storefront_checkout_cta_and_forsale_integrity"] = {
        "passed": ok8,
        "stale_cta_hits": stale_cta_hits,
        "forsale_gated": forsale_gated,
        "next_config_traced_all": traced_all,
    }

    # 9. Canonical Team Alias Crosswalk & Stage-5 360 Market Contract Parity
    from intelligence.audit.multi_season_walkforward_harness import TEAM_ALIASES, norm_team

    alias_expected = {"KAN": "KC", "WSH": "WAS", "JAC": "JAX", "LVR": "LV", "LA": "LAR"}
    alias_ok = all(norm_team(k) == v for k, v in alias_expected.items()) and len(TEAM_ALIASES) >= 15
    ev360_src = (repo_root / "scripts" / "ops" / "evaluate_slate_360_full_markets.py").read_text(encoding="utf-8")
    ev360_ok = ("0.78" in ev360_src) and ("period_ml_2way" in ev360_src)
    checks["canonical_team_alias_and_stage5_contract_parity"] = {
        "passed": alias_ok and ev360_ok,
        "alias_count": len(TEAM_ALIASES),
        "alias_ok": alias_ok,
        "evaluate_360_contracts_ok": ev360_ok,
    }

    # 10. Permanent Lessons Ledger Freshness & Schema Integrity
    lessons_p = repo_root / "data" / "engine" / "lessons_learned_permanent_ledger.jsonl"
    strict_new_keys = {"lesson_id", "rule_number", "discovered_date", "title", "root_cause", "permanent_fix", "severity"}
    lessons_ok = False
    max_rule = 0
    lesson_count = 0
    dup_ids: list[str] = []
    if lessons_p.is_file():
        seen_lids: set[str] = set()
        schema_valid = True
        for raw_ln in lessons_p.read_text(encoding="utf-8").splitlines():
            s = raw_ln.strip()
            if not s:
                continue
            try:
                obj = json.loads(s)
            except Exception:
                schema_valid = False
                break
            if not isinstance(obj, dict) or not obj.get("lesson_id"):
                schema_valid = False
                break
            if not (obj.get("discovered_date") or obj.get("timestamp_utc")):
                schema_valid = False
                break
            if not (obj.get("permanent_fix") or obj.get("summary")):
                schema_valid = False
                break
            rn = int(obj.get("rule_number") or 0)
            if rn >= 69 and not strict_new_keys.issubset(obj.keys()):
                schema_valid = False
                break
            lid = str(obj.get("lesson_id") or "")
            if lid in seen_lids:
                dup_ids.append(lid)
            seen_lids.add(lid)
            lesson_count += 1
            if rn > max_rule:
                max_rule = rn
        lessons_ok = schema_valid and len(dup_ids) == 0 and max_rule >= 75 and lesson_count >= 75
    checks["permanent_lessons_ledger_freshness_and_schema"] = {
        "passed": lessons_ok,
        "lesson_count": lesson_count,
        "max_rule_number": max_rule,
        "duplicate_ids": dup_ids,
    }

    # 7. Storefront Contradiction Advisory (read-only telemetry; never mutates live card)
    active_card_p = repo_root / "data" / "published" / "active_sniper_card.json"
    slate_p = repo_root / "apps" / "web" / "lib" / "slate" / "week12-sovereign-sealed-slate.json"
    if active_card_p.is_file() and slate_p.is_file():
        try:
            ac = json.loads(active_card_p.read_text(encoding="utf-8"))
            if ac.get("isPublished") is True and not ac.get("execution_receipt"):
                advisories.append(
                    "STOREFRONT_ADVISORY: data/published/active_sniper_card.json lacks embedded execution_receipt."
                )
        except Exception:
            pass

    large_blobs: list[dict[str, Any]] = []
    for folder_rel in (("data", "engine"), ("data", "audits")):
        folder_p = repo_root.joinpath(*folder_rel)
        if not folder_p.is_dir():
            continue
        for fp in sorted(folder_p.glob("*.json")):
            try:
                sz = fp.stat().st_size
            except OSError:
                continue
            if sz > 5_000_000:
                large_blobs.append({"path": fp.relative_to(repo_root).as_posix(), "size_bytes": int(sz)})

    all_passed = all(bool(c.get("passed")) for c in checks.values())
    report: dict[str, Any] = {
        "schema": "gse_structure_consistency_audit_v1",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "all_passed": all_passed,
        "checks_passed": sum(1 for c in checks.values() if c.get("passed")),
        "checks_total": len(checks),
        "checks": checks,
        "advisories": advisories,
        "telemetry": {
            "large_json_blobs_gt_5mb_count": len(large_blobs),
            "large_json_blobs_gt_5mb": large_blobs,
        },
    }
    if write_output:
        out_p = repo_root / "data" / "audits" / "structure_consistency_latest.json"
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="ascii")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="GSE Structure, Consistency & Quarantine Auditor")
    parser.add_argument("--no-write", action="store_true", help="Do not write structure_consistency_latest.json")
    args = parser.parse_args()

    res = run_structure_consistency_audit(REPO_ROOT, write_output=not args.no_write)
    print(json.dumps({"ok": res["all_passed"], "checks_passed": res["checks_passed"], "checks_total": res["checks_total"], "advisories": res["advisories"]}))
    return 0 if res["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
