"""
Task 9 (Phases 70-71, Generations V31 & V32, BK-183..BK-193) RED -> GREEN Tests:
  - `bk183_ridge_bradley_terry_trench_epa_disruption` (arXiv:2604.01491)
  - `bk184_step_and_turn_counterfactual_ballcarrier_value` (arXiv:2603.17866)
  - `bk185_catalytic_prior_expected_points` (arXiv:2409.04889)
  - `bk186_cdhmm_offball_defensive_role_ghosting` (arXiv:2601.00748)
  - `bk187_triangular_fuzzy_dilated_tcn_space_score` (arXiv:2109.07570)
  - `bk188_quantity_quality_distribution_forecast` (arXiv:2501.05873)
  - `bk189_otting_nfl_playcall_hmm` (arXiv:2003.10791, verified read-only on real 2026 NFL PBP)
  - `bk190_feasibility_masked_adversary_regime_hmm` (arXiv:2611.08445)
  - `bk191_difficulty_controlled_hot_hand_hmm` (arXiv:2303.17863)
  - `bk192_copula_multivariate_momentum_hmm` (arXiv:2002.01193)
  - `run_phase70_71_v32_retraining` (2,913 OOS NFL games, 0% Track-1 market contamination)
"""

from __future__ import annotations

import numpy as np

from intelligence.models.phase70_71_trench_bt_step_turn_hmm_playcall_v32 import (
    bk183_ridge_bradley_terry_trench_epa_disruption,
    bk184_step_and_turn_counterfactual_ballcarrier_value,
    bk185_catalytic_prior_expected_points,
    bk186_cdhmm_offball_defensive_role_ghosting,
    bk187_triangular_fuzzy_dilated_tcn_space_score,
    bk188_quantity_quality_distribution_forecast,
    bk189_otting_nfl_playcall_hmm,
    bk190_feasibility_masked_adversary_regime_hmm,
    bk191_difficulty_controlled_hot_hand_hmm,
    bk192_copula_multivariate_momentum_hmm,
    run_phase70_71_v32_retraining,
)


def test_bk183_to_bk188_trench_bt_step_turn_catalytic_cdhmm_fuzzy_qtyqual():
    # BK-183: Elite rusher (wins 8/10) vs weak blocker produces negative offensive EPA disruption
    matchups = [(0, 0, "sack"), (0, 0, "pressure"), (0, 0, "early_win"), (0, 1, "pressure"), (1, 1, "loss"), (1, 0, "loss")]
    bt = bk183_ridge_bradley_terry_trench_epa_disruption(matchups, n_rushers=2, n_blockers=2)
    assert bt["rusher_alpha"][0] > bt["rusher_alpha"][1]
    assert bt["expected_epa_disruption_matrix"][0][0] < bt["expected_epa_disruption_matrix"][1][1]

    # BK-184: Explosive straight-ahead cut beats sluggish zig-zag hypothetical baseline
    st_good = bk184_step_and_turn_counterfactual_ballcarrier_value(
        step_lengths_yds=[1.6, 1.8, 1.9, 2.0], turn_angles_rad=[0.05, -0.04, 0.03, 0.02]
    )
    st_poor = bk184_step_and_turn_counterfactual_ballcarrier_value(
        step_lengths_yds=[0.5, 0.6, 0.4, 0.5], turn_angles_rad=[1.3, -1.4, 1.2, -1.1]
    )
    assert st_good["value_over_hypothetical_yds"] > st_poor["value_over_hypothetical_yds"]

    # BK-185: Catalytic prior enforces yardline monotonicity even when noisy small-N ML overfits
    ep_near_gl = bk185_catalytic_prior_expected_points(ml_ep_raw=3.2, yardline_100=5.0, down=1, ydstogo=5.0, cell_n=4, m_catalytic=60.0)
    ep_own_10 = bk185_catalytic_prior_expected_points(ml_ep_raw=3.5, yardline_100=90.0, down=1, ydstogo=10.0, cell_n=4, m_catalytic=60.0)
    assert ep_near_gl["smoothed_ep"] > ep_own_10["smoothed_ep"]

    # BK-186: High pre-snap motion shifts CDHMM posterior and computes role-conditioned ghost credit
    cd = bk186_cdhmm_offball_defensive_role_ghosting(
        motion_flags=[0, 1, 1, 1], separation_yds=[1.1, 1.3, 1.0, 1.2], ghost_expected_sep_yds=2.4
    )
    assert 0.0 <= cd["posterior_zone_prob"] <= 1.0
    assert cd["defensive_epa_saved_vs_ghost"] > 0.0

    # BK-187: Triangular fuzzy membership sums bounded and dilated TCN outputs finite drive creation score
    fz = bk187_triangular_fuzzy_dilated_tcn_space_score([12.0, 18.0, 26.0, 34.0, 42.0, 55.0, 68.0, 78.0])
    assert fz["fuzzy_membership_row_max"] <= 1.0
    assert fz["dilated_drive_threat_prob"] > 0.5

    # BK-188: Quantity x Quality distribution forecast respects Elo advantage
    qq_hi = bk188_quantity_quality_distribution_forecast(elo_diff=140.0, home_drives_mu=11.2, away_drives_mu=10.8)
    qq_lo = bk188_quantity_quality_distribution_forecast(elo_diff=-140.0, home_drives_mu=10.8, away_drives_mu=11.2)
    assert qq_hi["p_home_win"] > 0.60 > qq_lo["p_home_win"]


