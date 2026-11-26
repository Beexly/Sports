"""Sovereign V66 Clean-Room Post-Hoc Calibration, FWL Differential Block-Ridge,
Smooth Kernel ECE, Multilevel Gamma Snap-Timing, Dynamic State-Space Count & WACI Kernels.

Pure 7-bit ASCII clean-room mathematical synthesis from verified peer-reviewed and
preprint literature (PRISMA 2020 systematic review, 2026-11-26):
  - BK-579: Exact PAVA Inductive & K-Fold Cross-Venn-Abers (CVAP) Multiprobability Calibrator
            (Vovk & Petej 2014; Vovk, Petej & Fedorova 2015; Manokhin & Gronhaug 2026 arXiv:2601.19944).
  - BK-580: Identity-Anchored 3-Parameter Monotone Beta Calibration + Geweke-Amisano Log Pool
            (Kull, Silva Filho & Flach 2017 AISTATS / EJS doi:10.1214/17-EJS1338SI; Geweke & Amisano 2011).
  - BK-581: Two-Stage Frisch-Waugh-Lovell (FWL) Differential Block-Ridge + Bai-Lee-Liang Deflation
            (Frisch & Waugh 1933; Lovell 1963; Benter 1994; Bai, Lee & Liang ICML 2021).
  - BK-582: Regime-Gated Non-Linear Antisymmetric NFL Physics Interactions
            (Outdoor Wind x Kicker/Deep Pass, Deadzone PGWE Luck Reversion, OL Depletion x Pass-Rush,
             Short-Week Rest Compression x Contact Fatigue).
  - BK-583: Reflected Gaussian-Kernel Smooth ECE (smECE) & Laplace Kernel Calibration Error
            (Blasiok, Gopalan, Hu & Nakkiran STOC 2023 arXiv:2211.16886; Blasiok & Nakkiran ICLR 2024
             arXiv:2309.12236; Gopalan, Stavropoulos, Talwar & Tankala FORC 2026 arXiv:2603.16015).
  - BK-584: Bayesian Multilevel Gamma Motion Snap-Timing Variability & Havoc Suppression Kernel
            (Nguyen, Yurko & Matthews Nov 2025 JRSS-A 189(3):1988-2000 doi:10.1093/jrsssa/qnaf185;
             Nguyen & Yurko 2026 arXiv:2603.17866).
  - BK-585: Score-Driven Dynamic Bivariate Poisson & Cattelan-Varin-Firth EWMA Ability Kernel
            (Koopman & Lit 2015 JRSS-A doi:10.1111/rssa.12042; Cattelan, Varin & Firth 2013 JRSS-C
             doi:10.1111/j.1467-9876.2012.01046.x; Nolan et al. 2026 arXiv:2608.07168).
  - BK-586: Non-Exchangeable Exponentially Weighted Adaptive Conformal Inference (WACI / NEX-CP)
            (Gibbs & Candes 2021/2024; Barber, Candes, Ramdas & Tibshirani 2023; arXiv:2505.19587).

Zero sportsbook odds, spreads, totals, or implied probabilities enter any Stage 1-4 kernel.
"""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np

SOVEREIGN_V66_CLEAN_ROOM_POLICY: dict[str, Any] = {
    "version": "SOVEREIGN_V66_DEEP_RESEARCH_CALIBRATION",
    "kernel_range": "BK-579..BK-586",
    "active_kernels_added": 8,
    "active_kernels_total": 599,
    "surface_id": 26,
    "prisma_review_date": "2026-11-26",
    "strict_zero_bookmaker_pre_stage5": True,
    "clean_room_implementation": True,
}


def _clip_prob(p: float, eps: float = 1e-6) -> float:
    return float(min(1.0 - eps, max(eps, float(p))))


def _sigmoid(x: float) -> float:
    xc = max(-30.0, min(30.0, float(x)))
    if xc >= 0.0:
        z = math.exp(-xc)
        return 1.0 / (1.0 + z)
    z = math.exp(xc)
    return z / (1.0 + z)


def _logit(p: float) -> float:
    pc = _clip_prob(p, 1e-6)
    return math.log(pc / (1.0 - pc))


# ============================================================================
# BK-579: Exact PAVA Inductive & Cross-Venn-Abers (CVAP) Calibrator
# ============================================================================


def pava_isotonic_non_decreasing(
    scores: Sequence[float],
    labels: Sequence[float],
    weights: Sequence[float] | None = None,
) -> tuple[list[float], list[float], list[float]]:
    """Exact deterministic O(n) Pool-Adjacent-Violators Algorithm (PAVA).

    Groups exact score ties first so tie ordering never introduces permutation drift,
    then merges adjacent violating blocks until monotonically non-decreasing.
    Returns `(block_min_scores, block_max_scores, block_values)`.
    """
    n = len(scores)
    if n == 0 or len(labels) != n:
        raise ValueError("pava_isotonic_non_decreasing requires non-empty equal-length scores and labels.")
    w_list = [1.0] * n if weights is None else [max(1e-12, float(w)) for w in weights]
    if len(w_list) != n:
        raise ValueError("weights length must match scores length.")

    pairs = sorted(
        ((float(scores[i]), float(labels[i]), float(w_list[i])) for i in range(n)),
        key=lambda t: t[0],
    )

    # Collapse exact ties (within 1e-12) deterministically before pooling
    tied_min: list[float] = []
    tied_max: list[float] = []
    tied_wy: list[float] = []
    tied_w: list[float] = []
    for s_val, y_val, w_val in pairs:
        if tied_max and abs(s_val - tied_max[-1]) <= 1e-12:
            tied_max[-1] = s_val
            tied_wy[-1] += w_val * y_val
            tied_w[-1] += w_val
        else:
            tied_min.append(s_val)
            tied_max.append(s_val)
            tied_wy.append(w_val * y_val)
            tied_w.append(w_val)

    blk_min: list[float] = []
    blk_max: list[float] = []
    blk_wy: list[float] = []
    blk_w: list[float] = []
    for i in range(len(tied_min)):
        blk_min.append(tied_min[i])
        blk_max.append(tied_max[i])
        blk_wy.append(tied_wy[i])
        blk_w.append(tied_w[i])
        while len(blk_w) >= 2:
            mean_prev = blk_wy[-2] / blk_w[-2]
            mean_curr = blk_wy[-1] / blk_w[-1]
            if mean_prev <= mean_curr + 1e-15:
                break
            blk_max[-2] = blk_max[-1]
            blk_wy[-2] += blk_wy[-1]
            blk_w[-2] += blk_w[-1]
            blk_min.pop()
            blk_max.pop()
            blk_wy.pop()
            blk_w.pop()

    blk_val = [_clip_prob(blk_wy[j] / blk_w[j], 1e-6) for j in range(len(blk_w))]
    return blk_min, blk_max, blk_val


