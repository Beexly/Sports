#!/usr/bin/env python3
"""
GSE Sovereign V68 Clean-Room Forecast Verification, Conformal Seasonal Pools &
Intercontinental Travel Prior Engine (`BK-593..BK-598`).

Clean-room mathematical synthesis from verified scholarly sources:
  - BK-593: Siegert Generalized Verification Score Decomposition (`S = UNC - RES + REL`)
            across Brier, Log, and Continuous Ranked Probability Score (CRPS)
            (Siegert, Q. J. R. Meteorol. Soc., `revision2 (1).pdf`).
  - BK-594: Yates (1982) Covariance Partition, Sanders (1963) Grouped Resolution &
            Spiegelhalter (1986) Z-Test (`rbrier.pdf` mathematical identities).
  - BK-595: Merkle & Flores Log-Score GLM Calibration & Vuong (1989) Paired Model
            Comparison with Missing/Nested Forecast Support (`proper.pdf`).
  - BK-596: Manokhin Conformal Seasonal Pools (CSP-Fixed & CSP-Adaptive,
            arXiv:2605.03789 `2605.03789v1.pdf`).
  - BK-597: Intercontinental Travel Fatigue vs Circadian Desynchrony Prior
            (Dude, Halliday & Depner 2026, doi:10.51224/SportRxiv.1087).
  - BK-598: Wilks / Jolliffe-Stephenson Verification (RPS, RPSS, Peirce PSS, Heidke
            HSS, Circular Block-Bootstrap BSS CI, PIT Rank Histogram) + Armstrong (2001)
            Forecasting Method Selection & Combination Rules (`LEARN_AND_REASON_ONLY`).

Pure 7-bit ASCII. Zero offensive/quarantined tooling. Never writes `brain/mind.jsonl`.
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


def _sigmoid_arr(x: np.ndarray) -> np.ndarray:
    xc = np.clip(x, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-xc))


def _fit_logistic_recalibration(logits: np.ndarray, y: np.ndarray, max_iter: int = 40) -> tuple[float, float, np.ndarray]:
    """Fit 1D logistic calibration logit(p) = alpha + beta * raw_logit via damped Newton-Raphson."""
    n = logits.shape[0]
    X = np.column_stack([np.ones(n, dtype=np.float64), logits])
    w = np.array([0.0, 1.0], dtype=np.float64)
    ridge = 1e-4 * np.eye(2, dtype=np.float64)
    for _ in range(max_iter):
        eta = X @ w
        p = _sigmoid_arr(eta)
        wt = np.maximum(1e-6, p * (1.0 - p))
        grad = X.T @ (p - y) + ridge @ w
        hess = (X.T * wt[None, :]) @ X + ridge
        step = np.linalg.solve(hess, grad)
        w = w - step
        if float(np.linalg.norm(step)) < 1e-9:
            break
    probs = np.clip(_sigmoid_arr(X @ w), 1e-6, 1.0 - 1e-6)
    return float(w[0]), float(w[1]), probs


def _quantile_groups(scores: np.ndarray, n_groups: int) -> list[np.ndarray]:
    """Tie-preserving approximately equal-sized quantile index groups sorted by score."""
    n = scores.shape[0]
    order = np.argsort(scores, kind="mergesort")
    target = max(1, n / float(max(1, min(n_groups, n))))
    groups: list[list[int]] = []
    cur: list[int] = []
    last_val: float | None = None
    for idx in order:
        val = float(scores[idx])
        if cur and len(cur) >= target and last_val is not None and abs(val - last_val) > 1e-12:
            groups.append(cur)
            cur = [int(idx)]
        else:
            cur.append(int(idx))
        last_val = val
    if cur:
        groups.append(cur)
    return [np.asarray(g, dtype=np.int64) for g in groups]


def _crps_empirical_matrix(samples: np.ndarray, obs: np.ndarray) -> np.ndarray:
    """Compute exact per-case empirical CRPS E|X - y| - 0.5 * E|X - X'| via sorted O(M log M) identity."""
    n, m = samples.shape
    term1 = np.mean(np.abs(samples - obs[:, None]), axis=1)
    if m <= 1:
        return term1
    xs = np.sort(samples, axis=1)
    coeff = (2.0 * np.arange(m, dtype=np.float64) - float(m) + 1.0)
    pair_mean = (2.0 / float(m * m)) * (xs @ coeff)
    return term1 - 0.5 * pair_mean


# ---------------------------------------------------------------------------
# BK-593: Siegert Generalized Verification Score Decomposition
# ---------------------------------------------------------------------------


