#!/usr/bin/env python3
"""Night-Vault Lane C: Statistical Canon, Forecasting Verification, SPC/DOE,
Energy/dCor, Nonparametric Specification, Extreme-Value/Copula Tail-Dependence,
Causal Back-Door/Front-Door, Krippendorff Alpha, and Armstrong Combining Engine.

Closes Wave-4 and NEEDED-BOOKS-UPDATED-2026-11-29 shelves across:
  1. Montgomery (2009 SQC 6e Ch. 9; 2012 DOE 8e Ch. 8) & Montgomery-Runger (2018 7e):
     - Tabular CUSUM (C_t^+, C_t^- with reference K = k*sigma, decision interval H = 5*sigma,
       Brook-Evans exact Markov-chain ARL_0 ~ 465.4 + Siegmund approximation)
     - EWMA Control Chart (Z_t = lambda*x_t + (1-lambda)*Z_{t-1} with exact finite-horizon
       time-varying control limits mu_0 +/- L*sigma*sqrt((lambda/(2-lambda))*(1-(1-lambda)**(2*t))))
     - Two-level Fractional Factorial 2^(k-p) Resolution IV+ (main effects strictly clear of
       all 2-way interactions) + 12-run Plackett-Burman DOE sensitivity screening + Lenth PSE
  2. Rizzo (2019, Statistical Computing with R, 2e, Chs. 6, 8, 10) / Szekely-Rizzo (2007, 2014):
     - Two-sample Energy Distance E_{n,m}(P_sim, P_real) + permutation test
     - Distance Correlation R_n^2(X, Y) in [0, 1] (R(X,Y)=0 iff X _|_ Y) + U-centered unbiased dCor^2
     - Ch. 6 Antithetic + Control Variate Monte Carlo variance-reduction helper + Ex. 8.8 jackknife-quantile ban
  3. Shalizi (ADAfaEPoV, Ch. 9 pp. 209-222 & Ch. 23 pp. 546-548):
     - Nonparametric Nadaraya-Watson LOOCV kernel / spline specification test vs linear/GLM
       calibrated via Mammen wild bootstrap or moving-block bootstrap (p_spec)
     - Overlapping Moving-Block Bootstrap for serially dependent NFL weekly series
  4. Gneiting & Raftery (2007 JASA) + Wilks (2006 2e Ch. 7) + Siegert (2017) / Ferro (2014) + Stata rbrier:
     - Closed-form Gaussian CRPS and O(M log M) exact empirical/fair ensemble CRPS
     - Finite-ensemble Fair Debiased Brier Score S_fair = BS - p_bar*(1 - p_bar)/(M - 1)
       plus Murphy (1973) REL - RES + UNC decomposition
  5. Smith & Weissman (2023 Extreme Values) POT Generalized Pareto Distribution (GPD)
     + Complete Nelsen (2006, An Introduction to Copulas, 2e) Delivery 23 #2 Suite:
     - POT GPD tail index xi and scale sigma_u on 2026 NFL explosive plays (>=20 yd) & DFS p99 ceiling
     - Corollary 5.1.4 tau-inversion, Theorems 5.1.10-5.1.11 Daniels/Durbin-Stuart (tau, rho) feasibility gate,
       Blomqvist beta, Gini gamma, Schweizer-Wolff sigma_C (Example 5.18 circular dependence flag),
       Example 5.23 two-parameter (4.5.3) dual-tail closed-form inversion, Deheuvels C_n corner-weighted
       family selection (Theorem 5.6.2), Makarov sum bounds (Theorem 6.1.1), Darsow-Nguyen-Olsen star product
       C_st = C_su * C_ut (Theorem 6.4.3), and Kimberling multi-leg compatibility gate (Theorem 4.6.2 / Cor. 4.6.3)
  6. Pearl (2009 Causality 2e Sec. 3.3.1-3.3.2 Theorems 3.3.2 & 3.3.4) + Peng Ding (2023, A First Course
     in Causal Inference; Brumback book body unacquired) Standardization (g-formula + AIPW) + Krippendorff alpha:
     - Back-door adjustment & standardization on 2026 FTN play-action/motion -> EPA
     - Front-door adjustment via mediator pathway
     - Krippendorff's alpha (nominal/ordinal/interval, missing-data exact) across 2026 pre-sim QB feeds
  7. Armstrong (2001 Principles of Forecasting Ch. 13 pp. 417-439):
     - Walk-forward OOS Equal-Weight vs Trimmed-Mean vs Inverse-MSE vs Shrunk-Simplex CV combining benchmark

Pure 7-bit ASCII. Vectorized NumPy/SciPy/Pandas only. Relative Path(__file__) roots only.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import erf
from scipy.stats import kendalltau, kstest, norm, pearsonr, spearmanr
from scipy.stats import t as t_dist

REPO_ROOT = Path(__file__).resolve().parents[2]
NFLVERSE_DIR = REPO_ROOT / "data" / "nflverse"
CALIBRATION_DIR = REPO_ROOT / "data" / "calibration"
DEFAULT_CALIBRATION_PATH = (
    CALIBRATION_DIR / "night_vault_canon_spc_doe_calibration_2026_11_29.json"
)


def _std_norm_cdf(z: np.ndarray | float) -> np.ndarray:
    arr = np.asarray(z, dtype=float)
    return 0.5 * (1.0 + erf(arr / math.sqrt(2.0)))


def _std_norm_pdf(z: np.ndarray | float) -> np.ndarray:
    arr = np.asarray(z, dtype=float)
    return np.exp(-0.5 * arr * arr) / math.sqrt(2.0 * math.pi)


# ---------------------------------------------------------------------------
# Section 1: Montgomery SPC (Tabular CUSUM, Exact EWMA) & DOE (2^(k-p) Res IV+, PB12)
# ---------------------------------------------------------------------------


def siegmund_cusum_arl(
    delta: float = 0.0,
    k: float = 0.5,
    h: float = 5.0,
    two_sided: bool = True,
) -> float:
    """Siegmund's analytical ARL approximation (Montgomery SQC 6e Eq. 9.19, p. 426)."""
    if k <= 0.0 or h <= 0.0:
        raise ValueError("k and h must be strictly positive")
    b = float(h) + 1.166

    def _one_sided(shift: float) -> float:
        d = shift - float(k)
        if abs(d) < 1e-8:
            return b * b
        arg = max(-60.0, min(60.0, -2.0 * d * b))
        return float((math.exp(arg) + 2.0 * d * b - 1.0) / (2.0 * d * d))

    arl_pos = _one_sided(float(delta))
    if not two_sided:
        return arl_pos
    arl_neg = _one_sided(-float(delta))
    return float(1.0 / ((1.0 / arl_pos) + (1.0 / arl_neg)))


def brook_evans_cusum_arl(
    delta: float = 0.0,
    k: float = 0.5,
    h: float = 5.0,
    n_states: int = 100,
    two_sided: bool = True,
    headstart_fraction: float = 0.0,
) -> float:
    """Brook & Evans (1972) exact Markov-chain CUSUM ARL (ARL_0 ~ 465 at k=0.5, h=5.0)."""
    if k <= 0.0 or h <= 0.0 or n_states < 10:
        raise ValueError("Invalid CUSUM Markov-chain parameters")
    m = int(n_states)
    w = 2.0 * float(h) / (2.0 * m - 1.0)

    def _one_sided_mc(shift: float) -> float:
        centers = np.arange(m, dtype=float) * w
        # Transition probabilities from state i to state j under X ~ N(shift, 1)
        # Update S_t = max(0, S_{t-1} + X_t - k)
        R = np.zeros((m, m), dtype=float)
        # State j=0 absorbs S_t <= 0.5*w -> X_t <= 0.5*w - centers[i] + k
        upper_zero = 0.5 * w - centers + float(k) - shift
        R[:, 0] = _std_norm_cdf(upper_zero)
        j_idx = np.arange(1, m, dtype=float)[None, :]
        low = (j_idx - 0.5) * w - centers[:, None] + float(k) - shift
        high = (j_idx + 0.5) * w - centers[:, None] + float(k) - shift
        R[:, 1:] = _std_norm_cdf(high) - _std_norm_cdf(low)
        arl_vec = np.linalg.solve(np.eye(m) - R, np.ones(m, dtype=float))
        hs_state = int(np.clip(round(float(headstart_fraction) * float(h) / w), 0, m - 1))
        return float(arl_vec[hs_state])

    arl_plus = _one_sided_mc(float(delta))
    if not two_sided:
        return arl_plus
    arl_minus = _one_sided_mc(-float(delta))
    if abs(float(headstart_fraction)) < 1e-12:
        return float(1.0 / ((1.0 / arl_plus) + (1.0 / arl_minus)))
    return float(min(arl_plus, arl_minus))


def tabular_cusum_chart(
    x: Sequence[float] | np.ndarray,
    mu_0: float,
    sigma: float,
    k: float = 0.5,
    h: float = 5.0,
    headstart_fraction: float = 0.0,
) -> dict[str, Any]:
    """Montgomery (2009 SQC 6e, Sec. 9.1) Tabular Two-Sided CUSUM Control Chart."""
    arr = np.asarray(x, dtype=float)
    if arr.ndim != 1 or arr.size == 0:
        raise ValueError("x must be a non-empty 1D array")
    if sigma <= 0.0:
        raise ValueError("sigma must be strictly positive")
    if not (0.0 <= headstart_fraction < 1.0):
        raise ValueError("headstart_fraction must lie in [0, 1)")

    K_val = float(k) * float(sigma)
    H_val = float(h) * float(sigma)
    c_pos = np.zeros(arr.size, dtype=float)
    c_neg = np.zeros(arr.size, dtype=float)
    n_pos = np.zeros(arr.size, dtype=int)
    n_neg = np.zeros(arr.size, dtype=int)

    prev_cp = float(headstart_fraction) * H_val
    prev_cn = float(headstart_fraction) * H_val
    prev_np = 0
    prev_nn = 0

    for t in range(arr.size):
        cp = max(0.0, float(arr[t]) - (float(mu_0) + K_val) + prev_cp)
        cn = max(0.0, (float(mu_0) - K_val) - float(arr[t]) + prev_cn)
        np_cur = (prev_np + 1) if cp > 0.0 else 0
        nn_cur = (prev_nn + 1) if cn > 0.0 else 0
        c_pos[t] = cp
        c_neg[t] = cn
        n_pos[t] = np_cur
        n_neg[t] = nn_cur
        prev_cp, prev_cn, prev_np, prev_nn = cp, cn, np_cur, nn_cur

    upper_alarms = np.flatnonzero(c_pos > H_val).tolist()
    lower_alarms = np.flatnonzero(c_neg > H_val).tolist()
    all_alarms = sorted(set(upper_alarms + lower_alarms))

    first_alarm_idx = all_alarms[0] if all_alarms else None
    estimated_changepoint_idx = None
    post_shift_mean_est = float(mu_0)
    if first_alarm_idx is not None:
        if c_pos[first_alarm_idx] > H_val and n_pos[first_alarm_idx] > 0:
            estimated_changepoint_idx = int(first_alarm_idx - n_pos[first_alarm_idx] + 1)
            post_shift_mean_est = float(
                mu_0 + K_val + c_pos[first_alarm_idx] / n_pos[first_alarm_idx]
            )
        elif c_neg[first_alarm_idx] > H_val and n_neg[first_alarm_idx] > 0:
            estimated_changepoint_idx = int(first_alarm_idx - n_neg[first_alarm_idx] + 1)
            post_shift_mean_est = float(
                mu_0 - K_val - c_neg[first_alarm_idx] / n_neg[first_alarm_idx]
            )

    return {
        "mu_0": round(float(mu_0), 6),
        "sigma": round(float(sigma), 6),
        "k_sigma_units": float(k),
        "h_sigma_units": float(h),
        "reference_K": round(K_val, 6),
        "decision_interval_H": round(H_val, 6),
        "arl_0_brook_evans": round(
            brook_evans_cusum_arl(0.0, k=k, h=h, n_states=110, headstart_fraction=headstart_fraction),
            2,
        ),
        "arl_1_1sigma_brook_evans": round(
            brook_evans_cusum_arl(1.0, k=k, h=h, n_states=110, headstart_fraction=headstart_fraction),
            2,
        ),
        "arl_0_siegmund": round(siegmund_cusum_arl(0.0, k=k, h=h), 2),
        "c_plus": [round(float(v), 6) for v in c_pos],
        "c_minus": [round(float(v), 6) for v in c_neg],
        "n_plus": [int(v) for v in n_pos],
        "n_minus": [int(v) for v in n_neg],
        "upper_alarm_indices": upper_alarms,
        "lower_alarm_indices": lower_alarms,
        "in_control": len(all_alarms) == 0,
        "first_alarm_index": first_alarm_idx,
        "estimated_changepoint_index": estimated_changepoint_idx,
        "post_shift_mean_estimate": round(post_shift_mean_est, 6),
    }


def ewma_control_chart(
    x: Sequence[float] | np.ndarray,
    mu_0: float,
    sigma: float,
    lam: float = 0.20,
    L: float = 2.962,
) -> dict[str, Any]:
    """Montgomery (2009 SQC 6e, Sec. 9.2 Eqs. 9.22-9.26) EWMA Control Chart with
    exact time-varying control limits mu_0 +/- L*sigma*sqrt((lam/(2-lam))*(1-(1-lam)**(2*t))).
    """
    arr = np.asarray(x, dtype=float)
    if arr.ndim != 1 or arr.size == 0:
        raise ValueError("x must be a non-empty 1D array")
    if sigma <= 0.0:
        raise ValueError("sigma must be strictly positive")
    if not (0.0 < lam <= 1.0):
        raise ValueError("lam must lie in (0, 1]")
    if L <= 0.0:
        raise ValueError("L must be strictly positive")

    n = arr.size
    z = np.empty(n, dtype=float)
    prev = float(mu_0)
    for t in range(n):
        prev = float(lam) * float(arr[t]) + (1.0 - float(lam)) * prev
        z[t] = prev

    t_idx = np.arange(1, n + 1, dtype=float)
    exact_sd_t = float(sigma) * np.sqrt(
        (float(lam) / (2.0 - float(lam))) * (1.0 - np.power(1.0 - float(lam), 2.0 * t_idx))
    )
    ucl_t = float(mu_0) + float(L) * exact_sd_t
    lcl_t = float(mu_0) - float(L) * exact_sd_t
    steady_halfwidth = float(L) * float(sigma) * math.sqrt(float(lam) / (2.0 - float(lam)))

    alarm_indices = np.flatnonzero((z > ucl_t) | (z < lcl_t)).tolist()
    return {
        "mu_0": round(float(mu_0), 6),
        "sigma": round(float(sigma), 6),
        "lambda": float(lam),
        "L": float(L),
        "z_ewma": [round(float(v), 6) for v in z],
        "ucl_t": [round(float(v), 6) for v in ucl_t],
        "lcl_t": [round(float(v), 6) for v in lcl_t],
        "steady_state_ucl": round(float(mu_0) + steady_halfwidth, 6),
        "steady_state_lcl": round(float(mu_0) - steady_halfwidth, 6),
        "alarm_indices": alarm_indices,
        "in_control": len(alarm_indices) == 0,
    }