def _eval_pava_at_score(
    blk_min: Sequence[float],
    blk_max: Sequence[float],
    blk_val: Sequence[float],
    query_score: float,
) -> float:
    q = float(query_score)
    m = len(blk_val)
    for j in range(m):
        if blk_min[j] - 1e-12 <= q <= blk_max[j] + 1e-12:
            return float(blk_val[j])
    if q < blk_min[0]:
        return float(blk_val[0])
    if q > blk_max[-1]:
        return float(blk_val[-1])
    for j in range(m - 1):
        if blk_max[j] < q < blk_min[j + 1]:
            span = blk_min[j + 1] - blk_max[j]
            if span <= 1e-12:
                return 0.5 * float(blk_val[j] + blk_val[j + 1])
            frac = (q - blk_max[j]) / span
            return float((1.0 - frac) * blk_val[j] + frac * blk_val[j + 1])
    return float(blk_val[-1])


def bk579_inductive_and_cross_venn_abers_calibrate(
    cal_scores: Sequence[float],
    cal_labels: Sequence[int | float],
    query_scores: Sequence[float],
    fold_ids: Sequence[int] | None = None,
    pseudo_weight: float = 1.0,
) -> dict[str, Any]:
    """BK-579: Exact Inductive & K-Fold Cross-Venn-Abers (CVAP) multiprobability calibrator.

    For each query score `s*`, augments calibration scores with `(s*, 0)` and `(s*, 1)`
    (weighted by `pseudo_weight`) to obtain exact finite-sample multiprobability bounds
    `[p0, p1]` satisfying `p0 <= p1`, minimax log-loss consolidation
    `p_va = p1 / (1 - p0 + p1)` (Vovk & Petej 2014), and epistemic width `p1 - p0`.
    When `fold_ids` is supplied with >= 2 distinct folds, computes Cross-Venn-Abers
    geometric pooling `p0_cvap = GM(p0_k)`, `p1_cvap = 1 - GM(1 - p1_k)` (Vovk et al. 2015).
    """
    s_base = [float(s) for s in cal_scores]
    y_base = [1.0 if float(y) >= 0.5 else 0.0 for y in cal_labels]
    if len(s_base) < 4 or len(s_base) != len(y_base):
        raise ValueError("bk579 requires >= 4 equal-length calibration scores and labels.")
    pw = max(0.25, float(pseudo_weight))

    distinct_folds: list[int] = []
    if fold_ids is not None and len(fold_ids) == len(s_base):
        seen: set[int] = set()
        for f in fold_ids:
            fi = int(f)
            if fi not in seen:
                seen.add(fi)
                distinct_folds.append(fi)
        distinct_folds.sort()

    use_cvap = len(distinct_folds) >= 2 and all(
        sum(1 for f in fold_ids or [] if int(f) == fk) >= 3 for fk in distinct_folds
    )

    p0_out: list[float] = []
    p1_out: list[float] = []
    p_va_out: list[float] = []
    width_out: list[float] = []

    for q_raw in query_scores:
        q = float(q_raw)
        if not use_cvap:
            w_aug = [1.0] * len(s_base) + [pw]
            bmin0, bmax0, bval0 = pava_isotonic_non_decreasing(s_base + [q], y_base + [0.0], w_aug)
            bmin1, bmax1, bval1 = pava_isotonic_non_decreasing(s_base + [q], y_base + [1.0], w_aug)
            p0 = _clip_prob(_eval_pava_at_score(bmin0, bmax0, bval0, q), 1e-5)
            p1 = _clip_prob(_eval_pava_at_score(bmin1, bmax1, bval1, q), 1e-5)
        else:
            log_p0_sum = 0.0
            log_1mp1_sum = 0.0
            k_used = 0
            for fk in distinct_folds:
                idx_k = [i for i, f in enumerate(fold_ids or []) if int(f) == fk]
                sk = [s_base[i] for i in idx_k]
                yk = [y_base[i] for i in idx_k]
                wk = [1.0] * len(sk) + [pw]
                bmin0, bmax0, bval0 = pava_isotonic_non_decreasing(sk + [q], yk + [0.0], wk)
                bmin1, bmax1, bval1 = pava_isotonic_non_decreasing(sk + [q], yk + [1.0], wk)
                p0_k = _clip_prob(_eval_pava_at_score(bmin0, bmax0, bval0, q), 1e-5)
                p1_k = _clip_prob(_eval_pava_at_score(bmin1, bmax1, bval1, q), 1e-5)
                if p1_k < p0_k:
                    p1_k = p0_k
                log_p0_sum += math.log(p0_k)
                log_1mp1_sum += math.log(max(1e-6, 1.0 - p1_k))
                k_used += 1
            p0 = _clip_prob(math.exp(log_p0_sum / max(1, k_used)), 1e-5)
            p1 = _clip_prob(1.0 - math.exp(log_1mp1_sum / max(1, k_used)), 1e-5)

        if p1 < p0:
            p1 = p0
        denom = max(1e-9, 1.0 - p0 + p1)
        p_va = _clip_prob(p1 / denom, 1e-5)
        p0_out.append(round(p0, 8))
        p1_out.append(round(p1, 8))
        p_va_out.append(round(p_va, 8))
        width_out.append(round(max(0.0, p1 - p0), 8))

    mean_w = sum(width_out) / max(1, len(width_out))
    return {
        "kernel_id": "BK-579",
        "mode": "cross_venn_abers_geometric" if use_cvap else "inductive_venn_abers_exact",
        "n_calibration": len(s_base),
        "n_folds": len(distinct_folds) if use_cvap else 1,
        "p0_lower": p0_out,
        "p1_upper": p1_out,
        "p_calibrated": p_va_out,
        "epistemic_interval_width": width_out,
        "mean_epistemic_width": round(mean_w, 8),
        "monotone_non_decreasing": all(
            p_va_out[i] <= p_va_out[i + 1] + 1e-7
            for i in range(len(p_va_out) - 1)
            if query_scores[i] <= query_scores[i + 1]
        ),
    }


