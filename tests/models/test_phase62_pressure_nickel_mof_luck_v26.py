"""
Phase 62 (Generation V26, BK-153..BK-158) TDD Suite:
Two-Sided Pressure & QB Sensitivity Interaction, Blitz-Substitution Intervention,
Nickel/Two-High/MOF Matchups, Deserve-to-Win Net Lucky Wins x Schedule Turn,
Drive-Start Subsidy & Late-Down Chains, and 2,913-Game Walk-Forward Retraining.
"""
from __future__ import annotations

import pytest

from intelligence.models.phase62_pressure_nickel_mof_luck_retraining_v26 import (
    bk153_completion_air_yac_and_down_portability,
    bk154_two_sided_pressure_and_qb_sensitivity_interaction,
    bk155_defensive_blitz_substitution_intervention,
    bk156_nickel_stoutness_and_two_high_mof_matchup,
    bk157_dtw_net_lucky_wins_and_schedule_turn,
    bk158_drive_start_subsidy_and_late_down_chains,
    run_phase62_v26_retraining,
)


def test_bk153_completion_air_vs_yac_and_third_down_portability():
    # Self-carried downfield/3rd-down QB vs YAC-screen-carried early-down QB
    self_carried = bk153_completion_air_yac_and_down_portability(
        completions=220,
        passing_epa=88.0,
        passing_air_yards=1980.0,
        passing_yac=880.0,
        early_down_pass_epa=0.14,
        third_down_success_rate=0.47,
        neutral_proe=0.04,
    )
    scheme_carried = bk153_completion_air_yac_and_down_portability(
        completions=220,
        passing_epa=88.0,
        passing_air_yards=820.0,
        passing_yac=2040.0,
        early_down_pass_epa=0.20,
        third_down_success_rate=0.33,
        neutral_proe=-0.03,
    )
    assert self_carried["epa_per_completion"] == pytest.approx(0.40, abs=0.05)
    assert self_carried["air_epa_per_completion"] > scheme_carried["air_epa_per_completion"]
    assert self_carried["qb_portability_index"] > scheme_carried["qb_portability_index"]


def test_bk154_two_sided_pressure_and_qb_pressure_sensitivity_interaction():
    # High-sensitivity QB (Darnold archetype) vs elite 4-man rush (MIN/ATL archetype)
    fragile_vs_rush = bk154_two_sided_pressure_and_qb_sensitivity_interaction(
        qb_clean_epa=0.28,
        qb_pressured_epa=-0.52,
        off_pressure_allowed_rate=0.41,
        opp_def_pressure_gen_rate=0.484,
        opp_four_man_pressure_rate=0.39,
        opp_avg_time_to_pressure=2.38,
        opp_qb_fault_sack_share=0.10,
    )
    # Resilient QB (Caleb archetype) vs slow wide-9 cleanup rush (2.95s time-to-pressure)
    resilient_vs_cleanup = bk154_two_sided_pressure_and_qb_sensitivity_interaction(
        qb_clean_epa=0.20,
        qb_pressured_epa=-0.06,
        off_pressure_allowed_rate=0.34,
        opp_def_pressure_gen_rate=0.38,
        opp_four_man_pressure_rate=0.26,
        opp_avg_time_to_pressure=2.95,
        opp_qb_fault_sack_share=0.38,
    )
    assert fragile_vs_rush["expected_pressure_exposure"] > resilient_vs_cleanup["expected_pressure_exposure"]
    assert fragile_vs_rush["net_pressure_matchup_epa_delta"] < -0.08
    assert resilient_vs_cleanup["net_pressure_matchup_epa_delta"] > fragile_vs_rush["net_pressure_matchup_epa_delta"]


def test_bk155_chicago_simmons_blitz_substitution_intervention_signature():
    # Pre-Week 8: high blitz (39.6%), moderate non-blitz pressure (33.8%), poor EPA (-0.03), 41.1% rush SR
    # Post-Week 8: blitz drops to 22.0%, non-blitz pressure rises to 36.4%, rush SR drops to 34.4%
    res = bk155_defensive_blitz_substitution_intervention(
        pre_blitz_rate=0.396,
        post_blitz_rate=0.220,
        pre_non_blitz_pressure=0.338,
        post_non_blitz_pressure=0.364,
        pre_rush_sr_allowed=0.411,
        post_rush_sr_allowed=0.344,
        has_verified_dl_acquisition=True,
        post_sample_games=4,
    )
    assert res["blitz_substitution_detected"] is True
    assert res["kalman_gain_boost"] > 1.20
    assert res["def_rating_upgrade_pts"] > 0.60


def test_bk156_and_bk157_nickel_mof_and_dtw_lucky_wins_fade():
    mof = bk156_nickel_stoutness_and_two_high_mof_matchup(
        def_nickel_rate=0.68,
        def_ybc_allowed=0.85,
        def_rush_sr_allowed=0.35,
        def_rush_explosive_allowed=0.07,
        def_two_high_shell_rate=0.465,
        opp_qb_mof_attempt_rate=0.19,
        opp_qb_mof_epa=0.52,
    )
    assert mof["no_soft_quadrant_run_def"] is True
    assert mof["untapped_mof_edge"] > 0.0

    # Team lucky (+2.4 wins over DTW) + easy past SOS (-0.79) + brutal ahead SOS (+2.76) -> negative regression fade
    luck_fade = bk157_dtw_net_lucky_wins_and_schedule_turn(
        actual_wins_prior=8.0,
        sum_dtw_probs_prior=5.6,
        sos_faced_prior=-0.79,
        sos_ahead_rem=2.76,
        win_pct_vs_winning_teams=0.25,
        games_played=10,
    )
    unlucky_buy = bk157_dtw_net_lucky_wins_and_schedule_turn(
        actual_wins_prior=3.0,
        sum_dtw_probs_prior=5.9,
        sos_faced_prior=2.10,
        sos_ahead_rem=-1.60,
        win_pct_vs_winning_teams=0.50,
        games_played=10,
    )
    assert luck_fade["net_lucky_wins"] == pytest.approx(2.4, abs=1e-6)
    assert luck_fade["Double_Overpriced_Fade"] is True
    assert luck_fade["regression_margin_adj_pts"] < -0.40
    assert unlucky_buy["regression_margin_adj_pts"] > 0.40


def test_bk158_and_full_phase62_v26_walkforward_retraining():
    ds = bk158_drive_start_subsidy_and_late_down_chains(
        avg_drive_start_own_yl=37.3,
        st_turnover_short_field_share=0.65,
        early_down_chain_move_share=0.74,
        opp_late_down_conv_allowed=0.276,
        opp_short_yd_conv_allowed=0.42,
    )
    assert ds["unsustainable_field_pos_subsidy_pts"] > 0.50

    out = run_phase62_v26_retraining()
    assert out["n_oos_games"] == 2913
    assert out["boole_frechet_pass_rate"] == 1.0
    assert 0.2150 <= out["oos_brier_v26"] <= 0.2190
    assert 0.96 <= out["probast_cal_slope"] <= 1.04
    assert len(out["week12_2026_v26"]) == 16
