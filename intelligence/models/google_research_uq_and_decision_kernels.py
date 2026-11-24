"""Google Research Shift-UQ, Murphy Decomposition, Kelly BMAF, Drift & Abstention Kernels.

Adapted as pure-NumPy/stdlib production kernels from:
- google-research/uq_benchmark_2019 (Guo et al. 2017 + center-of-mass ECE + threshold curve)
- Murphy (1973) scalar Brier calibration/resolution/uncertainty decomposition
- google-research/business_metric_aware_forecasting (smooth selective fractional Kelly loss)
- google-research/time_varying_optimization (Lipschitz-bounded exponential drift tracker)
- google-research/offline_online_bandits (inverse-variance LCB abstention gate)
"""

from __future__ import annotations

import math
from typing import Any, Dict, Sequence, Tuple
import numpy as np


def _as_prob_label_arrays(
    probs: Sequence[float] | np.ndarray,
    labels: Sequence[float] | np.ndarray,
) -> Tuple[np.ndarray, np.ndarray]:
    p = np.asarray(probs, dtype=np.float64).reshape(-1)
    y = np.asarray(labels, dtype=np.float64).reshape(-1)
    if p.size != y.size:
        raise ValueError(f"probs size {p.size} does not match labels size {y.size}")
    p = np.clip(p, 1e-6, 1.0 - 1e-6)
    y = np.clip(y, 0.0, 1.0)
    return p, y


def uq_shift_calibration_audit(
    probs: Sequence[float] | np.ndarray,
    labels: Sequence[float] | np.ndarray,
    bins: int = 15,
    thresholds: Tuple[float, ...] = (0.52, 0.55, 0.58, 0.60, 0.65),
) -> Dict[str, Any]:
    """Compute center-of-mass ECE, Brier, NLL, Murphy decomposition, and confidence accuracy curve."""
    p, y = _as_prob_label_arrays(probs, labels)
    n = int(p.size)
    if n == 0:
        return {
            "n": 0,
            "ece": 0.0,
            "brier": 0.0,
            "nll": 0.0,
            "reliability": 0.0,
            "resolution": 0.0,
            "uncertainty": 0.0,
            "murphy_residual": 0.0,
            "threshold_accuracy_curve": {},
        }

    bin_edges = np.linspace(0.0, 1.0, int(bins) + 1)
    indices = np.digitize(p, bin_edges, right=True)
    # Clamp values equal to 0.0 into bin 1 cleanly
    indices = np.clip(indices, 1, int(bins))

    base_rate = float(np.mean(y))
    uncertainty = base_rate * (1.0 - base_rate)
    ece = 0.0
    reliability = 0.0
    resolution = 0.0

    for b_idx in range(1, int(bins) + 1):
        mask = indices == b_idx
        cnt = int(np.sum(mask))
        if cnt == 0:
            continue
        bin_p = float(np.mean(p[mask]))
        bin_y = float(np.mean(y[mask]))
        weight = cnt / float(n)
        ece += weight * abs(bin_p - bin_y)
        reliability += weight * ((bin_p - bin_y) ** 2)
        resolution += weight * ((bin_y - base_rate) ** 2)

    brier = float(np.mean((p - y) ** 2))
    nll = float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))
    murphy_recon = reliability - resolution + uncertainty

    curve: Dict[str, Dict[str, Any]] = {}
    for thr in thresholds:
        mask = p >= float(thr)
        cnt = int(np.sum(mask))
        curve[f"{float(thr):.2f}"] = {
            "count": cnt,
            "accuracy": round(float(np.mean(y[mask])), 6) if cnt > 0 else None,
            "mean_prob": round(float(np.mean(p[mask])), 6) if cnt > 0 else None,
        }

    return {
        "n": n,
        "ece": round(float(ece), 6),
        "brier": round(brier, 6),
        "nll": round(nll, 6),
        "reliability": round(float(reliability), 6),
        "resolution": round(float(resolution), 6),
        "uncertainty": round(float(uncertainty), 6),
        "murphy_residual": round(abs(brier - murphy_recon), 8),
        "threshold_accuracy_curve": curve,
    }