# ============================================================================
# BK-580: Identity-Anchored 3-Parameter Monotone Beta Calibration + Log Pool
# ============================================================================


def bk580_fit_predict_monotone_beta_calibration(
    cal_probs: Sequence[float],
    cal_labels: Sequence[int | float],
    query_probs: Sequence[float],
    l2_identity_anchor: float = 2.0,
    symmetric_antisym: bool = False,
    max_iter: int = 40,
) -> dict[str, Any]:
    """BK-580: Regularized 3-Parameter Monotone Beta Calibration (Kull et al. 2017).

    Fits `logit(p_hat) = c + a * ln(s) - b * ln(1 - s)` subject to `a >= 0, b >= 0`
    with Gaussian prior centered at the identity map `(a0=1, b0=1, c0=0)`:
      `R(a, b, c) = 0.5 * l2_identity_anchor * ((a - 1)^2 + (b - 1)^2 + c^2)`.
    When `symmetric_antisym=True`, enforces `a = b >= 0` and `c = 0` so team-swap
    complement symmetry `f(1 - s) = 1 - f(s)` holds identically (`< 1e-12`).
    """
    n = len(cal_probs)
    if n < 4 or len(cal_labels) != n:
        raise ValueError("bk580 requires >= 4 equal-length calibration probabilities and labels.")
    lam = max(1e-4, float(l2_identity_anchor))
    y = np.array([1.0 if float(v) >= 0.5 else 0.0 for v in cal_labels], dtype=np.float64)
    s = np.array([_clip_prob(float(v), 1e-5) for v in cal_probs], dtype=np.float64)

    if symmetric_antisym:
        # 1D identity-anchored symmetric Beta/Platt-on-log-odds: logit(p) = a * logit(s), a >= 0
        z = np.log(s / (1.0 - s))
        a_val = 1.0
        for _ in range(max_iter):
            eta = np.clip(a_val * z, -25.0, 25.0)
            p = 1.0 / (1.0 + np.exp(-eta))
            grad = float(np.dot(p - y, z) + lam * (a_val - 1.0))
            hess = float(np.dot(p * (1.0 - p), z * z) + lam)
            step = grad / max(1e-9, hess)
            a_next = max(0.05, min(4.0, a_val - step))
            if abs(a_next - a_val) < 1e-9:
                a_val = a_next
                break
            a_val = a_next
        a_fit, b_fit, c_fit = float(a_val), float(a_val), 0.0
    else:
        z1 = np.log(s)
        z2 = -np.log(1.0 - s)
        X = np.column_stack([np.ones(n, dtype=np.float64), z1, z2])
        theta = np.array([0.0, 1.0, 1.0], dtype=np.float64)
        anchor = np.array([0.0, 1.0, 1.0], dtype=np.float64)
        for _ in range(max_iter):
            eta = np.clip(X @ theta, -25.0, 25.0)
            p = 1.0 / (1.0 + np.exp(-eta))
            w = p * (1.0 - p)
            grad = X.T @ (p - y) + lam * (theta - anchor)
            H = (X.T * w) @ X + lam * np.eye(3, dtype=np.float64)
            delta = np.linalg.solve(H, grad)
            theta_next = theta - delta
            theta_next[0] = float(np.clip(theta_next[0], -3.0, 3.0))
            theta_next[1] = float(np.clip(theta_next[1], 0.05, 4.0))
            theta_next[2] = float(np.clip(theta_next[2], 0.05, 4.0))
            if float(np.max(np.abs(theta_next - theta))) < 1e-9:
                theta = theta_next
                break
            theta = theta_next
        c_fit, a_fit, b_fit = float(theta[0]), float(theta[1]), float(theta[2])

    preds: list[float] = []
    for q_raw in query_probs:
        qs = _clip_prob(float(q_raw), 1e-5)
        eta_q = c_fit + a_fit * math.log(qs) - b_fit * math.log(1.0 - qs)
        preds.append(round(_clip_prob(_sigmoid(eta_q), 1e-5), 8))

    return {
        "kernel_id": "BK-580",
        "a_log_p": round(a_fit, 8),
        "b_neg_log_1mp": round(b_fit, 8),
        "c_intercept": round(c_fit, 8),
        "l2_identity_anchor": round(lam, 6),
        "symmetric_antisym": bool(symmetric_antisym),
        "p_calibrated": preds,
    }


def pool_venn_abers_and_beta_log_linear(
    p_venn_abers: Sequence[float],
    p_beta: Sequence[float],
    weight_venn_abers: float = 0.45,
) -> list[float]:
    """Geweke-Amisano (2011) log-linear (geometric-odds) pool of Venn-Abers and Beta calibrators."""
    if len(p_venn_abers) != len(p_beta):
        raise ValueError("p_venn_abers and p_beta must have equal length.")
    w_va = max(0.0, min(1.0, float(weight_venn_abers)))
    w_bt = 1.0 - w_va
    out: list[float] = []
    for pva, pbt in zip(p_venn_abers, p_beta):
        lo = w_va * _logit(float(pva)) + w_bt * _logit(float(pbt))
        out.append(round(_clip_prob(_sigmoid(lo), 1e-5), 8))
    return out


# ============================================================================
# BK-581: Two-Stage Frisch-Waugh-Lovell (FWL) Differential Block-Ridge + BLL
# ============================================================================


