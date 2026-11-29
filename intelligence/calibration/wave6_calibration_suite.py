"""Wave 6 Recovery & Calibration Protocol Suite (Steps 2-10).

Implements:
- Step 2: Frozen ECE protocol (adaptive equal-mass, 10 bins)
- Step 3: ESL 7.10.2 fold-wrapped feature selection + planted-leak self-test
- Step 4: Logistic calibration intercept + slope (a, b, SE, Wald z)
- Step 5: Diebold Ch. 11 PIT histograms, lag-1..4 correlogram, Christoffersen
          conditional coverage (LR_uc, LR_ind, LR_cc), and p.390 PIT reweighting
- Step 6: Murphy finite-bin decomposition with bin_residual check (0.2438 vs 0.2106)
- Step 7: Barocas Ch. 3 per-slice calibration flags & per-slice MAP Platt scaling
- Step 8: Season-blocked walk-forward splitter with purge & embargo
- Step 9: Computable PBO (CSCV) & Deflated Sharpe Ratio (Bailey / Lopez de Prado)
- Step 10: Recalibration cadence policy & trigger-to-refit JSONL monitoring log
"""
from __future__ import annotations

import itertools
import json
import math
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]

FROZEN_ECE_PROTOCOL: dict[str, Any] = {
    "method": "adaptive_equal_mass",
    "n_bins": 10,
    "min_slice_n": 40,
    "max_ece_threshold": 0.04,
    "frozen_date": "2026-11-28",
    "provenance": "DEEP-DIG-WAVE6-RECOVERY-CALIBRATION Step 2 / intelligence/trust/calibration.py",
}


def _sigmoid(z: np.ndarray | float) -> np.ndarray | float:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -40.0, 40.0)))


def _logit(p: np.ndarray) -> np.ndarray:
    pc = np.clip(np.asarray(p, dtype=float), 1e-9, 1.0 - 1e-9)
    return np.log(pc / (1.0 - pc))


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_ppf(p: float) -> float:
    """Acklam normal inverse CDF approximation for DSR / quantile calculations."""
    p = max(1e-12, min(1.0 - 1e-12, float(p)))
    a = (-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02, 1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00)
    b = (-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02, 6.680131188771972e01, -1.328068155288572e01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00, -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00, 3.754408661907416e00)
    plow, phigh = 0.02425, 1.0 - 0.02425
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1.0)
    if p <= phigh:
        q = p - 0.5
        r = q * q
        return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1.0)
    q = math.sqrt(-2.0 * math.log(1.0 - p))
    return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1.0)


# --- Step 2: Frozen adaptive ECE ---------------------------------------------

def compute_frozen_ece(p: Sequence[float], y: Sequence[float], n_bins: int = 10) -> float:
    """Compute equal-mass adaptive ECE per FROZEN_ECE_PROTOCOL."""
    pa = np.asarray(p, dtype=float)
    ya = np.asarray(y, dtype=float)
    if len(pa) == 0:
        return 0.0
    order = np.argsort(pa, kind="stable")
    ece = 0.0
    for idx in np.array_split(order, min(n_bins, len(pa))):
        if len(idx) == 0:
            continue
        ece += (len(idx) / len(pa)) * abs(float(ya[idx].mean()) - float(pa[idx].mean()))
    return round(float(ece), 6)


# --- Step 3: ESL 7.10.2 Fold-Wrapped CV + Planted-Leak Self-Test --------------

def fold_wrapped_cv_select(
    X: np.ndarray,
    y: np.ndarray,
    n_splits: int = 5,
    top_k: int = 5,
) -> dict[str, Any]:
    """ESL 7.10.2 wrong vs right way: feature screening STRICTLY inside each fold."""
    n = len(y)
    idx = np.arange(n)
    folds = np.array_split(idx, n_splits)
    preds_clean = np.zeros(n, dtype=float)
    for val_idx in folds:
        tr_mask = np.ones(n, dtype=bool)
        tr_mask[val_idx] = False
        X_tr, y_tr = X[tr_mask], y[tr_mask]
        X_va = X[val_idx]
        # Screen top_k features correlated with y ONLY inside training fold
        yc = y_tr - y_tr.mean()
        corrs = np.abs((X_tr - X_tr.mean(axis=0)).T @ yc) / np.maximum(1e-12, np.std(X_tr, axis=0) * len(y_tr))
        cols = np.argsort(corrs)[-min(top_k, X.shape[1]):]
        # Simple ridge classifier score
        Xt = X_tr[:, cols]
        w = np.linalg.solve(Xt.T @ Xt + 5.0 * np.eye(len(cols)), Xt.T @ (y_tr - 0.5))
        preds_clean[val_idx] = 0.5 + X_va[:, cols] @ w
    acc_clean = float(np.mean((preds_clean >= 0.5) == (y >= 0.5)))
    return {"fold_wrapped_accuracy": round(acc_clean, 4), "n_obs": int(n), "top_k": top_k}


