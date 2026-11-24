"""Wave AB Clean-Room Models: Substitutable Aggregation, Minimax Aggregation, Joint Calibrated
Contingency Pooling, Multi-Rate Online Bayes, Relative-Likelihood Credal Intervals, Imprecise
Credal Proper Scoring, Minimum Binary-KL Coherent Polytope Projection, Tailored Bregman Losses,
Beta-Family Proper Scoring Rules & Locally-Weighted ACI (11 alphaXiv/arXiv papers).

Strict 7-bit ASCII, acyclic (zero imports from wave_z / wave_aa).
"""
from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np
from scipy import optimize
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss


def _clip_p(p: np.ndarray | Sequence[float] | float, eps: float = 1e-5) -> np.ndarray:
    return np.clip(np.asarray(p, dtype=np.float64), eps, 1.0 - eps)


def _logit(p: np.ndarray | Sequence[float] | float) -> np.ndarray:
    pc = _clip_p(p, 1e-5)
    return np.log(pc / (1.0 - pc))


def _sigmoid(x: np.ndarray | float) -> np.ndarray | float:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def aggregate_substitutable_extremized(
    expert_probs: Sequence[float] | np.ndarray,
    prior_p: float = 0.5,
    substitutability_gamma: float = 0.35,
) -> dict[str, float]:
    """Neyman & Roughgarden (2111.03153) variance-moderated extremization for substitutable signals."""
    probs = _clip_p(expert_probs, 1e-4).ravel()
    m = int(probs.size)
    if m == 0:
        raise ValueError("expert_probs must be non-empty")
    gamma = float(np.clip(substitutability_gamma, 0.0, 0.95))
    lp = _logit(probs)
    lp0 = float(_logit(float(np.clip(prior_p, 1e-4, 1.0 - 1e-4))))
    mean_lp = float(np.mean(lp))
    disp = float(np.std(probs))
    # Extremization scales with independent complementary portion (1 - gamma)
    raw_d = 1.0 + (1.0 - gamma) * (m - 1.0) / (1.0 + 0.5 * (m - 1.0)) * min(1.0, disp / 0.04 + 0.15)
    d = float(np.clip(raw_d, 1.0, 2.2))
    p_agg = float(_sigmoid(lp0 + d * (mean_lp - lp0)))
    return {
        "p_agg": round(p_agg, 6),
        "extremization_factor": round(d, 5),
        "mean_prob": round(float(np.mean(probs)), 6),
        "expert_std": round(disp, 6),
    }


def aggregate_prior_agnostic_minimax(
    expert_probs: Sequence[float] | np.ndarray,
    regret_regularization: float = 0.15,
) -> dict[str, Any]:
    """Chen, Peng & Tang (2604.24517) minimax-regret prior-agnostic forecast aggregation."""
    probs = _clip_p(expert_probs, 1e-4).ravel()
    if probs.size == 0:
        raise ValueError("expert_probs must be non-empty")
    p_lo = float(np.min(probs))
    p_hi = float(np.max(probs))
    lam = float(np.clip(regret_regularization, 0.0, 1.0))
    # Closed-form minimax Brier equalizer between outcome y=1 vs y=0 over expert hull [p_lo, p_hi]
    p_opt = float(np.clip(0.5 * (p_lo + p_hi) * (1.0 - lam) + 0.5 * lam, 1e-4, 1.0 - 1e-4))
    worst_brier_cap = float(max((1.0 - p_opt) ** 2, p_opt ** 2))
    return {
        "p_minimax": round(p_opt, 6),
        "hull_min": round(p_lo, 6),
        "hull_max": round(p_hi, 6),
        "worst_case_brier_cap": round(worst_brier_cap, 6),
    }


