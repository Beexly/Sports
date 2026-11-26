"""Sovereign V66-Props Clean-Room Mathematical Engine (`BK-579P..BK-586P`).

Applies the complete Sovereign V66 framework (`BK-579..BK-586`) directly to NFL player
prop projections (`prop_quantile_matchup_engine.py` & `wave_t_ot_biomech_and_sharp_props_engine.py`):
  1. BK-581-Props: 4-Block Frisch-Waugh-Lovell (FWL) Differential Block-Ridge for Props
     (Block A Usage/Snap/Volume -> Block B Efficiency/NGS -> Block C Matchup/Trench ->
      Block D Environmental/Weather/Rest) with per-block ridge penalties and finite-sample
     effective-df Bai-Lee-Liang (ICML 2021) logit deflation.
  2. BK-579-Props + BK-580-Props: Inductive & K-Fold Cross-Venn-Abers `[p0, p1]` interval
     calibration on Quantile-50 / FWL prop scores + Geometric-Odds Pooling + Identity-Anchored
     Monotone Beta Calibration (`Kull et al. 2017`) + Anti-Regression Stage-5 Eligibility Gate.
  3. BK-582-Props: Regime-Gated Swap-Antisymmetric Prop Matchup Interactions (`WR vs CB`,
     `Edge vs OT x OL Depletion`, `Kicker x Outdoor Wind`, `Short-Week Rest Snap Compression`).
  4. BK-584-Props: Bayesian Multilevel Gamma QB Snap-Timing (`CV = 1/sqrt(alpha_q)`, `1/alpha_q`)
     & Road Silent-Count Crowd Compression dynamically scaling projected player snap counts.
  5. BK-585-Props: Score-Driven Dynamic Bivariate Poisson + Cattelan-Varin-Firth EWMA BT for
     discrete player count props (`receptions`, `tackles`, `sacks`, `carries`, `completions`).
  6. BK-583-Props & BK-586-Props: Continuous Reflected Gaussian `SmoothECE` & Non-Exchangeable
     Weighted Adaptive Conformal Intervals (`WACI`) for prop quantiles.

Pure 7-bit ASCII, deterministic NumPy/math, `< 1e-8` parity with `sovereign-v66-props-calibrator.ts`.
"""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np

from intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming import (
    bk579_inductive_and_cross_venn_abers_calibrate,
    bk580_fit_predict_monotone_beta_calibration,
    bk583_smooth_kernel_ece_and_distance_to_calibration,
    bk586_weighted_adaptive_conformal_interval,
    pool_venn_abers_and_beta_log_linear,
)

SOVEREIGN_V66_PROPS_POLICY: dict[str, Any] = {
    "version": "SOVEREIGN_V66_PROPS_ENGINE",
    "kernel_range": "BK-579P..BK-586P",
    "fwl_blocks": ("A_usage_volume", "B_efficiency_ngs", "C_matchup_trench", "D_env_weather_rest"),
    "active_kernels_added": 8,
    "active_kernels_total": 607,
    "surface_id": 27,
    "strict_zero_bookmaker_pre_stage5": True,
    "clean_room_implementation": True,
}


def _clip_prob(p: float, eps: float = 1e-6) -> float:
    return float(min(1.0 - eps, max(eps, float(p))))


def _sigmoid(x: float) -> float:
    xc = max(-30.0, min(30.0, float(x)))
    if xc >= 0.0:
        z = math.exp(-xc)
        return 1.0 / (1.0 + z)
    z = math.exp(xc)
    return z / (1.0 + z)


def _logit(p: float) -> float:
    pc = _clip_prob(p, 1e-6)
    return math.log(pc / (1.0 - pc))


def raw_quantile50_gaussian_over_prob(
    q25: float,
    q50: float,
    q75: float,
    line: float,
) -> dict[str, float]:
    """Baseline uncalibrated Quantile-50 IQR-normal transformation (`p_q50_over`)."""
    q25_f = float(q25)
    q50_f = max(q25_f, float(q50))
    q75_f = max(q50_f + 0.25, float(q75))
    ln_f = float(line)
    half_iqr = (q75_f - q50_f) if q50_f >= ln_f else (q50_f - q25_f)
    iqr_scale = max(0.75, half_iqr / 0.67448975)
    z_q50 = (q50_f - ln_f) / iqr_scale
    p_over = _clip_prob(0.5 * (1.0 + math.erf(z_q50 / math.sqrt(2.0))), 0.02)
    return {
        "z_q50": round(z_q50, 8),
        "iqr_scale": round(iqr_scale, 8),
        "p_q50_raw_over": round(p_over, 8),
    }


# ============================================================================
# 1. BK-581-Props: 4-Block Frisch-Waugh-Lovell (FWL) Differential Block-Ridge
# ============================================================================