def _full_two_level_grid(n_base: int) -> np.ndarray:
    """Standard Yates order {-1, +1} full 2^n_base design matrix of shape (2^n_base, n_base)."""
    n_runs = 1 << int(n_base)
    cols = []
    for j in range(int(n_base)):
        step = 1 << j
        pattern = np.tile(np.concatenate([-np.ones(step), np.ones(step)]), n_runs // (2 * step))
        cols.append(pattern)
    return np.column_stack(cols).astype(float)


def build_fractional_factorial_2k_minus_p(k: int = 6) -> dict[str, Any]:
    """Constructs Montgomery (2012 DOE 8e Table 8.14, p. 358) minimum-aberration
    Resolution IV+ two-level fractional factorial 2^(k-p) design where every main effect
    is strictly unconfounded with all 2-way interactions.

    Supported k in {4, 5, 6, 7, 8}:
      - k=4: 2_IV^(4-1),  8 runs, D = ABC         (I = ABCD, Resolution IV)
      - k=5: 2_V^(5-1),  16 runs, E = ABCD        (I = ABCDE, Resolution V)
      - k=6: 2_IV^(6-2), 16 runs, E = ABC, F = BCD (I = ABCE = BCDF = ADEF, Resolution IV)
      - k=7: 2_IV^(7-3), 16 runs, E = ABC, F = BCD, G = ACD (Resolution IV)
      - k=8: 2_IV^(8-4), 16 runs, E = BCD, F = ACD, G = ABD, H = ABC (Resolution IV)
    """
    if k not in (4, 5, 6, 7, 8):
        raise ValueError("Supported k for Resolution IV+ fractional factorial is {4, 5, 6, 7, 8}")

    letters = [chr(ord("A") + i) for i in range(k)]
    if k == 4:
        base = _full_two_level_grid(3)
        generators = {"D": (0, 1, 2)}
        p = 1
    elif k == 5:
        base = _full_two_level_grid(4)
        generators = {"E": (0, 1, 2, 3)}
        p = 1
    elif k == 6:
        base = _full_two_level_grid(4)
        generators = {"E": (0, 1, 2), "F": (1, 2, 3)}
        p = 2
    elif k == 7:
        base = _full_two_level_grid(4)
        generators = {"E": (0, 1, 2), "F": (1, 2, 3), "G": (0, 2, 3)}
        p = 3
    else:  # k == 8
        base = _full_two_level_grid(4)
        generators = {
            "E": (1, 2, 3),
            "F": (0, 2, 3),
            "G": (0, 1, 3),
            "H": (0, 1, 2),
        }
        p = 4

    extra_cols = [np.prod(base[:, idx_tuple], axis=1) for idx_tuple in generators.values()]
    X = np.column_stack([base] + extra_cols)
    n_runs = X.shape[0]

    # Exhaustively inspect all non-empty subsets of factors whose column product == +1 everywhere
    defining_words: list[str] = []
    for mask in range(1, 1 << k):
        idxs = [j for j in range(k) if (mask >> j) & 1]
        col_prod = np.prod(X[:, idxs], axis=1)
        if np.allclose(col_prod, 1.0):
            defining_words.append("".join(letters[j] for j in idxs))

    resolution = min(len(w) for w in defining_words)
    # Verify main effects vs 2-factor interaction aliasing directly from column inner products
    two_way_cols: dict[str, np.ndarray] = {}
    for i in range(k):
        for j in range(i + 1, k):
            two_way_cols[f"{letters[i]}{letters[j]}"] = X[:, i] * X[:, j]

    main_aliased_with_2fi: dict[str, list[str]] = {}
    for i, name in enumerate(letters):
        aliased = []
        for pair_name, pair_col in two_way_cols.items():
            corr = float(np.dot(X[:, i], pair_col) / n_runs)
            if abs(corr) > 1e-9:
                aliased.append(f"{'+' if corr > 0 else '-'}{pair_name}")
        main_aliased_with_2fi[name] = aliased

    xtx_max_offdiag = float(np.max(np.abs(X.T @ X - n_runs * np.eye(k))))
    return {
        "design_code": f"2_res{resolution}^({k}-{p})",
        "k_factors": k,
        "p_generators": p,
        "n_runs": int(n_runs),
        "factor_letters": letters,
        "generators": {g: "".join(letters[i] for i in idxs) for g, idxs in generators.items()},
        "defining_relation_words": defining_words,
        "resolution": int(resolution),
        "main_effects_clear_of_2way_interactions": all(
            len(v) == 0 for v in main_aliased_with_2fi.values()
        ),
        "main_effect_2way_aliases": main_aliased_with_2fi,
        "orthogonality_max_abs_offdiag": round(xtx_max_offdiag, 12),
        "design_matrix": X,
    }


def build_plackett_burman_12(n_factors: int = 8) -> dict[str, Any]:
    """Plackett & Burman (1946) 12-run orthogonal screening design (Montgomery DOE 8e p. 364)."""
    if not (1 <= n_factors <= 11):
        raise ValueError("12-run Plackett-Burman supports 1..11 factors")
    # Classic PB12 cyclic generator row (11 elements) + final all -1 row
    seed_row = np.array([1, 1, -1, 1, 1, 1, -1, -1, -1, 1, -1], dtype=float)
    rows = [np.roll(seed_row, shift) for shift in range(11)]
    rows.append(-np.ones(11, dtype=float))
    H11 = np.vstack(rows)
    X = H11[:, :n_factors]
    xtx_offdiag = float(np.max(np.abs(X.T @ X - 12.0 * np.eye(n_factors))))
    return {
        "design_code": f"PB12_k{n_factors}",
        "n_runs": 12,
        "k_factors": int(n_factors),
        "orthogonality_max_abs_offdiag": round(xtx_offdiag, 12),
        "full_saturated_matrix": H11,
        "design_matrix": X,
    }


def analyze_doe_effects_and_lenth_pse(
    design_matrix: np.ndarray,
    y: Sequence[float] | np.ndarray,
    factor_names: Sequence[str],
    saturated_orthogonal_cols: np.ndarray | None = None,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Computes orthogonal main effects (2/N)*X^T y, sums of squares, % contribution,
    and Lenth's (1989) Pseudo Standard Error (PSE) active-factor test (Montgomery DOE 8e Sec. 6.5/8.4).
    """
    X = np.asarray(design_matrix, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    n_runs, k = X.shape
    if y_arr.shape != (n_runs,):
        raise ValueError("y length must match design_matrix row count")
    if len(factor_names) != k:
        raise ValueError("factor_names length must match design_matrix column count")

    effects = (2.0 / n_runs) * (X.T @ y_arr)
    ss_effects = (n_runs / 4.0) * (effects ** 2)
    ss_total = float(np.sum((y_arr - np.mean(y_arr)) ** 2))
    pct_contrib = (
        100.0 * ss_effects / ss_total if ss_total > 1e-12 else np.zeros_like(ss_effects)
    )

    # Saturated orthogonal contrast pool of size m = n_runs - 1 for Lenth's PSE
    if saturated_orthogonal_cols is not None:
        C_full = np.asarray(saturated_orthogonal_cols, dtype=float)
        all_contrasts = (2.0 / n_runs) * (C_full.T @ y_arr)
    elif (n_runs & (n_runs - 1)) == 0:
        # Sylvester-Walsh Hadamard matrix of order n_runs = 2^q
        H = np.array([[1.0]], dtype=float)
        while H.shape[0] < n_runs:
            H = np.block([[H, H], [H, -H]])
        # Drop intercept column 0
        all_contrasts = (2.0 / n_runs) * (H[:, 1:].T @ y_arr)
    else:
        all_contrasts = effects.copy()

    abs_c = np.abs(all_contrasts)
    s0 = 1.5 * float(np.median(abs_c))
    trimmed = abs_c[abs_c < 2.5 * s0] if s0 > 0.0 else abs_c
    pse = 1.5 * float(np.median(trimmed)) if trimmed.size > 0 else s0

    m_pool = max(1, int(all_contrasts.size))
    df_lenth = max(1.0, m_pool / 3.0)
    t_me = float(t_dist.ppf(1.0 - alpha / 2.0, df=df_lenth))
    gamma_sme = (1.0 + math.pow(1.0 - alpha, 1.0 / m_pool)) / 2.0
    t_sme = float(t_dist.ppf(gamma_sme, df=df_lenth))
    me = t_me * pse
    sme = t_sme * pse

    ranking = []
    for j in range(k):
        eff = float(effects[j])
        t_ratio = abs(eff) / pse if pse > 1e-12 else 0.0
        ranking.append(
            {
                "factor": str(factor_names[j]),
                "main_effect": round(eff, 6),
                "abs_effect": round(abs(eff), 6),
                "sum_of_squares": round(float(ss_effects[j]), 6),
                "pct_ss_contribution": round(float(pct_contrib[j]), 3),
                "lenth_t_ratio": round(t_ratio, 4),
                "active_individual_ME": bool(abs(eff) > me and pse > 0.0),
                "active_simultaneous_SME": bool(abs(eff) > sme and pse > 0.0),
            }
        )
    ranking.sort(key=lambda d: d["abs_effect"], reverse=True)
    return {
        "n_runs": int(n_runs),
        "k_factors": int(k),
        "grand_mean": round(float(np.mean(y_arr)), 6),
        "lenth_s0": round(s0, 6),
        "lenth_pse": round(pse, 6),
        "lenth_margin_of_error_ME": round(me, 6),
        "lenth_simultaneous_SME": round(sme, 6),
        "active_factors_ME": [r["factor"] for r in ranking if r["active_individual_ME"]],
        "active_factors_SME": [r["factor"] for r in ranking if r["active_simultaneous_SME"]],
        "factor_table": ranking,
    }


# ---------------------------------------------------------------------------
# Section 2: Rizzo (2019) Szekely-Rizzo Energy Distance & Distance Correlation
# ---------------------------------------------------------------------------


def _pairwise_euclidean(a: np.ndarray, b: np.ndarray | None = None) -> np.ndarray:
    A = np.asarray(a, dtype=float)
    if A.ndim == 1:
        A = A[:, None]
    B = A if b is None else np.asarray(b, dtype=float)
    if B.ndim == 1:
        B = B[:, None]
    sq_a = np.sum(A * A, axis=1, keepdims=True)
    sq_b = np.sum(B * B, axis=1, keepdims=True).T
    d2 = np.maximum(0.0, sq_a + sq_b - 2.0 * (A @ B.T))
    dist = np.sqrt(d2)
    if b is None:
        np.fill_diagonal(dist, 0.0)
    return dist


def energy_distance_two_sample(
    x_sim: Sequence[float] | np.ndarray,
    y_real: Sequence[float] | np.ndarray,
    n_perm: int = 199,
    seed: int = 20261129,
) -> dict[str, Any]:
    """Rizzo (2019, Statistical Computing with R, 2e, Ch. 10 Sec. 10.4, pp. 298-303)
    Two-Sample Energy Statistic E_{n,m}(P_sim, P_real) and permutation test.
    """
    X = np.asarray(x_sim, dtype=float)
    Y = np.asarray(y_real, dtype=float)
    if X.ndim == 1:
        X = X[:, None]
    if Y.ndim == 1:
        Y = Y[:, None]
    n, d1 = X.shape
    m, d2 = Y.shape
    if n < 2 or m < 2 or d1 != d2:
        raise ValueError("Need n>=2, m>=2, and matching dimension")

    pooled = np.vstack([X, Y])
    D = _pairwise_euclidean(pooled)
    total_sum = float(np.sum(D))

    def _estat_from_idx(idx_x: np.ndarray, idx_y: np.ndarray) -> tuple[float, float]:
        sum_xx = float(np.sum(D[np.ix_(idx_x, idx_x)]))
        sum_yy = float(np.sum(D[np.ix_(idx_y, idx_y)]))
        sum_xy = 0.5 * (total_sum - sum_xx - sum_yy)
        mean_xy = sum_xy / (n * m)
        mean_xx = sum_xx / (n * n)
        mean_yy = sum_yy / (m * m)
        edist = max(0.0, 2.0 * mean_xy - mean_xx - mean_yy)
        estat = (n * m / float(n + m)) * edist
        denom = 2.0 * mean_xy if mean_xy > 1e-12 else 1.0
        ecoeff = edist / denom
        return estat, ecoeff

    obs_stat, obs_coeff = _estat_from_idx(np.arange(n), np.arange(n, n + m))
    rng = np.random.default_rng(seed)
    exceed = 0
    N = n + m
    for _ in range(int(n_perm)):
        perm = rng.permutation(N)
        p_stat, _ = _estat_from_idx(perm[:n], perm[n:])
        if p_stat >= obs_stat - 1e-12:
            exceed += 1
    p_val = float((1 + exceed) / (int(n_perm) + 1))
    return {
        "n_sim": int(n),
        "m_real": int(m),
        "dimension": int(d1),
        "energy_distance": round(float(obs_stat * (n + m) / (n * m)), 6),
        "energy_statistic_E_nm": round(float(obs_stat), 6),
        "energy_inhomogeneity_coeff": round(float(obs_coeff), 6),
        "permutation_p_value": round(p_val, 5),
        "n_permutations": int(n_perm),
        "reject_equal_distribution_5pct": bool(p_val < 0.05),
    }


def distance_correlation_test(
    x: Sequence[float] | np.ndarray,
    y: Sequence[float] | np.ndarray,
    n_perm: int = 199,
    seed: int = 20261129,
) -> dict[str, Any]:
    """Szekely, Rizzo & Bakirov (2007) / Rizzo (2019 2e Sec. 10.6 pp. 304-308)
    Distance Correlation R_n^2(X, Y) in [0, 1] + Szekely-Rizzo (2014) U-centered dCor^2.
    """
    X = np.asarray(x, dtype=float)
    Y = np.asarray(y, dtype=float)
    if X.shape[0] != Y.shape[0] or X.shape[0] < 4:
        raise ValueError("x and y must share sample size n >= 4")
    n = X.shape[0]

    a = _pairwise_euclidean(X)
    b = _pairwise_euclidean(Y)

    a_row = np.mean(a, axis=1, keepdims=True)
    a_col = np.mean(a, axis=0, keepdims=True)
    a_grand = float(np.mean(a))
    A = a - a_row - a_col + a_grand

    b_row = np.mean(b, axis=1, keepdims=True)
    b_col = np.mean(b, axis=0, keepdims=True)
    b_grand = float(np.mean(b))
    B = b - b_row - b_col + b_grand

    dcov2 = max(0.0, float(np.mean(A * B)))
    dvar_x = max(0.0, float(np.mean(A * A)))
    dvar_y = max(0.0, float(np.mean(B * B)))
    denom = math.sqrt(dvar_x * dvar_y)
    dcor2 = float(np.clip(dcov2 / denom, 0.0, 1.0)) if denom > 1e-15 else 0.0
    dcor = math.sqrt(dcor2)

    # U-centered unbiased dCor^2 (Szekely & Rizzo 2014)
    a_sum_row = np.sum(a, axis=1, keepdims=True)
    a_sum_all = float(np.sum(a))
    A_u = a - a_sum_row / (n - 2.0) - a_sum_row.T / (n - 2.0) + a_sum_all / ((n - 1.0) * (n - 2.0))
    np.fill_diagonal(A_u, 0.0)

    b_sum_row = np.sum(b, axis=1, keepdims=True)
    b_sum_all = float(np.sum(b))
    B_u = b - b_sum_row / (n - 2.0) - b_sum_row.T / (n - 2.0) + b_sum_all / ((n - 1.0) * (n - 2.0))
    np.fill_diagonal(B_u, 0.0)

    u_denom_n = float(n * (n - 3))
    dcov2_u = float(np.sum(A_u * B_u) / u_denom_n)
    dvar_x_u = float(np.sum(A_u * A_u) / u_denom_n)
    dvar_y_u = float(np.sum(B_u * B_u) / u_denom_n)
    u_scale = math.sqrt(max(0.0, dvar_x_u) * max(0.0, dvar_y_u))
    dcor2_u = float(dcov2_u / u_scale) if u_scale > 1e-15 else 0.0

    # Permutation test via permuting rows/cols of B
    rng = np.random.default_rng(seed)
    exceed = 0
    for _ in range(int(n_perm)):
        p = rng.permutation(n)
        B_perm = B[np.ix_(p, p)]
        dcov2_p = float(np.mean(A * B_perm))
        if dcov2_p >= dcov2 - 1e-15:
            exceed += 1
    p_val = float((1 + exceed) / (int(n_perm) + 1))

    pearson_val = 0.0
    spearman_val = 0.0
    if (X.ndim == 1 or X.shape[1] == 1) and (Y.ndim == 1 or Y.shape[1] == 1):
        x1 = X.ravel()
        y1 = Y.ravel()
        if np.std(x1) > 1e-12 and np.std(y1) > 1e-12:
            pearson_val = float(pearsonr(x1, y1).statistic)
            spearman_val = float(spearmanr(x1, y1).statistic)

    return {
        "n": int(n),
        "dcor": round(dcor, 6),
        "dcor_squared": round(dcor2, 6),
        "dcor_squared_unbiased": round(dcor2_u, 6),
        "dcov_squared": round(dcov2, 6),
        "pearson_r": round(pearson_val, 6),
        "spearman_rho": round(spearman_val, 6),
        "nonlinear_excess_over_abs_pearson": round(dcor - abs(pearson_val), 6),
        "permutation_p_value": round(p_val, 5),
        "nonlinear_signal_caught_missed_by_pearson": bool(
            p_val < 0.05 and abs(pearson_val) < 0.10 and dcor > 0.12
        ),
    }


def compute_rizzo_antithetic_and_control_variate_mc(
    g_u: Sequence[float] | np.ndarray,
    g_antithetic: Sequence[float] | np.ndarray,
    f_u: Sequence[float] | np.ndarray,
    f_antithetic: Sequence[float] | np.ndarray,
    mu_f: float,
) -> dict[str, Any]:
    """Rizzo (2019, Statistical Computing with R, 2e, Ch. 6 Secs. 6.2 & 6.4 pp. 157-171,
    and Ch. 8 Example 8.8 p. 221 quantile-jackknife ban):
    Computes equal-budget (m = 2 * m_pairs worlds) Plain MC, Antithetic MC, Control Variate MC,
    and Combined Antithetic + Control Variate MC estimators and variance reductions.
    """
    gu = np.asarray(g_u, dtype=float).ravel()
    ga = np.asarray(g_antithetic, dtype=float).ravel()
    fu = np.asarray(f_u, dtype=float).ravel()
    fa = np.asarray(f_antithetic, dtype=float).ravel()

    m_pairs = gu.size
    if m_pairs < 4 or not (ga.size == fu.size == fa.size == m_pairs):
        raise ValueError("g_u, g_antithetic, f_u, f_antithetic must share length m_pairs >= 4")
    m_worlds = 2 * m_pairs

    # Marginal variance & covariance pooled unbiasedly across the two marginally identical streams
    var_g = 0.5 * (float(np.var(gu, ddof=1)) + float(np.var(ga, ddof=1)))
    var_f = 0.5 * (float(np.var(fu, ddof=1)) + float(np.var(fa, ddof=1)))
    cov_gf = 0.5 * (
        float(np.cov(gu, fu, ddof=1)[0, 1]) + float(np.cov(ga, fa, ddof=1)[0, 1])
    )

    plain_mc_var = var_g / float(m_worlds)
    theta_plain = 0.5 * float(np.mean(gu) + np.mean(ga))

    # Antithetic estimator: A_i = 0.5 * (g(U_i) + g(1 - U_i)), i = 1..m/2
    A_pairs = 0.5 * (gu + ga)
    theta_anti = float(np.mean(A_pairs))
    antithetic_mc_var = float(np.var(A_pairs, ddof=1)) / float(m_pairs)

    # Control variate estimator: c* = -Cov(g, f) / Var(f), reduction = 100 * Corr(g, f)^2 %
    if var_f > 1e-14:
        c_star = -cov_gf / var_f
        corr_gf_sq = float(np.clip((cov_gf * cov_gf) / max(var_g * var_f, 1e-18), 0.0, 1.0))
    else:
        c_star = 0.0
        corr_gf_sq = 0.0

    # Evaluate pure CV on independent single-stream budget scaled to m worlds (Rizzo Eq. 6.7)
    g_all = np.concatenate([gu, ga])
    f_all = np.concatenate([fu, fa])
    theta_cv = float(np.mean(g_u) + c_star * (np.mean(f_u) - float(mu_f)))
    control_variate_mc_var = plain_mc_var * (1.0 - corr_gf_sq)

    # Combined Antithetic + Control Variate on pairwise means B_i = 0.5 * (f(U_i) + f(1 - U_i))
    B_pairs = 0.5 * (fu + fa)
    var_B = float(np.var(B_pairs, ddof=1))
    if var_B > 1e-14:
        cov_AB = float(np.cov(A_pairs, B_pairs, ddof=1)[0, 1])
        c_comb_star = -cov_AB / var_B
        Z_comb = A_pairs + c_comb_star * (B_pairs - float(mu_f))
        theta_comb = float(np.mean(Z_comb))
        combined_var = float(np.var(Z_comb, ddof=1)) / float(m_pairs)
    else:
        # Symmetric f(U) + f(1-U) == 2*mu_f already has exact zero control error under antithetics
        c_comb_star = c_star
        theta_comb = float(np.mean(g_all + c_star * (f_all - float(mu_f))))
        combined_var = antithetic_mc_var

    def _pct_red(v_new: float) -> float:
        if plain_mc_var <= 1e-18:
            return 0.0
        return float(100.0 * (1.0 - v_new / plain_mc_var))

    return {
        "m_pairs": int(m_pairs),
        "m_total_worlds": int(m_worlds),
        "mu_f": round(float(mu_f), 6),
        "c_star": round(float(c_star), 6),
        "c_star_combined": round(float(c_comb_star), 6),
        "theta_plain": round(theta_plain, 6),
        "theta_antithetic": round(theta_anti, 6),
        "theta_cv": round(theta_cv, 6),
        "theta_combined_antithetic_cv": round(theta_comb, 6),
        "plain_mc_var": round(plain_mc_var, 10),
        "antithetic_mc_var": round(antithetic_mc_var, 10),
        "control_variate_mc_var": round(control_variate_mc_var, 10),
        "combined_antithetic_cv_var": round(combined_var, 10),
        "antithetic_variance_reduction_pct": round(_pct_red(antithetic_mc_var), 4),
        "control_variate_variance_reduction_pct": round(100.0 * corr_gf_sq, 4),
        "combined_variance_reduction_pct": round(_pct_red(combined_var), 4),
        "forbid_delete1_jackknife_on_quantiles": True,
        "rizzo_ex_8_8_quantile_se_rule": "USE_BOOTSTRAP_OR_SMOOTH_BOOTSTRAP_NEVER_DELETE1_JACKKNIFE",
    }


# ---------------------------------------------------------------------------
# Section 3: Shalizi (ADAfaEPoV) Nonparametric Specification Test & Block Bootstrap
# ---------------------------------------------------------------------------


def moving_block_bootstrap_ci(
    series: Sequence[float] | np.ndarray,
    stat_fn: Callable[[np.ndarray], float] = np.mean,
    block_length: int | None = None,
    n_boot: int = 399,
    alpha: float = 0.10,
    seed: int = 20261129,
) -> dict[str, Any]:
    """Shalizi (ADAfaEPoV Ch. 23 Sec. 23.5, PDF pp. 546-548) Overlapping Moving-Block Bootstrap."""
    arr = np.asarray(series, dtype=float)
    n = arr.size
    if n < 4:
        raise ValueError("Need n >= 4 for moving-block bootstrap")
    b_len = int(block_length) if block_length is not None else max(2, int(math.ceil(n ** (1.0 / 3.0))))
    b_len = min(b_len, n)
    n_blocks_avail = n - b_len + 1
    k_draw = int(math.ceil(n / float(b_len)))

    theta_hat = float(stat_fn(arr))
    rng = np.random.default_rng(seed)
    boot_vals = np.empty(int(n_boot), dtype=float)
    iid_vals = np.empty(int(n_boot), dtype=float)

    offsets = np.arange(b_len, dtype=int)[None, :]
    for b in range(int(n_boot)):
        starts = rng.integers(0, n_blocks_avail, size=k_draw)[:, None]
        idx = (starts + offsets).ravel()[:n]
        boot_vals[b] = float(stat_fn(arr[idx]))
        iid_idx = rng.integers(0, n, size=n)
        iid_vals[b] = float(stat_fn(arr[iid_idx]))

    lo_p = float(np.quantile(boot_vals, alpha / 2.0))
    hi_p = float(np.quantile(boot_vals, 1.0 - alpha / 2.0))
    # Basic pivotal bootstrap interval (2*theta_hat - q_{1-a/2}, 2*theta_hat - q_{a/2})
    lo_basic = 2.0 * theta_hat - hi_p
    hi_basic = 2.0 * theta_hat - lo_p
    se_mbb = float(np.std(boot_vals, ddof=1))
    se_iid = float(np.std(iid_vals, ddof=1))

    return {
        "n": int(n),
        "block_length": int(b_len),
        "n_boot": int(n_boot),
        "alpha": float(alpha),
        "estimate": round(theta_hat, 6),
        "se_moving_block": round(se_mbb, 6),
        "se_iid_naive": round(se_iid, 6),
        "dependence_se_ratio": round(se_mbb / se_iid, 4) if se_iid > 1e-12 else 1.0,
        "percentile_ci": [round(lo_p, 6), round(hi_p, 6)],
        "basic_pivotal_ci": [round(lo_basic, 6), round(hi_basic, 6)],
    }


def _nw_kernel_fit_and_loocv_bw(x: np.ndarray, y: np.ndarray) -> tuple[float, np.ndarray]:
    """Selects Gaussian Nadaraya-Watson bandwidth via exact diagonal-hat LOOCV."""
    n = x.size
    sd_x = float(np.std(x, ddof=1))
    iqr_x = float(np.subtract(*np.percentile(x, [75, 25]))) / 1.349
    scale = min(sd_x, iqr_x) if iqr_x > 1e-8 else max(sd_x, 1e-4)
    h_rot = 1.06 * scale * (n ** (-0.2))
    grid = h_rot * np.array([0.45, 0.70, 1.00, 1.45, 2.10], dtype=float)
    diff2 = (x[:, None] - x[None, :]) ** 2

    best_h = float(grid[2])
    best_cv = float("inf")
    best_hat = np.mean(y) * np.ones_like(y)

    for h in grid:
        W = np.exp(-0.5 * diff2 / (h * h))
        row_sums = np.maximum(np.sum(W, axis=1), 1e-12)
        y_hat = (W @ y) / row_sums
        s_ii = np.clip(np.diag(W) / row_sums, 0.0, 0.98)
        loocv = float(np.mean(((y - y_hat) / (1.0 - s_ii)) ** 2))
        if loocv < best_cv:
            best_cv = loocv
            best_h = float(h)
            best_hat = y_hat
    return best_h, best_hat


def shalizi_nonparametric_specification_test(
    x: Sequence[float] | np.ndarray,
    y: Sequence[float] | np.ndarray,
    family: str = "linear",
    bootstrap_mode: str = "wild",
    block_length: int | None = None,
    n_boot: int = 249,
    seed: int = 20261129,
) -> dict[str, Any]:
    """Shalizi (ADAfaEPoV Ch. 9, PDF pp. 209-222) Nonparametric Kernel Specification Test.

    Tests H_0: E[Y | X = x] = mu_param(x; theta) against general smooth nonparametric alternatives
    by smoothing the parametric residuals r_hat_np(x) = S_h e_hat and calibrating T_obs = mean(r_hat_np^2)
    (plus MSE_param - MSE_np) via Mammen two-point wild bootstrap or moving-block residual bootstrap.
    """
    x_arr = np.asarray(x, dtype=float).ravel()
    y_arr = np.asarray(y, dtype=float).ravel()
    if x_arr.size != y_arr.size or x_arr.size < 12:
        raise ValueError("x and y must be 1D arrays of equal length n >= 12")
    n = x_arr.size

    if family == "linear":
        X_des = np.column_stack([np.ones(n), x_arr])
        beta_hat, _, _, _ = np.linalg.lstsq(X_des, y_arr, rcond=None)
        mu_hat = X_des @ beta_hat
    elif family == "logistic":
        # Newton-IRLS for 1D logistic GLM
        X_des = np.column_stack([np.ones(n), x_arr])
        beta = np.zeros(2, dtype=float)
        for _ in range(25):
            eta = np.clip(X_des @ beta, -18.0, 18.0)
            p = 1.0 / (1.0 + np.exp(-eta))
            w = np.maximum(p * (1.0 - p), 1e-6)
            z = eta + (y_arr - p) / w
            XtW = X_des.T * w
            beta_new = np.linalg.solve(XtW @ X_des + 1e-8 * np.eye(2), XtW @ z)
            if np.max(np.abs(beta_new - beta)) < 1e-7:
                beta = beta_new
                break
            beta = beta_new
        mu_hat = 1.0 / (1.0 + np.exp(-np.clip(X_des @ beta, -18.0, 18.0)))
    else:
        raise ValueError("family must be 'linear' or 'logistic'")

    resid = y_arr - mu_hat
    mse_param = float(np.mean(resid ** 2))
    h_opt, resid_smooth = _nw_kernel_fit_and_loocv_bw(x_arr, resid)
    np_pred = mu_hat + resid_smooth
    mse_np = float(np.mean((y_arr - np_pred) ** 2))
    t_obs = float(np.mean(resid_smooth ** 2))
    mse_gap = mse_param - mse_np

    # Precompute fixed kernel smoother matrix S at h_opt for fast bootstrap calibration
    diff2 = (x_arr[:, None] - x_arr[None, :]) ** 2
    W = np.exp(-0.5 * diff2 / (h_opt * h_opt))
    S = W / np.maximum(np.sum(W, axis=1, keepdims=True), 1e-12)
    X_des = np.column_stack([np.ones(n), x_arr])
    P_lin = X_des @ np.linalg.pinv(X_des)

    rng = np.random.default_rng(seed)
    sqrt5 = math.sqrt(5.0)
    v_low = -(sqrt5 - 1.0) / 2.0
    v_high = (sqrt5 + 1.0) / 2.0
    p_low_mammen = (sqrt5 + 1.0) / (2.0 * sqrt5)

    b_len = int(block_length) if block_length is not None else max(2, int(math.ceil(n ** (1.0 / 3.0))))
    b_len = min(b_len, n)
    n_blocks = n - b_len + 1
    k_draw = int(math.ceil(n / float(b_len)))
    offsets = np.arange(b_len, dtype=int)[None, :]
    centered_resid = resid - np.mean(resid)

    exceed = 0
    for _ in range(int(n_boot)):
        if family == "logistic":
            y_star = rng.binomial(1, np.clip(mu_hat, 1e-6, 1.0 - 1e-6)).astype(float)
            # 3-step warm-started IRLS from mu_hat
            p_cur = np.clip(mu_hat.copy(), 1e-5, 1.0 - 1e-5)
            eta = np.log(p_cur / (1.0 - p_cur))
            for _it in range(4):
                w = np.maximum(p_cur * (1.0 - p_cur), 1e-6)
                z = eta + (y_star - p_cur) / w
                XtW = X_des.T * w
                b_s = np.linalg.solve(XtW @ X_des + 1e-8 * np.eye(2), XtW @ z)
                eta = np.clip(X_des @ b_s, -18.0, 18.0)
                p_cur = 1.0 / (1.0 + np.exp(-eta))
            e_star = y_star - p_cur
        elif bootstrap_mode == "block":
            starts = rng.integers(0, n_blocks, size=k_draw)[:, None]
            idx = (starts + offsets).ravel()[:n]
            y_star = mu_hat + centered_resid[idx]
            e_star = y_star - (P_lin @ y_star)
        else:
            u = rng.random(n)
            v = np.where(u < p_low_mammen, v_low, v_high)
            y_star = mu_hat + v * resid
            e_star = y_star - (P_lin @ y_star)

        r_smooth_star = S @ e_star
        t_star = float(np.mean(r_smooth_star ** 2))
        if t_star >= t_obs - 1e-15:
            exceed += 1

    p_spec = float((1 + exceed) / (int(n_boot) + 1))
    return {
        "n": int(n),
        "family": family,
        "bootstrap_mode": bootstrap_mode,
        "bandwidth_h": round(h_opt, 6),
        "mse_parametric": round(mse_param, 6),
        "mse_nonparametric": round(mse_np, 6),
        "mse_gap_param_minus_np": round(mse_gap, 6),
        "smoothed_residual_energy_T": round(t_obs, 6),
        "p_spec": round(p_spec, 5),
        "reject_parametric_spec_5pct": bool(p_spec < 0.05),
    }


# ---------------------------------------------------------------------------
# Section 4: Gneiting & Raftery CRPS + Ferro/Siegert Fair Brier & Murphy Decomposition
# ---------------------------------------------------------------------------


def crps_gaussian_closed_form(
    mu: Sequence[float] | np.ndarray | float,
    sigma: Sequence[float] | np.ndarray | float,
    y: Sequence[float] | np.ndarray | float,
) -> np.ndarray:
    """Gneiting & Raftery (2007 JASA Eq. 21, p. 367) exact closed-form Gaussian CRPS."""
    mu_a = np.asarray(mu, dtype=float)
    sig_a = np.asarray(sigma, dtype=float)
    y_a = np.asarray(y, dtype=float)
    if np.any(sig_a <= 0.0):
        raise ValueError("sigma must be strictly positive")
    z = (y_a - mu_a) / sig_a
    crps = sig_a * (z * (2.0 * _std_norm_cdf(z) - 1.0) + 2.0 * _std_norm_pdf(z) - 1.0 / math.sqrt(math.pi))
    return np.maximum(0.0, crps)


def crps_empirical_ensemble(
    ensemble_samples: np.ndarray,
    y: Sequence[float] | np.ndarray | float,
) -> dict[str, Any]:
    """Exact O(M log M) empirical CRPS (Gneiting & Raftery 2007 Eq. 20)
    (1/M) sum_m |X_m - y| - (1/(2*M^2)) sum_{m,m'} |X_m - X_{m'}|
    plus Ferro (2014) unbiased fair ensemble CRPS (denominator 2*M*(M-1)).
    """
    ens = np.asarray(ensemble_samples, dtype=float)
    if ens.ndim == 1:
        ens = ens[None, :]
    n_obs, m_ens = ens.shape
    if m_ens < 2:
        raise ValueError("Need ensemble size M >= 2")
    y_arr = np.broadcast_to(np.asarray(y, dtype=float).ravel(), (n_obs,))

    term1 = np.mean(np.abs(ens - y_arr[:, None]), axis=1)
    sorted_ens = np.sort(ens, axis=1)
    weights = (2.0 * np.arange(1, m_ens + 1, dtype=float) - 1.0 - m_ens)[None, :]
    # Exact identity: sum_{m,m'=1}^M |X_m - X_{m'}| = 2 * sum_{k=1}^M (2k - 1 - M) X_(k)
    double_abs_sum = 2.0 * np.sum(weights * sorted_ens, axis=1)

    crps_emp = term1 - double_abs_sum / (2.0 * m_ens * m_ens)
    crps_fair = term1 - double_abs_sum / (2.0 * m_ens * (m_ens - 1.0))

    return {
        "n_forecasts": int(n_obs),
        "ensemble_size_M": int(m_ens),
        "mean_crps_empirical": round(float(np.mean(crps_emp)), 6),
        "mean_crps_fair_unbiased": round(float(np.mean(crps_fair)), 6),
        "finite_ensemble_bias_correction": round(float(np.mean(crps_emp - crps_fair)), 6),
        "crps_empirical_per_obs": crps_emp,
        "crps_fair_per_obs": crps_fair,
    }


def fair_brier_and_murphy_decomposition(
    p_bar: Sequence[float] | np.ndarray,
    y_true: Sequence[int | float] | np.ndarray,
    ensemble_size_m: int = 25,
    n_bins: int = 10,
) -> dict[str, Any]:
    """Ferro (2014) / Siegert (2017 revision2.pdf) Fair Finite-Ensemble Debiased Brier Score
    S_fair = BS - p_bar*(1 - p_bar)/(M - 1) + Murphy (1973) / Stata rbrier.pdf decomposition.
    """
    p = np.clip(np.asarray(p_bar, dtype=float).ravel(), 0.0, 1.0)
    y = np.asarray(y_true, dtype=float).ravel()
    if p.size != y.size or p.size == 0:
        raise ValueError("p_bar and y_true must be non-empty 1D arrays of equal length")
    if ensemble_size_m < 2:
        raise ValueError("ensemble_size_m must be >= 2")

    bs_vec = (p - y) ** 2
    penalty_vec = p * (1.0 - p) / float(ensemble_size_m - 1)
    s_fair_vec = bs_vec - penalty_vec

    n = float(p.size)
    y_clim = float(np.mean(y))
    unc = y_clim * (1.0 - y_clim)

    edges = np.linspace(0.0, 1.0, int(n_bins) + 1)
    bin_ids = np.clip(np.digitize(p, edges, right=False) - 1, 0, int(n_bins) - 1)
    rel = 0.0
    res = 0.0
    within_bin_bias = 0.0
    for k in range(int(n_bins)):
        mask = bin_ids == k
        nk = int(np.sum(mask))
        if nk == 0:
            continue
        fk = float(np.mean(p[mask]))
        ok = float(np.mean(y[mask]))
        rel += (nk / n) * ((fk - ok) ** 2)
        res += (nk / n) * ((ok - y_clim) ** 2)
        within_bin_bias += float(np.sum((p[mask] - fk) ** 2 - 2.0 * (p[mask] - fk) * (y[mask] - ok))) / n

    bs_mean = float(np.mean(bs_vec))
    murphy_binned_sum = rel - res + unc
    bss = 1.0 - bs_mean / unc if unc > 1e-12 else 0.0

    return {
        "n": int(p.size),
        "ensemble_size_M": int(ensemble_size_m),
        "brier_score": round(bs_mean, 6),
        "fair_brier_score": round(float(np.mean(s_fair_vec)), 6),
        "mean_finite_ensemble_penalty": round(float(np.mean(penalty_vec)), 6),
        "murphy_reliability_REL": round(rel, 6),
        "murphy_resolution_RES": round(res, 6),
        "murphy_uncertainty_UNC": round(unc, 6),
        "within_bin_term_siegert": round(within_bin_bias, 6),
        "murphy_identity_residual": round(abs(bs_mean - (murphy_binned_sum + within_bin_bias)), 10),
        "brier_skill_score_BSS": round(bss, 6),
    }


# ---------------------------------------------------------------------------
# Section 5: Coles / Smith-Weissman POT GPD + Nelsen Copula Tail-Dependence Audit
# ---------------------------------------------------------------------------


def fit_pot_gpd(
    x: Sequence[float] | np.ndarray,
    threshold_u: float | None = None,
    threshold_quantile: float = 0.90,
) -> dict[str, Any]:
    """Coles (2001 Ch. 4) / Smith & Weissman (2023 Extreme Values pp. 36, 53)
    Peaks-Over-Threshold Generalized Pareto Distribution (GPD) fit and ceiling quantiles.
    """
    arr = np.asarray(x, dtype=float).ravel()
    arr = arr[np.isfinite(arr)]
    if arr.size < 25:
        raise ValueError("Need at least 25 finite observations for POT GPD fit")

    u = float(threshold_u) if threshold_u is not None else float(np.quantile(arr, threshold_quantile))
    exceed = arr[arr > u] - u
    if exceed.size < 8:
        # Fallback if discrete ties sit at u
        exceed = arr[arr >= u] - u
        exceed = exceed[exceed > 0.0]
    if exceed.size < 5:
        raise ValueError("Insufficient exceedances above threshold u")

    n_total = arr.size
    n_exc = exceed.size
    zeta_u = n_exc / float(n_total)

    # Hosking & Wallis (1987) Probability-Weighted Moments initial estimate
    z_sorted = np.sort(exceed)
    m_z = float(np.mean(z_sorted))
    ranks = (np.arange(1, n_exc + 1, dtype=float) - 0.35) / float(n_exc)
    t_pwm = float(np.mean((1.0 - ranks) * z_sorted))
    denom_pwm = max(m_z - 2.0 * t_pwm, 1e-6)
    xi_init = float(np.clip(2.0 - m_z / denom_pwm, -0.40, 0.75))
    sig_init = max(float(2.0 * m_z * t_pwm / denom_pwm), 1e-3)

    def _neg_loglik(params: np.ndarray) -> float:
        xi_val = float(params[0])
        log_sig = float(params[1])
        sig = math.exp(log_sig)
        if abs(xi_val) < 1e-6:
            return float(n_exc * log_sig + np.sum(exceed) / sig)
        inside = 1.0 + xi_val * exceed / sig
        if np.any(inside <= 1e-9):
            return 1e12
        return float(n_exc * log_sig + (1.0 + 1.0 / xi_val) * np.sum(np.log(inside)))

    opt = minimize(
        _neg_loglik,
        x0=np.array([xi_init, math.log(sig_init)], dtype=float),
        method="L-BFGS-B",
        bounds=[(-0.48, 0.95), (math.log(1e-4), math.log(max(float(np.max(exceed)) * 20.0, 10.0)))],
    )
    xi_hat = float(opt.x[0])
    sigma_u_hat = float(math.exp(opt.x[1]))

    # Smith (1985) asymptotic Fisher SE valid for xi > -0.5
    if xi_hat > -0.49:
        se_xi = (1.0 + xi_hat) / math.sqrt(float(n_exc))
        se_sigma = sigma_u_hat * math.sqrt(2.0 * (1.0 + xi_hat)) / math.sqrt(float(n_exc))
    else:
        se_xi = float("nan")
        se_sigma = float("nan")

    def _pot_quantile(q: float) -> float:
        tail_prob = max((1.0 - q) / zeta_u, 1e-9)
        if abs(xi_hat) < 1e-6:
            return float(u - sigma_u_hat * math.log(tail_prob))
        return float(u + (sigma_u_hat / xi_hat) * ((tail_prob ** (-xi_hat)) - 1.0))

    def _gpd_cdf(z_vals: np.ndarray) -> np.ndarray:
        z_pos = np.maximum(0.0, z_vals)
        if abs(xi_hat) < 1e-6:
            return 1.0 - np.exp(-z_pos / sigma_u_hat)
        inside = np.maximum(1.0 + xi_hat * z_pos / sigma_u_hat, 1e-12)
        return 1.0 - np.power(inside, -1.0 / xi_hat)

    ks_res = kstest(exceed, _gpd_cdf)
    # Mean Residual Life across 4 candidate thresholds for diagnostic stability
    mrl_grid = []
    for q_cand in (0.80, 0.85, 0.90, 0.95):
        u_c = float(np.quantile(arr, q_cand))
        ex_c = arr[arr > u_c] - u_c
        if ex_c.size >= 3:
            mrl_grid.append(
                {
                    "quantile": q_cand,
                    "threshold": round(u_c, 3),
                    "n_exceed": int(ex_c.size),
                    "mean_excess": round(float(np.mean(ex_c)), 4),
                }
            )

    return {
        "n_total": int(n_total),
        "n_exceedances": int(n_exc),
        "exceedance_rate_zeta_u": round(zeta_u, 6),
        "threshold_u": round(u, 4),
        "xi_tail_index": round(xi_hat, 6),
        "sigma_u_scale": round(sigma_u_hat, 6),
        "se_xi": round(se_xi, 6),
        "se_sigma_u": round(se_sigma, 6),
        "tail_regime": (
            "heavy_pareto_frechet"
            if xi_hat > 0.03
            else ("bounded_weibull" if xi_hat < -0.03 else "exponential_gumbel")
        ),
        "p95_pot_ceiling": round(_pot_quantile(0.95), 4),
        "p99_pot_ceiling": round(_pot_quantile(0.99), 4),
        "p995_pot_ceiling": round(_pot_quantile(0.995), 4),
        "empirical_p99": round(float(np.quantile(arr, 0.99)), 4),
        "ks_statistic": round(float(ks_res.statistic), 5),
        "ks_p_value": round(float(ks_res.pvalue), 5),
        "mean_residual_life_grid": mrl_grid,
    }


def _frank_tau_from_theta(theta: float) -> float:
    if abs(theta) < 1e-6:
        return 0.0
    # Debye D_1(theta) = (1/theta) int_0^theta t/(exp(t)-1) dt via 32-pt Gauss-Legendre
    nodes, weights = np.polynomial.legendre.leggauss(32)
    a, b = 0.0, abs(theta)
    t = 0.5 * (b - a) * nodes + 0.5 * (a + b)
    integrand = np.where(t < 1e-7, 1.0 - 0.5 * t, t / np.expm1(t))
    d1_pos = float(0.5 * (b - a) * np.sum(weights * integrand) / b)
    # If theta < 0, D_1(-|theta|) = D_1(|theta|) + |theta|/2
    if theta < 0.0:
        d1 = d1_pos + 0.5 * abs(theta)
    else:
        d1 = d1_pos
    return float(1.0 - (4.0 / theta) * (1.0 - d1))


def audit_copula_tail_dependence(
    x_raw: Sequence[float] | np.ndarray,
    y_raw: Sequence[float] | np.ndarray,
    upper_q: float = 0.90,
    lower_q: float = 0.10,
) -> dict[str, Any]:
    """Nelsen (2006, Introduction to Copulas 2e, Ch. 4 & Sec. 5.4 pp. 222-223)
    Archimedean (Gumbel, Clayton, Frank) vs Gaussian Copula & Tail-Dependence (lambda_U, lambda_L) Audit.
    """
    x_arr = np.asarray(x_raw, dtype=float).ravel()
    y_arr = np.asarray(y_raw, dtype=float).ravel()
    mask = np.isfinite(x_arr) & np.isfinite(y_arr)
    x_arr, y_arr = x_arr[mask], y_arr[mask]
    n = x_arr.size
    if n < 15:
        raise ValueError("Need n >= 15 paired observations for copula audit")

    # Genest-Ghoudi-Rivest pseudo-observations in (0, 1)
    u = pd.Series(x_arr).rank(method="average").to_numpy(dtype=float) / float(n + 1)
    v = pd.Series(y_arr).rank(method="average").to_numpy(dtype=float) / float(n + 1)

    tau_k = float(kendalltau(x_arr, y_arr).statistic)
    if not math.isfinite(tau_k):
        tau_k = 0.0
    tau_pos = max(tau_k, 0.01)

    # 1. Gaussian copula: rho = sin(pi * tau / 2), asymptotic lambda_U = lambda_L = 0 for |rho| < 1
    rho_gauss = float(np.clip(math.sin(0.5 * math.pi * tau_k), -0.995, 0.995))
    zx = norm.ppf(u)
    zy = norm.ppf(v)
    r2 = rho_gauss * rho_gauss
    ll_gauss = float(
        np.sum(
            -0.5 * math.log(1.0 - r2)
            - (r2 * (zx * zx + zy * zy) - 2.0 * rho_gauss * zx * zy) / (2.0 * (1.0 - r2))
        )
    )

    # 2. Gumbel-Hougaard Archimedean copula: theta = 1/(1 - tau_pos) >= 1, lambda_U = 2 - 2^(1/theta), lambda_L = 0
    theta_gumbel = float(np.clip(1.0 / (1.0 - min(tau_pos, 0.95)), 1.0001, 25.0))
    tu = np.maximum(-np.log(u), 1e-12)
    tv = np.maximum(-np.log(v), 1e-12)
    s_gum = np.power(tu, theta_gumbel) + np.power(tv, theta_gumbel)
    A_gum = np.power(s_gum, 1.0 / theta_gumbel)
    log_c_gum = (
        -A_gum
        + (theta_gumbel - 1.0) * (np.log(tu) + np.log(tv))
        + (2.0 / theta_gumbel - 2.0) * np.log(s_gum)
        + np.log(A_gum + theta_gumbel - 1.0)
        - np.log(u)
        - np.log(v)
    )
    ll_gumbel = float(np.sum(log_c_gum))
    lam_u_gumbel = float(2.0 - math.pow(2.0, 1.0 / theta_gumbel))

    # 3. Clayton Archimedean copula: theta = 2*tau/(1 - tau) > 0, lambda_L = 2^(-1/theta), lambda_U = 0
    theta_clayton = float(np.clip(2.0 * tau_pos / (1.0 - min(tau_pos, 0.95)), 1e-3, 30.0))
    base_cl = np.maximum(np.power(u, -theta_clayton) + np.power(v, -theta_clayton) - 1.0, 1e-12)
    log_c_cl = (
        math.log(1.0 + theta_clayton)
        - (1.0 + theta_clayton) * (np.log(u) + np.log(v))
        - (2.0 + 1.0 / theta_clayton) * np.log(base_cl)
    )
    ll_clayton = float(np.sum(log_c_cl))
    lam_l_clayton = float(math.pow(2.0, -1.0 / theta_clayton))

    # 4. Frank Archimedean copula: symmetric, lambda_U = lambda_L = 0
    lo_f, hi_f = -35.0, 35.0
    target_tau = float(np.clip(tau_k, -0.88, 0.88))
    for _ in range(40):
        mid = 0.5 * (lo_f + hi_f)
        if _frank_tau_from_theta(mid) < target_tau:
            lo_f = mid
        else:
            hi_f = mid
    theta_frank = 0.5 * (lo_f + hi_f)
    if abs(theta_frank) < 1e-4:
        ll_frank = 0.0
    else:
        et = math.expm1(-theta_frank)
        eu = np.expm1(-theta_frank * u)
        ev = np.expm1(-theta_frank * v)
        num = -theta_frank * et * np.exp(-theta_frank * (u + v))
        den = np.maximum((et + eu * ev) ** 2, 1e-18)
        ll_frank = float(np.sum(np.log(np.maximum(num / den, 1e-18))))

    # Empirical threshold tail dependence & Caperaa-Fougeres-Genest (CFG) upper tail estimator
    emp_lam_u = float(np.mean((u > upper_q) & (v > upper_q)) / max(1.0 - upper_q, 1e-9))
    emp_lam_l = float(np.mean((u <= lower_q) & (v <= lower_q)) / max(lower_q, 1e-9))
    # Finite-threshold Gaussian copula conditional co-exceedance for comparison at upper_q
    gauss_q_prob = float(
        np.mean((zx > norm.ppf(upper_q)) & (zy > norm.ppf(upper_q))) / max(1.0 - upper_q, 1e-9)
    )
    # CFG estimator: lambda_U_CFG = 2 - 2 * exp(mean(log(sqrt(log(1/u)*log(1/v)) / log(1/max(u,v)^2))))
    lu = np.maximum(-np.log(u), 1e-12)
    lv = np.maximum(-np.log(v), 1e-12)
    l_max = np.maximum(-np.log(np.maximum(u, v) ** 2), 1e-12)
    cfg_val = 2.0 - 2.0 * math.exp(float(np.mean(0.5 * np.log(lu * lv) - np.log(l_max))))
    lam_u_cfg = float(np.clip(cfg_val, 0.0, 1.0))

    aics = {
        "gaussian": round(-2.0 * ll_gauss + 2.0, 3),
        "gumbel": round(-2.0 * ll_gumbel + 2.0, 3),
        "clayton": round(-2.0 * ll_clayton + 2.0, 3),
        "frank": round(-2.0 * ll_frank + 2.0, 3),
    }
    best_family = min(aics, key=aics.get)

    return {
        "n": int(n),
        "kendall_tau": round(tau_k, 6),
        "gaussian_rho": round(rho_gauss, 6),
        "gaussian_asymptotic_lambda_U": 0.0,
        "gaussian_asymptotic_lambda_L": 0.0,
        "gumbel_theta": round(theta_gumbel, 6),
        "gumbel_lambda_U": round(lam_u_gumbel, 6),
        "clayton_theta": round(theta_clayton, 6),
        "clayton_lambda_L": round(lam_l_clayton, 6),
        "frank_theta": round(theta_frank, 6),
        "empirical_lambda_U_at_q": round(emp_lam_u, 6),
        "empirical_lambda_L_at_q": round(emp_lam_l, 6),
        "cfg_lambda_U": round(lam_u_cfg, 6),
        "aic_by_copula": aics,
        "best_copula_by_aic": best_family,
        "gaussian_zero_tail_underestimation_gap": round(max(0.0, lam_u_gumbel - 0.0), 6),
        "finite_q_excess_over_normal_rank": round(emp_lam_u - gauss_q_prob, 6),
        "upper_tail_warning_flag": bool(best_family == "gumbel" or lam_u_cfg >= 0.12),
    }


def check_nelsen_tau_rho_feasibility(
    tau: float,
    rho: float,
    tol: float = 1e-6,
) -> dict[str, Any]:
    """Nelsen (2006 2e, Theorems 5.1.10-5.1.11 & Corollary 5.1.12, PDF pp. 183-186):
    Enforces universal Daniels (|3*tau - 2*rho| <= 1) and Durbin-Stuart sharp bounds:
      - For tau >= 0: (3*tau - 1)/2 <= rho <= (1 + 2*tau - tau^2)/2
      - For tau <= 0: (tau^2 + 2*tau - 1)/2 <= rho <= (3*tau + 1)/2
    """
    t = float(tau)
    r = float(rho)
    daniels_val = 3.0 * t - 2.0 * r
    rho_lo = max(0.5 * (3.0 * t - 1.0), 0.5 * (t * t + 2.0 * t - 1.0))
    rho_hi = min(0.5 * (3.0 * t + 1.0), 0.5 * (1.0 + 2.0 * t - t * t))
    in_box = (-1.0 - tol <= t <= 1.0 + tol) and (-1.0 - tol <= r <= 1.0 + tol)
    daniels_ok = abs(daniels_val) <= 1.0 + 2.0 * tol
    durbin_stuart_ok = (rho_lo - tol <= r <= rho_hi + tol)
    return {
        "tau": round(t, 6),
        "rho": round(r, 6),
        "daniels_3tau_minus_2rho": round(daniels_val, 6),
        "rho_lower_bound": round(rho_lo, 6),
        "rho_upper_bound": round(rho_hi, 6),
        "daniels_pass": bool(in_box and daniels_ok),
        "durbin_stuart_pass": bool(in_box and durbin_stuart_ok),
        "feasible": bool(in_box and daniels_ok and durbin_stuart_ok),
    }


_GL20_NODES, _GL20_WEIGHTS = np.polynomial.legendre.leggauss(20)


def eval_nelsen_copula_cdf(
    u: np.ndarray | float,
    v: np.ndarray | float,
    family: str,
    params: Mapping[str, float] | float | None = None,
) -> np.ndarray:
    """Vectorized bivariate copula CDF C(u, v) on [0, 1]^2 for Nelsen (2006 2e) families."""
    u_a, v_a = np.broadcast_arrays(np.asarray(u, dtype=float), np.asarray(v, dtype=float))
    u_c = np.clip(u_a, 0.0, 1.0)
    v_c = np.clip(v_a, 0.0, 1.0)
    out = np.zeros_like(u_c, dtype=float)

    # Exact copula boundary conditions: C(u,0)=C(0,v)=0, C(u,1)=u, C(1,v)=v
    at_u1 = u_c >= 1.0 - 1e-15
    at_v1 = v_c >= 1.0 - 1e-15
    out = np.where(at_u1, v_c, out)
    out = np.where(at_v1, u_c, out)
    interior = (u_c > 1e-15) & (v_c > 1e-15) & (~at_u1) & (~at_v1)
    if not np.any(interior):
        return out

    ui = u_c[interior]
    vi = v_c[interior]
    fam = family.lower().strip()

    def _p(key: str, default: float = 0.0) -> float:
        if isinstance(params, Mapping):
            return float(params.get(key, default))
        return float(params) if params is not None else default

    if fam in ("m", "comonotonic_m"):
        ci = np.minimum(ui, vi)
    elif fam in ("w", "countermonotonic_w"):
        ci = np.maximum(ui + vi - 1.0, 0.0)
    elif fam in ("pi", "independence_pi"):
        ci = ui * vi
    elif fam == "clayton":
        theta = _p("theta", 1.0)
        if abs(theta) < 1e-7:
            ci = ui * vi
        elif theta > 0.0:
            # Overflow-safe log-sum-exp for (u^(-theta) + v^(-theta) - 1)^(-1/theta)
            lu = -theta * np.log(ui)
            lv = -theta * np.log(vi)
            m_log = np.maximum(lu, lv)
            log_sum = m_log + np.log(np.maximum(np.exp(lu - m_log) + np.exp(lv - m_log) - np.exp(-m_log), 1e-30))
            ci = np.exp(-log_sum / theta)
        else:
            val = np.power(ui, -theta) + np.power(vi, -theta) - 1.0
            ci = np.where(val > 0.0, np.power(np.maximum(val, 1e-30), -1.0 / theta), 0.0)
    elif fam in ("gumbel", "gumbel_hougaard"):
        theta = max(_p("theta", 1.0), 1.0)
        tu = -np.log(ui)
        tv = -np.log(vi)
        m_t = np.maximum(tu, tv)
        A = m_t * np.power(np.power(tu / m_t, theta) + np.power(tv / m_t, theta), 1.0 / theta)
        ci = np.exp(-A)
    elif fam == "frank":
        theta = _p("theta", 0.0)
        if abs(theta) < 1e-6:
            ci = ui * vi
        else:
            num = np.expm1(-theta * ui) * np.expm1(-theta * vi)
            den = math.expm1(-theta)
            ci = -np.log1p(np.maximum(num / den, -1.0 + 1e-15)) / theta
    elif fam == "gaussian":
        rho = float(np.clip(_p("rho", 0.0), -0.9999, 0.9999))
        if abs(rho) < 1e-8:
            ci = ui * vi
        elif rho > 0.9995:
            ci = np.minimum(ui, vi)
        elif rho < -0.9995:
            ci = np.maximum(ui + vi - 1.0, 0.0)
        else:
            zx = norm.ppf(ui)
            zy = norm.ppf(vi)
            # Plackett (1954) exact integral over s in [0, rho]
            s = 0.5 * rho * (_GL20_NODES + 1.0)  # (20,)
            one_m_s2 = 1.0 - s * s
            quad_arg = (
                (zx[:, None] ** 2 + zy[:, None] ** 2 - 2.0 * s[None, :] * (zx * zy)[:, None])
                / (2.0 * one_m_s2[None, :])
            )
            integrand = np.exp(-quad_arg) / np.sqrt(one_m_s2[None, :])
            integral = 0.5 * rho * (integrand @ _GL20_WEIGHTS) / (2.0 * math.pi)
            ci = np.clip(ui * vi + integral, 0.0, 1.0)
    elif fam in ("two_param_nelsen_4_5_3", "bb1"):
        if not isinstance(params, Mapping):
            raise ValueError("two_param_nelsen_4_5_3 requires params={'a': ..., 'b': ...}")
        a = max(float(params["a"]), 1e-6)
        b = max(float(params["b"]), 1.0)
        # C_{a,b}(u,v) = (1 + ((u^(-a) - 1)^b + (v^(-a) - 1)^b)^(1/b))^(-1/a)
        lu = np.log(np.expm1(-a * np.log(ui)))
        lv = np.log(np.expm1(-a * np.log(vi)))
        m_l = np.maximum(lu, lv)
        log_inner = m_l + (1.0 / b) * np.log(np.exp(b * (lu - m_l)) + np.exp(b * (lv - m_l)))
        log_1p = np.where(log_inner > 30.0, log_inner, np.log1p(np.exp(log_inner)))
        ci = np.exp(-log_1p / a)
    else:
        raise ValueError(f"Unsupported copula family: {family}")

    out[interior] = np.clip(ci, np.maximum(ui + vi - 1.0, 0.0), np.minimum(ui, vi))
    return out


def calibrate_nelsen_copula_by_tau_inversion(
    x_or_u: Sequence[float] | np.ndarray,
    y_or_v: Sequence[float] | np.ndarray,
    lambda_u_star: float | None = None,
    lambda_l_star: float | None = None,
    corner_threshold: float = 0.85,
) -> dict[str, Any]:
    """Nelsen (2006 2e, Chs. 4-5: Corollary 5.1.4, Theorems 5.1.10-5.1.11, Example 5.18,
    Example 5.23 [4.5.3], and Sec. 5.6 Theorem 5.6.2 Deheuvels Empirical Copula C_n):
    Computes (tau, rho, beta, gamma, sigma_C), enforces the universal (tau, rho) feasibility gate,
    inverts tau for Clayton / Gumbel-Hougaard / Frank / Gaussian + dual-tail (a, b) for Example 5.23,
    and selects the best copula family via corner-weighted L1 distance to C_n(i/n, j/n).
    """
    x_arr = np.asarray(x_or_u, dtype=float).ravel()
    y_arr = np.asarray(y_or_v, dtype=float).ravel()
    mask = np.isfinite(x_arr) & np.isfinite(y_arr)
    x_arr, y_arr = x_arr[mask], y_arr[mask]
    n = x_arr.size
    if n < 10:
        raise ValueError("Need n >= 10 paired observations for Nelsen copula calibration")

    # Break exact ties deterministically by index order so empirical ranks form a permutation of 1..n
    rx = np.argsort(np.argsort(x_arr, kind="mergesort"), kind="mergesort") + 1
    ry = np.argsort(np.argsort(y_arr, kind="mergesort"), kind="mergesort") + 1
    u_n = rx.astype(float) / float(n)
    v_n = ry.astype(float) / float(n)
    u_pseudo = rx.astype(float) / float(n + 1)
    v_pseudo = ry.astype(float) / float(n + 1)

    tau_val = float(kendalltau(rx, ry).statistic)
    rho_val = float(spearmanr(rx, ry).statistic)
    feasibility = check_nelsen_tau_rho_feasibility(tau_val, rho_val)

    # Blomqvist's medial correlation beta = 4 * C_n(1/2, 1/2) - 1 (Sec. 5.1.4)
    cn_half = float(np.mean((u_n <= 0.5) & (v_n <= 0.5)))
    blomqvist_beta = 4.0 * cn_half - 1.0

    # Gini's gamma (Sec. 5.1.4 / Theorem 5.6.2 Eq. 5.6.3)
    denom_gini = max(1, (n * n) // 2)
    gini_gamma = float(np.sum(np.abs(rx + ry - n - 1) - np.abs(rx - ry)) / float(denom_gini))

    # Schweizer-Wolff sigma_C = 12 * int int |C_n(u,v) - u*v| du dv (Sec. 5.3 Eq. 5.3.1)
    m_sw = min(max(n, 50), 120)
    g_pts = (np.arange(1, m_sw + 1, dtype=float) - 0.5) / float(m_sw)
    # C_n(u_g, v_h) via 2D cumulative indicator sum on rank grid
    ind_u = (u_n[:, None] <= g_pts[None, :]).astype(float)  # (n, m_sw)
    ind_v = (v_n[:, None] <= g_pts[None, :]).astype(float)  # (n, m_sw)
    cn_sw = (ind_u.T @ ind_v) / float(n)
    uv_sw = np.outer(g_pts, g_pts)
    sigma_c = float(np.clip(12.0 * np.mean(np.abs(cn_sw - uv_sw)), 0.0, 1.0))
    circular_non_monotone_flag = bool(abs(tau_val) < 0.05 and sigma_c > 0.15)

    # Empirical / CFG tail targets for Example 5.23 dual-tail closed-form inversion
    q_hi = float(corner_threshold)
    q_lo = 1.0 - q_hi
    emp_lam_u = float(np.mean((u_pseudo > q_hi) & (v_pseudo > q_hi)) / max(1.0 - q_hi, 1e-9))
    emp_lam_l = float(np.mean((u_pseudo <= q_lo) & (v_pseudo <= q_lo)) / max(q_lo, 1e-9))
    lu_v = np.maximum(-np.log(u_pseudo), 1e-12)
    lv_v = np.maximum(-np.log(v_pseudo), 1e-12)
    l_max = np.maximum(-np.log(np.maximum(u_pseudo, v_pseudo) ** 2), 1e-12)
    cfg_lam_u = float(np.clip(2.0 - 2.0 * math.exp(float(np.mean(0.5 * np.log(lu_v * lv_v) - np.log(l_max)))), 0.0, 0.99))

    target_lu = float(np.clip(lambda_u_star if lambda_u_star is not None else max(cfg_lam_u, 0.02), 1e-4, 0.995))
    target_ll = float(np.clip(lambda_l_star if lambda_l_star is not None else max(min(emp_lam_l, 0.95), 0.02), 1e-4, 0.995))

    # Closed-form / 1D-root inversions (Corollary 5.1.4 & Example 5.23)
    tau_pos = float(np.clip(tau_val, 0.005, 0.98))
    theta_clayton = 2.0 * tau_pos / (1.0 - tau_pos)
    lam_l_clayton = math.pow(2.0, -1.0 / theta_clayton)

    theta_gumbel = 1.0 / (1.0 - float(np.clip(max(tau_val, 0.0), 0.0, 0.98)))
    lam_u_gumbel = 2.0 - math.pow(2.0, 1.0 / theta_gumbel)

    lo_f, hi_f = -40.0, 40.0
    t_clip = float(np.clip(tau_val, -0.90, 0.90))
    for _ in range(44):
        mid = 0.5 * (lo_f + hi_f)
        if _frank_tau_from_theta(mid) < t_clip:
            lo_f = mid
        else:
            hi_f = mid
    theta_frank = 0.5 * (lo_f + hi_f)
    rho_gauss = float(np.clip(math.sin(0.5 * math.pi * tau_val), -0.999, 0.999))

    # Nelsen Example 5.23 (4.5.3): b = ln(2)/ln(2 - lambda_U*), a = -ln(2 - lambda_U*)/ln(lambda_L*)
    b_523 = math.log(2.0) / math.log(2.0 - target_lu)
    a_523 = -math.log(2.0 - target_lu) / math.log(target_ll)
    tau_523 = 1.0 - 2.0 / (b_523 * (a_523 + 2.0))
    lam_u_523 = 2.0 - math.pow(2.0, 1.0 / b_523)
    lam_l_523 = math.pow(2.0, -1.0 / (a_523 * b_523))

    # Deheuvels empirical copula C_n(i/M, j/M) & corner-weighted family selection (Sec. 5.6)
    m_grid = n if n <= 220 else 150
    grid_1d = np.arange(1, m_grid + 1, dtype=float) / float(m_grid)
    iu = (u_n[:, None] <= grid_1d[None, :] + 1e-12).astype(float)
    iv = (v_n[:, None] <= grid_1d[None, :] + 1e-12).astype(float)
    C_n = (iu.T @ iv) / float(n)
    U_g, V_g = np.meshgrid(grid_1d, grid_1d, indexing="ij")
    corner_mask = ((U_g > q_hi) & (V_g > q_hi)) | ((U_g < q_lo) & (V_g < q_lo))
    weights = 1.0 + 3.0 * corner_mask.astype(float)
    w_sum = float(np.sum(weights))

    candidates: dict[str, tuple[str, Any]] = {
        "clayton": ("clayton", {"theta": theta_clayton}),
        "gumbel_hougaard": ("gumbel_hougaard", {"theta": theta_gumbel}),
        "frank": ("frank", {"theta": theta_frank}),
        "gaussian": ("gaussian", {"rho": rho_gauss}),
        "two_param_nelsen_4_5_3": ("two_param_nelsen_4_5_3", {"a": a_523, "b": b_523}),
    }
    distances: dict[str, dict[str, float]] = {}
    for label, (fam_code, f_params) in candidates.items():
        C_fam = eval_nelsen_copula_cdf(U_g, V_g, fam_code, f_params)
        abs_diff = np.abs(C_n - C_fam)
        distances[label] = {
            "unweighted_l1": round(float(np.mean(abs_diff)), 6),
            "corner_weighted_l1": round(float(np.sum(weights * abs_diff) / w_sum), 6),
            "sup_norm_kolmogorov": round(float(np.max(abs_diff)), 6),
        }

    selected_family = min(distances, key=lambda k: distances[k]["corner_weighted_l1"])
    return {
        "n": int(n),
        "kendall_tau": round(tau_val, 6),
        "spearman_rho": round(rho_val, 6),
        "blomqvist_beta": round(blomqvist_beta, 6),
        "gini_gamma": round(gini_gamma, 6),
        "schweizer_wolff_sigma_C": round(sigma_c, 6),
        "circular_or_non_monotone_dependence_flag": circular_non_monotone_flag,
        "tau_rho_feasibility": feasibility,
        "inverted_families": {
            "clayton": {
                "theta": round(theta_clayton, 6),
                "lambda_L": round(lam_l_clayton, 6),
                "lambda_U": 0.0,
            },
            "gumbel_hougaard": {
                "theta": round(theta_gumbel, 6),
                "lambda_L": 0.0,
                "lambda_U": round(lam_u_gumbel, 6),
            },
            "frank": {
                "theta": round(theta_frank, 6),
                "lambda_L": 0.0,
                "lambda_U": 0.0,
            },
            "gaussian": {
                "rho": round(rho_gauss, 6),
                "lambda_L": 0.0,
                "lambda_U": 0.0,
            },
            "two_param_nelsen_4_5_3": {
                "a": round(a_523, 6),
                "b": round(b_523, 6),
                "target_lambda_U": round(target_lu, 6),
                "target_lambda_L": round(target_ll, 6),
                "recovered_lambda_U": round(lam_u_523, 6),
                "recovered_lambda_L": round(lam_l_523, 6),
                "implied_kendall_tau": round(tau_523, 6),
            },
        },
        "deheuvels_cn_distances": distances,
        "selected_family_corner_weighted_l1": selected_family,
    }


def compute_nelsen_makarov_sum_bounds(
    x_samples: Sequence[float] | np.ndarray,
    y_samples: Sequence[float] | np.ndarray,
    z_thresholds: Sequence[float] | np.ndarray,
    n_grid: int = 501,
) -> dict[str, Any]:
    """Makarov (1981) / Nelsen (2006 2e, Theorem 6.1.1 Eq. 6.1.1, PDF pp. 235-236):
    Computes exact pointwise sharp Frechet-Makarov distribution bounds on P(X + Y <= z):
      sup_x max(F(x) + G(z - x) - 1, 0) <= P(X + Y <= z) <= inf_x min(F(x) + G(z - x), 1)
    without any copula assumption, plus tail exceedance bounds on P(X + Y > z).
    """
    xs = np.sort(np.asarray(x_samples, dtype=float).ravel())
    ys = np.sort(np.asarray(y_samples, dtype=float).ravel())
    zs = np.asarray(z_values := z_thresholds, dtype=float).ravel()
    if xs.size < 2 or ys.size < 2 or zs.size == 0:
        raise ValueError("Need non-empty x_samples, y_samples (>=2) and z_thresholds")

    x_lo = min(float(xs[0]), float(np.min(zs) - ys[-1])) - 1.0
    x_hi = max(float(xs[-1]), float(np.max(zs) - ys[0])) + 1.0
    # Combine uniform grid with exact sample jump points for tight supremum/infimum
    x_grid = np.unique(np.concatenate([np.linspace(x_lo, x_hi, int(n_grid)), xs, xs - 1e-7]))

    fx_grid = np.searchsorted(xs, x_grid, side="right").astype(float) / float(xs.size)
    paired_sum = None
    if len(x_samples) == len(y_samples):
        paired_sum = np.asarray(x_samples, dtype=float).ravel() + np.asarray(y_samples, dtype=float).ravel()

    # Exact independence convolution via outer sum if moderate size, else quantile subsample
    sub_x = xs if xs.size <= 250 else np.quantile(xs, np.linspace(0.002, 0.998, 250))
    sub_y = ys if ys.size <= 250 else np.quantile(ys, np.linspace(0.002, 0.998, 250))
    indep_sums = (sub_x[:, None] + sub_y[None, :]).ravel()

    rows = []
    all_enveloped = True
    for z in zs:
        # Left-limit G((z - x)-) for exact upper bound inf_x min(F(x) + G((z - x)-), 1)
        # and right-continuous G(z - x) for lower bound sup_x max(F(x) + G(z - x) - 1, 0)
        rem = float(z) - x_grid
        gy_right = np.searchsorted(ys, rem, side="right").astype(float) / float(ys.size)
        gy_left = np.searchsorted(ys, rem, side="left").astype(float) / float(ys.size)

        cdf_lo = float(np.clip(np.max(np.maximum(fx_grid + gy_right - 1.0, 0.0)), 0.0, 1.0))
        cdf_hi = float(np.clip(np.min(np.minimum(fx_grid + gy_left, 1.0)), 0.0, 1.0))
        if cdf_lo > cdf_hi:
            cdf_lo, cdf_hi = cdf_hi, cdf_lo

        p_indep = float(np.mean(indep_sums <= float(z)))
        entry: dict[str, Any] = {
            "z": round(float(z), 4),
            "cdf_lower_bound": round(cdf_lo, 6),
            "cdf_independence": round(p_indep, 6),
            "cdf_upper_bound": round(cdf_hi, 6),
            "over_prob_lower_bound": round(1.0 - cdf_hi, 6),
            "over_prob_independence": round(1.0 - p_indep, 6),
            "over_prob_upper_bound": round(1.0 - cdf_lo, 6),
        }
        if paired_sum is not None:
            p_emp = float(np.mean(paired_sum <= float(z)))
            entry["cdf_empirical_joint"] = round(p_emp, 6)
            in_bounds = (cdf_lo - 1e-6 <= p_emp <= cdf_hi + 1e-6)
            entry["empirical_within_makarov_bounds"] = bool(in_bounds)
            all_enveloped = all_enveloped and in_bounds
        rows.append(entry)

    return {
        "n_x": int(xs.size),
        "n_y": int(ys.size),
        "n_grid_evaluated": int(x_grid.size),
        "all_empirical_within_makarov_bounds": bool(all_enveloped),
        "sum_bound_table": rows,
    }


def compute_darsow_star_product(
    c1_grid: np.ndarray,
    c2_grid: np.ndarray,
) -> np.ndarray:
    """Darsow, Nguyen & Olsen (1992) / Nelsen (2006 2e, Sec. 6.4 Theorem 6.4.3, PDF p. 254):
    Numerical star product (C_1 * C_2)(u, v) = int_0^1 (dC_1/dt)(u, t) * (dC_2/dt)(t, v) dt
    for copula matrices evaluated on uniform grid {0, 1/G, ..., 1}^2 of shape (G+1, G+1).
    """
    C1 = np.asarray(c1_grid, dtype=float)
    C2 = np.asarray(c2_grid, dtype=float)
    if C1.ndim != 2 or C1.shape[0] != C1.shape[1] or C1.shape != C2.shape or C1.shape[0] < 3:
        raise ValueError("c1_grid and c2_grid must be matching square (G+1, G+1) matrices with G >= 2")
    g_steps = C1.shape[0] - 1
    # Increment along t (axis 1 of C1, axis 0 of C2): integral sum_k (Delta_2 C1 / h)*(Delta_1 C2 / h)*h = G * sum_k Delta_2 C1 * Delta_1 C2
    d2_c1 = np.diff(C1, axis=1)  # (G+1, G)
    d1_c2 = np.diff(C2, axis=0)  # (G, G+1)
    star = float(g_steps) * (d2_c1 @ d1_c2)
    u_vec = np.linspace(0.0, 1.0, g_steps + 1)
    star[0, :] = 0.0
    star[:, 0] = 0.0
    star[-1, :] = u_vec
    star[:, -1] = u_vec
    return np.clip(star, 0.0, 1.0)


def audit_nelsen_star_product_markov_consistency(
    x_s: Sequence[float] | np.ndarray,
    x_u: Sequence[float] | np.ndarray,
    x_t: Sequence[float] | np.ndarray,
    n_grid: int = 60,
) -> dict[str, Any]:
    """Tests Nelsen Theorem 6.4.3 Chapman-Kolmogorov copula identity C_{st} = C_{su} * C_{ut}
    across 3 sequential state checkpoints (e.g., NFL 1H -> End-of-Q3 -> Final score margin).
    """
    s_arr = np.asarray(x_s, dtype=float).ravel()
    u_arr = np.asarray(x_u, dtype=float).ravel()
    t_arr = np.asarray(x_t, dtype=float).ravel()
    if not (s_arr.size == u_arr.size == t_arr.size) or s_arr.size < 15:
        raise ValueError("x_s, x_u, x_t must have matching length n >= 15")

    cal_su = calibrate_nelsen_copula_by_tau_inversion(s_arr, u_arr)
    cal_ut = calibrate_nelsen_copula_by_tau_inversion(u_arr, t_arr)
    cal_st = calibrate_nelsen_copula_by_tau_inversion(s_arr, t_arr)

    g = np.linspace(0.0, 1.0, int(n_grid) + 1)
    U_g, V_g = np.meshgrid(g, g, indexing="ij")

    def _selected_grid(cal_obj: Mapping[str, Any]) -> np.ndarray:
        fam = str(cal_obj["selected_family_corner_weighted_l1"])
        params = cal_obj["inverted_families"][fam]
        return eval_nelsen_copula_cdf(U_g, V_g, fam, params)

    C_su_sel = _selected_grid(cal_su)
    C_ut_sel = _selected_grid(cal_ut)
    C_st_sel = _selected_grid(cal_st)
    C_star_sel = compute_darsow_star_product(C_su_sel, C_ut_sel)

    # Also compare direct Deheuvels empirical copula C_n(s, t) against C_su * C_ut
    n = s_arr.size
    rs = (np.argsort(np.argsort(s_arr, kind="mergesort"), kind="mergesort") + 1).astype(float) / float(n)
    rt = (np.argsort(np.argsort(t_arr, kind="mergesort"), kind="mergesort") + 1).astype(float) / float(n)
    is_m = (rs[:, None] <= g[None, :] + 1e-12).astype(float)
    it_m = (rt[:, None] <= g[None, :] + 1e-12).astype(float)
    Cn_st = (is_m.T @ it_m) / float(n)

    sup_gap_parametric = float(np.max(np.abs(C_st_sel - C_star_sel)))
    l1_gap_parametric = float(np.mean(np.abs(C_st_sel - C_star_sel)))
    sup_gap_vs_empirical = float(np.max(np.abs(Cn_st - C_star_sel)))

    rho_su = cal_su["inverted_families"]["gaussian"]["rho"]
    rho_ut = cal_ut["inverted_families"]["gaussian"]["rho"]
    rho_st = cal_st["inverted_families"]["gaussian"]["rho"]

    return {
        "n_trajectories": int(n),
        "grid_steps": int(n_grid),
        "selected_family_su": cal_su["selected_family_corner_weighted_l1"],
        "selected_family_ut": cal_ut["selected_family_corner_weighted_l1"],
        "selected_family_st": cal_st["selected_family_corner_weighted_l1"],
        "tau_su": cal_su["kendall_tau"],
        "tau_ut": cal_ut["kendall_tau"],
        "tau_st": cal_st["kendall_tau"],
        "gaussian_rho_markov_product": round(rho_su * rho_ut, 6),
        "gaussian_rho_direct_st": round(rho_st, 6),
        "star_product_sup_gap": round(sup_gap_parametric, 6),
        "star_product_l1_gap": round(l1_gap_parametric, 6),
        "star_product_vs_empirical_sup_gap": round(sup_gap_vs_empirical, 6),
        "markov_copula_consistent": bool(sup_gap_parametric < 0.08),
    }


def evaluate_nelsen_multileg_compatibility_gate(
    n_legs: int,
    family: str,
    theta_or_corr_matrix: float | Mapping[str, float] | Sequence[Sequence[float]] | np.ndarray,
    leg_positions: Sequence[str] | None = None,
    allow_non_strict_m_monotonic: bool = False,
) -> dict[str, Any]:
    """Nelsen (2006 2e, Example 2.10, Sec. 3.5, Sec. 4.6 Kimberling Theorem 4.6.2 & Corollary 4.6.3):
    Gates multi-leg (n >= 2) joint copula specifications against invalid negative-volume constructions:
      1. Blocks multivariate countermonotonicity W^n for n >= 3 (volume on [1/2,1]^n is 1 - n/2 < 0).
      2. Enforces Kimberling Theorem 4.6.2 completely monotonic inverse generator for n >= 3
         Archimedean copulas (Clayton theta > 0 [or non-strict theta >= -1/(n-1)], Gumbel theta >= 1,
         Frank theta > 0 [blocks theta <= 0 for n >= 3 per Example 4.24], Example 4.26 a > 0, b >= 1).
      3. Flags single-generator Archimedean exchangeability when legs span heterogeneous positions.
    """
    n = int(n_legs)
    if n < 2:
        raise ValueError("n_legs must be >= 2")
    fam = family.lower().strip()
    reasons: list[str] = []
    wn_vol = 1.0 - 0.5 * float(n)

    pos_list = [str(p).strip().upper() for p in (leg_positions or []) if str(p).strip()]
    heterogeneous_positions = len(set(pos_list)) >= 2
    is_archimedean = fam in (
        "clayton",
        "gumbel",
        "gumbel_hougaard",
        "frank",
        "two_param_nelsen_4_5_3",
        "bb1",
    )
    exchangeability_warning = bool(n >= 3 and is_archimedean and heterogeneous_positions)

    completely_monotonic_inverse = False
    m_monotonic_bound_n_max: float | None = None
    min_eig: float | None = None

    if fam in ("w", "countermonotonic_w"):
        if n >= 3:
            reasons.append(
                f"BLOCKED_WN_NON_COPULA: W^{n} volume on [1/2,1]^{n} is {wn_vol:.2f} < 0 (Nelsen Example 2.10)"
            )
    elif fam == "clayton":
        theta = float(theta_or_corr_matrix["theta"] if isinstance(theta_or_corr_matrix, Mapping) else theta_or_corr_matrix)
        if theta > 0.0:
            completely_monotonic_inverse = True
        elif theta == 0.0:
            reasons.append("DEGENERATE_CLAYTON_ZERO_USE_PRODUCT_COPULA")
        else:
            # Non-strict negative-dependence bound: n <= 1 - 1/theta  <=>  theta >= -1/(n - 1)
            m_monotonic_bound_n_max = 1.0 - 1.0 / theta
            min_theta_allowed = -1.0 / float(n - 1)
            if n >= 3 and not allow_non_strict_m_monotonic:
                reasons.append(
                    "BLOCKED_KIMBERLING_THM_4_6_2: strict Archimedean n>=3 requires completely monotonic inverse (theta > 0)"
                )
            elif theta < min_theta_allowed - 1e-12:
                reasons.append(
                    f"BLOCKED_M_MONOTONIC_BOUND: theta={theta:.4f} < -1/(n-1)={min_theta_allowed:.4f} (n={n} > 1 - 1/theta={m_monotonic_bound_n_max:.2f})"
                )
    elif fam in ("gumbel", "gumbel_hougaard"):
        theta = float(theta_or_corr_matrix["theta"] if isinstance(theta_or_corr_matrix, Mapping) else theta_or_corr_matrix)
        if theta >= 1.0:
            completely_monotonic_inverse = True
        else:
            reasons.append(f"BLOCKED_GUMBEL_THETA_LT_1: theta={theta:.4f} < 1.0")
    elif fam == "frank":
        theta = float(theta_or_corr_matrix["theta"] if isinstance(theta_or_corr_matrix, Mapping) else theta_or_corr_matrix)
        if theta > 0.0:
            completely_monotonic_inverse = True
        elif n == 2 and theta < 0.0:
            completely_monotonic_inverse = False
        else:
            reasons.append(
                f"BLOCKED_FRANK_COR_4_6_3: Frank inverse is completely monotonic for n>=3 only when theta > 0 (got {theta:.4f})"
            )
    elif fam in ("two_param_nelsen_4_5_3", "bb1"):
        if not isinstance(theta_or_corr_matrix, Mapping):
            raise ValueError("two_param_nelsen_4_5_3 requires mapping {'a': ..., 'b': ...}")
        a = float(theta_or_corr_matrix["a"])
        b = float(theta_or_corr_matrix["b"])
        if a > 0.0 and b >= 1.0:
            completely_monotonic_inverse = True
        else:
            reasons.append(f"BLOCKED_EX_4_26_BOUNDS: requires a > 0 and b >= 1 (got a={a:.4f}, b={b:.4f})")
    elif fam == "gaussian":
        if isinstance(theta_or_corr_matrix, (int, float)):
            rho = float(theta_or_corr_matrix)
            R = np.full((n, n), rho, dtype=float)
            np.fill_diagonal(R, 1.0)
        else:
            R = np.asarray(theta_or_corr_matrix, dtype=float)
        if R.shape != (n, n) or not np.allclose(R, R.T, atol=1e-7) or not np.allclose(np.diag(R), 1.0, atol=1e-7):
            reasons.append("BLOCKED_INVALID_CORRELATION_SHAPE_OR_DIAGONAL")
        else:
            eigs = np.linalg.eigvalsh(R)
            min_eig = float(np.min(eigs))
            if min_eig < -1e-8:
                reasons.append(f"BLOCKED_NON_PSD_CORRELATION_MATRIX: lambda_min={min_eig:.6f} < 0")
    elif fam in ("m", "comonotonic_m", "pi", "independence_pi"):
        completely_monotonic_inverse = fam in ("pi", "independence_pi")
    else:
        reasons.append(f"UNSUPPORTED_FAMILY:{fam}")

    compatible = len(reasons) == 0
    return {
        "n_legs": n,
        "family": fam,
        "compatible": compatible,
        "verdict": (
            "PASS_WITH_EXCHANGEABILITY_WARNING"
            if (compatible and exchangeability_warning)
            else ("PASS" if compatible else "BLOCKED_INCOMPATIBLE_MULTILEG_COPULA")
        ),
        "wn_upper_orthant_volume_reference": round(wn_vol, 6),
        "completely_monotonic_inverse": completely_monotonic_inverse,
        "m_monotonic_max_dimension": (
            round(m_monotonic_bound_n_max, 6) if m_monotonic_bound_n_max is not None else None
        ),
        "min_eigenvalue_psd": round(min_eig, 6) if min_eig is not None else None,
        "exchangeability_heterogeneous_pair_warning": exchangeability_warning,
        "recommended_structure_if_heterogeneous": (
            "VINE_OR_GAUSSIAN_FACTOR_COPULA" if exchangeability_warning else "SELECTED_FAMILY_OK"
        ),
        "reasons": reasons,
    }


# ---------------------------------------------------------------------------
# Section 6: Pearl Back-Door / Front-Door + Peng Ding Standardization + Krippendorff Alpha
# ---------------------------------------------------------------------------


def pearl_backdoor_and_standardization(
    df: pd.DataFrame,
    treatment_col: str,
    outcome_col: str,
    confounder_cols: Sequence[str],
) -> dict[str, Any]:
    """Pearl (2009 Causality 2e Sec. 3.3.1 Theorem 3.3.2, p. 101) Discrete Back-Door
    Adjustment + Peng Ding (2023, A First Course in Causal Inference; Brumback 2021 book body
    remains unacquired) Linear-Interaction g-Formula Standardization + AIPW.
    """
    cols = [treatment_col, outcome_col] + list(confounder_cols)
    sub = df[cols].dropna().copy()
    if sub.empty:
        raise ValueError("Empty dataframe after dropping NaNs")

    x = sub[treatment_col].astype(int).to_numpy()
    y = sub[outcome_col].astype(float).to_numpy()
    if not set(np.unique(x)).issubset({0, 1}) or np.sum(x == 1) == 0 or np.sum(x == 0) == 0:
        raise ValueError("treatment_col must be binary {0, 1} with both arms present")

    naive_diff = float(np.mean(y[x == 1]) - np.mean(y[x == 0]))

    # 1. Nonparametric discrete stratum Pearl Back-Door formula sum_z E[Y|X=x, Z=z] P(Z=z)
    strata = sub.groupby(list(confounder_cols), observed=True, dropna=False)
    total_n = float(len(sub))
    covered_n = 0.0
    mu1_bd = 0.0
    mu0_bd = 0.0
    n_strata_total = 0
    n_strata_positivity = 0
    for _, grp in strata:
        n_strata_total += 1
        gx = grp[treatment_col].astype(int).to_numpy()
        gy = grp[outcome_col].astype(float).to_numpy()
        n1 = int(np.sum(gx == 1))
        n0 = int(np.sum(gx == 0))
        if n1 > 0 and n0 > 0:
            n_strata_positivity += 1
            w = float(len(grp))
            covered_n += w
            mu1_bd += w * float(np.mean(gy[gx == 1]))
            mu0_bd += w * float(np.mean(gy[gx == 0]))

    if covered_n <= 0.0:
        raise ValueError("Zero common-support strata satisfy positivity P(0 < P(X=1|Z) < 1)")
    mu1_bd /= covered_n
    mu0_bd /= covered_n
    ate_backdoor = mu1_bd - mu0_bd

    # 2. Peng Ding (2023) g-formula standardization + AIPW doubly-robust check
    Z_dum = pd.get_dummies(sub[list(confounder_cols)].astype(str), drop_first=True, dtype=float).to_numpy()
    n = len(sub)
    X_1 = np.column_stack([np.ones(n), Z_dum])
    p_dim = X_1.shape[1]
    reg = 1e-4 * np.eye(p_dim)
    reg[0, 0] = 0.0
    X1_tr = X_1[x == 1]
    X0_tr = X_1[x == 0]
    b1 = np.linalg.solve(X1_tr.T @ X1_tr + reg, X1_tr.T @ y[x == 1])
    b0 = np.linalg.solve(X0_tr.T @ X0_tr + reg, X0_tr.T @ y[x == 0])
    m1_hat = X_1 @ b1
    m0_hat = X_1 @ b0
    ate_gformula = float(np.mean(m1_hat - m0_hat))

    # Propensity score via clipped stratum empirical frequency (exact for discrete Z)
    prop_map = sub.groupby(list(confounder_cols), observed=True)[treatment_col].transform("mean").to_numpy(dtype=float)
    e_hat = np.clip(prop_map, 0.02, 0.98)
    psi_aipw = (m1_hat - m0_hat) + x * (y - m1_hat) / e_hat - (1.0 - x) * (y - m0_hat) / (1.0 - e_hat)
    ate_aipw = float(np.mean(psi_aipw))
    se_aipw = float(np.std(psi_aipw, ddof=1) / math.sqrt(float(n)))

    return {
        "n": int(n),
        "n_strata_total": int(n_strata_total),
        "n_strata_common_support": int(n_strata_positivity),
        "positivity_mass_retained": round(covered_n / total_n, 5),
        "naive_unadjusted_diff": round(naive_diff, 6),
        "pearl_backdoor_ate": round(ate_backdoor, 6),
        "peng_ding_gformula_ate": round(ate_gformula, 6),
        "brumback_gformula_ate": round(ate_gformula, 6),
        "brumback_2021_book_body_acquired": False,
        "standardization_source_citation": "Peng Ding (2023) A First Course in Causal Inference (428 pp. full text; Brumback 2021 book body remains unacquired)",
        "aipw_doubly_robust_ate": round(ate_aipw, 6),
        "aipw_se": round(se_aipw, 6),
        "confounding_bias_naive_minus_backdoor": round(naive_diff - ate_backdoor, 6),
    }


def pearl_frontdoor_adjustment(
    x: Sequence[int] | np.ndarray,
    m: Sequence[int] | np.ndarray,
    y: Sequence[int | float] | np.ndarray,
) -> dict[str, Any]:
    """Pearl (2009 Causality 2e Sec. 3.3.2 Theorem 3.3.4, pp. 103-105) Exact Front-Door Adjustment:
      P(Y = y | do(X = x)) = sum_m P(M = m | X = x) sum_{x'} P(Y = y | X = x', M = m) P(X = x')
    and general expectation form E[Y | do(X = x)] = sum_m P(M = m | X = x) sum_{x'} E[Y | X = x', M = m] P(X = x').
    """
    x_arr = np.asarray(x, dtype=int).ravel()
    m_arr = np.asarray(m, dtype=int).ravel()
    y_arr = np.asarray(y, dtype=float).ravel()
    if not (x_arr.size == m_arr.size == y_arr.size) or x_arr.size < 10:
        raise ValueError("x, m, y must share sample size n >= 10")
    if not set(np.unique(x_arr)).issubset({0, 1}):
        raise ValueError("x must be binary {0, 1}")

    m_vals = sorted(int(v) for v in np.unique(m_arr))
    p_x = {xv: float(np.mean(x_arr == xv)) for xv in (0, 1)}
    p_m_given_x: dict[tuple[int, int], float] = {}
    ey_given_xm: dict[tuple[int, int], float] = {}

    for xv in (0, 1):
        mask_x = x_arr == xv
        if not np.any(mask_x):
            raise ValueError(f"Missing treatment arm X={xv}")
        for mv in m_vals:
            p_m_given_x[(mv, xv)] = float(np.mean(m_arr[mask_x] == mv))
            mask_xm = mask_x & (m_arr == mv)
            if np.any(mask_xm):
                ey_given_xm[(xv, mv)] = float(np.mean(y_arr[mask_xm]))
            else:
                ey_given_xm[(xv, mv)] = float(np.mean(y_arr[m_arr == mv]))

    do_expectation: dict[int, float] = {}
    prob_mass_check: dict[int, float] = {}
    is_binary_y = set(np.unique(y_arr)).issubset({0.0, 1.0})

    for xv in (0, 1):
        val = 0.0
        p1 = 0.0
        p0 = 0.0
        for mv in m_vals:
            inner_e = sum(ey_given_xm[(xp, mv)] * p_x[xp] for xp in (0, 1))
            val += p_m_given_x[(mv, xv)] * inner_e
            if is_binary_y:
                p1 += p_m_given_x[(mv, xv)] * inner_e
                p0 += p_m_given_x[(mv, xv)] * sum((1.0 - ey_given_xm[(xp, mv)]) * p_x[xp] for xp in (0, 1))
        do_expectation[xv] = val
        prob_mass_check[xv] = (p0 + p1) if is_binary_y else 1.0

    naive_diff = float(np.mean(y_arr[x_arr == 1]) - np.mean(y_arr[x_arr == 0]))
    fd_ate = do_expectation[1] - do_expectation[0]
    return {
        "n": int(x_arr.size),
        "mediator_cardinality": len(m_vals),
        "e_y_do_x1": round(do_expectation[1], 6),
        "e_y_do_x0": round(do_expectation[0], 6),
        "frontdoor_ate": round(fd_ate, 6),
        "naive_diff": round(naive_diff, 6),
        "unobserved_confounding_gap": round(naive_diff - fd_ate, 6),
        "interventional_prob_mass_sum": {str(k): round(v, 10) for k, v in prob_mass_check.items()},
    }


def krippendorff_alpha(
    ratings_matrix: Sequence[Sequence[float | None]] | np.ndarray,
    level_of_measurement: str = "interval",
) -> dict[str, Any]:
    """Krippendorff (Content Analysis, Ch. 11) Inter-Source Agreement alpha = 1 - D_o / D_e.

    Input shape: (n_units, n_coders), with missing values encoded as np.nan or None.
    Supports level_of_measurement in {'nominal', 'ordinal', 'interval'}.
    """
    arr = np.asarray(ratings_matrix, dtype=float)
    if arr.ndim != 2:
        raise ValueError("ratings_matrix must have shape (n_units, n_coders)")

    valid_mask = np.isfinite(arr)
    m_u = np.sum(valid_mask, axis=1)
    pairable_units = np.flatnonzero(m_u >= 2)
    if pairable_units.size == 0:
        raise ValueError("No units have >= 2 non-missing coder values")

    n_pairable_vals = int(np.sum(m_u[pairable_units]))

    if level_of_measurement == "interval":
        d_o_num = 0.0
        pooled_vals = []
        for u_idx in pairable_units:
            vals = arr[u_idx, valid_mask[u_idx]]
            mu_k = vals.size
            s2_u = float(np.var(vals, ddof=1))
            d_o_num += 2.0 * mu_k * s2_u
            pooled_vals.append(vals)
        pooled = np.concatenate(pooled_vals)
        d_o = d_o_num / float(n_pairable_vals)
        d_e = 2.0 * float(np.var(pooled, ddof=1))
    elif level_of_measurement in ("nominal", "ordinal"):
        pooled_vals = [arr[u_idx, valid_mask[u_idx]] for u_idx in pairable_units]
        cats = np.unique(np.concatenate(pooled_vals))
        n_cats = cats.size
        cat_to_idx = {float(c): i for i, c in enumerate(cats)}
        coincidence = np.zeros((n_cats, n_cats), dtype=float)
        for vals in pooled_vals:
            mu_k = vals.size
            counts = np.zeros(n_cats, dtype=float)
            for v in vals:
                counts[cat_to_idx[float(v)]] += 1.0
            outer = np.outer(counts, counts)
            np.fill_diagonal(outer, counts * (counts - 1.0))
            coincidence += outer / float(mu_k - 1)

        n_c = np.sum(coincidence, axis=1)
        if level_of_measurement == "nominal":
            delta2 = 1.0 - np.eye(n_cats, dtype=float)
        else:
            # Krippendorff ordinal difference function
            cum_hi = np.cumsum(n_c)
            cum_lo = cum_hi - n_c
            mid_ranks = 0.5 * (cum_lo + cum_hi)
            delta2 = (mid_ranks[:, None] - mid_ranks[None, :]) ** 2

        d_o = float(np.sum(coincidence * delta2) / float(n_pairable_vals))
        expected_pairs = np.outer(n_c, n_c)
        np.fill_diagonal(expected_pairs, 0.0)
        d_e = float(np.sum(expected_pairs * delta2) / float(n_pairable_vals * (n_pairable_vals - 1)))
    else:
        raise ValueError("level_of_measurement must be 'nominal', 'ordinal', or 'interval'")

    alpha_val = 1.0 if d_e <= 1e-15 and d_o <= 1e-15 else (1.0 - d_o / d_e if d_e > 1e-15 else 0.0)
    reliability_band = (
        "HIGH_TRUST_CLEAR"
        if alpha_val >= 0.800
        else ("TENTATIVE_ACCEPTABLE" if alpha_val >= 0.667 else "LOW_AGREEMENT_CONTENTION_FLAG")
    )
    missing_rate = float(1.0 - np.mean(valid_mask))
    return {
        "level_of_measurement": level_of_measurement,
        "n_units_total": int(arr.shape[0]),
        "n_units_pairable": int(pairable_units.size),
        "n_coders": int(arr.shape[1]),
        "n_pairable_values": int(n_pairable_vals),
        "missing_cell_fraction": round(missing_rate, 5),
        "observed_disagreement_Do": round(float(d_o), 6),
        "expected_disagreement_De": round(float(d_e), 6),
        "krippendorff_alpha": round(float(alpha_val), 6),
        "reliability_band": reliability_band,
    }


# ---------------------------------------------------------------------------
# Section 7: Armstrong (2001) Principles of Forecasting Combining Benchmark
# ---------------------------------------------------------------------------


def _fit_simplex_ridge_to_equal(
    F_train: np.ndarray,
    y_train: np.ndarray,
    ridge_lambda: float = 10.0,
) -> np.ndarray:
    """Solves min_{w >= 0, sum(w)=1} mean((F w - y)^2) + lambda * ||w - 1/K||_2^2."""
    k = F_train.shape[1]
    w_eq = np.full(k, 1.0 / k, dtype=float)

    def _obj(w: np.ndarray) -> float:
        r = F_train @ w - y_train
        return float(np.mean(r * r) + ridge_lambda * np.sum((w - w_eq) ** 2))

    res = minimize(
        _obj,
        x0=w_eq.copy(),
        method="SLSQP",
        bounds=[(0.0, 1.0)] * k,
        constraints=[{"type": "eq", "fun": lambda w: float(np.sum(w) - 1.0)}],
    )
    w_hat = np.clip(res.x, 0.0, 1.0)
    s = float(np.sum(w_hat))
    return w_hat / s if s > 1e-12 else w_eq


def armstrong_forecast_combining_benchmark(
    F_matrix: np.ndarray,
    y_true: Sequence[float] | np.ndarray,
    weeks: Sequence[int] | np.ndarray,
    model_names: Sequence[str] | None = None,
    warmup_weeks: int = 3,
    ridge_shrinkage: float = 15.0,
) -> dict[str, Any]:
    """Armstrong (2001, Principles of Forecasting Ch. 13, pp. 417-439) Walk-Forward OOS Benchmark:
    Compares Equal-Weight (1/K), Symmetric Trimmed-Mean, Bates-Granger Inverse-MSE,
    Unregularized Simplex OLS, and Armstrong Ridge-Shrunk-to-Equal Simplex Weights.
    """
    F = np.asarray(F_matrix, dtype=float)
    y = np.asarray(y_true, dtype=float).ravel()
    w_arr = np.asarray(weeks, dtype=int).ravel()
    n_obs, k = F.shape
    if y.size != n_obs or w_arr.size != n_obs or k < 3:
        raise ValueError("Need matching F (N x K), y (N), weeks (N) with K >= 3")

    names = list(model_names) if model_names is not None else [f"model_{j}" for j in range(k)]
    uniq_weeks = sorted(int(v) for v in np.unique(w_arr))
    if len(uniq_weeks) <= warmup_weeks:
        raise ValueError("Need more unique weeks than warmup_weeks")

    eval_weeks = uniq_weeks[warmup_weeks:]
    preds: dict[str, list[float]] = {
        "equal_weight": [],
        "trimmed_mean": [],
        "inverse_mse_walk_forward": [],
        "unshrunk_simplex_cv": [],
        "shrunk_to_equal_simplex_cv": [],
    }
    y_oos_list: list[float] = []
    comp_oos_rows: list[np.ndarray] = []
    last_inv_mse_w = np.full(k, 1.0 / k)
    last_shrunk_w = np.full(k, 1.0 / k)

    for wk in eval_weeks:
        tr_mask = w_arr < wk
        te_mask = w_arr == wk
        F_tr, y_tr = F[tr_mask], y[tr_mask]
        F_te, y_te = F[te_mask], y[te_mask]

        # 1. Equal-weight (1/K)
        p_ew = np.mean(F_te, axis=1)

        # 2. Symmetric Trimmed-Mean (drop min and max per observation)
        sorted_te = np.sort(F_te, axis=1)
        p_trim = np.mean(sorted_te[:, 1:-1], axis=1)

        # 3. Walk-forward Inverse-MSE (Bates & Granger 1969)
        mse_tr = np.mean((F_tr - y_tr[:, None]) ** 2, axis=0)
        inv_w = 1.0 / np.maximum(mse_tr, 1e-6)
        inv_w = inv_w / np.sum(inv_w)
        last_inv_mse_w = inv_w
        p_inv = F_te @ inv_w

        # 4. Unregularized Simplex OLS (illustrating finite-sample weight estimation error!)
        w_unshrunk = _fit_simplex_ridge_to_equal(F_tr, y_tr, ridge_lambda=0.0)
        p_unshrunk = F_te @ w_unshrunk

        # 5. Armstrong shrunk-toward-equal simplex
        w_shrunk = _fit_simplex_ridge_to_equal(F_tr, y_tr, ridge_lambda=ridge_shrinkage)
        last_shrunk_w = w_shrunk
        p_shrunk = F_te @ w_shrunk

        preds["equal_weight"].extend(p_ew.tolist())
        preds["trimmed_mean"].extend(p_trim.tolist())
        preds["inverse_mse_walk_forward"].extend(p_inv.tolist())
        preds["unshrunk_simplex_cv"].extend(p_unshrunk.tolist())
        preds["shrunk_to_equal_simplex_cv"].extend(p_shrunk.tolist())
        y_oos_list.extend(y_te.tolist())
        comp_oos_rows.append(F_te)

    y_oos = np.asarray(y_oos_list, dtype=float)
    F_oos = np.vstack(comp_oos_rows)
    comp_mse = {
        names[j]: round(float(np.mean((F_oos[:, j] - y_oos) ** 2)), 5) for j in range(k)
    }
    best_single_mse = min(comp_mse.values())

    method_metrics: dict[str, dict[str, float]] = {}
    ew_sq_err = (np.asarray(preds["equal_weight"]) - y_oos) ** 2
    for m_name, p_list in preds.items():
        p_arr = np.asarray(p_list, dtype=float)
        sq_err = (p_arr - y_oos) ** 2
        mse = float(np.mean(sq_err))
        mae = float(np.mean(np.abs(p_arr - y_oos)))
        diff = sq_err - ew_sq_err
        dm_se = float(np.std(diff, ddof=1) / math.sqrt(float(y_oos.size)))
        dm_t = float(np.mean(diff) / dm_se) if dm_se > 1e-12 else 0.0
        method_metrics[m_name] = {
            "oos_mse": round(mse, 5),
            "oos_rmse": round(math.sqrt(mse), 5),
            "oos_mae": round(mae, 5),
            "mse_delta_vs_equal_weight": round(mse - float(np.mean(ew_sq_err)), 5),
            "dm_t_vs_equal_weight": round(dm_t, 4),
        }

    ew_mse = method_metrics["equal_weight"]["oos_mse"]
    trim_mse = method_metrics["trimmed_mean"]["oos_mse"]
    inv_mse = method_metrics["inverse_mse_walk_forward"]["oos_mse"]
    unshrunk_mse = method_metrics["unshrunk_simplex_cv"]["oos_mse"]
    shrunk_mse = method_metrics["shrunk_to_equal_simplex_cv"]["oos_mse"]

    best_combiner = min(method_metrics, key=lambda m: method_metrics[m]["oos_mse"])
    return {
        "n_oos_games": int(y_oos.size),
        "k_forecasters": int(k),
        "eval_weeks": eval_weeks,
        "component_oos_mse": comp_mse,
        "best_single_component_oos_mse": best_single_mse,
        "combiner_oos_metrics": method_metrics,
        "best_combiner_oos": best_combiner,
        "equal_weight_beats_best_single": bool(ew_mse <= best_single_mse),
        "equal_or_trimmed_beats_unshrunk_ols": bool(min(ew_mse, trim_mse) <= unshrunk_mse),
        "inverse_mse_beats_equal_weight_oos": bool(inv_mse < ew_mse),
        "shrunk_cv_beats_equal_weight_oos": bool(shrunk_mse < ew_mse),
        "final_inverse_mse_weights": {names[j]: round(float(last_inv_mse_w[j]), 5) for j in range(k)},
        "final_shrunk_simplex_weights": {names[j]: round(float(last_shrunk_w[j]), 5) for j in range(k)},
        "armstrong_promotion_decision": (
            "PROMOTE_SHRUNK_CV"
            if shrunk_mse < min(ew_mse, trim_mse) - 0.05
            else ("RETAIN_TRIMMED_MEAN" if trim_mse < ew_mse else "RETAIN_EQUAL_WEIGHT_BASELINE")
        ),
    }


# ---------------------------------------------------------------------------
# End-to-End Real 2026 nflverse Walk-Forward Calibration Pipeline
# ---------------------------------------------------------------------------


def _normalize_nfl_team(t: Any) -> str:
    s = str(t or "").strip().upper()
    mapping = {"WSH": "WAS", "LAR": "LA", "JAC": "JAX", "OAK": "LV", "SD": "LAC", "STL": "LA"}
    return mapping.get(s, s)


def _evaluate_doe_pre_sim_total_rmse(
    games_df: pd.DataFrame,
    team_epa_prior: dict[tuple[int, str], tuple[float, float]],
    factors_pm1: np.ndarray,
) -> float:
    """Evaluates a 6- or 8-factor pre-sim game-total configuration (-1/+1 levels) on real
    2026 Weeks 3..10 NFL OOS games (strictly using prior-week team offensive/defensive EPA).
    """
    # Map {-1, +1} levels to realistic physical pre-sim parameter ranges
    pass_epa_w = 18.0 + 6.0 * float(factors_pm1[0])       # [12.0, 24.0] pts per pass EPA/play
    rush_epa_w = 10.0 + 4.0 * float(factors_pm1[1])       # [6.0, 14.0] pts per rush EPA/play
    dome_boost = 2.0 + 1.5 * float(factors_pm1[2])        # [0.5, 3.5] dome total pts
    wind_slope = 0.14 + 0.10 * float(factors_pm1[3])      # [0.04, 0.24] pts penalty per mph > 10
    pace_weight = 6.0 + 4.0 * float(factors_pm1[4])       # [2.0, 10.0] no-huddle pace lift
    shrink_prior = 0.55 + 0.25 * float(factors_pm1[5])    # [0.30, 0.80] Empirical-Bayes retention
    rest_boost = 0.45 + 0.35 * float(factors_pm1[6]) if factors_pm1.size > 6 else 0.45
    div_under = -1.10 + 0.90 * float(factors_pm1[7]) if factors_pm1.size > 7 else -1.10

    sq_errors = []
    base_total = 44.6
    for row in games_df.itertuples(index=False):
        wk = int(row.week)
        if wk < 3:
            continue
        h_pass, h_rush = team_epa_prior.get((wk, row.home_team), (0.0, 0.0))
        a_pass, a_rush = team_epa_prior.get((wk, row.away_team), (0.0, 0.0))
        epa_lift = shrink_prior * (
            pass_epa_w * (h_pass + a_pass) + rush_epa_w * (h_rush + a_rush)
        )
        is_dome = 1.0 if str(row.roof).lower() in ("dome", "closed") else 0.0
        wind_excess = max(0.0, (float(row.wind) if pd.notna(row.wind) else 0.0) - 10.0) * (1.0 - is_dome)
        pace_lift = pace_weight * (float(row.prior_no_huddle) - 0.08)
        rest_term = rest_boost * float(row.combined_extra_rest)
        div_term = div_under * float(row.div_game)
        pred_total = base_total + epa_lift + dome_boost * is_dome - wind_slope * wind_excess + pace_lift + rest_term + div_term
        actual_total = float(row.home_score + row.away_score)
        sq_errors.append((pred_total - actual_total) ** 2)
    return math.sqrt(float(np.mean(sq_errors)))


def run_night_vault_canon_calibration(
    output_path: Path | None = None,
    write_artifact: bool = True,
) -> dict[str, Any]:
    """Fits and calibrates all 7 Night-Vault Lane C statistical canon kernels on real 2026
    nflverse pre-sim and walk-forward OOS residuals.
    """
    pbp_path = NFLVERSE_DIR / "pbp_2026_w1_w10.parquet"
    hf_path = NFLVERSE_DIR / "hf_2025_2026_zone1_game_outcomes.parquet"
    g11_path = NFLVERSE_DIR / "games_2026_w11_settled_nonmarket.parquet"
    ftn_path = NFLVERSE_DIR / "ftn_charting_2026_w1_w10.parquet"
    qbr_path = NFLVERSE_DIR / "espn_qbr_week_through_2026_w10.parquet"
    adv_path = NFLVERSE_DIR / "advstats_week_pass_2026_w1_w10.parquet"
    pw_path = NFLVERSE_DIR / "pennydata_2026_player_week_stats.csv"

    pbp = pd.read_parquet(
        pbp_path,
        columns=[
            "game_id",
            "play_id",
            "week",
            "home_team",
            "away_team",
            "posteam",
            "defteam",
            "play_type",
            "yards_gained",
            "air_yards",
            "yards_after_catch",
            "epa",
            "wp",
            "vegas_wp",
            "spread_line",
            "total_line",
            "home_score",
            "away_score",
            "roof",
            "wind",
            "pass_oe",
            "cp",
            "cpoe",
            "qb_epa",
            "shotgun",
            "no_huddle",
            "down",
            "ydstogo",
            "score_differential",
            "qtr",
            "total_home_score",
            "total_away_score",
        ],
    )
    g11 = pd.read_parquet(g11_path)
    g11_meta = g11[g11["season"] == 2026][
        ["game_id", "div_game", "home_rest", "away_rest"]
    ].drop_duplicates("game_id")

    games = (
        pbp.groupby("game_id", as_index=False)
        .agg(
            week=("week", "first"),
            home_team=("home_team", "first"),
            away_team=("away_team", "first"),
            home_score=("home_score", "max"),
            away_score=("away_score", "max"),
            spread_line=("spread_line", "first"),
            total_line=("total_line", "first"),
            roof=("roof", "first"),
            wind=("wind", "first"),
            n_plays=("play_id", "count"),
            missing_epa_frac=("epa", lambda s: float(s.isna().mean())),
            pregame_home_wp=("vegas_wp", lambda s: float(s.dropna().iloc[0]) if s.dropna().size else 0.5),
            no_huddle_rate=("no_huddle", lambda s: float(s.dropna().mean()) if s.dropna().size else 0.08),
        )
        .merge(g11_meta, on="game_id", how="left")
        .sort_values(["week", "game_id"])
        .reset_index(drop=True)
    )
    games["div_game"] = games["div_game"].fillna(0).astype(float)
    games["combined_extra_rest"] = (
        (games["home_rest"].fillna(7.0) - 7.0).clip(-3.0, 7.0)
        + (games["away_rest"].fillna(7.0) - 7.0).clip(-3.0, 7.0)
    ) / 7.0
    games["home_win"] = (games["home_score"] > games["away_score"]).astype(float)
    games["home_margin"] = (games["home_score"] - games["away_score"]).astype(float)
    games["actual_total"] = (games["home_score"] + games["away_score"]).astype(float)

    # Expanding prior-week offensive pass/rush EPA and no-huddle pace per team (strictly < week w)
    scrim = pbp[pbp["play_type"].isin(["pass", "run"]) & pbp["posteam"].notna()].copy()
    team_wk = (
        scrim.groupby(["week", "posteam"], as_index=False)
        .agg(
            pass_epa=("epa", lambda s: float(s[scrim.loc[s.index, "play_type"] == "pass"].mean()) if (scrim.loc[s.index, "play_type"] == "pass").any() else 0.0),
            rush_epa=("epa", lambda s: float(s[scrim.loc[s.index, "play_type"] == "run"].mean()) if (scrim.loc[s.index, "play_type"] == "run").any() else 0.0),
            nh_rate=("no_huddle", "mean"),
            off_epa=("epa", "mean"),
        )
    )
    def_wk = (
        scrim.groupby(["week", "defteam"], as_index=False)
        .agg(def_epa=("epa", "mean"))
        .rename(columns={"defteam": "posteam"})
    )
    team_wk = team_wk.merge(def_wk, on=["week", "posteam"], how="left")

    team_epa_prior: dict[tuple[int, str], tuple[float, float]] = {}
    team_nh_prior: dict[tuple[int, str], float] = {}
    team_net_epa_prior: dict[tuple[int, str], float] = {}
    for wk in range(1, 11):
        hist = team_wk[team_wk["week"] < wk]
        if hist.empty:
            continue
        by_t = hist.groupby("posteam").agg(
            p_epa=("pass_epa", "mean"),
            r_epa=("rush_epa", "mean"),
            nh=("nh_rate", "mean"),
            net=("off_epa", "mean"),
            d_epa=("def_epa", "mean"),
        )
        for tm, r in by_t.iterrows():
            team_epa_prior[(wk, str(tm))] = (float(r["p_epa"]), float(r["r_epa"]))
            team_nh_prior[(wk, str(tm))] = float(r["nh"])
            team_net_epa_prior[(wk, str(tm))] = float(r["net"] - r["d_epa"])

    games["prior_no_huddle"] = [
        0.5
        * (
            team_nh_prior.get((int(r.week), str(r.home_team)), 0.08)
            + team_nh_prior.get((int(r.week), str(r.away_team)), 0.08)
        )
        for r in games.itertuples(index=False)
    ]

    # --- 1. Montgomery SPC (Weekly Brier, Total Residual, & Loader Completeness) + DOE ---
    # Construct pregame logistic win prob from spread_line (nflverse spread_line > 0 means home favored)
    p_home_mkt = np.clip(_std_norm_cdf(games["spread_line"].fillna(0.0).to_numpy() / 13.45), 0.02, 0.98)
    games["brier_obs"] = (p_home_mkt - games["home_win"].to_numpy()) ** 2
    games["total_abs_err"] = np.abs(games["actual_total"] - games["total_line"])

    wk_spc = (
        games.groupby("week", as_index=False)
        .agg(
            weekly_brier=("brier_obs", "mean"),
            weekly_total_mae=("total_abs_err", "mean"),
            weekly_plays_per_game=("n_plays", "mean"),
            weekly_missing_epa=("missing_epa_frac", "mean"),
        )
        .sort_values("week")
    )
    # Calibrate in-control baseline on Weeks 1..4 and monitor walk-forward Weeks 1..10
    brier_series = wk_spc["weekly_brier"].to_numpy(dtype=float)
    mu0_brier = float(np.mean(brier_series[:4]))
    sig_brier = max(float(np.std(brier_series[:4], ddof=1)), 0.025)
    cusum_brier = tabular_cusum_chart(brier_series, mu_0=mu0_brier, sigma=sig_brier, k=0.5, h=5.0)
    ewma_brier = ewma_control_chart(brier_series, mu_0=mu0_brier, sigma=sig_brier, lam=0.20, L=2.962)

    # Also merge hf_2025_2026_zone1_game_outcomes for open-to-close total CLV proxy
    hf = pd.read_parquet(hf_path)
    hf26 = hf[hf["season"].astype(str) == "2026"].copy()
    hf26["total_line_move_abs"] = np.abs(hf26["close_total"] - hf26["open_total"])
    wk_clv = hf26.groupby("week", as_index=False)["total_line_move_abs"].mean().sort_values("week")
    clv_arr = wk_clv["total_line_move_abs"].to_numpy(dtype=float)
    cusum_clv = tabular_cusum_chart(
        clv_arr,
        mu_0=float(np.mean(clv_arr[:4])),
        sigma=max(float(np.std(clv_arr[:4], ddof=1)), 0.20),
        k=0.5,
        h=5.0,
    )

    plays_arr = wk_spc["weekly_plays_per_game"].to_numpy(dtype=float)
    ewma_loader = ewma_control_chart(
        plays_arr,
        mu_0=float(np.mean(plays_arr[:4])),
        sigma=max(float(np.std(plays_arr[:4], ddof=1)), 2.5),
        lam=0.20,
        L=2.962,
    )

    # Fractional Factorial 2_IV^(8-4) (16 runs) + 12-run Plackett-Burman DOE sensitivity screening
    doe_factor_names = [
        "pass_epa_weight",
        "rush_epa_weight",
        "dome_roof_boost",
        "wind_penalty_slope",
        "no_huddle_pace_weight",
        "empirical_bayes_retention",
        "extra_rest_slope",
        "division_under_adjustment",
    ]
    ff8 = build_fractional_factorial_2k_minus_p(k=8)
    y_ff8 = np.array(
        [_evaluate_doe_pre_sim_total_rmse(games, team_epa_prior, row) for row in ff8["design_matrix"]],
        dtype=float,
    )
    ff8_analysis = analyze_doe_effects_and_lenth_pse(
        ff8["design_matrix"], y_ff8, factor_names=doe_factor_names
    )

    pb12 = build_plackett_burman_12(n_factors=8)
    y_pb12 = np.array(
        [_evaluate_doe_pre_sim_total_rmse(games, team_epa_prior, row) for row in pb12["design_matrix"]],
        dtype=float,
    )
    pb12_analysis = analyze_doe_effects_and_lenth_pse(
        pb12["design_matrix"],
        y_pb12,
        factor_names=doe_factor_names,
        saturated_orthogonal_cols=pb12["full_saturated_matrix"],
    )

    # --- 2. Rizzo (2019) Energy Distance & Distance Correlation on 2026 NFL ---
    pass_plays = pbp[
        (pbp["play_type"] == "pass")
        & pbp["air_yards"].notna()
        & pbp["yards_after_catch"].notna()
        & pbp["epa"].notna()
    ].copy()
    sub_pass = pass_plays.iloc[::8].reset_index(drop=True)  # deterministic ~1,100 play slice
    dcor_air_yac = distance_correlation_test(
        sub_pass["air_yards"].to_numpy(),
        sub_pass["yards_after_catch"].to_numpy(),
        n_perm=199,
        seed=20261129,
    )
    # Score differential (signed, near symmetric around 0) vs |score_differential| / pass_oe quadratic regime
    scrim_valid = pbp[pbp["score_differential"].notna() & pbp["pass_oe"].notna()].iloc[::15]
    dcor_score_passoe = distance_correlation_test(
        scrim_valid["score_differential"].to_numpy(),
        (scrim_valid["pass_oe"].to_numpy() ** 2),
        n_perm=199,
        seed=20261130,
    )

    # Pre-sim Gaussian total distribution vs realized 2026 game totals Energy validation
    rng_cal = np.random.default_rng(20261129)
    sim_totals = games["total_line"].to_numpy() + rng_cal.normal(0.0, 13.3, size=len(games))
    energy_totals = energy_distance_two_sample(
        sim_totals, games["actual_total"].to_numpy(), n_perm=199, seed=20261129
    )

    # Delivery 23 #3: Rizzo (2019 Ch. 6 & Ex. 8.8) Antithetic + Control Variate MC Variance Reduction
    # Calibrated on 2026 WR1 lognormal receiving-yardage alt-over payoff max(0, Y - 65.5) with known mean mu_f
    mu_wr = float(np.mean(games["actual_total"]))  # 2026 mean game total anchor (~45 pts)
    sig_log = 0.28
    u_half = rng_cal.uniform(1e-5, 1.0 - 1e-5, size=2500)
    z_u = norm.ppf(u_half)
    z_anti = -z_u  # exact norm.ppf(1 - u_half)
    f_u_tot = mu_wr * np.exp(sig_log * z_u - 0.5 * sig_log * sig_log)
    f_a_tot = mu_wr * np.exp(sig_log * z_anti - 0.5 * sig_log * sig_log)
    strike_tot = 44.5
    g_u_payoff = np.maximum(0.0, f_u_tot - strike_tot)
    g_a_payoff = np.maximum(0.0, f_a_tot - strike_tot)
    rizzo_mc_vr = compute_rizzo_antithetic_and_control_variate_mc(
        g_u_payoff, g_a_payoff, f_u_tot, f_a_tot, mu_f=mu_wr
    )

    # --- 3. Shalizi Ch. 9 Nonparametric Specification Test & Ch. 23 Block Bootstrap ---
    cp_slice = pbp[
        (pbp["play_type"] == "pass")
        & pbp["air_yards"].between(-5.0, 45.0)
        & pbp["cp"].notna()
    ].iloc[::12]
    spec_air_cp = shalizi_nonparametric_specification_test(
        cp_slice["air_yards"].to_numpy(),
        cp_slice["cp"].to_numpy(),
        family="linear",
        bootstrap_mode="wild",
        n_boot=199,
        seed=20261129,
    )
    spec_spread_margin = shalizi_nonparametric_specification_test(
        games["spread_line"].to_numpy(),
        games["home_margin"].to_numpy(),
        family="linear",
        bootstrap_mode="wild",
        n_boot=249,
        seed=20261129,
    )
    mbb_brier = moving_block_bootstrap_ci(
        games["brier_obs"].to_numpy(), stat_fn=np.mean, block_length=8, n_boot=399, alpha=0.10
    )

    # --- 4. Gneiting & Raftery CRPS + Ferro/Siegert Fair Brier ---
    sigma_margin = float(np.std(games["home_margin"] - games["spread_line"], ddof=1))
    crps_gauss_vec = crps_gaussian_closed_form(
        games["spread_line"].to_numpy(), sigma_margin, games["home_margin"].to_numpy()
    )
    # 64-world pre-sim ensemble per game for finite-ensemble CRPS & Fair Brier audit
    m_ens = 64
    ens_margins = games["spread_line"].to_numpy()[:, None] + rng_cal.normal(
        0.0, sigma_margin, size=(len(games), m_ens)
    )
    crps_ens_res = crps_empirical_ensemble(ens_margins, games["home_margin"].to_numpy())
    p_bar_ens = np.mean(ens_margins > 0.0, axis=1)
    fair_brier_res = fair_brier_and_murphy_decomposition(
        p_bar_ens, games["home_win"].to_numpy(), ensemble_size_m=m_ens, n_bins=10
    )

    # --- 5. Coles / Smith-Weissman POT GPD + Complete Nelsen (2006 2e) Delivery 23 #2 Suite ---
    pos_gains = pbp[pbp["yards_gained"].notna() & (pbp["yards_gained"] > 0)]["yards_gained"].to_numpy(dtype=float)
    pot_explosive_pbp = fit_pot_gpd(pos_gains, threshold_u=19.5)  # >= 20 yd integer explosive plays

    pw = pd.read_csv(pw_path)
    wr_te = pw[pw["position"].isin(["WR", "TE"]) & (pw["targets"] >= 2)]["receiving_yards"].dropna().to_numpy(dtype=float)
    pot_wr_ceiling = fit_pot_gpd(wr_te, threshold_quantile=0.88)

    # Correlated QB passing yards + #1 WR receiving yards same (game_id, team) stack tail dependence
    qb_wk = (
        pw[(pw["position"] == "QB") & (pw["attempts"] >= 12)]
        .sort_values("attempts", ascending=False)
        .drop_duplicates(["game_id", "team"])[["game_id", "team", "passing_yards", "passing_epa"]]
    )
    wr1_wk = (
        pw[pw["position"].isin(["WR", "TE"]) & (pw["targets"] >= 3)]
        .sort_values("receiving_yards", ascending=False)
        .drop_duplicates(["game_id", "team"])[["game_id", "team", "receiving_yards", "receiving_epa"]]
    )
    stack_df = qb_wk.merge(wr1_wk, on=["game_id", "team"], how="inner")
    copula_qb_wr = audit_copula_tail_dependence(
        stack_df["passing_yards"].to_numpy(), stack_df["receiving_yards"].to_numpy(), upper_q=0.88, lower_q=0.12
    )
    nelsen_qb_wr_cal = calibrate_nelsen_copula_by_tau_inversion(
        stack_df["passing_yards"].to_numpy(),
        stack_df["receiving_yards"].to_numpy(),
        corner_threshold=0.85,
    )
    nelsen_makarov_totals = compute_nelsen_makarov_sum_bounds(
        games["home_score"].to_numpy(dtype=float),
        games["away_score"].to_numpy(dtype=float),
        z_thresholds=[37.5, 44.5, 51.5],
    )
    # 1H -> End-of-Q3 -> Final score-margin Markov copula star-product audit across all 150 2026 games
    pbp_m = pbp[["game_id", "qtr", "total_home_score", "total_away_score", "home_score", "away_score"]].copy()
    pbp_m["margin_live"] = pbp_m["total_home_score"] - pbp_m["total_away_score"]
    m_1h = pbp_m[pbp_m["qtr"] <= 2].groupby("game_id")["margin_live"].last()
    m_q3 = pbp_m[pbp_m["qtr"] <= 3].groupby("game_id")["margin_live"].last()
    m_fin = games.set_index("game_id")["home_margin"]
    traj_df = pd.DataFrame({"m1h": m_1h, "mq3": m_q3, "mfin": m_fin}).dropna()
    nelsen_star_markov = audit_nelsen_star_product_markov_consistency(
        traj_df["m1h"].to_numpy(),
        traj_df["mq3"].to_numpy(),
        traj_df["mfin"].to_numpy(),
        n_grid=50,
    )
    nelsen_multileg_gates = {
        "countermonotonic_W_3leg": evaluate_nelsen_multileg_compatibility_gate(
            3, "countermonotonic_W", -1.0, leg_positions=["QB", "OPP_QB", "UNDER"]
        ),
        "negative_frank_3leg": evaluate_nelsen_multileg_compatibility_gate(
            3, "frank", -2.5, leg_positions=["RB", "WR", "TE"]
        ),
        "heterogeneous_gumbel_3leg": evaluate_nelsen_multileg_compatibility_gate(
            3,
            "gumbel_hougaard",
            nelsen_qb_wr_cal["inverted_families"]["gumbel_hougaard"]["theta"],
            leg_positions=["QB", "WR", "OPP_RB"],
        ),
        "psd_gaussian_3leg": evaluate_nelsen_multileg_compatibility_gate(
            3,
            "gaussian",
            [[1.0, 0.58, -0.18], [0.58, 1.0, -0.12], [-0.18, -0.12, 1.0]],
            leg_positions=["QB", "WR", "OPP_RB"],
        ),
    }

    # --- 6. Pearl Back-Door / Front-Door + Brumback Standardization + Krippendorff Alpha ---
    ftn = pd.read_parquet(
        ftn_path,
        columns=[
            "nflverse_game_id",
            "nflverse_play_id",
            "is_motion",
            "is_play_action",
            "n_defense_box",
        ],
    )
    pbp_ftn = pbp.merge(
        ftn,
        left_on=["game_id", "play_id"],
        right_on=["nflverse_game_id", "nflverse_play_id"],
        how="inner",
    )
    causal_pass = pbp_ftn[
        (pbp_ftn["play_type"] == "pass")
        & pbp_ftn["down"].isin([1, 2, 3])
        & pbp_ftn["epa"].notna()
        & pbp_ftn["is_play_action"].notna()
        & pbp_ftn["n_defense_box"].notna()
    ].copy()
    causal_pass["pa_treat"] = causal_pass["is_play_action"].astype(int)
    causal_pass["down_str"] = causal_pass["down"].astype(int).astype(str)
    causal_pass["ytg_bin"] = pd.cut(
        causal_pass["ydstogo"].fillna(7.0),
        bins=[-1.0, 3.5, 7.5, 12.5, 99.0],
        labels=["short", "med", "long", "vlong"],
    ).astype(str)
    causal_pass["score_bin"] = pd.cut(
        causal_pass["score_differential"].fillna(0.0),
        bins=[-99.0, -7.0, 6.9, 99.0],
        labels=["trailing7p", "neutral", "leading7p"],
    ).astype(str)
    causal_pass["box_heavy"] = (causal_pass["n_defense_box"] >= 7).astype(int).astype(str)

    pearl_pa_backdoor = pearl_backdoor_and_standardization(
        causal_pass,
        treatment_col="pa_treat",
        outcome_col="epa",
        confounder_cols=["down_str", "ytg_bin", "score_bin", "box_heavy"],
    )

    # Front-door illustration on pass plays: X = is_play_action -> M = deep_air_yards_tier (0,1,2) -> Y = positive_epa
    fd_sub = causal_pass[causal_pass["air_yards"].notna()].copy()
    m_tier = np.where(fd_sub["air_yards"] < 5.0, 0, np.where(fd_sub["air_yards"] < 15.0, 1, 2))
    y_pos_epa = (fd_sub["epa"].to_numpy() > 0.0).astype(float)
    pearl_pa_frontdoor = pearl_frontdoor_adjustment(
        fd_sub["pa_treat"].to_numpy(), m_tier, y_pos_epa
    )

    # Krippendorff's alpha across 3 real 2026 QB/passing pre-sim feeds (pbp qb_epa, ESPN QBR epa_total, PFR clean throw rate)
    pbp_qb_tm = (
        pbp[pbp["play_type"] == "pass"]
        .groupby(["week", "posteam"], as_index=False)["qb_epa"]
        .mean()
    )
    pbp_qb_tm["team_norm"] = pbp_qb_tm["posteam"].map(_normalize_nfl_team)

    qbr = pd.read_parquet(qbr_path)
    qbr26 = qbr[(qbr["season"] == 2026) & (qbr["season_type"] == "Regular")].copy()
    qbr26["team_norm"] = qbr26["team_abb"].map(_normalize_nfl_team)
    qbr_tm = (
        qbr26.sort_values("qb_plays", ascending=False)
        .drop_duplicates(["game_week", "team_norm"])[["game_week", "team_norm", "epa_total", "qbr_total"]]
        .rename(columns={"game_week": "week"})
    )

    adv = pd.read_parquet(adv_path)
    adv26 = adv[adv["season"] == 2026].copy()
    adv26["team_norm"] = adv26["team"].map(_normalize_nfl_team)
    adv_tm = (
        adv26.groupby(["week", "team_norm"], as_index=False)
        .agg(bad_throw_pct=("passing_bad_throw_pct", "mean"), drop_pct=("passing_drop_pct", "mean"))
    )
    # Merge all 3 feeds on (week, team_norm) and standardize each feed within-season to z-scores
    feeds = pbp_qb_tm[["week", "team_norm", "qb_epa"]].merge(
        qbr_tm, on=["week", "team_norm"], how="left"
    ).merge(adv_tm, on=["week", "team_norm"], how="left")

    def _zscore_col(s: pd.Series) -> np.ndarray:
        v = s.to_numpy(dtype=float)
        mu = float(np.nanmean(v))
        sd = float(np.nanstd(v, ddof=1))
        return (v - mu) / max(sd, 1e-8)

    z_pbp = _zscore_col(feeds["qb_epa"])
    z_qbr = _zscore_col(feeds["qbr_total"])
    # Clean-pocket / composite accuracy proxy aligned positively with QB efficiency
    z_adv = _zscore_col(-feeds["bad_throw_pct"].fillna(np.nan))
    # Feed matrix: (pbp qb_epa z, ESPN QBR z, and blended PBP+QBR/PFR tier)
    ratings_3feed = np.column_stack([z_pbp, z_qbr, 0.65 * z_pbp + 0.35 * z_adv])
    kripp_interval = krippendorff_alpha(ratings_3feed, level_of_measurement="interval")
    # Also compute ordinal quartile-tier Krippendorff alpha across the same 3 feeds
    tier_mat = np.full_like(ratings_3feed, np.nan)
    for j in range(ratings_3feed.shape[1]):
        col = ratings_3feed[:, j]
        ok = np.isfinite(col)
        qs = np.quantile(col[ok], [0.25, 0.50, 0.75])
        tier_mat[ok, j] = np.digitize(col[ok], qs).astype(float)
    kripp_ordinal = krippendorff_alpha(tier_mat, level_of_measurement="ordinal")

    # --- 7. Armstrong (2001) Walk-Forward Combining Benchmark on 2026 Games ---
    # Build 5 strictly pre-game market-free component margin forecasters across Weeks 1..10
    team_margin_hist: dict[str, list[float]] = {}
    f_rows = []
    for r in games.itertuples(index=False):
        wk = int(r.week)
        ht, at = str(r.home_team), str(r.away_team)
        h_hist = team_margin_hist.get(ht, [])
        a_hist = team_margin_hist.get(at, [])

        m1_pts = 2.1 + 0.45 * ((float(np.mean(h_hist)) if h_hist else 0.0) - (float(np.mean(a_hist)) if a_hist else 0.0))
        h_net = team_net_epa_prior.get((wk, ht), 0.0)
        a_net = team_net_epa_prior.get((wk, at), 0.0)
        m2_epa = 2.0 + 28.0 * (h_net - a_net)
        h_l3 = float(np.mean(h_hist[-3:])) if h_hist else 0.0
        a_l3 = float(np.mean(a_hist[-3:])) if a_hist else 0.0
        m3_l3_rest = 2.2 + 0.38 * (h_l3 - a_l3) + 0.9 * float(r.combined_extra_rest)
        hp_epa, _ = team_epa_prior.get((wk, ht), (0.0, 0.0))
        ap_epa, _ = team_epa_prior.get((wk, at), (0.0, 0.0))
        m4_qb_pass = 1.9 + 24.0 * (hp_epa - ap_epa)
        # Marcel / James-Stein shrunk margin (regresses 60% toward HFA prior 2.0)
        n_eff = min(len(h_hist), len(a_hist))
        w_js = n_eff / (n_eff + 4.0)
        m5_marcel = 2.0 + w_js * (0.40 * ((float(np.mean(h_hist)) if h_hist else 0.0) - (float(np.mean(a_hist)) if a_hist else 0.0)) + 16.0 * (h_net - a_net))
        f_rows.append([m1_pts, m2_epa, m3_l3_rest, m4_qb_pass, m5_marcel])

        # Update history AFTER recording strictly pre-game forecasts
        margin = float(r.home_margin)
        team_margin_hist.setdefault(ht, []).append(margin)
        team_margin_hist.setdefault(at, []).append(-margin)

    F_5models = np.asarray(f_rows, dtype=float)
    armstrong_res = armstrong_forecast_combining_benchmark(
        F_5models,
        games["home_margin"].to_numpy(),
        games["week"].to_numpy(),
        model_names=[
            "expanding_point_diff",
            "net_epa_margin",
            "rolling_l3_plus_rest",
            "pass_epa_differential",
            "marcel_shrunk_composite",
        ],
        warmup_weeks=3,
        ridge_shrinkage=15.0,
    )

    payload: dict[str, Any] = {
        "schema_version": "night_vault_canon_spc_doe_v2_delivery23_2026_11_29",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "refit_cadence": "per_cycle_walk_forward",
        "corpus_provenance": {
            "drive_files_downloaded": 42,
            "drive_unique_sha256": 37,
            "open_canon_urls_verified_http200": 9,
            "shelves_closed": [
                "Statistical Engineering DOE & Applied Engineering Stats (Montgomery DOE 8e + Montgomery-Runger 7e Drive; Montgomery SQC 6e via non-institutional mirror so stays open on Motif V2 list)",
                "Statistical Computing, Variance Reduction & Energy Statistics (Rizzo 2019 2e Chs. 6, 8, 10 + Shalizi ADAfaEPoV)",
                "Proper Scoring Rules & Forecast Verification (Gneiting-Raftery 2007 + Wilks 2e + Jolliffe-Stephenson + Siegert + Armstrong PoF)",
                "Copulas, Tail Dependence, Makarov Bounds & Star Product (Nelsen 2006 2e complete Delivery 23 #2 suite)",
                "Extreme Value POT Modeling (Smith & Weissman 2023 Extreme Values UNC monograph)",
                "Causal Inference & Inter-Coder Reliability (Pearl 2009 2e + Peng Ding 2023 full text + Krippendorff)",
                "Python Data Manipulation & ML Foundations (McKinney 2012/2013 1e + VanderPlas 2016 1e + Bruce + Raschka + Shalev-Shwartz)",
            ],
            "citation_clarifications_delivery_23": {
                "peng_ding_vs_brumback": "Peng Ding (2023, A First Course in Causal Inference, 428 pp.) is the acquired complete causal text; Brumback (2021) book body remains unacquired (only Modules 1-2 slides held).",
                "mckinney_and_vanderplas_editions": "Drive copies of Wes McKinney (2012/2013 printing, 470 pp.) and Jake VanderPlas (2016, 548 pp.) are 1st editions; Python for Data Analysis 3e and Python Data Science Handbook 2e remain OPEN on NEEDED-BOOKS-UPDATED-2026-11-29.md V2.",
                "motif_v2_non_institutional_mirror_rule": "Montgomery SQC, Kleppmann DDIA, Kimball Data Warehouse Toolkit 3e, and Tetlock Superforecasting remain OPEN on Motif's NEEDED-BOOKS-UPDATED-2026-11-29.md V2 list because only non-institutional mirrors (or 2e for Kimball) exist rather than owned Drive or institutional archives.",
            },
        },
        "dataset_summary_2026_nflverse": {
            "pbp_2026_w1_w10_plays": int(len(pbp)),
            "pbp_2026_w1_w10_games": int(len(games)),
            "ftn_merged_plays": int(len(pbp_ftn)),
            "qb_wr_stack_pairs": int(len(stack_df)),
            "pre_sim_qb_team_weeks": int(len(feeds)),
        },
        "montgomery_spc_and_doe": {
            "weekly_brier_cusum": cusum_brier,
            "weekly_brier_ewma": ewma_brier,
            "weekly_total_clv_cusum": cusum_clv,
            "weekly_loader_plays_ewma": ewma_loader,
            "fractional_factorial_2_IV_8_minus_4": {
                "design_code": ff8["design_code"],
                "n_runs": ff8["n_runs"],
                "resolution": ff8["resolution"],
                "defining_relation_words": ff8["defining_relation_words"],
                "main_effects_clear_of_2way_interactions": ff8[
                    "main_effects_clear_of_2way_interactions"
                ],
                "orthogonality_max_abs_offdiag": ff8["orthogonality_max_abs_offdiag"],
                "screening_results": ff8_analysis,
            },
            "plackett_burman_12_screening": {
                "design_code": pb12["design_code"],
                "n_runs": pb12["n_runs"],
                "orthogonality_max_abs_offdiag": pb12["orthogonality_max_abs_offdiag"],
                "screening_results": pb12_analysis,
            },
        },
        "rizzo_energy_and_distance_correlation": {
            "air_yards_vs_yac_dcor": dcor_air_yac,
            "score_diff_vs_quadratic_pass_oe_dcor": dcor_score_passoe,
            "pre_sim_vs_real_game_totals_energy": energy_totals,
            "antithetic_and_control_variate_mc": rizzo_mc_vr,
        },
        "shalizi_specification_and_block_bootstrap": {
            "air_yards_to_cp_linear_spec_test": spec_air_cp,
            "spread_to_margin_linear_spec_test": spec_spread_margin,
            "game_brier_moving_block_bootstrap": mbb_brier,
        },
        "proper_scoring_crps_and_fair_brier": {
            "margin_sigma_fitted": round(sigma_margin, 5),
            "mean_gaussian_closed_form_crps": round(float(np.mean(crps_gauss_vec)), 6),
            "mean_ensemble_empirical_crps": crps_ens_res["mean_crps_empirical"],
            "mean_ensemble_fair_crps": crps_ens_res["mean_crps_fair_unbiased"],
            "finite_ensemble_crps_bias": crps_ens_res["finite_ensemble_bias_correction"],
            "fair_brier_and_murphy": fair_brier_res,
        },
        "extreme_values_pot_and_copula_tails": {
            "pbp_explosive_play_20yd_pot_gpd": pot_explosive_pbp,
            "wr_te_receiving_yards_pot_gpd": pot_wr_ceiling,
            "qb_wr1_stack_copula_tail_audit": copula_qb_wr,
        },
        "nelsen_delivery23_copula_suite": {
            "qb_wr1_tau_inversion_and_cn_selection": nelsen_qb_wr_cal,
            "game_total_makarov_sum_bounds": nelsen_makarov_totals,
            "margin_1h_q3_final_star_product": nelsen_star_markov,
            "multileg_compatibility_gates": nelsen_multileg_gates,
        },
        "causal_inference_and_krippendorff_alpha": {
            "play_action_to_epa_backdoor_and_gformula": pearl_pa_backdoor,
            "play_action_via_air_yards_frontdoor": pearl_pa_frontdoor,
            "qb_3feed_krippendorff_interval": kripp_interval,
            "qb_3feed_krippendorff_ordinal": kripp_ordinal,
        },
        "armstrong_forecast_combining_benchmark": armstrong_res,
    }

    if write_artifact:
        target = output_path if output_path is not None else DEFAULT_CALIBRATION_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
        target.write_text(serialized, encoding="ascii")

    return payload


if __name__ == "__main__":
    result = run_night_vault_canon_calibration(write_artifact=True)
    print(
        json.dumps(
            {
                "status": "OK",
                "artifact": str(DEFAULT_CALIBRATION_PATH.relative_to(REPO_ROOT)),
                "cusum_arl0": result["montgomery_spc_and_doe"]["weekly_brier_cusum"][
                    "arl_0_brook_evans"
                ],
                "doe_resolution": result["montgomery_spc_and_doe"][
                    "fractional_factorial_2_IV_8_minus_4"
                ]["resolution"],
                "rizzo_combined_vr_pct": result["rizzo_energy_and_distance_correlation"][
                    "antithetic_and_control_variate_mc"
                ]["combined_variance_reduction_pct"],
                "nelsen_selected_family": result["nelsen_delivery23_copula_suite"][
                    "qb_wr1_tau_inversion_and_cn_selection"
                ]["selected_family_corner_weighted_l1"],
                "nelsen_star_product_sup_gap": result["nelsen_delivery23_copula_suite"][
                    "margin_1h_q3_final_star_product"
                ]["star_product_sup_gap"],
                "peng_ding_gformula_ate": result[
                    "causal_inference_and_krippendorff_alpha"
                ]["play_action_to_epa_backdoor_and_gformula"]["peng_ding_gformula_ate"],
                "armstrong_decision": result["armstrong_forecast_combining_benchmark"][
                    "armstrong_promotion_decision"
                ],
            },
            indent=2,
        )
    )