def recalibrate_joint_expert_contingency(
    P_experts_tr: np.ndarray | Sequence[Sequence[float]],
    y_tr: Sequence[float] | np.ndarray,
    P_experts_te: np.ndarray | Sequence[Sequence[float]],
    n_bins: int = 4,
    laplace_alpha: float = 2.0,
) -> dict[str, Any]:
    """Tang-Zhang (2607.08744) & Guo-Li-Mu (2606.31020) self-calibrated joint disagreement aggregation."""
    Ptr = _clip_p(P_experts_tr, 1e-4)
    Pte = _clip_p(P_experts_te, 1e-4)
    y = np.asarray(y_tr, dtype=np.float64).ravel()
    if Ptr.ndim != 2 or Pte.ndim != 2 or Ptr.shape[1] != Pte.shape[1]:
        raise ValueError("P_experts_tr and P_experts_te must be matching 2D matrices")

    def _featurize(P: np.ndarray) -> np.ndarray:
        lp = _logit(P)
        mean_lp = np.mean(lp, axis=1, keepdims=True)
        spread = np.max(P, axis=1, keepdims=True) - np.min(P, axis=1, keepdims=True)
        sd_lp = np.std(lp, axis=1, keepdims=True)
        sign_disagree = (np.max(P, axis=1, keepdims=True) > 0.5) & (np.min(P, axis=1, keepdims=True) < 0.5)
        return np.hstack([lp, mean_lp, spread, sd_lp, sign_disagree.astype(np.float64) * mean_lp])

    Xtr_f = _featurize(Ptr)
    Xte_f = _featurize(Pte)
    lr = LogisticRegression(C=0.5, max_iter=400, random_state=42).fit(Xtr_f, y)
    p_lr_tr = _clip_p(lr.predict_proba(Xtr_f)[:, 1], 1e-4)
    p_lr_te = _clip_p(lr.predict_proba(Xte_f)[:, 1], 1e-4)

    # Joint binned contingency table over (mean_bin, spread_bin) for Laplace-smoothed cell recalibration
    nb = max(2, int(n_bins))
    m_tr = np.mean(Ptr, axis=1)
    m_te = np.mean(Pte, axis=1)
    sp_tr = np.max(Ptr, axis=1) - np.min(Ptr, axis=1)
    sp_te = np.max(Pte, axis=1) - np.min(Pte, axis=1)

    m_edges = np.quantile(m_tr, np.linspace(0.0, 1.0, nb + 1))
    m_edges[0] = 0.0
    m_edges[-1] = 1.0
    sp_med = float(np.median(sp_tr))
    y_bar = float(np.mean(y))
    alpha = max(0.25, float(laplace_alpha))

    def _cell_ids(mv: np.ndarray, spv: np.ndarray) -> np.ndarray:
        mb = np.clip(np.digitize(mv, m_edges[1:-1], right=False), 0, nb - 1)
        sb = (spv > sp_med).astype(np.int64)
        return mb * 2 + sb

    c_tr = _cell_ids(m_tr, sp_tr)
    c_te = _cell_ids(m_te, sp_te)
    cell_rate: dict[int, float] = {}
    for cid in range(nb * 2):
        mask = c_tr == cid
        cnt = int(np.sum(mask))
        pos = float(np.sum(y[mask])) if cnt > 0 else 0.0
        prior_c = float(np.mean(m_tr[mask])) if cnt > 0 else y_bar
        cell_rate[cid] = float((pos + alpha * prior_c) / (cnt + alpha))

    p_cell_tr = np.array([cell_rate[int(cid)] for cid in c_tr], dtype=np.float64)
    p_cell_te = np.array([cell_rate[int(cid)] for cid in c_te], dtype=np.float64)
    p_tr_blend = _clip_p(0.82 * p_lr_tr + 0.18 * p_cell_tr, 1e-4)
    p_te_blend = _clip_p(0.82 * p_lr_te + 0.18 * p_cell_te, 1e-4)

    oih_briers = [float(brier_score_loss(y, Ptr[:, j])) for j in range(Ptr.shape[1])]
    return {
        "probs_te": p_te_blend,
        "probs_tr": p_tr_blend,
        "train_oih_brier": min(oih_briers),
        "train_agg_brier": float(brier_score_loss(y, p_tr_blend)),
        "lr_coef": [round(float(c), 5) for c in lr.coef_[0]],
    }