def bk581_fit_predict_fwl_block_ridge_logistic(
    X_backbone_train: Sequence[Sequence[float]],
    X_aux_train: Sequence[Sequence[float]],
    y_train: Sequence[int | float],
    X_backbone_query: Sequence[Sequence[float]],
    X_aux_query: Sequence[Sequence[float]],
    l2_backbone: float = 14.0,
    l2_aux: float = 95.0,
    fwl_ridge: float = 1.0,
    nonneg_backbone: bool = True,
    nonneg_aux: bool = True,
    zero_intercept: bool = False,
    bll_tau: float = 0.50,
) -> dict[str, Any]:
    """BK-581: Two-Stage Frisch-Waugh-Lovell (FWL) Differential Block-Ridge Classifier.

    Solves V65's single-penalty over-shrinkage by:
      1. Fitting the high-SNR team-strength/EPA backbone `Z_A` at `l2_backbone`.
      2. Projecting auxiliary coaching/interaction features `Z_B` onto the orthogonal
         complement `Z_B_perp = Z_B - Z_A * P_AB` via ridge-stabilized FWL so collinear
         noise cannot cannibalize backbone weights (Benter 1994; Frisch & Waugh 1933).
      3. Fitting `Z_B_perp` on top of the frozen Stage-A log-odds offset at stronger
         penalty `l2_aux`.
      4. Applying Bai, Lee & Liang (ICML 2021) finite-sample logit deflation
         `kappa = 1 / sqrt(1 + bll_tau * df_eff / n)` using effective degrees of freedom.
    """
    XA_tr = np.asarray(X_backbone_train, dtype=np.float64)
    XB_tr = np.asarray(X_aux_train, dtype=np.float64)
    XA_q = np.asarray(X_backbone_query, dtype=np.float64)
    XB_q = np.asarray(X_aux_query, dtype=np.float64)
    y = np.array([1.0 if float(v) >= 0.5 else 0.0 for v in y_train], dtype=np.float64)

    n, pA = XA_tr.shape
    _, pB = XB_tr.shape
    if len(y) != n or XB_tr.shape[0] != n:
        raise ValueError("Training matrices and labels must share row count n.")
    if XA_q.shape[1] != pA or XB_q.shape[1] != pB or XA_q.shape[0] != XB_q.shape[0]:
        raise ValueError("Query matrices must match training column dimensions and query row count.")

    # Standardize strictly on training statistics (zero lookahead; zero-mean when zero_intercept=True)
    if zero_intercept:
        mu_A = np.zeros(pA, dtype=np.float64)
        mu_B = np.zeros(pB, dtype=np.float64)
        sd_A = np.sqrt(np.mean(XA_tr * XA_tr, axis=0))
        sd_B = np.sqrt(np.mean(XB_tr * XB_tr, axis=0))
    else:
        mu_A = np.mean(XA_tr, axis=0)
        mu_B = np.mean(XB_tr, axis=0)
        sd_A = np.std(XA_tr, axis=0)
        sd_B = np.std(XB_tr, axis=0)
    sd_A = np.where(sd_A < 1e-8, 1.0, sd_A)
    sd_B = np.where(sd_B < 1e-8, 1.0, sd_B)

    ZA_tr = np.clip((XA_tr - mu_A) / sd_A, -3.5, 3.5)
    ZB_tr = np.clip((XB_tr - mu_B) / sd_B, -3.5, 3.5)
    ZA_q = np.clip((XA_q - mu_A) / sd_A, -3.5, 3.5)
    ZB_q = np.clip((XB_q - mu_B) / sd_B, -3.5, 3.5)

    # Stage A: Backbone logistic ridge
    lam_A = max(0.1, float(l2_backbone))
    wA = np.zeros(pA, dtype=np.float64)
    b0 = 0.0 if zero_intercept else _logit(float(np.clip(np.mean(y), 0.1, 0.9)))
    lr_A = min(0.25, 2.0 / (lam_A / max(1, n) + 2.0))
    for _ in range(180):
        eta_A = np.clip(b0 + ZA_tr @ wA, -25.0, 25.0)
        p_A = 1.0 / (1.0 + np.exp(-eta_A))
        err_A = p_A - y
        grad_wA = (ZA_tr.T @ err_A + lam_A * wA) / n
        wA_next = wA - lr_A * grad_wA
        if nonneg_backbone:
            wA_next = np.maximum(0.0, wA_next)
        b0_next = 0.0 if zero_intercept else float(b0 - lr_A * float(np.mean(err_A)))
        if float(np.max(np.abs(wA_next - wA))) + abs(b0_next - b0) < 1e-9:
            wA, b0 = wA_next, b0_next
            break
        wA, b0 = wA_next, b0_next

    # Stage B: FWL orthogonalization ZB_perp = ZB - ZA * P_AB
    gam = max(1e-3, float(fwl_ridge))
    gram_A = ZA_tr.T @ ZA_tr + gam * np.eye(pA, dtype=np.float64)
    P_AB = np.linalg.solve(gram_A, ZA_tr.T @ ZB_tr)
    ZB_perp_tr = ZB_tr - ZA_tr @ P_AB
    ZB_perp_q = ZB_q - ZA_q @ P_AB

    offset_tr = b0 + ZA_tr @ wA
    lam_B = max(0.5, float(l2_aux))
    wB = np.zeros(pB, dtype=np.float64)
    lr_B = min(0.20, 2.0 / (lam_B / max(1, n) + 2.0))
    for _ in range(160):
        eta_AB = np.clip(offset_tr + ZB_perp_tr @ wB, -25.0, 25.0)
        p_AB = 1.0 / (1.0 + np.exp(-eta_AB))
        err_AB = p_AB - y
        grad_wB = (ZB_perp_tr.T @ err_AB + lam_B * wB) / n
        wB_next = wB - lr_B * grad_wB
        if nonneg_aux:
            wB_next = np.maximum(0.0, wB_next)
        if float(np.max(np.abs(wB_next - wB))) < 1e-9:
            wB = wB_next
            break
        wB = wB_next

    # Effective degrees of freedom & Bai-Lee-Liang (ICML 2021) finite-sample deflation
    eta_final_tr = np.clip(offset_tr + ZB_perp_tr @ wB, -25.0, 25.0)
    p_final_tr = 1.0 / (1.0 + np.exp(-eta_final_tr))
    v_diag = p_final_tr * (1.0 - p_final_tr)
    eig_A = np.linalg.eigvalsh((ZA_tr.T * v_diag) @ ZA_tr)
    eig_B = np.linalg.eigvalsh((ZB_perp_tr.T * v_diag) @ ZB_perp_tr)
    df_A = float(np.sum(np.maximum(0.0, eig_A) / (np.maximum(0.0, eig_A) + lam_A)))
    df_B = float(np.sum(np.maximum(0.0, eig_B) / (np.maximum(0.0, eig_B) + lam_B)))
    df_eff = df_A + df_B + (0.0 if zero_intercept else 1.0)
    kappa_bll = 1.0 / math.sqrt(1.0 + max(0.0, float(bll_tau)) * df_eff / max(1.0, float(n)))

    raw_logits_tr = b0 + ZA_tr @ wA + ZB_perp_tr @ wB
    deflated_logits_tr = kappa_bll * raw_logits_tr
    probs_tr = [_clip_prob(_sigmoid(float(v)), 1e-5) for v in deflated_logits_tr]

    raw_logits_q = b0 + ZA_q @ wA + ZB_perp_q @ wB
    deflated_logits_q = kappa_bll * raw_logits_q
    probs_q = [round(_clip_prob(_sigmoid(float(v)), 1e-5), 8) for v in deflated_logits_q]

    max_corr_before = 0.0
    max_corr_after = 0.0
    if pA > 0 and pB > 0 and n >= 4:
        c_before = np.abs(ZA_tr.T @ ZB_tr) / max(1.0, float(n))
        c_after = np.abs(ZA_tr.T @ ZB_perp_tr) / max(1.0, float(n))
        max_corr_before = float(np.max(c_before))
        max_corr_after = float(np.max(c_after))

    return {
        "kernel_id": "BK-581",
        "intercept": round(float(b0), 8),
        "weights_backbone": [round(float(v), 8) for v in wA],
        "weights_aux_orthogonal": [round(float(v), 8) for v in wB],
        "effective_df_backbone": round(df_A, 6),
        "effective_df_aux": round(df_B, 6),
        "effective_df_total": round(df_eff, 6),
        "bll_deflation_kappa": round(kappa_bll, 8),
        "max_cross_block_cov_before_fwl": round(max_corr_before, 8),
        "max_cross_block_cov_after_fwl": round(max_corr_after, 8),
        "train_deflated_logits": [round(float(v), 8) for v in deflated_logits_tr],
        "train_probs": [round(float(v), 8) for v in probs_tr],
        "query_deflated_logits": [round(float(v), 8) for v in deflated_logits_q],
        "query_probs": probs_q,
    }


