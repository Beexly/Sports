"""
Task 6 (Phase 58, V24) Tests:
  - BK-144 (K01 + K07 + K20 + AP-09 + AP-11): Track-2 Hasbrouck Information Share, Shin De-Vig,
    Monotone SCOP-Spline Nonnegative Density, FWL/Lowdin Market Whitening, MMI-PID Synergy &
    Non-Commutative `[U_inj, U_steam]` CLV Gate (`0.0%` Track-1 contamination).
  - BK-145 (K13 + K21 + AP-03 + AP-05 + AP-10): 5-Regime Shootout-Gumbel / Grind-Clayton Factor
    R-Vine SGP Copula, Discrete PIT Integration, Frechet Bounds, Anti-Cannibalization & Humility-Locked
    Baker-McHale Conformal Kelly.
  - BK-146 (K22): Bertsimas-Sim DRO + P20 CVaR Cash Optimizer (Zero-Floor Ban), DPP Covariance
    Repulsion + Late-Swap `ROV_FLEX` Real-Option Value + 10-Week Real 2026 W1-W10 DFS Backtest w/ DST.
"""

from __future__ import annotations

import numpy as np

from intelligence.models.phase58_market_surface_rvine_dro_lateswap_dfs_v24 import (
    bk144_k01_k07_k20_market_surface_fwl_pid_track2,
    bk145_k13_k21_regime_factor_rvine_and_conformal_kelly,
    bk146_k22_dro_cvar_cash_and_dpp_lateswap_rov_gpp_milp,
    run_phase58_market_rvine_dro_dfs_v24,
)


def test_bk144_shin_devig_scop_nonnegative_density_fwl_lowdin_and_commutator():
    # Alt-spread survival quotes (strike margins vs survival P(Margin > strike))
    strikes = np.array([-14.5, -7.5, -3.5, -2.5, 2.5, 3.5, 7.5, 14.5])
    raw_over_probs = np.array([0.86, 0.72, 0.58, 0.54, 0.42, 0.37, 0.22, 0.09])

    rng = np.random.default_rng(19)
    X_mkt = rng.normal(size=(120, 2))
    X_raw = 0.65 * X_mkt[:, [0]] + rng.normal(size=(120, 3))

    t2 = bk144_k01_k07_k20_market_surface_fwl_pid_track2(
        decimal_odds_two_way=(1.36, 3.40),
        alt_strikes=strikes,
        alt_raw_survival_probs=raw_over_probs,
        X_market=X_mkt,
        X_layer2_raw=X_raw,
        injury_shock_ts=100.0,
        steam_move_ts=145.0,
        injury_logit_delta=0.28,
        steam_logit_delta=0.22,
    )
    assert abs(sum(t2["shin_fair_probs"]) - 1.0) < 1e-12
    assert t2["favorite_longshot_bias_corrected"] is True
    # AP-09: Monotone SCOP-spline implied density has ZERO negative mass anywhere
    assert t2["scop_min_density"] >= 0.0
    assert abs(t2["scop_density_integral"] - 1.0) < 1e-2
    # K07: Exact FWL orthogonality to market & Lowdin identity covariance
    assert t2["fwl_max_market_dot"] < 1e-10
    assert t2["lowdin_identity_frobenius_err"] < 1e-9
    # K20 / AP-11: Injury BEFORE steam -> unpriced edge; Steam BEFORE injury -> already priced!
    t2_late = bk144_k01_k07_k20_market_surface_fwl_pid_track2(
        decimal_odds_two_way=(1.36, 3.40),
        alt_strikes=strikes,
        alt_raw_survival_probs=raw_over_probs,
        X_market=X_mkt,
        X_layer2_raw=X_raw,
        injury_shock_ts=180.0,
        steam_move_ts=110.0,
        injury_logit_delta=0.28,
        steam_logit_delta=0.22,
    )
    assert t2["commutator_residual_edge"] > t2_late["commutator_residual_edge"] + 0.05