def business_metric_aware_kelly_loss(
    probs: Sequence[float] | np.ndarray,
    market_probs: Sequence[float] | np.ndarray,
    outcomes: Sequence[float] | np.ndarray,
    min_edge: float = 0.02,
    stake_cap: float = 0.05,
    tau: float = 0.02,
) -> Dict[str, float]:
    """Smooth differentiable selective fractional-Kelly expected log-growth surrogate."""
    p, y = _as_prob_label_arrays(probs, outcomes)
    m = np.clip(np.asarray(market_probs, dtype=np.float64).reshape(-1), 0.05, 0.95)
    if p.size != m.size:
        raise ValueError(f"probs size {p.size} does not match market_probs size {m.size}")
    if p.size == 0:
        return {"n": 0.0, "mean_log_growth": 0.0, "expected_units_per_100": 0.0, "active_fraction": 0.0, "loss": 0.0}

    edge = p - m
    z = np.clip((edge - float(min_edge)) / max(1e-4, float(tau)), -40.0, 40.0)
    soft_gate = 1.0 / (1.0 + np.exp(-z))
    raw_kelly = 0.25 * np.maximum(0.0, edge) / np.maximum(0.10, 1.0 - m)
    stake = np.clip(raw_kelly, 0.0, float(stake_cap)) * soft_gate

    net_odds_b = (1.0 - m) / m
    win_term = y * np.log1p(np.maximum(-0.99, stake * net_odds_b))
    lose_term = (1.0 - y) * np.log1p(np.maximum(-0.99, -stake))
    log_growth = win_term + lose_term

    mean_g = float(np.mean(log_growth))
    expected_units = (y * stake * net_odds_b - (1.0 - y) * stake) * 100.0
    active_frac = float(np.mean(soft_gate > 0.5))

    return {
        "n": float(p.size),
        "mean_log_growth": round(mean_g, 6),
        "expected_units_per_100": round(float(np.mean(expected_units)), 4),
        "active_fraction": round(active_frac, 6),
        "loss": round(-mean_g, 6),
    }


def time_varying_drift_tracker(
    residuals: Sequence[float] | np.ndarray,
    decay_lambda: float = 0.88,
    lip_bound: float = 0.15,
) -> Dict[str, Any]:
    """Track exponentially discounted residual mean/variance under time-varying shift."""
    r = np.asarray(residuals, dtype=np.float64).reshape(-1)
    if r.size == 0:
        return {
            "n": 0,
            "drift_estimate": 0.0,
            "z_score": 0.0,
            "effective_sample_size": 0.0,
            "regime_shift_alert": False,
        }

    lam = min(0.999, max(0.50, float(decay_lambda)))
    weights = lam ** np.arange(r.size - 1, -1, -1, dtype=np.float64)
    w_sum = float(np.sum(weights))
    w_sq_sum = float(np.sum(weights ** 2))
    eff_n = (w_sum * w_sum) / max(1e-12, w_sq_sum)

    ewm_mean = float(np.sum(weights * r) / max(1e-12, w_sum))
    ewm_var = float(np.sum(weights * ((r - ewm_mean) ** 2)) / max(1e-12, w_sum))
    std_err = math.sqrt(max(1e-9, ewm_var) / max(1.0, eff_n))
    z_score = ewm_mean / max(1e-6, std_err)

    clamped_drift = max(-float(lip_bound), min(float(lip_bound), ewm_mean))
    return {
        "n": int(r.size),
        "drift_estimate": round(clamped_drift, 6),
        "z_score": round(float(z_score), 4),
        "effective_sample_size": round(float(eff_n), 3),
        "regime_shift_alert": bool(abs(z_score) >= 2.0),
    }


