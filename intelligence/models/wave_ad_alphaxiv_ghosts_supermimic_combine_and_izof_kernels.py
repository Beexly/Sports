"""Wave AD Clean-Room Mathematical Kernels from Garrett's Private alphaXiv Library:
- NFL Ghosts (Yurko, Nguyen & Pelechrinis, arXiv:2406.17220v2): Random-Forest Conditional Density Estimation (RFCDE) & 2D Ghost Defender Spatial EPV Delta
- SuperMimic (Liao, Shao, Long, Zakka, Horowitz, Abbeel & Sreenath): Differentiable Survival-Weighted SHAC Rollout Value & Analytic Backprop Hazard Gradients
- NFL Combine Career Hurdle (Szekely, Sinnott, Halow & Ryan, arXiv:2303.05774v1): Two-Stage Matriculation vs Snap-Volume Hurdle Estimator
- Master Data Compendium Part III (Hanin IZOF & Yerkes-Dodson Arousal Curve)

Strict 7-bit ASCII.
"""
from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import brier_score_loss, r2_score, roc_auc_score
from sklearn.preprocessing import StandardScaler


def fit_predict_rfcde_ghost_defender_epv(
    X_tr: np.ndarray | Sequence[Sequence[float]],
    y_yac_tr: Sequence[float] | np.ndarray,
    X_te: np.ndarray | Sequence[Sequence[float]],
    y_grid: Sequence[float] | np.ndarray | None = None,
    bw_yds: float = 1.75,
    n_trees: int = 60,
    epv_per_yd: float = 0.075,
    y_te: Sequence[float] | np.ndarray | None = None,
) -> dict[str, Any]:
    """Yurko et al. (2406.17220v2) Random-Forest Conditional Density Estimation (RFCDE) for YAC & EPV."""
    Xtr = np.asarray(X_tr, dtype=np.float64)
    Xte = np.asarray(X_te, dtype=np.float64)
    ytr = np.asarray(y_yac_tr, dtype=np.float64).ravel()
    if Xtr.ndim == 1:
        Xtr = Xtr[:, None]
    if Xte.ndim == 1:
        Xte = Xte[:, None]

    sc = StandardScaler().fit(Xtr)
    Ztr = sc.transform(Xtr)
    Zte = sc.transform(Xte)

    rf = RandomForestRegressor(
        n_estimators=max(10, int(n_trees)),
        min_samples_leaf=max(5, min(15, len(ytr) // 10)),
        random_state=42,
        n_jobs=1,
    ).fit(Ztr, ytr)

    grid = (
        np.asarray(y_grid, dtype=np.float64).ravel()
        if y_grid is not None
        else np.linspace(-3.0, 28.0, 125, dtype=np.float64)
    )
    bw = max(0.2, float(bw_yds))

    # Build sparse per-tree leaf -> training index lookup for O(B * |leaf|) fast RFCDE evaluation
    leaves_tr = rf.apply(Ztr)
    leaves_te = rf.apply(Zte)
    n_trees_fit = leaves_tr.shape[1]
    n_tr = len(ytr)
    n_te = len(Zte)

    leaf_maps: list[dict[int, np.ndarray]] = []
    for b_idx in range(n_trees_fit):
        col = leaves_tr[:, b_idx]
        order = np.argsort(col)
        sorted_ids = col[order]
        uniq, starts, counts = np.unique(sorted_ids, return_index=True, return_counts=True)
        leaf_maps.append({int(lid): order[st : st + cnt] for lid, st, cnt in zip(uniq, starts, counts)})

    densities = np.zeros((n_te, grid.size), dtype=np.float64)
    norm_const = 1.0 / (bw * math.sqrt(2.0 * math.pi))
    for i_te in range(n_te):
        w_sum = np.zeros(n_tr, dtype=np.float64)
        for b_idx in range(n_trees_fit):
            idx_arr = leaf_maps[b_idx].get(int(leaves_te[i_te, b_idx]))
            if idx_arr is not None and idx_arr.size > 0:
                w_sum[idx_arr] += 1.0 / float(idx_arr.size * n_trees_fit)
        nz = np.flatnonzero(w_sum > 0.0)
        if nz.size == 0:
            y_sub = ytr
            w_sub = np.full(n_tr, 1.0 / float(n_tr), dtype=np.float64)
        else:
            y_sub = ytr[nz]
            w_sub = w_sum[nz] / float(np.sum(w_sum[nz]))
        k_mat = norm_const * np.exp(-0.5 * ((grid[:, None] - y_sub[None, :]) / bw) ** 2)
        d_raw = k_mat @ w_sub
        area = float(np.trapezoid(d_raw, grid)) if hasattr(np, "trapezoid") else float(np.trapz(d_raw, grid))
        densities[i_te] = d_raw / max(1e-12, area)

    dy = np.gradient(grid)
    probs = densities * dy[None, :]
    probs /= np.maximum(np.sum(probs, axis=1, keepdims=True), 1e-12)
    cdf = np.cumsum(probs, axis=1)

    cond_mean = probs @ grid
    q10 = np.array([float(grid[min(grid.size - 1, int(np.searchsorted(cdf[i], 0.10)))]) for i in range(n_te)])
    q50 = np.array([float(grid[min(grid.size - 1, int(np.searchsorted(cdf[i], 0.50)))]) for i in range(n_te)])
    q90 = np.array([float(grid[min(grid.size - 1, int(np.searchsorted(cdf[i], 0.90)))]) for i in range(n_te)])
    epv_hat = cond_mean * float(epv_per_yd)

    out: dict[str, Any] = {
        "y_grid": grid,
        "densities": densities,
        "cond_mean": cond_mean,
        "q10": q10,
        "q50": q50,
        "q90": q90,
        "expected_epv": epv_hat,
    }
    if y_te is not None:
        yte = np.asarray(y_te, dtype=np.float64).ravel()
        # Exact CRPS integrated over y_grid: sum_g (F(y_g) - I[y_g >= y_i])^2 * dy_g
        heav = (grid[None, :] >= yte[:, None]).astype(np.float64)
        crps_vec = np.sum(((cdf - heav) ** 2) * dy[None, :], axis=1)
        out["mae"] = round(float(np.mean(np.abs(yte - cond_mean))), 5)
        out["interval_80_coverage"] = round(float(np.mean((yte >= q10) & (yte <= q90))), 5)
        out["mean_crps"] = round(float(np.mean(crps_vec)), 5)
    return out


def compute_2d_ghost_defender_spatial_epv_delta(
    observed_def_xy: Sequence[float] | np.ndarray,
    ghost_samples_xy: np.ndarray | Sequence[Sequence[float]],
    location_epv_vals: Sequence[float] | np.ndarray,
    observed_epv: float | None = None,
    bw_yds: float = 1.5,
) -> dict[str, float]:
    """Yurko et al. (2406.17220v2) 2D ghost defender KDE & counterfactual delta-EPV."""
    obs = np.asarray(observed_def_xy, dtype=np.float64).reshape(1, 2)
    ghosts = np.asarray(ghost_samples_xy, dtype=np.float64).reshape(-1, 2)
    epvs = np.asarray(location_epv_vals, dtype=np.float64).ravel()
    if ghosts.shape[0] == 0 or epvs.size != ghosts.shape[0]:
        raise ValueError("ghost_samples_xy and location_epv_vals must have equal non-zero length")
    h2 = max(0.05, float(bw_yds) ** 2)
    d2_obs = np.sum((ghosts - obs) ** 2, axis=1)
    w_near_obs = np.exp(-0.5 * d2_obs / h2)
    w_near_obs /= max(1e-12, float(np.sum(w_near_obs)))
    obs_loc_epv = float(np.dot(w_near_obs, epvs)) if observed_epv is None else float(observed_epv)
    ghost_baseline_epv = float(np.mean(epvs))
    return {
        "observed_epv": round(obs_loc_epv, 6),
        "ghost_baseline_epv": round(ghost_baseline_epv, 6),
        "delta_epv_vs_ghost": round(obs_loc_epv - ghost_baseline_epv, 6),
    }


def compute_supermimic_differentiable_survival_shac(
    step_rewards: Sequence[float] | np.ndarray,
    step_term_probs: Sequence[float] | np.ndarray,
    terminal_critic_val: float,
    gamma: float = 0.97,
) -> dict[str, Any]:
    """SuperMimic (Liao et al.) differentiable SHAC rollout return with analytic termination gradients."""
    r = np.asarray(step_rewards, dtype=np.float64).ravel()
    d = np.clip(np.asarray(step_term_probs, dtype=np.float64).ravel(), 0.0, 0.9999)
    if r.size == 0 or r.size != d.size:
        raise ValueError("step_rewards and step_term_probs must have equal non-empty length")

    H = r.size
    gam = float(np.clip(gamma, 0.0, 1.0))
    c = np.ones(H + 1, dtype=np.float64)
    for t in range(H):
        c[t + 1] = c[t] * (1.0 - d[t])

    step_terms = np.array([(gam ** t) * c[t + 1] * r[t] for t in range(H)], dtype=np.float64)
    # Alternative SHAC indexing: step_t earns reward r[t] weighted by survival c[t+1] upon surviving step t
    tail_val = (gam ** H) * c[H] * float(terminal_critic_val)
    j_val = float(np.sum(step_terms) + tail_val)

    # Exact partial derivative dJ / d(d_k) = -sum_{t >= k} step_terms[t] / (1 - d_k) - tail_val / (1 - d_k)
    suffix_sums = np.cumsum(step_terms[::-1])[::-1] + tail_val
    grad_d = -suffix_sums / np.maximum(1e-9, 1.0 - d)
    grad_r = np.array([(gam ** t) * c[t + 1] for t in range(H)], dtype=np.float64)

    return {
        "expected_return_j": float(j_val),
        "terminal_survival_prob": float(c[H]),
        "survival_weights": c.tolist(),
        "grad_term_probs": grad_d.tolist(),
        "grad_rewards": grad_r.tolist(),
    }


def fit_evaluate_szekely_combine_matriculation_hurdle(
    X_tr: np.ndarray | Sequence[Sequence[float]],
    snaps_tr: Sequence[float] | np.ndarray,
    X_te: np.ndarray | Sequence[Sequence[float]],
    snaps_te: Sequence[float] | np.ndarray,
) -> dict[str, Any]:
    """Szekely et al. (2303.05774v1) two-stage Combine NFL matriculation hurdle vs snap volume."""
    Xtr = np.asarray(X_tr, dtype=np.float64)
    Xte = np.asarray(X_te, dtype=np.float64)
    s_tr = np.asarray(snaps_tr, dtype=np.float64).ravel()
    s_te = np.asarray(snaps_te, dtype=np.float64).ravel()
    y_mat_tr = (s_tr >= 1.0).astype(np.float64)
    y_mat_te = (s_te >= 1.0).astype(np.float64)

    sc = StandardScaler().fit(Xtr)
    Ztr = np.clip(sc.transform(Xtr), -6.0, 6.0)
    Zte = np.clip(sc.transform(Xte), -6.0, 6.0)

    lr = LogisticRegression(C=0.5, max_iter=400, random_state=42).fit(Ztr, y_mat_tr)
    hgb = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=80, random_state=42).fit(Ztr, y_mat_tr)
    p_mat_te = np.clip(0.5 * lr.predict_proba(Zte)[:, 1] + 0.5 * hgb.predict_proba(Zte)[:, 1], 1e-5, 1.0 - 1e-5)

    # Stage 2 strictly on matriculated prospects (snaps >= 1)
    m_tr = s_tr >= 1.0
    m_te = s_te >= 1.0
    reg_r = Ridge(alpha=25.0, random_state=42).fit(Ztr[m_tr], s_tr[m_tr])
    reg_g = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=80, random_state=42).fit(Ztr[m_tr], s_tr[m_tr])
    pred_snaps = np.maximum(0.0, 0.5 * reg_r.predict(Zte[m_te]) + 0.5 * reg_g.predict(Zte[m_te]))
    y_snaps_te = s_te[m_te]
    snaps_rmse = float(math.sqrt(float(np.mean((y_snaps_te - pred_snaps) ** 2)))) if y_snaps_te.size > 0 else 0.0
    snaps_r2 = float(r2_score(y_snaps_te, pred_snaps)) if y_snaps_te.size >= 2 else 0.0

    return {
        "n_train": int(len(s_tr)),
        "n_test": int(len(s_te)),
        "test_matriculation_rate": round(float(np.mean(y_mat_te)), 5),
        "stage1_matriculation_accuracy": round(float(np.mean((p_mat_te >= 0.5) == (y_mat_te >= 0.5))), 5),
        "stage1_matriculation_brier": round(float(brier_score_loss(y_mat_te, p_mat_te)), 5),
        "stage1_matriculation_roc_auc": round(float(roc_auc_score(y_mat_te, p_mat_te)), 5)
        if np.unique(y_mat_te).size > 1 else 0.5,
        "n_test_matriculated": int(np.sum(m_te)),
        "stage2_matriculated_snaps_rmse": round(snaps_rmse, 2),
        "stage2_matriculated_snaps_r2": round(snaps_r2, 5),
    }