def _fit_single_block_logistic_with_offset(
    Z_block: np.ndarray,
    y_bin: np.ndarray,
    offset: np.ndarray,
    lam: float,
    fit_intercept: bool = False,
    max_iter: int = 160,
) -> tuple[float, np.ndarray]:
    n, d = Z_block.shape
    if d == 0:
        b0 = _logit(float(np.clip(np.mean(y_bin), 0.1, 0.9))) if fit_intercept else 0.0
        return b0, np.zeros(0, dtype=np.float64)
    w = np.zeros(d, dtype=np.float64)
    b0 = _logit(float(np.clip(np.mean(y_bin), 0.1, 0.9))) if fit_intercept else 0.0
    lam_eff = max(0.25, float(lam))
    lr = min(0.25, 2.2 / (lam_eff / max(1, n) + 2.2))
    for _ in range(max_iter):
        eta = np.clip(offset + b0 + Z_block @ w, -25.0, 25.0)
        p = 1.0 / (1.0 + np.exp(-eta))
        err = p - y_bin
        grad_w = (Z_block.T @ err + lam_eff * w) / max(1, n)
        w_next = w - lr * grad_w
        b0_next = float(b0 - lr * float(np.mean(err))) if fit_intercept else 0.0
        if float(np.max(np.abs(w_next - w))) + abs(b0_next - b0) < 1e-9:
            w, b0 = w_next, b0_next
            break
        w, b0 = w_next, b0_next
    return b0, w



def bk581_props_fit_predict_4block_fwl_ridge(
    X_usage_train: Sequence[Sequence[float]],
    X_efficiency_train: Sequence[Sequence[float]],
    X_matchup_train: Sequence[Sequence[float]],
    X_env_train: Sequence[Sequence[float]],
    y_over_train: Sequence[int | float],
    X_usage_query: Sequence[Sequence[float]],
    X_efficiency_query: Sequence[Sequence[float]],
    X_matchup_query: Sequence[Sequence[float]],
    X_env_query: Sequence[Sequence[float]],
    l2_penalties_abcd: tuple[float, float, float, float] = (12.0, 45.0, 85.0, 140.0),
    fwl_ridge: float = 1.0,
    bll_tau: float = 0.65,
) -> dict[str, Any]:
    """BK-581-Props: 4-Block Cascading Frisch-Waugh-Lovell Differential Ridge for Player Props.

    Blocks:
      - Block A (`Usage / Snap Share / Volume`): primary anchor, lowest L2 penalty.
      - Block B (`Efficiency / NGS Tracking`): residualized onto `(I - P_A)`.
      - Block C (`Matchup / Opponent Trench`): residualized onto `(I - P_{AB})`.
      - Block D (`Environmental / Weather / Rest`): residualized onto `(I - P_{ABC})`.
    Applies adaptive per-block effective-degrees-of-freedom trace accounting and
    Bai, Lee & Liang (ICML 2021) finite-sample logit deflation.
    """
    tr_blocks_raw = [
        np.asarray(X_usage_train, dtype=np.float64),
        np.asarray(X_efficiency_train, dtype=np.float64),
        np.asarray(X_matchup_train, dtype=np.float64),
        np.asarray(X_env_train, dtype=np.float64),
    ]
    q_blocks_raw = [
        np.asarray(X_usage_query, dtype=np.float64),
        np.asarray(X_efficiency_query, dtype=np.float64),
        np.asarray(X_matchup_query, dtype=np.float64),
        np.asarray(X_env_query, dtype=np.float64),
    ]
    y = np.array([1.0 if float(v) >= 0.5 else 0.0 for v in y_over_train], dtype=np.float64)
    n = len(y)
    if n < 6:
        raise ValueError("bk581_props requires >= 6 training observations.")

    n_q = q_blocks_raw[0].shape[0]
    Z_tr_list: list[np.ndarray] = []
    Z_q_list: list[np.ndarray] = []
    for xb_tr, xb_q in zip(tr_blocks_raw, q_blocks_raw):
        if xb_tr.ndim == 1:
            xb_tr = xb_tr[:, None]
        if xb_q.ndim == 1:
            xb_q = xb_q[:, None]
        if xb_tr.shape[0] != n or xb_q.shape[0] != n_q or xb_tr.shape[1] != xb_q.shape[1]:
            raise ValueError("All 4 prop blocks must share row counts and matching feature widths.")
        if xb_tr.shape[1] == 0:
            Z_tr_list.append(np.zeros((n, 0), dtype=np.float64))
            Z_q_list.append(np.zeros((n_q, 0), dtype=np.float64))
            continue
        mu = np.mean(xb_tr, axis=0)
        sd = np.std(xb_tr, axis=0)
        sd = np.where(sd < 1e-8, 1.0, sd)
        Z_tr_list.append(np.clip((xb_tr - mu) / sd, -3.5, 3.5))
        Z_q_list.append(np.clip((xb_q - mu) / sd, -3.5, 3.5))

    # Cascading FWL orthogonalization across Blocks A -> B -> C -> D
    gam = max(1e-3, float(fwl_ridge))
    Z_perp_tr: list[np.ndarray] = [Z_tr_list[0]]
    Z_perp_q: list[np.ndarray] = [Z_q_list[0]]
    max_cov_before = 0.0
    max_cov_after = 0.0

    for k in range(1, 4):
        basis_tr = np.hstack([b for b in Z_perp_tr if b.shape[1] > 0]) if any(b.shape[1] > 0 for b in Z_perp_tr) else np.zeros((n, 0))
        basis_q = np.hstack([b for b in Z_perp_q if b.shape[1] > 0]) if any(b.shape[1] > 0 for b in Z_perp_q) else np.zeros((n_q, 0))
        zk_tr = Z_tr_list[k]
        zk_q = Z_q_list[k]
        if basis_tr.shape[1] > 0 and zk_tr.shape[1] > 0:
            cov_bef = float(np.max(np.abs(basis_tr.T @ zk_tr) / float(n)))
            max_cov_before = max(max_cov_before, cov_bef)
            gram = basis_tr.T @ basis_tr + gam * np.eye(basis_tr.shape[1], dtype=np.float64)
            P_k = np.linalg.solve(gram, basis_tr.T @ zk_tr)
            rk_tr = zk_tr - basis_tr @ P_k
            rk_q = zk_q - basis_q @ P_k
            cov_aft = float(np.max(np.abs(basis_tr.T @ rk_tr) / float(n)))
            max_cov_after = max(max_cov_after, cov_aft)
            Z_perp_tr.append(rk_tr)
            Z_perp_q.append(rk_q)
        else:
            Z_perp_tr.append(zk_tr)
            Z_perp_q.append(zk_q)

    # Sequential block-ridge fitting with adaptive effective-df scaling
    offset_tr = np.zeros(n, dtype=np.float64)
    offset_q = np.zeros(n_q, dtype=np.float64)
    intercept = 0.0
    weights_by_block: list[list[float]] = []
    block_lams_used: list[float] = []

    for b_idx in range(4):
        zb_tr = Z_perp_tr[b_idx]
        zb_q = Z_perp_q[b_idx]
        d_b = zb_tr.shape[1]
        # Scale penalty mildly with sqrt(d_b) so wide noisy blocks automatically receive stronger shrinkage
        lam_b = float(l2_penalties_abcd[b_idx]) * math.sqrt(max(1.0, float(d_b) / 3.0))
        block_lams_used.append(round(lam_b, 6))
        b0_step, wb = _fit_single_block_logistic_with_offset(
            zb_tr,
            y,
            offset=offset_tr,
            lam=lam_b,
            fit_intercept=(b_idx == 0),
        )
        if b_idx == 0:
            intercept = b0_step
            offset_tr = offset_tr + b0_step
            offset_q = offset_q + b0_step
        if d_b > 0:
            offset_tr = offset_tr + zb_tr @ wb
            offset_q = offset_q + zb_q @ wb
        weights_by_block.append([round(float(v), 8) for v in wb])

    # Compute per-block finite-sample effective degrees of freedom tr(H_b)
    p_tr_raw = 1.0 / (1.0 + np.exp(-np.clip(offset_tr, -25.0, 25.0)))
    v_diag = p_tr_raw * (1.0 - p_tr_raw)
    df_blocks: list[float] = []
    for b_idx in range(4):
        zb_tr = Z_perp_tr[b_idx]
        if zb_tr.shape[1] == 0:
            df_blocks.append(0.0)
            continue
        eig_b = np.linalg.eigvalsh((zb_tr.T * v_diag) @ zb_tr)
        eig_pos = np.maximum(0.0, eig_b)
        df_b = float(np.sum(eig_pos / (eig_pos + block_lams_used[b_idx])))
        df_blocks.append(round(df_b, 6))

    df_total = 1.0 + sum(df_blocks)
    kappa_bll = 1.0 / math.sqrt(1.0 + max(0.0, float(bll_tau)) * df_total / float(n))

    deflated_tr = kappa_bll * offset_tr
    deflated_q = kappa_bll * offset_q
    probs_tr = [round(_clip_prob(_sigmoid(float(v)), 1e-5), 8) for v in deflated_tr]
    probs_q = [round(_clip_prob(_sigmoid(float(v)), 1e-5), 8) for v in deflated_q]

    return {
        "kernel_id": "BK-581P",
        "intercept": round(intercept, 8),
        "block_penalties_abcd": block_lams_used,
        "effective_df_abcd": df_blocks,
        "effective_df_total": round(df_total, 6),
        "bll_deflation_kappa": round(kappa_bll, 8),
        "max_cross_block_cov_before_fwl": round(max_cov_before, 8),
        "max_cross_block_cov_after_fwl": round(max_cov_after, 8),
        "weights_abcd": {
            "A_usage_volume": weights_by_block[0],
            "B_efficiency_ngs": weights_by_block[1],
            "C_matchup_trench": weights_by_block[2],
            "D_env_weather_rest": weights_by_block[3],
        },
        "train_probs": probs_tr,
        "query_probs": probs_q,
    }