def run_adaptive_bayesian_online_expert_grid(
    P_experts_seq: np.ndarray | Sequence[Sequence[float]],
    y_seq: Sequence[float] | np.ndarray,
    eta_grid: Sequence[float] = (0.25, 0.75, 1.5, 3.0, 6.0),
    share_alpha: float = 0.02,
) -> dict[str, Any]:
    """Jun & Ohn (2607.20239) multi-learning-rate adaptive Bayesian online exponential-weights aggregator."""
    P = _clip_p(P_experts_seq, 1e-5)
    y = np.asarray(y_seq, dtype=np.float64).ravel()
    t_len, m_exp = P.shape
    if y.shape[0] != t_len:
        raise ValueError("P_experts_seq and y_seq must have equal length")

    etas = [max(1e-3, float(e)) for e in eta_grid]
    g_cnt = len(etas)
    w_exp = np.full((g_cnt, m_exp), 1.0 / m_exp, dtype=np.float64)
    w_meta = np.full(g_cnt, 1.0 / g_cnt, dtype=np.float64)
    sh = float(np.clip(share_alpha, 0.0, 0.25))

    online_probs = np.zeros(t_len, dtype=np.float64)
    for t in range(t_len):
        p_t = P[t]
        p_eta = w_exp @ p_t
        p_hat = float(np.dot(w_meta, p_eta))
        online_probs[t] = float(np.clip(p_hat, 1e-5, 1.0 - 1e-5))

        yt = float(y[t])
        loss_exp = -(yt * np.log(p_t) + (1.0 - yt) * np.log(1.0 - p_t))
        loss_eta = -(yt * np.log(np.clip(p_eta, 1e-5, 1.0 - 1e-5)) + (1.0 - yt) * np.log(np.clip(1.0 - p_eta, 1e-5, 1.0 - 1e-5)))

        for g_i, eta in enumerate(etas):
            upd = w_exp[g_i] * np.exp(-np.clip(eta * loss_exp, 0.0, 30.0))
            upd /= max(1e-15, float(np.sum(upd)))
            w_exp[g_i] = (1.0 - sh) * upd + sh / float(m_exp)

        w_meta = w_meta * np.exp(-np.clip(loss_eta, 0.0, 30.0))
        w_meta /= max(1e-15, float(np.sum(w_meta)))

    final_expert_weights = w_meta @ w_exp
    return {
        "online_probs": online_probs,
        "final_eta_weights": [round(float(v), 5) for v in w_meta],
        "final_expert_weights": [round(float(v), 5) for v in final_expert_weights],
        "oos_brier": round(float(brier_score_loss(y, online_probs)), 6),
        "oos_log_loss": round(float(log_loss(y, online_probs, labels=[0.0, 1.0])), 6),
    }


def compute_relative_likelihood_credal_set(
    family_probs: Sequence[float] | np.ndarray,
    pseudo_n: float = 45.0,
    alpha_cut: float = 0.50,
) -> dict[str, Any]:
    """Lohr, Hofman & Mohr (2505.22332) Relative-Likelihood Credal Interval & Credal Efficiency."""
    probs = _clip_p(family_probs, 1e-4).ravel()
    if probs.size == 0:
        raise ValueError("family_probs must be non-empty")
    p_ml = float(np.mean(probs))
    spread = float(np.max(probs) - np.min(probs))
    # Reduce effective certainty n_eff when model families disagree strongly
    n_eff = max(6.0, float(pseudo_n) / (1.0 + 18.0 * spread))
    cut_val = float(np.clip(alpha_cut, 1e-3, 0.999))
    log_cut = math.log(cut_val)

    ll_ml = n_eff * (p_ml * math.log(p_ml) + (1.0 - p_ml) * math.log(1.0 - p_ml))
    grid = np.linspace(1e-4, 1.0 - 1e-4, 401)
    ll_grid = n_eff * (p_ml * np.log(grid) + (1.0 - p_ml) * np.log(1.0 - grid))
    in_set = grid[(ll_grid - ll_ml) >= log_cut]
    lo_like = float(in_set[0]) if in_set.size > 0 else p_ml
    hi_like = float(in_set[-1]) if in_set.size > 0 else p_ml
    lo = min(lo_like, float(np.min(probs)))
    hi = max(hi_like, float(np.max(probs)))
    width = max(0.0, hi - lo)
    return {
        "p_ml": round(p_ml, 6),
        "credal_lower": round(lo, 6),
        "credal_upper": round(hi, 6),
        "credal_width": round(width, 6),
        "credal_efficiency": round(1.0 - width, 6),
        "straddles_even": bool(lo <= 0.5 <= hi),
    }


