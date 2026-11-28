"""Offset-Logit Market Fusion, Nested Walk-Forward Weight Fitting & Promotion Gate (v2).

Drop-in Path:
    intelligence/markets/market_fusion_v2.py

Combines Shin-devigged sharp market implied probabilities with calibrated
score-distribution probabilities via bounded offset-logit fusion:
    logit(p_fused) = b0 + logit(p_market_shin) + w_eff * (logit(p_dist_cal) - logit(p_market_shin))
subject to:
    0.0 <= w_eff <= min(0.45, max_weight)
and an Injury Shock Guard that collapses w_eff -> 0.0 when a starter is
unconfirmed and model-vs-market logit divergence exceeds the shock threshold.

Evaluates out-of-sample promotion eligibility using date-clustered paired
Diebold-Mariano z/p, date-clustered paired bootstrap 95% CIs, Murphy Brier
decomposition, and ``SPORT_CALIBRATION_POLICIES`` OOS floors (fail-closed).
"""

from __future__ import annotations

from datetime import date, timedelta
import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import minimize_scalar

from intelligence.calibration.multi_sport_readiness_and_quarantine_gate import (
    SPORT_CALIBRATION_POLICIES,
)
from intelligence.calibration.oof_logit_temp_calibration import logit, sigmoid
from intelligence.markets.score_dist_v2 import murphy_brier_decomposition


_MAX_HARD_WEIGHT = 0.45


def _parse_date(date_iso: str) -> date:
    return date.fromisoformat(str(date_iso).strip()[:10])


def offset_logit_fuse(
    p_market_shin: float,
    p_dist_cal: float,
    weight: float,
    b0: float = 0.0,
    max_weight: float = 0.45,
    starter_confirmed: bool = True,
    injury_divergence_threshold: float = 0.65,
) -> Dict[str, Any]:
    """Fuse Shin-devigged market prob and calibrated distribution prob in logit space."""
    pm = float(p_market_shin)
    pd = float(p_dist_cal)
    if not (math.isfinite(pm) and 0.0 <= pm <= 1.0):
        raise ValueError(f"p_market_shin must lie in [0.0, 1.0], got {p_market_shin!r}.")
    if not (math.isfinite(pd) and 0.0 <= pd <= 1.0):
        raise ValueError(f"p_dist_cal must lie in [0.0, 1.0], got {p_dist_cal!r}.")
    if max_weight < 0.0 or not math.isfinite(max_weight):
        raise ValueError(f"max_weight must be finite >= 0.0, got {max_weight!r}.")
    w_val = float(weight)
    b0_val = float(b0)
    inj_thr = float(injury_divergence_threshold)
    if not math.isfinite(w_val):
        raise ValueError(f"weight must be finite, got {weight!r}.")
    if not math.isfinite(b0_val):
        raise ValueError(f"b0 must be finite, got {b0!r}.")
    if not math.isfinite(inj_thr) or inj_thr < 0.0:
        raise ValueError(f"injury_divergence_threshold must be finite >= 0.0, got {injury_divergence_threshold!r}.")

    cap = min(_MAX_HARD_WEIGHT, float(max_weight))
    w_req = max(0.0, min(cap, w_val))

    logit_mkt = float(logit(pm))
    logit_dist = float(logit(pd))
    delta_logit = logit_dist - logit_mkt

    shock_triggered = (not bool(starter_confirmed)) and (
        abs(delta_logit) >= float(injury_divergence_threshold)
    )
    if shock_triggered:
        w_eff = 0.0
        guard_reason: Optional[str] = "UNCONFIRMED_STARTER_INJURY_SHOCK_SHRINK_TO_MARKET"
    else:
        w_eff = w_req
        guard_reason = None

    eta_fused = float(b0) + logit_mkt + w_eff * delta_logit
    p_fused = float(sigmoid(eta_fused))

    return {
        "p_fused": p_fused,
        "p_market_shin": pm,
        "p_dist_cal": pd,
        "logit_market": logit_mkt,
        "logit_dist": logit_dist,
        "delta_logit": delta_logit,
        "w_requested": w_req,
        "w_eff": w_eff,
        "b0": float(b0),
        "max_weight_cap": cap,
        "starter_confirmed": bool(starter_confirmed),
        "injury_shock_triggered": shock_triggered,
        "guard_reason": guard_reason,
    }