# ============================================================================
# 2. BK-582-Props: Regime-Gated Swap-Antisymmetric Prop Matchup Interactions
# ============================================================================


def bk582_props_swap_antisymmetric_interactions(
    wr_separation_z: float = 0.0,
    cb_coverage_grade_z: float = 0.0,
    man_coverage_rate: float = 0.30,
    edge_prwr_z: float = 0.0,
    ot_pass_block_z: float = 0.0,
    opp_ol_starters_out: int = 0,
    own_dl_starters_out: int = 0,
    own_kicker_skill_z: float = 0.0,
    opp_kicker_skill_z: float = 0.0,
    wind_mph: float = 0.0,
    is_indoor: bool = True,
    player_rest_days: float = 7.0,
    opp_rest_days: float = 7.0,
    base_snap_share: float = 0.65,
) -> dict[str, float]:
    """BK-582-Props: Strictly swap-antisymmetric (`I(A, B) == -I(B, A)`) prop matchup physics.

      1. `ix_wr_vs_cb_separation`: WR separation z vs CB coverage z amplified by symmetric man-rate.
      2. `ix_edge_vs_ot_pressure`: Edge PRWR/get-off z vs OT pass-block z x symmetric trench depletion.
      3. `ix_kicker_vs_wind_antisym`: Outdoor wind > 10 mph x `(own_kicker_z - opp_kicker_z)`.
      4. `ix_short_week_snap_compression`: Rest-fatigue asymmetry shrinking short-week RB/WR snap share.
    """
    man_r = max(0.0, min(1.0, float(man_coverage_rate)))
    ix_wr_cb = (float(wr_separation_z) - float(cb_coverage_grade_z)) * (1.0 + 0.30 * man_r)

    tot_trench_out = max(0, int(opp_ol_starters_out)) + max(0, int(own_dl_starters_out))
    depletion_amp = 1.0 + 0.35 * float(tot_trench_out)
    trench_count_diff = float(int(opp_ol_starters_out) - int(own_dl_starters_out))
    ix_edge_ot = depletion_amp * (float(edge_prwr_z) - float(ot_pass_block_z)) + 0.12 * trench_count_diff

    wind_eff = 0.0 if bool(is_indoor) else max(0.0, float(wind_mph) - 10.0)
    wind_gate = math.tanh(wind_eff / 8.0)
    ix_kick_wind = wind_gate * (float(own_kicker_skill_z) - float(opp_kicker_skill_z))

    own_fatigue = math.log1p(math.exp(6.0 - float(player_rest_days)))
    opp_fatigue = math.log1p(math.exp(6.0 - float(opp_rest_days)))
    snap_s = max(0.05, min(1.0, float(base_snap_share)))
    ix_rest_snap = (opp_fatigue - own_fatigue) * (0.35 + 0.65 * snap_s)

    composite = 0.35 * ix_wr_cb + 0.30 * ix_edge_ot + 0.15 * ix_kick_wind + 0.20 * ix_rest_snap
    return {
        "ix_wr_vs_cb_separation": round(ix_wr_cb, 8),
        "ix_edge_vs_ot_pressure": round(ix_edge_ot, 8),
        "ix_kicker_vs_wind_antisym": round(ix_kick_wind, 8),
        "ix_short_week_snap_compression": round(ix_rest_snap, 8),
        "prop_regime_composite": round(composite, 8),
    }


