"""Wave Z GSE-Omega v3.0 Autoresearch, Epistemic Quadrature, PROBAST/DCA & Non-Stationary RFID Engine.

Implements clean-room, strictly zero-peek algorithms inspired by the 25-repo foundry audit:
- karpathy/autoresearch: Sample-size adaptive L2 regularization & immutable-harness walk-forward ratchet
- ByteDance-Seed/Agent-R: First-error-step detector & non-greedy MCTS sibling branch splicing
- microsoft/RD-Agent: Causal Gram-Schmidt orthogonalization & alternating factor/model refinement
- Alibaba-NLP/DeepResearch: BrowseConf 5-node Gauss-Hermite score-PMF quadrature & GRPO-LOO with negative damping
- google-deepmind/acme: WPO KL-trust-region policy weights
- aipoch/medical-research-skills: PROBAST Cox calibration slope/intercept/CITL & Vickers-Elkin Decision Curve Analysis
- facebookresearch/meta-agents-research-environments: Exponential recency non-stationary sample weighting
- Gibbs & Candes (2021): Online Adaptive Conformal Inference (ACI)
- Paired Diebold-Mariano HAC significance tests

Strict 7-bit ASCII, zero market-line leakage in Omega v3.0, zero external pickle loads.
"""
from __future__ import annotations

from collections import deque
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
from scipy import optimize, stats
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.preprocessing import StandardScaler

from intelligence.models.wave_ab_credal_aggregation_coherence_and_scoring import run_locally_weighted_aci

REPO_ROOT = Path(__file__).resolve().parents[2]

LINE_FREE_BASELINE_15_FEATURES: tuple[str, ...] = (
    "f1_net_epa_ewma_diff",
    "f1_off_pass_epa_diff",
    "f1_def_epa_diff",
    "f2_to_margin_lag_diff",
    "f2_fumble_luck_resid_diff",
    "f3_qb_qbr_lag_diff",
    "f3_qb_cpoe_lag_diff",
    "f3_qb_backup_cliff_diff",
    "f4_trench_mismatch_diff",
    "f5_net_injury_war_diff",
    "f7_rest_diff",
    "f7_div_game",
    "f9_glicko2_diff",
    "f9_colley_diff",
    "f9_rapm_margin_diff",
)


def compute_sample_adaptive_l2(base_l2: float, n_train: int, ref_n: int = 1200) -> float:
    """Scale L2 ridge/logistic regularization smoothly with expanding sample size."""
    return float(float(base_l2) * math.sqrt(float(ref_n) / max(1.0, float(n_train))))


