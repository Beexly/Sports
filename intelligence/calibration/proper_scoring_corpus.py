"""Corpus-backed proper scoring, calibration decomposition, CRPS/RPS, and adaptive conformal verification library.

Implemented directly from verified mathematical specifications in Garrett's Downloads PDF corpus:
  - `rbrier.pdf`: Spiegelhalter (1986) Z-test & Sanders/Murphy Brier decomposition.
  - `revision2.pdf` (Siegert): Finite-sample unbiased Reliability / Resolution / Uncertainty decomposition.
  - `proper.pdf` (Merkle & Flores): Paired proper-score differential tests + normal-theory CI.
  - `Poster-2016-Ruiz.pdf`: Exact O(M log M) empirical CRPS over forecast ensemble vectors.
  - `ForecastVerification.pdf`: Ranked Probability Score (RPS) for ordered discrete outcomes.
  - `2605.03789v1.pdf` (Manokhin): CSP-Adaptive recency-weighted conformal residual quantiles.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Sequence

import numpy as np


def _norm_cdf_two_sided_p(z_abs: float) -> float:
    return float(math.erfc(abs(z_abs) / math.sqrt(2.0)))


def _norm_z_for_alpha(alpha: float) -> float:
    # Standard two-sided 95% z=1.959964, 90% z=1.644854, 99% z=2.575829; smooth bisection otherwise
    target = 1.0 - alpha / 2.0
    lo, hi = 0.0, 8.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if 0.5 * (1.0 + math.erf(mid / math.sqrt(2.0))) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def spiegelhalter_z_test(probs: Sequence[float] | np.ndarray, ys: Sequence[float] | np.ndarray) -> Dict[str, Any]:
    """Spiegelhalter (1986) proper Brier calibration Z-test (`rbrier.pdf`)."""
    p = np.clip(np.asarray(probs, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    y = np.asarray(ys, dtype=np.float64)
    n = int(len(p))
    if n == 0 or len(y) != n:
        return {"n": 0, "brier": None, "expected_brier": None, "z_score": None, "p_value": None, "calibrated": False}

    brier = float(np.mean((p - y) ** 2))
    expected_brier = float(np.mean(p * (1.0 - p)))
    denom_var = float(np.sum(p * (1.0 - p) * ((1.0 - 2.0 * p) ** 2))) / max(1, n * n)
    se = math.sqrt(max(1e-12, denom_var))
    z_score = (brier - expected_brier) / se
    p_value = _norm_cdf_two_sided_p(abs(z_score))
    return {
        "n": n,
        "brier": round(brier, 6),
        "expected_brier": round(expected_brier, 6),
        "se": round(se, 6),
        "z_score": round(float(z_score), 4),
        "p_value": round(p_value, 6),
        "calibrated_05": bool(p_value >= 0.05),
    }


def siegert_brier_decomposition(
    probs: Sequence[float] | np.ndarray,
    ys: Sequence[float] | np.ndarray,
    *,
    n_bins: int = 10,
    baseline_probs: Sequence[float] | np.ndarray | None = None,
) -> Dict[str, Any]:
    """Sanders/Murphy + Siegert finite-sample unbiased Brier decomposition (`revision2.pdf`, `rbrier.pdf`)."""
    p = np.clip(np.asarray(probs, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    y = np.asarray(ys, dtype=np.float64)
    n = int(len(p))
    if n < 2 or len(y) != n:
        return {"n": n, "status": "INSUFFICIENT_SAMPLES"}

    o_bar = float(np.mean(y))
    unc = o_bar * (1.0 - o_bar)
    unc_unbiased = (n / max(1, n - 1)) * unc

    edges = np.linspace(0.0, 1.0, n_bins + 1)
    rel = 0.0
    res = 0.0
    rel_bias = 0.0
    res_bias = 0.0

    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        mask = (p >= lo) & (p <= hi if i == n_bins - 1 else p < hi)
        nk = int(np.sum(mask))
        if nk == 0:
            continue
        pk = float(np.mean(p[mask]))
        ok = float(np.mean(y[mask]))
        rel += (nk / n) * ((ok - pk) ** 2)
        res += (nk / n) * ((ok - o_bar) ** 2)
        # Siegert within-bin variance bias terms
        if nk > 1:
            bin_var = (nk / (nk - 1)) * ok * (1.0 - ok)
        else:
            bin_var = o_bar * (1.0 - o_bar)
        rel_bias += (nk / (n * n)) * bin_var
        res_bias += ((n - nk) / (n * n)) * bin_var

    # Standard decomposition: Brier = within_bin_p + REL - RES + UNC
    brier = float(np.mean((p - y) ** 2))
    rel_unbiased = max(0.0, rel - rel_bias)
    res_unbiased = max(0.0, res - res_bias)

    if baseline_probs is not None:
        pb = np.clip(np.asarray(baseline_probs, dtype=np.float64), 1e-6, 1.0 - 1e-6)
        brier_ref = float(np.mean((pb - y) ** 2))
    else:
        brier_ref = unc
    bss = 1.0 - (brier / max(1e-9, brier_ref))

    return {
        "n": n,
        "brier": round(brier, 6),
        "reliability": round(rel, 6),
        "resolution": round(res, 6),
        "uncertainty": round(unc, 6),
        "reliability_unbiased": round(rel_unbiased, 6),
        "resolution_unbiased": round(res_unbiased, 6),
        "uncertainty_unbiased": round(unc_unbiased, 6),
        "reference_brier": round(brier_ref, 6),
        "brier_skill_score": round(bss, 6),
    }


def merkle_flores_paired_score_ci(
    p_model: Sequence[float] | np.ndarray,
    p_base: Sequence[float] | np.ndarray,
    ys: Sequence[float] | np.ndarray,
    *,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """Merkle & Flores paired proper-score comparison with two-sided CI (`proper.pdf`)."""
    pm = np.clip(np.asarray(p_model, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    pb = np.clip(np.asarray(p_base, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    y = np.asarray(ys, dtype=np.float64)
    n = int(len(y))
    if n < 2 or len(pm) != n or len(pb) != n:
        return {"n": n, "status": "INSUFFICIENT_SAMPLES"}

    b_m = (pm - y) ** 2
    b_b = (pb - y) ** 2
    d_brier = b_b - b_m  # positive => model has LOWER (better) Brier than baseline

    ll_m = -(y * np.log(pm) + (1.0 - y) * np.log(1.0 - pm))
    ll_b = -(y * np.log(pb) + (1.0 - y) * np.log(1.0 - pb))
    d_ll = ll_b - ll_m  # positive => model has LOWER (better) LogLoss

    z = _norm_z_for_alpha(alpha)

    def _summarize(diff: np.ndarray) -> Dict[str, float]:
        mean_d = float(np.mean(diff))
        sd_d = float(np.std(diff, ddof=1))
        se_d = sd_d / math.sqrt(n)
        z_stat = mean_d / max(1e-12, se_d)
        pval = _norm_cdf_two_sided_p(abs(z_stat))
        return {
            "mean": round(mean_d, 6),
            "se": round(se_d, 6),
            "ci_low": round(mean_d - z * se_d, 6),
            "ci_high": round(mean_d + z * se_d, 6),
            "z_stat": round(z_stat, 4),
            "p_value": round(pval, 6),
        }

    b_sum = _summarize(d_brier)
    ll_sum = _summarize(d_ll)
    return {
        "n": n,
        "alpha": alpha,
        "delta_brier_improvement": b_sum,
        "delta_logloss_improvement": ll_sum,
        "statistically_better_brier": bool(b_sum["ci_low"] > 0.0),
        "statistically_better_logloss": bool(ll_sum["ci_low"] > 0.0),
    }


def empirical_crps(
    samples_2d: Sequence[Sequence[float]] | np.ndarray,
    observed_1d: Sequence[float] | np.ndarray,
) -> Dict[str, Any]:
    """Vectorized O(M log M) empirical CRPS via sorted order-statistic identity (`Poster-2016-Ruiz.pdf`).

    CRPS(F_ens, y) = (1/M) * sum |x_i - y| - (1/(2 M^2)) * sum_{i,j} |x_i - x_j|.
    Using sorted samples x_(0) <= ... <= x_(M-1):
      sum_{i,j} |x_i - x_j| = 2 * sum_{i=0}^{M-1} (2*i - M + 1) * x_(i).
    """
    ens = np.asarray(samples_2d, dtype=np.float64)
    obs = np.asarray(observed_1d, dtype=np.float64)
    if ens.ndim == 1:
        ens = ens.reshape(1, -1)
    n_events, m = ens.shape
    if n_events == 0 or m == 0 or len(obs) != n_events:
        return {"n_events": int(n_events), "m_samples": int(m), "crps_mean": None}

    term1 = np.mean(np.abs(ens - obs[:, None]), axis=1)
    ens_sorted = np.sort(ens, axis=1)
    weights = (2.0 * np.arange(m, dtype=np.float64) - m + 1.0)
    pair_sum = np.sum(ens_sorted * weights[None, :], axis=1)
    term2 = pair_sum / (m * m)
    crps_vec = np.maximum(0.0, term1 - term2)
    return {
        "n_events": int(n_events),
        "m_samples": int(m),
        "crps_mean": round(float(np.mean(crps_vec)), 6),
        "crps_median": round(float(np.median(crps_vec)), 6),
    }


def ranked_probability_score(
    pred_probs_2d: Sequence[Sequence[float]] | np.ndarray,
    obs_outcomes_1d: Sequence[int] | np.ndarray,
) -> Dict[str, Any]:
    """Ranked Probability Score for K ordered categories (`ForecastVerification.pdf`)."""
    probs = np.asarray(pred_probs_2d, dtype=np.float64)
    obs_idx = np.asarray(obs_outcomes_1d, dtype=np.int64)
    if probs.ndim != 2 or len(obs_idx) != probs.shape[0] or probs.shape[0] == 0:
        return {"n_events": 0, "rps_mean": None}
    n, k = probs.shape
    # Normalize rows safely
    probs = probs / np.maximum(1e-12, np.sum(probs, axis=1, keepdims=True))
    pred_cdf = np.cumsum(probs, axis=1)
    obs_onehot = np.zeros_like(probs)
    obs_onehot[np.arange(n), np.clip(obs_idx, 0, k - 1)] = 1.0
    obs_cdf = np.cumsum(obs_onehot, axis=1)
    rps_per = np.sum((pred_cdf - obs_cdf) ** 2, axis=1) / max(1, k - 1)
    return {
        "n_events": int(n),
        "k_categories": int(k),
        "rps_mean": round(float(np.mean(rps_per)), 6),
    }


def manokhin_csp_adaptive_quantile(
    residuals: Sequence[float] | np.ndarray,
    *,
    alpha: float = 0.10,
    decay: float = 0.96,
) -> Dict[str, Any]:
    """CSP-Adaptive recency-weighted conformal nonconformity quantile (`2605.03789v1.pdf`)."""
    res = np.abs(np.asarray(residuals, dtype=np.float64))
    n = int(len(res))
    if n == 0:
        return {"n": 0, "alpha": alpha, "decay": decay, "quantile": None}
    # Older residuals decay exponentially; newest observation (index n-1) gets weight 1.0
    exps = np.arange(n - 1, -1, -1, dtype=np.float64)
    weights = np.power(decay, exps)
    weights = weights / np.sum(weights)
    order = np.argsort(res)
    sorted_r = res[order]
    sorted_w = weights[order]
    cdf = np.cumsum(sorted_w)
    target = min(1.0, max(0.0, 1.0 - alpha))
    idx = int(np.searchsorted(cdf, target, side="left"))
    idx = min(n - 1, max(0, idx))
    return {
        "n": n,
        "alpha": alpha,
        "decay": decay,
        "quantile": round(float(sorted_r[idx]), 6),
    }


def shuffled_time_placebo_test(
    p_model: Sequence[float] | np.ndarray,
    p_base: Sequence[float] | np.ndarray,
    ys: Sequence[float] | np.ndarray,
    *,
    n_perm: int = 200,
    seed: int = 42,
) -> Dict[str, Any]:
    """Permute model residuals (p_model - p_base) across outcomes to verify real OOS skill exceeds chance."""
    pm = np.clip(np.asarray(p_model, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    pb = np.clip(np.asarray(p_base, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    y = np.asarray(ys, dtype=np.float64)
    n = int(len(y))
    if n < 10 or len(pm) != n or len(pb) != n:
        return {"n": n, "status": "INSUFFICIENT_SAMPLES"}

    obs_brier = float(np.mean((pm - y) ** 2))
    base_brier = float(np.mean((pb - y) ** 2))
    obs_gain = base_brier - obs_brier

    # Shuffle the vector of model adjustments `pm - pb` across fixtures (preserving marginal shift distribution)
    adj = pm - pb
    rng = np.random.default_rng(seed)
    placebo_gains = np.empty(n_perm, dtype=np.float64)
    for i in range(n_perm):
        perm_adj = rng.permutation(adj)
        p_shuf = np.clip(pb + perm_adj, 1e-6, 1.0 - 1e-6)
        placebo_gains[i] = base_brier - float(np.mean((p_shuf - y) ** 2))

    # One-sided exact permutation p-value: fraction of placebo shuffles beating actual gain
    p_val = float((1 + np.sum(placebo_gains >= obs_gain)) / (n_perm + 1))
    return {
        "n": n,
        "n_permutations": n_perm,
        "observed_brier_gain": round(obs_gain, 6),
        "placebo_mean_gain": round(float(np.mean(placebo_gains)), 6),
        "placebo_p_value": round(p_val, 5),
        "beats_placebo_05": bool(obs_gain > 0.0 and p_val <= 0.05),
    }