# ============================================================================
# 3. BK-584-Props: Bayesian Multilevel Gamma Snap-Timing Player Volume Scaler
# ============================================================================


def bk584_props_snap_timing_volume_modifier(
    base_projected_snaps: float,
    qb_gamma_shape_alpha: float = 5.20,
    motion_at_snap_rate: float = 0.28,
    is_away_team: bool = False,
    is_indoor_or_loud_stadium: bool = False,
    crowd_decibels: float = 92.0,
    player_rest_days: float = 7.0,
    prior_log_shape_psi0: float = 1.65,
) -> dict[str, float]:
    """BK-584-Props: Scales projected player snap volume via QB Gamma snap-timing variability.

    Per Nguyen, Yurko & Matthews (`JRSS-A` Nov 2025, `doi:10.1093/jrsssa/qnaf185`), play-level
    motion-to-snap timing `delta_i ~ Gamma(mu_i, alpha_q)` has relative variance `1 / alpha_q`
    and `CV_q = 1 / sqrt(alpha_q)`.
      - Higher QB timing unpredictability (`alpha_q < alpha_0`) suppresses defensive havoc and
        sustains 3rd-down conversions, expanding offensive play & snap volume.
      - Away offenses operating on silent count in loud stadiums (`crowd_decibels > 88`) suffer
        cadence compression (`alpha_eff = alpha_q * exp(0.35 * crowd_excess)`), early pressures,
        and play-count starvation (e.g. GB starved to 44 plays at SoFi).
    """
    alpha_raw = max(0.60, min(25.0, float(qb_gamma_shape_alpha)))
    alpha_0 = math.exp(float(prior_log_shape_psi0))

    silent_active = bool(is_away_team) and (bool(is_indoor_or_loud_stadium) or float(crowd_decibels) >= 95.0)
    crowd_excess = max(0.0, float(crowd_decibels) - 88.0) / 20.0 if silent_active else 0.0
    alpha_eff = alpha_raw * math.exp(0.35 * crowd_excess)

    inv_alpha_var = 1.0 / alpha_eff
    inv_alpha_0 = 1.0 / alpha_0
    cv_eff = math.sqrt(inv_alpha_var)
    cv_0 = math.sqrt(inv_alpha_0)

    mot_r = max(0.0, min(0.85, float(motion_at_snap_rate)))
    # Timing variability drive-extension boost minus road silent-count TOP starvation
    timing_drive_delta = 0.14 * (cv_eff - cv_0) * (0.40 + 0.60 * mot_r) - 0.055 * crowd_excess
    # Short-week rest (< 6 days) compresses skill-player snap ceiling by up to ~6%
    short_week_excess = max(0.0, 6.5 - float(player_rest_days))
    rest_snap_tax = -0.015 * min(3.5, short_week_excess)

    volume_mult = float(np.clip(1.0 + timing_drive_delta + rest_snap_tax, 0.82, 1.14))
    adj_snaps = max(0.0, float(base_projected_snaps) * volume_mult)

    return {
        "effective_gamma_alpha": round(alpha_eff, 6),
        "inv_alpha_relative_variance": round(inv_alpha_var, 6),
        "snap_timing_cv": round(cv_eff, 6),
        "silent_count_compression_active": 1.0 if silent_active else 0.0,
        "snap_volume_multiplier": round(volume_mult, 8),
        "adjusted_projected_snaps": round(adj_snaps, 6),
    }