def test_bk189_to_bk192_playcall_adversary_hothand_and_copula_hmms():
    # BK-189: Real 2026 NFL PBP play-call HMM strictly trains on Weeks 1-7 and tests OOS on Weeks 8-10
    pc = bk189_otting_nfl_playcall_hmm(max_plays=6000)
    assert pc["n_oos_plays"] >= 1000
    assert pc["train_weeks_max"] == 7
    assert pc["test_weeks_min"] >= 8
    assert pc["oos_accuracy"] > 0.63
    assert pc["oos_logloss"] < pc["marginal_baseline_logloss"]

    # BK-190: Feasibility-masked adversary regime HMM zeroes masked actions (e.g. kneeldown while trailing)
    adv = bk190_feasibility_masked_adversary_regime_hmm(
        observed_actions=["quick_pass", "play_action_deep", "play_action_deep", "quick_pass"],
        trailing_score=True,
        fourth_down=False,
    )
    assert adv["next_action_probs"]["kneeldown"] == 0.0
    assert abs(sum(adv["next_action_probs"].values()) - 1.0) < 1e-8
    assert adv["reach_weighted_kl_nats"] > 0.0

    # BK-191: Difficulty-controlled Hot-Hand HMM separates streak of tough deep completions from easy checkdowns
    hh_hot = bk191_difficulty_controlled_hot_hand_hmm(outcomes=[1, 1, 1, 1, 1], difficulties=[0.8, 0.85, 0.9, 0.75, 0.85])
    hh_cold = bk191_difficulty_controlled_hot_hand_hmm(outcomes=[0, 0, 0, 0, 0], difficulties=[0.2, 0.25, 0.2, 0.3, 0.2])
    assert hh_hot["posterior_hot_prob"] > 0.65
    assert hh_cold["posterior_hot_prob"] < 0.35

    # BK-192: Copula-HMM momentum detects sustained positive EPA + pass-rush dominance
    cm = bk192_copula_multivariate_momentum_hmm(
        epa_series=[-0.25, -0.18, 0.32, 0.41, 0.38],
        pressure_series=[0.18, 0.20, 0.44, 0.48, 0.46],
        copula_rho=0.35,
    )
    assert cm["terminal_dominant_momentum_prob"] > cm["initial_dominant_momentum_prob"]


def test_phase70_71_v32_walkforward_retraining_2913_games():
    res = run_phase70_71_v32_retraining()
    assert res["n_oos_games"] == 2913
    assert res["zero_bookmaker_verified"] is True
    assert res["oos_brier_v32"] < 0.2182
    w12 = res["week12_2026_v32"]
    assert len(w12) == 16
    nonzero_w12 = [g for g in w12 if abs(g["bt_trench_diff"]) > 1e-5]
    assert len(nonzero_w12) >= 14
    lar_games = [g for g in w12 if g["home_team"] == "LAR" or g["away_team"] == "LAR"]
    assert lar_games and abs(lar_games[0]["bt_trench_diff"]) > 1e-5
