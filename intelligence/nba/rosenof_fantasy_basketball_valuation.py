"""NBA Fantasy Basketball Uncertainty-Adjusted G-Score, Dynamic H0 & Roto Utility Kernels.

Compiled cleanly under INGEST-AND-LEARN from Zach Rosenof's fantasy basketball papers:
  - arXiv:2307.02188v5 (Rosenof 2024): "Improving Algorithms for Fantasy Basketball"
    Counting & percentage G-scores incorporating week-to-week stochastic variance tau_M^2
    scaled by kappa = 2N / (2N - 1), reducing strictly to static Z-scores as tau_M -> 0.
  - arXiv:2409.09884v1 (Rosenof 2024): "Dynamic quantification of player value for fantasy basketball"
    H0 marginal category Gaussian win-probability density weighting (endogenous category punting).
  - arXiv:2501.00933v1 (Rosenof 2025): "Optimizing for Rotisserie Fantasy Basketball"
    Tractable Gaussian normal-CDF standings expectation rewarding balanced rosters.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Sequence, Union

import numpy as np

_INV_SQRT_2 = 1.0 / math.sqrt(2.0)
_INV_SQRT_2PI = 1.0 / math.sqrt(2.0 * math.pi)


def _norm_cdf_scalar(z: float) -> float:
    return 0.5 * math.erfc(-z * _INV_SQRT_2)


def compute_rosenof_counting_g_scores(
    weekly_matrix_3d: Union[Sequence[Sequence[Sequence[float]]], np.ndarray],
    negative_cat_indices: Sequence[int] = (),
    n_roster_slots: int = 13,
) -> Dict[str, Any]:
    """Compute Rosenof (arXiv:2307.02188v5 Table 5a & 5c) counting-category G-scores and Z-scores.

    weekly_matrix_3d shape: (Q players, W weeks, C counting categories).
    Returns population Z-scores alongside exact kappa-adjusted G-scores using within-player
    week-to-week standard deviation tau_M(q).
    """
    arr = np.asarray(weekly_matrix_3d, dtype=np.float64)
    if arr.ndim != 3:
        raise ValueError("weekly_matrix_3d must be 3D with shape (Q, W, C)")
    n_players, n_weeks, n_cats = arr.shape
    if n_players < 2 or n_weeks < 1 or n_cats < 1:
        raise ValueError("Need Q >= 2 players, W >= 1 weeks, and C >= 1 categories")
    if not np.all(np.isfinite(arr)):
        raise ValueError("weekly_matrix_3d contains non-finite entries")
    n_slots = int(n_roster_slots)
    if n_slots < 1:
        raise ValueError("n_roster_slots must be >= 1")

    kappa = float(2 * n_slots) / float(2 * n_slots - 1)
    neg_set = {int(c) for c in negative_cat_indices}
    for c_idx in neg_set:
        if c_idx < 0 or c_idx >= n_cats:
            raise ValueError(f"negative_cat_indices entry {c_idx} out of range [0, {n_cats - 1}]")

    mu_q_c = np.mean(arr, axis=1)  # (Q, C): each player's mean across weeks
    mu_league_c = np.mean(mu_q_c, axis=0)  # (C,)
    sigma_c = np.sqrt(np.mean((mu_q_c - mu_league_c[np.newaxis, :]) ** 2, axis=0))

    if n_weeks == 1:
        tau_c = np.zeros(n_cats, dtype=np.float64)
    else:
        tau_q_c = np.sqrt(np.mean((arr - mu_q_c[:, np.newaxis, :]) ** 2, axis=1))
        tau_c = np.sqrt(np.mean(tau_q_c ** 2, axis=0))

    diffs = mu_q_c - mu_league_c[np.newaxis, :]
    for c_idx in neg_set:
        diffs[:, c_idx] = -diffs[:, c_idx]

    z_denom = np.where(sigma_c > 1e-12, sigma_c, 1.0)
    g_denom = np.sqrt(np.maximum(1e-12, (sigma_c ** 2) + kappa * (tau_c ** 2)))

    z_scores = np.where(sigma_c[np.newaxis, :] > 1e-12, diffs / z_denom[np.newaxis, :], 0.0)
    g_scores = np.where((sigma_c[np.newaxis, :] > 1e-12) | (tau_c[np.newaxis, :] > 1e-12), diffs / g_denom[np.newaxis, :], 0.0)

    return {
        "q_players": int(n_players),
        "w_weeks": int(n_weeks),
        "c_categories": int(n_cats),
        "kappa": float(kappa),
        "sigma_per_cat": sigma_c.tolist(),
        "tau_per_cat": tau_c.tolist(),
        "z_scores_per_cat": z_scores.tolist(),
        "g_scores_per_cat": g_scores.tolist(),
        "total_z_score": np.sum(z_scores, axis=1).tolist(),
        "total_g_score": np.sum(g_scores, axis=1).tolist(),
    }


def compute_rosenof_percentage_g_scores(
    attempts_2d: Union[Sequence[Sequence[float]], np.ndarray],
    rates_2d: Union[Sequence[Sequence[float]], np.ndarray],
    n_roster_slots: int = 13,
) -> Dict[str, Any]:
    """Compute Rosenof (arXiv:2307.02188v5 Table 5b & 5c) percentage-category G-scores & Z-scores."""
    att = np.asarray(attempts_2d, dtype=np.float64)
    rat = np.asarray(rates_2d, dtype=np.float64)
    if att.ndim != 2 or rat.shape != att.shape:
        raise ValueError("attempts_2d and rates_2d must be 2D matrices of identical shape (Q, W)")
    n_players, n_weeks = att.shape
    if n_players < 2 or n_weeks < 1:
        raise ValueError("Need Q >= 2 players and W >= 1 weeks")
    if not np.all(np.isfinite(att)) or not np.all(np.isfinite(rat)) or np.any(att < 0.0):
        raise ValueError("attempts_2d must be non-negative finite and rates_2d must be finite")
    n_slots = int(n_roster_slots)
    if n_slots < 1:
        raise ValueError("n_roster_slots must be >= 1")

    kappa = float(2 * n_slots) / float(2 * n_slots - 1)
    mu_a_q = np.mean(att, axis=1)
    mu_a = float(np.mean(mu_a_q))
    if mu_a <= 1e-12:
        raise ValueError("Mean attempt volume across league must be strictly positive")

    sum_att_q = np.sum(att, axis=1)
    if np.any(sum_att_q <= 1e-12):
        raise ValueError("Each player must have positive total attempt volume")
    mu_r_q = np.sum(att * rat, axis=1) / sum_att_q
    mu_r = float(np.sum(mu_a_q * mu_r_q) / max(1e-12, float(np.sum(mu_a_q))))

    x_q = (mu_a_q / mu_a) * (mu_r_q - mu_r)
    sigma_r = float(math.sqrt(float(np.mean(x_q ** 2))))

    if n_weeks == 1:
        tau_r = 0.0
    else:
        delta_q_w = (att / mu_a) * (rat - mu_r)
        mean_delta_q = np.mean(delta_q_w, axis=1, keepdims=True)
        tau_q = np.sqrt(np.mean((delta_q_w - mean_delta_q) ** 2, axis=1))
        tau_r = float(math.sqrt(float(np.mean(tau_q ** 2))))

    z_scores = x_q / sigma_r if sigma_r > 1e-12 else np.zeros(n_players, dtype=np.float64)
    g_denom = math.sqrt(max(1e-12, sigma_r * sigma_r + kappa * tau_r * tau_r))
    g_scores = x_q / g_denom if (sigma_r > 1e-12 or tau_r > 1e-12) else np.zeros(n_players, dtype=np.float64)

    return {
        "q_players": int(n_players),
        "w_weeks": int(n_weeks),
        "kappa": float(kappa),
        "league_composite_rate": float(mu_r),
        "sigma_r": sigma_r,
        "tau_r": tau_r,
        "z_scores": z_scores.tolist(),
        "g_scores": g_scores.tolist(),
    }


def compute_rosenof_dynamic_h0_weights(
    team_cat_margins: Union[Sequence[float], np.ndarray],
    cat_diff_stds: Union[Sequence[float], np.ndarray],
) -> Dict[str, Any]:
    """Compute Rosenof (arXiv:2409.09884) H0 dynamic marginal category win-probability weights.

    Categories where a matchup margin Delta_c is near 0 carry high win-probability derivative
    phi(Delta_c / sigma_c) / sigma_c, whereas lopsided / punted categories naturally drop toward 0.
    Weights are normalized so mean weight == 1.0 (sum == |C|).
    """
    margins = np.asarray(team_cat_margins, dtype=np.float64)
    stds = np.asarray(cat_diff_stds, dtype=np.float64)
    if margins.ndim != 1 or stds.shape != margins.shape or len(margins) < 1:
        raise ValueError("team_cat_margins and cat_diff_stds must be non-empty 1D vectors of matching length")
    if not np.all(np.isfinite(margins)) or not np.all(np.isfinite(stds)) or np.any(stds <= 0.0):
        raise ValueError("team_cat_margins must be finite and cat_diff_stds must be > 0")

    z = margins / stds
    raw_slopes = (_INV_SQRT_2PI * np.exp(-0.5 * (z ** 2))) / stds
    total_slope = float(np.sum(raw_slopes))
    if total_slope <= 1e-15:
        norm_weights = np.ones_like(raw_slopes)
    else:
        norm_weights = raw_slopes * (float(len(margins)) / total_slope)

    return {
        "n_categories": int(len(margins)),
        "raw_marginal_win_prob_slopes": raw_slopes.tolist(),
        "normalized_weights": norm_weights.tolist(),
        "dominant_swing_category_idx": int(np.argmax(norm_weights)),
    }


def compute_rosenof_roto_balance_utility(
    team_cat_totals: Union[Sequence[float], np.ndarray],
    opponent_cat_means: Union[Sequence[float], np.ndarray],
    opponent_cat_stds: Union[Sequence[float], np.ndarray],
    n_opponents: int = 11,
) -> Dict[str, Any]:
    """Compute Rosenof (arXiv:2501.00933) tractable expected Rotisserie standings points.

    U_roto(T) = sum_c (1 + n_opponents * Phi((T_c - mu_opp_c) / sigma_opp_c)).
    Concavity in the upper tail penalizes over-concentrated builds and rewards balance.
    """
    totals = np.asarray(team_cat_totals, dtype=np.float64)
    opp_mu = np.asarray(opponent_cat_means, dtype=np.float64)
    opp_sd = np.asarray(opponent_cat_stds, dtype=np.float64)
    if totals.ndim != 1 or opp_mu.shape != totals.shape or opp_sd.shape != totals.shape or len(totals) < 1:
        raise ValueError("Inputs must be matching non-empty 1D vectors")
    if not np.all(np.isfinite(totals)) or not np.all(np.isfinite(opp_mu)) or not np.all(np.isfinite(opp_sd)):
        raise ValueError("Inputs must be finite")
    if np.any(opp_sd <= 0.0) or int(n_opponents) < 1:
        raise ValueError("opponent_cat_stds must be > 0 and n_opponents >= 1")

    z = (totals - opp_mu) / opp_sd
    win_probs = [_norm_cdf_scalar(float(zi)) for zi in z]
    cat_pts = [1.0 + float(n_opponents) * wp for wp in win_probs]
    return {
        "n_categories": int(len(totals)),
        "n_opponents": int(n_opponents),
        "category_win_probs": win_probs,
        "category_expected_roto_points": cat_pts,
        "total_expected_roto_points": float(sum(cat_pts)),
    }


__all__ = [
    "compute_rosenof_counting_g_scores",
    "compute_rosenof_dynamic_h0_weights",
    "compute_rosenof_percentage_g_scores",
    "compute_rosenof_roto_balance_utility",
]