def offline_online_abstention_bandit_gate(
    model_prob: float,
    market_prob: float,
    offline_n: int,
    offline_win_rate: float,
    online_n: int,
    online_win_rate: float,
    z_ucb: float = 1.28,
) -> Dict[str, Any]:
    """Blend offline walk-forward and live online evidence via inverse-variance LCB gate."""
    m_prob = min(0.95, max(0.05, float(market_prob)))
    p_mod = min(0.98, max(0.02, float(model_prob)))
    n_off = max(0, int(offline_n))
    n_on = max(0, int(online_n))

    if n_off + n_on <= 0:
        return {
            "decision": "PASS_ABSTAIN",
            "blended_prob": round(p_mod, 6),
            "lcb_prob": 0.0,
            "lcb_edge": round(-m_prob, 6),
            "se": 0.5,
        }

    # Jeffreys smoothed rates avoid degenerate zero variance on tiny buckets
    r_off = (max(0.0, min(1.0, float(offline_win_rate))) * n_off + 2.0) / (n_off + 4.0)
    r_on = (max(0.0, min(1.0, float(online_win_rate))) * n_on + 2.0) / (n_on + 4.0)
    var_off = max(1e-5, (r_off * (1.0 - r_off)) / max(1.0, n_off + 4.0))
    var_on = max(1e-5, (r_on * (1.0 - r_on)) / max(1.0, n_on + 4.0))

    inv_off = (1.0 / var_off) if n_off > 0 else 0.0
    inv_on = (1.0 / var_on) if n_on > 0 else 0.0
    total_inv = max(1e-9, inv_off + inv_on)

    empirical_blend = (inv_off * r_off + inv_on * r_on) / total_inv
    se = math.sqrt(1.0 / total_inv)
    # Anchor conservative candidate between model belief and empirical regime evidence
    blended_prob = 0.5 * p_mod + 0.5 * empirical_blend
    lcb_prob = blended_prob - float(z_ucb) * se
    lcb_edge = lcb_prob - m_prob
    decision = "ACT" if (n_off + n_on >= 10 and lcb_edge > 0.0 and p_mod > m_prob) else "PASS_ABSTAIN"

    return {
        "decision": decision,
        "blended_prob": round(blended_prob, 6),
        "lcb_prob": round(lcb_prob, 6),
        "lcb_edge": round(lcb_edge, 6),
        "se": round(se, 6),
    }


def vc_sample_compression_bound(
    empirical_errors: int,
    n_samples: int,
    k_compression: int,
    delta: float = 0.05,
) -> Dict[str, Any]:
    """Near-quadratic sample-compression upper bound adapted from google-research commit f4598eb."""
    n = max(1, int(n_samples))
    k = max(1, min(n - 1, int(k_compression))) if n > 1 else 0
    errs = max(0, min(n, int(empirical_errors)))
    err_hat = errs / float(n)
    if n <= k or k <= 0:
        return {
            "n_samples": n,
            "k_compression": k,
            "empirical_error_rate": round(err_hat, 6),
            "compression_penalty": 1.0,
            "upper_error_bound": 1.0,
            "generalization_certified": False,
        }

    eff_n = max(1, n - k)
    complexity_term = k * math.log((math.e * n) / float(k)) + math.log(1.0 / max(1e-6, float(delta)))
    penalty = math.sqrt(max(0.0, complexity_term) / float(2 * eff_n))
    upper = min(1.0, err_hat + penalty)
    return {
        "n_samples": n,
        "k_compression": k,
        "empirical_error_rate": round(err_hat, 6),
        "compression_penalty": round(penalty, 6),
        "upper_error_bound": round(upper, 6),
        "generalization_certified": bool(n > k and upper < 0.48),
    }