def test_bk145_regime_rvine_sgp_frechet_and_conformal_anti_cannibal_kelly():
    shootout = bk145_k13_k21_regime_factor_rvine_and_conformal_kelly(
        leg_probs=(0.54, 0.52),
        regime="Shootout_Gumbel",
        latent_rho=0.52,
        is_discrete_count_leg=(False, True),
        p_low_90=0.565,
        market_breakeven=0.5238,
        decimal_odds=1.91,
        existing_ticket_corr=0.0,
    )
    indep_prod = 0.54 * 0.52
    assert shootout["min_psd_eig"] >= 1e-8
    assert shootout["joint_prob"] > indep_prod + 0.03
    assert shootout["frechet_bounds_satisfied"] is True
    assert shootout["conformal_kelly_fraction"] > 0.0

    # AP-10 Anti-Cannibalization: high correlation (0.82) with existing ticket slashes incremental Kelly
    cannibal = bk145_k13_k21_regime_factor_rvine_and_conformal_kelly(
        leg_probs=(0.54, 0.52),
        regime="Shootout_Gumbel",
        latent_rho=0.52,
        is_discrete_count_leg=(False, True),
        p_low_90=0.565,
        market_breakeven=0.5238,
        decimal_odds=1.91,
        existing_ticket_corr=0.82,
    )
    assert cannibal["conformal_kelly_fraction"] < 0.35 * shootout["conformal_kelly_fraction"]

    # Humility lock: if p_low_90 < market_breakeven, Kelly MUST be identically 0.0!
    locked = bk145_k13_k21_regime_factor_rvine_and_conformal_kelly(
        leg_probs=(0.54, 0.52),
        regime="Shootout_Gumbel",
        latent_rho=0.52,
        is_discrete_count_leg=(False, True),
        p_low_90=0.510,
        market_breakeven=0.5238,
        decimal_odds=1.91,
        existing_ticket_corr=0.0,
    )
    assert locked["conformal_kelly_fraction"] == 0.0

    # Tail-dependence ordering check (Finding 3): on extreme Overs (p=0.12), Shootout_Gumbel >> Grind_Clayton!
    ext_gumbel = bk145_k13_k21_regime_factor_rvine_and_conformal_kelly(
        leg_probs=(0.12, 0.12), regime="Shootout_Gumbel", latent_rho=0.55, is_discrete_count_leg=(True, True)
    )
    ext_clayton = bk145_k13_k21_regime_factor_rvine_and_conformal_kelly(
        leg_probs=(0.12, 0.12), regime="Grind_Clayton", latent_rho=0.55, is_discrete_count_leg=(True, True)
    )
    ext_frank = bk145_k13_k21_regime_factor_rvine_and_conformal_kelly(
        leg_probs=(0.12, 0.12), regime="Blowout_Frank", latent_rho=0.55, is_discrete_count_leg=(True, False)
    )
    assert ext_gumbel["joint_prob"] > ext_clayton["joint_prob"] + 0.015
    assert ext_frank["frechet_bounds_satisfied"] is True
    assert ext_gumbel["discrete_pit_subinterval_applied"] is True


def test_bk146_dro_cash_zero_floor_ban_lateswap_rov_and_10wk_2026_dfs():
    # Late-window FLEX player (4:25pm / SNF) with news volatility has strictly positive Real-Option Value
    rov_late = bk146_k22_dro_cvar_cash_and_dpp_lateswap_rov_gpp_milp(
        flex_is_late_window=True,
        late_pivot_upside_sd=6.5,
        decoy_zero_floor_prob=0.22,
    )
    rov_early = bk146_k22_dro_cvar_cash_and_dpp_lateswap_rov_gpp_milp(
        flex_is_late_window=False,
        late_pivot_upside_sd=6.5,
        decoy_zero_floor_prob=0.22,
    )
    assert rov_late["rov_flex_bonus_pts"] > rov_early["rov_flex_bonus_pts"] + 1.0
    assert rov_late["cash_decoy_banned"] is True

    out = run_phase58_market_rvine_dro_dfs_v24()
    assert out["status"] == "OK"
    assert out["track1_market_contamination_pct"] == 0.0
    assert out["track2_real_market_audit"]["n_timestamped_odds_rows"] >= 25000
    dfs = out["dfs_2026_10wk_dro_dpp_rov_backtest"]
    assert dfs["n_slates"] == 10
    assert dfs["salary_cap_enforced"] == 50000
    assert dfs["max_observed_lineup_salary"] <= 50000
    assert all(s["cash_salary"] <= 50000 and s["gpp_mean_salary"] <= 50000 for s in dfs["weekly_slates"])
    assert dfs["dst_variance_included"] is True
    assert dfs["late_window_rov_flex_only"] is True
    assert dfs["mean_top1_lineup_pts"] >= 145.0
