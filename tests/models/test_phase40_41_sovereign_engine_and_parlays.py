"""
Phase 40-41 Unit & Integration Tests:
  - GSESovereignMasterEngine unified 5-surface orchestration
  - BK-54 Cross-Game Ultra-Sniper 2-Leg & 3-Leg Parlay builder/grader
  - 54 Verified Kernels (BK-01..BK-54) & 16 MCP Tools & 16 Mem0 Episodic Rules
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.four_week_realbook_and_parlay_sniper_v12 import (
    build_and_grade_ultrasniper_parlays,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk54_cross_game_parlay_builder_and_strict_distinct_matchups():
    cards = {
        "2026_W11": [
            {"player": "Player A", "matchup": "BUF_KC", "market": "rec_yds", "side": "OVER", "line": 55.5, "odds": -115, "won": True},
            {"player": "Player B", "matchup": "DET_CHI", "market": "receptions", "side": "UNDER", "line": 4.5, "odds": -120, "won": True},
            {"player": "Player C", "matchup": "SF_SEA", "market": "rush_yds", "side": "OVER", "line": 68.5, "odds": -110, "won": True},
            {"player": "Player D", "matchup": "BUF_KC", "market": "receptions", "side": "UNDER", "line": 3.5, "odds": -115, "won": False},
        ]
    }
    res = build_and_grade_ultrasniper_parlays(cards, max_legs_to_pair=4)
    # BUF_KC cannot pair with BUF_KC -> 5 valid 2-legs (out of C(4,2)=6)
    assert res["cross_game_ultrasniper_2leg_parlays"]["n"] == 5
    # 3-legs with 3 distinct matchups: (A,B,C) [WIN] and (D,B,C) [LOSS] -> 2 valid 3-legs
    assert res["cross_game_ultrasniper_3leg_parlays"]["n"] == 2
    assert res["cross_game_ultrasniper_3leg_parlays"]["wins"] == 1
    assert res["cross_game_ultrasniper_3leg_parlays"]["units"] > 2.0


def test_phase41_sovereign_master_engine_all_surfaces():
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["zero_book_shrinkage"] is True
    assert snap["verified_kernels_count"] >= 54
    assert snap["mem0_lessons_count"] >= 16
    assert snap["all_core_proofs_present"] is True

    p40_path = REPO_ROOT / "data" / "engine" / "phase40_4week_realbook_and_parlay_sniper_v12_2026_11_23.json"
    p40 = json.loads(p40_path.read_text(encoding="utf-8"))
    comb = p40["four_week_real_sportsbooks_combined_w6_w9_w10_w11"]
    assert comb["total_with_w6_prizepicks"] >= 2500
    assert comb["bk42_ultra_sniper_4week"]["hit_rate"] >= 0.70
    assert comb["bk42_ultra_sniper_4week"]["roi_pct"] > 0.0
    assert p40["bk54_ultrasniper_parlays_4week"]["cross_game_ultrasniper_2leg_parlays"]["roi_pct"] > 0.0
    assert p40["bk54_ultrasniper_parlays_4week"]["cross_game_ultrasniper_3leg_parlays"]["roi_pct"] > 0.0

    # Surface 1 + 4: Prop Ultra-Sniper + PrizePicks EV + Parlays
    cands = [
        {"player": "A.St.Brown", "matchup": "CHI_DET", "market": "rec_yds", "side": "OVER", "line": 74.5, "odds": -115, "p_pure_side": 0.68, "pure_edge_vs_book": 0.08, "unanimous": True, "weighted_cat_bk33": 6.4, "conformal_z_bk33": 1.3, "won": True},
        {"player": "J.Cook", "matchup": "BUF_KC", "market": "rush_yds", "side": "OVER", "line": 64.5, "odds": -112, "p_pure_side": 0.66, "pure_edge_vs_book": 0.07, "unanimous": True, "weighted_cat_bk33": 6.1, "conformal_z_bk33": 1.1, "won": True},
        {"player": "RoleShockGuy", "matchup": "NYG_DAL", "market": "rush_yds", "side": "UNDER", "line": 85.5, "odds": -115, "p_pure_side": 0.85, "pure_edge_vs_book": 0.30, "unanimous": True, "weighted_cat_bk33": 7.0, "conformal_z_bk33": 2.0, "won": False},
    ]
    prop_out = eng.evaluate_prop_card_and_parlays(cands)
    # RoleShockGuy MUST be auto-quarantined by MEM-09 (>12% divergence)!
    selected_names = [x["player"] for x in prop_out["ultrasniper_card"]]
    assert "RoleShockGuy" not in selected_names
    assert set(selected_names) == {"A.St.Brown", "J.Cook"}
    assert len(prop_out["recommended_2leg_parlays"]) == 1

    # Surface 3: Live In-Game Bayesian Arb + RZ-Stall Stack
    live_out = eng.evaluate_live_ingame_opportunity(
        obs_val=14.0, elapsed_frac=0.50, pregame_mu=88.0, pregame_sigma=28.0, live_line=58.5,
        q1_total_pts=0.0, fgs_made_so_far=3,
    )
    assert live_out["live_bayesian_arb"]["recommended_side"] == "UNDER"
    assert live_out["rz_stall_stack"]["expected_roi_pct"] > 0.0
    assert live_out["rz_stall_stack"]["is_positive_ev_stack"] is True


def test_phase41_mcp_server_16_tools():
    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) == 16
    assert "evaluate_bk51_goto_and_pickem_ev" in names
    assert "evaluate_bk52_eyi_football_physics" in names

    r1 = srv.call_tool("evaluate_bk51_goto_and_pickem_ev", {"over_odds": -125, "under_odds": -105, "true_leg_prob": 0.62, "payout_mode": "prizepicks_5flex"})
    assert r1["isError"] is False
    p1 = json.loads(r1["content"][0]["text"])
    assert p1["pickem_ev"]["passes_3pct_ev_gate"] is True

    r2 = srv.call_tool("evaluate_bk52_eyi_football_physics", {"under_center_epa": 0.38, "shotgun_epa": -0.04, "route_participation_pct": 0.85, "tprr": 0.12})
    assert r2["isError"] is False
    p2 = json.loads(r2["content"][0]["text"])
    assert p2["is_cardio_buy_low"] is True