def compute_izof_yerkes_dodson_arousal_modifier(
    arousal_level: float,
    optimal_zone_center: float = 0.55,
    zone_half_width: float = 0.18,
    max_epa_swing: float = 0.065,
) -> dict[str, float]:
    """Master Data Compendium Part III Ch. 5: Hanin's IZOF & inverted-U Yerkes-Dodson EPA modifier."""
    a = float(np.clip(arousal_level, 0.0, 1.0))
    c = float(optimal_zone_center)
    hw = max(0.01, float(zone_half_width))
    excess = max(0.0, abs(a - c) - 0.5 * hw)
    efficiency = math.exp(-0.5 * (excess / hw) ** 2)
    epa_delta = float(max_epa_swing) * (2.0 * efficiency - 1.0)
    regime = "IN_IZOF_FLOW" if excess == 0.0 else ("UNDER_AROUSED" if a < c else "OVER_AROUSED")
    return {
        "arousal_level": round(a, 4),
        "izof_efficiency": round(efficiency, 5),
        "epa_play_modifier": round(epa_delta, 5),
        "regime": regime,
    }


__all__ = [
    "fit_predict_rfcde_ghost_defender_epv",
    "compute_2d_ghost_defender_spatial_epv_delta",
    "compute_supermimic_differentiable_survival_shac",
    "fit_evaluate_szekely_combine_matriculation_hurdle",
    "compute_izof_yerkes_dodson_arousal_modifier",
]
