"""
Unit & Integration Tests for Phase 33:
  - BK-36: Live In-Game Sticky-Prior Bayesian Arbitrage
  - BK-37: Live In-Game Coverage-Funnel & RB2 Hot-Hand Reallocation
  - BK-38: RZ-Stall + Short-Pass Clock-Burn Positive-Correlation Stack Pricer
  - BK-39: BDB 2023-2027 STRAIN + Drive+ + Motion/Man Overlap + Missed-Tackle Physics
  - MNF CIN @ WAS Forensic Replay + MCP tool wiring + Mem0 MEM-11..MEM-13
"""

from __future__ import annotations

import json
from pathlib import Path

from intelligence.kernels.live_ingame_and_bdb2027_kernels_v8 import (
    bk36_live_ingame_sticky_prior_arb,
    bk37_live_coverage_funnel_reallocation,
    bk38_rz_stall_clock_burn_correlation,
    bk39_bdb2027_spatial_trench_coverage_physics,
)
from intelligence.models.live_ingame_bayesian_sniper_engine import audit_mnf_cin_was_live_combos_2026_11_23
from intelligence.ops.mlops_drift_lineage_memory_hub import EpisodicBettingMemory

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk36_live_sticky_prior_detects_bracket_suppression_under() -> None:
    # Ja'Marr Chase: only 17 yds through 55% of game vs pregame 90.0 prior & live line 92.5!
    res = bk36_live_ingame_sticky_prior_arb(
        obs_val=17.0, pregame_mu=90.0, pregame_sigma=34.0,
        elapsed_frac=0.55, live_line=92.5, prior_strength_kappa=0.65,
    )
    assert res["regime"] == "LIVE_BRACKET_OR_PACE_SUPPRESSION"
    assert res["recommended_side"] == "UNDER"
    assert res["e_bayes_posterior"] < res["e_naive_sticky_book"] - 10.0
    assert res["p_side_bayes"] > 0.90
    assert res["sticky_prior_edge"] > 0.01

    # Breakout surge: Antonio Williams / Okonkwo crushing pace at halftime -> OVER!
    surge = bk36_live_ingame_sticky_prior_arb(
        obs_val=42.0, pregame_mu=32.0, pregame_sigma=18.0,
        elapsed_frac=0.50, live_line=58.5, prior_strength_kappa=0.65,
    )
    assert surge["regime"] == "LIVE_MATCHUP_BREAKOUT_SURGE"
    assert surge["e_bayes_posterior"] > surge["e_naive_sticky_book"]


def test_bk37_coverage_funnel_and_rb2_hot_hand_reallocation() -> None:
    rb2 = bk37_live_coverage_funnel_reallocation(
        role_type="rush_rb2",
        primary_obs_rate=10.0, primary_pre_rate=55.0,
        secondary_obs_val=14.0, secondary_pre_mu=18.0,
        elapsed_frac=0.50, secondary_live_efficiency=4.6, primary_live_efficiency=1.0,
    )
    assert rb2["catalyst"] == "LIVE_RB2_HOT_HAND_TAKEOVER"
    assert rb2["reallocation_lift"] > 4.0

    te = bk37_live_coverage_funnel_reallocation(
        role_type="pass_secondary",
        primary_obs_rate=25.0, primary_pre_rate=90.0,
        secondary_obs_val=2.0, secondary_pre_mu=3.0,
        elapsed_frac=0.50, secondary_live_efficiency=1.35, primary_live_efficiency=0.65,
    )
    assert te["catalyst"] == "LIVE_WR1_BRACKET_FUNNEL_SPILLOVER"
    assert te["reallocation_lift"] > 0.4


def test_bk38_rz_stall_clock_burn_stack_positive_ev() -> None:
    # Exact MNF CIN @ WAS Combo 2 structure ($13.21 -> $95.76, 15% implied, 20% boost)
    out = bk38_rz_stall_clock_burn_correlation(
        p_under=0.80, p_kicker_fg=0.72, p_qb_comp=0.70, p_te_slot_yds=0.74,
        book_combo_implied_prob=0.15, q1_total_pts=0.0, fgs_made_so_far=2,
        avg_plays_per_drive=8.8, avg_ypa=7.2, boost_multiplier=1.20,
    )
    assert out["rz_stall_regime_score"] >= 0.85
    assert out["p_joint_copula"] > out["p_independent"] * 1.25
    assert out["is_positive_ev_stack"] is True
    assert out["expected_roi_pct"] > 50.0


def test_bk39_bdb2027_strain_drive_plus_motion_mto_physics() -> None:
    res = bk39_bdb2027_spatial_trench_coverage_physics(
        defender_closing_velocities_yps=[4.0, 5.0],
        defender_distances_to_qb_yds=[4.0, 2.0],
        opp_cb_drive_plus=110.0,
        off_presnap_motion_rate=0.60,
        opp_man_coverage_rate=0.35,
        ballcarrier_broken_tackle_rate=0.20,
        opp_missed_tackle_rate=0.15,
    )
    # STRAIN = mean([4/4, 5/2]) = mean([1.0, 2.5]) = 1.75
    assert abs(res["strain_mean_per_sec"] - 1.75) < 1e-4
    assert abs(res["strain_peak_per_sec"] - 2.50) < 1e-4
    # Drive+ 110 (+10 over 100) => -0.16 yd separation, -8.5% completion %
    assert abs(res["drive_plus_sep_delta_yds"] - (-0.16)) < 1e-4
    assert abs(res["drive_plus_comp_pct_delta"] - (-0.085)) < 1e-4
    assert res["motion_man_sep_bonus_yds"] > 0.20
    assert res["mto_yac_bonus_yds"] > 1.0


def test_mnf_replay_and_mem0_live_lessons() -> None:
    replay = audit_mnf_cin_was_live_combos_2026_11_23()
    assert replay["combo_2_rz_stall_clock_burn_stack"]["bk38_copula_audit"]["is_positive_ev_stack"] is True
    assert replay["combo_3_sticky_prior_bracket_unders"]["bk36_models"]["chase_yds"]["recommended_side"] == "UNDER"
    mem = EpisodicBettingMemory()
    ids = {x["lesson_id"] for x in mem.lessons}
    assert {"MEM-11", "MEM-12", "MEM-13"} <= ids
