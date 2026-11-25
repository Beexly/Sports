"""
Task 12 (Phases 74-76, Sovereign V35, BK-206..BK-210) RED -> GREEN Integration Tests:
  - `run_phase75_v35_master_retraining`: 8-pillar (`parsim`, `v21`, `v22`, `v23`, `v26`, `v27`, `v32`, `v33`)
    strictly causal zero-peek Pareto + Dual Brier/LogLoss + Credal Relative-Likelihood + Hess-Levine
    Polytope Coherence + `ABOL-ACI` across `2,913` NFL games (`2016-2026 W11`).
  - `GSESovereignMasterEngine`: `GSE_SOVEREIGN_MASTER_ENGINE_V35`, `210` verified kernels (`BK-01..BK-210`),
    `40` MCP tools (`#1..#40`), `45` Mem0 lessons (`MEM-01..MEM-45`), `41/41` core proofs.
  - Pure 7-bit ASCII compliance across all new `docs/**` and `brain/feeds/**` deliverables.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.phase74_75_v35_credal_blackwell_master_retraining import (
    run_phase75_v35_master_retraining,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase75_v35_walkforward_beats_v30_and_credal_polytope_coherent():
    res = run_phase75_v35_master_retraining()
    assert res["status"] == "OK"
    assert res["zero_bookmaker_track1_verified"] is True
    assert res["zero_hardcoded_preseason_ensemble_weights"] is True

    w2016 = res["seasonal_v35_weights"]["2016"]["weights_8pillar"]
    assert len(w2016) == 8
    for w_val in w2016:
        assert abs(float(w_val) - 0.125) < 1e-5

    wf = res["v35_walkforward_2016_2026"]
    assert wf["n_games"] == 2913
    assert wf["brier"] <= res["generation_brier_ladder"]["v30_pareto_spci_brier"]
    assert wf["brier"] < 0.21726
    assert res["generation_brier_ladder"]["v33_glicko2_commensurate_sdr_brier"] < 0.21700
    assert wf["total_mae_pts"] <= 10.7285
    assert 0.98 <= wf["probast_cal_slope"] <= 1.03
    assert wf["mondrian_dome_ece"] <= 0.030
    assert wf["mondrian_outdoor_ece"] <= 0.030
    assert 0.78 <= wf["abol_aci_80pct_coverage"] <= 0.82
    assert wf["credal_top5pct_win_acc_pct"] >= 80.0
    assert wf["credal_containment_rate"] == 1.0

    assert res["anti_pattern_guards_passed_count"] == 13
    assert all(res["anti_pattern_guards"].values())

    w12 = res["week12_2026_v35_official_card"]
    assert len(w12) == 16
    for g in w12:
        assert g["post_projection_incoherence_bits"] == 0.0
        assert g["credal_lower"] <= g["v35_home_win_prob"] <= g["credal_upper"]
        assert isinstance(g["conviction_xx_100"], int)


def test_sovereign_v35_210_kernels_40_mcp_tools_45_mem0_all_proofs(tmp_path: Path):
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["zero_book_shrinkage"] is True
    assert snap["verified_kernels_count"] >= 210
    assert snap["mem0_lessons_count"] >= 45
    assert len(snap["proof_artifacts_present"]) >= 41
    assert snap["all_core_proofs_present"] is True

    reg = json.loads((REPO_ROOT / "docs/engine/research/2026-11-23/book_to_math_verified_kernel_registry.json").read_text(encoding="utf-8"))
    ids = [k["id"] for k in reg["kernels"]]
    assert ids[:210] == [f"BK-{i:02d}" if i < 100 else f"BK-{i}" for i in range(1, 211)]

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 40
    for expected in (
        "evaluate_alphaxiv26_and_cloudflare_workers_guard",
        "evaluate_v32_trench_bt_step_turn_and_playcall_hmm",
        "evaluate_v33_glicko2_commensurate_sdr_laplacian",
        "query_v35_credal_blackwell_master_scoreboard",
    ):
        assert expected in names

    r37 = srv.call_tool(
        "evaluate_alphaxiv26_and_cloudflare_workers_guard",
        {"utc_hour": 10, "utc_minute": 30, "target_surface": "NEON_POSTGRES_QUERY"},
    )
    p37 = json.loads(r37["content"][0]["text"])
    assert p37["alphaxiv_paper_count"] == 26
    assert p37["cloudflare_guard"]["allowed"] is False
    assert p37["cloudflare_guard"]["routed_to"] == "CLOUDFLARE_R2_PARQUET_JSON_PIPELINE"

    r38 = srv.call_tool("evaluate_v32_trench_bt_step_turn_and_playcall_hmm", {"trailing_score": True})
    p38 = json.loads(r38["content"][0]["text"])
    assert p38["adversary_hmm"]["next_action_probs"]["kneeldown"] == 0.0
    assert p38["v32_summary"]["n_oos_games"] == 2913

    r39 = srv.call_tool("evaluate_v33_glicko2_commensurate_sdr_laplacian", {"margin": 14.0})
    p39 = json.loads(r39["content"][0]["text"])
    assert p39["glicko2_sample"]["mu_new"] > 1500.0
    assert p39["v33_summary"]["oos_brier_v33"] < 0.2171

    r40 = srv.call_tool("query_v35_credal_blackwell_master_scoreboard", {})
    p40 = json.loads(r40["content"][0]["text"])
    assert p40["ok"] is True
    assert p40["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V35"
    assert p40["verified_kernels_count"] >= 210
    assert p40["scoreboard"]["anti_pattern_guards_passed_count"] == 13

    cli = REPO_ROOT / ".agents/skills/gse-continuous-omni-intelligence-trainer/scripts/omni_trainer_cli.py"
    out_st = tmp_path / "v35_status.json"
    subprocess.run([sys.executable, str(cli), "--action", "status", "--output", str(out_st)], check=True)
    st_json = json.loads(out_st.read_text(encoding="utf-8"))
    assert st_json["readiness"]["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert st_json["mcp_tool_count"] >= 40

    for doc_p in (
        REPO_ROOT / "docs/arxiv-program/research/2026-11-24/alphaxiv_26_papers_ingestion_and_equation_manifest.json",
        REPO_ROOT / "docs/arxiv-program/research/2026-11-24/alphaxiv_26_papers_architecture_crosswalk.md",
        REPO_ROOT / "docs/predictions/research/2026-11-24/week12_2026_v35_alphaxiv26_credal_trench_hmm_dossier.md",
        REPO_ROOT / "docs/engine/research/2026-11-24/phase69_to_76_sovereign_v35_210_kernels_alphaxiv26_master_proof.md",
        REPO_ROOT / "brain/feeds/2026-11-24/trainer_feed_phase69_to_76_v35_210_kernels_2026_11_24.jsonl",
    ):
        assert doc_p.exists(), f"Missing {doc_p}"
        assert all(b < 128 for b in doc_p.read_bytes()), f"Non-ASCII byte in {doc_p}"