def bk593_siegert_generalized_score_decomposition(
    forecasts: Sequence[float] | Sequence[Sequence[float]],
    outcomes: Sequence[float],
    *,
    score_type: str = "brier",
    recalibration: str = "binning",
    n_bins: int = 10,
    reference_forecasts: Sequence[float] | Sequence[Sequence[float]] | None = None,
) -> dict[str, Any]:
    """Siegert generalized decomposition `S = UNC - RES + REL` for Brier, Log, or CRPS scores."""
    st = str(score_type).strip().lower()
    y = np.asarray(outcomes, dtype=np.float64)
    n = y.shape[0]
    if n < 2:
        raise ValueError("outcomes must contain at least 2 observations")
    if np.any(~np.isfinite(y)):
        raise ValueError("outcomes must be finite")

    if st in ("brier", "log"):
        p = np.asarray(forecasts, dtype=np.float64)
        if p.shape != (n,):
            raise ValueError("forecasts must have shape (n,) for brier/log scores")
        if np.any(~np.isfinite(p)) or np.any((p < 0.0) | (p > 1.0)):
            raise ValueError("binary probability forecasts must lie in [0, 1]")
        if np.any((y != 0.0) & (y != 1.0)):
            raise ValueError("binary outcomes must be 0 or 1")

        p_eval = np.clip(p, 1e-6, 1.0 - 1e-6) if st == "log" else p
        y_bar = float(np.mean(y))
        if reference_forecasts is not None:
            r = np.asarray(reference_forecasts, dtype=np.float64)
            if r.shape != (n,):
                raise ValueError("reference_forecasts must match forecasts shape")
        else:
            r = np.full(n, y_bar, dtype=np.float64)
        r_eval = np.clip(r, 1e-6, 1.0 - 1e-6) if st == "log" else r

        if recalibration == "logistic":
            logits = np.log(np.clip(p, 1e-6, 1.0 - 1e-6) / (1.0 - np.clip(p, 1e-6, 1.0 - 1e-6)))
            _, _, q = _fit_logistic_recalibration(logits, y)
            if st == "brier":
                q_eval = q
            else:
                q_eval = np.clip(q, 1e-6, 1.0 - 1e-6)
        else:
            q = np.empty(n, dtype=np.float64)
            for grp in _quantile_groups(p, max(2, int(n_bins))):
                q[grp] = float(np.mean(y[grp]))
            q_eval = np.clip(q, 1e-6, 1.0 - 1e-6) if st == "log" else q

        if st == "brier":
            s_p = (p_eval - y) ** 2
            s_q = (q_eval - y) ** 2
            s_r = (r_eval - y) ** 2
        else:
            s_p = -(y * np.log(p_eval) + (1.0 - y) * np.log(1.0 - p_eval))
            s_q = -(y * np.log(q_eval) + (1.0 - y) * np.log(1.0 - q_eval))
            s_r = -(y * np.log(r_eval) + (1.0 - y) * np.log(1.0 - r_eval))
    elif st == "crps":
        X = np.asarray(forecasts, dtype=np.float64)
        if X.ndim != 2 or X.shape[0] != n or X.shape[1] < 2:
            raise ValueError("CRPS forecasts must be a 2D array with shape (n, n_members >= 2)")
        if np.any(~np.isfinite(X)):
            raise ValueError("CRPS ensemble samples must be finite")
        x_mean = np.mean(X, axis=1)
        design = np.column_stack([np.ones(n, dtype=np.float64), x_mean])
        coef, *_ = np.linalg.lstsq(design, y, rcond=None)
        a_hat, b_hat = float(coef[0]), float(coef[1])
        res_std = float(np.std(y - (a_hat + b_hat * x_mean)))
        mem_std = float(np.mean(np.std(X, axis=1)))
        scale_s = (res_std / mem_std) if mem_std > 1e-9 else 1.0
        Q = (a_hat + b_hat * x_mean)[:, None] + scale_s * (X - x_mean[:, None])
        if reference_forecasts is not None:
            R = np.asarray(reference_forecasts, dtype=np.float64)
            if R.shape[0] != n:
                raise ValueError("CRPS reference_forecasts must have shape (n, M_ref)")
        else:
            R = np.broadcast_to(y[None, :], (n, n))
        s_p = _crps_empirical_matrix(X, y)
        s_q = _crps_empirical_matrix(Q, y)
        s_r = _crps_empirical_matrix(R, y)
    else:
        raise ValueError(f"Unsupported score_type={score_type!r}; choose 'brier', 'log', or 'crps'")

    score = float(np.mean(s_p))
    rel = float(np.mean(s_p - s_q))
    res = float(np.mean(s_r - s_q))
    unc = float(np.mean(s_r))
    residual = abs(score - (unc - res + rel))
    skill = ((res - rel) / unc) if unc > 1e-12 else 0.0

    return {
        "kernel_id": "BK-593",
        "score_type": st,
        "recalibration": recalibration if st in ("brier", "log") else "affine_location_scale",
        "n": int(n),
        "score": round(score, 10),
        "reliability": round(rel, 10),
        "resolution": round(res, 10),
        "uncertainty": round(unc, 10),
        "skill_score": round(float(skill), 8),
        "siegert_identity_residual": round(float(residual), 12),
    }