def llp_bag_proportion_estimator(
    bag_features: Sequence[Sequence[float]],
    bag_proportions: Sequence[float],
    l2_reg: float = 0.1,
) -> Dict[str, Any]:
    """NeurIPS 2022 LLP bag-proportion ridge logit solver recovering weight vector from aggregate proportions."""
    X = np.asarray(bag_features, dtype=np.float64)
    p = np.clip(np.asarray(bag_proportions, dtype=np.float64).reshape(-1), 0.02, 0.98)
    if X.ndim != 2 or X.shape[0] != p.size:
        raise ValueError("bag_features must be 2D matching length of bag_proportions")
    y_logit = np.log(p / (1.0 - p))
    d = X.shape[1]
    gram = X.T @ X + float(l2_reg) * np.eye(d, dtype=np.float64)
    weights = np.linalg.solve(gram, X.T @ y_logit)
    pred_p = 1.0 / (1.0 + np.exp(-np.clip(X @ weights, -20.0, 20.0)))
    mae = float(np.mean(np.abs(pred_p - p)))
    return {
        "weights": [round(float(v), 6) for v in weights],
        "fitted_proportions": [round(float(v), 6) for v in pred_p],
        "bag_mae": round(mae, 6),
    }


def adaptive_online_dynamics_predictor(
    features: Sequence[Sequence[float]],
    targets: Sequence[float],
    forgetting_factor: float = 0.92,
    ridge_init: float = 1.0,
) -> Dict[str, Any]:
    """Strictly causal online RLS predictor adapted from google-research/adaptive_prediction."""
    X = np.asarray(features, dtype=np.float64)
    y = np.asarray(targets, dtype=np.float64).reshape(-1)
    if X.ndim != 2 or X.shape[0] != y.size:
        raise ValueError("features must be 2D matching length of targets")
    n, d = X.shape
    lam = min(0.999, max(0.50, float(forgetting_factor)))
    w = np.zeros(d, dtype=np.float64)
    P = np.eye(d, dtype=np.float64) / max(1e-6, float(ridge_init))

    preds: List[float] = []
    for t in range(n):
        xt = X[t]
        y_hat = float(np.dot(w, xt))
        preds.append(round(y_hat, 6))
        err = float(y[t]) - y_hat
        Px = P @ xt
        denom = lam + float(np.dot(xt, Px))
        gain = Px / max(1e-9, denom)
        w = w + gain * err
        P = (P - np.outer(gain, Px)) / lam

    err_arr = np.asarray(preds, dtype=np.float64) - y
    return {
        "n": int(n),
        "predictions": preds,
        "mae": round(float(np.mean(np.abs(err_arr))), 6) if n > 0 else 0.0,
        "rmse": round(float(np.sqrt(np.mean(err_arr ** 2))), 6) if n > 0 else 0.0,
        "final_weights": [round(float(v), 6) for v in w],
    }


def timesx_peak_event_context_coverage(
    series: Sequence[float],
    event_flags: Sequence[bool],
    z_threshold: float = 1.8,
) -> Dict[str, Any]:
    """ICML 2026 TimesX peak-event context coverage score across residual shock points."""
    x = np.asarray(series, dtype=np.float64).reshape(-1)
    flags = [bool(f) for f in event_flags]
    if x.size != len(flags):
        raise ValueError("series and event_flags lengths must match")
    if x.size == 0:
        return {"n": 0, "peak_count": 0, "covered_peak_count": 0, "unexplained_peak_count": 0, "event_coverage_rate": 1.0}

    mu = float(np.mean(x))
    sd = max(1e-6, float(np.std(x)))
    z = np.abs(x - mu) / sd
    peak_indices = [i for i in range(x.size) if float(z[i]) >= float(z_threshold)]
    covered = sum(1 for i in peak_indices if flags[i])
    unexplained = len(peak_indices) - covered
    cov_rate = (covered / float(len(peak_indices))) if peak_indices else 1.0
    return {
        "n": int(x.size),
        "peak_count": len(peak_indices),
        "covered_peak_count": covered,
        "unexplained_peak_count": unexplained,
        "event_coverage_rate": round(float(cov_rate), 6),
    }