def planted_leak_self_test(seed: int = 42, n: int = 120, p: int = 2000, top_k: int = 10) -> dict[str, Any]:
    """Planted-leak unit verification from ESL 7.10.2 on pure i.i.d. noise.

    If feature screening runs BEFORE CV splits, pure noise appears strongly predictive (>0.65).
    If fold-wrapped properly, OOS accuracy stays near the honest 0.50 null (~0.40..0.58).
    """
    rng = np.random.default_rng(seed)
    X = rng.normal(0.0, 1.0, size=(n, p))
    y = rng.integers(0, 2, size=n).astype(float)

    # Wrong way (leaky screening outside folds)
    yc = y - y.mean()
    leaky_corrs = np.abs((X - X.mean(axis=0)).T @ yc)
    leaky_cols = np.argsort(leaky_corrs)[-top_k:]
    preds_leaky = np.zeros(n)
    for va in np.array_split(np.arange(n), 5):
        tr = np.ones(n, dtype=bool)
        tr[va] = False
        Xt = X[tr][:, leaky_cols]
        w = np.linalg.solve(Xt.T @ Xt + 1.0 * np.eye(top_k), Xt.T @ (y[tr] - 0.5))
        preds_leaky[va] = 0.5 + X[va][:, leaky_cols] @ w
    acc_leaky = float(np.mean((preds_leaky >= 0.5) == (y >= 0.5)))

    # Right way (ESL 7.10.2 fold-wrapped)
    clean_res = fold_wrapped_cv_select(X, y, n_splits=5, top_k=top_k)
    return {
        "leaky_pre_split_accuracy": round(acc_leaky, 4),
        "fold_wrapped_accuracy": clean_res["fold_wrapped_accuracy"],
        "optimism_bias_exposed": round(acc_leaky - clean_res["fold_wrapped_accuracy"], 4),
        "self_test_passed": acc_leaky > 0.65 and abs(clean_res["fold_wrapped_accuracy"] - 0.5) < 0.12,
    }


# --- Step 4: Logistic Calibration Intercept & Slope --------------------------

def calibration_intercept_slope(p: Sequence[float], y: Sequence[float], lam: float = 1e-4) -> dict[str, Any]:
    """Fit Cox logistic calibration model y ~ sigmoid(a + b * logit(p))."""
    pa = np.asarray(p, dtype=float)
    ya = np.asarray(y, dtype=float)
    if len(pa) < 5:
        return {"n": len(pa), "intercept_a": 0.0, "slope_b": 1.0, "status": "insufficient_sample"}
    z = _logit(pa)
    X = np.column_stack([np.ones_like(z), z])
    w = np.array([0.0, 1.0], dtype=float)
    H = np.eye(2)
    for _ in range(40):
        pred = _sigmoid(X @ w)
        wv = np.clip(pred * (1.0 - pred), 1e-9, None)
        g = X.T @ (pred - ya) + lam * np.array([w[0], w[1] - 1.0])
        H = (X.T * wv) @ X + lam * np.eye(2)
        step = np.linalg.solve(H, g)
        w -= step
        if float(np.max(np.abs(step))) < 1e-10:
            break
    cov = np.linalg.inv(H)
    se_a = float(math.sqrt(max(1e-12, cov[0, 0])))
    se_b = float(math.sqrt(max(1e-12, cov[1, 1])))
    return {
        "n": int(len(pa)),
        "intercept_a": round(float(w[0]), 4),
        "slope_b": round(float(w[1]), 4),
        "se_a": round(se_a, 4),
        "se_b": round(se_b, 4),
        "z_intercept_0": round(float(w[0] / se_a), 3),
        "z_slope_1": round(float((w[1] - 1.0) / se_b), 3),
        "well_calibrated": bool(abs(float(w[0])) <= 0.20 and 0.80 <= float(w[1]) <= 1.25),
    }