# ---------------------------------------------------------------------------
# BK-594: Yates, Sanders & Spiegelhalter Exact Brier Verification Suite
# ---------------------------------------------------------------------------


def bk594_yates_sanders_spiegelhalter_brier_audit(
    forecasts: Sequence[float],
    outcomes: Sequence[int | float],
    *,
    n_groups: int = 10,
) -> dict[str, Any]:
    """Stata `rbrier` / Yates (1982) / Sanders (1963) / Spiegelhalter (1986) exact decomposition."""
    f = np.asarray(forecasts, dtype=np.float64)
    y = np.asarray(outcomes, dtype=np.float64)
    n = f.shape[0]
    if n < 3 or y.shape != (n,):
        raise ValueError("forecasts and outcomes must have equal length >= 3")
    if np.any(~np.isfinite(f)) or np.any((f < 0.0) | (f > 1.0)):
        raise ValueError("forecasts must be finite in [0, 1]")
    if np.any((y != 0.0) & (y != 1.0)):
        raise ValueError("outcomes must be binary {0, 1}")

    brier_score = float(np.mean((f - y) ** 2))
    f_bar = float(np.mean(f))
    y_bar = float(np.mean(y))
    outcome_var = y_bar * (1.0 - y_bar)
    rel_large = (f_bar - y_bar) ** 2

    mask1 = y == 1.0
    mask0 = y == 0.0
    if not (np.any(mask1) and np.any(mask0)):
        f1_mean = f_bar
        f0_mean = f_bar
    else:
        f1_mean = float(np.mean(f[mask1]))
        f0_mean = float(np.mean(f[mask0]))
    yates_slope = f1_mean - f0_mean
    two_cov = 2.0 * yates_slope * outcome_var
    forecast_var = float(np.mean((f - f_bar) ** 2))
    min_forecast_var = (yates_slope ** 2) * outcome_var
    excess_forecast_var = forecast_var - min_forecast_var
    yates_rhs = outcome_var + min_forecast_var + excess_forecast_var - two_cov + rel_large
    yates_residual = abs(brier_score - yates_rhs)

    # Spiegelhalter (1986) z-statistic under H0: E[y_i] = f_i
    exp_bs = float(np.mean(f * (1.0 - f)))
    var_bs = float(np.sum(f * (1.0 - f) * ((1.0 - 2.0 * f) ** 2))) / float(n * n)
    if var_bs > 1e-16:
        z_spieg = (brier_score - exp_bs) / math.sqrt(var_bs)
        p_spieg = math.erfc(abs(z_spieg) / math.sqrt(2.0))
    else:
        z_spieg = 0.0
        p_spieg = 1.0

    # Exact trapezoidal ROC AUC via Mann-Whitney ranks
    n1 = int(np.sum(mask1))
    n0 = int(np.sum(mask0))
    if n1 > 0 and n0 > 0:
        order = np.argsort(f, kind="mergesort")
        ranks = np.empty(n, dtype=np.float64)
        i = 0
        while i < n:
            j = i
            while j + 1 < n and abs(f[order[j + 1]] - f[order[i]]) <= 1e-12:
                j += 1
            avg_rank = 0.5 * float(i + j) + 1.0
            for t in range(i, j + 1):
                ranks[order[t]] = avg_rank
            i = j + 1
        sum_r1 = float(np.sum(ranks[mask1]))
        roc_auc = (sum_r1 - 0.5 * float(n1 * (n1 + 1))) / float(n1 * n0)
    else:
        roc_auc = 0.5

    # Sanders-modified Brier & Murphy grouped components
    groups = _quantile_groups(f, int(n_groups))
    sanders_mod_num = 0.0
    sanders_res_num = 0.0
    murphy_res_num = 0.0
    rel_small_num = 0.0
    for grp in groups:
        nj = float(grp.shape[0])
        fj = float(np.mean(f[grp]))
        yj = float(np.mean(y[grp]))
        sanders_mod_num += float(np.sum((fj - y[grp]) ** 2))
        sanders_res_num += nj * yj * (1.0 - yj)
        murphy_res_num += nj * ((yj - y_bar) ** 2)
        rel_small_num += nj * ((fj - yj) ** 2)

    return {
        "kernel_id": "BK-594",
        "n": int(n),
        "n_groups": len(groups),
        "brier_score": round(brier_score, 10),
        "sanders_modified_brier": round(sanders_mod_num / float(n), 10),
        "outcome_index_variance": round(outcome_var, 10),
        "sanders_resolution": round(sanders_res_num / float(n), 10),
        "murphy_resolution": round(murphy_res_num / float(n), 10),
        "reliability_in_the_small": round(rel_small_num / float(n), 10),
        "reliability_in_the_large": round(rel_large, 10),
        "yates_slope": round(yates_slope, 8),
        "two_covariance": round(two_cov, 10),
        "forecast_variance": round(forecast_var, 10),
        "min_forecast_variance": round(min_forecast_var, 10),
        "excess_forecast_variance": round(excess_forecast_var, 10),
        "yates_identity_residual": round(float(yates_residual), 12),
        "spiegelhalter_expected_brier": round(exp_bs, 10),
        "spiegelhalter_z": round(float(z_spieg), 6),
        "spiegelhalter_p_value": round(float(p_spieg), 8),
        "calibrated_at_05": bool(p_spieg >= 0.05),
        "roc_auc": round(float(roc_auc), 8),
    }