# ============================================================================
# BK-582: Regime-Gated Non-Linear Antisymmetric NFL Physics Interactions
# ============================================================================


def bk582_compute_regime_gated_nfl_interactions(
    s15r_kicker_home_delta: float,
    pgwe_luck_rebound_home_delta: float,
    s15q_pressure_home_delta: float,
    s15u_fourth_down_home_delta: float,
    wind_mph: float = 0.0,
    is_indoor: bool = True,
    home_ol_starters_out: int = 0,
    away_ol_starters_out: int = 0,
    home_rest_days: float = 7.0,
    away_rest_days: float = 7.0,
    luck_deadzone: float = 0.06,
) -> dict[str, float]:
    """BK-582: Regime-gated non-linear antisymmetric (`HOME - AWAY`) physics interactions.

    Every feature flips sign identically (`f(A, H) == -f(H, A)`) under team swap:
      1. `ix_outdoor_wind_kicker`: activates strictly outdoors above 10 mph wind.
      2. `ix_deadzone_pgwe_luck`: soft-thresholded turnover/play-grade luck rebound.
      3. `ix_trench_depletion_pressure`: OL starter depletion gap + pass-rush synergy.
      4. `ix_rest_compression_fourth_down`: short-week rest asymmetry + coaching poise.
    """
    wind_eff = 0.0 if bool(is_indoor) else max(0.0, float(wind_mph) - 10.0)
    wind_gate = math.tanh(wind_eff / 8.0)
    ix_wind_kick = wind_gate * float(s15r_kicker_home_delta)

    luck = float(pgwe_luck_rebound_home_delta)
    dz = max(0.0, float(luck_deadzone))
    ix_luck = math.copysign(max(0.0, abs(luck) - dz), luck) if abs(luck) > dz else 0.0

    # Positive when away has MORE OL starters out than home (home trench advantage)
    ol_adv_home = float(int(away_ol_starters_out) - int(home_ol_starters_out))
    total_ol_stress = 1.0 + 0.35 * float(max(0, int(away_ol_starters_out)) + max(0, int(home_ol_starters_out)))
    ix_trench = 0.015 * ol_adv_home + total_ol_stress * float(s15q_pressure_home_delta)

    # Short-week fatigue hazard: smooth excess fatigue when rest < 6.5 days
    home_short_fatigue = math.log1p(math.exp(6.0 - float(home_rest_days)))
    away_short_fatigue = math.log1p(math.exp(6.0 - float(away_rest_days)))
    rest_fatigue_adv_home = away_short_fatigue - home_short_fatigue
    ix_rest = 0.025 * rest_fatigue_adv_home + (
        1.0 + 0.15 * (home_short_fatigue + away_short_fatigue)
    ) * float(s15u_fourth_down_home_delta)

    composite = 0.30 * ix_wind_kick + 0.35 * ix_luck + 0.20 * ix_trench + 0.15 * ix_rest
    return {
        "ix_outdoor_wind_kicker": round(ix_wind_kick, 8),
        "ix_deadzone_pgwe_luck": round(ix_luck, 8),
        "ix_trench_depletion_pressure": round(ix_trench, 8),
        "ix_rest_compression_fourth_down": round(ix_rest, 8),
        "regime_interaction_composite": round(composite, 8),
    }


# ============================================================================
# BK-583: Reflected Gaussian-Kernel Smooth ECE (smECE) & Laplace kCE
# ============================================================================