# --- Step 5: Diebold Ch.11 PIT, Correlogram, Christoffersen CC, p.390 Reweight

def christoffersen_coverage_test(violations: Sequence[int], nominal_alpha: float) -> dict[str, Any]:
    """Christoffersen (1998) LR_uc + LR_ind = LR_cc conditional coverage test."""
    v = np.asarray(violations, dtype=int)
    n = len(v)
    if n < 10:
        return {"n": n, "status": "insufficient_sample"}
    n1 = int(v.sum())
    n0 = n - n1
    pi_hat = min(1.0 - 1e-9, max(1e-9, n1 / n))
    a = min(1.0 - 1e-9, max(1e-9, nominal_alpha))
    ll_null = n0 * math.log(1.0 - a) + n1 * math.log(a)
    ll_alt = (n0 * math.log(1.0 - pi_hat) if n0 else 0.0) + (n1 * math.log(pi_hat) if n1 else 0.0)
    lr_uc = max(0.0, -2.0 * (ll_null - ll_alt))

    # Markov independence transitions n_ij
    n00 = int(np.sum((v[:-1] == 0) & (v[1:] == 0)))
    n01 = int(np.sum((v[:-1] == 0) & (v[1:] == 1)))
    n10 = int(np.sum((v[:-1] == 1) & (v[1:] == 0)))
    n11 = int(np.sum((v[:-1] == 1) & (v[1:] == 1)))
    pi0 = n01 / max(1, n00 + n01)
    pi1 = n11 / max(1, n10 + n11)
    pi2 = (n01 + n11) / max(1, n00 + n01 + n10 + n11)

    def _safe_term(cnt: int, p_val: float) -> float:
        return cnt * math.log(max(1e-12, p_val)) if cnt > 0 else 0.0

    ll_ind0 = _safe_term(n00 + n10, 1.0 - pi2) + _safe_term(n01 + n11, pi2)
    ll_ind1 = _safe_term(n00, 1.0 - pi0) + _safe_term(n01, pi0) + _safe_term(n10, 1.0 - pi1) + _safe_term(n11, pi1)
    lr_ind = max(0.0, -2.0 * (ll_ind0 - ll_ind1))
    lr_cc = lr_uc + lr_ind
    return {
        "n": int(n),
        "nominal_alpha": round(nominal_alpha, 4),
        "empirical_exceedance_rate": round(n1 / n, 4),
        "lr_uc": round(lr_uc, 4),
        "lr_ind": round(lr_ind, 4),
        "lr_cc": round(lr_cc, 4),
        "passes_cc_95": bool(lr_cc <= 5.991),  # chi2(2) 95% critical value
    }


def pit_diagnostics(pit_values: Sequence[float], nominal_interval_alpha: float = 0.10) -> dict[str, Any]:
    """Diebold Ch. 11 PIT 10-bin histogram, lag 1-4 correlogram, and Christoffersen test."""
    u = np.clip(np.asarray(pit_values, dtype=float), 1e-6, 1.0 - 1e-6)
    n = len(u)
    counts, edges = np.histogram(u, bins=np.linspace(0.0, 1.0, 11))
    expected = max(1e-9, n / 10.0)
    chi2_uniform = float(np.sum(((counts - expected) ** 2) / expected))

    # Correlogram at lags 1..4
    uc = u - u.mean()
    var = float(np.dot(uc, uc))
    acfs: dict[str, float] = {}
    for lag in range(1, 5):
        if n > lag and var > 1e-12:
            acfs[f"lag_{lag}"] = round(float(np.dot(uc[:-lag], uc[lag:]) / var), 4)
        else:
            acfs[f"lag_{lag}"] = 0.0

    # Two-sided central interval exceedance for Christoffersen check
    half = nominal_interval_alpha / 2.0
    violations = ((u < half) | (u > 1.0 - half)).astype(int)
    cc = christoffersen_coverage_test(violations, nominal_alpha=nominal_interval_alpha)
    return {
        "n": int(n),
        "histogram_10bins": [int(c) for c in counts],
        "expected_per_bin": round(expected, 2),
        "uniformity_chi2_df9": round(chi2_uniform, 4),
        "uniform_passes_95": bool(chi2_uniform <= 16.919),
        "pit_correlogram": acfs,
        "christoffersen_cc": cc,
    }


