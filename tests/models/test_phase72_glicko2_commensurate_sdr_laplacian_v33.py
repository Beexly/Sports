"""
Task 10 (Phase 72, Generation V33, BK-194..BK-199) RED -> GREEN Tests:
  - `bk194_state_space_discrete_grid_skill_filter` (arXiv:2308.02414 `abile`)
  - `bk195_commensurate_spike_slab_dynamic_prior` (arXiv:2508.05891 `footBayes`)
  - `bk196_adaptive_glicko2_mov_dominance` (arXiv:2607.01722)
  - `bk197_elo_history_sir_save_sdr` (arXiv:2606.24171 `SIR` & `SAVE`)
  - `bk198_fast_effective_resistance_laplacian` (arXiv:2609.23668)
  - `run_phase72_v33_retraining` (2,913 OOS NFL games, 0% Track-1 market contamination)
"""

from __future__ import annotations

import numpy as np

from intelligence.models.phase72_glicko2_commensurate_sdr_laplacian_v33 import (
    bk194_state_space_discrete_grid_skill_filter,
    bk195_commensurate_spike_slab_dynamic_prior,
    bk196_adaptive_glicko2_mov_dominance,
    bk197_elo_history_sir_save_sdr,
    bk198_fast_effective_resistance_laplacian,
    run_phase72_v33_retraining,
)


def test_bk194_to_bk198_state_space_spike_slab_glicko2_sdr_and_laplacian():
    # BK-194: Discrete-grid state-space skill filter moves posterior mean upward on wins and sums to 1
    ss = bk194_state_space_discrete_grid_skill_filter(margins_vs_opponents=[14.0, 10.0, 17.0], opp_means=[0.0, 0.2, 0.1])
    assert abs(ss["posterior_mass_sum"] - 1.0) < 1e-8
    assert ss["posterior_mean"] > 0.25
    assert ss["posterior_std"] > 0.0

    # BK-195: Commensurate spike-and-slab borrows heavily when aligned, drops carryover weight on regime shock
    cs_stable = bk195_commensurate_spike_slab_dynamic_prior(prior_ability=0.40, current_obs_ability=0.43, obs_se=0.25)
    cs_shock = bk195_commensurate_spike_slab_dynamic_prior(prior_ability=0.40, current_obs_ability=-0.75, obs_se=0.25)
    assert cs_stable["commensurate_spike_prob"] > cs_shock["commensurate_spike_prob"]
    assert abs(cs_shock["posterior_ability"] - (-0.75)) < abs(cs_stable["posterior_ability"] - (-0.75))

    # BK-196: Adaptive Glicko-2 updates mu upward after blowout win and inflates phi under structural shock
    g_win = bk196_adaptive_glicko2_mov_dominance(
        mu=1500.0, rd=85.0, sigma=0.06, opp_mu=1520.0, opp_rd=75.0, margin=17.0, epa_dominance=0.22, structural_shock=False
    )
    g_shock = bk196_adaptive_glicko2_mov_dominance(
        mu=1500.0, rd=85.0, sigma=0.06, opp_mu=1520.0, opp_rd=75.0, margin=17.0, epa_dominance=0.22, structural_shock=True
    )
    assert g_win["mu_new"] > 1500.0
    assert g_shock["rd_new"] > g_win["rd_new"]

    # BK-197: SIR + SAVE Sufficient Dimension Reduction extracts unit-norm directions from Elo history trajectories
    rng = np.random.default_rng(72)
    X_elo = rng.normal(0.0, 45.0, size=(320, 5))
    latent_trend = 0.6 * X_elo[:, 0] + 0.3 * (X_elo[:, 0] - X_elo[:, 4])
    y_out = (latent_trend + rng.normal(0.0, 20.0, size=320) > 0.0).astype(int)
    sdr = bk197_elo_history_sir_save_sdr(X_elo, y_out, n_slices=4)
    assert abs(np.linalg.norm(sdr["sir_direction_1"]) - 1.0) < 1e-6
    assert abs(np.linalg.norm(sdr["save_direction_1"]) - 1.0) < 1e-6
    assert abs(np.corrcoef(X_elo @ np.array(sdr["sir_direction_1"]), latent_trend)[0, 1]) > 0.55

    # BK-198: Fast non-iterative Effective-Resistance Graph Laplacian in underdetermined n_samples < n_nodes regime
    # 12 nodes, only 7 noisy samples!
    rng_g = np.random.default_rng(2609)
    Y_under = rng_g.normal(size=(7, 12))
    Y_under[:, 1] = Y_under[:, 0] + 0.15 * rng_g.normal(size=7)  # strongly coupled pair (0,1)
    lap = bk198_fast_effective_resistance_laplacian(Y_under, sparsity_keep_frac=0.35)
    L_hat = np.asarray(lap["laplacian_matrix"], dtype=float)
    assert L_hat.shape == (12, 12)
    assert np.max(np.abs(L_hat @ np.ones(12))) < 1e-7
    assert np.min(np.linalg.eigvalsh(L_hat)) >= -1e-7
    assert lap["r_eff_0_1"] < lap["mean_pairwise_r_eff"]


def test_phase72_v33_walkforward_retraining_2913_games():
    res = run_phase72_v33_retraining()
    assert res["n_oos_games"] == 2913
    assert res["zero_bookmaker_verified"] is True
    assert res["oos_brier_v33"] < 0.2179
    assert len(res["week12_2026_v33"]) == 16