def bk583_smooth_kernel_ece_and_distance_to_calibration(
    probs: Sequence[float],
    labels: Sequence[int | float],
    bandwidth: float | None = None,
    n_grid: int = 101,
) -> dict[str, Any]:
    """BK-583: Reflected RBF Smooth ECE (Blasiok & Nakkiran ICLR 2024; STOC 2023; FORC 2026).

    Eliminates binned-ECE discontinuities by smoothing signed calibration residuals
    `r_i = y_i - p_i` with boundary-reflected Gaussian density on `[0, 1]` and integrating
    via trapezoidal quadrature, alongside Laplace kernel calibration error (`laplace_kce`),
    which Blasiok et al. (STOC 2023) proved is polynomially equivalent to true lower
    Earth-Mover Distance to Calibration (`d_EMC`).
    """
    n = len(probs)
    if n == 0 or len(labels) != n:
        raise ValueError("bk583 requires non-empty equal-length probs and labels.")
    p = np.array([_clip_prob(float(v), 1e-6) for v in probs], dtype=np.float64)
    y = np.array([1.0 if float(v) >= 0.5 else 0.0 for v in labels], dtype=np.float64)
    r = y - p

    bw = float(bandwidth) if bandwidth is not None else max(0.05, min(0.18, 0.5 * (float(n) ** (-1.0 / 3.0))))
    bw = max(0.02, bw)
    g = max(21, int(n_grid))
    grid = np.linspace(0.0, 1.0, g)

    inv_norm = 1.0 / (math.sqrt(2.0 * math.pi) * bw)
    diff0 = (grid[:, None] - p[None, :]) / bw
    diff_left = (grid[:, None] + p[None, :]) / bw
    diff_right = (2.0 - grid[:, None] - p[None, :]) / bw
    K_refl = inv_norm * (
        np.exp(-0.5 * diff0 * diff0)
        + np.exp(-0.5 * diff_left * diff_left)
        + np.exp(-0.5 * diff_right * diff_right)
    )

    smoothed_flux = (K_refl @ r) / float(n)
    density_hat = np.maximum(1e-9, np.mean(K_refl, axis=1))
    smoothed_gap = smoothed_flux / density_hat

    # Trapezoidal integral of |smoothed_flux(t)| over t in [0, 1] equals SmoothECE
    abs_flux = np.abs(smoothed_flux)
    dt = 1.0 / float(g - 1)
    sm_ece = float(dt * (0.5 * abs_flux[0] + np.sum(abs_flux[1:-1]) + 0.5 * abs_flux[-1]))

    # Unbiased-diagonal U-statistic / V-statistic Laplace kernel calibration error (STOC 2023)
    abs_pair = np.abs(p[:, None] - p[None, :])
    K_lap = np.exp(-abs_pair / bw)
    laplace_kce_sq = float((r @ K_lap @ r) / float(n * n))
    laplace_kce = math.sqrt(max(0.0, laplace_kce_sq))

    # 11-knot summary reliability curve for clean inspection
    knot_idx = np.linspace(0, g - 1, 11, dtype=int)
    knots = [
        {
            "p_grid": round(float(grid[idx]), 4),
            "smoothed_empirical_rate": round(float(np.clip(grid[idx] + smoothed_gap[idx], 0.0, 1.0)), 6),
            "density_weighted_abs_flux": round(float(abs_flux[idx]), 6),
        }
        for idx in knot_idx
    ]
    return {
        "kernel_id": "BK-583",
        "n_samples": n,
        "bandwidth_sigma": round(bw, 6),
        "smooth_ece": round(sm_ece, 8),
        "laplace_kernel_ce": round(laplace_kce, 8),
        "lower_emc_upper_bound_2x": round(2.0 * sm_ece, 8),
        "reliability_knots": knots,
    }


# ============================================================================
# BK-584: Multilevel Gamma Motion Snap-Timing Variability Kernel (JRSS-A 2025)
# ============================================================================


def bk584_multilevel_gamma_snap_timing_variability(
    motion_snap_frames: Sequence[float],
    motion_at_snap_rate: float = 0.28,
    is_road_silent_count: bool = False,
    crowd_decibels: float = 92.0,
    prior_log_shape_psi0: float = 1.65,
    prior_tau_q: float = 0.35,
) -> dict[str, Any]:
    """BK-584: Bayesian Multilevel Gamma QB Snap-Timing Variability (Nguyen, Yurko & Matthews 2025).

    Models motion-to-snap duration `delta_i ~ Gamma(mean=mu_i, shape=alpha_q)` where
    `Var(delta_i) = mu_i^2 / alpha_q` (`CV_q = 1 / sqrt(alpha_q)`). Per JRSS-A 189(3):1988
    (`doi:10.1093/jrsssa/qnaf185`), higher QB timing variability (`CV_q` above league
    average / smaller shape `alpha_q` on motion-at-snap plays) prevents pass rushers and
    linebackers from jumping the snap count, lowering defensive havoc (`sack + TFL + PD`),
    whereas road silent-count crowd noise compresses timing variability and elevates edge jump.
    """
    clean_frames = [max(2.0, float(v)) for v in motion_snap_frames if float(v) > 0.0]
    n_obs = len(clean_frames)
    league_alpha0 = math.exp(float(prior_log_shape_psi0))  # ~5.21 -> CV0 ~ 0.438

    if n_obs >= 3:
        arr = np.asarray(clean_frames, dtype=np.float64)
        mu_hat = float(np.mean(arr))
        var_hat = float(np.var(arr, ddof=1))
        raw_alpha = float(np.clip((mu_hat * mu_hat) / max(1e-4, var_hat), 0.6, 25.0))
        log_alpha_raw = math.log(raw_alpha)
        # Empirical-Bayes precision shrinkage toward psi0 with variance ~ 2 / n_obs
        obs_var = 2.0 / float(n_obs)
        tau_sq = max(1e-4, float(prior_tau_q) ** 2)
        shrink = tau_sq / (tau_sq + obs_var)
        post_log_alpha = float(prior_log_shape_psi0) + shrink * (log_alpha_raw - float(prior_log_shape_psi0))
    else:
        mu_hat = 17.0  # JRSS-A median 17 frames (1.7s at 10 Hz)
        post_log_alpha = float(prior_log_shape_psi0)

    # Road silent count compresses snap-timing entropy (visual guard leg-kick cadence)
    crowd_excess = max(0.0, float(crowd_decibels) - 88.0) / 20.0 if bool(is_road_silent_count) else 0.0
    effective_log_alpha = post_log_alpha + 0.35 * crowd_excess
    alpha_post = math.exp(effective_log_alpha)
    cv_variability = 1.0 / math.sqrt(max(1e-6, alpha_post))
    cv_league = 1.0 / math.sqrt(league_alpha0)

    mot_rate = max(0.0, min(0.85, float(motion_at_snap_rate)))
    # Positive variability surplus suppresses defensive havoc rate and boosts dropback EPA
    variability_surplus = cv_variability - cv_league
    havoc_rate_delta = float(np.clip(-0.045 * variability_surplus * (0.5 + mot_rate), -0.025, 0.025))
    off_epa_per_play_delta = float(np.clip(0.055 * variability_surplus * mot_rate - 0.008 * crowd_excess, -0.020, 0.020))

    return {
        "kernel_id": "BK-584",
        "n_motion_plays": n_obs,
        "mean_motion_frames_10hz": round(mu_hat, 4),
        "posterior_gamma_shape_alpha": round(alpha_post, 6),
        "snap_timing_cv_unpredictability": round(cv_variability, 6),
        "league_baseline_cv": round(cv_league, 6),
        "expected_def_havoc_rate_delta": round(havoc_rate_delta, 8),
        "expected_off_epa_delta": round(off_epa_per_play_delta, 8),
    }


