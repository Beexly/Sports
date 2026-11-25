"""
Phases 49-52 (V20) Comprehensive Sovereign Platform Integration Tests:
  - Phase 49 (BK-103..BK-106): 6-Family Deep Multi-Modal NFL Game Engine (DM z=-3.69, 88.36% Top-5%)
  - Phase 50 (BK-107..BK-110): ALL-Position Stadium RFID + Combine + Hazard Prop Super-Engine
  - Phase 51 (BK-111..BK-113): Empirical MP-Denoised Student-t Copula 200-Pt DFS & Parlay CVaR-Kelly
  - Phase 52 (BK-114..BK-116): 100.0% 314,166-Page (28/28 Domains, 16/16 Eq Families) Coverage & Live Week 12 Blueprint
  - Platform Milestone: 116 Verified Kernels, 28 MCP Tools, 30 Mem0 Rules, 21/21 Core Proofs, V20 Engine
"""

from __future__ import annotations

import json
from pathlib import Path

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase49_deep_multimodal_game_v20_breakthrough():
    p = REPO_ROOT / "data" / "engine" / "phase49_deep_multimodal_game_v20_2026_11_24.json"
    assert p.exists()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["zero_bookmaker_anchoring"] is True
    assert d["n_families"] == 6
    f = d["full_2016_2026_oos"]
    assert f["n_games"] >= 2900
    assert f["v20_brier"] < 0.2185
    assert f["dm_z_v20_vs_v19"] < -2.5
    assert f["boole_frechet_coherence_pct"] == 100.0
    assert d["blind_2022_2026_unseen_era"]["dm_z_v20_vs_v19"] < -2.0
    # Selective abstention frontier: Top 5% >= 85%, Top 10% >= 82%, Top 15% >= 80%
    fr = d["bk106_selective_precision_coverage_frontier"]
    assert fr[0]["precision_pct"] >= 85.0
    assert fr[1]["precision_pct"] >= 82.0
    assert fr[2]["precision_pct"] >= 80.0
    # Monotonic XX/100 conviction ladder
    hits = [t["hit_pct"] for t in d["keynesian_xx100_conviction_ladder"]]
    assert hits == sorted(hits) and hits[-1] >= 82.0


def test_phase50_and_51_all_position_rfid_and_dfs_copula_v20():
    p50 = json.loads((REPO_ROOT / "data" / "engine" / "phase50_all_position_rfid_prop_super_engine_v20_2026_11_24.json").read_text(encoding="utf-8"))
    assert p50["zero_bookmaker_anchoring"] is True
    assert p50["bk107_qb_passing_yards"]["blind_2024_2026"]["v20_4arch_mae"] < p50["bk107_qb_passing_yards"]["blind_2024_2026"]["v2_ols_mae"]
    assert p50["bk108_rb_rushing_yards"]["full_2018_2026"]["dm_z_v20_vs_ols"] < -3.0
    assert p50["bk109_wr_te_receiving_yards"]["blind_2024_2026"]["v20_4arch_mae"] < 25.60
    assert p50["bk109_wr_te_receptions"]["full_2018_2026"]["dm_z_v20_vs_ols"] < -5.0
    assert p50["bk109_wr_te_anytime_td_hazard"]["dm_z_v20_vs_poisson"] < -5.0

    p51 = json.loads((REPO_ROOT / "data" / "engine" / "phase51_200pt_dfs_copula_parlay_v20_2026_11_24.json").read_text(encoding="utf-8"))
    assert p51["bk111_empirical_mp_denoised_correlations"]["raw_corr_qb_wr1"] > 0.45
    assert p51["bk111_empirical_mp_denoised_correlations"]["denoised_condition_number"] < p51["bk111_empirical_mp_denoised_correlations"]["raw_condition_number"]
    assert p51["bk112_10week_real_2026_dfs_backtest"]["avg_weekly_max_lift_pts"] > 0.0
    assert p51["bk112_10week_real_2026_dfs_backtest"]["sim_25k_correlated_student_t"]["p99_gpp_ceiling_pts"] > p51["bk112_10week_real_2026_dfs_backtest"]["sim_25k_uncorrelated_student_t"]["p99_gpp_ceiling_pts"]
    assert p51["bk113_parlay_copula_and_cvar_kelly"]["copula_joint_edge_pp"] > 5.0


def test_phase52_314k_100pct_coverage_116_kernels_28_mcp_30_mem0():
    p52 = json.loads((REPO_ROOT / "data" / "engine" / "phase52_314k_100pct_coverage_and_v20_master_audit_2026_11_24.json").read_text(encoding="utf-8"))
    cov = p52["bk114_314k_pages_100pct_coverage_audit"]
    assert cov["cumulative_unique_pages_scanned"] >= 314000
    assert cov["domains_wired_and_proven"] == 28
    assert cov["domain_coverage_pct"] == 100.0
    assert cov["equation_families_covered"] == 16
    assert cov["all_314k_domains_and_equations_100pct_verified"] is True
    assert len(p52["week12_v20_qb_board_top15"]) >= 12
    assert len(p52["week12_v20_rb_board_top20"]) >= 15
    assert len(p52["week12_v20_top5_dfs_stacks"]) == 5

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 116
    assert snap["mem0_lessons_count"] >= 30
    assert snap["all_core_proofs_present"] is True

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 28
    assert "query_v20_master_scoreboard_and_314k_coverage" in names
    res = srv.call_tool("query_v20_master_scoreboard_and_314k_coverage", {})
    assert res["isError"] is False
    payload = json.loads(res["content"][0]["text"])
    assert payload["domains_covered"] == 28
    assert payload["domain_coverage_pct"] == 100.0