def _fit_ridge_offset_weight(
    logit_mkt: np.ndarray,
    delta_logit: np.ndarray,
    outcomes: np.ndarray,
    starter_confirmed: np.ndarray,
    max_weight: float,
    ridge_w: float,
    injury_divergence_threshold: float = 0.65,
) -> float:
    """Minimize penalized Bernoulli log-loss wrt fusion weight w in [0, min(0.45, max_weight)]."""
    cap = min(_MAX_HARD_WEIGHT, float(max_weight))
    if cap <= 0.0 or outcomes.shape[0] == 0:
        return 0.0

    shock_mask = (~starter_confirmed) & (np.abs(delta_logit) >= float(injury_divergence_threshold))
    eff_delta = np.where(shock_mask, 0.0, delta_logit)
    lam = max(0.0, float(ridge_w))

    def _penalized_loss(w: float) -> float:
        eta = logit_mkt + float(w) * eff_delta
        softplus = np.maximum(eta, 0.0) + np.log1p(np.exp(-np.abs(eta)))
        nll = float(np.sum(softplus - outcomes * eta))
        return nll + 0.5 * lam * (float(w) ** 2)

    res = minimize_scalar(_penalized_loss, bounds=(0.0, cap), method="bounded")
    return float(np.clip(res.x, 0.0, cap))


