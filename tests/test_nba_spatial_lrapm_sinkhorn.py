#!/usr/bin/env python3
"""
Unit and real-lake integration tests for NBA spatial 5-zone shot diet,
Rao-Blackwellized 3PT defense (Trap-Blocker #4), Dwight Effect,
L-RAPM + Rosenbaum EB + Martonosi 140 synergy guard (Trap-Blocker #8),
NESSIS two-stage zone rebounding + Team/OOB sink (Trap-Blocker #5),
PBPStats directed assist network + 0-2s cutoff + lane geometry (Trap-Blocker #6),
and Sinkhorn-Knopp vacated-volume transport + Skinner/Sandholtz TS% drag (Trap-Blocker #7).

Pure 7-bit ASCII ONLY.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from intelligence.nba.spatial.nba_spatial_lrapm_and_sinkhorn import (
    BookmakerContaminationError,
    COURT_REALTY_W0_FT,
    DEFAULT_LAMBDA_DEF,
    DEFAULT_LAMBDA_OFF,
    DEFAULT_RECEIPT_PATH,
    OMITTED_REFERENCE_GROUP,
    RawOpp3PctBannedError,
    SKINNER_SANDHOLTZ_THETA,
    VACATED_CHANNELS,
    ZONES_5,
    apply_skinner_sandholtz_ts_drag,
    assert_no_raw_opp_3pt_pct_features,
    assert_zero_bookmaker_columns,
    build_directed_assist_network,
    compute_dwight_effect_rim_shift,
    compute_martonosi_140_order_statistics,
    compute_nessis_zone_rebound_probs,
    compute_passing_lane_xa_weight,
    compute_point_to_segment_lane_geometry,
    evaluate_lrapm_lineup,
    extract_5zone_shot_diet,
    fit_asymmetric_player_rapm,
    predict_rao_blackwellized_3pt_defense,
    reallocate_vacated_volume_sinkhorn,
    run_nba_spatial_lrapm_pipeline,
    solve_entropic_sinkhorn_ot,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "intelligence" / "nba" / "spatial" / "nba_spatial_lrapm_and_sinkhorn.py"
TEST_PATH = Path(__file__).resolve()


def test_pure_7bit_ascii_and_zero_bookmaker_guard() -> None:
    for p in (MODULE_PATH, TEST_PATH, DEFAULT_RECEIPT_PATH):
        raw = p.read_bytes()
        assert all(b < 128 for b in raw), f"Non-ASCII byte found in {p}"

    assert_zero_bookmaker_columns(["EntityId", "AtRimFGA", "DefAtRimReboundPct", "minutes"], "clean_table")
    with pytest.raises(BookmakerContaminationError):
        assert_zero_bookmaker_columns(["game_id", "home_team_spread", "minutes"], "leaky_table")


def test_5zone_shot_diet_and_trap_blocker_4_raw_opp_3pt_banned() -> None:
    row = {
        "AtRimFGM": 70,
        "AtRimFGA": 100,
        "AtRimFrequency": 0.35,
        "AtRimAccuracy": 0.70,
        "AtRimPctAssisted": 0.65,
        "AtRimPctBlocked": 0.08,
        "ShortMidRangeFGM": 20,
        "ShortMidRangeFGA": 50,
        "ShortMidRangeFrequency": 0.17,
        "ShortMidRangeAccuracy": 0.40,
        "ShortMidRangePctAssisted": 0.40,
        "ShortMidRangePctBlocked": 0.03,
        "LongMidRangeFGM": 10,
        "LongMidRangeFGA": 25,
        "LongMidRangeFrequency": 0.08,
        "LongMidRangeAccuracy": 0.40,
        "LongMidRangePctAssisted": 0.30,
        "LongMidRangePctBlocked": float("nan"),
        "Corner3FGM": 12,
        "Corner3FGA": 30,
        "Corner3Frequency": 0.10,
        "Corner3Accuracy": 0.40,
        "Corner3PctAssisted": 0.93,
        "Corner3PctBlocked": 0.01,
        "Arc3FGM": 36,
        "Arc3FGA": 95,
        "Arc3Frequency": 0.30,
        "Arc3Accuracy": 0.3789,
        "Arc3PctAssisted": 0.75,
        "Arc3PctBlocked": 0.01,
        "ShotQualityAvg": 0.54,
    }
    diet = extract_5zone_shot_diet(row)
    assert set(diet["zones"].keys()) == set(ZONES_5)
    freq_sum = sum(diet["zones"][z]["freq"] for z in ZONES_5)
    assert abs(freq_sum - 1.0) < 1e-5
    assert diet["zones"]["LongMid"]["blocked"] == 0.0

    # Trap-Blocker #4: Raw trailing opponent 3P% allowed MUST raise RawOpp3PctBannedError
    with pytest.raises(RawOpp3PctBannedError):
        assert_no_raw_opp_3pt_pct_features(["contest_freq", "opp_3p_pct"])

    with pytest.raises(RawOpp3PctBannedError):
        predict_rao_blackwellized_3pt_defense(
            shooter_corner3_acc=0.41,
            shooter_arc3_acc=0.37,
            shooter_corner3_share=0.25,
            base_3pa=7.0,
            contest_freq=0.55,
            ndd_ft=4.2,
            extra_features={"trailing_opp_3pt_pct": 0.382},
        )

    # Clean Rao-Blackwellized monotonicity checks:
    tight = predict_rao_blackwellized_3pt_defense(
        shooter_corner3_acc=0.41,
        shooter_arc3_acc=0.37,
        shooter_corner3_share=0.25,
        base_3pa=8.0,
        contest_freq=0.72,
        ndd_ft=3.3,
        gamma_ndd_resiliency=0.022,
        v_t_deterrence=0.88,
        corner_handedness_adj=0.0,
    )
    open_look = predict_rao_blackwellized_3pt_defense(
        shooter_corner3_acc=0.41,
        shooter_arc3_acc=0.37,
        shooter_corner3_share=0.25,
        base_3pa=8.0,
        contest_freq=0.30,
        ndd_ft=6.1,
        gamma_ndd_resiliency=0.022,
        v_t_deterrence=1.08,
        corner_handedness_adj=0.015,
    )
    assert open_look["expected_3p_pct"] > tight["expected_3p_pct"]
    assert open_look["expected_3pa_adj"] > tight["expected_3pa_adj"]
    assert open_look["expected_3pm"] > tight["expected_3pm"]


def test_dwight_effect_rim_protector_in_vs_out() -> None:
    off_diet = {
        "zones": {
            "AtRim": {"freq": 0.32, "acc": 0.66},
            "ShortMid": {"freq": 0.20, "acc": 0.44},
            "LongMid": {"freq": 0.08, "acc": 0.40},
            "Corner3": {"freq": 0.12, "acc": 0.39},
            "Arc3": {"freq": 0.28, "acc": 0.36},
        }
    }
    res_in = compute_dwight_effect_rim_shift(off_diet, rim_protector_in=True, protector_block_rate_pct=8.5)
    res_out = compute_dwight_effect_rim_shift(off_diet, rim_protector_in=False, protector_block_rate_pct=8.5)
    assert res_out["active_at_rim_frequency"] > res_in["active_at_rim_frequency"]
    assert res_out["active_at_rim_accuracy"] > res_in["active_at_rim_accuracy"]
    assert abs(sum(res_in["active_5zone_freq"].values()) - 1.0) < 1e-5
    assert abs(sum(res_out["active_5zone_freq"].values()) - 1.0) < 1e-5


def test_lrapm_rosenbaum_shrinkage_and_trap_blocker_8_synergy_gate() -> None:
    rng = np.random.default_rng(42)
    n_obs = 600
    n_players = 10
    X = np.zeros((n_obs, n_players), dtype=np.float64)
    for i in range(n_obs):
        # First 5 players play heavily; last 2 players appear sparsely
        pool = rng.choice(n_players, size=5, replace=False, p=[0.16, 0.16, 0.16, 0.14, 0.14, 0.08, 0.07, 0.05, 0.02, 0.02])
        X[i, pool] = 1.0
    true_off = np.array([3.5, 2.0, 1.0, 0.5, -0.5, 0.0, -1.0, -1.5, 4.0, -3.0])
    true_def = np.array([2.5, 1.5, 0.5, -0.5, 0.0, 1.0, -0.5, -1.0, -2.0, 3.0])
    y_off = 114.0 + X @ true_off + rng.normal(0.0, 8.0, size=n_obs)
    y_def = 114.0 - X @ true_def + rng.normal(0.0, 8.0, size=n_obs)
    weights = np.full(n_obs, 95.0)
    pids = [f"P{k}" for k in range(n_players)]

    fit = fit_asymmetric_player_rapm(X, X, y_off, y_def, weights, pids)
    assert fit["lambda_off"] == DEFAULT_LAMBDA_OFF == 4000.0
    assert fit["lambda_def"] == DEFAULT_LAMBDA_DEF == 6000.0
    assert fit["omitted_reference_group"] == OMITTED_REFERENCE_GROUP

    # High-minute regular P0 must have smaller SE and larger Rosenbaum EB shrinkage weight than sparse P9
    assert fit["players"]["P0"]["se_off"] < fit["players"]["P9"]["se_off"]
    assert fit["players"]["P0"]["eb_weight_off"] > fit["players"]["P9"]["eb_weight_off"]

    # Martonosi 140 order-statistics shape check
    feats_5x28 = rng.normal(0.4, 0.1, size=(5, 28))
    x140 = compute_martonosi_140_order_statistics(feats_5x28)
    assert x140.shape == (140,)
    with pytest.raises(ValueError):
        compute_martonosi_140_order_statistics(np.zeros((4, 28)))

    # Trap-Blocker #8: lineup_possessions < 30 -> pure additive L-RAPM, synergy_active=False
    lineup = ["P0", "P1", "P2", "P3", "P4"]
    lt30 = evaluate_lrapm_lineup(
        lineup_player_ids=lineup,
        rapm_players=fit["players"],
        lineup_possessions=29.0,
        player_features_5x28=feats_5x28,
    )
    assert lt30["synergy_active"] is False
    assert lt30["nonlinear_synergy_delta"] == 0.0
    assert lt30["mode"] == "ADDITIVE_LRAPM_ONLY"
    assert lt30["final_lineup_net_rating"] == lt30["lrapm_posterior_net_rating"]

    # lineup_possessions >= 30 -> Martonosi 140 activates
    ge30 = evaluate_lrapm_lineup(
        lineup_player_ids=lineup,
        rapm_players=fit["players"],
        lineup_possessions=30.0,
        player_features_5x28=feats_5x28,
    )
    assert ge30["synergy_active"] is True
    assert ge30["mode"] == "LRAPM_WITH_MARTONOSI_140_SYNERGY"
    assert ge30["martonosi_140"]["dim"] == 140


def test_nessis_two_stage_rebounding_and_trap_blocker_5_sink() -> None:
    def_5 = [
        {"player_id": "D1", "player_name": "Jokic", "beta_d": 0.12, "deferred_drb_lift": 0.035, "gamma": 0.8},
        {"player_id": "D2", "player_name": "Gordon", "beta_d": 0.08, "deferred_drb_lift": 0.010, "gamma": 0.3},
        {"player_id": "D3", "player_name": "Porter", "beta_d": 0.05, "deferred_drb_lift": 0.005, "gamma": 0.1, "perimeter_reb_factor": 0.15},
        {"player_id": "D4", "player_name": "Murray", "beta_d": 0.01, "deferred_drb_lift": 0.0, "gamma": -0.4, "perimeter_reb_factor": 0.20},
        {"player_id": "D5", "player_name": "Braun", "beta_d": 0.02, "deferred_drb_lift": 0.0, "gamma": -0.3, "perimeter_reb_factor": 0.25},
    ]
    off_5 = [{"player_id": f"O{k}", "beta_o": 0.02, "gamma": 0.0} for k in range(5)]

    # Omitting Team/OOB sink (< 0.0219) must fail closed
    with pytest.raises(ValueError):
        compute_nessis_zone_rebound_probs("AtRim", def_5, off_5, team_or_oob_sink_prob=0.0)

    res_drb = compute_nessis_zone_rebound_probs("AtRim", def_5, off_5, crash_policy="neutral", side="DRB", team_or_oob_sink_prob=0.045)
    assert abs(res_drb["sum_5_player_conditional_shares"] + res_drb["p_team_or_oob_rebound_sink"] - 1.0) < 1e-5
    assert res_drb["sum_5_player_conditional_shares"] < 1.0
    assert res_drb["inflation_prevented_pct"] >= 2.19

    # CrashPolicy check: offensive crash raises ORB% vs retreat
    orb_crash = compute_nessis_zone_rebound_probs("Corner3", def_5, off_5, crash_policy="crash", side="ORB", team_or_oob_sink_prob=0.05)
    orb_retreat = compute_nessis_zone_rebound_probs("Corner3", def_5, off_5, crash_policy="retreat", side="ORB", team_or_oob_sink_prob=0.05)
    assert orb_crash["pr_team_grabs_reb_given_zone"] > orb_retreat["pr_team_grabs_reb_given_zone"]

    # Deferred-rebound coupling check: box-out lift increases Stage-2 team DRB probability
    def_5_no_boxout = [dict(d, deferred_drb_lift=0.0) for d in def_5]
    drb_no_boxout = compute_nessis_zone_rebound_probs("AtRim", def_5_no_boxout, off_5, crash_policy="neutral", side="DRB", team_or_oob_sink_prob=0.045)
    assert res_drb["pr_team_grabs_reb_given_zone"] > drb_no_boxout["pr_team_grabs_reb_given_zone"]


def test_directed_assist_lane_geometry_and_0_2s_cutoff_trap_blocker_6() -> None:
    passer = (0.0, 0.0)
    shooter = (10.0, 0.0)

    # Naive <= pi/2 bug check: defender at (16.0, 0.0) is in forward half-plane (angle = 0 <= pi/2)
    # yet is 6 ft BEHIND the shooter, NOT on segment [P, S] -> d_seg = 6.0 ft, lane is wide open!
    behind_shooter = compute_point_to_segment_lane_geometry(passer, shooter, (16.0, 0.0), w0_ft=COURT_REALTY_W0_FT)
    assert behind_shooter["naive_pi_over_2_would_flag"] is True
    assert behind_shooter["in_segment_corridor"] is False
    assert abs(behind_shooter["d_seg_ft"] - 6.0) < 1e-6
    assert behind_shooter["lane_open_weight"] > 0.999

    # Signed perpendicular distance check: left (+y) vs right (-y) of ray (0,0)->(10,0)
    left_def = compute_point_to_segment_lane_geometry(passer, shooter, (5.0, 2.5), w0_ft=1.0)
    right_def = compute_point_to_segment_lane_geometry(passer, shooter, (5.0, -2.5), w0_ft=1.0)
    assert left_def["d_signed_ft"] > 0.0
    assert right_def["d_signed_ft"] < 0.0
    assert abs(left_def["d_signed_ft"] + right_def["d_signed_ft"]) < 1e-6

    # Court Realty w_0 = 1.0 ft scaling at d_seg = 1.0 ft
    at_w0 = compute_point_to_segment_lane_geometry(passer, shooter, (5.0, 1.0), w0_ft=1.0)
    assert abs(at_w0["lane_open_weight"] - (1.0 - math.exp(-0.5))) < 1e-6

    # 0-2s cutoff check
    valid_xa = compute_passing_lane_xa_weight(0.42, 1.2, passer, shooter, [(5.0, 8.0)])
    cutoff_xa = compute_passing_lane_xa_weight(0.42, 2.1, passer, shooter, [(5.0, 8.0)])
    assert valid_xa["cutoff_excluded"] is False
    assert valid_xa["xa_weight"] > 0.25
    assert cutoff_xa["cutoff_excluded"] is True
    assert cutoff_xa["xa_weight"] == 0.0

    # Directed assist network aggregation
    net = build_directed_assist_network(
        [
            {"team": "SAS", "assist_player": "Castle", "assist_player_id": "1", "scorer_player": "Wembanyama", "scorer_player_id": "2", "atrim": 20, "shortmidrange": 5, "longmidrange": 2, "corner3": 3, "arc3": 10, "total": 40},
        ]
    )
    assert net["n_directed_edges"] == 1
    assert 0.0 < net["edges"][0]["xa_0_2s_weighted_assists"] < 40.0


def test_sinkhorn_vacated_volume_and_skinner_sandholtz_drag_trap_blocker_7() -> None:
    # Basic entropic OT marginal conservation & zero slot
    ot = solve_entropic_sinkhorn_ot(
        r=[10.0, 0.0],
        c=[4.0, 6.0, 0.0],
        cost_matrix=[[0.2, 0.5, 100.0], [10.0, 10.0, 10.0]],
        eps=0.05,
    )
    assert ot["row_marginal_err"] < 1e-7
    assert ot["col_marginal_err"] < 1e-7
    assert ot["P"][0, 2] == 0.0
    assert ot["P"][1, 0] == 0.0

    roster = [
        {
            "player_id": "STAR",
            "player_name": "Star Out",
            "MIN": 34.0,
            "USG": 32.0,
            "FGA_AtRim": 7.0,
            "FGA_ShortMid": 4.0,
            "FGA_LongMid": 2.0,
            "FGA_Corner3": 1.0,
            "FGA_Arc3": 6.0,
            "FTA": 6.0,
            "PTS": 28.0,
            "TsPct": 0.62,
            "PotAST": 8.0,
            "RebChances": 14.0,
            "unassisted_fga_share": 0.65,
        },
        {
            "player_id": "SEC_CREATOR",
            "player_name": "Secondary Creator",
            "MIN": 31.0,
            "USG": 23.0,
            "FGA_AtRim": 4.5,
            "FGA_ShortMid": 3.5,
            "FGA_LongMid": 2.0,
            "FGA_Corner3": 1.0,
            "FGA_Arc3": 4.0,
            "FTA": 3.5,
            "PTS": 19.0,
            "TsPct": 0.57,
            "PotAST": 9.0,
            "RebChances": 7.0,
            "unassisted_fga_share": 0.58,
            "is_catch_and_shoot_finisher": False,
        },
        {
            "player_id": "FINISHER",
            "player_name": "Corner Shooter",
            "MIN": 28.0,
            "USG": 14.0,
            "FGA_AtRim": 1.5,
            "FGA_ShortMid": 0.5,
            "FGA_LongMid": 0.5,
            "FGA_Corner3": 3.5,
            "FGA_Arc3": 3.0,
            "FTA": 1.2,
            "PTS": 11.5,
            "TsPct": 0.60,
            "PotAST": 2.5,
            "RebChances": 6.0,
            "unassisted_fga_share": 0.15,
            "is_catch_and_shoot_finisher": True,
        },
        {
            "player_id": "WING_2",
            "player_name": "Wing Two",
            "MIN": 26.0,
            "USG": 17.0,
            "FGA_AtRim": 3.0,
            "FGA_ShortMid": 1.5,
            "FGA_LongMid": 0.5,
            "FGA_Corner3": 2.0,
            "FGA_Arc3": 3.0,
            "FTA": 2.0,
            "PTS": 13.0,
            "TsPct": 0.58,
            "PotAST": 3.0,
            "RebChances": 8.0,
            "unassisted_fga_share": 0.42,
            "is_catch_and_shoot_finisher": False,
        },
    ]
    res = reallocate_vacated_volume_sinkhorn(roster, out_or_book_pulled_ids=["STAR"], eps=0.05)
    assert res["skinner_sandholtz_theta"] == SKINNER_SANDHOLTZ_THETA == -0.62

    # All 9 channels strictly conserved
    for ch in VACATED_CHANNELS:
        assert res["channels"][ch]["conservation_abs_err"] < 1e-5

    by_id = {p["player_id"]: p for p in res["players"]}
    assert by_id["STAR"]["min_post"] == 0.0
    assert by_id["STAR"]["fga_post"] == 0.0
    assert by_id["STAR"]["pts_post"] == 0.0

    # Active players respect <= 48 min physical cap
    for pid in ("SEC_CREATOR", "FINISHER", "WING_2"):
        assert by_id[pid]["min_post"] <= 48.0 + 1e-6

    # Trap-Blocker #7: Secondary creators' FGA rises strictly faster than PTS; catch-and-shoot finisher does not suffer drag
    assert by_id["SEC_CREATOR"]["skinner_sandholtz_drag"]["delta_ts_pct"] < 0.0
    assert by_id["SEC_CREATOR"]["fga_rises_faster_than_pts"] is True
    assert by_id["FINISHER"]["skinner_sandholtz_drag"]["delta_ts_pct"] >= 0.0
    assert by_id["FINISHER"]["fga_rises_faster_than_pts"] is False

    # Direct helper check
    drag_creator = apply_skinner_sandholtz_ts_drag(0.58, delta_usage_share=0.06, unassisted_fga_share=0.60, is_catch_and_shoot_finisher=False)
    drag_finisher = apply_skinner_sandholtz_ts_drag(0.58, delta_usage_share=0.06, unassisted_fga_share=0.15, is_catch_and_shoot_finisher=True)
    assert drag_creator["delta_ts_pct"] < 0.0
    assert drag_finisher["delta_ts_pct"] >= 0.0


def test_real_lake_pipeline_and_receipt_integration() -> None:
    receipt = run_nba_spatial_lrapm_pipeline(season="2026-27", out_path=DEFAULT_RECEIPT_PATH)
    assert receipt["zero_bookmaker_contamination_verified"] is True
    assert receipt["pure_7bit_ascii_verified"] is True

    s1 = receipt["section_1_shot_diet_and_3pt_defense"]
    assert s1["trap_blocker_4_raw_opp_3pt_pct_banned"] is True
    assert s1["n_teams"] == 30
    assert s1["dwight_effect_sas_rim_protector_in_vs_out"]["rim_protector_in"]["delta_at_rim_freq_out_minus_in"] > 0.0

    s2 = receipt["section_2_lrapm_rosenbaum_and_synergy"]
    assert s2["lambda_off"] == 4000.0
    assert s2["lambda_def"] == 6000.0
    assert s2["omitted_reference_group"] == OMITTED_REFERENCE_GROUP
    assert s2["n_players_fitted"] >= 450
    assert s2["trap_blocker_8_lt30_additive"]["synergy_active"] is False
    assert s2["trap_blocker_8_lt30_additive"]["nonlinear_synergy_delta"] == 0.0
    assert s2["trap_blocker_8_ge30_martonosi_140"]["synergy_active"] is True

    s3 = receipt["section_3_nessis_zone_rebounding"]
    assert s3["trap_blocker_5_team_oob_sink_enforced"] is True
    assert s3["u_shaped_zone_rebound_curve"]["u_shaped_orb_verified"] is True
    assert s3["lake_team_oob_drb_sink_prob"] >= 0.0219
    for z in ZONES_5:
        assert s3["nessis_den_vs_sas_by_zone"][z]["sum_5_player_conditional_shares"] < 1.0

    s4 = receipt["section_4_directed_assist_network"]
    assert s4["trap_blocker_6_touch_time_cutoff_s"] == 2.0
    assert s4["trap_blocker_6_court_realty_w0_ft"] == 1.0
    assert s4["n_directed_edges"] >= 3000
    assert s4["lane_geometry_and_0_2s_cutoff_demo"]["excluded_gt_2s_iso_hold"]["xa_weight"] == 0.0

    s5 = receipt["section_5_sinkhorn_vacated_volume_and_ts_drag"]
    assert s5["trap_blocker_7_skinner_sandholtz_theta"] == -0.62
    for ch in VACATED_CHANNELS:
        assert s5["sinkhorn_reallocation"]["channels"][ch]["conservation_abs_err"] < 1e-5

    # Verify receipt file on disk is valid pure ASCII JSON
    disk_bytes = DEFAULT_RECEIPT_PATH.read_bytes()
    assert all(b < 128 for b in disk_bytes)
    loaded = json.loads(disk_bytes.decode("ascii"))
    assert loaded["schema_version"] == "nba_spatial_lrapm_sinkhorn_v1"