# ---------------------------------------------------------------------------
# BK-595: Merkle & Flores Log-Score GLM & Vuong Comparison
# ---------------------------------------------------------------------------


def bk595_merkle_flores_logscore_model_comparison(
    forecasts_a: Sequence[float | None],
    outcomes: Sequence[int | float],
    *,
    forecasts_b: Sequence[float | None] | None = None,
) -> dict[str, Any]:
    """Merkle & Flores log-score logistic recalibration LR test + Vuong paired forecaster test."""
    n_total = len(outcomes)
    if len(forecasts_a) != n_total or n_total < 4:
        raise ValueError("forecasts_a and outcomes must match length >= 4")
    y_all = np.asarray(outcomes, dtype=np.float64)
    if np.any((y_all != 0.0) & (y_all != 1.0)):
        raise ValueError("outcomes must be binary {0, 1}")

    valid_idx_a = [
        i
        for i, val in enumerate(forecasts_a)
        if val is not None and math.isfinite(float(val))
    ]
    if len(valid_idx_a) < 4:
        raise ValueError("forecasts_a needs >= 4 non-missing values")

    fa = np.clip(np.asarray([float(forecasts_a[i]) for i in valid_idx_a], dtype=np.float64), 1e-5, 1.0 - 1e-5)
    ya = y_all[valid_idx_a]
    logits_a = np.log(fa / (1.0 - fa))
    ll_raw_vec = ya * np.log(fa) + (1.0 - ya) * np.log(1.0 - fa)
    ll_raw = float(np.sum(ll_raw_vec))

    alpha_hat, beta_hat, q_cal = _fit_logistic_recalibration(logits_a, ya)
    ll_cal_vec = ya * np.log(q_cal) + (1.0 - ya) * np.log(1.0 - q_cal)
    ll_cal = float(np.sum(ll_cal_vec))

    lr_stat = max(0.0, 2.0 * (ll_cal - ll_raw))
    p_cal_chi2 = math.exp(-0.5 * lr_stat)
    na = len(valid_idx_a)
    aic = -2.0 * ll_cal + 4.0
    bic = -2.0 * ll_cal + 2.0 * math.log(float(na))
    if beta_hat < 0.85:
        diag = "OVERCONFIDENT"
    elif beta_hat > 1.15:
        diag = "UNDERCONFIDENT"
    else:
        diag = "WELL_SCALED"

    vuong: dict[str, Any] | None = None
    if forecasts_b is not None:
        if len(forecasts_b) != n_total:
            raise ValueError("forecasts_b length must match outcomes")
        shared = [
            i
            for i in valid_idx_a
            if forecasts_b[i] is not None and math.isfinite(float(forecasts_b[i]))
        ]
        if len(shared) < 4:
            raise ValueError("Need >= 4 shared non-missing items between forecasts_a and forecasts_b")
        fa_s = np.clip(np.asarray([float(forecasts_a[i]) for i in shared], dtype=np.float64), 1e-5, 1.0 - 1e-5)
        fb_s = np.clip(np.asarray([float(forecasts_b[i]) for i in shared], dtype=np.float64), 1e-5, 1.0 - 1e-5)
        ys = y_all[shared]
        diff = (ys * np.log(fa_s) + (1.0 - ys) * np.log(1.0 - fa_s)) - (
            ys * np.log(fb_s) + (1.0 - ys) * np.log(1.0 - fb_s)
        )
        sd_diff = float(np.std(diff, ddof=1))
        m_sh = len(shared)
        if sd_diff > 1e-12:
            v_z = float(np.mean(diff)) / (sd_diff / math.sqrt(float(m_sh)))
            v_p = math.erfc(abs(v_z) / math.sqrt(2.0))
        else:
            v_z = 0.0
            v_p = 1.0
        pref = "TIE" if v_p >= 0.05 else ("FORECASTER_A" if v_z > 0.0 else "FORECASTER_B")
        vuong = {
            "n_shared": int(m_sh),
            "mean_logscore_diff_a_minus_b": round(float(np.mean(diff)), 8),
            "vuong_z": round(float(v_z), 6),
            "vuong_p_value": round(float(v_p), 8),
            "preferred_forecaster": pref,
        }

    return {
        "kernel_id": "BK-595",
        "n_valid_a": int(na),
        "calibration_alpha": round(alpha_hat, 6),
        "calibration_beta": round(beta_hat, 6),
        "calibration_diagnosis": diag,
        "log_likelihood_raw": round(ll_raw, 6),
        "log_likelihood_recalibrated": round(ll_cal, 6),
        "lr_calibration_stat": round(lr_stat, 6),
        "lr_calibration_p_value": round(float(p_cal_chi2), 8),
        "aic_recalibrated": round(aic, 6),
        "bic_recalibrated": round(bic, 6),
        "vuong_comparison": vuong,
    }


