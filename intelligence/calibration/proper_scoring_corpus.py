"""Corpus-backed proper scoring, calibration decomposition, CRPS/RPS, and adaptive conformal verification library.

Implemented directly from verified mathematical specifications in Garrett's Downloads PDF corpus:
  - `rbrier.pdf`: Spiegelhalter (1986) Z-test & Sanders/Murphy Brier decomposition.
  - `revision2.pdf` (Siegert): Finite-sample unbiased Reliability / Resolution / Uncertainty decomposition.
  - `proper.pdf` (Merkle & Flores): Paired proper-score differential tests + Student-t / cluster-robust CI.
  - `Poster-2016-Ruiz.pdf`: Exact O(M log M) empirical CRPS over forecast ensemble vectors.
  - `ForecastVerification.pdf`: Ranked Probability Score (RPS) for ordered discrete outcomes.
  - `2605.03789v1.pdf` (Manokhin) / Barber et al. (2023): CSP-Adaptive recency-weighted conformal quantiles with w_{n+1}=1 at +infinity.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional, Sequence

import numpy as np


def _validate_binary_probs(probs: Sequence[float] | np.ndarray, ys: Sequence[float] | np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    p_raw = np.asarray(probs, dtype=np.float64)
    y = np.asarray(ys, dtype=np.float64)
    if p_raw.ndim != 1 or y.ndim != 1:
        raise ValueError("probs and ys must be 1D sequences")
    if len(p_raw) != len(y):
        raise ValueError(f"Length mismatch: len(probs)={len(p_raw)} != len(ys)={len(y)}")
    if len(p_raw) > 0:
        if not np.all(np.isfinite(p_raw)) or not np.all(np.isfinite(y)):
            raise ValueError("Non-finite values in probs or ys")
        if np.any(p_raw < 0.0) or np.any(p_raw > 1.0):
            raise ValueError("probs must lie inside [0.0, 1.0]")
        if not np.all((y == 0.0) | (y == 1.0)):
            raise ValueError("ys must contain strictly binary 0/1 outcomes")
    p = np.clip(p_raw, 1e-6, 1.0 - 1e-6)
    return p, y


def _norm_cdf_two_sided_p(z_abs: float) -> float:
    return float(math.erfc(abs(z_abs) / math.sqrt(2.0)))


def _betacf(a: float, b: float, x: float) -> float:
    """Lentz continued fraction for regularized incomplete beta I_x(a, b)."""
    maxit = 200
    eps = 3e-14
    fpmin = 1e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, maxit + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def _betainc(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _student_t_two_sided_p(t_abs: float, df: int) -> float:
    if df >= 2000:
        return _norm_cdf_two_sided_p(t_abs)
    x = df / (df + t_abs * t_abs)
    return float(min(1.0, max(0.0, _betainc(0.5 * df, 0.5, x))))


def _student_t_crit(df: int, alpha: float) -> float:
    if not (0.0 < alpha < 1.0):
        raise ValueError(f"alpha must be in (0, 1), got {alpha}")
    target = alpha
    lo, hi = 0.0, 200.0
    while _student_t_two_sided_p(hi, df) > target and hi < 1e6:
        hi *= 2.0
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        if _student_t_two_sided_p(mid, df) > target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def spiegelhalter_z_test(probs: Sequence[float] | np.ndarray, ys: Sequence[float] | np.ndarray) -> Dict[str, Any]:
    """Spiegelhalter (1986) proper Brier calibration Z-test (`rbrier.pdf`)."""
    p, y = _validate_binary_probs(probs, ys)
    n = int(len(p))
    if n == 0:
        return {
            "n": 0,
            "brier": None,
            "expected_brier": None,
            "se": None,
            "z_score": None,
            "p_value": None,
            "calibrated_05": False,
        }

    brier = float(np.mean((p - y) ** 2))
    expected_brier = float(np.mean(p * (1.0 - p)))
    denom_var = float(np.sum(p * (1.0 - p) * ((1.0 - 2.0 * p) ** 2))) / (n * n)

    if denom_var <= 1e-14:
        # Degenerate constant p ~= 0.5: (1 - 2p)^2 == 0, test binomial mean deviation directly
        p0 = float(np.mean(p))
        se_mean = math.sqrt(max(1e-12, p0 * (1.0 - p0) / n))
        z_mean = (float(np.mean(y)) - p0) / se_mean
        p_val_mean = _norm_cdf_two_sided_p(abs(z_mean))
        return {
            "n": n,
            "brier": round(brier, 6),
            "expected_brier": round(expected_brier, 6),
            "se": round(se_mean, 6),
            "z_score": round(float(z_mean), 4),
            "p_value": round(p_val_mean, 6),
            "calibrated_05": bool(p_val_mean >= 0.05),
            "degenerate_p_near_half": True,
        }

    se = math.sqrt(denom_var)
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
        "degenerate_p_near_half": False,
    }


def siegert_brier_decomposition(
    probs: Sequence[float] | np.ndarray,
    ys: Sequence[float] | np.ndarray,
    *,
    n_bins: int = 10,
    baseline_probs: Sequence[float] | np.ndarray | None = None,
) -> Dict[str, Any]:
    """Sanders/Murphy + Siegert finite-sample unbiased Brier decomposition (`revision2.pdf`, `rbrier.pdf`)."""
    p, y = _validate_binary_probs(probs, ys)
    n = int(len(p))
    if n_bins < 1:
        raise ValueError(f"n_bins must be >= 1, got {n_bins}")
    if n < 2:
        return {"n": n, "status": "INSUFFICIENT_SAMPLES"}
    if baseline_probs is not None:
        pb_raw = np.asarray(baseline_probs, dtype=np.float64)
        if pb_raw.ndim != 1 or len(pb_raw) != n or not np.all(np.isfinite(pb_raw)):
            raise ValueError("baseline_probs must be finite 1D sequence matching probs length")
        if np.any(pb_raw < 0.0) or np.any(pb_raw > 1.0):
            raise ValueError("baseline_probs must lie inside [0.0, 1.0]")
        pb = np.clip(pb_raw, 1e-6, 1.0 - 1e-6)
    else:
        pb = None

    o_bar = float(np.mean(y))
    unc = o_bar * (1.0 - o_bar)
    unc_unbiased = (n / (n - 1)) * unc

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
        # Siegert exact within-bin sampling bias:
        # E[(ok - pk)^2] = true_rel_k + sigma_k^2 / nk; weighted by nk/n => sigma_k^2 / n
        if nk > 1:
            bin_var = (nk / (nk - 1)) * ok * (1.0 - ok)
        else:
            bin_var = pk * (1.0 - pk)
        rel_bias += (1.0 / n) * bin_var
        res_bias += ((n - nk) / (n * n)) * bin_var

    brier = float(np.mean((p - y) ** 2))
    rel_unbiased = max(0.0, rel - rel_bias)
    res_unbiased = max(0.0, res - res_bias)

    brier_ref = float(np.mean((pb - y) ** 2)) if pb is not None else unc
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
    cluster_ids: Optional[Sequence[Any]] = None,
) -> Dict[str, Any]:
    """Merkle & Flores paired proper-score comparison with Student-t & optional cluster-robust CI (`proper.pdf`)."""
    if not (0.0 < alpha < 1.0):
        raise ValueError(f"alpha must be in (0, 1), got {alpha}")
    pm, y = _validate_binary_probs(p_model, ys)
    pb, _ = _validate_binary_probs(p_base, ys)
    n = int(len(y))
    if cluster_ids is not None and len(cluster_ids) != n:
        raise ValueError(f"cluster_ids length {len(cluster_ids)} != {n}")
    if n < 2:
        return {"n": n, "status": "INSUFFICIENT_SAMPLES"}

    b_m = (pm - y) ** 2
    b_b = (pb - y) ** 2
    d_brier = b_b - b_m

    ll_m = -(y * np.log(pm) + (1.0 - y) * np.log(1.0 - pm))
    ll_b = -(y * np.log(pb) + (1.0 - y) * np.log(1.0 - pb))
    d_ll = ll_b - ll_m

    clusters_list: Optional[list[Any]] = list(cluster_ids) if cluster_ids is not None else None
    n_clusters = len(set(clusters_list)) if clusters_list is not None else n
    if clusters_list is not None and n_clusters < 2:
        return {
            "n": n,
            "n_clusters": int(n_clusters),
            "clustered": True,
            "status": "INSUFFICIENT_CLUSTERS",
            "statistically_better_brier": False,
            "statistically_better_logloss": False,
        }
    df = max(1, (n_clusters - 1) if clusters_list is not None else (n - 1))
    crit = _student_t_crit(df, alpha)

    def _summarize(diff: np.ndarray) -> Dict[str, Any]:
        mean_d = float(np.mean(diff))
        if clusters_list is not None and n_clusters >= 2:
            sums_by_g: Dict[Any, float] = {}
            for gid, dv in zip(clusters_list, diff):
                sums_by_g[gid] = sums_by_g.get(gid, 0.0) + float(dv - mean_d)
            sq = sum(s * s for s in sums_by_g.values())
            var_mean = (n_clusters / (n_clusters - 1)) * (sq / (n * n))
            se_d = math.sqrt(max(0.0, var_mean))
        else:
            sd_d = float(np.std(diff, ddof=1))
            se_d = sd_d / math.sqrt(n)

        if se_d <= 1e-15:
            is_zero_mean = abs(mean_d) <= 1e-12
            return {
                "mean": round(mean_d, 6),
                "se": 0.0,
                "ci_low": round(mean_d, 6),
                "ci_high": round(mean_d, 6),
                "t_stat": 0.0 if is_zero_mean else None,
                "p_value": 1.0 if is_zero_mean else 0.0,
                "degenerate_zero_variance": True,
            }
        t_stat = mean_d / se_d
        pval = _student_t_two_sided_p(abs(t_stat), df)
        return {
            "mean": round(mean_d, 6),
            "se": round(se_d, 6),
            "ci_low": round(mean_d - crit * se_d, 6),
            "ci_high": round(mean_d + crit * se_d, 6),
            "t_stat": round(t_stat, 4),
            "p_value": round(pval, 6),
            "degenerate_zero_variance": False,
        }

    b_sum = _summarize(d_brier)
    ll_sum = _summarize(d_ll)
    return {
        "n": n,
        "n_clusters": int(n_clusters),
        "clustered": clusters_list is not None,
        "df": int(df),
        "alpha": alpha,
        "t_critical": round(crit, 6),
        "delta_brier_improvement": b_sum,
        "delta_logloss_improvement": ll_sum,
        "statistically_better_brier": bool(b_sum["ci_low"] > 0.0),
        "statistically_better_logloss": bool(ll_sum["ci_low"] > 0.0),
    }


def empirical_crps(
    samples_2d: Sequence[Sequence[float]] | np.ndarray,
    observed_1d: Sequence[float] | np.ndarray | float,
) -> Dict[str, Any]:
    """Vectorized O(M log M) empirical CRPS via sorted order-statistic identity (`Poster-2016-Ruiz.pdf`)."""
    ens = np.asarray(samples_2d, dtype=np.float64)
    obs = np.atleast_1d(np.asarray(observed_1d, dtype=np.float64))
    if ens.ndim == 1:
        ens = ens.reshape(1, -1)
    if ens.ndim != 2 or obs.ndim != 1:
        raise ValueError("samples_2d must be 2D (or 1D single event) and observed_1d must be 1D/scalar")
    n_events, m = ens.shape
    if n_events == 0 or m == 0:
        return {"n_events": int(n_events), "m_samples": int(m), "crps_mean": None}
    if len(obs) != n_events:
        raise ValueError(f"Length mismatch in empirical_crps: n_events={n_events} != len(observed_1d)={len(obs)}")
    if not np.all(np.isfinite(ens)) or not np.all(np.isfinite(obs)):
        raise ValueError("Non-finite values in empirical_crps inputs")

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
    """Ranked Probability Score for K >= 2 ordered categories (`ForecastVerification.pdf`)."""
    probs = np.asarray(pred_probs_2d, dtype=np.float64)
    obs_raw = np.asarray(obs_outcomes_1d)
    if obs_raw.ndim != 1 or obs_raw.dtype.kind not in ("i", "u"):
        raise ValueError(f"obs_outcomes_1d must be a 1D integer array, got ndim={obs_raw.ndim}, dtype={obs_raw.dtype}")
    obs_idx = obs_raw.astype(np.int64, copy=False)
    if probs.ndim != 2 or len(obs_idx) != probs.shape[0] or probs.shape[0] == 0:
        raise ValueError("pred_probs_2d must be non-empty 2D matching obs_outcomes_1d length")
    n, k = probs.shape
    if k < 2:
        raise ValueError(f"RPS requires K >= 2 ordered categories, got {k}")
    if not np.all(np.isfinite(probs)) or np.any(probs < 0.0):
        raise ValueError("pred_probs_2d must be finite and non-negative")
    row_sums = np.sum(probs, axis=1, keepdims=True)
    if np.any(row_sums <= 0.0):
        raise ValueError("Each probability distribution row must have positive sum")
    if np.any(obs_idx < 0) or np.any(obs_idx >= k):
        raise ValueError(f"obs_outcomes_1d contains out-of-range index outside [0, {k - 1}]")

    probs = probs / row_sums
    pred_cdf = np.cumsum(probs, axis=1)
    obs_onehot = np.zeros_like(probs)
    obs_onehot[np.arange(n), obs_idx] = 1.0
    obs_cdf = np.cumsum(obs_onehot, axis=1)
    rps_per = np.sum((pred_cdf - obs_cdf) ** 2, axis=1) / (k - 1)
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
    """Barber et al. (2023) / Manokhin CSP-Adaptive recency-weighted conformal quantile with w_{n+1}=1 at +infinity."""
    if not (0.0 < alpha < 1.0):
        raise ValueError(f"alpha must be in (0, 1), got {alpha}")
    if not (0.0 < decay <= 1.0):
        raise ValueError(f"decay must be in (0, 1], got {decay}")
    res_raw = np.asarray(residuals, dtype=np.float64)
    if res_raw.ndim != 1:
        raise ValueError(f"residuals must be 1D, got ndim={res_raw.ndim}")
    res = np.abs(res_raw)
    n = int(len(res))
    if n == 0:
        return {"n": 0, "alpha": alpha, "decay": decay, "quantile": None, "infinite_prediction_set": True}
    if not np.all(np.isfinite(res)):
        raise ValueError("Non-finite residual in manokhin_csp_adaptive_quantile")

    # Older residuals decay exponentially; newest calibration point gets w=1.0; unseen test point gets w_{n+1}=1.0 at +inf
    exps = np.arange(n - 1, -1, -1, dtype=np.float64)
    raw_w = np.power(decay, exps)
    sum_w = float(np.sum(raw_w))
    sum_w_sq = float(np.sum(raw_w * raw_w))
    n_eff = (sum_w * sum_w) / max(1e-12, sum_w_sq)

    norm_w = raw_w / (1.0 + sum_w)
    target = 1.0 - alpha
    if float(np.sum(norm_w)) < target - 1e-12:
        return {
            "n": n,
            "n_eff": round(n_eff, 4),
            "alpha": alpha,
            "decay": decay,
            "quantile": None,
            "infinite_prediction_set": True,
            "insufficient_effective_sample": True,
        }

    order = np.argsort(res, kind="mergesort")
    sorted_r = res[order]
    sorted_w = norm_w[order]
    cdf = np.cumsum(sorted_w)
    idx = int(np.searchsorted(cdf, target, side="left"))
    idx = min(n - 1, max(0, idx))
    return {
        "n": n,
        "n_eff": round(n_eff, 4),
        "alpha": alpha,
        "decay": decay,
        "quantile": round(float(sorted_r[idx]), 6),
        "infinite_prediction_set": False,
        "insufficient_effective_sample": False,
    }


def shuffled_time_placebo_test(
    p_model: Sequence[float] | np.ndarray,
    p_base: Sequence[float] | np.ndarray,
    ys: Sequence[float] | np.ndarray,
    *,
    n_perm: int = 200,
    seed: int = 42,
) -> Dict[str, Any]:
    """Stratified-by-baseline permutation placebo test to detect skill BEYOND marginal baseline recalibration."""
    if n_perm < 1:
        raise ValueError(f"n_perm must be >= 1, got {n_perm}")
    pm, y = _validate_binary_probs(p_model, ys)
    pb, _ = _validate_binary_probs(p_base, ys)
    n = int(len(y))
    if n < 10:
        return {
            "n": n,
            "status": "INSUFFICIENT_SAMPLES",
            "placebo_p_value": 1.0,
            "beats_placebo_05": False,
        }

    obs_brier = float(np.mean((pm - y) ** 2))
    base_brier = float(np.mean((pb - y) ** 2))
    obs_gain = base_brier - obs_brier

    # Permute model predictions STRICTLY WITHIN narrow baseline probability quantile strata.
    # Any pure 1D monotonic recalibration pm=f(pb) preserves near-identical values inside each stratum,
    # so it CANNOT manufacture fake placebo drops (unlike global pb + perm(pm - pb)).
    n_strata = min(20, max(2, n // 25))
    order = np.argsort(pb, kind="mergesort")
    strata_indices = np.array_split(order, n_strata)

    rng = np.random.default_rng(seed)
    placebo_gains = np.empty(n_perm, dtype=np.float64)
    p_shuf = np.empty_like(pm)
    for i in range(n_perm):
        for st_idx in strata_indices:
            p_shuf[st_idx] = rng.permutation(pm[st_idx])
        placebo_gains[i] = base_brier - float(np.mean((p_shuf - y) ** 2))

    p_val = float((1 + np.sum(placebo_gains >= obs_gain)) / (n_perm + 1))
    return {
        "n": n,
        "n_strata": int(n_strata),
        "n_permutations": int(n_perm),
        "observed_brier_gain": round(obs_gain, 6),
        "placebo_mean_gain": round(float(np.mean(placebo_gains)), 6),
        "placebo_p_value": round(p_val, 5),
        "beats_placebo_05": bool(obs_gain > 0.0 and p_val <= 0.05),
    }