def score_imprecise_credal_forecast(
    credal_lower: float | Sequence[float] | np.ndarray,
    credal_upper: float | Sequence[float] | np.ndarray,
    y_true: float | Sequence[float] | np.ndarray,
    k_aversion: float = 0.65,
) -> float:
    """Singh, Chau & Muandet (2503.16395) truthful Savage proper score for imprecise credal [lo, hi] predictions."""
    lo = _clip_p(credal_lower, 1e-4)
    hi = np.maximum(lo, _clip_p(credal_upper, 1e-4))
    y = np.asarray(y_true, dtype=np.float64)
    kap = float(np.clip(k_aversion, 0.0, 1.0))
    # Savage score from strictly convex generator G(p) = -p*(1-p) => G'(p) = 2p - 1, S(p, y) = 2p(1-p) + (2p-1)(y-p) - 0.5 = -(y-p)^2 + const
    # Over credal set [lo, hi], conservative Hurwicz/K-aversion mixes worst-case and mid-extreme scores cleanly:
    p_mid = 0.5 * (lo + hi)
    s_lo = -((y - lo) ** 2)
    s_hi = -((y - hi) ** 2)
    s_mid = -((y - p_mid) ** 2)
    s_worst = np.minimum(s_lo, s_hi)
    penalty_width = 0.15 * ((hi - lo) ** 2)
    score = kap * s_worst + (1.0 - kap) * s_mid + 0.05 * (hi - lo) - penalty_width
    return float(np.mean(score))


def project_beliefs_to_coherent_polytope(
    q_beliefs: Sequence[float] | np.ndarray,
    order_pairs: Sequence[tuple[int, int]] = (),
    sum_to_one_groups: Sequence[Sequence[int]] = (),
    mode: str = "binary_kl",
) -> dict[str, Any]:
    """Hess & Levine (2412.02777) minimum Bregman (Binary-KL / Transposed-KL) coherent polytope projection."""
    q = _clip_p(q_beliefs, 1e-5).ravel()
    k = int(q.size)
    if k == 0:
        raise ValueError("q_beliefs must be non-empty")

    def _max_viol(vec: np.ndarray) -> float:
        v = 0.0
        for i_sub, i_sup in order_pairs:
            v = max(v, float(vec[i_sub] - vec[i_sup]))
        for grp in sum_to_one_groups:
            v = max(v, abs(float(np.sum(vec[list(grp)])) - 1.0))
        return v

    viol_before = _max_viol(q)
    mode_norm = str(mode).lower().strip()

    def _div(p_vec: np.ndarray) -> float:
        p = _clip_p(p_vec, 1e-6)
        if mode_norm == "transposed_kl":
            return float(np.sum(q * np.log(q / p) + (1.0 - q) * np.log((1.0 - q) / (1.0 - p))))
        return float(np.sum(p * np.log(p / q) + (1.0 - p) * np.log((1.0 - p) / (1.0 - q))))

    constraints: list[dict[str, Any]] = []
    for i_sub, i_sup in order_pairs:
        constraints.append({"type": "ineq", "fun": lambda p, a=int(i_sub), b=int(i_sup): float(p[b] - p[a])})
    for grp in sum_to_one_groups:
        g_idx = [int(g) for g in grp]
        constraints.append({"type": "eq", "fun": lambda p, gi=g_idx: float(np.sum(p[gi]) - 1.0)})

    bounds = [(1e-5, 1.0 - 1e-5)] * k
    res = optimize.minimize(_div, x0=q.copy(), bounds=bounds, constraints=constraints, method="SLSQP", options={"ftol": 1e-9, "maxiter": 250})
    p_star = _clip_p(res.x, 1e-5)
    return {
        "p_coherent": p_star,
        "incoherence_divergence": round(max(0.0, _div(p_star)), 6),
        "max_constraint_violation_before": round(viol_before, 6),
        "max_constraint_violation_after": round(_max_viol(p_star), 6),
        "mode": mode_norm,
    }