# ---------------------------------------------------------------------------
# BK-596: Manokhin Conformal Seasonal Pools (CSP-Fixed & CSP-Adaptive)
# ---------------------------------------------------------------------------


def bk596_manokhin_conformal_seasonal_pools(
    history: Sequence[float],
    *,
    season_period: int = 1,
    horizon: int = 1,
    alpha: float = 0.10,
    decay: float = 0.90,
    adaptive: bool = True,
    n_samples: int = 500,
    seed: int = 20261126,
    actual_future: Sequence[float] | None = None,
) -> dict[str, Any]:
    """Training-free Conformal Seasonal Pools (Manokhin 2026, arXiv:2605.03789)."""
    y = np.asarray(history, dtype=np.float64)
    T = y.shape[0]
    if T < 6 or np.any(~np.isfinite(y)):
        raise ValueError("history must have >= 6 finite observations")
    m = max(1, int(season_period))
    H = max(1, int(horizon))
    alp = float(alpha)
    if not (0.0 < alp < 1.0):
        raise ValueError("alpha must lie in (0, 1)")

    # Signed calibration residuals from recent half of training history
    cal_start = max(m if T > m else 1, T // 2)
    step_lag = m if (m > 1 and cal_start >= m) else 1
    resids = y[cal_start:] - y[cal_start - step_lag : T - step_lag]
    if resids.shape[0] == 0:
        resids = np.diff(y[-max(2, min(T, 8)):])

    n_cycles = float(T) / float(m) if m > 1 else 0.0
    if adaptive:
        w_season = 0.0 if (m <= 1 or n_cycles < 2.0) else 0.5 * min(1.0, (n_cycles - 1.0) / 4.0)
    else:
        w_season = 0.5 if m > 1 else 0.0

    rng = np.random.default_rng(int(seed))
    ns = max(50, int(n_samples))
    steps_out: list[dict[str, Any]] = []
    sample_mat = np.empty((H, ns), dtype=np.float64)

    q_lo_level = 100.0 * (0.5 * alp)
    q_hi_level = 100.0 * (1.0 - 0.5 * alp)

    for h in range(1, H + 1):
        target_t = T + h - 1
        # Recursive seasonal naive lookup back into observed history
        src = target_t - m
        while src >= T:
            src -= m
        y_hat = float(y[src]) if (m > 1 and src >= 0) else float(y[-1])

        resid_draws = y_hat + rng.choice(resids, size=ns, replace=True)
        if m > 1 and w_season > 0.0:
            phase = target_t % m
            season_idx = np.arange(phase, T, m, dtype=np.int64)
            if season_idx.shape[0] > 0:
                ages = (T - 1 - season_idx).astype(np.float64) / float(m)
                wts = np.power(max(0.1, min(0.999, float(decay))), ages)
                wts /= np.sum(wts)
                season_vals = y[season_idx]
                season_draws = rng.choice(season_vals, size=ns, replace=True, p=wts)
                use_season = rng.random(ns) < w_season
                mixed = np.where(use_season, season_draws, resid_draws)
            else:
                mixed = resid_draws
        else:
            mixed = resid_draws

        sample_mat[h - 1, :] = mixed
        lo_v = float(np.percentile(mixed, q_lo_level))
        med_v = float(np.percentile(mixed, 50.0))
        hi_v = float(np.percentile(mixed, q_hi_level))
        steps_out.append(
            {
                "horizon_step": h,
                "seasonal_naive_anchor": round(y_hat, 6),
                "interval_lower": round(lo_v, 6),
                "median": round(med_v, 6),
                "interval_upper": round(hi_v, 6),
                "interval_width": round(hi_v - lo_v, 6),
            }
        )

    eval_metrics: dict[str, Any] | None = None
    if actual_future is not None:
        fut = np.asarray(actual_future, dtype=np.float64)
        if fut.shape != (H,):
            raise ValueError("actual_future must have length equal to horizon")
        crps_vec = _crps_empirical_matrix(sample_mat, fut)
        covered = [
            1.0 if (steps_out[i]["interval_lower"] <= float(fut[i]) <= steps_out[i]["interval_upper"]) else 0.0
            for i in range(H)
        ]
        # Mean quantile (pinball) loss across deciles 0.1..0.9
        taus = np.linspace(0.1, 0.9, 9)
        qs = np.percentile(sample_mat, taus * 100.0, axis=1).T  # (H, 9)
        err = fut[:, None] - qs
        pinball = np.maximum(taus[None, :] * err, (taus[None, :] - 1.0) * err)
        eval_metrics = {
            "mean_crps": round(float(np.mean(crps_vec)), 6),
            "mean_pinball_loss": round(float(np.mean(pinball)), 6),
            "empirical_coverage": round(float(np.mean(covered)), 6),
        }

    return {
        "kernel_id": "BK-596",
        "method": "CSP-Adaptive" if adaptive else "CSP-Fixed",
        "season_period": int(m),
        "horizon": int(H),
        "alpha": float(alp),
        "seasonal_pool_weight": round(float(w_season), 6),
        "calibration_residual_count": int(resids.shape[0]),
        "forecasts": steps_out,
        "evaluation": eval_metrics,
    }


# ---------------------------------------------------------------------------
# BK-597: SportRxiv 1087 Intercontinental Travel vs Circadian Prior
# ---------------------------------------------------------------------------


def bk597_sportrxiv1087_intercontinental_travel_prior(
    flight_hours: float,
    time_zones_crossed: float,
    *,
    direction: str = "east",
    recovery_nights: float = 2.0,
    arrival_strategy: str = "early_acclimation",
    origin_body_clock_kickoff_hour: float = 13.0,
) -> dict[str, Any]:
    """Clean-room separation of acute journey fatigue vs circadian desynchrony (SportRxiv.1087)."""
    fh = max(0.0, float(flight_hours))
    tz = max(0.0, float(time_zones_crossed))
    rec = max(0.25, float(recovery_nights))
    dir_norm = str(direction).strip().lower()
    if dir_norm not in ("east", "west", "neutral"):
        raise ValueError("direction must be 'east', 'west', or 'neutral'")
    strat = str(arrival_strategy).strip().lower()

    dir_mult = 1.25 if dir_norm == "east" else (0.95 if dir_norm == "west" else 0.75)
    journey_load = (fh / 15.0) * math.exp(-rec / 2.2) * dir_mult

    # Acclimation schedule (~1.0 TZ/night west, ~0.75 TZ/night east for early arrivals)
    acclim_rate = 1.0 if dir_norm == "west" else 0.75
    if strat == "short_stay":
        # Short stay aims to retain origin sleep timing rather than fully shifting
        circadian_misalignment_tz = min(tz, 3.5) * 0.55
    else:
        circadian_misalignment_tz = max(0.0, tz - rec * acclim_rate)

    # Optimal athletic alertness window peaks near 17:30 origin circadian time; nocturnal trough 23:00-07:00
    ko = float(origin_body_clock_kickoff_hour) % 24.0
    trough_penalty = 0.0
    if ko >= 23.0 or ko < 7.0:
        trough_penalty = 0.45
    elif 7.0 <= ko < 10.0:
        trough_penalty = 0.20

    circadian_drag_units = (circadian_misalignment_tz / 12.0) * 0.40 + trough_penalty
    raw_epa_drag = -min(0.08, max(0.0, 0.036 * journey_load + 0.024 * circadian_drag_units))
    raw_spread_pts = max(-2.5, min(0.0, raw_epa_drag * 30.0))

    return {
        "kernel_id": "BK-597",
        "flight_hours": round(fh, 2),
        "time_zones_crossed": round(tz, 2),
        "direction": dir_norm,
        "recovery_nights": round(rec, 2),
        "arrival_strategy": strat,
        "origin_body_clock_kickoff_hour": round(ko, 2),
        "journey_fatigue_load": round(float(journey_load), 6),
        "residual_circadian_misalignment_tz": round(float(circadian_misalignment_tz), 4),
        "delta_epa_per_play": round(float(raw_epa_drag), 6),
        "delta_spread_pts": round(float(raw_spread_pts), 4),
        "causal_attribution_caution": True,
        "case_study_small_n_warning": True,
    }


# ---------------------------------------------------------------------------
# BK-598: Wilks / Jolliffe Verification & Armstrong Method Selector
# ---------------------------------------------------------------------------


def bk598_wilks_jolliffe_armstrong_verification_and_selector(
    probs_matrix: Sequence[Sequence[float]] | None = None,
    obs_categories: Sequence[int] | None = None,
    *,
    binary_probs: Sequence[float] | None = None,
    binary_obs: Sequence[int | float] | None = None,
    binary_threshold: float = 0.5,
    ensemble_pit_values: Sequence[float] | None = None,
    n_observations: int = 100,
    expected_structural_change: str = "moderate",
    causal_knowledge: str = "high",
    n_diverse_models: int = 3,
    block_size: int = 5,
    n_bootstrap: int = 200,
    seed: int = 20261126,
) -> dict[str, Any]:
    """Wilks/Jolliffe multi-category & skill verification + Armstrong forecasting selection rules."""
    rps_out: dict[str, Any] | None = None
    if probs_matrix is not None and obs_categories is not None:
        P = np.asarray(probs_matrix, dtype=np.float64)
        cat = np.asarray(obs_categories, dtype=np.int64)
        n, K = P.shape
        if n < 2 or K < 2 or cat.shape != (n,):
            raise ValueError("probs_matrix must have shape (n >= 2, K >= 2) matching obs_categories")
        cdf_p = np.cumsum(P, axis=1)
        obs_one_hot = np.eye(K, dtype=np.float64)[np.clip(cat, 0, K - 1)]
        cdf_o = np.cumsum(obs_one_hot, axis=1)
        rps = float(np.mean(np.sum((cdf_p[:, :-1] - cdf_o[:, :-1]) ** 2, axis=1)) / float(K - 1))
        clim = np.mean(obs_one_hot, axis=0, keepdims=True)
        cdf_c = np.broadcast_to(np.cumsum(clim, axis=1), (n, K))
        rps_clim = float(np.mean(np.sum((cdf_c[:, :-1] - cdf_o[:, :-1]) ** 2, axis=1)) / float(K - 1))
        rpss = (1.0 - rps / rps_clim) if rps_clim > 1e-12 else 0.0
        rps_out = {"n": int(n), "k_categories": int(K), "rps": round(rps, 8), "rpss": round(float(rpss), 8)}

    binary_out: dict[str, Any] | None = None
    if binary_probs is not None and binary_obs is not None:
        bp = np.asarray(binary_probs, dtype=np.float64)
        bo = np.asarray(binary_obs, dtype=np.float64)
        nb = bp.shape[0]
        if nb < 4 or bo.shape != (nb,):
            raise ValueError("binary_probs and binary_obs must match length >= 4")
        pred_bin = bp >= float(binary_threshold)
        obs_bin = bo >= 0.5
        a = float(np.sum(pred_bin & obs_bin))
        b = float(np.sum(pred_bin & ~obs_bin))
        c = float(np.sum(~pred_bin & obs_bin))
        d = float(np.sum(~pred_bin & ~obs_bin))
        denom_pss = (a + c) * (b + d)
        pss = ((a * d - b * c) / denom_pss) if denom_pss > 0.0 else 0.0
        denom_hss = (a + c) * (c + d) + (a + b) * (b + d)
        hss = (2.0 * (a * d - b * c) / denom_hss) if denom_hss > 0.0 else 0.0

        # Circular block bootstrap 95% CI for Brier Skill Score (BSS)
        rng = np.random.default_rng(int(seed))
        bs_full = float(np.mean((bp - bo) ** 2))
        ybar = float(np.mean(bo))
        bs_clim = max(1e-12, ybar * (1.0 - ybar))
        bss_point = 1.0 - bs_full / bs_clim
        blk = max(1, min(nb, int(block_size)))
        n_blocks = max(1, math.ceil(nb / blk))
        bss_boot: list[float] = []
        for _ in range(max(40, int(n_bootstrap))):
            starts = rng.integers(0, nb, size=n_blocks)
            idx_list = np.concatenate([((starts[k] + np.arange(blk)) % nb) for k in range(n_blocks)])[:nb]
            bp_s = bp[idx_list]
            bo_s = bo[idx_list]
            ys = float(np.mean(bo_s))
            bc_s = max(1e-12, ys * (1.0 - ys))
            bss_boot.append(1.0 - float(np.mean((bp_s - bo_s) ** 2)) / bc_s)
        binary_out = {
            "peirce_pss": round(float(pss), 6),
            "heidke_hss": round(float(hss), 6),
            "bss_point": round(float(bss_point), 6),
            "bss_block_boot_ci95": [
                round(float(np.percentile(bss_boot, 2.5)), 6),
                round(float(np.percentile(bss_boot, 97.5)), 6),
            ],
        }

    pit_out: dict[str, Any] | None = None
    if ensemble_pit_values is not None:
        pits = np.clip(np.asarray(ensemble_pit_values, dtype=np.float64), 0.0, 0.999999)
        counts, _ = np.histogram(pits, bins=np.linspace(0.0, 1.0, 11))
        n_p = float(pits.shape[0])
        exp_c = n_p / 10.0
        chi2 = float(np.sum(((counts.astype(np.float64) - exp_c) ** 2) / max(1e-9, exp_c)))
        ends = int(counts[0] + counts[-1])
        mids = int(counts[4] + counts[5])
        if ends > 1.6 * mids and chi2 > 16.92:
            pit_shape = "UNDERDISPERSED_U_SHAPE"
        elif mids > 1.6 * ends and chi2 > 16.92:
            pit_shape = "OVERDISPERSED_DOME"
        elif int(counts[-1]) > 1.5 * max(1, int(counts[0])) or int(counts[0]) > 1.5 * max(1, int(counts[-1])):
            pit_shape = "BIASED_SLOPE"
        else:
            pit_shape = "WELL_CALIBRATED"
        pit_out = {
            "n_pits": int(n_p),
            "bin_counts_10": [int(x) for x in counts],
            "uniformity_chi2": round(chi2, 6),
            "diagnosis": pit_shape,
        }

    # Armstrong (2001) Principles of Forecasting Method-Selection Rules
    chg = str(expected_structural_change).strip().lower()
    ck = str(causal_knowledge).strip().lower()
    n_obs = int(n_observations)
    warnings: list[str] = []
    if n_obs < 30 and ck == "low":
        method = "STRUCTURED_JUDGMENT_DELPHI"
    elif chg == "large" and ck in ("high", "moderate"):
        method = "CAUSAL_ECONOMETRIC_OR_RULE_BASED"
        warnings.append("LARGE_CHANGE_AVOID_PURE_EXTRAPOLATION")
    elif ck in ("high", "moderate") and n_obs >= 50:
        method = "CAUSAL_PLUS_DAMPED_EXTRAPOLATION_COMBINE"
    else:
        method = "CONFORMAL_SEASONAL_POOL_OR_DAMPED_TREND"

    if int(n_diverse_models) < 3:
        warnings.append("COMBINE_AT_LEAST_3_DIVERSE_MODELS")

    return {
        "kernel_id": "BK-598",
        "rps_verification": rps_out,
        "binary_skill_verification": binary_out,
        "pit_rank_histogram": pit_out,
        "armstrong_selector": {
            "recommended_method": method,
            "use_damped_trend": True,
            "combine_diverse_forecasts": True,
            "combination_rule": "EQUAL_OR_TRIMMED_MEAN" if int(n_diverse_models) >= 3 else "ADD_DIVERSE_EXPERT_MODELS",
            "warnings": warnings,
        },
    }


def run_v68_verification_csp_travel_showcase(
    *,
    seed: int = 20261126,
) -> dict[str, Any]:
    """Run all 6 Sovereign V68 kernels (`BK-593..BK-598`) and return SHA-256-sealed summary."""
    rng = np.random.default_rng(int(seed))
    p = np.clip(rng.beta(2.2, 2.2, size=180), 0.08, 0.92)
    y = rng.binomial(1, p)

    bk593_brier = bk593_siegert_generalized_score_decomposition(p, y, score_type="brier", recalibration="binning")
    ens = p[:, None] + rng.normal(0.0, 0.25, size=(180, 20))
    cont_y = p + rng.normal(0.0, 0.20, size=180)
    bk593_crps = bk593_siegert_generalized_score_decomposition(ens, cont_y, score_type="crps")

    bk594 = bk594_yates_sanders_spiegelhalter_brier_audit(p, y)
    alt_p = [None if i % 15 == 0 else float(np.clip(0.5 + 0.3 * (v - 0.5), 0.05, 0.95)) for i, v in enumerate(p)]
    bk595 = bk595_merkle_flores_logscore_model_comparison(p.tolist(), y.tolist(), forecasts_b=alt_p)

    t_idx = np.arange(48, dtype=np.float64)
    series = 22.0 + 4.5 * np.sin(2.0 * math.pi * t_idx / 4.0) + rng.normal(0.0, 1.2, size=48)
    fut = 22.0 + 4.5 * np.sin(2.0 * math.pi * np.arange(48, 52) / 4.0) + rng.normal(0.0, 1.2, size=4)
    bk596 = bk596_manokhin_conformal_seasonal_pools(
        series.tolist(), season_period=4, horizon=4, actual_future=fut.tolist(), seed=seed
    )

    melb_short = bk597_sportrxiv1087_intercontinental_travel_prior(
        15.0, 17.0, direction="west", recovery_nights=1.15, arrival_strategy="short_stay", origin_body_clock_kickoff_hour=21.0
    )
    melb_early = bk597_sportrxiv1087_intercontinental_travel_prior(
        15.0, 17.0, direction="west", recovery_nights=7.0, arrival_strategy="early_acclimation", origin_body_clock_kickoff_hour=21.0
    )
    bk598 = bk598_wilks_jolliffe_armstrong_verification_and_selector(
        probs_matrix=[[0.6, 0.3, 0.1], [0.2, 0.5, 0.3], [0.1, 0.2, 0.7], [0.5, 0.4, 0.1]],
        obs_categories=[0, 1, 2, 0],
        binary_probs=p.tolist(),
        binary_obs=y.tolist(),
        ensemble_pit_values=rng.uniform(0.0, 1.0, size=120).tolist(),
        n_observations=180,
        expected_structural_change="large",
        causal_knowledge="high",
        n_diverse_models=5,
        seed=seed,
    )

    summary = {
        "schema": "gse_sovereign_v68_verification_csp_travel_v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "kernels": ["BK-593", "BK-594", "BK-595", "BK-596", "BK-597", "BK-598"],
        "bk593_siegert_brier": bk593_brier,
        "bk593_siegert_crps": bk593_crps,
        "bk594_yates_spiegelhalter": bk594,
        "bk595_merkle_flores": bk595,
        "bk596_manokhin_csp": bk596,
        "bk597_travel_prior": {"short_stay_vs_early": {"short_stay": melb_short, "early_acclimation": melb_early}},
        "bk598_wilks_armstrong": bk598,
    }
    canon = json.dumps(summary, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    summary["summary_sha256"] = hashlib.sha256(canon).hexdigest()
    return summary
