#!/usr/bin/env python3
"""
Wave 1 W1-C tests for:
1. 80/80 active NBA rules (zero PASS_CLEAR stubs) + OOF Ridge/LGBM learned weights.
2. Two-side (home + away) LEBRON (0672), Dummy RAPM (1805), WP-RAPM (M-101),
   DARKO Kalman (M-098), Voronoi 3D REB (ma389-sp22), Spielman Kron Assist (2302.11362),
   and Franks Counterpoints (1503.01898) with Sinkhorn conservation.

Pure 7-bit ASCII only.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List

import numpy as np

from intelligence.nba.reasoning.nba_80_rules_and_learned_weights import (
    NBA_80_RULES_CATALOG,
    evaluate_nba_80_rules,
    fit_oof_ridge_and_lgbm_weights,
)
from intelligence.nba.spatial.nba_spatial_lrapm_and_sinkhorn import (
    compute_two_side_franks_counterpoints_1503_01898,
    compute_two_side_lebron_0672,
    compute_two_side_spielman_kron_assist_2302_11362,
    compute_two_side_voronoi_3d_reb_ma389_sp22,
    fit_two_side_dummy_rapm_1805,
    fit_two_side_wp_rapm_m101,
    run_two_side_darko_kalman_m098,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
RULES_PATH = REPO_ROOT / "intelligence" / "nba" / "reasoning" / "nba_80_rules_and_learned_weights.py"
SPATIAL_PATH = REPO_ROOT / "intelligence" / "nba" / "spatial" / "nba_spatial_lrapm_and_sinkhorn.py"
TEST_PATH = Path(__file__).resolve()


def test_pure_7bit_ascii_and_zero_pass_clear_stubs() -> None:
    for p in (RULES_PATH, SPATIAL_PATH, TEST_PATH):
        raw = p.read_bytes()
        non_ascii = [idx for idx, b in enumerate(raw) if b >= 128]
        assert not non_ascii, f"Non-ASCII byte in {p}: {non_ascii[:10]}"

    src = RULES_PATH.read_text(encoding="ascii")
    assert "PASS_CLEAR" not in src, "Stubbed PASS_CLEAR placeholder found in nba_80_rules_and_learned_weights.py"


def test_all_80_rules_active_and_triggerable_with_oof_ridge_lgbm_weights() -> None:
    rng = np.random.default_rng(20261204)
    n_rows = 300
    fnames = [
        "net_efficiency_diff",
        "efg_pct_diff",
        "tov_rate_diff",
        "oreb_pct_diff",
        "ftr_diff",
        "lagged_win_pct_diff",
        "non_neutral_home",
        "rest_diff_capped",
        "b2b_asymmetry",
        "pace_diff",
        "ot_debiased_margin_diff",
    ]
    X = rng.normal(0.0, 1.0, size=(n_rows, len(fnames)))
    logits = 0.7 * X[:, 0] + 0.4 * X[:, 1] - 0.3 * X[:, 2] + 0.25 * X[:, 5]
    probs = 1.0 / (1.0 + np.exp(-logits))
    y = rng.binomial(1, probs).astype(np.float64)
    ts = np.arange(n_rows, dtype=np.float64) * 86400.0

    oof = fit_oof_ridge_and_lgbm_weights(X, y, fnames, timestamps=ts, k_folds=5)
    assert oof["folds_fit"] >= 3
    assert math.isfinite(oof["oof_ridge_brier"]) and 0.0 < oof["oof_ridge_brier"] < 0.35
    assert math.isfinite(oof["oof_lgbm_brier"]) and 0.0 < oof["oof_lgbm_brier"] < 0.35
    assert math.isfinite(oof["oof_blend_brier"]) and 0.0 < oof["oof_blend_brier"] < 0.35

    ridge_sum = sum(v["oof_ridge_weight"] for v in oof["weights_by_feature"].values())
    lgbm_sum = sum(v["oof_lgbm_weight"] for v in oof["weights_by_feature"].values())
    assert abs(ridge_sum - 1.0) < 1e-4
    assert abs(lgbm_sum - 1.0) < 1e-4

    clean = evaluate_nba_80_rules({}, learned_weights=oof["weights_by_feature"])
    assert clean["rules_evaluated_count"] == 80
    assert clean["active_rules_implemented_count"] == 80
    assert clean["veto_triggered"] is False
    for r in clean["rules"]:
        assert r["action"] != "PASS_CLEAR"
        assert r["active_rule_implemented"] is True
        assert math.isfinite(r["oof_ridge_weight"])
        assert math.isfinite(r["oof_lgbm_weight"])
        assert math.isfinite(r["oof_blend_weight"])

    # Trigger every single one of the 80 rules across targeted contexts
    contexts: List[Dict[str, object]] = [
        {
            "strategy": "unfiltered_high_volume_spray",
            "selection_metric": "accuracy",
            "ece_bins_nonempty_pct": 0.60,
            "raw_edge_prob": 0.15,
            "fav_dog_split_pooled": True,
            "has_two_sided_sharp_line": False,
            "garch_normalized_by_exposure": False,
            "garch_ranked_by_unconditional_variance": False,
            "garch_alpha": 0.50,
            "garch_beta": 0.50,
            "player_mpg": 7.0,
            "player_gp": 5,
            "in_game_star_exit": True,
            "garch_sigma_ratio": 1.60,
            "prop_market": "player_assists",
            "player_pos": "PG",
            "home_scorekeeper_bias": 2.1,
            "away_scorekeeper_bias": -1.5,
            "prior_home_scorekeeper_bias": 1.8,
            "corpus_keyword_collision": True,
            "uses_raw_opp_3p_pct": True,
            "opp_3pa_rate_allowed": 0.48,
            "pools_corner_and_arc_3": True,
            "uses_raw_fg_pct_over_sq": True,
            "hot_hand_streak_z": 2.8,
            "includes_team_oob_reb_sink": True,
            "lineup_beta_d_minus_beta_o": 0.12,
            "includes_self_oreb_double_count": True,
            "guard_uncontested_dreb_share": 0.82,
            "rim_miss_orb_prob": 0.48,
            "assist_hold_sec": 2.6,
            "post_catch_dribbles": 3.0,
            "xa_receiver_separation_ft": 8.5,
            "pools_assisted_3pt_prior": True,
            "pot_ast_to_ast_ratio": 2.50,
            "vacated_usage_delta": 0.10,
            "teammate_copresence_regime_shift": True,
            "lpl_allocative_blind_spot": True,
            "projected_usage_pct": 41.0,
            "esa_sse_pooled": True,
            "coupled_state_incomplete": True,
            "synergy_possessions": 15.0,
            "lrapm_shrinkage_applied": False,
            "rapm_lambda_off": 5000.0,
            "rapm_lambda_def": 4000.0,
            "dummy_rapm_low_min_included": False,
            "shot_surface_fga": 180.0,
            "unseen_lineup_unanimous_consent": False,
            "home_b2b": True,
            "home_3in4": True,
            "tz_west_shift_hours": 3.0,
            "away_b2b": True,
            "schedule_fatigue_var_share": 0.01,
            "revenge_weight_requested": 0.25,
            "visiting_star_gate_extrapolated": True,
            "max_feature_abs_rho": 0.72,
            "rest_days": 8.0,
            "position_features_isolated": False,
            "compact_cv_beats_bloated": False,
            "in_fold_screening_only": False,
            "mccaffrey_ess": 12.0,
            "pace_normalized_48min": False,
            "uses_oliver_possessions": False,
            "sim_team_fga": 103.0,
            "dk_reb_weight": 0.5,
            "dk_ast_weight": 1.25,
            "uses_log_minutes_offset": False,
            "pools_rate_and_count": True,
            "ref_applied_to_side_or_spread": True,
            "uses_duma_rim_foul_leverage": False,
            "assumes_legacy_l2m_home_bias": True,
            "attacker_defender_foul_logit_delta": 0.45,
            "foul_hazard_monotone": False,
            "abs_moneyline": 3000.0,
            "endgame_lead": 3,
            "endgame_clock_sec": 2.0,
            "endgame_opp_3p_pct": 0.42,
            "ft_cross_trip_cooling": True,
            "pbp_trajectory_logged": False,
            "min_team_gp": 4,
            "ot_indicator_included_in_fit": False,
            "naive_hwse_hr_lt_1_uncorrected": True,
            "available_at_lt_tipoff": False,
            "era_decay_half_life": 5.0,
            "tv_timeout_momentum_claimed": True,
            "ville_m_t": 8.0,
        },
        {
            "prop_market": "player_blocks",
            "arena_blk_stl_bias": 1.4,
            "player_corner3_share": 0.42,
            "shot_quality_delta": 0.05,
            "away_b2b": True,
            "home_b2b": False,
            "endgame_lead": 3,
            "endgame_clock_sec": 4.5,
            "opp_oroft_prob": 0.64,
        },
    ]

    triggered_all = set()
    for c in contexts:
        res = evaluate_nba_80_rules(c, learned_weights=oof["weights_by_feature"])
        for r in res["rules"]:
            if r["triggered"]:
                triggered_all.add(r["rule_id"])

    expected_all = {spec["rule_id"] for spec in NBA_80_RULES_CATALOG}
    missing = sorted(expected_all - triggered_all)
    assert not missing, f"Rules not triggered across test contexts: {missing}"


def test_two_side_lebron_dummy_rapm_wp_rapm_darko_voronoi_kron_and_franks() -> None:
    rng = np.random.default_rng(20261204)

    # 1. Two-side LEBRON (0672)
    home_p = [
        {"player_id": f"H{i}", "minutes": 32.0 - 2 * i, "possessions": 1800.0, "pts_per36": 24.0 - 2 * i, "ast_per36": 6.0 - 0.5 * i, "ts_pct": 0.60 - 0.01 * i, "eb_orapm": 2.5 - 0.4 * i, "eb_drapm_saved": 1.2 - 0.2 * i}
        for i in range(5)
    ]
    away_p = [
        {"player_id": f"A{i}", "minutes": 30.0 - 2 * i, "possessions": 1500.0, "pts_per36": 17.0 - i, "ast_per36": 3.5, "ts_pct": 0.55, "eb_orapm": 0.2 - 0.2 * i, "eb_drapm_saved": 0.1 - 0.1 * i}
        for i in range(5)
    ]
    leb = compute_two_side_lebron_0672(home_p, away_p)
    leb_swap = compute_two_side_lebron_0672(away_p, home_p)
    assert math.isfinite(leb["home_minus_away_lebron_diff"])
    assert abs(leb["home_minus_away_lebron_diff"] + leb_swap["home_minus_away_lebron_diff"]) < 1e-6

    # 2. Two-side Dummy RAPM (1805)
    n_obs = 120
    Xh = rng.binomial(1, 0.5, size=(n_obs, 6)).astype(np.float64)
    Xa = rng.binomial(1, 0.5, size=(n_obs, 6)).astype(np.float64)
    yh = 114.0 + Xh @ np.array([2.0, 1.0, 0.5, -0.5, -1.0, -2.0]) + rng.normal(0.0, 4.0, size=n_obs)
    ya = 112.0 + Xa @ np.array([1.5, 0.8, 0.2, -0.2, -0.8, -1.5]) + rng.normal(0.0, 4.0, size=n_obs)
    w_obs = np.full(n_obs, 95.0)
    dum = fit_two_side_dummy_rapm_1805(
        Xh, Xh, Xa, Xa, yh, ya, w_obs,
        [f"H{i}" for i in range(6)], [f"A{i}" for i in range(6)],
        [32.0, 28.0, 24.0, 18.0, 12.0, 6.5],
        [30.0, 26.0, 22.0, 16.0, 8.0, 5.0],
    )
    assert dum["home"]["n_low_minute_players"] == 1
    assert dum["away"]["n_low_minute_players"] == 2
    assert math.isfinite(dum["home"]["low_minute_dummy_off_coef"])
    assert math.isfinite(dum["away"]["low_minute_dummy_def_coef"])

    # 3. Two-side WP-RAPM (M-101)
    d_wp = 0.01 * (Xh[:, :5].sum(axis=1) - Xa[:, :5].sum(axis=1)) + rng.normal(0.0, 0.02, size=n_obs)
    wp_fit = fit_two_side_wp_rapm_m101(Xh[:, :5], Xa[:, :5], d_wp, w_obs, [f"H{i}" for i in range(5)], [f"A{i}" for i in range(5)])
    wp_swap = fit_two_side_wp_rapm_m101(Xa[:, :5], Xh[:, :5], -d_wp, w_obs, [f"A{i}" for i in range(5)], [f"H{i}" for i in range(5)])
    assert math.isfinite(wp_fit["net_wp_rapm_diff"])
    assert abs(wp_fit["net_wp_rapm_diff"] + wp_swap["net_wp_rapm_diff"]) < 1e-5

    # 4. Two-side DARKO Kalman (M-098)
    kf = run_two_side_darko_kalman_m098([2.0, 3.5, 4.0, 2.8, 3.2], [-1.0, -0.5, 0.2, -0.8, -0.4])
    kf_swap = run_two_side_darko_kalman_m098([-1.0, -0.5, 0.2, -0.8, -0.4], [2.0, 3.5, 4.0, 2.8, 3.2])
    assert kf["home"]["posterior_var"] > 0.0 and kf["away"]["posterior_var"] > 0.0
    assert abs(kf["home_minus_away_darko_diff"] + kf_swap["home_minus_away_darko_diff"]) < 1e-6

    # 5. Two-side Voronoi 3D REB (ma389-sp22)
    h_xyz = [{"player_id": f"H{i}", "x": 6.0 + i * 2.5, "y": 20.0 + i * 2.0, "z_reach": 10.2 - 0.2 * i} for i in range(5)]
    a_xyz = [{"player_id": f"A{i}", "x": 8.0 + i * 2.5, "y": 21.0 + i * 2.0, "z_reach": 9.8 - 0.1 * i} for i in range(5)]
    vor = compute_two_side_voronoi_3d_reb_ma389_sp22(h_xyz, a_xyz, sink_prob=0.045)
    assert abs(vor["total_conserved_mass"] - 1.0) < 1e-5
    assert vor["home_total_reb_prob"] > 0.0 and vor["away_total_reb_prob"] > 0.0

    # 6. Two-side Spielman Kron Assist Redistribution (2302.11362)
    adj_h = np.array([
        [0, 5, 4, 3, 2, 1],
        [5, 0, 3, 2, 1, 0],
        [4, 3, 0, 4, 2, 1],
        [3, 2, 4, 0, 3, 0],
        [2, 1, 2, 3, 0, 1],
        [1, 0, 1, 0, 1, 0],
    ], dtype=float)
    adj_a = adj_h * 0.8
    kron = compute_two_side_spielman_kron_assist_2302_11362(
        adj_h, adj_a,
        [8.0, 5.0, 4.0, 3.0, 2.0, 1.0],
        [7.0, 4.0, 3.5, 2.5, 2.0, 0.5],
        home_active_indices=(0, 1, 2, 3, 4),
        away_active_indices=(0, 1, 2, 3, 4),
    )
    assert kron["home"]["conservation_abs_err"] < 1e-6
    assert kron["away"]["conservation_abs_err"] < 1e-6
    assert len(kron["home"]["redistributed_assists"]) == 5

    # 7. Two-side Franks Counterpoints (1503.01898)
    cost_h = np.abs(np.subtract.outer(np.arange(5), np.arange(5))) + 0.1
    cost_a = cost_h.copy()
    franks = compute_two_side_franks_counterpoints_1503_01898(
        [22.0, 18.0, 15.0, 12.0, 10.0],
        [20.0, 17.0, 14.0, 13.0, 9.0],
        [21.0, 16.0, 14.0, 11.0, 9.0],
        [18.0, 15.0, 12.0, 10.0, 8.0],
        cost_h,
        cost_a,
    )
    franks_swap = compute_two_side_franks_counterpoints_1503_01898(
        [21.0, 16.0, 14.0, 11.0, 9.0],
        [18.0, 15.0, 12.0, 10.0, 8.0],
        [22.0, 18.0, 15.0, 12.0, 10.0],
        [20.0, 17.0, 14.0, 13.0, 9.0],
        cost_a,
        cost_h,
    )
    assert franks["home_defense_counterpoints"]["conservation_abs_err"] < 1e-6
    assert franks["away_defense_counterpoints"]["conservation_abs_err"] < 1e-6
    assert abs(franks["net_home_def_minus_away_def_saved"] + franks_swap["net_home_def_minus_away_def_saved"]) < 1e-5


def test_context_builder_wires_all_7_spatial_kernels_and_nondefault_oof_weights() -> None:
    from intelligence.nba.reasoning.nba_26_layer_context_builder import build_nba_26_layer_context_packet

    pkt = build_nba_26_layer_context_packet(
        away_team="DEN",
        home_team="PHI",
        tipoff_utc="2026-12-03T00:00:00Z",
        as_of="2026-12-02T20:00:00Z",
        game_id="401910077",
        pure_coach_first=True,
        validate=True,
    )
    layers = pkt["layers"]
    l03 = layers["L03_nba_net_rating_and_lrapm"]["signals"]
    l12 = layers["L12_nba_rim_protection_and_glass_geometry"]["signals"]
    l17 = layers["L17_nba_player_vs_scheme_shot_zones"]["signals"]
    l18 = layers["L18_nba_lineup_synergy_and_continuity"]["signals"]
    l21 = layers["L21_nba_playmaking_assist_network_and_tov"]["signals"]
    l25 = layers["L25_nba_80_rules_interactions_and_treecomp"]["signals"]

    assert "home" in l03["two_side_lebron_0672"] and "away" in l03["two_side_lebron_0672"]
    assert "home" in l03["two_side_darko_kalman_m098"] and "away" in l03["two_side_darko_kalman_m098"]
    assert l12["two_side_voronoi_3d_reb_ma389_sp22"]["home_total_reb_prob"] > 0.0
    assert l12["two_side_voronoi_3d_reb_ma389_sp22"]["away_total_reb_prob"] > 0.0
    assert "home_defense_counterpoints" in l17["two_side_franks_counterpoints_1503_01898"]
    assert "away_defense_counterpoints" in l17["two_side_franks_counterpoints_1503_01898"]
    assert "home" in l18["two_side_dummy_rapm_1805"] and "away" in l18["two_side_dummy_rapm_1805"]
    assert "home_team_wp_rapm" in l18["two_side_wp_rapm_m101"] and "away_team_wp_rapm" in l18["two_side_wp_rapm_m101"]
    assert "home" in l21["two_side_spielman_kron_assist_2302_11362"] and "away" in l21["two_side_spielman_kron_assist_2302_11362"]

    assert l25["oof_learned_weights_net_eff_ridge"] > 0.0
    assert l25["oof_learned_weights_net_eff_lgbm"] > 0.0
    assert abs(l25["oof_learned_weights_net_eff_ridge"] - l25["oof_learned_weights_net_eff_lgbm"]) > 1e-4
    if l12["oob_rebound_sink_rate"] > 0.0:
        assert l25["includes_team_oob_reb_sink"] is False