# ============================================================================
# 4. BK-585-Props: Dynamic Bivariate Poisson + EWMA BT for Player Prop Counts
# ============================================================================


def _poisson_survival_gt_line(lam: float, line: float) -> float:
    """Exact discrete Poisson tail `P(Y > floor(line))` for half-integer/integer prop lines."""
    lam_c = max(0.02, min(45.0, float(lam)))
    k_max = int(math.floor(float(line) + 1e-9))
    if k_max < 0:
        return 1.0
    # Sum PMF k=0..k_max in log-stable recurrence
    term = math.exp(-lam_c)
    cdf = term
    for k in range(1, k_max + 1):
        term = term * (lam_c / float(k))
        cdf += term
        if cdf >= 1.0 - 1e-12:
            cdf = 1.0
            break
    return _clip_prob(1.0 - cdf, 1e-5)


def bk585_props_dynamic_bivariate_poisson_and_ewma_bt(
    player_count_history: Sequence[float],
    opp_allowed_count_history: Sequence[float],
    line: float,
    snap_volume_multiplier: float = 1.0,
    shared_pace_lambda0: float = 0.25,
    gas_step: float = 0.14,
    decay_phi: float = 0.90,
) -> dict[str, float]:
    """BK-585-Props: Score-Driven Dynamic Bivariate Poisson & EWMA BT for Discrete Count Props.

    Replaces continuous linear regression on discrete counts (`receptions`, `tackles`, `sacks`,
    `carries`, `completions`) with Koopman & Lit (`JRSS-A` 2015) + Nolan et al. (`arXiv:2608.07168`)
    bivariate conditional Poisson `(Y_player, Y_opp_context)` sharing pace intensity `lambda0`,
    updated sequentially via scaled Poisson score innovations + Cattelan-Varin-Firth EWMA BT
    line-clearing ability.
    """
    p_hist = [max(0.0, float(v)) for v in player_count_history]
    o_hist = [max(0.0, float(v)) for v in opp_allowed_count_history]
    if not p_hist:
        raise ValueError("bk585_props requires at least 1 prior player count observation.")

    prior_mean = max(0.15, sum(p_hist) / float(len(p_hist)))
    opp_prior = max(0.15, sum(o_hist) / float(len(o_hist))) if o_hist else prior_mean
    lam0 = max(0.0, min(0.50 * prior_mean, float(shared_pace_lambda0)))
    omega_p = math.log(max(0.08, prior_mean - lam0))
    omega_o = math.log(max(0.08, opp_prior - lam0))

    kappa = max(0.02, min(0.35, float(gas_step)))
    phi = max(0.70, min(0.99, float(decay_phi)))
    ln_f = float(line)

    a_player = 0.0
    bt_beat_line = 0.0
    for y_t in p_hist:
        a_player = phi * a_player
        bt_beat_line = phi * bt_beat_line
        lam_t = math.exp(max(-3.0, min(3.8, omega_p + a_player))) + lam0
        innov = (y_t - lam_t) / math.sqrt(max(0.25, lam_t))
        a_player += kappa * innov
        y_beat = 1.0 if y_t > ln_f else (0.5 if abs(y_t - ln_f) <= 1e-9 else 0.0)
        p_bt = _sigmoid(bt_beat_line)
        bt_beat_line += 1.6 * kappa * (y_beat - p_bt)

    d_opp_allow = 0.0
    for yo_t in o_hist:
        d_opp_allow = phi * d_opp_allow
        lam_ot = math.exp(max(-3.0, min(3.8, omega_o + d_opp_allow))) + lam0
        innov_o = (yo_t - lam_ot) / math.sqrt(max(0.25, lam_ot))
        d_opp_allow += 0.65 * kappa * innov_o

    vol_m = max(0.75, min(1.25, float(snap_volume_multiplier)))
    lam_indep = math.exp(max(-3.0, min(3.8, omega_p + a_player + 0.35 * d_opp_allow))) * vol_m
    lam_total = max(0.03, lam_indep + lam0 * vol_m)

    p_pois_over = _poisson_survival_gt_line(lam_total, ln_f)
    p_ewma_bt = _clip_prob(_sigmoid(bt_beat_line + 0.25 * d_opp_allow), 1e-5)
    p_blend = _clip_prob(_sigmoid(0.72 * _logit(p_pois_over) + 0.28 * _logit(p_ewma_bt)), 1e-5)

    return {
        "lambda_player_total": round(lam_total, 8),
        "dynamic_attack_state": round(a_player, 8),
        "dynamic_opp_allowance_state": round(d_opp_allow, 8),
        "ewma_bt_ability": round(bt_beat_line, 8),
        "p_poisson_over": round(p_pois_over, 8),
        "p_ewma_bt_over": round(p_ewma_bt, 8),
        "p_bivariate_count_over": round(p_blend, 8),
    }


