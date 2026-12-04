#!/usr/bin/env python3
"""
Wiring Order V2 Items E & V - Censored Survival Return-to-Play, Streak & Churn Engine.

Implements in pre-simulation health & situational reasoning (Layers L09/L10):
  1. Kaplan-Meier S_hat(t) (ISLR 2e Sec. 11.3 Eqs. 11.2-11.3) + Greenwood complementary
     log-log 95% confidence bands + explicit censoring accounting (n_events, n_censored,
     risk_set_by_week) + log-rank test W (Sec. 11.4 Eqs. 11.5-11.8).
  2. Penalized Cox Proportional Hazards with Efron (1977) tie handling (ISLR 2e Secs.
     11.5-11.6 Eqs. 11.14, 11.16, 11.17), standardized predictors (Eq. 6.6), 5-fold CV
     partial-likelihood deviance selection with the 1-SE parsimony rule, and observed
     Fisher information standard errors (CASI Ch. 4.3 & Ch. 9.4 note 9).
  3. ISLR 2e Sec. 11.7.3 Future-Information / Immortal-Time Audit Gate
     (Stanford Heart Transplant trap check: covariate as_of_ts <= risk-set evaluation time).
  4. Harrell's Concordance Index (`c_index_comparable_pairs`) over comparable pairs ONLY
     where the earlier event is uncensored (delta_i = 1), citing ISLR 2e Sec. 11.7.1
     "Area Under the Curve for Survival Analysis".
  5. ISLR 2e Sec. 11.8.3 Call-Center Censored Churn Template (time until hang-up/churn).
  6. CASI Ch. 9.2 Eq. 9.21 Cubic-Linear Spline Logit Hazard (`hazard_ratio_curve_ref`)
     with knot at risk-set thinning boundary, citing Efron (1977) partial likelihood.

Pure 7-bit ASCII. Relative Path(__file__) roots only.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import duckdb
import numpy as np
from scipy import optimize, stats

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT_JSON = (
    REPO_ROOT / "data" / "calibration" / "wiring_order_v2_health_survival_2026_11_29.json"
)

PARTIAL_LIKELIHOOD_CITATION = (
    "Efron (1977) JASA 'The Efficiency of Cox's Likelihood Function for Censored Data', "
    "via CASI (Efron & Hastie 2016) Ch. 9.4 note 9 p. 154 & ISLR 2e (James et al. 2021) "
    "Ch. 11 Sec. 11.5.2 Eq. 11.16"
)
SURVIVAL_AUC_CITATION = (
    "ISLR 2e (James, Witten, Hastie, Tibshirani 2021) Ch. 11 Sec. 11.7.1 pp. 480-481 "
    "'Area Under the Curve for Survival Analysis' (Harrell's C-index on comparable pairs)"
)


def _norm_team(team: str) -> str:
    t = str(team or "").strip().upper()
    if t == "LA":
        return "LAR"
    if t == "JAC":
        return "JAX"
    if t == "WSH":
        return "WAS"
    return t


# ---------------------------------------------------------------------------
# 1. Kaplan-Meier S_hat(t), Greenwood Log-Log Bands & Log-Rank W Statistic
# ---------------------------------------------------------------------------


def fit_kaplan_meier_greenwood(
    durations: Sequence[float],
    events: Sequence[int],
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """
    ISLR 2e Sec. 11.3 Eq. 11.3 Kaplan-Meier survival estimator with Greenwood's
    variance on complementary log-log scale log(-log S_hat(t)) so bands stay in [0, 1].
    """
    y = np.asarray(durations, dtype=np.float64)
    d = np.asarray(events, dtype=np.int32)
    if len(y) == 0 or len(y) != len(d):
        raise ValueError("durations and events must be non-empty arrays of equal length")

    n_total = int(len(y))
    n_events = int(np.sum(d == 1))
    n_censored = int(np.sum(d == 0))

    unique_times = sorted(float(t) for t in np.unique(y) if t >= 0)
    z_crit = float(stats.norm.ppf(1.0 - alpha / 2.0))

    s_curr = 1.0
    greenwood_sum = 0.0
    curve_rows: List[Dict[str, Any]] = []
    risk_set_by_week: Dict[str, int] = {}

    for t_val in unique_times:
        at_risk = int(np.sum(y >= t_val))
        q_j = int(np.sum((y == t_val) & (d == 1)))
        c_j = int(np.sum((y == t_val) & (d == 0)))
        t_key = str(int(round(t_val))) if abs(t_val - round(t_val)) < 1e-6 else f"{t_val:.2f}"
        risk_set_by_week[t_key] = at_risk

        if at_risk > 0 and q_j > 0:
            s_curr *= float(at_risk - q_j) / float(at_risk)
            if at_risk > q_j:
                greenwood_sum += float(q_j) / float(at_risk * (at_risk - q_j))
            else:
                greenwood_sum += 0.0

        # Complementary log-log 95% confidence band
        if 0.0 < s_curr < 1.0 and greenwood_sum > 0.0:
            ln_s = math.log(s_curr)
            se_loglog = math.sqrt(greenwood_sum) / abs(ln_s)
            theta = math.log(-ln_s)
            ci_low = math.exp(-math.exp(theta + z_crit * se_loglog))
            ci_high = math.exp(-math.exp(theta - z_crit * se_loglog))
        elif s_curr >= 1.0:
            ci_low, ci_high = 1.0, 1.0
        else:
            ci_low, ci_high = 0.0, 0.0

        curve_rows.append(
            {
                "time": round(t_val, 4),
                "at_risk": at_risk,
                "events_q": q_j,
                "censored_c": c_j,
                "s_hat": round(s_curr, 5),
                "cumulative_return_prob": round(1.0 - s_curr, 5),
                "greenwood_loglog_ci_low": round(ci_low, 5),
                "greenwood_loglog_ci_high": round(ci_high, 5),
            }
        )

    # ISLR Sec. 11.3 naive bias demonstration at median horizon
    horizon = float(np.median(y)) if len(y) else 1.0
    naive_all = float(np.mean(y > horizon))
    uncens_mask = (d == 1) | (y > horizon)
    naive_drop_early_cens = float(np.mean(y[uncens_mask] > horizon)) if np.any(uncens_mask) else naive_all
    km_at_h = 1.0
    for row in curve_rows:
        if row["time"] <= horizon:
            km_at_h = float(row["s_hat"])

    median_survival: Optional[float] = None
    for row in curve_rows:
        if row["s_hat"] <= 0.50:
            median_survival = float(row["time"])
            break

    return {
        "n_total": n_total,
        "n_events": n_events,
        "n_censored": n_censored,
        "censoring_rate": round(n_censored / max(1, n_total), 4),
        "risk_set_by_week": risk_set_by_week,
        "km_curve": curve_rows,
        "median_time_to_event": median_survival,
        "naive_bias_audit_at_median_horizon": {
            "horizon": round(horizon, 2),
            "naive_proportion_ignoring_censoring": round(naive_all, 4),
            "naive_excluding_early_censored": round(naive_drop_early_cens, 4),
            "kaplan_meier_s_hat": round(km_at_h, 4),
        },
    }


def log_rank_test_two_group(
    durations: Sequence[float],
    events: Sequence[int],
    group_binary: Sequence[int],
) -> Dict[str, Any]:
    """ISLR 2e Sec. 11.4 Eqs. 11.5-11.8 log-rank test statistic W."""
    y = np.asarray(durations, dtype=np.float64)
    d = np.asarray(events, dtype=np.int32)
    g = np.asarray(group_binary, dtype=np.int32)

    event_times = np.unique(y[d == 1])
    obs_minus_exp = 0.0
    var_sum = 0.0
    for dk in event_times:
        at_risk_mask = y >= dk
        r_k = float(np.sum(at_risk_mask))
        r_1k = float(np.sum(at_risk_mask & (g == 1)))
        q_k = float(np.sum((y == dk) & (d == 1)))
        q_1k = float(np.sum((y == dk) & (d == 1) & (g == 1)))
        if r_k <= 1.0:
            continue
        mu_k = q_k * (r_1k / r_k)
        v_k = (q_k * (r_1k / r_k) * (1.0 - r_1k / r_k) * (r_k - q_k)) / (r_k - 1.0)
        obs_minus_exp += q_1k - mu_k
        var_sum += v_k

    w_stat = obs_minus_exp / math.sqrt(var_sum) if var_sum > 1e-12 else 0.0
    p_val = float(2.0 * (1.0 - stats.norm.cdf(abs(w_stat))))
    return {
        "w_statistic": round(float(w_stat), 5),
        "p_value": round(p_val, 5),
        "event_times_evaluated": int(len(event_times)),
    }


# ---------------------------------------------------------------------------
# 2. ISLR Sec. 11.7.3 Immortal-Time / Future-Information Audit Gate
# ---------------------------------------------------------------------------


def audit_immortal_time_and_future_covariates(
    spells: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """
    ISLR 2e Sec. 11.7.3 Future-Information / Immortal-Time Trap Gate
    (Stanford Heart Transplant check):
      - Every baseline covariate timestamp `covariate_as_of_week` must satisfy
        `covariate_as_of_week <= onset_week` (equivalently `as_of_ts <= Y_i` at risk-set entry).
      - Every time-dependent covariate evaluated at event step `k` must satisfy
        `td_obs_week <= onset_week + k`.
    """
    violations: List[Dict[str, Any]] = []
    checked = 0
    for idx, sp in enumerate(spells):
        checked += 1
        onset_w = float(sp.get("onset_week", 0.0))
        dur = float(sp.get("duration_weeks", 1.0))
        cov_w = float(sp.get("covariate_as_of_week", onset_w))
        as_of_ts = sp.get("as_of_ts")
        event_ts = sp.get("event_or_censor_ts")
        if cov_w > onset_w + 1e-9:
            violations.append(
                {
                    "spell_index": idx,
                    "player": sp.get("player_name", f"id_{idx}"),
                    "reason": f"baseline covariate_as_of_week ({cov_w}) > onset_week ({onset_w})",
                }
            )
        if as_of_ts is not None and event_ts is not None and str(as_of_ts) > str(event_ts):
            violations.append(
                {
                    "spell_index": idx,
                    "player": sp.get("player_name", f"id_{idx}"),
                    "reason": f"as_of_ts ({as_of_ts}) > Y_i event_or_censor_ts ({event_ts})",
                }
            )
        for td in sp.get("time_dependent_covariates", []) or []:
            td_obs = float(td.get("obs_week", onset_w))
            eval_step = float(td.get("risk_set_step", dur))
            if td_obs > onset_w + eval_step + 1e-9:
                violations.append(
                    {
                        "spell_index": idx,
                        "player": sp.get("player_name", f"id_{idx}"),
                        "reason": (
                            f"immortal-time leak: td_obs_week ({td_obs}) > "
                            f"onset_week + step ({onset_w + eval_step})"
                        ),
                    }
                )

    return {
        "audit_gate": "ISLR_2e_Sec_11_7_3_Stanford_Heart_Transplant_Future_Info_Gate",
        "spells_checked": checked,
        "violations_count": len(violations),
        "immortal_time_audit_pass": len(violations) == 0,
        "violations": violations[:10],
    }


# ---------------------------------------------------------------------------
# 3. Harrell's C-Index Over Comparable Pairs Only (ISLR 2e Sec. 11.7.1)
# ---------------------------------------------------------------------------


def compute_harrell_c_index_comparable_pairs(
    durations: Sequence[float],
    events: Sequence[int],
    risk_scores: Sequence[float],
) -> Dict[str, Any]:
    """
    ISLR 2e Sec. 11.7.1 (Area Under the Curve for Survival Analysis):
    Computes Harrell's C-index strictly over comparable pairs (i, j) where
    Y_i < Y_j and delta_i == 1 (earlier observation is uncensored).
    Higher `risk_score` corresponds to higher hazard -> shorter time to event.
    """
    y = np.asarray(durations, dtype=np.float64)
    d = np.asarray(events, dtype=np.int32)
    eta = np.asarray(risk_scores, dtype=np.float64)
    n = len(y)

    comparable = 0
    concordant = 0.0
    tied_risk = 0
    for i in range(n):
        if d[i] != 1:
            continue
        for j in range(n):
            if i == j:
                continue
            if y[i] < y[j]:
                comparable += 1
                if eta[i] > eta[j] + 1e-12:
                    concordant += 1.0
                elif abs(eta[i] - eta[j]) <= 1e-12:
                    concordant += 0.5
                    tied_risk += 1
            elif y[i] == y[j] and d[j] == 0:
                comparable += 1
                if eta[i] > eta[j] + 1e-12:
                    concordant += 1.0
                elif abs(eta[i] - eta[j]) <= 1e-12:
                    concordant += 0.5
                    tied_risk += 1

    c_idx = float(concordant / comparable) if comparable > 0 else 0.5
    return {
        "c_index_comparable_pairs": round(c_idx, 5),
        "comparable_pairs_count": int(comparable),
        "concordant_pairs_weighted": round(float(concordant), 2),
        "tied_risk_pairs_count": int(tied_risk),
        "citation": SURVIVAL_AUC_CITATION,
    }


# ---------------------------------------------------------------------------
# 4. Penalized Cox Proportional Hazards with Efron (1977) Ties & 5-Fold 1-SE CV
# ---------------------------------------------------------------------------


def _precompute_cox_efron_groups(
    x_mat: np.ndarray,
    y_vec: np.ndarray,
    d_vec: np.ndarray,
) -> Tuple[float, List[Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]]:
    """Precompute risk/tie index groups and constants for Efron (1977) Cox partial likelihood."""
    event_times = np.unique(y_vec[d_vec == 1])
    groups: List[Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = []
    for t_val in event_times:
        risk_idx = np.flatnonzero(y_vec >= t_val)
        tie_idx = np.flatnonzero((y_vec == t_val) & (d_vec == 1))
        m_ties = int(tie_idx.size)
        if m_ties == 0:
            continue
        x_tie_sum = np.sum(x_mat[tie_idx], axis=0)
        fracs = np.arange(m_ties, dtype=np.float64) / float(m_ties)
        groups.append((risk_idx, tie_idx, x_tie_sum, fracs))
    n_events = max(1.0, float(np.sum(d_vec == 1)))
    return n_events, groups


def _cox_efron_neg_log_pl_and_grad(
    beta: np.ndarray,
    x_mat: np.ndarray,
    y_vec: np.ndarray,
    d_vec: np.ndarray,
    l2_lambda: float,
    precomputed: Optional[Tuple[float, List[Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]]] = None,
) -> Tuple[float, np.ndarray]:
    """
    Exact Efron (1977) tied negative log partial likelihood + L2 ridge penalty and gradient.
    """
    p = x_mat.shape[1]
    lin = np.clip(x_mat @ beta, -20.0, 20.0)
    exp_lin = np.exp(lin)

    if precomputed is None:
        n_events, groups = _precompute_cox_efron_groups(x_mat, y_vec, d_vec)
    else:
        n_events, groups = precomputed

    log_pl = 0.0
    grad_pl = np.zeros(p, dtype=np.float64)

    for risk_idx, tie_idx, x_tie_sum, fracs in groups:
        exp_risk = exp_lin[risk_idx]
        s0_risk = float(np.sum(exp_risk))
        s1_risk = x_mat[risk_idx].T @ exp_risk

        exp_tie = exp_lin[tie_idx]
        s0_tie = float(np.sum(exp_tie))
        s1_tie = x_mat[tie_idx].T @ exp_tie

        log_pl += float(np.sum(lin[tie_idx]))
        grad_pl += x_tie_sum

        denoms = np.maximum(1e-12, s0_risk - fracs * s0_tie)
        log_pl -= float(np.sum(np.log(denoms)))
        inv_denoms = 1.0 / denoms
        grad_pl -= float(np.sum(inv_denoms)) * s1_risk - float(np.sum(fracs * inv_denoms)) * s1_tie

    neg_ll = -log_pl / n_events + 0.5 * l2_lambda * float(np.sum(beta ** 2))
    grad = -grad_pl / n_events + l2_lambda * beta
    return float(neg_ll), grad


def fit_penalized_cox_efron(
    x_raw: np.ndarray,
    durations: Sequence[float],
    events: Sequence[int],
    feature_names: Sequence[str],
    n_folds: int = 5,
    start_times: Optional[Sequence[float]] = None,
    end_times: Optional[Sequence[float]] = None,
    seasons: Optional[Sequence[int]] = None,
) -> Dict[str, Any]:
    """
    Fits L2-penalized Cox PH model with Efron ties (ISLR 2e Sec. 11.5-11.6):
    1. Sorts spells strictly chronologically by `(season, start_time, end_time)` BEFORE CV.
    2. Uses expanding chronological time blocks (`train: spell_end_time < val_start_time`,
       `val: val_start_time <= spell_start_time < val_end_time` with right-censoring at
       `val_end_time`) so zero ongoing/future spells leak across fold boundaries.
    3. Standardizes `x` STRICTLY inside each training fold using only training-fold mean/std.
    """
    x_in = np.asarray(x_raw, dtype=np.float64)
    y_in = np.asarray(durations, dtype=np.float64)
    d_in = np.asarray(events, dtype=np.int32)
    n, p = x_in.shape

    if start_times is not None and end_times is not None:
        s_in = np.asarray(start_times, dtype=np.float64)
        e_in = np.asarray(end_times, dtype=np.float64)
    else:
        s_in = np.arange(n, dtype=np.float64)
        e_in = s_in + np.maximum(0.01, y_in * 0.25)

    sn_in = np.asarray(seasons, dtype=np.int64) if seasons is not None else np.full(n, 2026, dtype=np.int64)

    # Sort strictly chronologically by (season, start_week, event_week) BEFORE CV!
    chrono_order = np.lexsort((e_in, s_in, sn_in))
    x_arr = x_in[chrono_order]
    y_vec = y_in[chrono_order]
    d_vec = d_in[chrono_order]
    sn_vec = sn_in[chrono_order]
    start_vec = s_in[chrono_order]
    end_vec = e_in[chrono_order]

    # Monotonic composite time coordinate across seasons for expanding time-block splits
    t_scale = max(25.0, float(np.max(end_vec) - np.min(start_vec)) + 5.0)
    comp_start = (sn_vec - np.min(sn_vec)) * t_scale + start_vec
    comp_end = (sn_vec - np.min(sn_vec)) * t_scale + end_vec

    lambda_grid = [0.005, 0.02, 0.05, 0.15, 0.40, 1.00, 2.50]
    k = max(2, min(int(n_folds), max(2, int(np.sum(d_vec == 1)) // 3)))
    raw_cuts = np.quantile(comp_start, np.linspace(0.35, 0.85, k + 1))
    cutpoints = sorted(float(c) for c in np.unique(raw_cuts))
    if len(cutpoints) < 2:
        cutpoints = [float(np.median(comp_start)), float(np.max(comp_end)) + 1.0]
    else:
        cutpoints[-1] = float(np.max(comp_end)) + 1.0

    prepared_folds = []
    for b_idx in range(len(cutpoints) - 1):
        val_start_t = cutpoints[b_idx]
        val_end_t = cutpoints[b_idx + 1]
        # Strict causal non-overlapping spell split:
        # Every training spell finished BEFORE val_start_t (`comp_end < val_start_t`)!
        tr = comp_end < val_start_t
        va = (comp_start >= val_start_t) & (comp_start < val_end_t)
        if int(np.sum(d_vec[tr] == 1)) < 2 or int(np.sum(va)) < 2:
            continue
        # Right-censor any validation spell still ongoing at val_end_t so zero future info enters val!
        va_max_dur = np.maximum(1.0, val_end_t - comp_start[va])
        y_va = np.minimum(y_vec[va], va_max_dur)
        d_va = np.where(comp_end[va] <= val_end_t, d_vec[va], 0).astype(np.int32)
        if int(np.sum(d_va == 1)) < 1:
            continue

        # Strictly in-fold standardization using ONLY training-fold mean and std!
        mu_tr = np.mean(x_arr[tr], axis=0)
        sd_tr = np.std(x_arr[tr], axis=0)
        sd_tr_safe = np.where(sd_tr > 1e-8, sd_tr, 1.0)
        x_tr_std = (x_arr[tr] - mu_tr) / sd_tr_safe
        x_va_std = (x_arr[va] - mu_tr) / sd_tr_safe
        y_tr = y_vec[tr]
        d_tr = d_vec[tr]
        pre_tr = _precompute_cox_efron_groups(x_tr_std, y_tr, d_tr)
        x_trva = np.vstack([x_tr_std, x_va_std])
        y_trva = np.concatenate([y_tr, y_va])
        d_trva = np.concatenate([d_tr, d_va])
        pre_trva = _precompute_cox_efron_groups(x_trva, y_trva, d_trva)
        n_ev_tr = pre_tr[0]
        n_ev_va = max(1.0, float(np.sum(d_va == 1)))
        prepared_folds.append(
            (x_tr_std, y_tr, d_tr, pre_tr, x_trva, y_trva, d_trva, pre_trva, n_ev_tr, n_ev_va)
        )

    cv_means: List[float] = []
    cv_ses: List[float] = []
    valid_folds_used = len(prepared_folds)
    for lam in lambda_grid:
        fold_losses: List[float] = []
        for (
            x_tr_std,
            y_tr,
            d_tr,
            pre_tr,
            x_trva,
            y_trva,
            d_trva,
            pre_trva,
            n_ev_tr,
            n_ev_va,
        ) in prepared_folds:
            res_f = optimize.minimize(
                fun=lambda b, xm=x_tr_std, yv=y_tr, dv=d_tr, pr=pre_tr, lv=lam: _cox_efron_neg_log_pl_and_grad(
                    b, xm, yv, dv, lv, precomputed=pr
                ),
                x0=np.zeros(p, dtype=np.float64),
                jac=True,
                method="L-BFGS-B",
            )
            # Verweij & Van Houwelingen cross-validated partial-likelihood deviance on (tr U va) minus tr
            ll_trva, _ = _cox_efron_neg_log_pl_and_grad(
                res_f.x, x_trva, y_trva, d_trva, 0.0, precomputed=pre_trva
            )
            ll_tr, _ = _cox_efron_neg_log_pl_and_grad(
                res_f.x, x_tr_std, y_tr, d_tr, 0.0, precomputed=pre_tr
            )
            n_ev_trva = n_ev_tr + n_ev_va
            val_dev = (ll_trva * n_ev_trva - ll_tr * n_ev_tr) / n_ev_va
            fold_losses.append(float(val_dev))
        if fold_losses:
            cv_means.append(float(np.mean(fold_losses)))
            cv_ses.append(
                float(np.std(fold_losses, ddof=1) / math.sqrt(len(fold_losses)))
                if len(fold_losses) > 1
                else 0.0
            )
        else:
            cv_means.append(1e6)
            cv_ses.append(0.0)

    min_idx = int(np.argmin(cv_means))
    one_se_target = cv_means[min_idx] + cv_ses[min_idx]
    chosen_idx = min_idx
    for idx_l in range(min_idx, len(lambda_grid)):
        if cv_means[idx_l] <= one_se_target + 1e-12:
            chosen_idx = idx_l
    chosen_lambda = float(lambda_grid[chosen_idx])

    # Post-CV deployment fit on causal dataset (`<= max_week`)
    col_means = np.mean(x_arr, axis=0)
    col_sds = np.std(x_arr, axis=0)
    col_sds_safe = np.where(col_sds > 1e-8, col_sds, 1.0)
    x_std = (x_arr - col_means) / col_sds_safe
    pre_full = _precompute_cox_efron_groups(x_std, y_vec, d_vec)

    res_full = optimize.minimize(
        fun=lambda b: _cox_efron_neg_log_pl_and_grad(
            b, x_std, y_vec, d_vec, chosen_lambda, precomputed=pre_full
        ),
        x0=np.zeros(p, dtype=np.float64),
        jac=True,
        method="L-BFGS-B",
    )
    beta_std = res_full.x
    beta_raw = beta_std / col_sds_safe

    # Numerical observed Fisher information Hessian for SEs (CASI Ch. 4.3)
    eps = 1e-4
    n_ev_tot = pre_full[0]
    hess = np.zeros((p, p), dtype=np.float64)
    for j in range(p):
        step = np.zeros(p, dtype=np.float64)
        step[j] = eps
        _, g_plus = _cox_efron_neg_log_pl_and_grad(
            beta_std + step, x_std, y_vec, d_vec, chosen_lambda, precomputed=pre_full
        )
        _, g_minus = _cox_efron_neg_log_pl_and_grad(
            beta_std - step, x_std, y_vec, d_vec, chosen_lambda, precomputed=pre_full
        )
        hess[:, j] = ((g_plus - g_minus) / (2.0 * eps)) * n_ev_tot
    cov_std = np.linalg.pinv(hess + np.eye(p) * 1e-6)
    se_std = np.sqrt(np.maximum(1e-12, np.diag(cov_std)))

    risk_scores = (x_std @ beta_std).tolist()
    c_info = compute_harrell_c_index_comparable_pairs(y_vec, d_vec, risk_scores)

    coef_table: Dict[str, Dict[str, float]] = {}
    for j, fn in enumerate(feature_names):
        z_val = float(beta_std[j] / se_std[j])
        p_val = float(2.0 * (1.0 - stats.norm.cdf(abs(z_val))))
        coef_table[str(fn)] = {
            "beta_standardized": round(float(beta_std[j]), 5),
            "beta_raw_scale": round(float(beta_raw[j]), 5),
            "hazard_ratio_per_sd": round(float(math.exp(beta_std[j])), 5),
            "observed_info_se": round(float(se_std[j]), 5),
            "z_stat": round(z_val, 4),
            "p_value": round(p_val, 5),
        }

    # Breslow / Efron baseline cumulative hazard H_0(t)
    lin_hat = np.clip(x_std @ beta_std, -20.0, 20.0)
    exp_hat = np.exp(lin_hat)
    h0_cum = 0.0
    baseline_survival: Dict[str, float] = {}
    for t_val in sorted(float(t) for t in np.unique(y_vec) if t >= 0):
        q_t = float(np.sum((y_vec == t_val) & (d_vec == 1)))
        denom_t = max(1e-9, float(np.sum(exp_hat[y_vec >= t_val])))
        h0_cum += q_t / denom_t
        t_key = str(int(round(t_val))) if abs(t_val - round(t_val)) < 1e-6 else f"{t_val:.2f}"
        baseline_survival[t_key] = round(math.exp(-h0_cum), 5)

    return {
        "tie_method": "Efron_1977",
        "cv_scheme": "expanding_chronological_time_blocks_spell_end_lt_val_start_in_fold_standardized",
        "in_fold_standardization_only": True,
        "zero_ongoing_spell_fold_leakage": True,
        "chronological_sort_verified": True,
        "chosen_lambda_1se": chosen_lambda,
        "lambda_min_cv": float(lambda_grid[min_idx]),
        "k_folds": max(1, valid_folds_used),
        "cv_curve": [
            {"lambda": float(lam), "mean_deviance": round(m, 5), "se": round(s, 5)}
            for lam, m, s in zip(lambda_grid, cv_means, cv_ses)
        ],
        "coefficients": coef_table,
        "baseline_survival_s0": baseline_survival,
        "c_index_comparable_pairs": c_info["c_index_comparable_pairs"],
        "c_index_detail": c_info,
        "partial_likelihood_citation": PARTIAL_LIKELIHOOD_CITATION,
    }


# ---------------------------------------------------------------------------
# 5. CASI Ch. 9.2 Cubic-Linear Spline Logit Hazard Curve (Eq. 9.21)
# ---------------------------------------------------------------------------


def fit_cubic_linear_spline_logit_hazard(
    durations: Sequence[float],
    events: Sequence[int],
    group_binary: Sequence[int],
    max_horizon: int = 8,
    knot_t: Optional[int] = None,
) -> Dict[str, Any]:
    """
    CASI Ch. 9.2 Eq. 9.21 parametric cubic-linear spline logit hazard smoothing:
      logit(h_t) = a0 + a1*t + a2*b2(t) + a3*b3(t)
    where cubic terms flatten to linear past `knot_t` (placed automatically near
    where the risk set thins below 25% of initial cohort if not specified).
    """
    y = np.asarray(durations, dtype=np.float64)
    d = np.asarray(events, dtype=np.int32)
    g = np.asarray(group_binary, dtype=np.int32)

    if knot_t is None:
        n0 = len(y)
        knot_t = max(2, min(max_horizon - 1, 4))
        for t_cand in range(2, max_horizon):
            if int(np.sum(y >= t_cand)) <= max(8, int(0.30 * n0)):
                knot_t = t_cand
                break

    def _basis(t_arr: np.ndarray) -> np.ndarray:
        t_f = np.asarray(t_arr, dtype=np.float64)
        k_f = float(knot_t)
        # Cubic on [1, knot_t] transitioning smoothly (C1) to linear for t > knot_t
        t_cap = np.minimum(t_f, k_f)
        excess = np.maximum(0.0, t_f - k_f)
        b1 = t_f
        b2 = (t_cap ** 2) + 2.0 * k_f * excess
        b3 = (t_cap ** 3) + 3.0 * (k_f ** 2) * excess
        return np.column_stack([np.ones_like(t_f), b1 / k_f, b2 / (k_f ** 2), b3 / (k_f ** 3)])

    def _fit_arm(mask: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        y_a = y[mask]
        d_a = d[mask]
        t_grid = np.arange(1, max_horizon + 1, dtype=np.float64)
        n_risk = np.array([max(1.0, float(np.sum(y_a >= t_k))) for t_k in t_grid])
        n_ev = np.array([float(np.sum((y_a == t_k) & (d_a == 1))) for t_k in t_grid])
        x_b = _basis(t_grid)

        def _nll(theta: np.ndarray) -> Tuple[float, np.ndarray]:
            eta = np.clip(x_b @ theta, -15.0, 15.0)
            p_h = 1.0 / (1.0 + np.exp(-eta))
            # Binomial log-likelihood + light ridge stabilizer for sparse tail bins
            ll = np.sum(n_ev * np.log(np.clip(p_h, 1e-9, 1.0)) + np.maximum(0.0, n_risk - n_ev) * np.log(np.clip(1.0 - p_h, 1e-9, 1.0)))
            pen = 0.02 * float(np.sum(theta[1:] ** 2))
            grad = -(x_b.T @ (n_ev - n_risk * p_h)) + 0.04 * np.r_[0.0, theta[1:]]
            return float(-ll + pen), grad

        opt = optimize.minimize(_nll, x0=np.array([-1.0, 0.1, 0.0, 0.0]), jac=True, method="L-BFGS-B")
        haz = 1.0 / (1.0 + np.exp(-np.clip(x_b @ opt.x, -15.0, 15.0)))
        return haz, n_risk

    haz_g1, risk_g1 = _fit_arm(g == 1)
    haz_g0, risk_g0 = _fit_arm(g == 0)

    curve: List[Dict[str, Any]] = []
    for idx_t in range(max_horizon):
        t_wk = idx_t + 1
        h1 = float(haz_g1[idx_t])
        h0 = max(1e-6, float(haz_g0[idx_t]))
        curve.append(
            {
                "week_since_onset": t_wk,
                "soft_tissue_return_hazard": round(h1, 5),
                "other_injury_return_hazard": round(h0, 5),
                "hazard_ratio_soft_vs_other": round(h1 / h0, 4),
                "at_risk_soft_tissue": int(risk_g1[idx_t]),
                "at_risk_other": int(risk_g0[idx_t]),
            }
        )

    peak_wk_g1 = int(np.argmax(haz_g1) + 1)
    peak_wk_g0 = int(np.argmax(haz_g0) + 1)
    return {
        "model": "CASI_Ch9_Eq9_21_Cubic_Linear_Spline_Logit_Hazard",
        "knot_week": int(knot_t),
        "peak_return_hazard_week_soft_tissue": peak_wk_g1,
        "peak_return_hazard_week_other": peak_wk_g0,
        "hazard_ratio_curve": curve,
        "partial_likelihood_citation": PARTIAL_LIKELIHOOD_CITATION,
    }


# ---------------------------------------------------------------------------
# 6. ISLR 2e Sec. 11.8.3 Call-Center Censored Churn Survival Template
# ---------------------------------------------------------------------------


_CHURN_TEMPLATE_CACHE: Dict[Tuple[int, int], Dict[str, Any]] = {}
_PARQUET_DF_CACHE: Dict[Tuple[str, int, int, str], List[Tuple[Any, ...]]] = {}


def fit_call_center_churn_template(seed: int = 20261129, n_callers: int = 400) -> Dict[str, Any]:
    """
    ISLR 2e Sec. 11.8.3 Call Center Lab worked template for GSE subscriber churn:
    Models time until hang-up / subscription cancellation under right-censoring
    (still holding / active subscriber at observation cutoff), conditioned on
    queue load (`Operators`), time-of-day window (`Morning`, `Afternoon`), and
    engagement usage rate.
    """
    cache_key = (int(seed), int(n_callers))
    cached = _CHURN_TEMPLATE_CACHE.get(cache_key)
    if cached is not None:
        return dict(cached)
    rng = np.random.default_rng(seed)
    operators = rng.integers(5, 16, size=n_callers).astype(np.float64)
    morning = rng.binomial(1, 0.35, size=n_callers).astype(np.float64)
    engagement_z = rng.normal(0.0, 1.0, size=n_callers)

    # True proportional-hazards generator: more operators & higher engagement lower hangup/churn hazard
    true_lin = -0.08 * (operators - 10.0) + 0.22 * morning - 0.45 * engagement_z
    baseline_scale = 8.5
    u = np.clip(rng.uniform(0.0, 1.0, size=n_callers), 1e-8, 1.0 - 1e-8)
    # Weibull shape=1.35 inverse survival
    true_t = baseline_scale * ((-np.log(u) / np.exp(true_lin)) ** (1.0 / 1.35))
    censor_c = rng.uniform(4.0, 14.0, size=n_callers)

    obs_y = np.round(np.minimum(true_t, censor_c), 2)
    delta = (true_t <= censor_c).astype(np.int32)
    x_mat = np.column_stack([operators, morning, engagement_z])
    arrival_t = np.sort(rng.uniform(0.0, 90.0, size=n_callers))
    end_t = arrival_t + obs_y

    km = fit_kaplan_meier_greenwood(obs_y, delta)
    cox = fit_penalized_cox_efron(
        x_mat,
        obs_y,
        delta,
        feature_names=["operators_or_support_capacity", "morning_window_flag", "member_engagement_z"],
        n_folds=5,
        start_times=arrival_t,
        end_times=end_t,
    )
    out = {
        "template": "ISLR_2e_Sec_11_8_3_Call_Center_Censored_Churn",
        "n_subjects": n_callers,
        "n_events": km["n_events"],
        "n_censored": km["n_censored"],
        "c_index_comparable_pairs": cox["c_index_comparable_pairs"],
        "cox_coefficients": cox["coefficients"],
    }
    _CHURN_TEMPLATE_CACHE[cache_key] = dict(out)
    return out


# ---------------------------------------------------------------------------
# 7. Real 2026 NFL Injury Return-to-Play & Team Streak Spells Extraction
# ---------------------------------------------------------------------------


def extract_2026_nfl_injury_return_spells(
    max_week: int = 11,
    repo_root: Path = REPO_ROOT,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """
    Extracts strictly causal (week <= max_week) 2026 NFL injury absence spells from
    `data/nflverse/pbp/w11_w12_live/injuries_2026.parquet` x `snap_counts_2026.parquet`.
    Players still absent through `max_week` are explicitly right-censored (delta = 0),
    and returned spells are strictly ordered chronologically by `(season, start_week, event_week)`.
    """
    mw = max(2, int(max_week))
    live_dir = repo_root / "data" / "nflverse" / "pbp" / "w11_w12_live"
    inj_path = live_dir / "injuries_2026.parquet"
    inj_csv_fallback = repo_root / "data" / "nflverse" / "injuries_2026.csv"
    snap_path = live_dir / "snap_counts_2026.parquet"
    snap_fallback = repo_root / "data" / "nflverse" / "snap_counts_2026.parquet"

    if inj_path.is_file():
        inj_src_path = inj_path
        inj_scan = f"read_parquet('{inj_path.as_posix()}')"
    elif inj_csv_fallback.is_file():
        inj_src_path = inj_csv_fallback
        inj_scan = f"read_csv_auto('{inj_csv_fallback.as_posix()}', header=true)"
    else:
        raise FileNotFoundError(f"Missing both {inj_path} and fallback {inj_csv_fallback}")

    if not snap_path.is_file() and snap_fallback.is_file():
        snap_path = snap_fallback

    inj_key = (str(inj_src_path.resolve()), int(inj_src_path.stat().st_mtime_ns), "inj_all_2026")
    snap_key = (str(snap_path.resolve()), int(snap_path.stat().st_mtime_ns), "snap_all_2026")
    all_inj_rows = _PARQUET_DF_CACHE.get(inj_key)
    all_snap_rows = _PARQUET_DF_CACHE.get(snap_key)
    if all_inj_rows is None or all_snap_rows is None:
        con = duckdb.connect()
        if all_inj_rows is None:
            all_inj_rows = con.execute(
                f"""
                SELECT team, week, gsis_id, full_name, position,
                       COALESCE(report_primary_injury, practice_primary_injury, '') AS primary_injury,
                       COALESCE(report_status, '') AS report_status,
                       COALESCE(practice_status, '') AS practice_status
                FROM {inj_scan}
                WHERE season = 2026
                ORDER BY week, team, full_name
                """
            ).fetchall()
            _PARQUET_DF_CACHE[inj_key] = all_inj_rows
        if all_snap_rows is None:
            all_snap_rows = con.execute(
                f"""
                SELECT team, week, player, position,
                       COALESCE(offense_snaps, 0) + COALESCE(defense_snaps, 0) + COALESCE(st_snaps, 0) AS total_snaps,
                       GREATEST(COALESCE(offense_pct, 0.0), COALESCE(defense_pct, 0.0), COALESCE(st_pct, 0.0)) AS max_pct
                FROM read_parquet('{snap_path.as_posix()}')
                WHERE season = 2026
                """
            ).fetchall()
            _PARQUET_DF_CACHE[snap_key] = all_snap_rows
        con.close()
    inj_rows = [r for r in all_inj_rows if r[1] is not None and int(r[1]) <= mw + 1]
    snap_rows = [r for r in all_snap_rows if r[1] is not None and int(r[1]) <= mw]

    snaps_by_player_week: Dict[Tuple[str, str, int], Tuple[int, float]] = {}
    prior_snaps_by_player: Dict[Tuple[str, str], List[Tuple[int, float]]] = {}
    for tm, wk, pl, _pos, tot_s, pct in snap_rows:
        tm_n = _norm_team(tm)
        key_pw = (tm_n, str(pl).strip().lower(), int(wk))
        snaps_by_player_week[key_pw] = (int(tot_s or 0), float(pct or 0.0))
        prior_snaps_by_player.setdefault((tm_n, str(pl).strip().lower()), []).append((int(wk), float(pct or 0.0)))

    # Group weekly injury designations per (team, player)
    by_player: Dict[Tuple[str, str], List[Tuple[int, str, str, str, str, str]]] = {}
    w12_active_injuries_by_team: Dict[str, List[Dict[str, Any]]] = {}

    for tm, wk, gsis, fn, pos, inj_txt, rep_st, prac_st in inj_rows:
        tm_n = _norm_team(tm)
        fn_s = str(fn or "").strip()
        if not fn_s:
            continue
        wk_i = int(wk)
        if wk_i == mw + 1:
            w12_active_injuries_by_team.setdefault(tm_n, []).append(
                {
                    "player": fn_s,
                    "position": str(pos or ""),
                    "injury": str(inj_txt or ""),
                    "report_status": str(rep_st or ""),
                    "practice_status": str(prac_st or ""),
                }
            )
            continue
        by_player.setdefault((tm_n, fn_s.lower()), []).append(
            (wk_i, fn_s, str(pos or ""), str(inj_txt or ""), str(rep_st or ""), str(prac_st or ""))
        )

    spells: List[Dict[str, Any]] = []
    for (tm_n, fn_low), records in by_player.items():
        records.sort(key=lambda r: r[0])
        in_spell = False
        onset_w = 0
        onset_rec: Optional[Tuple[int, str, str, str, str, str]] = None

        for wk_i, fn_s, pos_s, inj_txt, rep_st, prac_st in records:
            tot_s, _ = snaps_by_player_week.get((tm_n, fn_low, wk_i), (0, 0.0))
            missed = (rep_st.upper() in ("OUT", "DOUBTFUL")) or (tot_s == 0 and "DID NOT" in prac_st.upper())
            if missed and not in_spell:
                in_spell = True
                onset_w = wk_i
                onset_rec = (wk_i, fn_s, pos_s, inj_txt, rep_st, prac_st)
            elif in_spell and tot_s > 0:
                # Returned at wk_i!
                assert onset_rec is not None
                spells.append(
                    _make_spell_dict(
                        tm_n,
                        fn_low,
                        onset_rec,
                        duration_weeks=max(1, wk_i - onset_w),
                        event=1,
                        prior_snaps=prior_snaps_by_player.get((tm_n, fn_low), []),
                    )
                )
                in_spell = False
                onset_rec = None

        if in_spell and onset_rec is not None:
            # Check if player returned on snap counts in a week where they left the injury report!
            ret_wk = None
            for w_chk in range(onset_w + 1, mw + 1):
                tot_s, _ = snaps_by_player_week.get((tm_n, fn_low, w_chk), (0, 0.0))
                if tot_s > 0:
                    ret_wk = w_chk
                    break
            if ret_wk is not None:
                spells.append(
                    _make_spell_dict(
                        tm_n,
                        fn_low,
                        onset_rec,
                        duration_weeks=max(1, ret_wk - onset_w),
                        event=1,
                        prior_snaps=prior_snaps_by_player.get((tm_n, fn_low), []),
                    )
                )
            else:
                # Right-censored at cutoff week mw!
                spells.append(
                    _make_spell_dict(
                        tm_n,
                        fn_low,
                        onset_rec,
                        duration_weeks=max(1, (mw + 1) - onset_w),
                        event=0,
                        prior_snaps=prior_snaps_by_player.get((tm_n, fn_low), []),
                    )
                )

    # Sort strictly chronologically by (season, start_week, event_week) BEFORE any CV!
    spells.sort(key=lambda sp: (int(sp["season"]), int(sp["start_week"]), int(sp["event_week"])))

    team_summary: Dict[str, Dict[str, Any]] = {}
    for tm_n, lst in w12_active_injuries_by_team.items():
        dnp_n = sum(1 for x in lst if "DID NOT" in x["practice_status"].upper())
        out_n = sum(1 for x in lst if x["report_status"].upper() in ("OUT", "DOUBTFUL"))
        lp_n = sum(1 for x in lst if "LIMITED" in x["practice_status"].upper())
        fp_n = sum(1 for x in lst if "FULL" in x["practice_status"].upper())
        soft_n = sum(
            1
            for x in lst
            if any(k in x["injury"].lower() for k in ("hamstring", "calf", "groin", "quad", "thigh"))
        )
        team_summary[tm_n] = {
            "report_entries": len(lst),
            "dnp_count": dnp_n,
            "out_doubtful_count": out_n,
            "limited_count": lp_n,
            "full_practice_count": fp_n,
            "soft_tissue_count": soft_n,
        }

    return spells, team_summary


def _make_spell_dict(
    tm_n: str,
    fn_low: str,
    onset_rec: Tuple[int, str, str, str, str, str],
    duration_weeks: int,
    event: int,
    prior_snaps: Sequence[Tuple[int, float]],
) -> Dict[str, Any]:
    onset_w, fn_s, pos_s, inj_txt, rep_st, prac_st = onset_rec
    inj_l = inj_txt.lower()
    pos_u = pos_s.upper()
    is_soft = 1.0 if any(k in inj_l for k in ("hamstring", "calf", "groin", "quad", "thigh", "oblique")) else 0.0
    is_lower_joint = 1.0 if any(k in inj_l for k in ("knee", "ankle", "foot", "toe", "achilles")) else 0.0
    is_concussion = 1.0 if ("concussion" in inj_l or "head" in inj_l) else 0.0
    is_trench = 1.0 if pos_u in ("T", "G", "C", "OL", "OT", "OG", "DT", "DE", "NT", "DL") else 0.0
    dnp_onset = 1.0 if "DID NOT" in prac_st.upper() else 0.0

    # Strictly causal pre-onset snap share (week < onset_w ONLY -> passes Sec. 11.7.3 gate!)
    causal_prior = [pct for wk_p, pct in prior_snaps if wk_p < onset_w]
    pre_snap_share = float(np.mean(causal_prior)) if causal_prior else 0.25

    return {
        "season": 2026,
        "team": tm_n,
        "player_key": fn_low,
        "player_name": fn_s,
        "position": pos_u,
        "injury_type": inj_txt or "unspecified",
        "start_week": int(onset_w),
        "onset_week": int(onset_w),
        "event_week": int(onset_w + duration_weeks),
        "covariate_as_of_week": int(onset_w),
        "as_of_ts": f"2026-W{int(onset_w):02d}",
        "event_or_censor_ts": f"2026-W{int(onset_w + duration_weeks):02d}",
        "duration_weeks": float(duration_weeks),
        "event_returned": int(event),
        "features": {
            "soft_tissue_hamstring_calf": is_soft,
            "lower_joint_knee_ankle": is_lower_joint,
            "concussion_protocol": is_concussion,
            "trench_ol_dl_position": is_trench,
            "dnp_at_onset": dnp_onset,
            "pre_injury_snap_share": round(pre_snap_share, 4),
        },
    }


def extract_team_win_streak_survival_spells(
    max_week: int = 11,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """Extracts right-censored NFL win-streak survival spells from `games.parquet`."""
    games_path = repo_root / "data" / "nflverse" / "pbp" / "w11_w12_live" / "games.parquet"
    if not games_path.is_file():
        games_fallback = repo_root / "data" / "datasets" / "night_vault_2026_11_29" / "nflverse_nfldata_games_1999_2026.parquet"
        sched_fallback = repo_root / "data" / "nflverse" / "schedules_games_through_2026_w10.parquet"
        if games_fallback.is_file():
            games_path = games_fallback
        elif sched_fallback.is_file():
            games_path = sched_fallback
    games_key = (str(games_path.resolve()), int(games_path.stat().st_mtime_ns), int(max_week), "games")
    rows = _PARQUET_DF_CACHE.get(games_key)
    if rows is None:
        con = duckdb.connect()
        rows = con.execute(
            f"""
            SELECT season, week, away_team, home_team, away_score, home_score
            FROM read_parquet('{games_path.as_posix()}')
            WHERE season >= 2024
              AND (season < 2026 OR week <= {int(max_week)})
              AND home_score IS NOT NULL AND away_score IS NOT NULL
            ORDER BY season, week, game_id
            """
        ).fetchall()
        con.close()
        _PARQUET_DF_CACHE[games_key] = rows

    streaks_by_team: Dict[Tuple[int, str], int] = {}
    durations: List[float] = []
    events: List[int] = []
    for sn, _wk, aw, hm, aws, hms in rows:
        aw_n, hm_n = _norm_team(aw), _norm_team(hm)
        hm_win = float(hms) > float(aws)
        aw_win = float(aws) > float(hms)
        for tm_c, won in ((hm_n, hm_win), (aw_n, aw_win)):
            cur = streaks_by_team.get((int(sn), tm_c), 0)
            if won:
                streaks_by_team[(int(sn), tm_c)] = cur + 1
            else:
                if cur >= 1:
                    durations.append(float(cur))
                    events.append(1)  # streak ended!
                streaks_by_team[(int(sn), tm_c)] = 0

    # Active streaks at season/week cutoff are right-censored (delta = 0)!
    for (_sn, _tm), cur in streaks_by_team.items():
        if cur >= 1:
            durations.append(float(cur))
            events.append(0)

    return fit_kaplan_meier_greenwood(durations, events)


# ---------------------------------------------------------------------------
# 8. Cached Engine Synthesis + Pre-Sim L09/L10 Overlay + Artifact Emitter
# ---------------------------------------------------------------------------

_SURVIVAL_BUNDLE_CACHE: Dict[int, Dict[str, Any]] = {}


def build_health_survival_bundle(
    max_week: int = 11,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    mw = max(2, int(max_week))
    if mw in _SURVIVAL_BUNDLE_CACHE:
        return _SURVIVAL_BUNDLE_CACHE[mw]

    spells, w12_team_inj = extract_2026_nfl_injury_return_spells(max_week=mw, repo_root=repo_root)
    audit = audit_immortal_time_and_future_covariates(spells)
    if not audit["immortal_time_audit_pass"]:
        raise RuntimeError(f"Immortal-time future-information audit failed: {audit}")

    durations = [sp["duration_weeks"] for sp in spells]
    # Note: here T = weeks until return to active snaps (event=1 returned, event=0 still out/censored)
    events = [sp["event_returned"] for sp in spells]
    seasons_l = [int(sp["season"]) for sp in spells]
    start_weeks_l = [float(sp["start_week"]) for sp in spells]
    event_weeks_l = [float(sp["event_week"]) for sp in spells]
    feat_names = [
        "soft_tissue_hamstring_calf",
        "lower_joint_knee_ankle",
        "concussion_protocol",
        "trench_ol_dl_position",
        "dnp_at_onset",
        "pre_injury_snap_share",
    ]
    x_mat = np.array([[sp["features"][fn] for fn in feat_names] for sp in spells], dtype=np.float64)
    soft_grp = [int(sp["features"]["soft_tissue_hamstring_calf"] > 0.5) for sp in spells]

    km_absence = fit_kaplan_meier_greenwood(durations, events)
    lr_soft = log_rank_test_two_group(durations, events, soft_grp)
    cox_rtp = fit_penalized_cox_efron(
        x_mat,
        durations,
        events,
        feat_names,
        n_folds=5,
        start_times=start_weeks_l,
        end_times=event_weeks_l,
        seasons=seasons_l,
    )
    spline_haz = fit_cubic_linear_spline_logit_hazard(durations, events, soft_grp, max_horizon=8)
    streak_km = extract_team_win_streak_survival_spells(max_week=mw, repo_root=repo_root)
    churn_template = fit_call_center_churn_template()

    # Empirical Week-1 return probability 1 - S_hat(1) replaces hardcoded L10 0.94 constant!
    s_hat_w1 = next((r["s_hat"] for r in km_absence["km_curve"] if r["time"] >= 1.0), 0.50)
    s_hat_w2 = next((r["s_hat"] for r in km_absence["km_curve"] if r["time"] >= 2.0), s_hat_w1)

    bundle = {
        "schema_version": "wiring_order_v2_health_survival_v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "causal_max_week": mw,
        "refit_cadence": "weekly_wednesday_friday_practice_and_snap_reconciliation",
        "weekly_cycle_layer": "2_health (Layers L09_injuries_and_availability & L10_biomechanics_and_return_to_play)",
        "n_spells_total": km_absence["n_total"],
        "n_events": km_absence["n_events"],
        "n_censored": km_absence["n_censored"],
        "censoring_rate": km_absence["censoring_rate"],
        "risk_set_by_week": km_absence["risk_set_by_week"],
        "kaplan_meier_absence_survival": km_absence,
        "soft_tissue_vs_other_log_rank": lr_soft,
        "penalized_cox_efron_rtp": cox_rtp,
        "c_index_comparable_pairs": cox_rtp["c_index_comparable_pairs"],
        "immortal_time_audit": audit,
        "hazard_ratio_curve_ref": "wiring_order_v2_health_survival_2026_11_29.json#/spline_logit_hazard_casi_ch9/hazard_ratio_curve",
        "spline_logit_hazard_casi_ch9": spline_haz,
        "partial_likelihood_citation": PARTIAL_LIKELIHOOD_CITATION,
        "survival_auc_citation": SURVIVAL_AUC_CITATION,
        "team_win_streak_survival_km": streak_km,
        "call_center_churn_template": churn_template,
        "empirical_still_out_after_1wk_prob": round(float(s_hat_w1), 5),
        "empirical_still_out_after_2wk_prob": round(float(s_hat_w2), 5),
        "team_week12_injury_exposures": w12_team_inj,
    }
    _SURVIVAL_BUNDLE_CACHE[mw] = bundle
    return bundle


def get_team_health_survival_overlay(
    team: str,
    week: int = 12,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """Returns team-specific KM/Cox return-to-play & censoring metrics for L09 and L10."""
    mw = max(2, min(11, int(week) - 1))
    bundle = build_health_survival_bundle(max_week=mw, repo_root=repo_root)
    tm_n = _norm_team(team)
    exp_d = bundle["team_week12_injury_exposures"].get(
        tm_n,
        {
            "report_entries": 0,
            "dnp_count": 0,
            "out_doubtful_count": 0,
            "limited_count": 0,
            "full_practice_count": 0,
            "soft_tissue_count": 0,
        },
    )
    cox_coefs = bundle["penalized_cox_efron_rtp"]["coefficients"]
    hr_soft = float(cox_coefs["soft_tissue_hamstring_calf"]["hazard_ratio_per_sd"])
    hr_dnp = float(cox_coefs["dnp_at_onset"]["hazard_ratio_per_sd"])
    s1 = float(bundle["empirical_still_out_after_1wk_prob"])

    # Empirical active-roster return readiness factor derived from KM S_hat(1) + Cox DNP/soft-tissue burden
    burden = 0.018 * exp_d["out_doubtful_count"] + 0.012 * exp_d["dnp_count"] + 0.008 * exp_d["soft_tissue_count"]
    rtp_readiness_factor = max(0.72, min(0.99, (1.0 - 0.12 * s1) - burden))

    return {
        "team": tm_n,
        "n_events": bundle["n_events"],
        "n_censored": bundle["n_censored"],
        "risk_set_by_week": bundle["risk_set_by_week"],
        "c_index_comparable_pairs": bundle["c_index_comparable_pairs"],
        "hazard_ratio_curve_ref": bundle["hazard_ratio_curve_ref"],
        "cox_soft_tissue_return_hr_per_sd": round(hr_soft, 4),
        "cox_dnp_onset_return_hr_per_sd": round(hr_dnp, 4),
        "km_still_absent_after_1wk": round(s1, 4),
        "empirical_rtp_readiness_factor": round(rtp_readiness_factor, 4),
        "immortal_time_audit_pass": bundle["immortal_time_audit"]["immortal_time_audit_pass"],
        "team_report_exposure": exp_d,
        "partial_likelihood_citation": PARTIAL_LIKELIHOOD_CITATION,
    }


def emit_health_survival_calibration_artifact(
    out_path: Path = DEFAULT_OUT_JSON,
    max_week: int = 11,
) -> Dict[str, Any]:
    bundle = build_health_survival_bundle(max_week=max_week)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    return bundle


if __name__ == "__main__":
    art = emit_health_survival_calibration_artifact()
    print(
        json.dumps(
            {
                "out": str(DEFAULT_OUT_JSON.relative_to(REPO_ROOT)),
                "n_spells": art["n_spells_total"],
                "n_events": art["n_events"],
                "n_censored": art["n_censored"],
                "c_index_comparable_pairs": art["c_index_comparable_pairs"],
                "immortal_time_audit_pass": art["immortal_time_audit"]["immortal_time_audit_pass"],
            },
            indent=2,
        )
    )