def diebold_pit_reweight(pit_train: Sequence[float], pit_eval: Sequence[float]) -> np.ndarray:
    """Diebold Ch.11 p.390 PIT recalibration mapping via empirical CDF of historical PITs."""
    tr = np.sort(np.clip(np.asarray(pit_train, dtype=float), 1e-6, 1.0 - 1e-6))
    ev = np.clip(np.asarray(pit_eval, dtype=float), 1e-6, 1.0 - 1e-6)
    ranks = np.searchsorted(tr, ev, side="right") / max(1, len(tr))
    return np.clip(ranks, 1e-6, 1.0 - 1e-6)


# --- Step 6: Murphy Decomposition + Finite-Bin bin_residual ------------------

def murphy_brier_decomposition(p: Sequence[float], y: Sequence[float], n_bins: int = 10) -> dict[str, Any]:
    """Murphy (1973) Brier = Reliability - Resolution + Uncertainty + bin_residual."""
    pa = np.asarray(p, dtype=float)
    ya = np.asarray(y, dtype=float)
    n = len(pa)
    if n == 0:
        return {"brier": 0.0, "reliability": 0.0, "resolution": 0.0, "uncertainty": 0.0, "bin_residual": 0.0}
    brier = float(np.mean((pa - ya) ** 2))
    o_bar = float(np.mean(ya))
    uncertainty = o_bar * (1.0 - o_bar)
    order = np.argsort(pa, kind="stable")
    rel = 0.0
    res = 0.0
    for idx in np.array_split(order, min(n_bins, n)):
        nk = len(idx)
        if nk == 0:
            continue
        p_k = float(np.mean(pa[idx]))
        o_k = float(np.mean(ya[idx]))
        rel += (nk / n) * ((p_k - o_k) ** 2)
        res += (nk / n) * ((o_k - o_bar) ** 2)
    bin_residual = brier - (rel - res + uncertainty)
    return {
        "n": int(n),
        "brier": round(brier, 6),
        "reliability": round(rel, 6),
        "resolution": round(res, 6),
        "uncertainty": round(uncertainty, 6),
        "bin_residual": round(bin_residual, 6),
        "identity_holds": bool(abs(bin_residual) < 0.02),
    }


# --- Step 7: Barocas Ch.3 Per-Slice Calibration Flags & Per-Slice Platt ------

def barocas_per_slice_calibration(
    p: Sequence[float],
    y: Sequence[float],
    slices: Sequence[str],
    min_n: int = 40,
) -> dict[str, Any]:
    """Evaluate calibration separately on each slice; flag & fit per-slice Platt if drifted."""
    pa = np.asarray(p, dtype=float)
    ya = np.asarray(y, dtype=float)
    sa = np.asarray(slices, dtype=object)
    out: dict[str, Any] = {}
    flagged_count = 0
    for sl in sorted({str(x) for x in sa}):
        m = sa == sl
        n_s = int(np.sum(m))
        if n_s < min_n:
            out[sl] = {"n": n_s, "status": f"held_below_min_n_{min_n}", "flagged": False}
            continue
        p_s, y_s = pa[m], ya[m]
        ece_s = compute_frozen_ece(p_s, y_s, n_bins=FROZEN_ECE_PROTOCOL["n_bins"])
        slope_res = calibration_intercept_slope(p_s, y_s)
        flagged = bool(ece_s > FROZEN_ECE_PROTOCOL["max_ece_threshold"] or not slope_res["well_calibrated"])
        if flagged:
            flagged_count += 1
        # Regularized MAP Platt (L2 lam=1.0) on slice
        z_s = _logit(p_s)
        X = np.column_stack([np.ones_like(z_s), z_s])
        w = np.array([0.0, 1.0], dtype=float)
        for _ in range(30):
            pred = _sigmoid(X @ w)
            wv = np.clip(pred * (1.0 - pred), 1e-9, None)
            g = X.T @ (pred - y_s) + 1.0 * np.array([w[0], w[1] - 1.0])
            H = (X.T * wv) @ X + 1.0 * np.eye(2)
            step = np.linalg.solve(H, g)
            w -= step
            if float(np.max(np.abs(step))) < 1e-9:
                break
        p_platt = _sigmoid(w[0] + w[1] * z_s)
        out[sl] = {
            "n": n_s,
            "raw_ece": ece_s,
            "slope_b": slope_res["slope_b"],
            "intercept_a": slope_res["intercept_a"],
            "flagged": flagged,
            "post_slice_platt_ece": compute_frozen_ece(p_platt, y_s, n_bins=FROZEN_ECE_PROTOCOL["n_bins"]),
            "platt_params": {"a": round(float(w[0]), 4), "b": round(float(w[1]), 4)},
        }
    return {"slices": out, "flagged_slices_count": flagged_count}