def orthogonalize_feature_gram_schmidt(
    X_base_tr: np.ndarray | Sequence[Sequence[float]],
    z_raw_tr: Sequence[float] | np.ndarray,
    X_base_te: np.ndarray | Sequence[Sequence[float]],
    z_raw_te: Sequence[float] | np.ndarray,
    ridge_eps: float = 1e-6,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Causal Gram-Schmidt projection fitted ONLY on training data to prevent OOS leakage."""
    X_tr = np.asarray(X_base_tr, dtype=np.float64)
    X_te = np.asarray(X_base_te, dtype=np.float64)
    if X_tr.ndim == 1:
        X_tr = X_tr[:, None]
    if X_te.ndim == 1:
        X_te = X_te[:, None]
    z_tr = np.asarray(z_raw_tr, dtype=np.float64).ravel()
    z_te = np.asarray(z_raw_te, dtype=np.float64).ravel()

    B_tr = np.column_stack([np.ones(X_tr.shape[0], dtype=np.float64), X_tr])
    B_te = np.column_stack([np.ones(X_te.shape[0], dtype=np.float64), X_te])
    gram = B_tr.T @ B_tr + float(ridge_eps) * np.eye(B_tr.shape[1], dtype=np.float64)
    beta = np.linalg.solve(gram, B_tr.T @ z_tr)
    z_orth_tr = z_tr - (B_tr @ beta)
    z_orth_te = z_te - (B_te @ beta)
    return z_orth_tr, z_orth_te, beta


def detect_first_error_and_splice_branch(
    rollout_steps: Sequence[Mapping[str, Any]],
    baseline_loss: float,
    sibling_mutations: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """ByteDance-Seed/Agent-R first-error detector and non-greedy MCTS sibling splice."""
    base_l = float(baseline_loss)
    first_err_idx: int | None = None
    prev_l = base_l
    greedy_best = base_l
    worst_idx = 0
    worst_delta = -float("inf")

    for idx, st in enumerate(rollout_steps):
        loss_i = float(st["loss"])
        delta_i = loss_i - prev_l
        if delta_i > worst_delta:
            worst_delta = delta_i
            worst_idx = idx
        if loss_i > prev_l + 1e-12 and first_err_idx is None:
            first_err_idx = idx
        if first_err_idx is None and loss_i < greedy_best:
            greedy_best = loss_i
        prev_l = loss_i

    if first_err_idx is None:
        first_err_idx = worst_idx if len(rollout_steps) > 0 else 0

    valid_prefix = list(rollout_steps[:first_err_idx])
    prefix_loss = float(valid_prefix[-1]["loss"]) if valid_prefix else base_l

    best_sib_name = ""
    best_sib_loss = float("inf")
    for sib in sibling_mutations:
        if "loss" in sib:
            cand_l = float(sib["loss"])
        else:
            cand_l = prefix_loss + float(sib.get("delta_loss", 0.0))
        if cand_l < best_sib_loss:
            best_sib_loss = cand_l
            best_sib_name = str(sib.get("name", "sibling"))

    if not sibling_mutations:
        best_sib_loss = prefix_loss
        best_sib_name = "prefix_only"

    first_err_name = str(rollout_steps[first_err_idx].get("name", "")) if rollout_steps else ""
    return {
        "baseline_loss": base_l,
        "first_error_step": int(first_err_idx),
        "first_error_step_1based": int(first_err_idx + 1) if rollout_steps else 0,
        "first_error_name": first_err_name,
        "valid_prefix_names": [str(s.get("name", "")) for s in valid_prefix],
        "prefix_loss": float(prefix_loss),
        "spliced_branch_name": best_sib_name,
        "spliced_loss": float(best_sib_loss),
        "greedy_best_loss": float(greedy_best),
        "beats_greedy": bool(best_sib_loss < greedy_best - 1e-12),
    }


def browseconf_5node_gh_score_pmf_win_prob(
    mu_margin: float | Sequence[float] | np.ndarray,
    sigma_aleatoric: float = 13.5,
    sigma_epistemic: float = 1.6,
    key_number_boost: float = 0.12,
) -> np.ndarray:
    """Alibaba BrowseConf 5-node Gauss-Hermite quadrature over discrete key-number NFL score PMFs."""
    mu_arr = np.asarray(mu_margin, dtype=np.float64)
    orig_shape = mu_arr.shape
    mu_flat = mu_arr.ravel()

    gh_x, gh_w = np.polynomial.hermite.hermgauss(5)
    shifts = math.sqrt(2.0) * max(0.0, float(sigma_epistemic)) * gh_x
    norm_w = gh_w / math.sqrt(math.pi)

    margins = np.array([k for k in range(-45, 46) if k != 0], dtype=np.float64)
    key_mult = np.where(np.isin(np.abs(margins), (3.0, 7.0, 10.0, 14.0)), 1.0 + float(key_number_boost), 1.0)
    pos_mask = margins > 0.0
    sig_a = max(1e-3, float(sigma_aleatoric))

    p_win = np.zeros_like(mu_flat, dtype=np.float64)
    for shift_k, w_k in zip(shifts, norm_w):
        mu_k = mu_flat + shift_k
        log_d = -0.5 * ((margins[None, :] - mu_k[:, None]) / sig_a) ** 2
        log_d -= np.max(log_d, axis=1, keepdims=True)
        unnorm = np.exp(log_d) * key_mult[None, :]
        denom = np.maximum(np.sum(unnorm, axis=1, keepdims=True), 1e-15)
        pmf = unnorm / denom
        p_win += float(w_k) * np.sum(pmf[:, pos_mask], axis=1)

    p_out = np.clip(p_win, 1e-5, 1.0 - 1e-5).reshape(orig_shape)
    return p_out


def compute_grpo_loo_kl_ensemble_weights(
    prior_model_rewards: Sequence[float],
    prior_weights: Sequence[float] | None = None,
    tau_kl: float = 0.0018,
    neg_damping: float = 0.5,
    clip_log_ratio: float = 3.0,
) -> dict[str, Any]:
    """Combine GRPO Leave-One-Out relative advantage + selective negative damping + Acme WPO KL trust region."""
    r = np.asarray(prior_model_rewards, dtype=np.float64)
    m = int(r.size)
    if m == 0:
        raise ValueError("prior_model_rewards must be non-empty")
    if m == 1:
        return {"weights": [1.0], "advantages_loo_raw": [0.0], "advantages_loo": [0.0], "kl_from_prior": 0.0}

    if prior_weights is None:
        pi_0 = np.full(m, 1.0 / m, dtype=np.float64)
    else:
        pw = np.maximum(np.asarray(prior_weights, dtype=np.float64), 1e-8)
        pi_0 = pw / np.sum(pw)

    r_sum = float(np.sum(r))
    adv_raw = np.array([(r[i] - (r_sum - r[i]) / (m - 1)) for i in range(m)], dtype=np.float64)
    adv = np.where(adv_raw < 0.0, adv_raw * float(neg_damping), adv_raw)

    tau = max(1e-8, float(tau_kl))
    cap = abs(float(clip_log_ratio))
    log_ratio = np.clip(adv / tau, -cap, cap)
    unnorm = pi_0 * np.exp(log_ratio)
    weights = unnorm / np.maximum(np.sum(unnorm), 1e-15)

    mask = (weights > 1e-12) & (pi_0 > 1e-12)
    kl_div = float(np.sum(weights[mask] * np.log(weights[mask] / pi_0[mask])))
    return {
        "weights": [float(w) for w in weights],
        "advantages_loo_raw": [float(a) for a in adv_raw],
        "advantages_loo": [float(a) for a in adv],
        "kl_from_prior": max(0.0, kl_div),
    }


def compute_paired_diebold_mariano(
    losses_candidate: Sequence[float] | np.ndarray,
    losses_baseline: Sequence[float] | np.ndarray,
    max_lag: int = 8,
) -> dict[str, float]:
    """Paired Diebold-Mariano test with Newey-West Bartlett HAC variance (negative z favors candidate)."""
    cand = np.asarray(losses_candidate, dtype=np.float64).ravel()
    base = np.asarray(losses_baseline, dtype=np.float64).ravel()
    if cand.shape != base.shape:
        raise ValueError("losses_candidate and losses_baseline must share length")
    n = int(cand.size)
    if n < 2:
        return {"n": n, "mean_diff": 0.0, "hac_se": 0.0, "dm_z": 0.0, "p_value_one_sided": 0.5, "p_value_two_sided": 1.0}

    d = cand - base
    d_bar = float(np.mean(d))
    dc = d - d_bar
    gamma_0 = float(np.dot(dc, dc) / n)
    lrv = gamma_0
    L = min(max(0, int(max_lag)), n - 1)
    for lag in range(1, L + 1):
        w_lag = 1.0 - float(lag) / (float(L) + 1.0)
        gamma_k = float(np.dot(dc[lag:], dc[:-lag]) / n)
        lrv += 2.0 * w_lag * gamma_k

    lrv = max(1e-12, lrv, 0.25 * gamma_0)
    hac_se = math.sqrt(lrv / n)
    dm_z = float(d_bar / max(1e-12, hac_se))
    cdf = float(stats.norm.cdf(dm_z))
    p_two = float(2.0 * min(cdf, 1.0 - cdf))
    return {
        "n": int(n),
        "mean_diff": d_bar,
        "hac_se": float(hac_se),
        "dm_z": dm_z,
        "p_value_one_sided": cdf,
        "p_value_two_sided": min(1.0, p_two),
    }


def compute_murphy_brier_decomposition(
    y_true: Sequence[float] | np.ndarray,
    p_pred: Sequence[float] | np.ndarray,
    n_bins: int = 10,
) -> dict[str, float]:
    """Murphy (1973) exact Brier decomposition: Brier_binned = Reliability - Resolution + Uncertainty."""
    y = np.asarray(y_true, dtype=np.float64).ravel()
    p = np.clip(np.asarray(p_pred, dtype=np.float64).ravel(), 0.0, 1.0)
    n = int(y.size)
    if n == 0:
        return {"brier": 0.25, "brier_binned": 0.25, "murphy_rel": 0.0, "murphy_res": 0.0, "murphy_unc": 0.25}

    y_bar = float(np.mean(y))
    unc = y_bar * (1.0 - y_bar)
    edges = np.linspace(0.0, 1.0, max(2, int(n_bins)) + 1)
    rel = 0.0
    res = 0.0
    for b_idx in range(len(edges) - 1):
        lo, hi = edges[b_idx], edges[b_idx + 1]
        mask = (p >= lo) & (p <= hi) if b_idx == len(edges) - 2 else (p >= lo) & (p < hi)
        cnt = int(np.sum(mask))
        if cnt > 0:
            pk = float(np.mean(p[mask]))
            yk = float(np.mean(y[mask]))
            wt = cnt / n
            rel += wt * ((pk - yk) ** 2)
            res += wt * ((yk - y_bar) ** 2)
    brier_raw = float(brier_score_loss(y, p))
    brier_binned = float(rel - res + unc)
    return {
        "brier": round(brier_raw, 6),
        "brier_binned": round(brier_binned, 6),
        "murphy_rel": round(float(rel), 6),
        "murphy_res": round(float(res), 6),
        "murphy_unc": round(float(unc), 6),
    }


def compute_probast_cox_calibration(
    y_true: Sequence[float] | np.ndarray,
    p_pred: Sequence[float] | np.ndarray,
    n_bins: int = 10,
) -> dict[str, float]:
    """PROBAST / TRIPOD Cox logistic recalibration slope, intercept, CITL, ECE, Murphy REL/RES/UNC, Brier & Log-Loss."""
    y = np.asarray(y_true, dtype=np.float64).ravel()
    p = np.clip(np.asarray(p_pred, dtype=np.float64).ravel(), 1e-5, 1.0 - 1e-5)
    n = int(y.size)
    if n < 5:
        return {
            "n": n, "cox_intercept": 0.0, "cox_slope": 1.0, "citl": 0.0,
            "ece": 0.0, "brier": 0.25, "log_loss": 0.6931,
            "murphy_rel": 0.0, "murphy_res": 0.0, "murphy_unc": 0.25, "murphy_brier_binned": 0.25,
        }

    logits = np.log(p / (1.0 - p))

    def _citl_obj(par: np.ndarray) -> float:
        lp = np.clip(par[0] + logits, -30.0, 30.0)
        prob = 1.0 / (1.0 + np.exp(-lp))
        bce = -float(np.mean(y * np.log(np.clip(prob, 1e-9, 1.0 - 1e-9)) + (1.0 - y) * np.log(np.clip(1.0 - prob, 1e-9, 1.0 - 1e-9))))
        return bce + 1e-6 * float(par[0] ** 2)

    res_citl = optimize.minimize(_citl_obj, x0=np.array([0.0]), bounds=[(-10.0, 10.0)], method="L-BFGS-B")
    citl_val = float(res_citl.x[0])

    def _cox_obj(par: np.ndarray) -> float:
        lp = np.clip(par[0] + par[1] * logits, -30.0, 30.0)
        prob = 1.0 / (1.0 + np.exp(-lp))
        bce = -float(np.mean(y * np.log(np.clip(prob, 1e-9, 1.0 - 1e-9)) + (1.0 - y) * np.log(np.clip(1.0 - prob, 1e-9, 1.0 - 1e-9))))
        return bce + 1e-6 * float(par[0] ** 2 + (par[1] - 1.0) ** 2)

    res_cox = optimize.minimize(
        _cox_obj,
        x0=np.array([citl_val, 1.0]),
        bounds=[(-10.0, 10.0), (0.05, 10.0)],
        method="L-BFGS-B",
    )
    cox_a = float(res_cox.x[0])
    cox_b = float(res_cox.x[1])

    edges = np.linspace(0.0, 1.0, max(2, int(n_bins)) + 1)
    ece = 0.0
    for b_idx in range(len(edges) - 1):
        lo, hi = edges[b_idx], edges[b_idx + 1]
        if b_idx == len(edges) - 2:
            mask = (p >= lo) & (p <= hi)
        else:
            mask = (p >= lo) & (p < hi)
        cnt = int(np.sum(mask))
        if cnt > 0:
            ece += (cnt / n) * abs(float(np.mean(y[mask])) - float(np.mean(p[mask])))

    brier = float(brier_score_loss(y, p))
    ll = float(log_loss(y, p, labels=[0.0, 1.0]))
    murphy = compute_murphy_brier_decomposition(y, p, n_bins=n_bins)
    return {
        "n": int(n),
        "cox_intercept": round(cox_a, 5),
        "cox_slope": round(cox_b, 5),
        "citl": round(citl_val, 5),
        "ece": round(float(ece), 5),
        "brier": round(brier, 5),
        "log_loss": round(ll, 5),
        "murphy_rel": murphy["murphy_rel"],
        "murphy_res": murphy["murphy_res"],
        "murphy_unc": murphy["murphy_unc"],
        "murphy_brier_binned": murphy["brier_binned"],
    }


def compute_vickers_elkin_dca(
    y_true: Sequence[float] | np.ndarray,
    p_pred: Sequence[float] | np.ndarray,
    thresholds: Sequence[float] = (0.55, 0.60, 0.65, 0.70, 0.75),
) -> dict[str, Any]:
    """Vickers-Elkin Decision Curve Analysis (line-free favored-side net benefit vs abstain & pick-all-home)."""
    y = np.asarray(y_true, dtype=np.float64).ravel()
    p = np.asarray(p_pred, dtype=np.float64).ravel()
    n = int(y.size)
    if n == 0:
        return {"n": 0, "home_base_rate": 0.5, "curves": [], "all_positive_vs_abstain": False, "all_beat_pick_all_home": False}

    fav_p = np.maximum(p, 1.0 - p)
    pick_home = p >= 0.5
    fav_hit = np.where(pick_home, y == 1.0, y == 0.0)
    home_tp = float(np.sum(y == 1.0))
    home_fp = float(np.sum(y == 0.0))

    curves: list[dict[str, float]] = []
    for pt in thresholds:
        pt_f = float(pt)
        wt = pt_f / max(1e-6, 1.0 - pt_f)
        act = fav_p >= pt_f
        tp = float(np.sum(act & fav_hit))
        fp = float(np.sum(act & (~fav_hit)))
        model_nb = (tp / n) - (fp / n) * wt
        all_home_nb = (home_tp / n) - (home_fp / n) * wt
        curves.append(
            {
                "threshold": round(pt_f, 3),
                "action_rate": round(float(np.mean(act)), 4),
                "model_net_benefit": round(float(model_nb), 5),
                "pick_all_home_net_benefit": round(float(all_home_nb), 5),
                "abstain_all_net_benefit": 0.0,
            }
        )

    return {
        "n": int(n),
        "home_base_rate": round(float(np.mean(y)), 5),
        "curves": curves,
        "all_positive_vs_abstain": all(c["model_net_benefit"] > 0.0 for c in curves),
        "all_beat_pick_all_home": all(c["model_net_benefit"] > c["pick_all_home_net_benefit"] for c in curves),
    }


def fit_predict_weighted_irls_huber(
    X_tr: np.ndarray | Sequence[Sequence[float]],
    y_tr: Sequence[float] | np.ndarray,
    X_te: np.ndarray | Sequence[Sequence[float]],
    sample_weights: Sequence[float] | np.ndarray | None = None,
    huber_delta: float = 1.345,
    l2_alpha: float = 10.0,
    max_iter: int = 35,
) -> np.ndarray:
    """Weighted IRLS Huber regression with unpenalized intercept on standardized predictors."""
    Xtr = np.asarray(X_tr, dtype=np.float64)
    Xte = np.asarray(X_te, dtype=np.float64)
    if Xtr.ndim == 1:
        Xtr = Xtr[:, None]
    if Xte.ndim == 1:
        Xte = Xte[:, None]
    y = np.asarray(y_tr, dtype=np.float64).ravel()
    n_tr, p_dim = Xtr.shape

    if sample_weights is None:
        w_base = np.ones(n_tr, dtype=np.float64)
    else:
        w_raw = np.maximum(np.asarray(sample_weights, dtype=np.float64).ravel(), 1e-8)
        w_base = w_raw / max(1e-12, float(np.mean(w_raw)))

    w_norm = w_base / np.sum(w_base)
    mu = np.sum(Xtr * w_norm[:, None], axis=0)
    var = np.sum(((Xtr - mu) ** 2) * w_norm[:, None], axis=0)
    sd = np.maximum(np.sqrt(var), 1e-6)
    Ztr = np.clip((Xtr - mu) / sd, -6.0, 6.0)
    Zte = np.clip((Xte - mu) / sd, -6.0, 6.0)

    B_tr = np.column_stack([np.ones(n_tr, dtype=np.float64), Ztr])
    B_te = np.column_stack([np.ones(Xte.shape[0], dtype=np.float64), Zte])

    pen = np.zeros((p_dim + 1, p_dim + 1), dtype=np.float64)
    idx = np.arange(1, p_dim + 1)
    pen[idx, idx] = max(1e-6, float(l2_alpha))

    w_tot = w_base.copy()
    beta = np.linalg.solve(B_tr.T @ (w_tot[:, None] * B_tr) + pen, B_tr.T @ (w_tot * y))
    delta = max(0.25, float(huber_delta))

    for _ in range(max(1, int(max_iter))):
        resid = y - (B_tr @ beta)
        med_r = float(np.median(resid))
        mad = float(np.median(np.abs(resid - med_r))) / 0.6745
        scale = max(mad, float(np.std(resid)) * 0.25, 1e-4)
        u = np.abs(resid) / scale
        w_huber = np.where(u <= delta, 1.0, delta / np.maximum(u, 1e-9))
        w_tot = w_base * w_huber
        beta_new = np.linalg.solve(B_tr.T @ (w_tot[:, None] * B_tr) + pen, B_tr.T @ (w_tot * y))
        diff = float(np.max(np.abs(beta_new - beta)))
        beta = beta_new
        if diff < 1e-6:
            break

    return B_te @ beta


def run_adaptive_conformal_intervals(
    y_true: Sequence[float] | np.ndarray,
    y_pred: Sequence[float] | np.ndarray,
    target_coverage: float = 0.90,
    gamma: float = 0.02,
    window: int = 250,
) -> dict[str, Any]:
    """Online Gibbs & Candes (2021) Adaptive Conformal Inference (zero lookahead)."""
    yt = np.asarray(y_true, dtype=np.float64).ravel()
    yp = np.asarray(y_pred, dtype=np.float64).ravel()
    n = int(yt.size)
    alpha_target = 1.0 - float(target_coverage)
    if n < 25:
        return {"target_coverage": float(target_coverage), "realized_coverage": 0.0, "coverage_error": -float(target_coverage), "mean_half_width": 0.0, "n_eval": 0}

    warmup = min(50, max(15, n // 12))
    alpha_t = alpha_target
    hist: deque[float] = deque(maxlen=max(25, int(window)))
    covered_flags: list[float] = []
    radii: list[float] = []

    for i in range(n):
        abs_e = abs(float(yt[i] - yp[i]))
        if i >= warmup:
            q_lvl = float(np.clip(1.0 - alpha_t, 0.0, 1.0))
            rad = float(np.quantile(list(hist), q_lvl))
            cov = 1.0 if abs_e <= rad + 1e-9 else 0.0
            err_t = 1.0 - cov
            covered_flags.append(cov)
            radii.append(rad)
            alpha_t = float(np.clip(alpha_t + float(gamma) * (alpha_target - err_t), 0.005, 0.50))
        hist.append(abs_e)

    realized = float(np.mean(covered_flags)) if covered_flags else 0.0
    return {
        "target_coverage": round(float(target_coverage), 4),
        "realized_coverage": round(realized, 4),
        "coverage_error": round(realized - float(target_coverage), 4),
        "mean_half_width": round(float(np.mean(radii)), 3) if radii else 0.0,
        "n_eval": int(len(covered_flags)),
    }


def compute_receiver_spatial_leverage(
    avg_separation: float,
    avg_cushion: float,
    wopr_proxy: float,
) -> float:
    """Spatial RFID receiver leverage: `(separation / max(1.0, cushion)) * WOPR`."""
    return float((float(avg_separation) / max(1.0, float(avg_cushion))) * float(wopr_proxy))


def _fit_eval_logistic_walkforward(
    df: pd.DataFrame,
    seasons_eval: Sequence[int],
    feat_cols: Sequence[str],
    base_l2: float,
    adaptive_l2: bool = True,
    synergy_pair: tuple[str, str] | None = None,
    l1_ratio: float = 0.0,
    solver: str = "lbfgs",
    max_iter: int = 500,
) -> dict[int, np.ndarray]:
    """Strictly causal expanding walk-forward logistic evaluator returning OOS probs per index."""
    out: dict[int, np.ndarray] = {}
    f_list = list(feat_cols)
    for szn in seasons_eval:
        tr = df[df["season"] < int(szn)]
        te = df[df["season"] == int(szn)]
        if len(tr) < 100 or len(te) == 0:
            continue
        imp = SimpleImputer(strategy="median")
        sc = StandardScaler()
        X_tr_raw = imp.fit_transform(tr[f_list])
        X_te_raw = imp.transform(te[f_list])
        Z_tr = np.clip(sc.fit_transform(X_tr_raw), -5.0, 5.0)
        Z_te = np.clip(sc.transform(X_te_raw), -5.0, 5.0)

        if synergy_pair is not None and synergy_pair[0] in f_list and synergy_pair[1] in f_list:
            i_a = f_list.index(synergy_pair[0])
            i_b = f_list.index(synergy_pair[1])
            syn_tr_raw = Z_tr[:, i_a] * Z_tr[:, i_b]
            syn_te_raw = Z_te[:, i_a] * Z_te[:, i_b]
            orth_tr, orth_te, _ = orthogonalize_feature_gram_schmidt(Z_tr, syn_tr_raw, Z_te, syn_te_raw)
            o_sd = max(float(np.std(orth_tr)), 1e-6)
            Z_tr = np.column_stack([Z_tr, np.clip(orth_tr / o_sd, -5.0, 5.0)])
            Z_te = np.column_stack([Z_te, np.clip(orth_te / o_sd, -5.0, 5.0)])

        l2_eff = compute_sample_adaptive_l2(base_l2, len(tr), 1200) if adaptive_l2 else float(base_l2)
        c_val = 1.0 / max(1e-6, l2_eff)
        y_tr = tr["home_win"].to_numpy(dtype=np.float64)
        clf = LogisticRegression(
            C=c_val,
            l1_ratio=float(l1_ratio),
            solver=solver,
            max_iter=int(max_iter),
            random_state=42,
        )
        clf.fit(Z_tr, y_tr)
        p_te = np.clip(clf.predict_proba(Z_te)[:, 1], 1e-5, 1.0 - 1e-5)
        for idx_r, pv in zip(te.index.to_numpy(), p_te):
            out[int(idx_r)] = np.array([float(pv)], dtype=np.float64)
    return out


def _eval_prob_slice(y_arr: np.ndarray, p_arr: np.ndarray) -> dict[str, Any]:
    acc = float(np.mean((p_arr >= 0.5) == (y_arr >= 0.5)))
    brier = float(brier_score_loss(y_arr, p_arr))
    ll = float(log_loss(y_arr, p_arr, labels=[0.0, 1.0]))
    probast = compute_probast_cox_calibration(y_arr, p_arr)
    return {
        "n": int(len(y_arr)),
        "accuracy": round(acc, 5),
        "brier": round(brier, 5),
        "log_loss": round(ll, 5),
        "cox_slope": probast["cox_slope"],
        "cox_intercept": probast["cox_intercept"],
        "citl": probast["citl"],
        "ece": probast["ece"],
    }


def run_line_free_omega_v3_zero_peek_benchmark(df_games: pd.DataFrame) -> dict[str, Any]:
    """Run strict zero-peek (tune 2016-2021 -> blind eval 2022-2026) line-free Omega v3.0 benchmark."""
    if df_games.empty:
        return {"ok": False, "reason": "empty_games_matrix"}

    sub = df_games[(df_games["is_settled"] == 1) & df_games["home_win"].notna()].copy()
    sub = sub.sort_values(["season", "week", "game_id"]).reset_index(drop=True)
    feat_15 = [c for c in LINE_FREE_BASELINE_15_FEATURES if c in sub.columns]
    forbidden_market = {"spread_line", "total_line", "market_home_ml_prob", "abs_spread", "is_home_dog"}
    assert forbidden_market.isdisjoint(set(feat_15)), "Market columns leaked into line-free spine"

    # 1. Zero-Peek Inner Development Window (2016-2021 ONLY -> zero peek at 2022-2026)
    dev_df = sub[sub["season"] <= 2021].copy().reset_index(drop=True)
    dev_eval_seasons = [2017, 2018, 2019, 2020, 2021]

    def _dev_brier(f_cols: Sequence[str], b_l2: float, adaptive_l2: bool = True, syn: tuple[str, str] | None = None) -> float:
        preds = _fit_eval_logistic_walkforward(dev_df, dev_eval_seasons, f_cols, b_l2, adaptive_l2, syn)
        idxs = sorted(preds.keys())
        y_v = dev_df.loc[idxs, "home_win"].to_numpy(dtype=np.float64)
        p_v = np.array([float(preds[i][0]) for i in idxs], dtype=np.float64)
        return float(brier_score_loss(y_v, p_v))

    dev_baseline_brier = _dev_brier(feat_15, 130.0, adaptive_l2=False)
    dev_adaptive_brier = _dev_brier(feat_15, 130.0, adaptive_l2=True)

    # Sequential backward simplicity pruning strictly on 2017-2021 dev
    cur_feats = list(feat_15)
    cur_brier = dev_adaptive_brier
    mutation_log: list[dict[str, Any]] = [
        {"step": 0, "name": "v2_baseline_15_static_l2", "loss": round(dev_baseline_brier, 6), "status": "baseline"},
        {"step": 1, "name": "sample_adaptive_l2_sqrt_1200", "loss": round(dev_adaptive_brier, 6), "status": "keep" if dev_adaptive_brier <= dev_baseline_brier else "discard"},
    ]
    if dev_adaptive_brier > dev_baseline_brier:
        cur_brier = dev_baseline_brier

    step_no = 2
    while len(cur_feats) > 10:
        best_cand = None
        best_l = cur_brier
        for candidate_drop in cur_feats:
            trial_f = [c for c in cur_feats if c != candidate_drop]
            trial_l = _dev_brier(trial_f, 130.0, adaptive_l2=True)
            if trial_l < best_l - 1e-6:
                best_l = trial_l
                best_cand = candidate_drop
        if best_cand is None:
            break
        cur_feats.remove(best_cand)
        cur_brier = best_l
        mutation_log.append(
            {"step": step_no, "name": f"prune_{best_cand}", "loss": round(best_l, 6), "status": "keep"}
        )
        step_no += 1

    # Test Agent-R rollout + first-error splice strictly on 2017-2021 dev
    syn_pair = ("f1_net_epa_ewma_diff", "f3_qb_qbr_lag_diff") if ("f1_net_epa_ewma_diff" in cur_feats and "f3_qb_qbr_lag_diff" in cur_feats) else (cur_feats[0], cur_feats[1])
    noise_pair = (cur_feats[-1], cur_feats[-2])
    rollout_step1_loss = _dev_brier(cur_feats, 130.0, adaptive_l2=True, syn=syn_pair)
    # Deliberately test a bloated uncoupled step 2 (higher penalty / noisy interaction feature)
    extra_col_feats = list(cur_feats) + ([c for c in feat_15 if c not in cur_feats][:1])
    rollout_step2_loss = _dev_brier(extra_col_feats, 50.0, adaptive_l2=False, syn=noise_pair)

    siblings = []
    for l2_cand in (95.0, 115.0, 125.0, 145.0):
        sib_loss = _dev_brier(cur_feats, l2_cand, adaptive_l2=True, syn=syn_pair)
        siblings.append({"name": f"coupled_adaptive_l2_{int(l2_cand)}_with_gs_synergy", "loss": sib_loss, "l2": l2_cand})

    splice_res = detect_first_error_and_splice_branch(
        rollout_steps=[
            {"name": "gs_roster_qb_synergy", "loss": rollout_step1_loss},
            {"name": "noisy_under_reg_interaction", "loss": rollout_step2_loss},
        ],
        baseline_loss=cur_brier,
        sibling_mutations=siblings,
    )
    use_synergy = bool(splice_res["spliced_loss"] <= cur_brier + 5e-5)
    frozen_base_l2 = 125.0
    if use_synergy:
        best_sib = min(siblings, key=lambda s: float(s["loss"]))
        frozen_base_l2 = float(best_sib["l2"])

    # 2. Freeze Architecture after 2021 & Evaluate Expanding Walk-Forward Across 2017-2026
    all_eval_seasons = sorted(int(s) for s in sub["season"].unique() if int(s) >= 2017)

    p_v2_map = _fit_eval_logistic_walkforward(
        sub, all_eval_seasons, feat_15, 130.0, adaptive_l2=False, synergy_pair=None
    )
    p_greedy_map = _fit_eval_logistic_walkforward(sub, all_eval_seasons, cur_feats, 130.0, True, None)
    p_fam1_map = _fit_eval_logistic_walkforward(sub, all_eval_seasons, cur_feats, frozen_base_l2, True, syn_pair if use_synergy else None)
    p_fam2_map = _fit_eval_logistic_walkforward(
        sub, all_eval_seasons, cur_feats, frozen_base_l2 * 0.9, True, None, l1_ratio=0.25, solver="saga", max_iter=800
    )

    # Family 3: Weighted IRLS Huber Margin Regressor -> BrowseConf 5-Node GH Discrete Score-PMF
    p_fam3_map: dict[int, float] = {}
    for szn in all_eval_seasons:
        tr = sub[sub["season"] < int(szn)]
        te = sub[sub["season"] == int(szn)]
        if len(tr) < 100 or len(te) == 0:
            continue
        imp = SimpleImputer(strategy="median")
        Xtr_h = imp.fit_transform(tr[cur_feats])
        Xte_h = imp.transform(te[cur_feats])
        y_margin_tr = pd.to_numeric(tr["margin"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
        age_tr = int(szn) - tr["season"].to_numpy(dtype=np.float64)
        w_tr = 2.0 ** (-age_tr / 6.5)
        l2_h = compute_sample_adaptive_l2(frozen_base_l2 * 1.4, len(tr), 1200)
        mu_tr_hat = fit_predict_weighted_irls_huber(Xtr_h, y_margin_tr, Xtr_h, sample_weights=w_tr, l2_alpha=l2_h)
        resid_std = float(np.clip(np.std(y_margin_tr - mu_tr_hat), 10.5, 16.0))
        mu_te_hat = fit_predict_weighted_irls_huber(Xtr_h, y_margin_tr, Xte_h, sample_weights=w_tr, l2_alpha=l2_h)
        probs_te = browseconf_5node_gh_score_pmf_win_prob(mu_te_hat, sigma_aleatoric=resid_std, sigma_epistemic=1.6, key_number_boost=0.12)
        for idx_r, pv in zip(te.index.to_numpy(), probs_te):
            p_fam3_map[int(idx_r)] = float(pv)

    # Causal GRPO-LOO + Acme WPO KL pooling across Families 1, 2, 3 using strictly prior OOS Brier
    eval_idxs = sorted(set(p_v2_map.keys()) & set(p_fam1_map.keys()) & set(p_fam2_map.keys()) & set(p_fam3_map.keys()))
    p_master = np.zeros(len(eval_idxs), dtype=np.float64)
    ev_sub = sub.loc[eval_idxs].copy().reset_index(drop=True)

    p_v2 = np.array([float(p_v2_map[i][0]) for i in eval_idxs], dtype=np.float64)
    p_gr = np.array([float(p_greedy_map[i][0]) for i in eval_idxs], dtype=np.float64)
    p_f1 = np.array([float(p_fam1_map[i][0]) for i in eval_idxs], dtype=np.float64)
    p_f2 = np.array([float(p_fam2_map[i][0]) for i in eval_idxs], dtype=np.float64)
    p_f3 = np.array([float(p_fam3_map[i]) for i in eval_idxs], dtype=np.float64)
    y_all = ev_sub["home_win"].to_numpy(dtype=np.float64)

    last_kl_info: dict[str, Any] = {}
    for szn in all_eval_seasons:
        cur_mask = ev_sub["season"].to_numpy(dtype=int) == int(szn)
        prior_mask = ev_sub["season"].to_numpy(dtype=int) < int(szn)
        if int(np.sum(cur_mask)) == 0:
            continue
        if int(np.sum(prior_mask)) < 80:
            w_ens = np.array([1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0], dtype=np.float64)
        else:
            yp = y_all[prior_mask]
            r1 = -float(brier_score_loss(yp, p_f1[prior_mask]))
            r2 = -float(brier_score_loss(yp, p_f2[prior_mask]))
            r3 = -float(brier_score_loss(yp, p_f3[prior_mask]))
            kl_res = compute_grpo_loo_kl_ensemble_weights([r1, r2, r3], tau_kl=0.0018, neg_damping=0.5, clip_log_ratio=3.0)
            w_ens = np.asarray(kl_res["weights"], dtype=np.float64)
            last_kl_info = kl_res
        p_master[cur_mask] = w_ens[0] * p_f1[cur_mask] + w_ens[1] * p_f2[cur_mask] + w_ens[2] * p_f3[cur_mask]

    p_master = np.clip(p_master, 1e-5, 1.0 - 1e-5)

    # Evaluate across exact windows: 2017-2025 full OOS, 2022-2025 unseen holdout, 2026 W1-W11 holdout
    szn_arr = ev_sub["season"].to_numpy(dtype=int)
    m_17_25 = (szn_arr >= 2017) & (szn_arr <= 2025)
    m_22_25 = (szn_arr >= 2022) & (szn_arr <= 2025)
    m_26 = szn_arr == 2026

    def _bundle(mask: np.ndarray) -> dict[str, Any]:
        if int(np.sum(mask)) == 0:
            return {"n": 0}
        ym = y_all[mask]
        loss_v2 = (p_v2[mask] - ym) ** 2
        loss_v3 = (p_master[mask] - ym) ** 2
        return {
            "n": int(np.sum(mask)),
            "v2_baseline": _eval_prob_slice(ym, p_v2[mask]),
            "greedy_pruned": _eval_prob_slice(ym, p_gr[mask]),
            "v3_family1_l2_state_space": _eval_prob_slice(ym, p_f1[mask]),
            "v3_family2_elastic_net_glm": _eval_prob_slice(ym, p_f2[mask]),
            "v3_family3_huber_browseconf": _eval_prob_slice(ym, p_f3[mask]),
            "v3_master_grpo_kl": _eval_prob_slice(ym, p_master[mask]),
            "dm_v3_vs_v2_brier": compute_paired_diebold_mariano(loss_v3, loss_v2, max_lag=8),
            "dca_v3_master": compute_vickers_elkin_dca(ym, p_master[mask]),
        }

    return {
        "ok": True,
        "line_free_verified": True,
        "dev_tune_window": "2016-2021 (walk-forward 2017-2021)",
        "baseline_features_15": feat_15,
        "pruned_features": cur_feats,
        "pruned_feature_count": int(len(cur_feats)),
        "dev_baseline_brier": round(dev_baseline_brier, 6),
        "dev_adaptive_brier": round(dev_adaptive_brier, 6),
        "dev_pruned_brier": round(cur_brier, 6),
        "dev_mutation_log": mutation_log,
        "agent_r_splice_result": splice_res,
        "use_orthogonal_synergy": use_synergy,
        "frozen_base_l2": frozen_base_l2,
        "last_grpo_kl_weights": last_kl_info,
        "oos_2017_2025": _bundle(m_17_25),
        "unseen_holdout_2022_2025": _bundle(m_22_25),
        "holdout_2026": _bundle(m_26),
    }


def run_ngs_rfid_nonstationary_huber_aci_benchmark(
    repo_root: Path = REPO_ROOT,
    half_life_seasons: float = 4.5,
) -> dict[str, Any]:
    """Run causal NGS RFID receiving benchmark (2018-2026 OOS) with Meta ARE weighting, GS spatial leverage, Huber & ACI."""
    ngs_p = Path(repo_root) / "data" / "nflverse" / "ngs_receiving_2016_2026.csv.gz"
    if not ngs_p.is_file():
        return {"ok": False, "reason": "ngs_receiving_missing"}

    df = pd.read_csv(ngs_p, low_memory=False)
    for c in ("season", "week", "yards", "targets", "receptions", "catch_percentage", "avg_separation", "avg_cushion", "percent_share_of_intended_air_yards", "avg_yac_above_expectation"):
        df[c] = pd.to_numeric(df.get(c), errors="coerce")

    df = df[(df["week"] > 0) & df["season"].notna() & df["yards"].notna()].copy()
    df["season"] = df["season"].astype(int)
    df["week"] = df["week"].astype(int)
    df["player_key"] = df["player_gsis_id"].fillna(df["player_display_name"]).astype(str)
    df = df.sort_values(["player_key", "season", "week"]).reset_index(drop=True)

    g = df.groupby("player_key")
    df["lag_gp"] = g.cumcount()
    df["lag_yards"] = g["yards"].transform(lambda s: s.shift(1).expanding(min_periods=1).mean())
    df["lag_l3_yards"] = g["yards"].transform(lambda s: s.shift(1).rolling(3, min_periods=1).mean())
    df["lag_ewm_yards"] = g["yards"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean())
    df["lag_targets"] = g["targets"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean())
    df["lag_receptions"] = g["receptions"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean())
    df["lag_catch_pct"] = g["catch_percentage"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean())
    df["lag_sep"] = g["avg_separation"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean())
    df["lag_cush"] = g["avg_cushion"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean())
    df["lag_air_share"] = g["percent_share_of_intended_air_yards"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean())
    df["lag_yac_oe"] = g["avg_yac_above_expectation"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean())

    wopr = 0.7 * (df["lag_targets"].fillna(4.0) / 10.0).clip(0.05, 1.5) + 0.3 * (df["lag_air_share"].fillna(18.0) / 100.0).clip(0.01, 0.8)
    df["raw_spatial_leverage"] = [
        compute_receiver_spatial_leverage(sep if pd.notna(sep) else 2.8, cush if pd.notna(cush) else 6.0, wp)
        for sep, cush, wp in zip(df["lag_sep"], df["lag_cush"], wopr)
    ]

    ev_df = df[(df["lag_gp"] >= 3) & df["lag_yards"].notna()].copy()
    ev_df = ev_df.sort_values(["season", "week", "player_key"]).reset_index(drop=True)

    base_cols = [
        "lag_yards",
        "lag_l3_yards",
        "lag_ewm_yards",
        "lag_targets",
        "lag_receptions",
        "lag_catch_pct",
        "lag_sep",
        "lag_cush",
        "lag_air_share",
        "lag_yac_oe",
    ]
    eval_seasons = sorted(int(s) for s in ev_df["season"].unique() if int(s) >= 2018)
    hl = max(0.5, float(half_life_seasons))

    oos_records: list[tuple[int, int, float, float, float, float]] = []
    for szn in eval_seasons:
        tr = ev_df[ev_df["season"] < int(szn)]
        te = ev_df[ev_df["season"] == int(szn)]
        if len(tr) < 200 or len(te) == 0:
            continue
        imp = SimpleImputer(strategy="median")
        Xtr_b = imp.fit_transform(tr[base_cols])
        Xte_b = imp.transform(te[base_cols])
        sc = StandardScaler()
        Ztr_b = np.clip(sc.fit_transform(Xtr_b), -5.0, 5.0)
        Zte_b = np.clip(sc.transform(Xte_b), -5.0, 5.0)

        orth_tr, orth_te, _ = orthogonalize_feature_gram_schmidt(
            Ztr_b, tr["raw_spatial_leverage"].to_numpy(dtype=np.float64),
            Zte_b, te["raw_spatial_leverage"].to_numpy(dtype=np.float64),
        )
        o_sd = max(float(np.std(orth_tr)), 1e-6)
        Xtr_full = np.column_stack([Ztr_b, np.clip(orth_tr / o_sd, -5.0, 5.0)])
        Xte_full = np.column_stack([Zte_b, np.clip(orth_te / o_sd, -5.0, 5.0)])

        ytr = tr["yards"].to_numpy(dtype=np.float64)
        yte = te["yards"].to_numpy(dtype=np.float64)
        p_naive = np.maximum(0.0, te["lag_yards"].to_numpy(dtype=np.float64))

        ols = Ridge(alpha=1e-2).fit(Ztr_b, ytr)
        p_ols = np.maximum(0.0, ols.predict(Zte_b))

        age = int(szn) - tr["season"].to_numpy(dtype=np.float64)
        w_rec = 2.0 ** (-age / hl)
        p_v3 = np.maximum(0.0, fit_predict_weighted_irls_huber(Xtr_full, ytr, Xte_full, sample_weights=w_rec, huber_delta=1.345, l2_alpha=25.0))

        for s_v, w_v, yt_v, pn_v, po_v, pv3_v in zip(te["season"], te["week"], yte, p_naive, p_ols, p_v3):
            oos_records.append((int(s_v), int(w_v), float(yt_v), float(pn_v), float(po_v), float(pv3_v)))

    if not oos_records:
        return {"ok": False, "reason": "no_rfid_oos_folds"}

    arr = np.asarray(oos_records, dtype=np.float64)
    y_all = arr[:, 2]
    pn_all = arr[:, 3]
    po_all = arr[:, 4]
    pv3_all = arr[:, 5]

    ae_naive = np.abs(y_all - pn_all)
    ae_ols = np.abs(y_all - po_all)
    ae_v3 = np.abs(y_all - pv3_all)

    se_naive = (y_all - pn_all) ** 2
    se_ols = (y_all - po_all) ** 2
    se_v3 = (y_all - pv3_all) ** 2

    aci_80 = run_adaptive_conformal_intervals(y_all, pv3_all, target_coverage=0.80, gamma=0.02, window=250)
    aci_90 = run_adaptive_conformal_intervals(y_all, pv3_all, target_coverage=0.90, gamma=0.02, window=250)

    return {
        "ok": True,
        "half_life_seasons": hl,
        "n_oos_player_weeks": int(len(y_all)),
        "naive_mae": round(float(np.mean(ae_naive)), 4),
        "ols_mae": round(float(np.mean(ae_ols)), 4),
        "v3_rfid_mae": round(float(np.mean(ae_v3)), 4),
        "naive_rmse": round(float(math.sqrt(float(np.mean(se_naive)))), 4),
        "ols_rmse": round(float(math.sqrt(float(np.mean(se_ols)))), 4),
        "v3_rfid_rmse": round(float(math.sqrt(float(np.mean(se_v3)))), 4),
        "dm_mae_v3_vs_naive": compute_paired_diebold_mariano(ae_v3, ae_naive, max_lag=12),
        "dm_mae_v3_vs_ols": compute_paired_diebold_mariano(ae_v3, ae_ols, max_lag=12),
        "dm_mse_v3_vs_naive": compute_paired_diebold_mariano(se_v3, se_naive, max_lag=12),
        "dm_mse_v3_vs_ols": compute_paired_diebold_mariano(se_v3, se_ols, max_lag=12),
        "aci_80": aci_80,
        "aci_90": aci_90,
    }


__all__ = [
    "LINE_FREE_BASELINE_15_FEATURES",
    "compute_sample_adaptive_l2",
    "orthogonalize_feature_gram_schmidt",
    "detect_first_error_and_splice_branch",
    "browseconf_5node_gh_score_pmf_win_prob",
    "compute_grpo_loo_kl_ensemble_weights",
    "compute_paired_diebold_mariano",
    "compute_murphy_brier_decomposition",
    "compute_probast_cox_calibration",
    "compute_vickers_elkin_dca",
    "fit_predict_weighted_irls_huber",
    "run_adaptive_conformal_intervals",
    "run_locally_weighted_aci",
    "compute_receiver_spatial_leverage",
    "run_line_free_omega_v3_zero_peek_benchmark",
    "run_ngs_rfid_nonstationary_huber_aci_benchmark",
]
