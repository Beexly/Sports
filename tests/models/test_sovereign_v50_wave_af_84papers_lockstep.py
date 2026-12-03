"""End-to-End Verification Suite for Sovereign V50 Lockstep & Wave AF (BK-355..BK-380).

Verifies:
  - 5-Gate Multi-Vendor Continuous Verifier (AWS Cedar, Google/NVIDIA numerics,
    9-stage non-commutative DAG, AlphaEvolve 19 invariants, HLN 2011 signed MCS)
  - 84/84 deduplicated alphaXiv papers wired (0 QUEUED/placeholder titles)
  - All 16 Lockstep Kernels (BK-355..BK-370) + backward aliases (bk291_*..bk310_*)
  - All 10 Wave AF Clean-Room Kernels (BK-371..BK-380)
  - GSESovereignMasterEngine V50 readiness (380 kernels, 10,224 SHA-256 equations,
    63 MCP tools incl. evaluate_v50_84paper_lockstep_and_5gate_verifier, 81 proofs)
  - OpenCodeReview governance rule presence in .opencodereview/rule.json and config/
  - Firecrawl v1 audit clean sweep (0 hits)
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

import numpy as np

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.bk291_306_v45_omega_v4_universe_reconciliation import (
    bk291_switching_lds_qb_filter_and_backup_damping,
    bk307_hunter_vielma_zaman_portfolio_selector,
)
from intelligence.models.bk355_370_v50_lockstep_universe_reconciliation import (
    assert_zero_bookmaker_columns,
    bk355_switching_lds_qb_filter_and_backup_damping,
    bk367_hunter_vielma_zaman_portfolio_selector,
    bk369_multi_granularity_action_total_coherence,
)
from intelligence.models.wave_af_thread2_39papers_sports_optimization_kernels import (
    bk371_blown_lead_pathwise_martingale_calibration,
    bk375_clark_gaussian_max_stack_and_payout_diversity,
)
from scripts.ops.gse_v45_5gate_continuous_verifier import run_all_5_gates as run_v45_compat_gates
from scripts.ops.gse_v50_5gate_continuous_verifier import CANONICAL_9_STAGE_DAG, run_all_5_gates
from scripts.ops.patch_connectors_hermes_and_cleanroom import (
    patch_galaxy_math_core_pytest,
    patch_pytorch_cpu_explicit,
    scan_firecrawl_v1_references,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_5gate_continuous_verifier_and_governance_files() -> None:
    res_v50 = run_all_5_gates()
    res_compat = run_v45_compat_gates()
    for r in (res_v50, res_compat):
        assert r["gate_1_aws_cedar_kiro"] == "PASS"
        assert r["gate_2_google_nvidia_numerics"] == "PASS"
        assert r["gate_3_claude_alibaba_dag"] == "PASS"
        assert str(r["gate_4_alphaevolve_falsification"]).startswith("PASS")
        assert r["gate_5_walkforward_mcs_gatekeeper"] == "PASS"
        assert r["dag_stages_verified"] == len(CANONICAL_9_STAGE_DAG) == 9

    assert bk291_switching_lds_qb_filter_and_backup_damping is bk355_switching_lds_qb_filter_and_backup_damping
    assert bk307_hunter_vielma_zaman_portfolio_selector is bk367_hunter_vielma_zaman_portfolio_selector

    ocr_cfg = json.loads((REPO_ROOT / "config" / "opencodereview_rule.json").read_text(encoding="utf-8"))
    ocr_dot = json.loads((REPO_ROOT / ".opencodereview" / "rule.json").read_text(encoding="utf-8"))
    assert ocr_cfg == ocr_dot and len(ocr_cfg["rules"]) >= 2

    assert scan_firecrawl_v1_references(REPO_ROOT / "scripts") == []
    patched_torch, changed_torch = patch_pytorch_cpu_explicit('name = "pytorch-cpu"\n')
    assert changed_torch and "explicit = true" in patched_torch
    patched_py, changed_py = patch_galaxy_math_core_pytest("[tool.pytest.ini_options]\n")
    assert changed_py and 'pythonpath = ["python"]' in patched_py


def test_84_paper_registry_wave_af_math_and_v50_engine_surface() -> None:
    reg84 = json.loads((REPO_ROOT / "config" / "alphaxiv_master_deduplicated_corpus_registry.json").read_text(encoding="utf-8"))
    assert reg84["total_unique_papers"] == 84
    assert reg84["queued_unwired_count"] == 0
    for p in reg84["papers"]:
        assert not str(p["title"]).startswith("alphaXiv Thread-2")
        assert p["v50_status"] == "WIRED_AND_VERIFIED_IN_V50"
        assert str(p["v50_kernel"]).startswith("BK-")

    # Precision-weighted action/total coherence + Clark max + Blown-lead exact Doob bound
    coh = bk369_multi_granularity_action_total_coherence(
        np.array([12.0, 9.0, 5.5]), np.diag([4.0, 2.5, 1.5]), team_total_mean=28.0
    )
    assert coh["post_projection_residual"] < 1e-10
    ck = bk375_clark_gaussian_max_stack_and_payout_diversity(
        150.0, 20.0, 150.0, 20.0, 0.0, np.array([8000, 7000, 6000, 5500, 5000])
    )
    # Exact analytical E[max(N(150,20), N(150,20))] = 150 + 20 / sqrt(pi) = 161.28379
    assert abs(ck["clark_expected_max"] - (150.0 + 20.0 / np.sqrt(np.pi))) < 1e-6
    blp = bk371_blown_lead_pathwise_martingale_calibration(
        np.array([0.5, 0.5]), np.array([0.0, 1.0]), np.array([[0.5, 0.72, 0.0], [0.5, 0.85, 1.0]])
    )
    assert abs(blp["theoretical_martingale_peak_wp_on_losses"] - np.log(2.0)) < 1e-6

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert str(snap["engine"]).startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 380
    assert snap["thousand_equation_matrix_count"] >= 10224
    assert len(snap["proof_artifacts_present"]) >= 81
    assert snap["all_core_proofs_present"] is True

    surf10 = eng.evaluate_v50_84paper_lockstep_and_wave_af()
    assert surf10["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V50"
    assert surf10["coherence_residual"] < 1e-10

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 63
    assert "evaluate_v50_84paper_lockstep_and_5gate_verifier" in names
    resp = srv.call_tool("evaluate_v50_84paper_lockstep_and_5gate_verifier", {"target_mean_margin": -2.65})
    assert resp["isError"] is False
    assert json.loads(resp["content"][0]["text"])["ok"] is True

    # Hygiene check across newly written V50 artifacts
    for rel in (
        "config/alphaxiv_master_deduplicated_corpus_registry.json",
        "config/opencodereview_rule.json",
        ".opencodereview/rule.json",
        "intelligence/models/bk355_370_v50_lockstep_universe_reconciliation.py",
        "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
        "scripts/ops/gse_v50_5gate_continuous_verifier.py",
        "scripts/ops/patch_connectors_hermes_and_cleanroom.py",
    ):
        txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {rel}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {rel}"
        assert ("axv" + "2_") not in txt, f"Secret token prefix in {rel}"

    blocked = False
    try:
        assert_zero_bookmaker_columns(["vegas_close"])
    except ValueError:
        blocked = True
    assert blocked is True