# ============================================================================
# 5. End-to-End V66-Props Multiprobability Calibrator & Anti-Regression Gate
# ============================================================================


def _pava_eval_presorted_with_single_query(
    s_sorted: Sequence[float],
    y_sorted: Sequence[float],
    q: float,
    y_q: float,
    pw: float,
) -> float:
    """Exact O(m) PAVA evaluation inserting `(q, y_q, pw)` into pre-sorted `(s_sorted, y_sorted)`."""
    import bisect

    ins_idx = bisect.bisect_right(s_sorted, q)
    n_base = len(s_sorted)

    blk_min: list[float] = []
    blk_max: list[float] = []
    blk_wy: list[float] = []
    blk_w: list[float] = []

    def _push_point(sv: float, yv: float, wv: float) -> None:
        if blk_max and abs(sv - blk_max[-1]) <= 1e-12:
            blk_max[-1] = sv
            blk_wy[-1] += wv * yv
            blk_w[-1] += wv
        else:
            blk_min.append(sv)
            blk_max.append(sv)
            blk_wy.append(wv * yv)
            blk_w.append(wv)
        while len(blk_w) >= 2:
            if (blk_wy[-2] / blk_w[-2]) <= (blk_wy[-1] / blk_w[-1]) + 1e-15:
                break
            blk_max[-2] = blk_max[-1]
            blk_wy[-2] += blk_wy[-1]
            blk_w[-2] += blk_w[-1]
            blk_min.pop()
            blk_max.pop()
            blk_wy.pop()
            blk_w.pop()

    for idx in range(n_base + 1):
        if idx == ins_idx:
            _push_point(q, y_q, pw)
        if idx < n_base:
            _push_point(s_sorted[idx], y_sorted[idx], 1.0)

    m = len(blk_w)
    for j in range(m):
        if blk_min[j] - 1e-12 <= q <= blk_max[j] + 1e-12:
            return _clip_prob(blk_wy[j] / blk_w[j], 1e-6)
    if q < blk_min[0]:
        return _clip_prob(blk_wy[0] / blk_w[0], 1e-6)
    if q > blk_max[-1]:
        return _clip_prob(blk_wy[-1] / blk_w[-1], 1e-6)
    for j in range(m - 1):
        if blk_max[j] < q < blk_min[j + 1]:
            v0 = _clip_prob(blk_wy[j] / blk_w[j], 1e-6)
            v1 = _clip_prob(blk_wy[j + 1] / blk_w[j + 1], 1e-6)
            span = blk_min[j + 1] - blk_max[j]
            if span <= 1e-12:
                return 0.5 * (v0 + v1)
            frac = (q - blk_max[j]) / span
            return (1.0 - frac) * v0 + frac * v1
    return _clip_prob(blk_wy[-1] / blk_w[-1], 1e-6)


def fast_exact_venn_abers_calibrate(
    cal_scores: Sequence[float],
    cal_labels: Sequence[int | float],
    query_scores: Sequence[float],
    fold_ids: Sequence[int] | None = None,
    pseudo_weight: float = 1.0,
) -> dict[str, Any]:
    """Pre-sorted exact Inductive & Cross-Venn-Abers calibrator (`< 1e-12` parity with BK-579)."""
    s_base = [float(s) for s in cal_scores]
    y_base = [1.0 if float(y) >= 0.5 else 0.0 for y in cal_labels]
    if len(s_base) < 4 or len(s_base) != len(y_base):
        raise ValueError("fast_exact_venn_abers_calibrate requires >= 4 equal-length scores/labels.")
    pw = max(0.25, float(pseudo_weight))

    distinct_folds: list[int] = []
    if fold_ids is not None and len(fold_ids) == len(s_base):
        seen: set[int] = set()
        for f in fold_ids:
            fi = int(f)
            if fi not in seen:
                seen.add(fi)
                distinct_folds.append(fi)
        distinct_folds.sort()

    use_cvap = len(distinct_folds) >= 2 and all(
        sum(1 for f in fold_ids or [] if int(f) == fk) >= 3 for fk in distinct_folds
    )

    if not use_cvap:
        pairs_all = sorted(zip(s_base, y_base), key=lambda t: t[0])
        s_all_sorted = [t[0] for t in pairs_all]
        y_all_sorted = [t[1] for t in pairs_all]
        fold_sorted: list[tuple[list[float], list[float]]] = []
    else:
        s_all_sorted, y_all_sorted = [], []
        fold_sorted = []
        for fk in distinct_folds:
            pairs_k = sorted(
                ((s_base[i], y_base[i]) for i, f in enumerate(fold_ids or []) if int(f) == fk),
                key=lambda t: t[0],
            )
            fold_sorted.append(([t[0] for t in pairs_k], [t[1] for t in pairs_k]))

    p0_out: list[float] = []
    p1_out: list[float] = []
    p_va_out: list[float] = []
    width_out: list[float] = []

    for q_raw in query_scores:
        q = float(q_raw)
        if not use_cvap:
            p0 = _clip_prob(_pava_eval_presorted_with_single_query(s_all_sorted, y_all_sorted, q, 0.0, pw), 1e-5)
            p1 = _clip_prob(_pava_eval_presorted_with_single_query(s_all_sorted, y_all_sorted, q, 1.0, pw), 1e-5)
        else:
            log_p0_sum = 0.0
            log_1mp1_sum = 0.0
            k_used = len(fold_sorted)
            for sk_s, yk_s in fold_sorted:
                p0_k = _clip_prob(_pava_eval_presorted_with_single_query(sk_s, yk_s, q, 0.0, pw), 1e-5)
                p1_k = _clip_prob(_pava_eval_presorted_with_single_query(sk_s, yk_s, q, 1.0, pw), 1e-5)
                if p1_k < p0_k:
                    p1_k = p0_k
                log_p0_sum += math.log(p0_k)
                log_1mp1_sum += math.log(max(1e-6, 1.0 - p1_k))
            p0 = _clip_prob(math.exp(log_p0_sum / max(1, k_used)), 1e-5)
            p1 = _clip_prob(1.0 - math.exp(log_1mp1_sum / max(1, k_used)), 1e-5)

        if p1 < p0:
            p1 = p0
        denom = max(1e-9, 1.0 - p0 + p1)
        p_va = _clip_prob(p1 / denom, 1e-5)
        p0_out.append(round(p0, 8))
        p1_out.append(round(p1, 8))
        p_va_out.append(round(p_va, 8))
        width_out.append(round(max(0.0, p1 - p0), 8))

    mean_w = sum(width_out) / max(1, len(width_out))
    return {
        "kernel_id": "BK-579",
        "mode": "cross_venn_abers_geometric" if use_cvap else "inductive_venn_abers_exact",
        "n_calibration": len(s_base),
        "n_folds": len(distinct_folds) if use_cvap else 1,
        "p0_lower": p0_out,
        "p1_upper": p1_out,
        "p_calibrated": p_va_out,
        "epistemic_interval_width": width_out,
        "mean_epistemic_width": round(mean_w, 8),
        "monotone_non_decreasing": all(
            p_va_out[i] <= p_va_out[i + 1] + 1e-7
            for i in range(len(p_va_out) - 1)
            if query_scores[i] <= query_scores[i + 1]
        ),
    }


