"""Tests for GSE Structural Consistency, Manifest Signal Integrity & Unified Quarantine Parity."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from scripts.ops.audit_structure_and_consistency import (
    SENTINEL_BENIGN_ALLOWLISTED,
    SENTINEL_OFFENSIVE_REPOS,
    run_structure_consistency_audit,
)
from scripts.ops.gse_autonomous_frontier_harvester import is_quarantined_offensive_item
from scripts.ops.gse_master_connector_orchestrator import run_doctor
from scripts.ops.gse_omni_research_harvester import classify_repo_safety_and_license

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_presim_manifest_nonzero_signals_v66_and_canonical_sha() -> None:
    man_path = REPO_ROOT / "data" / "engine" / "pregame_presim_master_dag_manifest_2026_11_26.json"
    assert man_path.is_file()
    man = json.loads(man_path.read_text(encoding="ascii"))

    man_sha = str(man.get("manifest_sha256") or "")
    canon = json.dumps({k: v for k, v in man.items() if k != "manifest_sha256"}, sort_keys=True, separators=(",", ":")).encode("ascii")
    assert hashlib.sha256(canon).hexdigest() == man_sha
    assert any(tag in str(man.get("sovereign_version") or "") for tag in ("V66", "V67", "V68", "V69", "V7"))
    assert man["counts"]["active_sovereign_kernels"] >= 599
    assert man["counts"]["live_breaking_news_radar_signals"] == 37

    sigs = man["live_37_breaking_news_signals"]
    assert len(sigs) == 37
    nonzero = sum(
        1
        for s in sigs
        if abs(float(s.get("off_epa_delta", 0.0))) > 0.0 or abs(float(s.get("def_epa_delta", 0.0))) > 0.0
    )
    assert nonzero >= 30


def test_unified_harvester_quarantine_parity_both_surfaces() -> None:
    for bad in SENTINEL_OFFENSIVE_REPOS:
        f_blk, _ = is_quarantined_offensive_item(bad, "")
        o_res = classify_repo_safety_and_license(bad, "", "MIT")
        assert f_blk is True, f"frontier harvester missed {bad}"
        assert o_res["offensive_or_malware_quarantined"] is True, f"omni harvester missed {bad}"

    for good in SENTINEL_BENIGN_ALLOWLISTED:
        f_blk, _ = is_quarantined_offensive_item(good, "")
        o_res = classify_repo_safety_and_license(good, "", "MIT")
        assert f_blk is False, f"frontier harvester falsely blocked {good}"
        assert o_res["offensive_or_malware_quarantined"] is False, f"omni harvester falsely blocked {good}"


def test_master_presim_graph_evicted_extremist_repo_from_inspected() -> None:
    graph_path = REPO_ROOT / "data" / "audits" / "master_presim_graph_latest.json"
    assert graph_path.is_file()
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    assert int(graph["equations_and_kernels"]["max_bk_id"]) >= 586
    fri = graph["frontier_repo_inspection"]
    inspected_low = {str(r).lower() for r in fri["inspected_repos"]}
    quarantined_low = {str(r).lower() for r in fri["quarantined_repos"]}
    assert "hawkar-usls/janus-demiurge" not in inspected_low
    assert "hawkar-usls/janus-demiurge" in quarantined_low


def test_structure_consistency_audit_and_connector_doctor_offline() -> None:
    audit = run_structure_consistency_audit(REPO_ROOT, write_output=False)
    assert audit["all_passed"] is True, audit
    assert audit["checks_passed"] == audit["checks_total"] == 10
    assert "telemetry" in audit
    assert isinstance(audit["telemetry"]["large_json_blobs_gt_5mb"], list)
    assert audit["telemetry"]["large_json_blobs_gt_5mb_count"] == len(audit["telemetry"]["large_json_blobs_gt_5mb"])

    doc = run_doctor(REPO_ROOT, offline=True)
    assert doc["wiring_integrity_guard"]["ok"] is True
    assert doc["structure_consistency_audit"]["ok"] is True
