"""
Phase 43 Unit & Integration Tests (BK-61..BK-64, MEM-19..MEM-20, 64 Verified Kernels,
20 MCP Tools, 20 Mem0 Rules, 2,140-Chunk LanceDB):
  - BK-61: Interception (2023) Extreme-Script Student-t SGP & Non-Average Coach / Kneel Guard
  - BK-62: The Essential Smart Football + Congelio Ch. 5 Coverage-vs-Concept Scheme Matrix
  - BK-63: Taleb (2020) Fat-Tail Hill Pareto Exponent & 100+ Yard / 25+ DK-Pt Survival Ratio
  - BK-64: Nathan Braun + Congelio Ch. 5 Positional VORP & Fat-Tail Ownership Leverage
"""

from __future__ import annotations

import json

import numpy as np

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.interception_smartfootball_taleb_v14 import (
    bk61_interception_coach_deviation_and_kneel_guard,
    bk61_interception_sgp_extreme_script,
    bk61_student_t_upper_tail_dependence,
    bk62_smart_football_scheme_matchup_matrix,
    bk63_taleb_fat_tail_pareto_ceiling,
    bk64_dfs_positional_vorp_and_leverage,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer


def test_bk61_interception_sgp_tail_and_coach_kneel_guard():
    lam_u = bk61_student_t_upper_tail_dependence(rho=0.60, df=4.0)
    assert lam_u > 0.25

    sgp = bk61_interception_sgp_extreme_script(
        leg_probs=[0.42, 0.45, 0.44],
        script_corr_rho=0.58,
        book_sgp_decimal_payout=5.50,
        coach_2pt_aggression_delta=0.35,
    )
    assert sgp["valid"] is True
    assert sgp["p_true_sgp_adjusted"] > sgp["p_independent"] * 2.0
    assert sgp["beats_sgp_hold"] is True

    guard = bk61_interception_coach_deviation_and_kneel_guard(
        coach_go_for_2_down_14_rate=0.68,
        coach_go_for_4th_rate=0.38,
        seconds_remaining=90.0,
        score_diff_abs=4.0,
        offense_timeouts=0,
        book_drive_td_prob=0.60,
    )
    assert guard["is_non_average_aggressive_coach"] is True
    assert guard["live_book_scoring_overprice_alert"] is True


def test_bk62_smart_football_two_high_vs_man_blitz():
    two_hi = bk62_smart_football_scheme_matchup_matrix(
        def_cover1_man_rate=0.16, def_cover2_zone_rate=0.24, def_cover3_zone_rate=0.22,
        def_cover4_quarters_rate=0.26, def_blitz_rate=0.20, off_air_yards_avg=10.5, off_rpo_rate=0.16,
    )
    assert two_hi["primary_tactical_script"] == "TWO_HIGH_LIGHT_BOX_MESH_AND_RUN"
    assert two_hi["wr1_outside_deep_mult"] < 1.0
    assert two_hi["rb_light_box_rpo_mult"] > 1.0
    assert two_hi["slot_te_mesh_underneath_mult"] > 1.0

    man_b = bk62_smart_football_scheme_matchup_matrix(
        def_cover1_man_rate=0.42, def_cover2_zone_rate=0.10, def_cover3_zone_rate=0.26,
        def_cover4_quarters_rate=0.10, def_blitz_rate=0.38,
    )
    assert man_b["primary_tactical_script"] == "MAN_BLITZ_HOT_ROUTE_AND_WR1_ISO"
    assert man_b["wr1_outside_deep_mult"] > 1.0


def test_bk63_taleb_fat_tail_and_bk64_vorp_leverage():
    rng = np.random.default_rng(123)
    # Heavy right-skewed WR yardage (Lognormal/Pareto-like) -> true +2.5 sigma fat tail at 140+ yds
    wr_yds = rng.lognormal(mean=3.45, sigma=0.85, size=1000)
    ft = bk63_taleb_fat_tail_pareto_ceiling(wr_yds, boom_threshold=140.0)
    assert ft["valid"] is True
    assert ft["hill_pareto_alpha"] < 4.5
    assert ft["fat_tail_to_gaussian_ratio"] > 1.25

    low_own = bk64_dfs_positional_vorp_and_leverage("WR", 5600, 15.8, 10.5, p_boom_fat_tail=0.18, proj_ownership_pct=8.5)
    chalk = bk64_dfs_positional_vorp_and_leverage("WR", 8200, 18.2, 10.5, p_boom_fat_tail=0.16, proj_ownership_pct=28.0)
    assert low_own["gpp_composite_leverage_score"] > chalk["gpp_composite_leverage_score"]


def test_phase43_64_kernels_20_mcp_tools_20_mem0_rules():
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["verified_kernels_count"] == 64
    assert snap["mem0_lessons_count"] >= 20
    assert snap["all_core_proofs_present"] is True

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) == 20
    assert "evaluate_bk61_bk62_interception_and_scheme" in names
    assert "evaluate_bk63_bk64_taleb_fat_tail_and_vorp" in names

    r1 = srv.call_tool("evaluate_bk61_bk62_interception_and_scheme", {
        "leg_probs": [0.45, 0.45], "script_corr_rho": 0.55, "book_sgp_decimal_payout": 3.5,
        "def_cover2_zone_rate": 0.25, "def_cover4_quarters_rate": 0.25,
    })
    assert r1["isError"] is False
    p1 = json.loads(r1["content"][0]["text"])
    assert p1["bk62_scheme_matrix"]["primary_tactical_script"] == "TWO_HIGH_LIGHT_BOX_MESH_AND_RUN"

    r2 = srv.call_tool("evaluate_bk63_bk64_taleb_fat_tail_and_vorp", {
        "historical_scores": [12, 18, 22, 25, 29, 31, 35, 38, 42, 48, 55, 62, 74, 88, 115, 142],
        "boom_threshold": 100.0, "position": "WR", "salary": 5800, "proj_dk_pts": 16.0, "replacement_pts_at_pos": 10.5,
    })
    assert r2["isError"] is False
    p2 = json.loads(r2["content"][0]["text"])
    assert p2["bk63_taleb_fat_tail"]["valid"] is True
    assert p2["bk64_vorp_leverage"]["vorp_pts"] == 5.5