def calibrate_v66_prop_projection(
    cal_raw_probs: Sequence[float],
    cal_over_labels: Sequence[int | float],
    query_raw_probs: Sequence[float],
    cal_fold_weeks: Sequence[int] | None = None,
    l2_beta_identity_anchor: float = 3.0,
    cvap_pool_weight: float = 0.45,
    market_implied_breakeven: float = 0.5238,
    is_questionable: bool = False,
    is_surging_role_takeover: bool = False,
) -> dict[str, Any]:
    """Calibrate raw prop OVER probabilities via Cross-Venn-Abers (`BK-579`) + Monotone Beta (`BK-580`).

    Also enforces the post-`GB@LAR` Stage-5 Anti-Regression Prop Firewall (`SG-01..SG-06`):
      - Blocks `> 12.0%` over-divergence traps (`edge_vs_breakeven <= 0.120`).
      - Requires `p0_lower` / conservative calibrated bound to clear breakeven (`edge >= 0.035`).
      - Vetoes `OVER` plays on `Questionable` injury-decoy risks and `UNDER` plays against
        surging `L3/L4` role-takeover players (`Blake Corum` / `Chris Brooks` rule).
    """
    va_res = fast_exact_venn_abers_calibrate(
        cal_scores=cal_raw_probs,
        cal_labels=cal_over_labels,
        query_scores=query_raw_probs,
        fold_ids=cal_fold_weeks,
        pseudo_weight=1.0,
    )
    beta_res = bk580_fit_predict_monotone_beta_calibration(
        cal_probs=cal_raw_probs,
        cal_labels=cal_over_labels,
        query_probs=query_raw_probs,
        l2_identity_anchor=l2_beta_identity_anchor,
    )
    pooled_over = pool_venn_abers_and_beta_log_linear(
        va_res["p_calibrated"],
        beta_res["p_calibrated"],
        weight_venn_abers=cvap_pool_weight,
    )

    be = _clip_prob(float(market_implied_breakeven), 0.05)
    decisions: list[dict[str, Any]] = []
    for idx, p_ov in enumerate(pooled_over):
        p0_ov = float(va_res["p0_lower"][idx])
        p1_ov = float(va_res["p1_upper"][idx])
        width = float(va_res["epistemic_interval_width"][idx])
        if p_ov >= 0.50:
            lean = "OVER"
            p_side = p_ov
            p_side_lower = p0_ov
        else:
            lean = "UNDER"
            p_side = round(1.0 - p_ov, 8)
            p_side_lower = round(max(1e-5, 1.0 - p1_ov), 8)

        edge = p_side - be
        veto_reasons: list[str] = []
        if edge < 0.035:
            veto_reasons.append("EDGE_BELOW_3P5_PCT_FLOOR")
        if edge > 0.120:
            veto_reasons.append("OVER_12PCT_MODEL_DIVERGENCE_QUARANTINE")
        if width > 0.28:
            veto_reasons.append("EXCESS_VENN_ABERS_EPISTEMIC_WIDTH")
        if p_side_lower < be - 0.025:
            veto_reasons.append("LOWER_MULTIPROBABILITY_BELOW_SAFETY_FLOOR")
        if bool(is_questionable) and lean == "OVER":
            veto_reasons.append("QUESTIONABLE_INJURY_DECOY_OVER_VETO")
        if bool(is_surging_role_takeover) and lean == "UNDER":
            veto_reasons.append("SURGING_L3_ROLE_TAKEOVER_UNDER_VETO")

        eligible = len(veto_reasons) == 0
        conv_int = min(78, max(50, int(round(50.0 + max(0.0, min(0.12, edge)) * 210.0))))
        decisions.append(
            {
                "lean": lean,
                "p_side_calibrated": round(p_side, 8),
                "p_side_lower_bound": round(p_side_lower, 8),
                "epistemic_width": round(width, 8),
                "edge_vs_breakeven": round(edge, 8),
                "calibrated_conviction_str": f"{conv_int}/100",
                "sniper_stage5_eligible": eligible,
                "veto_reasons": veto_reasons,
            }
        )

    return {
        "venn_abers": va_res,
        "monotone_beta": beta_res,
        "p_over_pooled": pooled_over,
        "stage5_decisions": decisions,
    }