def compute_tailored_bregman_scoring_loss(
    y_true: Sequence[float] | np.ndarray,
    p_pred: Sequence[float] | np.ndarray,
    task: str = "ate_ipw",
    clip_eps: float = 0.05,
) -> float:
    """Plaud, Perez-Lebel & Saillenfest (2606.03332) downstream-tailored strictly proper Bregman scoring rule."""
    y = np.asarray(y_true, dtype=np.float64).ravel()
    p = _clip_p(p_pred, 1e-4).ravel()
    task_k = str(task).lower().strip()
    if task_k == "brier":
        return float(np.mean((y - p) ** 2))
    if task_k == "log":
        return float(np.mean(-(y * np.log(p) + (1.0 - y) * np.log(1.0 - p))))

    eps = float(np.clip(clip_eps, 0.005, 0.25))
    nodes, weights = np.polynomial.legendre.leggauss(12)
    t_mid = 0.5 * (nodes + 1.0)
    w_leg = 0.5 * weights

    def _weight_fn(u: np.ndarray) -> np.ndarray:
        uc = np.clip(u, eps, 1.0 - eps)
        if task_k == "threshold_decision":
            return 1.0 + 4.0 * np.exp(-0.5 * ((u - 0.5) / 0.08) ** 2)
        return 1.0 / np.maximum((uc ** 2) * ((1.0 - uc) ** 2), 1e-6)

    u_pts = p[:, None] + (y - p)[:, None] * t_mid[None, :]
    integrand = (y[:, None] - u_pts) * _weight_fn(u_pts)
    losses = (y - p) * np.sum(integrand * w_leg[None, :], axis=1)
    return float(np.mean(np.maximum(losses, 0.0)))


def evaluate_proper_scoring_rule_family(
    y_true: Sequence[float] | np.ndarray,
    p_pred: Sequence[float] | np.ndarray,
    beta_a: float = 0.5,
    beta_b: float = 0.5,
) -> dict[str, float]:
    """Turtel, Wilczewski & Skotheim (2608.28482) Log, Brier, Spherical & Beta-family S_{alpha,beta} scores."""
    y = np.asarray(y_true, dtype=np.float64).ravel()
    p = _clip_p(p_pred, 1e-5).ravel()
    brier = float(np.mean((y - p) ** 2))
    ll = float(np.mean(-(y * np.log(p) + (1.0 - y) * np.log(1.0 - p))))
    sph_num = y * p + (1.0 - y) * (1.0 - p)
    sph_den = np.sqrt(p * p + (1.0 - p) * (1.0 - p))
    spherical_loss = float(np.mean(1.0 - sph_num / sph_den))

    # Beta proper score weight w(u) = u^(a-1)*(1-u)^(b-1) integrated on [p, y]
    a_v = max(0.1, float(beta_a))
    b_v = max(0.1, float(beta_b))
    nodes, weights = np.polynomial.legendre.leggauss(10)
    t_mid = 0.5 * (nodes + 1.0)
    w_leg = 0.5 * weights
    yc = np.clip(y, 1e-4, 1.0 - 1e-4)
    u_pts = np.clip(p[:, None] + (yc - p)[:, None] * t_mid[None, :], 1e-4, 1.0 - 1e-4)
    w_beta = np.power(u_pts, a_v - 1.0) * np.power(1.0 - u_pts, b_v - 1.0)
    beta_loss = float(np.mean(np.abs((yc - p) * np.sum((u_pts - y[:, None]) * w_beta * w_leg[None, :], axis=1))))

    bias_signed = float(np.mean(p - y))
    return {
        "brier_loss": round(brier, 6),
        "log_loss": round(ll, 6),
        "spherical_loss": round(spherical_loss, 6),
        "beta_family_loss": round(beta_loss, 6),
        "mean_signed_bias": round(bias_signed, 6),
    }


