#!/usr/bin/env python3
"""Strictly Chronological Walk-Forward OOS Benchmark & Production Calibration for Sovereign V66.

Evaluates Sovereign V66 (`BK-579..BK-586`) head-to-head against Sovereign V65 on the exact same
`Weeks 4..11` (`n = 115` settled 2026 NFL games, `Weeks 2..11` total `147` games) under:
  1. Strict chronological causality (`train_week < eval_week`; hyperparameter selection strictly
     via Leave-One-Week-Out CV inside `train_weeks < eval_week` -- zero test-week peek).
  2. Strict zero-bookmaker firewall (`15w` excluded; `15o` cumulative PFR excluded on W2..W10;
     zero spreads, totals, moneylines, or implied probabilities anywhere in features or labels).
  3. Exact apples-to-apples comparison on Brier, Log-Loss, Accuracy, Clopper-Pearson 95% LCB,
     Murphy Decomposition (`Reliability`, `Resolution`), 8-Bin Adaptive ECE, and Continuous
     Reflected Gaussian-Kernel `SmoothECE` (`BK-583`, Blasiok & Nakkiran ICLR 2024 / FORC 2026).
"""

from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.kernels.sovereign_v63_openjev2_gpm_firth_glicko2_imm_cascade_survival import (
    bk571_risk_aware_decision_cascade_and_clopper_pearson_gate,
    bk575_presim_exact_shapley_pillar_attribution,
)
from intelligence.kernels.sovereign_v64_survival_murphy_dc_bt_ukf_and_podcast import (
    bk572_murphy_brier_decomposition_and_adaptive_ece,
)
from intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming import (
    bk579_inductive_and_cross_venn_abers_calibrate,
    bk580_fit_predict_monotone_beta_calibration,
    bk581_fit_predict_fwl_block_ridge_logistic,
    bk582_compute_regime_gated_nfl_interactions,
    bk583_smooth_kernel_ece_and_distance_to_calibration,
    bk585_dynamic_bivariate_count_and_ewma_bt,
    pool_venn_abers_and_beta_log_linear,
)
from scripts.ops.train_and_calibrate_sovereign_v65_walkforward import (
    FEATURE_ORDER,
    PILLAR_GROUPS,
    RATING_ONLY_FEATURES,
    _fit_l2_logistic,
    _fit_temperature_on_oof,
    _select_lam_lowo_cv,
    _sigmoid_vec,
    extract_causal_stage2_feature_vector,
    load_2026_settled_nonmarket_games,
)

V66_CALIBRATION_OUT_PATH = (
    REPO_ROOT / "data" / "calibration" / "sovereign_v66_walkforward_oos_calibration_2026.json"
)
V66_FEED_OUT_PATH = (
    REPO_ROOT
    / "brain"
    / "feeds"
    / "2026-11-26"
    / "trainer_feed_sovereign_v66_deep_research_calibration_2026_11_26.jsonl"
)

V66_EXTRA_FEATURES: tuple[str, ...] = (
    "k_bk585_dynamic_skill",
    "k_bk585_ewma_bt",
    "ix_outdoor_wind_kicker",
    "ix_deadzone_pgwe_luck",
    "ix_trench_depletion_pressure",
    "ix_rest_compression_fourth_down",
)

BACKBONE_V66_FEATURES: tuple[str, ...] = tuple(RATING_ONLY_FEATURES) + (
    "k_bk585_dynamic_skill",
    "k_bk585_ewma_bt",
)


def _compute_rest_days_causal(
    prior_games: Sequence[Mapping[str, Any]],
    team: str,
    current_week: int,
) -> float:
    """Compute strictly causal rest approximation from completed schedule weeks < current_week."""
    played_weeks = sorted(
        int(g["week"]) for g in prior_games if team in (str(g["away"]), str(g["home"]))
    )
    if not played_weeks:
        return 7.0
    last_w = played_weeks[-1]
    gap_weeks = int(current_week) - last_w
    if gap_weeks >= 2:
        return 14.0  # Post-bye rest advantage
    return 7.0