# ============================================================================
# BK-585: Dynamic State-Space Bivariate Poisson & EWMA Paired Ability Kernel
# ============================================================================


def bk585_dynamic_bivariate_count_and_ewma_bt(
    prior_games: Sequence[Mapping[str, Any]],
    away_team: str,
    home_team: str,
    gas_step: float = 0.065,
    decay_phi: float = 0.94,
    shared_tempo_lambda0: float = 0.35,
    home_adv_log: float = 0.045,
) -> dict[str, Any]:
    """BK-585: Score-Driven GAS Bivariate Count & Cattelan-Varin-Firth Dynamic Ability.

    Updates team-specific log-attack `a_i` and log-defense `d_i` sequentially across
    strictly chronological completed games (`Koopman & Lit 2015`; `Cattelan et al. 2013`;
    `Nolan et al. 2026 arXiv:2608.07168`) using score-driven scaled Poisson innovations
    on scoring-drive equivalents (`points / 5.0`), then predicts neutral/home win probability.
    """
    attack: dict[str, float] = {}
    defense: dict[str, float] = {}
    bt_ability: dict[str, float] = {}

    kappa = max(0.005, min(0.25, float(gas_step)))
    phi = max(0.75, min(1.0, float(decay_phi)))
    lam0 = max(0.0, min(1.2, float(shared_tempo_lambda0)))
    hfa = float(home_adv_log)

    for g in prior_games:
        hm = str(g.get("home_team", ""))
        aw = str(g.get("away_team", ""))
        if not hm or not aw:
            continue
        # Decay active state toward 0 (mean-reverting AR(1) state-space prior)
        for tm in (hm, aw):
            attack[tm] = phi * attack.get(tm, 0.0)
            defense[tm] = phi * defense.get(tm, 0.0)
            bt_ability[tm] = phi * bt_ability.get(tm, 0.0)

        yh = max(0.0, float(g.get("home_score", 21.0))) / 5.0
        ya = max(0.0, float(g.get("away_score", 21.0))) / 5.0

        lam_h = math.exp(max(-1.5, min(2.5, math.log(4.3) + hfa + attack[hm] - defense[aw]))) + lam0
        lam_a = math.exp(max(-1.5, min(2.5, math.log(4.3) + attack[aw] - defense[hm]))) + lam0

        innov_h = (yh - lam_h) / math.sqrt(max(0.5, lam_h))
        innov_a = (ya - lam_a) / math.sqrt(max(0.5, lam_a))

        attack[hm] += kappa * innov_h
        defense[aw] -= kappa * innov_h
        attack[aw] += kappa * innov_a
        defense[hm] -= kappa * innov_a

        # Cattelan-Varin-Firth dynamic paired-comparison score step
        y_win = 1.0 if float(g.get("home_score", 0.0)) > float(g.get("away_score", 0.0)) else (
            0.5 if float(g.get("home_score", 0.0)) == float(g.get("away_score", 0.0)) else 0.0
        )
        p_bt = _sigmoid(2.0 * hfa + bt_ability[hm] - bt_ability[aw])
        bt_grad = 1.8 * kappa * (y_win - p_bt)
        bt_ability[hm] += bt_grad
        bt_ability[aw] -= bt_grad

    ah = attack.get(home_team, 0.0)
    dh = defense.get(home_team, 0.0)
    aa = attack.get(away_team, 0.0)
    da = defense.get(away_team, 0.0)

    mu_h = math.exp(max(-1.5, min(2.5, math.log(4.3) + hfa + ah - da))) + lam0
    mu_a = math.exp(max(-1.5, min(2.5, math.log(4.3) + aa - dh))) + lam0

    # Antisymmetric skill differential (`HOME - AWAY`, zero HFA so swap is exact `-delta`)
    skill_home_minus_away = (ah + dh) - (aa + da)
    bt_home_minus_away = bt_ability.get(home_team, 0.0) - bt_ability.get(away_team, 0.0)
    p_home_dynamic = _sigmoid(2.0 * hfa + 0.60 * skill_home_minus_away + 0.40 * bt_home_minus_away)

    return {
        "kernel_id": "BK-585",
        "home_expected_scoring_units": round(mu_h, 6),
        "away_expected_scoring_units": round(mu_a, 6),
        "dynamic_skill_home_minus_away": round(skill_home_minus_away, 8),
        "ewma_bt_home_minus_away": round(bt_home_minus_away, 8),
        "dynamic_home_win_prob": round(_clip_prob(p_home_dynamic, 1e-5), 8),
    }


# ============================================================================
# BK-586: Non-Exchangeable Exponentially Weighted Adaptive Conformal (WACI)
# ============================================================================


