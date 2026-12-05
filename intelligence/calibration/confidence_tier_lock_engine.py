"""Empirical Confidence-Tier Calibration & Drift Lock Engine ("say 80% -> hits at 80%").

Reuses ``LogitTempCalibrator`` (``intelligence.calibration.oof_logit_temp_calibration``)
and ``BK-579``/``BK-583`` PAVA + Cross-Venn-Abers + SmoothECE kernels
(``intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming``)
to enforce stratified, monotone, sample-supported confidence-tier locking across
``MONEYLINE``, ``SPREAD``, ``TOTAL``, ``PROP``, and ``GLOBAL``.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import logging
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from intelligence.calibration.oof_logit_temp_calibration import (
    LogitTempCalibrator,
    logit,
    sigmoid,
)
from intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming import (
    bk579_inductive_and_cross_venn_abers_calibrate,
    bk583_smooth_kernel_ece_and_distance_to_calibration,
)

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIDENCE_TIER_LEDGER_PATH = (
    REPO_ROOT / "data" / "calibration" / "confidence_tier_calibration_ledger.json"
)

CANONICAL_MARKET_FAMILIES: tuple[str, ...] = (
    "MONEYLINE",
    "SPREAD",
    "TOTAL",
    "PROP",
    "GLOBAL",
)

CONFIDENCE_TIERS: tuple[tuple[str, int, int], ...] = (
    ("50-54", 50, 54),
    ("55-59", 55, 59),
    ("60-64", 60, 64),
    ("65-69", 65, 69),
    ("70-74", 70, 74),
    ("75-79", 75, 79),
    ("80-89", 80, 89),
    ("90-100", 90, 100),
)

MIN_SUPPORT_BY_TIER: dict[str, int] = {
    "50-54": 1,
    "55-59": 10,
    "60-64": 15,
    "65-69": 15,
    "70-74": 20,
    "75-79": 25,
    "80-89": 25,
    "90-100": 30,
}

BETA_PRIOR_STRENGTH_PER_SIDE: float = 2.5  # Beta(2.5, 2.5) anchored at 0.50
DEFAULT_TIER_TOLERANCE: float = 0.05
DEFAULT_MAX_TIER_GAP: float = 0.08
DEFAULT_FALLBACK_MAX_CONFIDENCE: int = 64

_GRID_POINTS: tuple[float, ...] = tuple(
    round(0.05 + 0.05 * i, 4) for i in range(9)
) + tuple(round(0.50 + 0.01 * i, 4) for i in range(50))


@dataclass(frozen=True)
class CalibratedConfidenceDecision:
    """Result of mapping a raw model probability through the Drift Lock engine."""

    raw_prob: float
    market_family: str
    calibrated_p: float
    p0_lower: float
    p1_upper: float
    locked_confidence_score: int
    confidence_str: str
    confidence_tier: str
    max_allowed_confidence: int
    drift_lock_status: str
    source: str


def normalize_market_family(market_or_type: str | None) -> str:
    """Map raw market / pick_type strings to canonical calibration stratum."""
    raw = str(market_or_type or "").strip().upper()
    if not raw:
        return "GLOBAL"
    if raw in ("MONEYLINE", "ML", "H2H", "GAME_ML", "MONEY_LINE"):
        return "MONEYLINE"
    if raw in ("SPREAD", "ATS", "HANDICAP", "POINT_SPREAD", "GAME_SPREAD"):
        return "SPREAD"
    if raw in ("TOTAL", "TOTALS", "OVER_UNDER", "O/U", "GAME_TOTAL", "TEAM_TOTAL"):
        return "TOTAL"
    if "MONEYLINE" in raw or raw.endswith(" ML"):
        return "MONEYLINE"
    if "SPREAD" in raw:
        return "SPREAD"
    if "TEAM TOTAL" in raw or raw == "TOTAL POINTS":
        return "TOTAL"
    if raw in ("GLOBAL", "ALL"):
        return "GLOBAL"
    return "PROP"


def assign_confidence_tier(prob_or_score: float) -> str:
    """Assign canonical bucket label (`50-54` .. `90-100`) from probability or 0..100 score."""
    val = float(prob_or_score)
    if not math.isfinite(val):
        return "50-54"
    score = int(round(val * 100.0)) if val <= 1.0 else int(round(val))
    score = max(50, min(100, score))
    for label, lo, hi in CONFIDENCE_TIERS:
        if lo <= score <= hi:
            return label
    return "90-100"


def _clip_prob(p: float, eps: float = 1e-4) -> float:
    if not math.isfinite(p):
        return 0.5
    return float(min(1.0 - eps, max(eps, float(p))))


def wilson_interval(wins: int, total: int, z: float = 1.6448536269514722) -> tuple[float, float]:
    """Compute Wilson score binomial confidence interval (default 90%, z=1.645)."""
    if total <= 0:
        return 0.0, 1.0
    n = float(total)
    p = max(0.0, min(1.0, float(wins) / n))
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return round(max(0.0, center - half), 6), round(min(1.0, center + half), 6)


def clopper_pearson_interval(wins: int, total: int, alpha: float = 0.10) -> tuple[float, float]:
    """Compute exact Clopper-Pearson binomial confidence interval (default 90%)."""
    if total <= 0:
        return 0.0, 1.0
    k = max(0, min(int(total), int(wins)))
    n = int(total)
    try:
        from scipy.stats import beta as scipy_beta

        lo = 0.0 if k == 0 else float(scipy_beta.ppf(alpha / 2.0, k, n - k + 1))
        hi = 1.0 if k == n else float(scipy_beta.ppf(1.0 - alpha / 2.0, k + 1, n - k))
        return round(max(0.0, lo), 6), round(min(1.0, hi), 6)
    except ImportError:
        return wilson_interval(k, n)


def _eval_pava_block_stats(
    blk_min: Sequence[float],
    blk_max: Sequence[float],
    blk_n: Sequence[float],
    blk_wins: Sequence[float],
    query_score: float,
) -> tuple[float, float]:
    """Interpolate local effective (n, wins) from monotone PAVA blocks for Beta shrinkage."""
    q = float(query_score)
    m = len(blk_n)
    if m == 0:
        return 0.0, 0.0
    for j in range(m):
        if blk_min[j] - 1e-12 <= q <= blk_max[j] + 1e-12:
            return float(blk_n[j]), float(blk_wins[j])
    if q < blk_min[0]:
        return float(blk_n[0]), float(blk_wins[0])
    if q > blk_max[-1]:
        return float(blk_n[-1]), float(blk_wins[-1])
    for j in range(m - 1):
        if blk_max[j] < q < blk_min[j + 1]:
            span = blk_min[j + 1] - blk_max[j]
            if span <= 1e-12:
                return 0.5 * (blk_n[j] + blk_n[j + 1]), 0.5 * (blk_wins[j] + blk_wins[j + 1])
            frac = (q - blk_max[j]) / span
            n_eff = (1.0 - frac) * blk_n[j] + frac * blk_n[j + 1]
            w_eff = (1.0 - frac) * blk_wins[j] + frac * blk_wins[j + 1]
            return float(n_eff), float(w_eff)
    return float(blk_n[-1]), float(blk_wins[-1])


def _pava_with_block_counts(
    scores: Sequence[float],
    labels: Sequence[float],
) -> tuple[list[float], list[float], list[float], list[float], list[float]]:
    """Run exact PAVA and retain per-block total sample count and win count."""
    n = len(scores)
    pairs = sorted(
        ((float(scores[i]), 1.0 if float(labels[i]) >= 0.5 else 0.0) for i in range(n)),
        key=lambda t: t[0],
    )
    tied_min: list[float] = []
    tied_max: list[float] = []
    tied_wy: list[float] = []
    tied_w: list[float] = []
    for s_val, y_val in pairs:
        if tied_max and abs(s_val - tied_max[-1]) <= 1e-12:
            tied_max[-1] = s_val
            tied_wy[-1] += y_val
            tied_w[-1] += 1.0
        else:
            tied_min.append(s_val)
            tied_max.append(s_val)
            tied_wy.append(y_val)
            tied_w.append(1.0)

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
            if (blk_wy[-2] / blk_w[-2]) <= (blk_wy[-1] / blk_w[-1]) + 1e-15:
                break
            blk_max[-2] = blk_max[-1]
            blk_wy[-2] += blk_wy[-1]
            blk_w[-2] += blk_w[-1]
            blk_min.pop()
            blk_max.pop()
            blk_wy.pop()
            blk_w.pop()

    blk_val = [_clip_prob(blk_wy[j] / blk_w[j], 1e-4) for j in range(len(blk_w))]
    return blk_min, blk_max, blk_val, blk_w, blk_wy


def compute_calibration_summary(
    probs: Sequence[float],
    outcomes: Sequence[int | float],
) -> dict[str, Any]:
    """Compute per-tier calibration table, binned ECE, SmoothECE, Brier, and logit slope."""
    n = len(probs)
    if n == 0 or len(outcomes) != n:
        return {
            "n": 0,
            "wins": 0,
            "losses": 0,
            "empirical_win_rate": None,
            "mean_claimed_prob": None,
            "calibration_gap": None,
            "brier": None,
            "ece_binned": None,
            "smooth_ece": None,
            "calibration_slope": None,
            "calibration_intercept": None,
            "buckets": [],
        }

    p_arr = np.array([_clip_prob(float(p), 1e-4) for p in probs], dtype=np.float64)
    y_arr = np.array([1.0 if float(y) >= 0.5 else 0.0 for y in outcomes], dtype=np.float64)
    wins_total = int(np.sum(y_arr))
    losses_total = n - wins_total
    emp_total = float(np.mean(y_arr))
    mean_p = float(np.mean(p_arr))
    brier = float(np.mean((p_arr - y_arr) ** 2))

    by_tier: dict[str, list[int]] = {label: [] for label, _, _ in CONFIDENCE_TIERS}
    for idx, pv in enumerate(p_arr):
        by_tier[assign_confidence_tier(float(pv))].append(idx)

    buckets: list[dict[str, Any]] = []
    ece_binned = 0.0
    for label, t_min, t_max in CONFIDENCE_TIERS:
        idxs = by_tier[label]
        cnt = len(idxs)
        if cnt == 0:
            buckets.append({
                "tier": label,
                "min_score": t_min,
                "max_score": t_max,
                "n": 0,
                "wins": 0,
                "losses": 0,
                "mean_claimed": None,
                "empirical_win_rate": None,
                "gap": None,
                "wilson_low_90": None,
                "wilson_high_90": None,
                "clopper_pearson_low_90": None,
                "clopper_pearson_high_90": None,
            })
            continue
        sub_p = p_arr[idxs]
        sub_y = y_arr[idxs]
        w_cnt = int(np.sum(sub_y))
        l_cnt = cnt - w_cnt
        m_p = float(np.mean(sub_p))
        e_y = float(np.mean(sub_y))
        gap = m_p - e_y
        ece_binned += (cnt / float(n)) * abs(gap)
        w_lo, w_hi = wilson_interval(w_cnt, cnt)
        cp_lo, cp_hi = clopper_pearson_interval(w_cnt, cnt)
        buckets.append({
            "tier": label,
            "min_score": t_min,
            "max_score": t_max,
            "n": cnt,
            "wins": w_cnt,
            "losses": l_cnt,
            "mean_claimed": round(m_p, 6),
            "empirical_win_rate": round(e_y, 6),
            "gap": round(gap, 6),
            "wilson_low_90": w_lo,
            "wilson_high_90": w_hi,
            "clopper_pearson_low_90": cp_lo,
            "clopper_pearson_high_90": cp_hi,
        })

    if n > 2500:
        stride_idx = np.linspace(0, n - 1, 2000, dtype=int)
        sm_ece_res = bk583_smooth_kernel_ece_and_distance_to_calibration(
            p_arr[stride_idx].tolist(),
            y_arr[stride_idx].tolist(),
        )
    else:
        sm_ece_res = bk583_smooth_kernel_ece_and_distance_to_calibration(
            p_arr.tolist(),
            y_arr.tolist(),
        )

    # Fit unconstrained calibration intercept/slope via LogitTempCalibrator with weak ridge
    cal_diag = LogitTempCalibrator(lambda_ridge=1.0, a_0=0.0, b_0=1.0)
    fit_diag = cal_diag.fit(p_arr, y_arr)

    return {
        "n": n,
        "wins": wins_total,
        "losses": losses_total,
        "empirical_win_rate": round(emp_total, 6),
        "mean_claimed_prob": round(mean_p, 6),
        "calibration_gap": round(mean_p - emp_total, 6),
        "brier": round(brier, 6),
        "ece_binned": round(ece_binned, 6),
        "smooth_ece": round(float(sm_ece_res["smooth_ece"]), 6),
        "calibration_slope": round(float(fit_diag.b_m), 6),
        "calibration_intercept": round(float(fit_diag.a_m), 6),
        "buckets": buckets,
    }


def _evaluate_tier_lock_policy(
    raw_summary: Mapping[str, Any],
    oof_summary: Mapping[str, Any],
    *,
    beta_prior_strength: float = BETA_PRIOR_STRENGTH_PER_SIDE,
    tier_tolerance: float = DEFAULT_TIER_TOLERANCE,
    max_tier_gap: float = DEFAULT_MAX_TIER_GAP,
) -> dict[str, Any]:
    """Determine locked max_allowed_confidence and drift_lock_status from OOF + raw evidence."""
    raw_by_tier = {b["tier"]: b for b in (raw_summary.get("buckets") or [])}
    oof_by_tier = {b["tier"]: b for b in (oof_summary.get("buckets") or [])}

    n_total = int(oof_summary.get("n") or 0)
    if n_total == 0:
        return {
            "max_allowed_confidence": 54,
            "drift_lock_status": "CAPPED_SAMPLE_SUPPORT",
            "inversion_detected": False,
            "max_raw_tier_gap": None,
            "tier_verdicts": [],
        }

    # Check raw overconfidence inversions (e.g., high-tier claimed >= 70% hitting < 55% or gap > 12pp)
    inversion_detected = False
    max_raw_gap = 0.0
    for label, t_min, _t_max in CONFIDENCE_TIERS:
        rb = raw_by_tier.get(label) or {}
        rn = int(rb.get("n") or 0)
        if rn >= 10 and rb.get("gap") is not None:
            gap_v = float(rb["gap"])
            max_raw_gap = max(max_raw_gap, abs(gap_v))
            emp_v = float(rb["empirical_win_rate"])
            if t_min >= 70 and (emp_v < 0.55 or gap_v > 0.12):
                inversion_detected = True
            if t_min >= 55 and emp_v < 0.48:
                inversion_detected = True

    max_allowed = 54
    prev_unlocked_emp = 0.50
    blocked_reason: str | None = None
    saw_sparse_skip = False
    tier_verdicts: list[dict[str, Any]] = []

    for label, t_min, t_max in CONFIDENCE_TIERS:
        ob = oof_by_tier.get(label) or {}
        rb = raw_by_tier.get(label) or {}
        on = int(ob.get("n") or 0)
        rn = int(rb.get("n") or 0)
        min_req = MIN_SUPPORT_BY_TIER[label]

        if label == "50-54":
            verdict = {
                "tier": label,
                "status": "FLOOR_TIER",
                "n_oof": on,
                "n_raw": rn,
                "unlocked": True,
            }
            tier_verdicts.append(verdict)
            prev_unlocked_emp = 0.50
            continue

        if blocked_reason is not None:
            tier_verdicts.append({
                "tier": label,
                "status": f"BLOCKED_BY_PRIOR_TIER ({blocked_reason})",
                "n_oof": on,
                "n_raw": rn,
                "unlocked": False,
            })
            continue

        if on == 0:
            # If raw tier IS populated and inverted/overconfident, block advancing further
            if rn >= 10:
                r_emp = float(rb.get("empirical_win_rate") or 0.0)
                if r_emp < (t_min / 100.0) - 0.08 or r_emp < 0.50:
                    blocked_reason = "CAPPED_DRIFT"
                    tier_verdicts.append({
                        "tier": label,
                        "status": "BLOCKED_RAW_INVERSION",
                        "n_oof": 0,
                        "n_raw": rn,
                        "raw_empirical": r_emp,
                        "unlocked": False,
                    })
                    continue
            tier_verdicts.append({
                "tier": label,
                "status": "UNPOPULATED_SKIPPED",
                "n_oof": 0,
                "n_raw": rn,
                "unlocked": False,
            })
            continue

        # Tier is populated in OOF calibrated predictions
        o_wins = int(ob.get("wins") or 0)
        o_emp = float(ob.get("empirical_win_rate") or 0.0)
        o_mean = float(ob.get("mean_claimed") or 0.5)
        o_overconf_gap = o_mean - o_emp
        w_hi = float(ob.get("wilson_high_90") or 0.0)
        beta_emp = (o_wins + beta_prior_strength) / (on + 2.0 * beta_prior_strength)
        min_hit_req = max(0.51, (t_min / 100.0) - tier_tolerance)

        if on < min_req:
            saw_sparse_skip = True
            if o_emp < min_hit_req:
                blocked_reason = "CAPPED_SAMPLE_SUPPORT"
            tier_verdicts.append({
                "tier": label,
                "status": f"SKIPPED_SAMPLE_SUPPORT (n={on} < {min_req})",
                "n_oof": on,
                "n_raw": rn,
                "oof_empirical": o_emp,
                "unlocked": False,
            })
            continue

        if (
            o_emp < min_hit_req
            or beta_emp < min_hit_req - 0.02
            or w_hi < (t_min / 100.0)
            or o_overconf_gap > max_tier_gap
            or o_emp < (prev_unlocked_emp - 0.05)
        ):
            blocked_reason = "CAPPED_DRIFT"
            tier_verdicts.append({
                "tier": label,
                "status": "BLOCKED_DRIFT_OR_UNDERHIT",
                "n_oof": on,
                "n_raw": rn,
                "oof_empirical": o_emp,
                "beta_shrunk_empirical": round(beta_emp, 6),
                "wilson_high_90": w_hi,
                "oof_overconf_gap": round(o_overconf_gap, 6),
                "unlocked": False,
            })
            continue

        max_allowed = t_max
        prev_unlocked_emp = o_emp
        tier_verdicts.append({
            "tier": label,
            "status": "UNLOCKED",
            "n_oof": on,
            "n_raw": rn,
            "oof_empirical": o_emp,
            "beta_shrunk_empirical": round(beta_emp, 6),
            "wilson_high_90": w_hi,
            "unlocked": True,
        })

    if blocked_reason is not None:
        status = blocked_reason
    elif inversion_detected:
        status = "CAPPED_DRIFT"
    elif saw_sparse_skip and max_allowed < 80:
        status = "CAPPED_SAMPLE_SUPPORT"
    elif max_allowed < 65 and n_total < 40:
        status = "CAPPED_SAMPLE_SUPPORT"
    else:
        status = "LOCKED_CALIBRATED"

    return {
        "max_allowed_confidence": int(max_allowed),
        "drift_lock_status": status,
        "inversion_detected": bool(inversion_detected),
        "max_raw_tier_gap": round(max_raw_gap, 6),
        "tier_verdicts": tier_verdicts,
    }


def _fit_single_stratum(
    probs: Sequence[float],
    outcomes: Sequence[int | float],
    *,
    n_folds: int = 5,
    beta_prior_strength: float = BETA_PRIOR_STRENGTH_PER_SIDE,
    tier_tolerance: float = DEFAULT_TIER_TOLERANCE,
    max_tier_gap: float = DEFAULT_MAX_TIER_GAP,
) -> dict[str, Any]:
    """Fit walk-forward OOF + full LogitTemp + PAVA + Cross-Venn-Abers calibrator for one stratum."""
    n = len(probs)
    p_arr = np.array([_clip_prob(float(p), 1e-4) for p in probs], dtype=np.float64)
    y_arr = np.array([1.0 if float(y) >= 0.5 else 0.0 for y in outcomes], dtype=np.float64)

    raw_summary = compute_calibration_summary(p_arr.tolist(), y_arr.tolist())
    if n < 8:
        return {
            "n_samples": n,
            "insufficient_stratum_samples": True,
            "logit_temp": {"a_m": -0.22, "b_m": 0.78},
            "raw_metrics": raw_summary,
            "oof_metrics": raw_summary,
            "lock_policy": {
                "max_allowed_confidence": 54,
                "drift_lock_status": "CAPPED_SAMPLE_SUPPORT",
                "inversion_detected": False,
                "max_raw_tier_gap": raw_summary.get("calibration_gap"),
                "tier_verdicts": [],
            },
            "calibration_curve": [
                {
                    "raw_prob": g,
                    "p_logit": round(float(sigmoid(-0.22 + 0.78 * float(logit(g)))), 6),
                    "p_pava": 0.5,
                    "p0_lower": 0.5,
                    "p1_upper": 0.5,
                    "p_va": 0.5,
                    "p_beta_shrunk": 0.5,
                    "calibrated_p": 0.5,
                }
                for g in _GRID_POINTS
            ],
        }

    # Walk-forward expanding OOF calibration
    k_folds = max(2, min(int(n_folds), max(2, n // 4)))
    idx_all = np.arange(n, dtype=int)
    blocks = np.array_split(idx_all, k_folds + 1)
    oof_cal = np.full(n, 0.5, dtype=np.float64)
    oof_eval_mask = np.zeros(n, dtype=bool)

    # Warm-up block 0 receives conservative prior-shrunk logit mapping (excluded from OOF metric eval)
    prior_cal = LogitTempCalibrator()
    b0_idx = blocks[0]
    oof_cal[b0_idx] = np.clip(prior_cal.predict_proba(p_arr[b0_idx]), 0.01, 0.99)

    for fold_idx in range(1, len(blocks)):
        te_idx = blocks[fold_idx]
        if te_idx.size == 0:
            continue
        oof_eval_mask[te_idx] = True
        tr_idx = np.concatenate(blocks[:fold_idx])
        fold_lt = LogitTempCalibrator()
        fold_lt.fit(p_arr[tr_idx], y_arr[tr_idx])
        p_lt_tr = np.asarray(fold_lt.predict_proba(p_arr[tr_idx]), dtype=np.float64)
        p_lt_te = np.asarray(fold_lt.predict_proba(p_arr[te_idx]), dtype=np.float64)

        if tr_idx.size >= 8:
            bmin, bmax, bval, b_n, b_w = _pava_with_block_counts(
                p_lt_tr.tolist(), y_arr[tr_idx].tolist()
            )
            tr_block_folds: list[int] | None = None
            if fold_idx >= 2 and all(blocks[j].size >= 3 for j in range(fold_idx)):
                tr_block_folds = []
                for j in range(fold_idx):
                    tr_block_folds.extend([j] * int(blocks[j].size))
            # Evaluate BK-579 Cross-Venn-Abers on canonical grid and interpolate for O(1) per-sample speed
            fold_grid_lt = [float(fold_lt.predict_proba(g)) for g in _GRID_POINTS]
            va_grid_fold = bk579_inductive_and_cross_venn_abers_calibrate(
                p_lt_tr.tolist(),
                y_arr[tr_idx].tolist(),
                fold_grid_lt,
                fold_ids=tr_block_folds,
            )
            va_grid_xs = np.asarray(fold_grid_lt, dtype=np.float64)
            va_grid_ys = np.asarray(va_grid_fold["p_calibrated"], dtype=np.float64)
            p_va_te = np.interp(p_lt_te, va_grid_xs, va_grid_ys)
            for pos_i, orig_i in enumerate(te_idx):
                q_s = float(p_lt_te[pos_i])
                n_eff, w_eff = _eval_pava_block_stats(bmin, bmax, b_n, b_w, q_s)
                p_beta = (w_eff + beta_prior_strength) / (n_eff + 2.0 * beta_prior_strength)
                p_va = float(p_va_te[pos_i])
                oof_cal[orig_i] = _clip_prob(min(p_va, p_beta), 1e-4)
        else:
            oof_cal[te_idx] = np.clip(p_lt_te, 0.01, 0.99)

    eval_p = oof_cal[oof_eval_mask] if np.any(oof_eval_mask) else oof_cal
    eval_y = y_arr[oof_eval_mask] if np.any(oof_eval_mask) else y_arr
    oof_summary = compute_calibration_summary(eval_p.tolist(), eval_y.tolist())
    lock_policy = _evaluate_tier_lock_policy(
        raw_summary,
        oof_summary,
        beta_prior_strength=beta_prior_strength,
        tier_tolerance=tier_tolerance,
        max_tier_gap=max_tier_gap,
    )

    # Full-fit deployment curve
    full_lt = LogitTempCalibrator()
    full_fit = full_lt.fit(p_arr, y_arr)
    p_lt_full = np.asarray(full_lt.predict_proba(p_arr), dtype=np.float64)
    bmin_f, bmax_f, bval_f, b_n_f, b_w_f = _pava_with_block_counts(
        p_lt_full.tolist(), y_arr.tolist()
    )

    fold_ids_full: list[int] | None = None
    full_blocks = np.array_split(idx_all, min(5, max(2, n // 4)))
    if len(full_blocks) >= 2 and all(blk.size >= 3 for blk in full_blocks):
        fold_ids_full = []
        for f_k, blk in enumerate(full_blocks):
            fold_ids_full.extend([f_k] * int(blk.size))

    grid_lt = [float(full_lt.predict_proba(g)) for g in _GRID_POINTS]
    va_grid = bk579_inductive_and_cross_venn_abers_calibrate(
        p_lt_full.tolist(),
        y_arr.tolist(),
        grid_lt,
        fold_ids=fold_ids_full,
    )

    curve: list[dict[str, float]] = []
    running_max_cal = 0.0
    for idx_g, g in enumerate(_GRID_POINTS):
        q_lt = grid_lt[idx_g]
        n_eff, w_eff = _eval_pava_block_stats(bmin_f, bmax_f, b_n_f, b_w_f, q_lt)
        p_pava = w_eff / max(1.0, n_eff) if n_eff > 0 else 0.5
        p_beta = (w_eff + beta_prior_strength) / (n_eff + 2.0 * beta_prior_strength)
        p0_g = float(va_grid["p0_lower"][idx_g])
        p1_g = float(va_grid["p1_upper"][idx_g])
        p_va_g = float(va_grid["p_calibrated"][idx_g])
        cal_g = _clip_prob(min(p_va_g, p_beta), 1e-4)
        # Preserve strict monotonicity across grid
        if cal_g < running_max_cal:
            cal_g = running_max_cal
        else:
            running_max_cal = cal_g
        curve.append({
            "raw_prob": round(float(g), 4),
            "p_logit": round(float(q_lt), 6),
            "p_pava": round(float(_clip_prob(p_pava, 1e-4)), 6),
            "p0_lower": round(float(_clip_prob(p0_g, 1e-4)), 6),
            "p1_upper": round(float(_clip_prob(p1_g, 1e-4)), 6),
            "p_va": round(float(_clip_prob(p_va_g, 1e-4)), 6),
            "p_beta_shrunk": round(float(_clip_prob(p_beta, 1e-4)), 6),
            "calibrated_p": round(float(cal_g), 6),
        })

    return {
        "n_samples": n,
        "insufficient_stratum_samples": False,
        "logit_temp": {
            "a_m": round(float(full_fit.a_m), 6),
            "b_m": round(float(full_fit.b_m), 6),
            "lambda_ridge": float(full_fit.lambda_ridge),
            "converged": bool(full_fit.converged),
        },
        "raw_metrics": raw_summary,
        "oof_metrics": oof_summary,
        "lock_policy": lock_policy,
        "calibration_curve": curve,
    }


def _interp_curve(curve: Sequence[Mapping[str, Any]], raw_prob: float) -> tuple[float, float, float]:
    """Linearly interpolate (calibrated_p, p0_lower, p1_upper) from a monotone grid curve."""
    if not curve:
        p_c = _clip_prob(raw_prob, 1e-4)
        return p_c, p_c, p_c
    x = _clip_prob(float(raw_prob), 1e-4)
    if x <= float(curve[0]["raw_prob"]):
        row0 = curve[0]
        return float(row0["calibrated_p"]), float(row0["p0_lower"]), float(row0["p1_upper"])
    if x >= float(curve[-1]["raw_prob"]):
        row_last = curve[-1]
        return float(row_last["calibrated_p"]), float(row_last["p0_lower"]), float(row_last["p1_upper"])
    for idx in range(len(curve) - 1):
        x0 = float(curve[idx]["raw_prob"])
        x1 = float(curve[idx + 1]["raw_prob"])
        if x0 <= x <= x1:
            span = x1 - x0
            frac = 0.0 if span <= 1e-12 else (x - x0) / span
            cal = (1.0 - frac) * float(curve[idx]["calibrated_p"]) + frac * float(curve[idx + 1]["calibrated_p"])
            p0 = (1.0 - frac) * float(curve[idx]["p0_lower"]) + frac * float(curve[idx + 1]["p0_lower"])
            p1 = (1.0 - frac) * float(curve[idx]["p1_upper"]) + frac * float(curve[idx + 1]["p1_upper"])
            return float(cal), float(p0), float(p1)
    row_last = curve[-1]
    return float(row_last["calibrated_p"]), float(row_last["p0_lower"]), float(row_last["p1_upper"])


def fit_stratified_confidence_lock_model(
    records: Sequence[Mapping[str, Any]],
    *,
    n_folds: int = 5,
    beta_prior_strength: float = BETA_PRIOR_STRENGTH_PER_SIDE,
    tier_tolerance: float = DEFAULT_TIER_TOLERANCE,
    max_tier_gap: float = DEFAULT_MAX_TIER_GAP,
) -> dict[str, Any]:
    """Fit stratified walk-forward confidence lock models across all canonical market families.

    Each input record must provide ``p`` (or ``raw_prob`` / ``model_prob``),
    ``y`` (0/1), and optionally ``market_family`` (or ``pick_type`` / ``market``).
    """
    grouped: dict[str, list[tuple[float, float]]] = {fam: [] for fam in CANONICAL_MARKET_FAMILIES}
    for rec in records:
        raw_val = rec.get("p")
        if raw_val is None:
            raw_val = rec.get("raw_prob")
        if raw_val is None:
            raw_val = rec.get("model_prob")
        y_val = rec.get("y")
        if raw_val is None or y_val is None:
            continue
        p_f = float(raw_val)
        y_f = 1.0 if float(y_val) >= 0.5 else 0.0
        if not math.isfinite(p_f):
            continue
        p_f = _clip_prob(p_f, 1e-4)
        fam = normalize_market_family(
            str(rec.get("market_family") or rec.get("pick_type") or rec.get("market") or "GLOBAL")
        )
        if fam != "GLOBAL":
            grouped[fam].append((p_f, y_f))
        grouped["GLOBAL"].append((p_f, y_f))

    strata_models: dict[str, Any] = {}
    for fam in CANONICAL_MARKET_FAMILIES:
        pts = grouped[fam]
        if fam == "GLOBAL" and pts:
            matching_fam = next(
                (
                    other
                    for other in ("MONEYLINE", "SPREAD", "TOTAL", "PROP")
                    if len(grouped[other]) == len(pts) and other in strata_models
                ),
                None,
            )
            if matching_fam is not None:
                strata_models["GLOBAL"] = strata_models[matching_fam]
                continue
        ps = [pt[0] for pt in pts]
        ys = [pt[1] for pt in pts]
        strata_models[fam] = _fit_single_stratum(
            ps,
            ys,
            n_folds=n_folds,
            beta_prior_strength=beta_prior_strength,
            tier_tolerance=tier_tolerance,
            max_tier_gap=max_tier_gap,
        )

    return {
        "schema": "gse_confidence_tier_lock_model_v1",
        "canonical_market_families": list(CANONICAL_MARKET_FAMILIES),
        "confidence_tiers": [
            {"tier": lbl, "min_score": lo, "max_score": hi, "min_support": MIN_SUPPORT_BY_TIER[lbl]}
            for lbl, lo, hi in CONFIDENCE_TIERS
        ],
        "strata": strata_models,
    }


def calibrate_confidence_from_model(
    raw_prob: float,
    market_family: str | None,
    model_payload: Mapping[str, Any] | None,
    *,
    hard_ceiling: int = 99,
    source: str = "ledger_model",
) -> CalibratedConfidenceDecision:
    """Map raw probability & market family to locked calibrated confidence using fitted strata."""
    p_in = _clip_prob(float(raw_prob), 1e-4)
    fam = normalize_market_family(market_family)
    ceil = max(50, min(99, int(hard_ceiling)))

    strata = (model_payload or {}).get("strata") if isinstance(model_payload, Mapping) else None
    if not isinstance(strata, Mapping) or not strata:
        # Safe deterministic conservative fallback when ledger artifact is absent
        p_shrink = float(sigmoid(-0.22 + 0.78 * float(logit(p_in))))
        cap = min(ceil, DEFAULT_FALLBACK_MAX_CONFIDENCE)
        raw_score = int(round(p_shrink * 100.0))
        locked = max(50, min(cap, raw_score))
        status = "CAPPED_SAMPLE_SUPPORT" if raw_score > cap or int(round(p_in * 100.0)) > cap else "LOCKED_CALIBRATED"
        return CalibratedConfidenceDecision(
            raw_prob=round(p_in, 6),
            market_family=fam,
            calibrated_p=round(p_shrink, 6),
            p0_lower=round(max(0.01, p_shrink - 0.04), 6),
            p1_upper=round(min(0.99, p_shrink + 0.04), 6),
            locked_confidence_score=locked,
            confidence_str=f"{locked}/100",
            confidence_tier=assign_confidence_tier(locked),
            max_allowed_confidence=cap,
            drift_lock_status=status,
            source="deterministic_prior_fallback",
        )

    stratum = strata.get(fam)
    used_fam = fam
    if not isinstance(stratum, Mapping) or stratum.get("insufficient_stratum_samples") is True:
        stratum = strata.get("GLOBAL")
        used_fam = "GLOBAL"
    if not isinstance(stratum, Mapping):
        return calibrate_confidence_from_model(p_in, fam, None, hard_ceiling=ceil)

    curve = stratum.get("calibration_curve") or []
    cal_p, p0_low, p1_high = _interp_curve(curve, p_in)
    lock_pol = stratum.get("lock_policy") or {}
    stratum_cap = int(lock_pol.get("max_allowed_confidence") or 54)
    effective_cap = max(50, min(ceil, stratum_cap))

    unclipped_score = int(round(cal_p * 100.0))
    raw_score = int(round(p_in * 100.0))
    locked_score = max(50, min(effective_cap, unclipped_score))

    stratum_status = str(lock_pol.get("drift_lock_status") or "LOCKED_CALIBRATED")
    if unclipped_score > effective_cap:
        drift_status = "CAPPED_SAMPLE_SUPPORT" if stratum_status == "LOCKED_CALIBRATED" else stratum_status
    elif stratum_status != "LOCKED_CALIBRATED" and raw_score > locked_score + 2:
        drift_status = stratum_status
    else:
        drift_status = stratum_status

    return CalibratedConfidenceDecision(
        raw_prob=round(p_in, 6),
        market_family=fam,
        calibrated_p=round(cal_p, 6),
        p0_lower=round(p0_low, 6),
        p1_upper=round(p1_high, 6),
        locked_confidence_score=locked_score,
        confidence_str=f"{locked_score}/100",
        confidence_tier=assign_confidence_tier(locked_score),
        max_allowed_confidence=effective_cap,
        drift_lock_status=drift_status,
        source=f"{source}:{used_fam}",
    )


def load_and_calibrate_confidence(
    raw_prob: float,
    market_family: str | None = "PROP",
    ledger_path: Path | str | None = None,
    *,
    hard_ceiling: int = 99,
) -> CalibratedConfidenceDecision:
    """Load persisted confidence-tier lock ledger and calibrate `raw_prob` safely.

    Falls back deterministically to conservative LogitTemp prior shrinkage capped at
    ``DEFAULT_FALLBACK_MAX_CONFIDENCE`` (64/100) if the ledger file is absent or malformed.
    """
    target_path = Path(ledger_path) if ledger_path is not None else DEFAULT_CONFIDENCE_TIER_LEDGER_PATH
    model_payload: dict[str, Any] | None = None
    if target_path.is_file():
        try:
            loaded = json.loads(target_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                model_payload = loaded.get("primary_model") if "primary_model" in loaded else loaded
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Failed to load confidence tier ledger %s: %s", target_path, exc)
            model_payload = None

    return calibrate_confidence_from_model(
        raw_prob,
        market_family,
        model_payload,
        hard_ceiling=hard_ceiling,
        source=target_path.name if model_payload else "deterministic_prior_fallback",
    )
