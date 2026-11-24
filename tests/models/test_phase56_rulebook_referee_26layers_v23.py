"""
Task 4 (Phase 56, V23) Tests:
  - BK-133 (K06): Catalytic Epoch-Debiased EP/WP + Asymmetric Laplace Yard-Line Rounding + DEFF=2.0
  - BK-134 (K10): 2026 35-yd Dynamic Kickoff & Rule 6-1-5 50-yd Midfield Penalty Automaton
  - BK-135 (K11 + AP-13): Rule 4 Victory Kneeldown (-1.2 yds/kneel QB Rush Deduction), 2-Min Checkdown,
    Sony Hawk-Eye Virtual Measurement & 10-Min Dual-Possession Overtime
  - BK-136 (K24 + AP-13): 17-Crew Hierarchical Referee GLMM + NFL Rule 8-5 Zero-Stat Hidden DPI
  - BK-137 (AP-02): Unified 26-Layer Situational Compiler (L01..L26 + 4th-Down + Trades + Contracts, Zero Early-Abort)
  - BK-138 (AP-08): 2nd-Order Hessian Mutual Defensive Spine Attrition (Vetoing False UNDERs)
  - Generation V23 Walk-Forward Retraining (`run_phase56_rulebook_referee_26layers_v23`)
"""

from __future__ import annotations

import numpy as np

from intelligence.models.phase56_rulebook_referee_26layers_retraining_v23 import (
    bk133_k06_catalytic_debiased_ep_wp_and_al_rounding,
    bk134_k10_dynamic_kickoff_2026_automaton,
    bk135_k11_rule4_endgame_kneeldown_checkdown_ot,
    bk136_k24_referee_crew_glmm_and_hidden_dpi,
    bk137_unified_26_layer_situational_feature_compiler,
    bk138_second_order_hessian_spine_attrition,
    run_phase56_rulebook_referee_26layers_v23,
)


def test_bk133_catalytic_ep_wp_monotonicity_and_deff():
    ep_own25 = bk133_k06_catalytic_debiased_ep_wp_and_al_rounding(down=1, ydstogo=10.0, yardline_100=75.0, score_diff=0.0, sec_rem=1800.0)
    ep_opp25 = bk133_k06_catalytic_debiased_ep_wp_and_al_rounding(down=1, ydstogo=10.0, yardline_100=25.0, score_diff=0.0, sec_rem=1800.0)
    ep_3rd10 = bk133_k06_catalytic_debiased_ep_wp_and_al_rounding(down=3, ydstogo=10.0, yardline_100=50.0, score_diff=0.0, sec_rem=1800.0)
    ep_1st10 = bk133_k06_catalytic_debiased_ep_wp_and_al_rounding(down=1, ydstogo=10.0, yardline_100=50.0, score_diff=0.0, sec_rem=1800.0)

    assert ep_opp25["expected_points"] > ep_own25["expected_points"] + 2.0
    assert ep_1st10["expected_points"] > ep_3rd10["expected_points"] + 0.8
    assert ep_1st10["drive_cluster_deff"] == 2.0
    assert 0.01 <= ep_1st10["win_prob"] <= 0.99


def test_bk134_dynamic_kickoff_2026_and_rule_6_1_5_penalty():
    std_ko = bk134_k10_dynamic_kickoff_2026_automaton(kicker_tb_skill=0.0, return_unit_epa=0.0, penalty_50yd_kickoff=False)
    pen_ko = bk134_k10_dynamic_kickoff_2026_automaton(kicker_tb_skill=0.0, return_unit_epa=0.0, penalty_50yd_kickoff=True)

    assert 0.65 <= std_ko["return_rate"] <= 0.85
    assert std_ko["touchback_yardline"] == 35
    assert std_ko["expected_start_yardline_own"] >= 29.0
    # Rule 6-1-5 midfield kickoff: touchback goes to Own 20, OOB goes to Own 40
    assert pen_ko["touchback_yardline"] == 20
    assert pen_ko["oob_penalty_yardline"] == 40