def bk586_weighted_adaptive_conformal_interval(
    past_residuals: Sequence[float],
    point_prediction: float,
    alpha_target: float = 0.10,
    alpha_t: float | None = None,
    last_error_exceeded: bool | None = None,
    gamma_step: float = 0.025,
    recency_rho: float = 0.96,
) -> dict[str, Any]:
    """BK-586: Non-Exchangeable Exponentially Weighted Adaptive Conformal Inference (WACI).

    Synthesizes Barber, Candes, Ramdas & Tibshirani (2023, NEX-CP) exponential recency
    weights `w_i = rho^(n - i)` with Gibbs & Candes (2021/2024) online alpha tracking
    `alpha_{t+1} = clip(alpha_t + gamma * (alpha_target - err_t), 0.01, 0.45)`.
    """
    res = [abs(float(v)) for v in past_residuals]
    if not res:
        raise ValueError("bk586 requires at least 1 historical nonconformity residual.")
    a_tgt = max(0.01, min(0.45, float(alpha_target)))
    a_curr = a_tgt if alpha_t is None else max(0.01, min(0.45, float(alpha_t)))
    gam = max(0.0, min(0.20, float(gamma_step)))
    rho = max(0.50, min(1.0, float(recency_rho)))

    if last_error_exceeded is not None:
        err_ind = 1.0 if bool(last_error_exceeded) else 0.0
        a_next = max(0.01, min(0.45, a_curr + gam * (a_tgt - err_ind)))
    else:
        a_next = a_curr

    n = len(res)
    # Weights w_i = rho^(n - 1 - i) for i = 0..n-1 plus test point weight w_{n+1} = 1.0
    raw_w = [rho ** (n - 1 - i) for i in range(n)]
    total_w = sum(raw_w) + 1.0
    norm_w = [w / total_w for w in raw_w]
    target_level = 1.0 - a_curr

    order = sorted(range(n), key=lambda idx: res[idx])
    cum_w = 0.0
    q_hat = res[order[-1]]
    for idx in order:
        cum_w += norm_w[idx]
        if cum_w >= target_level - 1e-12:
            q_hat = res[idx]
            break

    mu = float(point_prediction)
    return {
        "kernel_id": "BK-586",
        "alpha_target": round(a_tgt, 6),
        "alpha_used": round(a_curr, 6),
        "alpha_next": round(a_next, 6),
        "weighted_quantile_radius": round(q_hat, 8),
        "lower_bound": round(mu - q_hat, 8),
        "upper_bound": round(mu + q_hat, 8),
        "effective_sample_size": round((sum(raw_w) ** 2) / max(1e-12, sum(w * w for w in raw_w)), 4),
    }


def run_v66_venn_abers_beta_fwl_smoothece_showcase(seed: int = 20261126) -> dict[str, Any]:
    """Deterministic self-verifying showcase across all 8 Sovereign V66 kernels (`BK-579..BK-586`)."""
    rng = np.random.default_rng(int(seed))
    n = 64
    x_bb = rng.normal(0.0, 1.0, size=(n, 3))
    # Collinear noisy coaching block: correlated with x_bb[:, 0] plus mild true residual signal
    x_aux = 0.75 * x_bb[:, :1] + rng.normal(0.0, 1.0, size=(n, 4))
    true_logit = 0.85 * x_bb[:, 0] + 0.45 * x_bb[:, 1] + 0.20 * x_bb[:, 2] + 0.18 * (x_aux[:, 0] - 0.75 * x_bb[:, 0])
    p_true = 1.0 / (1.0 + np.exp(-true_logit))
    y = (rng.uniform(0.0, 1.0, size=n) < p_true).astype(int).tolist()

    fwl_res = bk581_fit_predict_fwl_block_ridge_logistic(
        X_backbone_train=x_bb.tolist(),
        X_aux_train=x_aux.tolist(),
        y_train=y,
        X_backbone_query=x_bb[:6].tolist(),
        X_aux_query=x_aux[:6].tolist(),
    )
    folds = [i % 4 for i in range(n)]
    va_res = bk579_inductive_and_cross_venn_abers_calibrate(
        cal_scores=fwl_res["train_probs"],
        cal_labels=y,
        query_scores=fwl_res["query_probs"],
        fold_ids=folds,
    )
    beta_res = bk580_fit_predict_monotone_beta_calibration(
        cal_probs=fwl_res["train_probs"],
        cal_labels=y,
        query_probs=fwl_res["query_probs"],
    )
    pooled = pool_venn_abers_and_beta_log_linear(va_res["p_calibrated"], beta_res["p_calibrated"], 0.45)
    ix_ab = bk582_compute_regime_gated_nfl_interactions(
        0.04, 0.14, 0.03, 0.02, wind_mph=16.0, is_indoor=False, home_ol_starters_out=0, away_ol_starters_out=2, home_rest_days=10.0, away_rest_days=4.0
    )
    ix_ba = bk582_compute_regime_gated_nfl_interactions(
        -0.04, -0.14, -0.03, -0.02, wind_mph=16.0, is_indoor=False, home_ol_starters_out=2, away_ol_starters_out=0, home_rest_days=4.0, away_rest_days=10.0
    )
    sm_res = bk583_smooth_kernel_ece_and_distance_to_calibration(fwl_res["train_probs"], y)
    snap_res = bk584_multilevel_gamma_snap_timing_variability([9.0, 14.0, 26.0, 11.0, 34.0, 18.0, 8.0, 29.0], motion_at_snap_rate=0.34)
    dyn_res = bk585_dynamic_bivariate_count_and_ewma_bt(
        [
            {"home_team": "DET", "away_team": "GB", "home_score": 27, "away_score": 20},
            {"home_team": "CHI", "away_team": "MIN", "home_score": 24, "away_score": 17},
        ],
        away_team="CHI",
        home_team="DET",
    )
    waci_res = bk586_weighted_adaptive_conformal_interval(
        [2.1, 4.5, 6.2, 3.8, 9.4, 5.1, 7.3, 4.0, 8.2, 6.0],
        point_prediction=24.5,
        alpha_target=0.10,
        alpha_t=0.10,
        last_error_exceeded=True,
    )
    return {
        "policy": SOVEREIGN_V66_CLEAN_ROOM_POLICY,
        "bk579_cross_venn_abers": va_res,
        "bk580_monotone_beta": beta_res,
        "pooled_probabilities": pooled,
        "bk581_fwl_block_ridge": {
            "bll_deflation_kappa": fwl_res["bll_deflation_kappa"],
            "max_cross_block_cov_before_fwl": fwl_res["max_cross_block_cov_before_fwl"],
            "max_cross_block_cov_after_fwl": fwl_res["max_cross_block_cov_after_fwl"],
        },
        "bk582_swap_antisymmetry_residual": abs(
            ix_ab["regime_interaction_composite"] + ix_ba["regime_interaction_composite"]
        ),
        "bk583_smooth_ece": sm_res["smooth_ece"],
        "bk584_snap_timing": snap_res,
        "bk585_dynamic_bivariate_bt": dyn_res,
        "bk586_waci": waci_res,
    }