# --- Step 8: Season-Blocked Walk-Forward Default Splitter (Purge + Embargo) --

@dataclass(frozen=True)
class SeasonWalkForwardSplit:
    train_idx: np.ndarray
    test_idx: np.ndarray
    train_seasons: tuple[int, ...]
    test_season: int
    purge_weeks: int
    embargo_weeks: int


def season_walk_forward_splits(
    seasons: Sequence[int],
    weeks: Sequence[int],
    min_train_seasons: int = 2,
    purge_weeks: int = 1,
    embargo_weeks: int = 1,
) -> list[SeasonWalkForwardSplit]:
    """Season-blocked walk-forward splitter enforcing purge + embargo against temporal leakage."""
    s_arr = np.asarray(seasons, dtype=int)
    w_arr = np.asarray(weeks, dtype=int)
    uniq_s = sorted(int(s) for s in np.unique(s_arr))
    splits: list[SeasonWalkForwardSplit] = []
    gap_weeks = purge_weeks + embargo_weeks
    for i in range(min_train_seasons, len(uniq_s)):
        eval_s = uniq_s[i]
        prior_s = tuple(uniq_s[:i])
        max_tr_s = prior_s[-1]
        # Exclude trailing weeks of prior season within purge+embargo of next season kickoff (week 1)
        tr_mask = (s_arr < max_tr_s) | ((s_arr == max_tr_s) & (w_arr <= 18 - gap_weeks))
        te_mask = s_arr == eval_s
        if np.any(tr_mask) and np.any(te_mask):
            splits.append(
                SeasonWalkForwardSplit(
                    train_idx=np.where(tr_mask)[0],
                    test_idx=np.where(te_mask)[0],
                    train_seasons=prior_s,
                    test_season=eval_s,
                    purge_weeks=purge_weeks,
                    embargo_weeks=embargo_weeks,
                )
            )
    return splits


# --- Step 9: Computable PBO (CSCV) & Deflated Sharpe Ratio -------------------

def compute_cscv_pbo(returns_matrix: np.ndarray, n_subsets: int = 8) -> dict[str, Any]:
    """Bailey, Borwein, Lopez de Prado, Zhu (2017) CSCV Probability of Backtest Overfitting."""
    M = np.asarray(returns_matrix, dtype=float)  # shape (T_obs, N_configs)
    T, N = M.shape
    blocks = np.array_split(np.arange(T), n_subsets)
    half = n_subsets // 2
    lambdas: list[float] = []
    for combo in itertools.combinations(range(n_subsets), half):
        is_idx = np.concatenate([blocks[i] for i in combo])
        oos_idx = np.concatenate([blocks[i] for i in range(n_subsets) if i not in combo])
        is_mat, oos_mat = M[is_idx], M[oos_idx]
        sr_is = is_mat.mean(axis=0) / np.maximum(1e-9, is_mat.std(axis=0, ddof=1))
        sr_oos = oos_mat.mean(axis=0) / np.maximum(1e-9, oos_mat.std(axis=0, ddof=1))
        best_col = int(np.argmax(sr_is))
        # Relative rank omega_c of IS winner in OOS
        rank = float(np.sum(sr_oos <= sr_oos[best_col])) / float(N + 1)
        rank = max(1e-6, min(1.0 - 1e-6, rank))
        lambdas.append(math.log(rank / (1.0 - rank)))
    pbo = float(np.mean([1.0 if lam < 0.0 else 0.0 for lam in lambdas]))
    return {
        "n_combinations": len(lambdas),
        "n_configs": int(N),
        "pbo": round(pbo, 4),
        "median_logit_rank": round(float(np.median(lambdas)), 4),
        "passes_pbo_lt_0_50": bool(pbo < 0.50),
    }


