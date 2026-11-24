"""
Task 7b (Phase 68, Sovereign V30) Integration & Governance Tests:
  - `GSESovereignMasterEngine`: `GSE_SOVEREIGN_MASTER_ENGINE_V30`, `180` verified kernels (`BK-01..BK-180`),
    `40` Mem0 episodic rules (`MEM-01..MEM-40`), `36/36` core proof artifacts present.
  - `GSEIntelligenceMCPServer`: `36` MCP tools including `#33..#36` (`evaluate_motif_hapm_marcel_kiro_gate`,
    `evaluate_v27_bivariate_poisson_kicker_spci`, `evaluate_v28_v29_dirichlet_vacancy_lateswap_devig`,
    `query_v30_master_scoreboard_and_falsifier_lab`).
  - Pure 7-bit ASCII compliance on all 2026-11-24 docs and trainer feeds + `omni_trainer_cli.py`.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_sovereign_v30_readiness_180_kernels_40_mem0_36_proofs():
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["zero_book_shrinkage"] is True
    assert snap["verified_kernels_count"] >= 180
    assert snap["mem0_lessons_count"] >= 40
    assert len(snap["proof_artifacts_present"]) >= 36
    assert snap["all_core_proofs_present"] is True

    reg_path = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-23" / "book_to_math_verified_kernel_registry.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    ids = [k["id"] for k in reg["kernels"]]
    assert ids[:180] == [f"BK-{i:02d}" if i < 100 else f"BK-{i}" for i in range(1, 181)]


def test_mcp_36_tools_v30_dispatch():
    srv = GSEIntelligenceMCPServer()
    tools = srv.list_tools()
    names = {t["name"] for t in tools}
    assert len(names) >= 36
    for expected in (
        "evaluate_motif_hapm_marcel_kiro_gate",
        "evaluate_v27_bivariate_poisson_kicker_spci",
        "evaluate_v28_v29_dirichlet_vacancy_lateswap_devig",
        "query_v30_master_scoreboard_and_falsifier_lab",
    ):
        assert expected in names

    r33 = srv.call_tool(
        "evaluate_motif_hapm_marcel_kiro_gate",
        {
            "action_type": "FILE_AWS_ACTIVATE",
            "kiro_decision_pending": True,
            "source_name": "Statyx",
            "raw_note": "Use promo GHATZ25 on Statyx",
        },
    )
    assert r33["isError"] is False
    p33 = json.loads(r33["content"][0]["text"])
    assert p33["governance"]["allowed"] is False
    assert "GHATZ25" not in p33["governance"]["sanitized_note"]
    assert p33["motif_bundle_summary"]["analytics_csv_count"] == 19
    assert p33["motif_bundle_summary"]["corpus_running_total_manifest"] == 14286

    r34 = srv.call_tool(
        "evaluate_v27_bivariate_poisson_kicker_spci",
        {"lam_home_td": 2.4, "lam_away_td": 2.1, "lam_shared": 0.25, "win_rate_claim": 0.55},
    )
    assert r34["isError"] is False
    p34 = json.loads(r34["content"][0]["text"])
    assert abs(p34["bivariate_score_grid"]["pmf_sum"] - 1.0) < 1e-8
    assert p34["bivariate_score_grid"]["score_covariance"] > 0.0
    assert len(p34["week12_kicker_top12"]) == 12
    assert 950 <= p34["sample_cert"]["n_required_80pct_power_one_sided_95"] <= 1450

    r35 = srv.call_tool(
        "evaluate_v28_v29_dirichlet_vacancy_lateswap_devig",
        {"odds_home": -125.0, "odds_away": 105.0, "team_td_budget": 2.6},
    )
    assert r35["isError"] is False
    p35 = json.loads(r35["content"][0]["text"])
    assert abs(sum(p35["dirichlet_vacancy"]["active_shares"]) - 1.0) < 1e-6
    assert abs(sum(p35["dirichlet_vacancy"]["player_expected_tds"]) - 2.6) < 1e-5
    assert set(p35["evstrike_devig"]["methods"].keys()) >= {
        "multiplicative",
        "additive",
        "power",
        "shin",
        "goto_flb",
    }

    r36 = srv.call_tool("query_v30_master_scoreboard_and_falsifier_lab", {})
    assert r36["isError"] is False
    p36 = json.loads(r36["content"][0]["text"])
    assert p36["ok"] is True
    assert p36["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V30"
    assert p36["verified_kernels_count"] >= 180
    assert p36["v30_scoreboard"]["anti_pattern_guards_passed_count"] == 13
    assert p36["falsifier_lab"]["n_studies"] == 6
    assert len(p36["week12_dst_top12"]) == 12


def test_omni_trainer_cli_v30_and_pure_ascii_deliverables(tmp_path: Path):
    cli = REPO_ROOT / ".agents" / "skills" / "gse-continuous-omni-intelligence-trainer" / "scripts" / "omni_trainer_cli.py"
    out_status = tmp_path / "status_v30.json"
    subprocess.run([sys.executable, str(cli), "--action", "status", "--output", str(out_status)], check=True)
    saved = json.loads(out_status.read_text(encoding="utf-8"))
    assert saved["readiness"]["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert saved["mcp_tool_count"] >= 36

    out_sb = tmp_path / "sb_v30.json"
    subprocess.run([sys.executable, str(cli), "--action", "pareto-scoreboard", "--output", str(out_sb)], check=True)
    sb = json.loads(out_sb.read_text(encoding="utf-8"))
    assert sb["schema"].endswith("_MASTER_SCOREBOARD")

    ascii_targets = [
        REPO_ROOT / "docs" / "data-sources" / "research" / "2026-11-24" / "motif_sweeps_ftn_evstrike_statyx_rune_charter.json",
        REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-24" / "week12_2026_v30_motif_sweep_360_kicker_dst_dfs_dossier.md",
        REPO_ROOT / "docs" / "engine" / "research" / "2026-11-24" / "phase61_to_68_sovereign_v30_180_kernels_motif_master_proof.md",
        REPO_ROOT / "brain" / "feeds" / "2026-11-24" / "trainer_feed_phase61_to_68_v30_180_kernels_2026_11_24.jsonl",
    ]
    for p in ascii_targets:
        assert p.exists(), f"Missing deliverable: {p}"
        raw = p.read_bytes()
        assert all(b < 128 for b in raw), f"Non-ASCII byte detected in {p}"