def run_v66_props_engine_showcase(seed: int = 20261126) -> dict[str, Any]:
    """Deterministic self-verifying showcase across all Sovereign V66-Props kernels."""
    rng = np.random.default_rng(int(seed))
    n = 80
    xA = rng.normal(0.0, 1.0, size=(n, 3))
    xB = 0.60 * xA[:, :2] + rng.normal(0.0, 1.0, size=(n, 2))
    xC = 0.40 * xA[:, :2] + rng.normal(0.0, 1.0, size=(n, 2))
    xD = rng.normal(0.0, 1.0, size=(n, 2))
    true_eta = 0.90 * xA[:, 0] + 0.35 * (xB[:, 0] - 0.60 * xA[:, 0]) + 0.22 * (xC[:, 0] - 0.40 * xA[:, 0]) - 0.15 * xD[:, 0]
    y = (rng.uniform(0.0, 1.0, size=n) < (1.0 / (1.0 + np.exp(-true_eta)))).astype(int).tolist()

    fwl4 = bk581_props_fit_predict_4block_fwl_ridge(
        xA.tolist(), xB.tolist(), xC.tolist(), xD.tolist(), y,
        xA[:5].tolist(), xB[:5].tolist(), xC[:5].tolist(), xD[:5].tolist(),
    )
    cal = calibrate_v66_prop_projection(
        cal_raw_probs=fwl4["train_probs"],
        cal_over_labels=y,
        query_raw_probs=fwl4["query_probs"],
        cal_fold_weeks=[i % 4 for i in range(n)],
    )
    ix_ab = bk582_props_swap_antisymmetric_interactions(
        wr_separation_z=1.1, cb_coverage_grade_z=-0.4, man_coverage_rate=0.42,
        edge_prwr_z=0.9, ot_pass_block_z=-0.6, opp_ol_starters_out=2, own_dl_starters_out=0,
        own_kicker_skill_z=0.5, opp_kicker_skill_z=-0.2, wind_mph=16.0, is_indoor=False,
        player_rest_days=10.0, opp_rest_days=4.0, base_snap_share=0.72,
    )
    ix_ba = bk582_props_swap_antisymmetric_interactions(
        wr_separation_z=-0.4, cb_coverage_grade_z=1.1, man_coverage_rate=0.42,
        edge_prwr_z=-0.6, ot_pass_block_z=0.9, opp_ol_starters_out=0, own_dl_starters_out=2,
        own_kicker_skill_z=-0.2, opp_kicker_skill_z=0.5, wind_mph=16.0, is_indoor=False,
        player_rest_days=4.0, opp_rest_days=10.0, base_snap_share=0.72,
    )
    snap_mod = bk584_props_snap_timing_volume_modifier(
        base_projected_snaps=46.0, qb_gamma_shape_alpha=5.8, motion_at_snap_rate=0.30,
        is_away_team=True, is_indoor_or_loud_stadium=True, crowd_decibels=104.0, player_rest_days=4.0,
    )
    cnt_mod = bk585_props_dynamic_bivariate_poisson_and_ewma_bt(
        player_count_history=[4, 6, 5, 7, 5, 6],
        opp_allowed_count_history=[5, 6, 7, 6, 5],
        line=4.5,
        snap_volume_multiplier=snap_mod["snap_volume_multiplier"],
    )
    sm = bk583_smooth_kernel_ece_and_distance_to_calibration(fwl4["train_probs"], y)
    waci = bk586_weighted_adaptive_conformal_interval([6.0, 11.5, 18.0, 9.5, 14.0, 21.0], 54.5, 0.20)
    return {
        "policy": SOVEREIGN_V66_PROPS_POLICY,
        "fwl_4block": {
            "effective_df_abcd": fwl4["effective_df_abcd"],
            "bll_deflation_kappa": fwl4["bll_deflation_kappa"],
            "max_cross_block_cov_before_fwl": fwl4["max_cross_block_cov_before_fwl"],
            "max_cross_block_cov_after_fwl": fwl4["max_cross_block_cov_after_fwl"],
        },
        "swap_antisymmetry_residual": abs(ix_ab["prop_regime_composite"] + ix_ba["prop_regime_composite"]),
        "snap_timing_modifier": snap_mod,
        "bivariate_count": cnt_mod,
        "calibrated_sample": cal["stage5_decisions"][:2],
        "smooth_ece": sm["smooth_ece"],
        "waci_prop_interval": waci,
    }
