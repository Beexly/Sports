"""
Task 5 (Phase 57, V24) Tests:
  - BK-139 (K03): Philox Owen-Scrambled Sobol RQMC + Control Variates (`Var_RQMC_CV <= 0.05 * Var_MC`)
  - BK-140 (K09): 1D Wavelet Scattering Intermittency + Hurdle-ZINB (`VMR >= 1.82`) + Field-Truncated
    Pareto-Gamma (`max(Y_play) <= 100 - yardline_own`)
  - BK-141 (K02): Minimum-KL Entropic Tilting onto Team Macro Moments & Score Lattice (`ESS >= 0.65 * S`)
  - BK-142: Game-Coupled Spatial-WOPR All-Position Prop Hierarchy (QB Pass, RB Rush, WR/TE Rec Yds, Rec, TD)
  - BK-143: Multiplicative Heteroskedastic N-ACI & Asymmetric TA-CQR (Slashing Winkler Interval Score)
"""

from __future__ import annotations

import numpy as np

from intelligence.models.phase57_rqmc_tilting_naci_game_coupled_props_v24 import (
    bk139_k03_philox_owen_sobol_rqmc_sampler,
    bk140_k09_wavelet_scattering_hurdle_zinb_tpg_generator,
    bk141_k02_minimum_kl_entropic_tilting_score_lattice,
    bk143_heteroskedastic_n_aci_and_ta_cqr_intervals,
    run_phase57_rqmc_tilting_naci_props_v24,
)


def test_bk139_owen_sobol_rqmc_cv_variance_reduction():
    res = bk139_k03_philox_owen_sobol_rqmc_sampler(n_worlds=1024, dim=16, n_replicates=16, seed=20261124)
    assert res["n_worlds"] == 1024
    assert res["dim"] == 16
    # Spec K03: RQMC + Control Variates achieves >= 20x variance reduction (<= 0.05x Crude MC variance)
    assert res["variance_ratio_rqmc_cv_over_mc"] <= 0.05


def test_bk140_wavelet_scattering_hurdle_zinb_and_field_truncated_tpg():
    steady_seq = np.array([58.0, 62.0, 55.0, 60.0, 59.0, 61.0, 57.0, 60.0])
    boombust_seq = np.array([12.0, 148.0, 8.0, 132.0, 15.0, 155.0, 9.0, 128.0])

    st = bk140_k09_wavelet_scattering_hurdle_zinb_tpg_generator(
        trailing_yards_seq=steady_seq, mean_targets=7.5, yardline_own=35.0, n_sim=4000, seed=11
    )
    bb = bk140_k09_wavelet_scattering_hurdle_zinb_tpg_generator(
        trailing_yards_seq=boombust_seq, mean_targets=7.5, yardline_own=35.0, n_sim=4000, seed=11
    )
    assert bb["wavelet_intermittency_ratio"] > st["wavelet_intermittency_ratio"]
    assert bb["explosive_tail_weight_pi"] > st["explosive_tail_weight_pi"]
    assert bb["target_count_vmr"] >= 1.82
    # Hard physical field boundary from Own 35: max single-play gain cannot exceed 65.0 yards!
    assert bb["max_single_play_yards"] <= 65.0 + 1e-9
    assert bb["td_boundary_mass_prob"] > 0.0


def test_bk141_minimum_kl_entropic_tilting_moment_match_and_ess():
    rng = np.random.default_rng(77)
    S = 10000
    # Un-tilted player worlds whose sum of receiving yards averages ~235 and rushing ~112
    rec_sum = rng.normal(235.0, 42.0, size=S)
    rush_sum = rng.normal(112.0, 28.0, size=S)
    margin = rng.normal(2.2, 13.4, size=S)

    tilt = bk141_k02_minimum_kl_entropic_tilting_score_lattice(
        world_team_pass_yds=rec_sum,
        world_team_rush_yds=rush_sum,
        world_home_margin=margin,
        target_pass_yds=248.0,
        target_rush_yds=118.0,
        target_margin=3.4,
    )
    assert tilt["converged"] is True
    assert tilt["max_moment_abs_error"] < 1e-3
    assert tilt["ess_ratio"] >= 0.65
    assert tilt["key_number_3_or_7_prob"] > tilt["non_key_adjacent_prob"]


def test_bk143_heteroskedastic_n_aci_slashes_winkler_score():
    rng = np.random.default_rng(2026)
    n = 2500
    mu = rng.uniform(12.0, 110.0, size=n)
    true_sd = 4.0 + 2.6 * np.sqrt(mu)
    # Right-skewed nonnegative realization
    y = np.maximum(0.0, mu + rng.standard_t(df=6, size=n) * true_sd * 0.82)
    arch_sd = 0.15 * true_sd

    wk_keys = [(2020, w // 32) for w in range(len(y))]
    cal = bk143_heteroskedastic_n_aci_and_ta_cqr_intervals(
        y_true=y, mu_pred=mu, epistemic_sd=arch_sd, alpha=0.20, week_keys=wk_keys
    )
    assert cal["warmup_excluded_count"] >= 40
    assert cal["oos_evaluated_count"] == len(y) - cal["warmup_excluded_count"]
    assert cal["weekly_batch_conformal"] is True
    assert 0.76 <= cal["n_aci_coverage"] <= 0.85
    # Heteroskedastic N-ACI + nonnegative clamping beats flat homoskedastic ACI on Winkler Interval Score!
    assert cal["n_aci_winkler_score"] < cal["homoskedastic_aci_winkler_score"]
    assert cal["min_lower_bound"] >= 0.0


def test_full_phase57_v24_game_coupled_all_position_props():
    out = run_phase57_rqmc_tilting_naci_props_v24()
    assert out["status"] == "OK"
    wr = out["markets"]["wr_te_receiving_yards"]
    assert wr["n_oos_player_weeks"] >= 10500
    assert wr["v24_game_coupled_mae"] <= wr["v20_reference_mae"]
    assert wr["n_aci_80_winkler"] < wr["homo_aci_80_winkler"]
    assert 0.77 <= wr["n_aci_80_coverage"] <= 0.84
    assert 0.87 <= wr["n_aci_90_coverage"] <= 0.93
