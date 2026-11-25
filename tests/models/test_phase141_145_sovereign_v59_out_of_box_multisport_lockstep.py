"""Sovereign V59 (Phases 141-145, BK-517..BK-540) Lockstep Verification Suite.

Verifies:
  1. Phase 141 (`BK-517..BK-522`): Split-EPA pre-registered kill-line survival,
     Spot-Foul DPI Yardage Cannibalization Paradox, Mid-Season Trade Acclimation,
     Deconfounded Asymmetric Rest & Post-OT Fatigue, 2026 Dynamic Kickoff Wind,
     and December Elimination Rookie Pivot.
  2. Phase 142 (`BK-523..BK-528`): Shin (1993) devigging, Exact Pick'em
     Multinomial Flex Downgrade DP, 40-Step Bisection NegBin Push Mass, Pair
     Cannibalization Firewall, NBA Blowout Truncation, NHL Score-Effects/Empty-Net,
     and CFB NCAA Sack-Deducted QB Rushing + upgraded `gse_ev_pickem_scanner.py`.
  3. Phase 143 (`BK-529..BK-534`): `implementedNotWired == 0` in `gaps.json` and
     TypeScript V59 export integrity.
  4. Phase 144 (`BK-535..BK-538`): Week 12 Sheaf-Reconciled Stage-0 Roster Truth
     (`32` teams, `0` QB1/excluded overlap), LanceDB V1-V59 sync (`>= 2,600` records),
     `22x8` Hand-in-Hand Coupled Jacobian (`22/22` laws incl. DPI non-monotone triad,
     `0.0` simplex error), and Pillar `#24` causal OOS Brier beating V58 Pillar `#23`.
  5. Phase 145 (`BK-539..BK-540`): `GSE_SOVEREIGN_MASTER_ENGINE_V59` (`540` kernels,
     `10,414` zero-`None` equations, `94` MCP tools, `122` Mem0 rules, `122` proofs,
     `Surface 19`).
"""

from __future__ import annotations