def fit_nested_walkforward_fusion(
    records: Sequence[Mapping[str, Any]],
    sport: str,
    purge_days: float = 7.0,
    max_weight: float = 0.45,
    ridge_w: float = 4.0,
) -> Dict[str, Any]:
    """Nested chronological walk-forward fusion optimizer with 7-day purge gap."""
    if purge_days < 0.0 or not math.isfinite(purge_days):
        raise ValueError(f"purge_days must be finite >= 0.0, got {purge_days!r}.")
    if not records:
        raise ValueError("records must be non-empty.")

    parsed: List[Tuple[date, int, Mapping[str, Any]]] = []
    for idx, rec in enumerate(records):
        dt = _parse_date(str(rec["date_iso"]))
        parsed.append((dt, idx, rec))
    parsed.sort(key=lambda item: (item[0], item[1]))

    n = len(parsed)
    dates_obj = [item[0] for item in parsed]
    dates_iso = [item[0].isoformat() for item in parsed]
    p_mkt = np.array([float(item[2]["p_market_shin"]) for item in parsed], dtype=np.float64)
    p_dist = np.array([float(item[2]["p_dist_cal"]) for item in parsed], dtype=np.float64)
    y_arr = np.array([float(item[2]["outcome"]) for item in parsed], dtype=np.float64)
    confirmed = np.array(
        [bool(item[2].get("starter_confirmed", True)) for item in parsed],
        dtype=bool,
    )

    logit_mkt = np.asarray(logit(p_mkt), dtype=np.float64)
    delta_logit = np.asarray(logit(p_dist), dtype=np.float64) - logit_mkt

    n_splits = min(5, max(2, n // 20)) if n >= 12 else 2
    blocks = np.array_split(np.arange(n, dtype=np.int64), n_splits + 1)

    oof_fused = np.full(n, np.nan, dtype=np.float64)
    oof_mask = np.zeros(n, dtype=bool)
    fold_weights: List[Dict[str, Any]] = []
    purge_delta = timedelta(days=float(purge_days))

    for fold_idx in range(1, len(blocks)):
        test_idx = blocks[fold_idx]
        if test_idx.size == 0:
            continue
        t_test_start = dates_obj[int(test_idx[0])]
        cutoff_dt = t_test_start - purge_delta
        train_candidates = np.concatenate(blocks[:fold_idx])
        train_idx = np.array(
            [
                i
                for i in train_candidates
                if dates_obj[int(i)] < t_test_start and dates_obj[int(i)] <= cutoff_dt
            ],
            dtype=np.int64,
        )
        if train_idx.size == 0:
            continue

        w_opt = _fit_ridge_offset_weight(
            logit_mkt[train_idx],
            delta_logit[train_idx],
            y_arr[train_idx],
            confirmed[train_idx],
            max_weight=max_weight,
            ridge_w=ridge_w,
        )

        for i in test_idx:
            fused = offset_logit_fuse(
                p_market_shin=float(p_mkt[i]),
                p_dist_cal=float(p_dist[i]),
                weight=w_opt,
                max_weight=max_weight,
                starter_confirmed=bool(confirmed[i]),
            )
            oof_fused[i] = fused["p_fused"]
            oof_mask[i] = True

        fold_weights.append(
            {
                "fold": fold_idx,
                "n_train": int(train_idx.size),
                "n_test": int(test_idx.size),
                "test_start_date": t_test_start.isoformat(),
                "w_opt": w_opt,
            }
        )

    final_weight = _fit_ridge_offset_weight(
        logit_mkt,
        delta_logit,
        y_arr,
        confirmed,
        max_weight=max_weight,
        ridge_w=ridge_w,
    )

    oof_indices = np.flatnonzero(oof_mask)
    if oof_indices.size > 0:
        mkt_oof = p_mkt[oof_indices]
        fused_oof = oof_fused[oof_indices]
        y_oof = y_arr[oof_indices]
        dates_oof = [dates_iso[int(i)] for i in oof_indices]
        m_clip = np.clip(mkt_oof, 1e-6, 1.0 - 1e-6)
        f_clip = np.clip(fused_oof, 1e-6, 1.0 - 1e-6)
        mkt_ll = float(-np.mean(y_oof * np.log(m_clip) + (1.0 - y_oof) * np.log(1.0 - m_clip)))
        fused_ll = float(-np.mean(y_oof * np.log(f_clip) + (1.0 - y_oof) * np.log(1.0 - f_clip)))
        mkt_brier = float(np.mean((mkt_oof - y_oof) ** 2))
        fused_brier = float(np.mean((fused_oof - y_oof) ** 2))
        mean_w = float(np.mean([fw["w_opt"] for fw in fold_weights])) if fold_weights else 0.0
    else:
        mkt_oof = np.empty(0, dtype=np.float64)
        fused_oof = np.empty(0, dtype=np.float64)
        y_oof = np.empty(0, dtype=np.float64)
        dates_oof = []
        mkt_ll = float("nan")
        fused_ll = float("nan")
        mkt_brier = float("nan")
        fused_brier = float("nan")
        mean_w = 0.0

    return {
        "sport": str(sport or "NFL").strip().upper(),
        "purge_days": float(purge_days),
        "max_weight": min(_MAX_HARD_WEIGHT, float(max_weight)),
        "ridge_w": float(ridge_w),
        "n_total": n,
        "n_oof": int(oof_indices.size),
        "oof_indices": oof_indices,
        "oof_dates": dates_oof,
        "oof_market_probs": mkt_oof,
        "oof_dist_probs": p_dist[oof_indices] if oof_indices.size > 0 else np.empty(0, dtype=np.float64),
        "oof_fused_probs": fused_oof,
        "oof_outcomes": y_oof,
        "fold_weights": fold_weights,
        "mean_oof_weight": mean_w,
        "final_weight": final_weight,
        "market_log_loss": mkt_ll,
        "fused_log_loss": fused_ll,
        "market_brier": mkt_brier,
        "fused_brier": fused_brier,
    }


def evaluate_fusion_promotion_gate(
    market_probs: Sequence[float] | np.ndarray,
    fused_probs: Sequence[float] | np.ndarray,
    outcomes: Sequence[int | float] | np.ndarray,
    dates: Sequence[str],
    sport: str = "NHL",
    clv_deltas: Optional[Sequence[float] | np.ndarray] = None,
    n_bootstrap: int = 2000,
    seed: int = 42,
) -> Dict[str, Any]:
    """Fail-closed OOS promotion gate using date-clustered DM test, bootstrap CI, Murphy Brier & sport floors."""
    mkt = np.asarray(market_probs, dtype=np.float64)
    fus = np.asarray(fused_probs, dtype=np.float64)
    y_arr = np.asarray(outcomes, dtype=np.float64)
    date_list = [str(d).strip()[:10] for d in dates]

    n = int(mkt.shape[0])
    if n == 0 or fus.shape[0] != n or y_arr.shape[0] != n or len(date_list) != n:
        raise ValueError("market_probs, fused_probs, outcomes, and dates must be non-empty and equal length.")

    sp = str(sport or "NHL").strip().upper()
    policy = SPORT_CALIBRATION_POLICIES.get(sp, SPORT_CALIBRATION_POLICIES["NCAAB"])
    min_oos = int(policy["min_oos_samples"])

    mkt_c = np.clip(mkt, 1e-6, 1.0 - 1e-6)
    fus_c = np.clip(fus, 1e-6, 1.0 - 1e-6)
    ll_mkt = -(y_arr * np.log(mkt_c) + (1.0 - y_arr) * np.log(1.0 - mkt_c))
    ll_fus = -(y_arr * np.log(fus_c) + (1.0 - y_arr) * np.log(1.0 - fus_c))
    # Positive differential means fused outperforms market (lower log-loss)
    diff = ll_mkt - ll_fus
    mean_imp = float(np.mean(diff))

    # Group indices by date for cluster-robust DM SE and date-clustered bootstrap
    date_clusters: Dict[str, List[int]] = {}
    for idx, dt in enumerate(date_list):
        date_clusters.setdefault(dt, []).append(idx)
    cluster_arrays = [np.array(idxs, dtype=np.int64) for _, idxs in sorted(date_clusters.items())]
    n_clusters = len(cluster_arrays)

    if n_clusters > 1:
        cluster_sums = np.array([float(np.sum(diff[idxs] - mean_imp)) for idxs in cluster_arrays], dtype=np.float64)
        var_mean = (float(n_clusters) / float(n_clusters - 1)) * float(np.sum(cluster_sums ** 2)) / float(n * n)
    else:
        var_mean = float(np.var(diff, ddof=1)) / float(max(1, n)) if n > 1 else 0.0

    dm_se = math.sqrt(max(0.0, var_mean))
    dm_z = (mean_imp / dm_se) if dm_se > 1e-12 else 0.0
    dm_p_two_sided = float(math.erfc(abs(dm_z) / math.sqrt(2.0)))
    dm_p_one_sided = float(0.5 * math.erfc(dm_z / math.sqrt(2.0)))

    rng = np.random.default_rng(int(seed))
    cluster_totals = np.array([float(np.sum(diff[idxs])) for idxs in cluster_arrays], dtype=np.float64)
    cluster_sizes = np.array([float(len(idxs)) for idxs in cluster_arrays], dtype=np.float64)

    boot_means = np.empty(int(n_bootstrap), dtype=np.float64)
    for b in range(int(n_bootstrap)):
        pick = rng.integers(0, n_clusters, size=n_clusters)
        tot_d = float(np.sum(cluster_totals[pick]))
        tot_n = float(np.sum(cluster_sizes[pick]))
        boot_means[b] = tot_d / max(1.0, tot_n)

    ci_lo, ci_hi = (float(x) for x in np.percentile(boot_means, [2.5, 97.5]))

    murphy_mkt = murphy_brier_decomposition(mkt, y_arr)
    murphy_fus = murphy_brier_decomposition(fus, y_arr)

    mean_clv: Optional[float] = None
    if clv_deltas is not None:
        clv_arr = np.asarray(clv_deltas, dtype=np.float64)
        if clv_arr.shape[0] != n:
            raise ValueError("clv_deltas must match market_probs length.")
        mean_clv = float(np.mean(clv_arr))

    blocking_reasons: List[str] = []
    if n < min_oos:
        blocking_reasons.append(f"INSUFFICIENT_OOS_SAMPLES ({n} < {min_oos} for {sp})")
    if mean_imp <= 0.0 or ci_lo <= 0.0:
        blocking_reasons.append(
            f"BOOTSTRAP_95_CI_NOT_STRICTLY_POSITIVE (ci=[{ci_lo:.6f}, {ci_hi:.6f}], mean={mean_imp:.6f})"
        )
    if dm_z <= 1.96 or dm_p_two_sided >= 0.05:
        blocking_reasons.append(
            f"DIEBOLD_MARIANO_NOT_SIGNIFICANT (dm_z={dm_z:.4f}, p_two={dm_p_two_sided:.4f})"
        )
    if murphy_fus["raw_brier"] >= murphy_mkt["raw_brier"]:
        blocking_reasons.append(
            f"FUSED_BRIER_NOT_IMPROVED ({murphy_fus['raw_brier']:.6f} >= {murphy_mkt['raw_brier']:.6f})"
        )
    if murphy_fus["ece"] > 0.03:
        blocking_reasons.append(f"FUSED_ECE_ABOVE_0.03 ({murphy_fus['ece']:.5f} > 0.03)")
    if mean_clv is not None and mean_clv < 0.0:
        blocking_reasons.append(f"NEGATIVE_MEAN_CLV ({mean_clv:.6f} < 0.0)")

    eligible = len(blocking_reasons) == 0
    return {
        "status": "PROMOTION_ELIGIBLE" if eligible else "EXPERIMENTAL_SHADOW",
        "promotion_eligible": eligible,
        "sport": sp,
        "n_samples": n,
        "min_oos_samples": min_oos,
        "n_date_clusters": n_clusters,
        "mean_log_loss_improvement": mean_imp,
        "dm_z": dm_z,
        "dm_se": dm_se,
        "dm_p_two_sided": dm_p_two_sided,
        "dm_p_one_sided": dm_p_one_sided,
        "bootstrap_ci_95": (ci_lo, ci_hi),
        "murphy_market": murphy_mkt,
        "murphy_fused": murphy_fus,
        "mean_clv": mean_clv,
        "blocking_reasons": blocking_reasons,
    }