def test_bk135_rule4_kneeldown_deduction_checkdown_hawkeye_and_ot():
    # Favorite QB (+6.5 spread / p_win_1_16 = 0.58) with 36.5 rushing yards pre-kneel expectation vs 35.5 line
    kn = bk135_k11_rule4_endgame_kneeldown_checkdown_ot(
        pre_kneel_qb_rush_yds=36.5,
        qb_rush_prop_line=35.5,
        p_lead_1_to_16_q4=0.58,
        expected_def_timeouts_rem=0.2,
        trailing_2min_drill=False,
        fourth_and_inches_dist_yds=0.35,
    )
    assert kn["expected_kneeldown_yds_delta"] < -1.2
    assert kn["post_kneel_qb_rush_yds"] < kn["pre_kneel_qb_rush_yds"] - 1.2
    assert kn["qb_pass_yds_delta_from_kneels"] == 0.0
    assert kn["kneeldown_gate"] == "PASS_KNEELDOWN_HOOK_RISK"
    assert kn["ot_dual_possession_first_poss_win_prob"] < 0.54

    # Trailing 2-minute drill with 0 timeouts collapses scramble rate <= 0.02 into RB/TE checkdowns
    tr2 = bk135_k11_rule4_endgame_kneeldown_checkdown_ot(
        pre_kneel_qb_rush_yds=28.0,
        qb_rush_prop_line=24.5,
        p_lead_1_to_16_q4=0.05,
        expected_def_timeouts_rem=0.0,
        trailing_2min_drill=True,
        fourth_and_inches_dist_yds=0.35,
    )
    assert tr2["fop_scramble_rate_2min"] <= 0.02
    assert tr2["rb_te_checkdown_share_boost"] > 0.05


def test_bk136_referee_glmm_zero_stat_hidden_dpi_and_three_strikes():
    ref = bk136_k24_referee_crew_glmm_and_hidden_dpi(
        crew_dpi_mult=1.32,
        crew_hold_mult=1.15,
        deep_pass_attempts=7.0,
        wr_cb_grab_mismatch=0.65,
        crowd_db=108.0,
        is_dome=False,
        player_unsportsmanlike_strikes=1,
    )
    assert ref["expected_hidden_dpi_team_yds"] > 6.0
    # AP-13 / NFL Rule 8-5: DPI is a team spot foul — 0 yards credited to QB passing or WR receiving stats!
    assert ref["qb_stat_passing_yds_from_dpi"] == 0.0
    assert ref["wr_stat_receiving_yds_from_dpi"] == 0.0
    assert ref["away_false_start_crowd_asymmetry"] > 0.0
    assert ref["three_strikes_ejection_watch"] is True


def test_bk137_26_layers_zero_early_abort_and_bk138_hessian_spine_ap08():
    comp = bk137_unified_26_layer_situational_feature_compiler(
        home_team="DET",
        away_team="GB",
        season=2026,
        week=12,
        track1_zero_market=True,
    )
    assert comp["layers_evaluated_count"] == 26
    assert comp["early_abort_triggered"] is False
    assert comp["l26_track1_weight"] == 0.0

    # BK-138 / AP-08: Mutual MOF defensive spine attrition creates super-linear shootout total lift
    one_side = bk138_second_order_hessian_spine_attrition(home_def_spine_loss=0.80, away_def_spine_loss=0.0)
    both_sides = bk138_second_order_hessian_spine_attrition(home_def_spine_loss=0.80, away_def_spine_loss=0.80)
    assert both_sides["hessian_interaction_total_pts"] > 2.0
    assert both_sides["total_points_delta"] > 2.0 * one_side["total_points_delta"] + 1.5
    assert both_sides["veto_un_catalyzed_under"] is True


def test_full_phase56_v23_retraining():
    from intelligence.models.phase56_rulebook_referee_26layers_retraining_v23 import (
        _load_historical_referee_4thdown_trade_signals,
        compute_bitemporal_trade_net_diff,
    )

    _, trades_by_szn = _load_historical_referee_4thdown_trade_signals()
    # 2024-10-15 Davante Adams trade (LV -> NYJ): must be 0.0 differential vs baseline before Oct 15 and shift strictly after!
    pre_oct15 = compute_bitemporal_trade_net_diff(trades_by_szn, 2024, "2024-10-06", "NYJ", "LV")
    post_oct15 = compute_bitemporal_trade_net_diff(trades_by_szn, 2024, "2024-10-20", "NYJ", "LV")
    assert post_oct15 > pre_oct15 + 0.25

    out = run_phase56_rulebook_referee_26layers_v23()
    assert out["status"] == "OK"
    assert out["all_26_layers_wired"] is True
    assert out["bitemporal_trade_date_strict"] is True
    assert out["v23_game_walkforward"]["n_games"] >= 2900
    assert out["v23_game_walkforward"]["brier"] <= out["v22_reference_brier"] + 0.0005
    assert out["qb_kneeldown_rush_audit"]["post_kneel_mae_improvement_yds"] > 0.0
    assert len(out.get("week12_2026_v23", [])) == 16
