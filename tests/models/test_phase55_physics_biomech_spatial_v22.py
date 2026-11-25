"""
Task 3 (Phase 55, V22) Tests:
  - BK-127 (K14): Biomechanical 5-Cohort RTP Decay + Synthetic Turf 1.28x Torque Mid-Game Exit Hazard
  - BK-128 (K08 + AP-04): Cox-Weibull Shared-Frailty 5-Blocker Trench Survival (AM-GM Weak-Link Law)
  - BK-129 (K16): Buck-Dalton Humid Air Density + dt=0.01s 3D RK4 Stadium Ballistics + Circadian/WBGT Q4 Decay
  - BK-130: Clean-Room nfl-context-re 21 Spatial/Ghost/HMM/Shell-KL Suite
  - BK-131 (K04 + AP-07): 12-Cell Sinkhorn-VMLS SUTVA Target Reallocator (Zero Orphan Sinks, <1e-12 Simplex)
  - BK-132 (K17 + K23 + AP-06): Hawkes Echo Collapse + Dawid-Skene + 3-Regime Active Decoy + ADPGuard Firewall
  - Generation V22 Walk-Forward Retraining (`run_phase55_physics_biomech_spatial_v22`)
"""

from __future__ import annotations

import numpy as np

from intelligence.kernels.biomech_trench_rk4_and_spatial_ghosts_v22 import (
    bk127_k14_biomech_rtp_decay_and_early_exit_hazard,
    bk128_k08_cox_weibull_shared_frailty_trench,
    bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay,
    bk130_nfl_context_re_ghost_hmm_spatial_suite,
    bk131_k04_sinkhorn_vmls_12cell_sutva_reallocator,
    bk132_k23_coach_deception_active_decoy_and_hawkes_ds,
)
from intelligence.models.phase55_physics_biomech_spatial_retraining_v22 import (
    run_phase55_physics_biomech_spatial_v22,
)


def test_bk127_biomech_rtp_and_turf_torque_exit_hazard():
    w1_turf = bk127_k14_biomech_rtp_decay_and_early_exit_hazard(
        injury_cohort="HighAnkle", weeks_since_return=1, is_synthetic_turf=True, planned_snaps=58
    )
    w1_grass = bk127_k14_biomech_rtp_decay_and_early_exit_hazard(
        injury_cohort="HighAnkle", weeks_since_return=1, is_synthetic_turf=False, planned_snaps=58
    )
    w4_turf = bk127_k14_biomech_rtp_decay_and_early_exit_hazard(
        injury_cohort="HighAnkle", weeks_since_return=4, is_synthetic_turf=True, planned_snaps=58
    )
    assert w1_turf["turf_torque_multiplier"] == 1.28
    assert w1_turf["p_early_exit"] > w1_grass["p_early_exit"]
    assert w4_turf["kinematic_efficiency_mult"] > w1_turf["kinematic_efficiency_mult"]
    assert abs((sum(w1_turf["snap_exit_pmf"]) + w1_turf["p_complete_game"]) - 1.0) < 1e-12


def test_bk128_cox_weibull_am_gm_weak_link_dominance_ap04():
    # 4 elite OL (0.95, 0.94, 0.95, 0.93) + 1 backup turnstile RT (0.68) -> arithmetic mean = 0.890
    block_probs = np.array([0.95, 0.94, 0.95, 0.93, 0.68])
    arith_mean = float(np.mean(block_probs))
    res = bk128_k08_cox_weibull_shared_frailty_trench(
        blocker_win_probs_25s=block_probs,
        pass_rush_elos=np.zeros(5),
        time_to_throw_sec=2.65,
        frailty_var=0.0,
    )
    # AP-04: True pocket survival MUST be bounded above by arithmetic_mean^5
    assert res["s_pocket_indep"] <= (arith_mean ** 5) + 1e-9
    assert res["weak_link_penalty_vs_mean5"] > 0.015


def test_bk129_humidity_buoyancy_sign_dome_neutrality_and_rk4():
    dry = bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay(
        temp_c=24.0, rel_humidity=0.10, altitude_m=15.0, wind_mph=14.0, wind_from_deg=100.0,
        team_home="BUF", is_dome=False, air_yards_target=35.0, tz_shift_hours=0.0, wbgt_c=20.0
    )
    humid = bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay(
        temp_c=24.0, rel_humidity=0.90, altitude_m=15.0, wind_mph=14.0, wind_from_deg=100.0,
        team_home="BUF", is_dome=False, air_yards_target=35.0, tz_shift_hours=0.0, wbgt_c=20.0
    )
    # Humid air has lower molar mass (18.015 vs 28.965 g/mol) -> lower air density rho!
    assert humid["air_density_kg_m3"] < dry["air_density_kg_m3"]

    dome_calm = bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay(
        temp_c=21.0, rel_humidity=0.45, altitude_m=200.0, wind_mph=0.0, wind_from_deg=0.0,
        team_home="DET", is_dome=True, air_yards_target=35.0, tz_shift_hours=0.0, wbgt_c=21.0
    )
    dome_storm = bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay(
        temp_c=2.0, rel_humidity=0.95, altitude_m=200.0, wind_mph=32.0, wind_from_deg=90.0,
        team_home="DET", is_dome=True, air_yards_target=35.0, tz_shift_hours=0.0, wbgt_c=21.0
    )
    assert abs(dome_calm["rk4_landing_range_yds"] - dome_storm["rk4_landing_range_yds"]) < 1e-12