def deflated_sharpe_ratio(
    observed_sr: float,
    sr_trials_std: float,
    n_trials: int,
    n_obs: int,
    skew: float = 0.0,
    kurt: float = 3.0,
) -> dict[str, Any]:
    """Bailey & Lopez de Prado (2014) Deflated Sharpe Ratio (PSR against expected max SR)."""
    euler_gamma = 0.5772156649
    nt = max(2, int(n_trials))
    sr0 = float(sr_trials_std) * (
        (1.0 - euler_gamma) * _norm_ppf(1.0 - 1.0 / nt)
        + euler_gamma * _norm_ppf(1.0 - 1.0 / (nt * math.e))
    )
    denom_sq = max(1e-9, 1.0 - float(skew) * observed_sr + ((float(kurt) - 1.0) / 4.0) * (observed_sr ** 2))
    z_dsr = ((observed_sr - sr0) * math.sqrt(max(1, n_obs - 1))) / math.sqrt(denom_sq)
    dsr = _norm_cdf(z_dsr)
    return {
        "observed_sr": round(float(observed_sr), 4),
        "expected_max_sr_null": round(sr0, 4),
        "n_trials": int(nt),
        "n_obs": int(n_obs),
        "dsr": round(dsr, 4),
        "passes_dsr_95": bool(dsr >= 0.95),
    }


# --- Step 10: Recalibration Cadence Policy & Trigger-to-Refit Log ------------

@dataclass(frozen=True)
class RecalibrationPolicy:
    min_settled_since_fit: int = 100
    max_rolling_ece: float = 0.04
    min_slope_b: float = 0.80
    max_slope_b: float = 1.25
    max_rolling_reliability: float = 0.008


def evaluate_and_log_recalibration(
    p: Sequence[float],
    y: Sequence[float],
    pit_values: Sequence[float] | None = None,
    policy: RecalibrationPolicy | None = None,
    log_path: str | Path | None = None,
) -> dict[str, Any]:
    """Evaluate drift triggers (ECE, Murphy Reliability, slope, PIT CC) and append JSONL log."""
    pol = policy or RecalibrationPolicy()
    ece = compute_frozen_ece(p, y, n_bins=FROZEN_ECE_PROTOCOL["n_bins"])
    murphy = murphy_brier_decomposition(p, y, n_bins=FROZEN_ECE_PROTOCOL["n_bins"])
    slope_res = calibration_intercept_slope(p, y)
    triggers: list[str] = []
    if len(p) >= pol.min_settled_since_fit:
        if ece > pol.max_rolling_ece:
            triggers.append(f"ece_drift:{ece}>{pol.max_rolling_ece}")
        if murphy["reliability"] > pol.max_rolling_reliability:
            triggers.append(f"murphy_reliability:{murphy['reliability']}>{pol.max_rolling_reliability}")
        if not (pol.min_slope_b <= slope_res["slope_b"] <= pol.max_slope_b):
            triggers.append(f"slope_drift:{slope_res['slope_b']}")
    pit_res = pit_diagnostics(pit_values) if pit_values is not None else None
    if pit_res and not pit_res["christoffersen_cc"]["passes_cc_95"]:
        triggers.append("christoffersen_cc_failed")

    entry = {
        "n_obs": int(len(p)),
        "ece": ece,
        "murphy": murphy,
        "slope_intercept": slope_res,
        "recalibration_triggered": len(triggers) > 0,
        "triggers": triggers,
        "policy": asdict(pol),
    }
    lp = Path(log_path) if log_path else (REPO_ROOT / "data" / "calibration" / "recalibration_trigger_log.jsonl")
    lp.parent.mkdir(parents=True, exist_ok=True)
    with open(lp, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")
    return entry
