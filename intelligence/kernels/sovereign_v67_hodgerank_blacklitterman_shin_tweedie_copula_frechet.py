#!/usr/bin/env python3
"""
GSE Sovereign V67 Frontier Kernels (`BK-587..BK-592`).

Clean-room synthesis derived directly from OpenAlex Living-SLR Wave 1 & Wave 2
scientific foundations (zero proprietary or quarantined code):
  - BK-587: Combinatorial HodgeRank Pairwise Intransitivity & Curl Cycles
            (Jiang, Lim, Yao & Ye 2011, Math. Program.)
  - BK-588: Black-Litterman Precision-Weighted Stack Posterior
            (Black & Litterman 1992 - formalizes THE STACK Layer 1 + Layer 2)
  - BK-589: Shin Insider-Trading & Favorite-Longshot Bias Exact De-Vig
            (Shin 1993, Economic Journal; Clarke et al. 2017)
  - BK-590: Tweedie Empirical Bayes Selection-Bias ("Winner's Curse") Shrinkage
            (Efron 2011, JASA)
  - BK-591: Frechet-Hoeffding & Clayton Lower-Tail Copula SGP Bounds / Hold Audit
            (Sklar 1959; Aas et al. 2009)
  - BK-592: Anytime-Valid GROW E-Process Sequential Calibration Drift Guard
            (Grunwald et al. 2024; Ramdas et al. 2023)

Pure 7-bit ASCII. Never writes `brain/mind.jsonl`.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_V67_FEED_OUT = (
    REPO_ROOT / "brain" / "feeds" / "2026-11-26" / "trainer_feed_sovereign_v67_kernels_2026_11_26.jsonl"
)


# ---------------------------------------------------------------------------
# BK-587: Combinatorial HodgeRank Pairwise Intransitivity (Jiang et al. 2011)
# ---------------------------------------------------------------------------


def bk587_hodgerank_pairwise_intransitivity(
    pairwise_edges: Sequence[tuple[int, int, float, float]],
    n_teams: int,
) -> dict[str, Any]:
    """Decompose directed weighted matchup edges `(i, j, y_ij, w_ij)` into transitive gradient + cyclic curl.

    Convention: `y_ij > 0` means team `i` outperformed team `j` (so potential `s_i - s_j approx y_ij`).
    """
    n = int(n_teams)
    if n < 2:
        raise ValueError("n_teams must be >= 2")
    if not pairwise_edges:
        raise ValueError("pairwise_edges must be non-empty")

    m = len(pairwise_edges)
    B = np.zeros((m, n), dtype=np.float64)
    y = np.zeros(m, dtype=np.float64)
    w = np.zeros(m, dtype=np.float64)
    for idx, edge in enumerate(pairwise_edges):
        i, j, y_ij, w_ij = int(edge[0]), int(edge[1]), float(edge[2]), float(edge[3])
        if not (0 <= i < n and 0 <= j < n) or i == j:
            raise ValueError(f"Invalid edge vertices ({i}, {j}) for n_teams={n}")
        if not (math.isfinite(y_ij) and math.isfinite(w_ij) and w_ij > 0.0):
            raise ValueError("Edge values and weights must be finite with positive weight")
        B[idx, i] = 1.0
        B[idx, j] = -1.0
        y[idx] = y_ij
        w[idx] = w_ij

    # Weighted normal equations L s = B^T W y with tiny zero-sum gauge constraint sum(s) = 0
    W_mat = np.diag(w)
    L = B.T @ W_mat @ B + np.full((n, n), 1e-6, dtype=np.float64) + 1e-10 * np.eye(n)
    rhs = B.T @ (w * y)
    scores = np.linalg.solve(L, rhs)
    scores = scores - float(np.mean(scores))

    y_grad = B @ scores
    y_cyc = y - y_grad

    w_norm_sq = float(np.sum(w * (y * y)))
    grad_norm_sq = float(np.sum(w * (y_grad * y_grad)))
    cyc_norm_sq = float(np.sum(w * (y_cyc * y_cyc)))
    ortho_inner = float(np.sum(w * y_grad * y_cyc))

    if w_norm_sq <= 1e-12:
        global_ratio = 1.0
        cyclic_ratio = 0.0
    else:
        global_ratio = float(min(1.0, max(0.0, grad_norm_sq / w_norm_sq)))
        cyclic_ratio = float(min(1.0, max(0.0, cyc_norm_sq / w_norm_sq)))

    # Compute mean absolute 3-cycle curl on present triangles (weight-average repeated edges)
    pair_wy: dict[tuple[int, int], float] = {}
    pair_w: dict[tuple[int, int], float] = {}
    for edge in pairwise_edges:
        i, j, y_ij, w_ij = int(edge[0]), int(edge[1]), float(edge[2]), float(edge[3])
        if i < j:
            key = (i, j)
            val = y_ij
        else:
            key = (j, i)
            val = -y_ij
        pair_wy[key] = pair_wy.get(key, 0.0) + val * w_ij
        pair_w[key] = pair_w.get(key, 0.0) + w_ij

    edge_map: dict[tuple[int, int], float] = {}
    for (u, v), total_w in pair_w.items():
        avg_y = pair_wy[(u, v)] / total_w
        edge_map[(u, v)] = avg_y
        edge_map[(v, u)] = -avg_y
    triangle_curls: list[dict[str, Any]] = []
    for a in range(n):
        for b in range(a + 1, n):
            if (a, b) not in edge_map:
                continue
            for c in range(b + 1, n):
                if (b, c) in edge_map and (c, a) in edge_map:
                    curl = edge_map[(a, b)] + edge_map[(b, c)] + edge_map[(c, a)]
                    triangle_curls.append({"triangle": [a, b, c], "curl": round(float(curl), 8)})

    return {
        "kernel_id": "BK-587",
        "n_teams": n,
        "n_edges": m,
        "scores": [round(float(v), 8) for v in scores],
        "global_consistency_ratio": round(global_ratio, 8),
        "cyclic_intransitivity_ratio": round(cyclic_ratio, 8),
        "weighted_orthogonality_inner": round(ortho_inner, 10),
        "triangle_count": len(triangle_curls),
        "max_abs_triangle_curl": round(
            max((abs(t["curl"]) for t in triangle_curls), default=0.0), 8
        ),
        "triangles": triangle_curls[:12],
    }


# ---------------------------------------------------------------------------
# BK-588: Black-Litterman Precision-Weighted Stack Posterior (1992)
# ---------------------------------------------------------------------------


def bk588_black_litterman_stack_posterior(
    prior_mu: Sequence[float],
    prior_cov: Sequence[Sequence[float]],
    pick_matrix_P: Sequence[Sequence[float]],
    view_vector_Q: Sequence[float],
    view_variances_omega: Sequence[float],
    tau: float = 0.05,
) -> dict[str, Any]:
    """Combine Layer-1 market equilibrium prior with Layer-2 reasoning views via precision weighting."""
    pi = np.asarray(prior_mu, dtype=np.float64)
    sigma = np.asarray(prior_cov, dtype=np.float64)
    P = np.asarray(pick_matrix_P, dtype=np.float64)
    Q = np.asarray(view_vector_Q, dtype=np.float64)
    omega = np.asarray(view_variances_omega, dtype=np.float64)

    n = pi.shape[0]
    if sigma.shape != (n, n) or n == 0:
        raise ValueError("prior_cov must have shape (n, n)")
    if P.ndim != 2 or P.shape[1] != n:
        raise ValueError("pick_matrix_P must have shape (k, n)")
    k = P.shape[0]
    if Q.shape != (k,) or omega.shape != (k,):
        raise ValueError("view_vector_Q and view_variances_omega must have length k")
    if not (math.isfinite(tau) and tau > 0.0):
        raise ValueError("tau must be strictly positive and finite")
    if np.any(~np.isfinite(omega)) or np.any(omega <= 0.0):
        raise ValueError("view_variances_omega must be strictly positive and finite")

    prior_prec = np.linalg.inv(float(tau) * sigma + 1e-9 * np.eye(n))
    omega_inv = np.diag(1.0 / omega)
    post_prec = prior_prec + P.T @ omega_inv @ P + 1e-10 * np.eye(n)
    post_cov = np.linalg.inv(post_prec)
    post_mu = post_cov @ (prior_prec @ pi + P.T @ (omega_inv @ Q))

    shift = post_mu - pi
    return {
        "kernel_id": "BK-588",
        "tau": float(tau),
        "prior_mu": [round(float(v), 8) for v in pi],
        "posterior_mu": [round(float(v), 8) for v in post_mu],
        "view_shift": [round(float(v), 8) for v in shift],
        "posterior_cov": [[round(float(c), 8) for c in row] for row in post_cov],
        "l2_shift_norm": round(float(np.linalg.norm(shift)), 8),
    }


# ---------------------------------------------------------------------------
# BK-589: Shin Insider-Trading & Favorite-Longshot De-Vig (Shin 1993)
# ---------------------------------------------------------------------------


def bk589_shin_insider_devig(
    decimal_odds: Sequence[float],
    tol: float = 1e-10,
    max_iter: int = 120,
) -> dict[str, Any]:
    """Recover exact Shin (1993) insider fraction `z` and favorite-longshot-corrected fair probabilities."""
    if len(decimal_odds) < 2:
        raise ValueError("decimal_odds must have >= 2 outcomes")
    odds_arr = [float(o) for o in decimal_odds]
    if any((not math.isfinite(o)) or o <= 1.0 for o in odds_arr):
        raise ValueError("Every decimal odd must be finite and strictly > 1.0")

    q = [1.0 / o for o in odds_arr]
    sum_q = float(sum(q))
    mult_probs = [qi / sum_q for qi in q]
    overround = sum_q - 1.0

    if overround <= 1e-12:
        return {
            "kernel_id": "BK-589",
            "shin_z": 0.0,
            "overround": round(overround, 8),
            "fair_probs": [round(p, 8) for p in mult_probs],
            "multiplicative_probs": [round(p, 8) for p in mult_probs],
            "favorite_longshot_shift": [0.0 for _ in mult_probs],
        }

    def _shin_probs(z_val: float) -> list[float]:
        denom = 2.0 * (1.0 - z_val)
        return [
            (math.sqrt(z_val * z_val + 4.0 * (1.0 - z_val) * (qi * qi / sum_q)) - z_val) / denom
            for qi in q
        ]

    # As z increases from 0 -> 1, sum(_shin_probs(z)) decreases strictly from sum_q > 1 toward max_p <= 1
    lo, hi = 0.0, 1.0 - 1e-9
    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        if sum(_shin_probs(mid)) > 1.0:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break

    z_hat = 0.5 * (lo + hi)
    raw_p = _shin_probs(z_hat)
    s_raw = float(sum(raw_p))
    fair_p = [p / s_raw for p in raw_p]
    shifts = [fp - mp for fp, mp in zip(fair_p, mult_probs)]

    return {
        "kernel_id": "BK-589",
        "shin_z": round(float(z_hat), 8),
        "overround": round(float(overround), 8),
        "fair_probs": [round(float(p), 8) for p in fair_p],
        "multiplicative_probs": [round(float(p), 8) for p in mult_probs],
        "favorite_longshot_shift": [round(float(s), 8) for s in shifts],
    }


# ---------------------------------------------------------------------------
# BK-590: Tweedie Empirical Bayes Selection-Bias Debiaser (Efron 2011)
# ---------------------------------------------------------------------------


def bk590_tweedie_empirical_bayes_selection_debias(
    raw_edges: Sequence[float],
    sigma_noise: float,
    bandwidth: float | None = None,
) -> dict[str, Any]:
    """Debias winner's-curse extreme edge selection via Tweedie's formula `E[mu|z] = z + sigma^2 d/dz log f(z)`."""
    if len(raw_edges) < 4:
        raise ValueError("raw_edges must have >= 4 candidates for marginal density estimation")
    z = np.asarray(raw_edges, dtype=np.float64)
    if np.any(~np.isfinite(z)):
        raise ValueError("raw_edges must be finite")
    sig = float(sigma_noise)
    if not (math.isfinite(sig) and sig >= 0.0):
        raise ValueError("sigma_noise must be finite and >= 0")

    if sig == 0.0:
        return {
            "kernel_id": "BK-590",
            "bandwidth": 0.0,
            "debiased_edges": [round(float(v), 8) for v in z],
            "shrinkage_deltas": [0.0 for _ in z],
            "top_decile_mean_shrinkage": 0.0,
        }

    std_z = float(np.std(z, ddof=1))
    n = z.shape[0]
    if bandwidth is not None and bandwidth > 0.0:
        h = float(bandwidth)
    else:
        silverman = 1.06 * max(std_z, sig, 1e-4) * (n ** (-0.2))
        h = max(silverman, 0.5 * sig, 1e-4)

    # Vectorized Gaussian KDE f(z_i) and derivative f'(z_i)
    diff = (z[:, None] - z[None, :]) / h
    kernels = np.exp(-0.5 * diff * diff)
    f_hat = np.maximum(1e-12, np.mean(kernels, axis=1))
    f_prime = np.mean(-(diff / h) * kernels, axis=1)
    score = f_prime / f_hat

    mean_z = float(np.mean(z))
    raw_shift = (sig * sig) * score
    debiased = z + raw_shift
    # Safety bound: Tweedie posterior stays between candidate raw value and bulk mean (monotonic shrinkage check)
    clamped = np.where(
        z >= mean_z,
        np.clip(debiased, mean_z, z),
        np.clip(debiased, z, mean_z),
    )
    deltas = clamped - z
    top_k = max(1, n // 10)
    top_idx = np.argsort(z)[-top_k:]
    top_shrink = float(np.mean(z[top_idx] - clamped[top_idx]))

    return {
        "kernel_id": "BK-590",
        "bandwidth": round(float(h), 8),
        "mean_raw_edge": round(mean_z, 8),
        "debiased_edges": [round(float(v), 8) for v in clamped],
        "shrinkage_deltas": [round(float(v), 8) for v in deltas],
        "top_decile_mean_shrinkage": round(top_shrink, 8),
    }


# ---------------------------------------------------------------------------
# BK-591: Frechet-Hoeffding & Clayton Lower-Tail Copula SGP Bounds
# ---------------------------------------------------------------------------


def _fast_erf_vec(x: np.ndarray) -> np.ndarray:
    """Vectorized pure-NumPy erf approximation (Abramowitz & Stegun 7.1.26, max err < 1.5e-7)."""
    x_arr = np.asarray(x, dtype=np.float64)
    sign = np.where(x_arr >= 0.0, 1.0, -1.0)
    ax = np.abs(x_arr)
    t = 1.0 / (1.0 + 0.3275911 * ax)
    poly = (
        ((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t
        + 0.254829592
    ) * t
    y = 1.0 - poly * np.exp(-ax * ax)
    return sign * y


def _project_nearest_psd_correlation(
    R: np.ndarray,
    eig_floor: float = 1e-6,
) -> tuple[np.ndarray, bool]:
    """Project an empirical symmetric matrix onto the PSD correlation elliptope."""
    k = R.shape[0]
    S = 0.5 * (R + R.T)
    evals, evecs = np.linalg.eigh(S)
    projected = bool(float(np.min(evals)) < 1e-8)
    diag_err = float(np.max(np.abs(np.diag(S) - 1.0)))
    if not projected and diag_err <= 1e-8:
        return S + 1e-8 * np.eye(k, dtype=np.float64), False

    clipped = np.maximum(evals, eig_floor)
    M = (evecs * clipped) @ evecs.T
    inv_sqrt = 1.0 / np.sqrt(np.maximum(np.diag(M), 1e-12))
    M = (M * inv_sqrt[:, None]) * inv_sqrt[None, :]
    M = 0.5 * (M + M.T)
    np.fill_diagonal(M, 1.0)

    min_after = float(np.min(np.linalg.eigvalsh(M)))
    if min_after < eig_floor:
        alpha = (eig_floor - min_after) + 1e-6
        M = (M + alpha * np.eye(k, dtype=np.float64)) / (1.0 + alpha)
        M = 0.5 * (M + M.T)
        np.fill_diagonal(M, 1.0)
    return M, True


def bk591_frechet_hoeffding_clayton_sgp_bounds(
    leg_probs: Sequence[float],
    corr_matrix: Sequence[Sequence[float]] | None = None,
    lower_tail_dep: float = 0.0,
    book_parlay_decimal_odds: float | None = None,
    n_mc: int = 8000,
    seed: int = 20261126,
) -> dict[str, Any]:
    """Compute Frechet-Hoeffding exact bounds + Gaussian/Clayton tail copula joint SGP probability."""
    if len(leg_probs) < 2:
        raise ValueError("leg_probs requires >= 2 legs")
    p = np.asarray(leg_probs, dtype=np.float64)
    if np.any(~np.isfinite(p)) or np.any((p <= 0.0) | (p >= 1.0)):
        raise ValueError("All leg_probs must lie strictly in (0, 1)")

    k = p.shape[0]
    fh_lower = float(max(0.0, float(np.sum(p)) - float(k - 1)))
    fh_upper = float(np.min(p))
    indep_prob = float(np.prod(p))

    if corr_matrix is None:
        R = np.eye(k, dtype=np.float64)
        psd_projected = False
    else:
        R_raw = np.asarray(corr_matrix, dtype=np.float64)
        if R_raw.shape != (k, k):
            raise ValueError("corr_matrix must have shape (k, k)")
        R, psd_projected = _project_nearest_psd_correlation(R_raw)

    # Pure zero-correlation zero-tail fast exact path
    off_diag_max = float(np.max(np.abs(R - np.eye(k))))
    lam = max(0.0, min(0.95, float(lower_tail_dep)))
    if off_diag_max < 1e-7 and lam < 1e-7:
        joint_prob = indep_prob
    else:
        L = np.linalg.cholesky(R)
        rng = np.random.default_rng(int(seed))
        half_n = max(500, int(n_mc) // 2)
        z_half = rng.standard_normal((half_n, k))
        z = np.vstack([z_half, -z_half])  # antithetic variance reduction
        g = z @ L.T
        # Map normal marginals via vectorized pure-NumPy erf approximation
        u_gauss = 0.5 * (1.0 + _fast_erf_vec(g / math.sqrt(2.0)))
        gauss_joint = float(np.mean(np.all(u_gauss <= p[None, :], axis=1)))

        if lam > 1e-7:
            # Clayton copula parameter theta from lower tail dependence lambda_L = 2^(-1/theta)
            theta = max(1e-3, -math.log(2.0) / math.log(max(1e-6, lam)))
            # Marshall-Olkin Gamma mixing exact bivariate/multivariate Clayton sampling
            gam = rng.gamma(shape=1.0 / theta, scale=1.0, size=(z.shape[0], 1))
            exp_e = rng.exponential(scale=1.0, size=z.shape)
            u_clayton = (1.0 + exp_e / gam) ** (-1.0 / theta)
            clayton_joint = float(np.mean(np.all(u_clayton <= p[None, :], axis=1)))
            w_clay = min(0.65, lam)
            raw_joint = (1.0 - w_clay) * gauss_joint + w_clay * clayton_joint
        else:
            raw_joint = gauss_joint

        joint_prob = float(min(fh_upper, max(fh_lower, raw_joint)))

    ev_vs_book: float | None = None
    implied_book_prob: float | None = None
    if book_parlay_decimal_odds is not None:
        b_dec = float(book_parlay_decimal_odds)
        if b_dec <= 1.0:
            raise ValueError("book_parlay_decimal_odds must be > 1.0")
        implied_book_prob = 1.0 / b_dec
        ev_vs_book = joint_prob * b_dec - 1.0

    return {
        "kernel_id": "BK-591",
        "n_legs": k,
        "frechet_hoeffding_lower": round(fh_lower, 8),
        "frechet_hoeffding_upper": round(fh_upper, 8),
        "independence_prob": round(indep_prob, 8),
        "joint_sgp_prob": round(joint_prob, 8),
        "psd_projection_applied": psd_projected,
        "correlation_lift_ratio": round(joint_prob / max(1e-9, indep_prob), 6),
        "implied_book_prob": round(implied_book_prob, 8) if implied_book_prob is not None else None,
        "sgp_ev_vs_book": round(ev_vs_book, 8) if ev_vs_book is not None else None,
    }


# ---------------------------------------------------------------------------
# BK-592: Anytime-Valid GROW E-Process Drift Guard (Grunwald et al. 2024)
# ---------------------------------------------------------------------------


def bk592_anytime_valid_grow_eprocess_drift_guard(
    predicted_probs: Sequence[float],
    realized_outcomes: Sequence[int | float],
    alpha: float = 0.05,
    max_bet_lambda: float = 0.45,
) -> dict[str, Any]:
    """Sequential betting e-process testing calibration null `E[y_t | F_{t-1}] = p_t` at arbitrary stopping times."""
    if len(predicted_probs) != len(realized_outcomes) or len(predicted_probs) == 0:
        raise ValueError("predicted_probs and realized_outcomes must be non-empty and equal length")
    if not (0.0 < float(alpha) < 1.0):
        raise ValueError("alpha must lie in (0, 1)")

    threshold = 1.0 / float(alpha)
    e_val = 1.0
    max_e = 1.0
    ewma_residual = 0.0
    trajectory: list[float] = []

    for idx, (raw_p, raw_y) in enumerate(zip(predicted_probs, realized_outcomes)):
        p_t = float(raw_p)
        y_t = float(raw_y)
        if not (0.0 <= p_t <= 1.0 and 0.0 <= y_t <= 1.0):
            raise ValueError("predicted_probs and realized_outcomes must lie in [0, 1]")

        # Strictly predictable lagged bet fraction lambda_t based ONLY on prior residuals (F_{t-1})
        if idx == 0:
            lam_t = 0.0
        else:
            raw_lam = max(-float(max_bet_lambda), min(float(max_bet_lambda), 2.5 * ewma_residual))
            # Ensure wealth multiplier 1 + lam_t * (y_t - p_t) stays strictly non-negative for ALL y in [0, 1]
            if raw_lam > 0.0 and p_t > 1e-6:
                lam_t = min(raw_lam, 0.95 / p_t)
            elif raw_lam < 0.0 and (1.0 - p_t) > 1e-6:
                lam_t = max(raw_lam, -0.95 / (1.0 - p_t))
            else:
                lam_t = 0.0

        mult = max(1e-6, 1.0 + lam_t * (y_t - p_t))
        e_val *= mult
        max_e = max(max_e, e_val)
        trajectory.append(round(float(e_val), 6))
        ewma_residual = 0.85 * ewma_residual + 0.15 * (y_t - p_t)

    return {
        "kernel_id": "BK-592",
        "n_steps": len(predicted_probs),
        "alpha": float(alpha),
        "threshold": round(threshold, 6),
        "final_e_value": round(float(e_val), 6),
        "max_e_value": round(float(max_e), 6),
        "drift_alarm_triggered": bool(max_e >= threshold),
        "trajectory_tail": trajectory[-10:],
    }


def run_v67_frontier_kernel_showcase(
    *,
    seed: int = 20261126,
    write_trainer_feed: bool = False,
    feed_out: Path = DEFAULT_V67_FEED_OUT,
) -> dict[str, Any]:
    """Verify all 6 Sovereign V67 kernels (`BK-587..BK-592`) and optionally emit trainer feed."""
    bk587 = bk587_hodgerank_pairwise_intransitivity(
        [(0, 1, 7.0, 1.0), (1, 2, 5.0, 1.0), (2, 0, 4.0, 1.0)],
        n_teams=3,
    )
    bk588 = bk588_black_litterman_stack_posterior(
        prior_mu=[0.50, 0.55],
        prior_cov=[[0.04, 0.01], [0.01, 0.04]],
        pick_matrix_P=[[1.0, -1.0]],
        view_vector_Q=[0.08],
        view_variances_omega=[0.01],
    )
    bk589 = bk589_shin_insider_devig([1.45, 2.85])
    bk590 = bk590_tweedie_empirical_bayes_selection_debias(
        [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.15],
        sigma_noise=0.03,
    )
    bk591 = bk591_frechet_hoeffding_clayton_sgp_bounds(
        [0.62, 0.58],
        corr_matrix=[[1.0, 0.45], [0.45, 1.0]],
        lower_tail_dep=0.20,
        book_parlay_decimal_odds=2.60,
        seed=seed,
    )
    rng = np.random.default_rng(seed)
    cal_p = rng.uniform(0.35, 0.65, size=60)
    cal_y = rng.binomial(1, cal_p)
    bk592 = bk592_anytime_valid_grow_eprocess_drift_guard(cal_p.tolist(), cal_y.tolist())

    summary = {
        "schema": "gse_sovereign_v67_frontier_kernels_v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bk587_hodgerank": bk587,
        "bk588_black_litterman": bk588,
        "bk589_shin_devig": bk589,
        "bk590_tweedie_eb": bk590,
        "bk591_sgp_copula": bk591,
        "bk592_grow_eprocess": bk592,
    }
    if write_trainer_feed:
        feed_out.parent.mkdir(parents=True, exist_ok=True)
        row = {
            "schema": "gse.trainer_feed_v67_kernels.v1",
            "ingested_at_utc": summary["generated_at_utc"],
            "kernels": ["BK-587", "BK-588", "BK-589", "BK-590", "BK-591", "BK-592"],
            "summary": summary,
        }
        row["content_sha256"] = hashlib.sha256(
            json.dumps(row, sort_keys=True, ensure_ascii=True).encode("ascii")
        ).hexdigest()
        feed_out.write_text(json.dumps(row, sort_keys=True, ensure_ascii=True) + "\n", encoding="ascii")
    return summary