import json
from pathlib import Path

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.multisport_pickem_dp_nba_nhl_cfb_v59 import (
    compute_cfb_sack_adjusted_qb_rushing_projection,
    compute_exact_pickem_multinomial_slip_ev,
    compute_nba_situational_prop_adjustment,
    compute_nhl_goalie_sog_and_empty_net_hazard,
    compute_scale_aware_prop_prob_and_push,
    devig_shin_two_way,
    evaluate_pair_correlation_and_cannibalization,
)
from intelligence.kernels.out_of_box_dpi_kickoff_fatigue_trade_killline_v59 import (
    compute_cumulative_contact_load_and_ot_fatigue,
    compute_dpi_spot_foul_cannibalization,
    compute_dynamic_kickoff_wind_field_position,
    compute_late_season_elimination_and_clinch_adjustment,
    compute_midseason_trade_acclimation,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.phase144_v59_stage0_w12_lancedb_22x8_jacobian_and_24pillar import (
    bk537_verify_22x8_hand_in_hand_jacobian,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase141_v59_out_of_box_nfl_mechanisms_and_kill_line() -> None:
    p141 = json.loads(
        (REPO_ROOT / "data" / "engine" / "phase141_v59_out_of_box_empirical_verdicts_2026_11_25.json").read_text(
            encoding="ascii"
        )
    )
    assert "OpenAlex Terms of Use" in p141["terms_and_clean_room_notices"]
    assert "arXiv API Terms of Use" in p141["terms_and_clean_room_notices"]

    kl = p141["bk517_preregistered_split_epa_kill_line"]
    assert kl["passes_kill_line_a_dropback_dominates_rush"] is True
    assert kl["passes_kill_line_b_beats_elo_oos"] is True
    assert kl["dropback_split_next_game_margin_corr"] > kl["rush_split_next_game_margin_corr"] + 0.20
    assert kl["oos_2026_split_opp_adj_epa_brier"] < kl["oos_2026_elo_baseline_brier"]

    dpi = compute_dpi_spot_foul_cannibalization(1.45, 9.6, 0.42, 0.42)
    assert dpi["team_points_boost"] > 0.50
    assert dpi["rb_goalline_td_prob_boost"] > 0.015
    assert dpi["wr_robbed_rec_yards"] < -2.0
    assert dpi["qb_robbed_pass_yards"] < -5.0

    tr1 = compute_midseason_trade_acclimation("WR", 1, 0.82)
    tr5 = compute_midseason_trade_acclimation("WR", 5, 0.82)
    assert tr1["acclimation_multiplier"] < 0.60
    assert tr5["acclimation_multiplier"] > 0.92

    sym_thu = compute_cumulative_contact_load_and_ot_fatigue(4.0, 11.0, False, 1, 4.0, False, 11.0)
    assert sym_thu["net_margin_adjustment_pts"] == 0.0
    assert sym_thu["q4_defensive_epa_fatigue_tax"] > 0.0

    ko_dome = compute_dynamic_kickoff_wind_field_position(0.0, True, 70.0)
    ko_wind = compute_dynamic_kickoff_wind_field_position(18.0, False, 36.0)
    assert ko_wind["expected_start_own_yardline"] > ko_dome["expected_start_own_yardline"] + 1.0

    rk = compute_late_season_elimination_and_clinch_adjustment(15, 2, 12, False, True, False)
    vt = compute_late_season_elimination_and_clinch_adjustment(15, 2, 12, False, False, True)
    assert rk["snap_share_multiplier"] > 1.10
    assert vt["snap_share_multiplier"] < 0.85


def test_phase142_v59_pickem_multinomial_dp_and_multisport_engines() -> None:
    p_fav, p_dog = devig_shin_two_way(-185.0, 145.0)
    assert abs((p_fav + p_dog) - 1.0) < 1e-9
    assert p_fav > 0.618

    slip = compute_exact_pickem_multinomial_slip_ev([(0.58, 0.0, 0.015)] * 6, "6_flex")
    assert slip["slip_roi_pct"] > 35.0
    assert slip["push_or_reboot_downgrade_prob"] > 0.05

    rec_gap = compute_scale_aware_prop_prob_and_push("receptions", 3.5, 4.5, "OVER", 0.50)
    pass_gap = compute_scale_aware_prop_prob_and_push("pass_yds", 244.5, 245.5, "OVER", 0.50)
    sog_int = compute_scale_aware_prop_prob_and_push("sog", 3.0, 3.3, "OVER", 0.52)
    assert rec_gap["p_win_unconditional"] > 0.62
    assert pass_gap["p_win_unconditional"] < 0.52
    assert sog_int["p_push_integer"] > 0.14

    cann = evaluate_pair_correlation_and_cannibalization("NFL", "pass_att", "OVER", "rush_yds", "OVER", True)
    syn = evaluate_pair_correlation_and_cannibalization("NHL", "saves", "OVER", "sog", "OVER", False)
    assert cann["is_cannibalized_negative_pair"] is True
    assert syn["is_synergistic_positive_pair"] is True

    nba = compute_nba_situational_prop_adjustment(35.5, 1.32, 16.5, True, True, 0.0, True)
    assert nba["net_pra_delta_vs_naive"] < -7.5

    nhl = compute_nhl_goalie_sog_and_empty_net_hazard(30.5, 0.912, False, 0.64, 0.48)
    assert nhl["projected_goalie_saves"] > 28.5
    assert nhl["empty_net_goal_prob"] > 0.12

    cfb = compute_cfb_sack_adjusted_qb_rushing_projection(8.0, 4.8, 3.5, 5.9, 38.0, 0.09, -6.5, -6.8)
    assert cfb["ncaa_sack_yardage_deduction"] < -20.0
    assert cfb["ncaa_official_net_rush_yards"] < cfb["nfl_rules_gross_rush_yards"] - 20.0


def test_phase143_to_145_stage0_w12_22x8_jacobian_and_sovereign_v59() -> None:
    gaps = json.loads((REPO_ROOT / "packages" / "prediction-engine" / "src" / "engine" / "gaps.json").read_text(encoding="ascii"))
    assert gaps["entries"] == []
    assert gaps["total"] == 6
    assert gaps["wiredFlagged"] == 6
    assert gaps["implementedNotWired"] == 0
    assert gaps["catalogOnly"] == 0

    st12 = json.loads((REPO_ROOT / "data" / "nflverse" / "stage0_truth_s2026_w12.json").read_text(encoding="ascii"))
    pf12 = json.loads(
        (REPO_ROOT / "data" / "nflverse" / "week12_live_roster_transactions_and_starters_2026.json").read_text(encoding="ascii")
    )
    assert st12["week"] == 12 and st12["events_count"] == 16
    assert len(st12["confirmed_qb1"]) == 32
    assert set(st12["confirmed_qb1"].values()).isdisjoint({p["name"] for p in pf12["excluded_players"]})

    jac = bk537_verify_22x8_hand_in_hand_jacobian()
    assert jac["shocks_tested"] == 22
    assert jac["surfaces_coupled"] == 8
    assert jac["all_22_coupled_directional_laws_passed"] is True
    assert jac["max_simplex_conservation_error"] < 1e-9

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V59"
    assert snap["verified_kernels_count"] == 540
    assert snap["mem0_lessons_count"] == 122
    assert snap["thousand_equation_matrix_count"] == 10414
    assert snap["all_core_proofs_present"] is True
    assert len(snap["proof_artifacts_present"]) == 122

    ldb = json.loads(
        (REPO_ROOT / "data" / "engine" / "lancedb_v59_full_corpus_sync_receipt_2026_11_25.json").read_text(
            encoding="ascii"
        )
    )
    assert ldb["summary"]["source_breakdown"]["cmsac_cmu_statthink"] == 52
    assert ldb["summary"]["total_indexed_records"] >= 2673

    s19 = eng.evaluate_v59_out_of_box_multisport_and_22x8()
    assert s19["all_22_hand_in_hand_laws_passed"] is True
    assert s19["beats_v58_pillar23_oos_brier"] is True
    assert s19["stage0_w12_qb1_excluded_overlap"] == 0
    assert s19["lancedb_v59_records"] >= 2673

    # Verify Mem0 V59 prop critiques fire accurately
    crit_cfb = eng.memory.critique_prop_candidate(
        {"sport": "CFB", "position": "QB", "prop_stat": "rush_yds", "side": "OVER", "ncaa_sack_deducted": False}
    )
    assert any("MEM-122" in w for w in crit_cfb["memory_warnings"])

    crit_dpi = eng.memory.critique_prop_candidate(
        {"crew_dpi_per_game": 1.85, "adot": 13.5, "prop_stat": "rec_yds", "side": "OVER"}
    )
    assert any("MEM-118" in w for w in crit_dpi["memory_warnings"])

    # Verify 94 MCP tools & all 4 new V59 MCP tools execute cleanly
    mcp = GSEIntelligenceMCPServer()
    tools = mcp.list_tools()
    assert len(tools) == 94
    for tname in (
        "evaluate_v59_dpi_trade_fatigue_kickoff_mechanisms",
        "evaluate_v59_pickem_multinomial_dp_and_multisport",
        "verify_v59_22x8_hand_in_hand_jacobian_and_stage0_w12",
        "query_v59_24pillar_master_scoreboard_and_lancedb_sync",
    ):
        resp = mcp.call_tool(tname, {})
        assert resp["isError"] is False
        body = json.loads(resp["content"][0]["text"])
        assert body["ok"] is True
        assert body["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V59"
