"""Unit tests for Phase 11 Deep Corpus Alpha Kernels v3 (BK-14 through BK-19)."""

from __future__ import annotations

import numpy as np

from intelligence.kernels.corpus_deep_alpha_kernels_v3 import (
    apply_walsh_joshi_blend,
    doinkalytics_expected_fg_made,
    doinkalytics_fg_make_prob,
    fast_pressure_sack_weight,
    fit_schedule_adjusted_epa_ridge,
    nfl_sgp_clayton_joint_prob,
    qb_kneeldown_rush_haircut,
    sheaf_roster_truth_consistency_audit,
    solve_exact_convex_scenario_kelly,
    walsh_joshi_calibration_optimal_blend,
    wheatcroft_cumulative_outcome_deviation,
)


def test_bk14_wheatcroft_cod_distinguishes_hot_luck_from_cold_slump() -> None:
    hot = wheatcroft_cumulative_outcome_deviation([1, 1, 1, 1, 1], [0.40, 0.40, 0.40, 0.40, 0.40])
    cold = wheatcroft_cumulative_outcome_deviation([0, 0, 0, 0, 0], [0.60, 0.60, 0.60, 0.60, 0.60])
    assert hot["cod_quantile"] > 0.90 and hot["cod_z"] > 2.0
    assert cold["cod_quantile"] < 0.10 and cold["cod_z"] < -2.0


def test_bk15_schedule_adjusted_epa_ridge_recovers_team_strength() -> None:
    # Elite offense A crushes B and C; strong defense C suppresses B
    matchups = [
        ("A", "B", 0.25, 1.0),
        ("A", "C", 0.10, 1.0),
        ("B", "A", -0.05, 1.0),
        ("B", "C", -0.20, 1.0),
        ("C", "A", 0.00, 1.0),
        ("C", "B", 0.05, 1.0),
    ]
    rat = fit_schedule_adjusted_epa_ridge(matchups, l2_alpha=1.0)
    assert rat["A"][0] > rat["C"][0] > rat["B"][0]  # off rating order
    assert rat["C"][1] > rat["B"][1]                # C has stronger defense than B


def test_bk16_nfl_farm_empirical_kneel_copula_and_pressure() -> None:
    hc = qb_kneeldown_rush_haircut(1.0)
    assert -2.35 < hc < -2.00
    assert qb_kneeldown_rush_haircut(0.0) == 0.0

    # QB-WR has positive upper-tail lift; QB-RB is flat
    j_wr = nfl_sgp_clayton_joint_prob(0.50, 0.50, "QB-WR")
    j_rb = nfl_sgp_clayton_joint_prob(0.50, 0.50, "QB-RB")
    assert j_wr > 0.28 and abs(j_rb - 0.25) < 1e-6
    assert fast_pressure_sack_weight(1.7) == 1.56 > fast_pressure_sack_weight(2.7)


def test_bk17_doinkalytics_weather_distance_and_rz_stall_physics() -> None:
    p_short_dome = doinkalytics_fg_make_prob(32.0, wind_mph=0.0, temp_f=70.0, is_dome=True)
    p_long_wind_rain = doinkalytics_fg_make_prob(52.0, wind_mph=18.0, temp_f=34.0, is_dome=False, is_grass=True, is_precip=True)
    assert p_short_dome > 0.94
    assert p_long_wind_rain < p_short_dome - 0.30

    fg_stall = doinkalytics_expected_fg_made(team_implied_pts=24.0, team_rz_td_rate=0.45, is_dome=True)
    fg_td_machine = doinkalytics_expected_fg_made(team_implied_pts=24.0, team_rz_td_rate=0.72, wind_mph=16.0, is_precip=True)
    assert fg_stall["expected_fg_made"] > fg_td_machine["expected_fg_made"] + 0.4


def test_bk18_exact_convex_scenario_kelly_allocates_to_positive_ev_and_zero_to_negative() -> None:
    # 4 equiprobable worlds: Bet 0 is +EV (wins 3/4 at +100), Bet 1 is -EV (wins 1/4 at +100)
    R = np.array([
        [1.0, -1.0],
        [1.0, -1.0],
        [1.0, -1.0],
        [-1.0, 1.0],
    ])
    res = solve_exact_convex_scenario_kelly(R, kelly_fraction=0.25, max_single_stake=0.05, max_total_exposure=0.10)
    assert res["stakes"][0] > 0.01
    assert res["stakes"][1] < 1e-4
    assert res["expected_log_growth"] > 0.0


def test_bk19_walsh_joshi_calibration_blend_and_sheaf_diggs_override() -> None:
    rng = np.random.default_rng(11)
    y = rng.integers(0, 2, size=300).astype(float)
    good = np.clip(0.25 + 0.50 * y + rng.normal(0.0, 0.12, size=300), 0.05, 0.95)
    noisy = rng.uniform(0.1, 0.9, size=300)
    wj = walsh_joshi_calibration_optimal_blend([good, noisy], y, l2_uniform=0.01)
    assert wj["weights"][0] > wj["weights"][1]
    blended = apply_walsh_joshi_blend([good, noisy], wj["weights"], wj["temperature"])
    assert float(np.mean((blended - y) ** 2)) < float(np.mean((noisy - y) ** 2))

    # Sheaf audit reproduces exact Stefon Diggs stale-local-IR override!
    audit = sheaf_roster_truth_consistency_audit(
        player_name="Stefon Diggs",
        local_json_active=False,
        espn_live_active=True,
        market_prop_active=True,
        recent_pbp_played=True,
    )
    assert audit["repair_class"] == "stale_local_override"
    assert audit["resolved_active"] is True
    assert audit["contradictions"] == ["local_json"]


def test_bk20_choe_ramdas_anytime_valid_brier_cs() -> None:
    from intelligence.kernels.corpus_deep_alpha_kernels_v3 import choe_ramdas_anytime_valid_brier_cs

    rng = np.random.default_rng(99)
    n = 400
    y = rng.integers(0, 2, size=n).astype(float)
    p_sharp = np.where(y == 1.0, 0.72, 0.28)
    p_coin = np.full(n, 0.50)
    res_good = choe_ramdas_anytime_valid_brier_cs(p_sharp, p_coin, y, alpha=0.05)
    res_tie = choe_ramdas_anytime_valid_brier_cs(p_coin, p_coin, y, alpha=0.05)
    assert res_good["beats_market_anytime_valid"] is True
    assert res_good["cs_lower"] > 0.05
    assert res_tie["beats_market_anytime_valid"] is False

