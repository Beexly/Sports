"""
Task 8 (Phase 60, Sovereign V25) Integration Tests:
  - `GSESovereignMasterEngine`: `GSE_SOVEREIGN_MASTER_ENGINE_V25`, `148` verified kernels (`BK-01..BK-148`),
    `35` Mem0 episodic rules (`MEM-01..MEM-35`), `27/27` core proof artifacts present.
  - `GSEIntelligenceMCPServer`: `32` MCP tools including `#29..#32` (`evaluate_omega_v4_switching_naci`,
    `evaluate_k01_k25_spec_kernels`, `run_sheaf_multisource_consistency_audit`, `query_v25_pareto_ville_scoreboard`).
  - Reusable `.agents/skills/gse-continuous-omni-intelligence-trainer/scripts/omni_trainer_cli.py`.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_sovereign_v25_readiness_148_kernels_35_mem0_all_proofs():
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["zero_book_shrinkage"] is True
    assert snap["verified_kernels_count"] >= 148
    assert snap["mem0_lessons_count"] >= 35
    assert len(snap["proof_artifacts_present"]) >= 27
    assert snap["all_core_proofs_present"] is True


def test_mcp_32_tools_v25_dispatch():
    srv = GSEIntelligenceMCPServer()
    tools = srv.list_tools()
    names = {t["name"] for t in tools}
    assert len(names) >= 32
    for expected in (
        "evaluate_omega_v4_switching_naci",
        "evaluate_k01_k25_spec_kernels",
        "run_sheaf_multisource_consistency_audit",
        "query_v25_pareto_ville_scoreboard",
    ):
        assert expected in names

    r_sheaf = srv.call_tool(
        "run_sheaf_multisource_consistency_audit",
        {"espn_vec": [26.0, 22.0, 31.0], "nflverse_vec": [26.0, 22.0, 31.0], "pfr_vec": [26.0, 22.0, 31.0]},
    )
    assert r_sheaf["isError"] is False
    assert json.loads(r_sheaf["content"][0]["text"])["diagnostic_class"] == "consistent"

    r_omega = srv.call_tool("evaluate_omega_v4_switching_naci", {"injury_updates": {"KC": {"qb_out": True, "backup_plays": 40}}})
    assert r_omega["isError"] is False
    p_omega = json.loads(r_omega["content"][0]["text"])
    assert p_omega["self_test"]["self_test_passed"] is True
    assert len(p_omega["week12_card"]["week12_games"]) == 16

    r_k25 = srv.call_tool("evaluate_k01_k25_spec_kernels", {"home_def_spine_loss": 0.75, "away_def_spine_loss": 0.75})
    assert r_k25["isError"] is False
    p_k25 = json.loads(r_k25["content"][0]["text"])
    assert p_k25["hessian_spine"]["veto_un_catalyzed_under"] is True
    assert p_k25["trench_survival"]["s_pocket_indep"] <= p_k25["trench_survival"]["naive_arithmetic_mean5"]

    r_v25 = srv.call_tool("query_v25_pareto_ville_scoreboard", {})
    assert r_v25["isError"] is False
    p_v25 = json.loads(r_v25["content"][0]["text"])
    assert p_v25["ok"] is True
    assert p_v25["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V25"
    assert p_v25["verified_kernels_count"] >= 148
    assert p_v25["scoreboard"]["anti_pattern_guards_passed_count"] == 13


def test_reusable_omni_trainer_skill_cli(tmp_path: Path):
    cli = REPO_ROOT / ".agents" / "skills" / "gse-continuous-omni-intelligence-trainer" / "scripts" / "omni_trainer_cli.py"
    out_file = tmp_path / "status_v25.json"
    proc = subprocess.run(
        [sys.executable, str(cli), "--action", "status", "--output", str(out_file)],
        capture_output=True,
        text=True,
        check=True,
    )
    meta = json.loads(proc.stdout)
    assert meta["ok"] is True
    saved = json.loads(out_file.read_text(encoding="utf-8"))
    assert saved["readiness"]["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert saved["mcp_tool_count"] >= 32