def test_bk130_spatial_ghost_hmm_and_bk131_sinkhorn_zero_orphan_ap07():
    sp_man = bk130_nfl_context_re_ghost_hmm_spatial_suite(
        air_yards=14.0, yards_to_go=8.0, down=2, abs_yardline=65.0,
        separation=2.8, cushion=5.2, closing_speed=3.4,
        motion_dx=1.4, motion_dy=0.4, motion_follow=1, motion_dt=0.6,
        pre_shell_probs=np.array([0.55, 0.45]), post_shell_probs=np.array([0.15, 0.85]),
    )
    sp_zone = bk130_nfl_context_re_ghost_hmm_spatial_suite(
        air_yards=14.0, yards_to_go=8.0, down=2, abs_yardline=65.0,
        separation=2.8, cushion=5.2, closing_speed=3.4,
        motion_dx=0.15, motion_dy=0.10, motion_follow=0, motion_dt=0.6,
        pre_shell_probs=np.array([0.50, 0.50]), post_shell_probs=np.array([0.50, 0.50]),
    )
    assert sp_man["hmm_posterior_man"] > sp_zone["hmm_posterior_man"] + 0.25
    assert sp_man["disguise_shell_kl_bits"] > 0.20

    # BK-131: WR1 (28% target share across 12 alignment x aDOT cells) ruled OUT -> exact redistribution
    players = ["WR1_OUT", "WR2", "SLOT_WR3", "TE1", "RB1"]
    prior_12 = np.array([
        [0.05, 0.06, 0.05, 0.03, 0.03, 0.02, 0.01, 0.01, 0.01, 0.005, 0.005, 0.00],  # WR1 = 0.28
        [0.04, 0.05, 0.04, 0.03, 0.03, 0.02, 0.01, 0.01, 0.00, 0.005, 0.005, 0.00],  # WR2 = 0.24
        [0.01, 0.01, 0.00, 0.06, 0.05, 0.02, 0.01, 0.01, 0.00, 0.005, 0.005, 0.00],  # SLOT = 0.18
        [0.01, 0.01, 0.00, 0.02, 0.02, 0.01, 0.05, 0.05, 0.01, 0.005, 0.005, 0.00],  # TE1 = 0.19
        [0.00, 0.00, 0.00, 0.01, 0.00, 0.00, 0.01, 0.00, 0.00, 0.060, 0.030, 0.00],  # RB1 = 0.11
    ], dtype=float)
    active_mask = np.array([0, 1, 1, 1, 1], dtype=int)
    caps = np.array([0.0, 0.34, 0.29, 0.28, 0.20])

    reall = bk131_k04_sinkhorn_vmls_12cell_sutva_reallocator(players, prior_12, active_mask, caps)
    shares = reall["active_target_shares"]
    assert "OTHER_TEAM_WR" not in shares
    assert shares["WR1_OUT"] == 0.0
    assert abs(sum(shares.values()) - 1.0) < 1e-12
    for p, cap in zip(players[1:], caps[1:]):
        assert shares[p] <= cap + 1e-9


def test_bk132_hawkes_echo_collapse_and_adp_firewall_ap06():
    one_beat = bk132_k23_coach_deception_active_decoy_and_hawkes_ds(
        event_immigrant_probs=[0.98],
        market_move_confirmed=False,
        coach_reliability=0.70,
        injury_cohort="Hamstring_G12",
        public_dfs_ownership_chalk=0.05,
    )
    echo_50 = bk132_k23_coach_deception_active_decoy_and_hawkes_ds(
        event_immigrant_probs=[0.98] + [0.002] * 50,
        market_move_confirmed=False,
        coach_reliability=0.70,
        injury_cohort="Hamstring_G12",
        public_dfs_ownership_chalk=0.45,
    )
    assert echo_50["effective_news_impulse"] <= 1.15 * one_beat["effective_news_impulse"]

    # AP-06 Strict Ownership Firewall: changing public_dfs_ownership_chalk from 5% to 85% has ZERO effect on Stage 1-3 regime probs!
    chalk_85 = bk132_k23_coach_deception_active_decoy_and_hawkes_ds(
        event_immigrant_probs=[0.98],
        market_move_confirmed=False,
        coach_reliability=0.70,
        injury_cohort="Hamstring_G12",
        public_dfs_ownership_chalk=0.85,
    )
    for k in ("p_early_exit", "p_active_decoy", "p_full_go"):
        assert abs(one_beat[k] - chalk_85[k]) == 0.0


def test_full_phase55_v22_retraining():
    from intelligence.models.phase55_physics_biomech_spatial_retraining_v22 import build_v22_physics_biomech_panel

    panel = build_v22_physics_biomech_panel()
    # Non-traveling home team must NEVER get penalized when an away opponent crosses time zones (East->West or West->East)
    assert float(panel["circadian_home_adv"].min()) >= 0.0
    assert float(panel["circadian_home_adv"].max()) > 0.50
    assert float(panel["turf_torque_flag"].max()) > 0.0

    out = run_phase55_physics_biomech_spatial_v22()
    assert out["status"] == "OK"
    assert out["v22_game_walkforward"]["n_games"] >= 2750
    assert out["v22_game_walkforward"]["brier"] <= out["v21_reference_brier"] + 0.0005
    assert out["ap04_weak_link_verified"] is True
    assert out["ap06_chalk_jacobian_norm"] == 0.0
    assert out["ap07_orphan_sink_mass"] == 0.0
    assert len(out.get("week12_2026_v22", [])) == 16