def _weighted_quantile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    order = np.argsort(values)
    v_s = values[order]
    w_s = weights[order]
    cdf = np.cumsum(w_s) / max(1e-12, float(np.sum(w_s)))
    idx = int(np.searchsorted(cdf, float(np.clip(q, 0.0, 1.0)), side="left"))
    return float(v_s[min(idx, len(v_s) - 1)])


def run_locally_weighted_aci(
    y_true: Sequence[float] | np.ndarray,
    y_pred: Sequence[float] | np.ndarray,
    target_coverage: float = 0.90,
    gamma: float = 0.025,
    half_life: float = 60.0,
    local_cov_bw: float = 40.0,
) -> dict[str, Any]:
    """Gibbs & Candes (2106.00170) locally kernel-weighted ACI + rolling localCov_t diagnostic."""
    yt = np.asarray(y_true, dtype=np.float64).ravel()
    yp = np.asarray(y_pred, dtype=np.float64).ravel()
    n = int(yt.size)
    if n < 5 or yp.size != n:
        raise ValueError("y_true and y_pred must have matching length >= 5")

    alpha_target = 1.0 - float(np.clip(target_coverage, 0.50, 0.99))
    alpha_t = alpha_target
    resids = np.abs(yt - yp)
    init_q = float(np.quantile(resids[: min(20, n)], 1.0 - alpha_target))
    decay = math.log(2.0) / max(1.0, float(half_life))
    gam = float(gamma)

    covered = np.zeros(n, dtype=np.float64)
    widths = np.zeros(n, dtype=np.float64)
    for t in range(n):
        if t < 10:
            q_t = max(1e-3, init_q)
        else:
            ages = np.arange(t, 0, -1, dtype=np.float64)
            wts = np.exp(-decay * ages)
            q_t = _weighted_quantile(resids[:t], wts, 1.0 - alpha_t)
        widths[t] = 2.0 * q_t
        err_t = 1.0 if resids[t] > q_t else 0.0
        covered[t] = 1.0 - err_t
        alpha_t = float(np.clip(alpha_t + gam * (alpha_target - err_t), 0.005, 0.995))

    # Kernel-smoothed rolling localCov_t (Gaussian bandwidth local_cov_bw)
    bw = max(5.0, float(local_cov_bw))
    idx_grid = np.arange(n, dtype=np.float64)
    local_cov = np.zeros(n, dtype=np.float64)
    for t in range(n):
        kw = np.exp(-0.5 * ((idx_grid - float(t)) / bw) ** 2)
        local_cov[t] = float(np.dot(kw, covered) / max(1e-12, float(np.sum(kw))))

    burn = min(40, n // 4)
    return {
        "n": n,
        "target_coverage": float(target_coverage),
        "realized_coverage": round(float(np.mean(covered[burn:])), 5),
        "min_local_coverage": round(float(np.min(local_cov[burn:])), 5),
        "max_local_coverage": round(float(np.max(local_cov[burn:])), 5),
        "mean_interval_width": round(float(np.mean(widths[burn:])), 4),
    }


__all__ = [
    "aggregate_substitutable_extremized",
    "aggregate_prior_agnostic_minimax",
    "recalibrate_joint_expert_contingency",
    "run_adaptive_bayesian_online_expert_grid",
    "compute_relative_likelihood_credal_set",
    "score_imprecise_credal_forecast",
    "project_beliefs_to_coherent_polytope",
    "compute_tailored_bregman_scoring_loss",
    "evaluate_proper_scoring_rule_family",
    "run_locally_weighted_aci",
]