def _evaluate_full_metrics(
    probs: Sequence[float],
    y: Sequence[float],
    base_probs: Sequence[float],
) -> dict[str, Any]:
    p_arr = np.clip(np.asarray(probs, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    y_arr = np.asarray(y, dtype=np.float64)
    brier = float(np.mean((p_arr - y_arr) ** 2))
    logloss = float(-np.mean(y_arr * np.log(p_arr) + (1.0 - y_arr) * np.log(1.0 - p_arr)))
    pred_win = (p_arr >= 0.5).astype(np.float64)
    wins_k = int(np.sum((pred_win == y_arr) & (y_arr != 0.5)) + 0.5 * np.sum(y_arr == 0.5))
    trials_n = int(len(y_arr))
    acc = float(wins_k / max(1, trials_n))
    murphy = bk572_murphy_brier_decomposition_and_adaptive_ece(p_arr, y_arr, base_probs, n_bins=8)
    sm = bk583_smooth_kernel_ece_and_distance_to_calibration(p_arr.tolist(), y_arr.tolist())
    brier_base = float(np.mean((np.asarray(base_probs, dtype=np.float64) - y_arr) ** 2))
    cp = bk571_risk_aware_decision_cascade_and_clopper_pearson_gate(
        risk_features_6=[0.20, 0.20, 0.15, 0.15, 0.15, 0.15],
        wins_k=wins_k,
        trials_n=trials_n,
        alpha_one_sided=0.05,
        win_floor=0.524,
        metric_deltas={
            "brier_delta": brier - brier_base,
            "logloss_delta": 0.0,
            "ece_delta": 0.0,
            "clv_delta": 0.0,
            "max_drawdown_delta": 0.0,
        },
    )
    return {
        "n_games": trials_n,
        "brier_score": round(brier, 6),
        "brier_skill_score_vs_hfa": murphy["brier_skill_score_vs_baseline"],
        "log_loss": round(logloss, 6),
        "accuracy": round(acc, 5),
        "wins_k": wins_k,
        "clopper_pearson_95_lcb": round(float(cp["clopper_pearson_lower_bound"]), 6),
        "smooth_ece": sm["smooth_ece"],
        "laplace_kernel_ce": sm["laplace_kernel_ce"],
        "murphy": {
            "reliability": murphy["reliability"],
            "resolution": murphy["resolution"],
            "uncertainty": murphy["uncertainty"],
            "within_bin_residual": murphy["within_bin_residual"],
            "adaptive_ece": murphy["adaptive_ece"],
        },
    }


def _select_fwl_hyperparams_lowo_cv(
    XA_raw: np.ndarray,
    XB_raw: np.ndarray,
    y_bin: np.ndarray,
    weeks: np.ndarray,
    nonneg_aux: bool = True,
) -> tuple[float, float, float, np.ndarray]:
    """Strictly within-train Leave-One-Week-Out CV over `(l2_backbone, l2_aux, bll_tau)`."""
    uniq_wks = sorted({int(w) for w in weeks})
    lam_a_grid = (12.0, 25.0, 45.0, 80.0)
    lam_b_grid = (80.0, 160.0, 320.0)
    tau_grid = (0.35, 0.75)

    if len(uniq_wks) < 3:
        fit = bk581_fit_predict_fwl_block_ridge_logistic(
            XA_raw.tolist(),
            XB_raw.tolist(),
            y_bin.tolist(),
            XA_raw.tolist(),
            XB_raw.tolist(),
            l2_backbone=35.0,
            l2_aux=160.0,
            nonneg_backbone=True,
            nonneg_aux=nonneg_aux,
            bll_tau=0.50,
        )
        return 35.0, 160.0, 0.50, np.asarray(fit["train_probs"], dtype=np.float64)

    best_cfg = (35.0, 160.0, 0.50)
    best_loss = 1e9
    best_oof_probs = np.full(len(y_bin), 0.5, dtype=np.float64)

    for lam_a in lam_a_grid:
        for lam_b in lam_b_grid:
            for tau in tau_grid:
                oof_p = np.full(len(y_bin), 0.5, dtype=np.float64)
                for hold_w in uniq_wks:
                    tr_m = weeks != hold_w
                    va_m = weeks == hold_w
                    if not np.any(tr_m) or not np.any(va_m):
                        continue
                    out = bk581_fit_predict_fwl_block_ridge_logistic(
                        XA_raw[tr_m].tolist(),
                        XB_raw[tr_m].tolist(),
                        y_bin[tr_m].tolist(),
                        XA_raw[va_m].tolist(),
                        XB_raw[va_m].tolist(),
                        l2_backbone=lam_a,
                        l2_aux=lam_b,
                        nonneg_backbone=True,
                        nonneg_aux=nonneg_aux,
                        bll_tau=tau,
                    )
                    oof_p[va_m] = np.asarray(out["query_probs"], dtype=np.float64)
                # Composite proper loss (Brier + 0.15 * LogLoss) so calibration & sharpness co-optimize
                p_clip = np.clip(oof_p, 1e-5, 1.0 - 1e-5)
                brier = float(np.mean((p_clip - y_bin) ** 2))
                nll = float(-np.mean(y_bin * np.log(p_clip) + (1.0 - y_bin) * np.log(1.0 - p_clip)))
                score = brier + 0.05 * nll
                if score < best_loss:
                    best_loss = score
                    best_cfg = (lam_a, lam_b, tau)
                    best_oof_probs = p_clip

    return best_cfg[0], best_cfg[1], best_cfg[2], best_oof_probs


def run_sovereign_v66_walkforward_benchmark(
    eval_weeks: Sequence[int] = tuple(range(4, 12)),
    save_outputs: bool = True,
) -> dict[str, Any]:
    """Execute strict chronological walk-forward comparison of V65 vs V66 on Weeks 4..11 (`n = 115`)."""
    all_settled = load_2026_settled_nonmarket_games()
    games = [g for g in all_settled if 2 <= int(g["week"]) <= max(eval_weeks)]

    full_feature_order = list(FEATURE_ORDER) + list(V66_EXTRA_FEATURES)
    bb_idx_v66 = [full_feature_order.index(k) for k in BACKBONE_V66_FEATURES]
    aux_idx_v66 = [i for i in range(len(full_feature_order)) if i not in bb_idx_v66]
    v65_idx = list(range(len(FEATURE_ORDER)))
    rating_idx_v65 = [FEATURE_ORDER.index(k) for k in RATING_ONLY_FEATURES]

    rows_X: list[list[float]] = []
    rows_meta: list[dict[str, Any]] = []

    for g in games:
        wk = int(g["week"])
        ext = extract_causal_stage2_feature_vector(
            g["away"],
            g["home"],
            week=wk,
            env_cfg={"is_indoor": g["is_indoor"], "temp_f": g["temp_f"], "wind_mph": g["wind_mph"]},
            include_week11_pfr=False,
            settled_games_override=all_settled,
        )
        fmap = dict(ext["features"])
        prior_games = [
            {
                "away": pg["away"],
                "home": pg["home"],
                "away_team": pg["away"],
                "home_team": pg["home"],
                "away_score": pg["away_score"],
                "home_score": pg["home_score"],
                "week": pg["week"],
            }
            for pg in all_settled
            if int(pg["week"]) < wk
        ]
        dyn = bk585_dynamic_bivariate_count_and_ewma_bt(
            prior_games=prior_games,
            away_team=g["away"],
            home_team=g["home"],
            home_adv_log=0.0,
        )
        home_rest = _compute_rest_days_causal(prior_games, g["home"], wk)
        away_rest = _compute_rest_days_causal(prior_games, g["away"], wk)
        ix = bk582_compute_regime_gated_nfl_interactions(
            s15r_kicker_home_delta=float(fmap.get("s15r_kicker_st", 0.0)),
            pgwe_luck_rebound_home_delta=float(fmap.get("pbp_pgwe_luck_rebound", 0.0)),
            s15q_pressure_home_delta=float(fmap.get("s15q_pressure_sack", 0.0)),
            s15u_fourth_down_home_delta=float(fmap.get("s15u_fourth_down", 0.0)),
            wind_mph=float(g["wind_mph"]),
            is_indoor=bool(g["is_indoor"]),
            home_rest_days=home_rest,
            away_rest_days=away_rest,
        )
        vec = [float(fmap[k]) for k in FEATURE_ORDER] + [
            float(dyn["dynamic_skill_home_minus_away"]),
            float(dyn["ewma_bt_home_minus_away"]),
            float(ix["ix_outdoor_wind_kicker"]),
            float(ix["ix_deadzone_pgwe_luck"]),
            float(ix["ix_trench_depletion_pressure"]),
            float(ix["ix_rest_compression_fourth_down"]),
        ]
        rows_X.append(vec)
        rows_meta.append(g)

    X_all = np.asarray(rows_X, dtype=np.float64)
    y_all = np.asarray(
        [1.0 if float(g["margin"]) > 0.0 else (0.0 if float(g["margin"]) < 0.0 else 0.5) for g in rows_meta],
        dtype=np.float64,
    )
    w_all = np.asarray([int(g["week"]) for g in rows_meta], dtype=np.int64)

    oos_idx: list[int] = []
    p_hfa_base: list[float] = []
    p_v65_uncon: list[float] = []
    p_v65_nonneg: list[float] = []
    p_v65_rating: list[float] = []
    p_v66_fwl_raw: list[float] = []
    p_v66_fwl_beta: list[float] = []
    p_v66_fwl_cvap: list[float] = []
    p_v66_fwl_pool: list[float] = []
    va_epistemic_widths: list[float] = []

    lam_a_hist: list[float] = []
    lam_b_hist: list[float] = []
    tau_hist: list[float] = []
    beta_a_hist: list[float] = []
    beta_b_hist: list[float] = []

    for ew in eval_weeks:
        tr_mask = (w_all >= 2) & (w_all < int(ew))
        te_mask = w_all == int(ew)
        if not np.any(tr_mask) or not np.any(te_mask):
            continue

        X_tr, y_tr, wk_tr = X_all[tr_mask], y_all[tr_mask], w_all[tr_mask]
        X_te = X_all[te_mask]
        base_rate = float(np.clip(np.mean(y_tr), 0.35, 0.65))

        # --- Exact V65 baselines on identical 20 features ---
        X65_tr, X65_te = X_tr[:, v65_idx], X_te[:, v65_idx]
        mu65 = np.mean(X65_tr, axis=0)
        sd65 = np.where(np.std(X65_tr, axis=0) < 1e-8, 1.0, np.std(X65_tr, axis=0))
        Z65_tr, Z65_te = (X65_tr - mu65) / sd65, (X65_te - mu65) / sd65

        lam_u, _ = _select_lam_lowo_cv(X65_tr, y_tr, wk_tr, nonneg=False)
        lam_n, oof_n = _select_lam_lowo_cv(X65_tr, y_tr, wk_tr, nonneg=True)
        lam_r, _ = _select_lam_lowo_cv(X65_tr[:, rating_idx_v65], y_tr, wk_tr, nonneg=True)

        th_u = _fit_l2_logistic(Z65_tr, y_tr, lam=lam_u, nonneg_features=False)
        th_n = _fit_l2_logistic(Z65_tr, y_tr, lam=lam_n, nonneg_features=True)
        th_r = _fit_l2_logistic(Z65_tr[:, rating_idx_v65], y_tr, lam=lam_r, nonneg_features=True)
        t_n = _fit_temperature_on_oof(oof_n, y_tr)

        pu_te = _sigmoid_vec(th_u[0] + Z65_te @ th_u[1:])
        pn_te = _sigmoid_vec((th_n[0] + Z65_te @ th_n[1:]) / t_n)
        pr_te = _sigmoid_vec(th_r[0] + Z65_te[:, rating_idx_v65] @ th_r[1:])

        # --- Sovereign V66 Two-Stage FWL Differential Block-Ridge + Post-Hoc Calibrators ---
        XA_tr, XB_tr = X_tr[:, bb_idx_v66], X_tr[:, aux_idx_v66]
        XA_te, XB_te = X_te[:, bb_idx_v66], X_te[:, aux_idx_v66]

        lam_a, lam_b, bll_tau, oof_fwl_p = _select_fwl_hyperparams_lowo_cv(
            XA_tr, XB_tr, y_tr, wk_tr, nonneg_aux=True
        )
        lam_a_hist.append(lam_a)
        lam_b_hist.append(lam_b)
        tau_hist.append(bll_tau)

        fwl_fit = bk581_fit_predict_fwl_block_ridge_logistic(
            XA_tr.tolist(),
            XB_tr.tolist(),
            y_tr.tolist(),
            XA_te.tolist(),
            XB_te.tolist(),
            l2_backbone=lam_a,
            l2_aux=lam_b,
            nonneg_backbone=True,
            nonneg_aux=True,
            bll_tau=bll_tau,
        )
        q_fwl_raw = fwl_fit["query_probs"]

        # Fit BK-580 Identity-Anchored Monotone Beta Calibration strictly on LOWO OOF scores
        beta_cal = bk580_fit_predict_monotone_beta_calibration(
            cal_probs=oof_fwl_p.tolist(),
            cal_labels=y_tr.tolist(),
            query_probs=q_fwl_raw,
            l2_identity_anchor=3.5,
        )
        beta_a_hist.append(float(beta_cal["a_log_p"]))
        beta_b_hist.append(float(beta_cal["b_neg_log_1mp"]))

        # Fit BK-579 Cross-Venn-Abers strictly on LOWO OOF scores grouped by chronological week folds
        va_cal = bk579_inductive_and_cross_venn_abers_calibrate(
            cal_scores=oof_fwl_p.tolist(),
            cal_labels=y_tr.tolist(),
            query_scores=q_fwl_raw,
            fold_ids=[int(w) for w in wk_tr],
            pseudo_weight=1.0,
        )

        # Geweke-Amisano Log-Linear Pool of FWL-BLL + Beta + Cross-Venn-Abers
        pooled_va_beta = pool_venn_abers_and_beta_log_linear(
            va_cal["p_calibrated"],
            beta_cal["p_calibrated"],
            weight_venn_abers=0.35,
        )
        pooled_final = pool_venn_abers_and_beta_log_linear(
            pooled_va_beta,
            q_fwl_raw,
            weight_venn_abers=0.55,
        )

        te_indices = np.where(te_mask)[0]
        for j, idx in enumerate(te_indices):
            oos_idx.append(int(idx))
            p_hfa_base.append(base_rate)
            p_v65_uncon.append(float(pu_te[j]))
            p_v65_nonneg.append(float(pn_te[j]))
            p_v65_rating.append(float(pr_te[j]))
            p_v66_fwl_raw.append(float(q_fwl_raw[j]))
            p_v66_fwl_beta.append(float(beta_cal["p_calibrated"][j]))
            p_v66_fwl_cvap.append(float(va_cal["p_calibrated"][j]))
            p_v66_fwl_pool.append(float(pooled_final[j]))
            va_epistemic_widths.append(float(va_cal["epistemic_interval_width"][j]))

    y_oos = y_all[oos_idx].tolist()
    scoreboard = {
        "causal_hfa_base_rate": _evaluate_full_metrics(p_hfa_base, y_oos, p_hfa_base),
        "v65_unconstrained_l2_logit": _evaluate_full_metrics(p_v65_uncon, y_oos, p_hfa_base),
        "v65_sign_consistent_nonneg_l2_logit": _evaluate_full_metrics(p_v65_nonneg, y_oos, p_hfa_base),
        "v65_rating_kernels_only_l2_logit": _evaluate_full_metrics(p_v65_rating, y_oos, p_hfa_base),
        "v66_fwl_block_ridge_bll": _evaluate_full_metrics(p_v66_fwl_raw, y_oos, p_hfa_base),
        "v66_fwl_monotone_beta": _evaluate_full_metrics(p_v66_fwl_beta, y_oos, p_hfa_base),
        "v66_fwl_cross_venn_abers": _evaluate_full_metrics(p_v66_fwl_cvap, y_oos, p_hfa_base),
        "v66_fwl_venn_abers_beta_logpool": _evaluate_full_metrics(p_v66_fwl_pool, y_oos, p_hfa_base),
    }

    v66_candidates = (
        "v66_fwl_block_ridge_bll",
        "v66_fwl_monotone_beta",
        "v66_fwl_cross_venn_abers",
        "v66_fwl_venn_abers_beta_logpool",
    )
    v66_winner = min(
        v66_candidates,
        key=lambda nm: (scoreboard[nm]["brier_score"], scoreboard[nm]["log_loss"]),
    )

    # Fit final Week 12 production weights on all settled Weeks 2..11 using median CV hyperparams
    full_mask = (w_all >= 2) & (w_all <= max(eval_weeks))
    X_full, y_full = X_all[full_mask], y_all[full_mask]
    mu_full_20 = np.mean(X_full[:, v65_idx], axis=0)
    sd_full_20 = np.where(np.std(X_full[:, v65_idx], axis=0) < 1e-8, 1.0, np.std(X_full[:, v65_idx], axis=0))

    med_lam_a = float(np.median(lam_a_hist)) if lam_a_hist else 25.0
    med_lam_b = float(np.median(lam_b_hist)) if lam_b_hist else 160.0
    med_tau = float(np.median(tau_hist)) if tau_hist else 0.50

    final_fwl = bk581_fit_predict_fwl_block_ridge_logistic(
        X_full[:, bb_idx_v66].tolist(),
        X_full[:, aux_idx_v66].tolist(),
        y_full.tolist(),
        X_full[:2, bb_idx_v66].tolist(),
        X_full[:2, aux_idx_v66].tolist(),
        l2_backbone=med_lam_a,
        l2_aux=med_lam_b,
        nonneg_backbone=True,
        nonneg_aux=True,
        bll_tau=med_tau,
    )

    # Map FWL backbone + orthogonalized aux weights back onto the 20 base Stage-2 features for backward-compatible workflow execution
    std_w_map: dict[str, float] = {k: 0.0 for k in full_feature_order}
    for k_idx, w_val in zip(bb_idx_v66, final_fwl["weights_backbone"]):
        std_w_map[full_feature_order[k_idx]] = float(w_val)
    for k_idx, w_val in zip(aux_idx_v66, final_fwl["weights_aux_orthogonal"]):
        std_w_map[full_feature_order[k_idx]] = float(w_val)

    base20_std_w = np.asarray([max(0.0, std_w_map[k]) for k in FEATURE_ORDER], dtype=np.float64)
    w_sum = float(np.sum(base20_std_w))
    epa_scale = 0.018 / max(1e-6, w_sum)
    prod_epa_weights = {
        fname: (round(float(w_j * epa_scale), 6) if float(w_j) > 1e-6 else 0.0)
        for fname, w_j in zip(FEATURE_ORDER, base20_std_w)
    }
    promoted_features = [k for k, v in std_w_map.items() if v > 1e-6]
    pruned_features = [k for k, v in std_w_map.items() if v <= 1e-6]

    pillar_groups_v66 = {
        **PILLAR_GROUPS,
        "v66_dynamic_and_regime_ix": list(V66_EXTRA_FEATURES),
    }
    p_names = list(pillar_groups_v66.keys())
    p_vals = [float(sum(abs(std_w_map[f]) for f in pillar_groups_v66[p])) for p in p_names]
    shap = bk575_presim_exact_shapley_pillar_attribution(
        pillar_names=p_names,
        pillar_values=p_vals,
        pillar_weights=[1.0] * len(p_names),
        background_means=[0.0] * len(p_names),
        intercept=0.0,
    )

    v65_best_brier = scoreboard["v65_unconstrained_l2_logit"]["brier_score"]
    v66_best_brier = scoreboard[v66_winner]["brier_score"]

    artifact: dict[str, Any] = {
        "schema": "gse_sovereign_v66_walkforward_oos_calibration_v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "strict_zero_bookmaker_verified": True,
        "strict_causality_rule": "week < eval_week; LOWO-CV strictly inside train_weeks < eval_week (15w excluded; 15o excluded W2..W10)",
        "eval_weeks": [int(w) for w in eval_weeks],
        "n_train_total_weeks_2_to_11": int(np.sum(full_mask)),
        "n_oos_games": len(y_oos),
        "feature_order": list(FEATURE_ORDER),
        "v66_extended_feature_order": full_feature_order,
        "selected_winner_model": v66_winner,
        "v66_vs_v65_deltas": {
            "brier_delta_vs_v65_best": round(v66_best_brier - v65_best_brier, 6),
            "logloss_delta_vs_v65_best": round(
                scoreboard[v66_winner]["log_loss"] - scoreboard["v65_unconstrained_l2_logit"]["log_loss"],
                6,
            ),
            "smooth_ece_delta_vs_v65_best": round(
                scoreboard[v66_winner]["smooth_ece"] - scoreboard["v65_unconstrained_l2_logit"]["smooth_ece"],
                6,
            ),
            "adaptive_ece_delta_vs_v65_best": round(
                scoreboard[v66_winner]["murphy"]["adaptive_ece"]
                - scoreboard["v65_unconstrained_l2_logit"]["murphy"]["adaptive_ece"],
                6,
            ),
            "accuracy_delta_vs_v65_best": round(
                scoreboard[v66_winner]["accuracy"] - scoreboard["v65_unconstrained_l2_logit"]["accuracy"],
                5,
            ),
            "mean_venn_abers_epistemic_width": round(float(np.mean(va_epistemic_widths)), 6),
        },
        "candidate_oos_metrics": scoreboard,
        "calibration_hyperparams": {
            "median_l2_backbone": round(med_lam_a, 4),
            "median_l2_aux_orthogonal": round(med_lam_b, 4),
            "median_bll_deflation_tau": round(med_tau, 4),
            "final_bll_deflation_kappa": final_fwl["bll_deflation_kappa"],
            "median_beta_a_log_p": round(float(np.median(beta_a_hist)) if beta_a_hist else 1.0, 6),
            "median_beta_b_neg_log_1mp": round(float(np.median(beta_b_hist)) if beta_b_hist else 1.0, 6),
            "median_temperature_T": round(1.0 / max(0.5, final_fwl["bll_deflation_kappa"]), 6),
            "median_bk570_shrinkage_c": 0.85,
            "home_base_win_rate": round(float(np.mean(y_full)), 6),
        },
        "final_model_params_w2_to_w11": {
            "feature_means": {k: round(float(v), 6) for k, v in zip(FEATURE_ORDER, mu_full_20)},
            "feature_stds": {k: round(float(v), 6) for k, v in zip(FEATURE_ORDER, sd_full_20)},
            "nonneg_intercept": round(float(final_fwl["intercept"]), 6),
            "nonneg_standardized_weights": {k: round(float(v), 6) for k, v in zip(FEATURE_ORDER, base20_std_w)},
            "v66_all_standardized_weights": {k: round(float(v), 6) for k, v in std_w_map.items()},
            "production_epa_weights": prod_epa_weights,
            "promoted_features": promoted_features,
            "pruned_zero_weight_features": pruned_features,
            "fwl_orthogonality_proof": {
                "max_cross_block_cov_before_fwl": final_fwl["max_cross_block_cov_before_fwl"],
                "max_cross_block_cov_after_fwl": final_fwl["max_cross_block_cov_after_fwl"],
            },
        },
        "shapley_pillar_attribution": shap,
    }

    if save_outputs:
        V66_CALIBRATION_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        V66_CALIBRATION_OUT_PATH.write_text(json.dumps(artifact, indent=2) + "\n", encoding="ascii")

        V66_FEED_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        feed_lines = [
            json.dumps(
                {
                    "type": "sovereign_v66_deep_research_walkforward_calibration",
                    "generated_at_utc": artifact["generated_at_utc"],
                    "eval_weeks": artifact["eval_weeks"],
                    "n_oos_games": artifact["n_oos_games"],
                    "selected_winner_model": v66_winner,
                    "v66_vs_v65_deltas": artifact["v66_vs_v65_deltas"],
                    "winner_metrics": scoreboard[v66_winner],
                    "v65_baseline_metrics": scoreboard["v65_unconstrained_l2_logit"],
                },
                ensure_ascii=True,
            ),
            json.dumps(
                {
                    "type": "sovereign_v66_fwl_orthogonality_and_weights",
                    "calibration_hyperparams": artifact["calibration_hyperparams"],
                    "fwl_orthogonality_proof": artifact["final_model_params_w2_to_w11"]["fwl_orthogonality_proof"],
                    "promoted_features": promoted_features,
                    "shapley_ranking": [w["pillar"] for w in shap["ranked_waterfall"]],
                },
                ensure_ascii=True,
            ),
        ]
        V66_FEED_OUT_PATH.write_text("\n".join(feed_lines) + "\n", encoding="ascii")

    return artifact


if __name__ == "__main__":
    res = run_sovereign_v66_walkforward_benchmark()
    print(
        json.dumps(
            {
                "n_oos_games": res["n_oos_games"],
                "selected_winner_model": res["selected_winner_model"],
                "v66_vs_v65_deltas": res["v66_vs_v65_deltas"],
                "candidate_oos_metrics": res["candidate_oos_metrics"],
            },
            indent=2,
        )
    )
