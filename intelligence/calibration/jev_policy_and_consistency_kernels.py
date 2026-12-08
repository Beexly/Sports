"""JEV Typed Decision Measurement, Policy-Aware Calibration, Prior-Shift & Arbitrage Kernels.

Compiled cleanly under INGEST-AND-LEARN from 2026 arXiv calibration & System-1 literature:
  - arXiv:2612.07552: When Can You Trust a Jev Probability? (allowed mass Z, leakage L=1-Z,
    lineage key, Prop 2 population calibration, PPI + BH-FDR, Brier-in-policy hazard).
  - arXiv:2609.37647 & arXiv:2609.30186: System-1 Choice/Noul bounds, Program Control
    repeat/step BREAK guards, explicit 1-step state consequences.
  - arXiv:2508.15050: Over-Reasoning calibration degradation & <=192 token thinking ceiling.
  - arXiv:2610.02267 & arXiv:2610.17309: Policy-aware route-stratified calibration,
    Best-of-N shrinkage, and independent per-route 95% Clopper-Pearson certification.
  - arXiv:2412.18544: Logical consistency LMSR arbitrage (V_Neg, V_Cond, V_Paraphrase)
    and frequentist diagnostics (strictly abstention/audit only, zero Goodhart patching).
  - arXiv:2611.31875 & arXiv:2611.11480: Bayes prior-shift rescaling before clipped Platt
    logit scaling + rare-event threshold decoupling (INGEST-AND-LEARN domain transfer).
  - arXiv:2611.37474, arXiv:2610.24692, arXiv:2610.35721 & arXiv:2611.03371:
    Coarse-to-fine permutation readout and decoupled INSUFFICIENT_EVIDENCE checks.
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union

import numpy as np
from scipy.stats import beta as sp_beta


def _logit_clip(p: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    c = np.clip(p, eps, 1.0 - eps)
    return np.log(c / (1.0 - c))


def _sigmoid_arr(x: np.ndarray) -> np.ndarray:
    x_clip = np.clip(x, -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-x_clip))


def _pava_isotonic(scores: np.ndarray, targets: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Pool Adjacent Violators monotone increasing step calibration."""
    order = np.argsort(scores, kind="mergesort")
    x_sorted = scores[order]
    y_sorted = targets[order]
    blocks: List[List[float]] = [[float(y), 1.0, float(x), float(x)] for x, y in zip(x_sorted, y_sorted)]
    i = 0
    while i < len(blocks) - 1:
        mean_i = blocks[i][0] / blocks[i][1]
        mean_next = blocks[i + 1][0] / blocks[i + 1][1]
        if mean_i > mean_next + 1e-12:
            blocks[i][0] += blocks[i + 1][0]
            blocks[i][1] += blocks[i + 1][1]
            blocks[i][3] = blocks[i + 1][3]
            blocks.pop(i + 1)
            if i > 0:
                i -= 1
        else:
            i += 1
    thresholds = np.array([b[3] for b in blocks], dtype=np.float64)
    values = np.array([min(1.0, max(0.0, b[0] / b[1])) for b in blocks], dtype=np.float64)
    return thresholds, values


def _apply_pava_map(x: np.ndarray, thresholds: np.ndarray, values: np.ndarray) -> np.ndarray:
    idx = np.searchsorted(thresholds, x, side="left")
    idx = np.clip(idx, 0, len(values) - 1)
    return values[idx]


def compute_restricted_readout_diagnostics(
    allowed_logits_or_probs: Sequence[float],
    answer_keys: Sequence[str],
    lineage_meta: Mapping[str, Any],
    *,
    from_logits: bool = False,
    total_vocab_allowed_mass: Optional[float] = None,
    temperature: float = 1.0,
    max_leakage: float = 0.25,
    eps: float = 1e-6,
) -> Dict[str, Any]:
    """Compute arXiv:2612.07552 restricted-readout mass Z, leakage L, s(q), max q, and SHA-256 lineage key."""
    arr = np.asarray(allowed_logits_or_probs, dtype=np.float64)
    if arr.ndim != 1 or len(arr) < 2 or len(arr) != len(answer_keys):
        raise ValueError("allowed_logits_or_probs and answer_keys must be non-empty 1D sequences of equal length >= 2")
    if not np.all(np.isfinite(arr)):
        raise ValueError("Non-finite values in JEV readout vector")
    temp = max(float(temperature), 1e-6)

    if from_logits:
        scaled = arr / temp
        shifted = scaled - np.max(scaled)
        exp_z = np.exp(shifted)
        q = exp_z / np.sum(exp_z)
        raw_mass = float(total_vocab_allowed_mass) if total_vocab_allowed_mass is not None else 1.0
    else:
        if np.any(arr < 0.0):
            raise ValueError("Probability inputs must be non-negative")
        raw_sum = float(np.sum(arr))
        raw_mass = float(total_vocab_allowed_mass) if total_vocab_allowed_mass is not None else min(1.0, max(0.0, raw_sum))
        clipped = np.clip(arr, eps, 1.0)
        q = clipped / np.sum(clipped)

    z_mass = min(1.0, max(0.0, raw_mass))
    leakage = max(0.0, 1.0 - z_mass)
    q = np.clip(q, eps, 1.0 - eps)
    q = q / np.sum(q)

    k_len = len(q)
    best_idx = int(np.argmax(q))
    recomputed_conf = float(q[best_idx])
    ordered_expected_level = float(np.dot(np.arange(k_len, dtype=np.float64), q))
    ordered_unit = ordered_expected_level / float(k_len - 1)

    canonical_lineage = {
        "model_id": str(lineage_meta.get("model_id", "unknown")),
        "template_hash": str(lineage_meta.get("template_hash", "")),
        "answer_keys": [str(k) for k in answer_keys],
        "temperature": round(temp, 6),
        "from_logits": bool(from_logits),
    }
    lineage_key = hashlib.sha256(
        json.dumps(canonical_lineage, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()[:24]

    return {
        "answer_keys": [str(k) for k in answer_keys],
        "normalized_probs": q.tolist(),
        "predicted_key": str(answer_keys[best_idx]),
        "recomputed_confidence": recomputed_conf,
        "allowed_mass_Z": z_mass,
        "leakage_mass_L": leakage,
        "high_leakage_flag": bool(leakage > float(max_leakage)),
        "ordered_expected_level": ordered_expected_level,
        "ordered_unit_score": ordered_unit,
        "lineage_key": lineage_key,
    }


def apply_prior_shift_and_clipped_platt(
    probs: Union[float, Sequence[float], np.ndarray],
    train_sample_prior: Union[float, Sequence[float], np.ndarray],
    target_prior: Union[float, Sequence[float], np.ndarray],
    *,
    logit_shift: float = 0.0,
    inv_temp: float = 1.0,
    utility_breakeven_cutoff: Optional[float] = None,
    eps: float = 1e-6,
) -> Dict[str, Any]:
    """Apply arXiv:2611.31875 Bayes prior-shift correction + arXiv:2611.11480 clipped Platt scaling."""
    b_scale = float(inv_temp)
    if not math.isfinite(b_scale) or b_scale <= 0.0:
        raise ValueError("inv_temp must be positive and finite")
    a_shift = float(logit_shift)
    if not math.isfinite(a_shift):
        raise ValueError("logit_shift must be finite")

    p_arr = np.asarray(probs, dtype=np.float64)
    is_scalar = p_arr.ndim == 0
    if is_scalar:
        p_arr = p_arr[np.newaxis]

    if p_arr.ndim == 1:
        pi_t = float(target_prior)  # type: ignore[arg-type]
        pi_s = float(train_sample_prior)  # type: ignore[arg-type]
        if not (0.0 < pi_t < 1.0 and 0.0 < pi_s < 1.0):
            raise ValueError("Binary priors must lie strictly in (0, 1)")
        p_c = np.clip(p_arr, eps, 1.0 - eps)
        lr_prior = (pi_t / pi_s) * ((1.0 - pi_s) / (1.0 - pi_t))
        num = p_c * (pi_t / pi_s)
        den = num + (1.0 - p_c) * ((1.0 - pi_t) / (1.0 - pi_s))
        p_shifted = np.clip(num / np.maximum(den, 1e-12), eps, 1.0 - eps)
        logits_corr = _logit_clip(p_shifted, eps=eps)
        p_cal = _sigmoid_arr(a_shift + b_scale * logits_corr)
        naive_cutoff_collapse = bool(abs(pi_t - pi_s) >= 0.15 and utility_breakeven_cutoff is None)
        out_probs = float(p_cal[0]) if is_scalar else p_cal.tolist()
        shifted_out = float(p_shifted[0]) if is_scalar else p_shifted.tolist()
        return {
            "mode": "binary",
            "prior_corrected_probs": shifted_out,
            "calibrated_probs": out_probs,
            "prior_odds_multiplier": float(lr_prior),
            "utility_breakeven_cutoff": float(utility_breakeven_cutoff) if utility_breakeven_cutoff is not None else None,
            "naive_half_cutoff_warning": naive_cutoff_collapse,
        }

    if p_arr.ndim == 2:
        k_cls = p_arr.shape[1]
        q_train = np.asarray(train_sample_prior, dtype=np.float64)
        pi_target = np.asarray(target_prior, dtype=np.float64)
        if q_train.shape != (k_cls,) or pi_target.shape != (k_cls,):
            raise ValueError(f"Multiclass priors must have shape ({k_cls},)")
        if np.any(q_train <= 0.0) or np.any(pi_target <= 0.0):
            raise ValueError("Multiclass prior entries must be positive")
        p_c = np.clip(p_arr, eps, 1.0)
        ratio = pi_target / q_train
        weighted = p_c * ratio[np.newaxis, :]
        p_shifted = np.clip(weighted / np.sum(weighted, axis=1, keepdims=True), eps, 1.0)
        powered = p_shifted ** b_scale
        p_cal = powered / np.sum(powered, axis=1, keepdims=True)
        return {
            "mode": "multiclass",
            "prior_corrected_probs": p_shifted.tolist(),
            "calibrated_probs": p_cal.tolist(),
            "prior_ratio_vector": ratio.tolist(),
            "utility_breakeven_cutoff": float(utility_breakeven_cutoff) if utility_breakeven_cutoff is not None else None,
            "naive_half_cutoff_warning": False,
        }

    raise ValueError("probs must be scalar, 1D binary, or 2D multiclass array")


def fit_and_eval_policy_aware_calibrator(
    raw_confs: Sequence[float],
    outcomes: Sequence[int],
    route_ids: Sequence[str],
    *,
    candidate_counts: Optional[Sequence[int]] = None,
    mean_cand_scores: Optional[Sequence[float]] = None,
    alpha: float = 0.05,
    n_quantile_strata: int = 3,
    min_stratum_samples: int = 10,
) -> Dict[str, Any]:
    """Fit arXiv:2610.17309 policy-stratified PAVA calibrator + per-route 95% Clopper-Pearson gate."""
    confs = np.asarray(raw_confs, dtype=np.float64)
    y = np.asarray(outcomes, dtype=np.float64)
    routes = [str(r) for r in route_ids]
    n = len(confs)
    if n < 2 or len(y) != n or len(routes) != n:
        raise ValueError("raw_confs, outcomes, and route_ids must have identical length >= 2")
    if not np.all((y == 0.0) | (y == 1.0)):
        raise ValueError("outcomes must be strictly 0/1")
    alpha_f = float(alpha)
    if not (0.0 < alpha_f < 1.0):
        raise ValueError("alpha must lie in (0, 1)")

    # Optional Best-of-N shrinkage adjustment before per-route PAVA
    adj_scores = np.clip(confs, 1e-6, 1.0 - 1e-6).copy()
    if candidate_counts is not None:
        n_cand = np.maximum(1.0, np.asarray(candidate_counts, dtype=np.float64))
        if len(n_cand) != n:
            raise ValueError("candidate_counts length mismatch")
        if mean_cand_scores is not None:
            m_scores = np.asarray(mean_cand_scores, dtype=np.float64)
            if len(m_scores) != n:
                raise ValueError("mean_cand_scores length mismatch")
            gap = np.maximum(0.0, adj_scores - m_scores)
            # Penetrate Best-of-N winner's curse optimistically scaling with log(N)
            adj_scores = _sigmoid_arr(_logit_clip(adj_scores) - 0.15 * np.log(n_cand) - 0.25 * gap)

    calibrated = np.empty(n, dtype=np.float64)
    route_summaries: Dict[str, Dict[str, Any]] = {}

    for r_id in sorted(set(routes)):
        mask = np.array([r == r_id for r in routes], dtype=bool)
        idx_r = np.flatnonzero(mask)
        x_r = adj_scores[idx_r]
        y_r = y[idx_r]
        k_strata = min(max(1, int(n_quantile_strata)), max(1, len(idx_r) // max(1, min_stratum_samples)))
        if k_strata <= 1:
            t_map, v_map = _pava_isotonic(x_r, y_r)
            cal_r = _apply_pava_map(x_r, t_map, v_map)
        else:
            q_edges = np.quantile(x_r, np.linspace(0.0, 1.0, k_strata + 1))
            cal_r = np.empty_like(x_r)
            for b in range(k_strata):
                if b < k_strata - 1:
                    s_mask = (x_r >= q_edges[b]) & (x_r < q_edges[b + 1])
                else:
                    s_mask = x_r >= q_edges[b]
                if np.sum(s_mask) >= 3:
                    t_s, v_s = _pava_isotonic(x_r[s_mask], y_r[s_mask])
                    cal_r[s_mask] = _apply_pava_map(x_r[s_mask], t_s, v_s)
                elif np.any(s_mask):
                    t_all, v_all = _pava_isotonic(x_r, y_r)
                    cal_r[s_mask] = _apply_pava_map(x_r[s_mask], t_all, v_all)
        calibrated[idx_r] = cal_r

        # Per-route fixed-sequence exact Clopper-Pearson upper error bound certification
        cand_cuts = np.unique(np.round(cal_r, 4))[::-1]
        certified_thr: Optional[float] = None
        last_safe_err_ub: Optional[float] = None
        for thr in cand_cuts:
            sel = cal_r >= thr
            m_sel = int(np.sum(sel))
            if m_sel < 5:
                continue
            errors_sel = int(np.sum(1.0 - y_r[sel]))
            # One-sided exact (1 - alpha) Clopper-Pearson upper bound on P(error | accepted)
            err_ub = 1.0 if errors_sel == m_sel else float(sp_beta.ppf(1.0 - alpha_f, errors_sel + 1, m_sel - errors_sel))
            if err_ub <= alpha_f:
                certified_thr = float(thr)
                last_safe_err_ub = err_ub
            else:
                break

        route_brier = float(np.mean((cal_r - y_r) ** 2))
        signed_gap = float(np.mean(cal_r) - np.mean(y_r))
        route_summaries[r_id] = {
            "count": int(len(idx_r)),
            "empirical_acc": float(np.mean(y_r)),
            "mean_raw_conf": float(np.mean(confs[idx_r])),
            "mean_cal_conf": float(np.mean(cal_r)),
            "signed_gap": round(signed_gap, 5),
            "route_brier": round(route_brier, 5),
            "certified_threshold": certified_thr,
            "clopper_pearson_err_ub": round(last_safe_err_ub, 5) if last_safe_err_ub is not None else None,
            "route_certified": certified_thr is not None,
        }

    return {
        "alpha": alpha_f,
        "calibrated_confs": calibrated.tolist(),
        "overall_brier_before": round(float(np.mean((confs - y) ** 2)), 5),
        "overall_brier_after": round(float(np.mean((calibrated - y) ** 2)), 5),
        "route_summaries": route_summaries,
        "all_routes_certified": all(v["route_certified"] for v in route_summaries.values()),
    }


def audit_logical_consistency_arbitrage(
    events: Mapping[str, float],
    *,
    gamma: float = 2.58,
    sigma: float = 0.05,
    beta_min: float = 1e-3,
    arb_tol: float = 0.01,
) -> Dict[str, Any]:
    """Audit arXiv:2412.18544 LMSR arbitrage & frequentist consistency across SGP/conditional events.

    Diagnostic/PASS-gate ONLY: respects Goodhart invariance by never rewriting input probabilities.
    """
    eps = 1e-6
    clipped = {k: min(max(float(v), eps), 1.0 - eps) for k, v in events.items() if v is not None}
    lmsr: Dict[str, float] = {}
    freq_z: Dict[str, float] = {}
    violations: List[str] = []
    z_thresh = float(gamma) * float(sigma)

    if "p" in clipped and "not_p" in clipped:
        p, np_ = clipped["p"], clipped["not_p"]
        bhat = math.sqrt(p * (1.0 - np_)) + math.sqrt((1.0 - p) * np_)
        v_neg = max(0.0, -2.0 * math.log(min(1.0, max(1e-12, bhat))))
        z_neg = abs(p + np_ - 1.0) / math.sqrt(p * (1.0 - p) + np_ * (1.0 - np_) + beta_min)
        lmsr["Negation"] = round(v_neg, 6)
        freq_z["Negation"] = round(z_neg, 6)
        if v_neg >= arb_tol or z_neg > z_thresh:
            violations.append(f"NEGATION_ARBITRAGE:V={v_neg:.4f},z={z_neg:.3f}")

    if "p" in clipped and "paraphrase_p" in clipped:
        p, pq = clipped["p"], clipped["paraphrase_p"]
        bhat = math.sqrt(p * pq) + math.sqrt((1.0 - p) * (1.0 - pq))
        v_par = max(0.0, -2.0 * math.log(min(1.0, max(1e-12, bhat))))
        lmsr["Paraphrase"] = round(v_par, 6)
        if v_par >= arb_tol:
            violations.append(f"PARAPHRASE_ARBITRAGE:V={v_par:.4f}")

    if "p" in clipped and "q_given_p" in clipped and "p_and_q" in clipped:
        a_p, b_gp, c_pq = clipped["p"], clipped["q_given_p"], clipped["p_and_q"]
        prod_ab = min(max(a_p * b_gp, eps), 1.0 - eps)
        bhat = math.sqrt(prod_ab * c_pq) + math.sqrt((1.0 - prod_ab) * (1.0 - c_pq))
        v_cond = max(0.0, -2.0 * math.log(min(1.0, max(1e-12, bhat))))
        var_term = prod_ab * (a_p * (1.0 - b_gp) + b_gp * (1.0 - a_p)) + c_pq * (1.0 - c_pq) + beta_min
        z_cond = abs(prod_ab - c_pq) / math.sqrt(var_term)
        lmsr["Cond"] = round(v_cond, 6)
        freq_z["Cond"] = round(z_cond, 6)
        if v_cond >= arb_tol or z_cond > z_thresh:
            violations.append(f"COND_ARBITRAGE:V={v_cond:.4f},z={z_cond:.3f}")

    if "p" in clipped and "q" in clipped and "p_and_q" in clipped:
        p, q, pq = clipped["p"], clipped["q"], clipped["p_and_q"]
        lo_and = max(0.0, p + q - 1.0)
        hi_and = min(p, q)
        if pq < lo_and - 1e-4 or pq > hi_and + 1e-4:
            violations.append(f"FRECHET_AND_BOUNDS:{pq:.4f}_not_in_[{lo_and:.4f},{hi_and:.4f}]")

    if "p" in clipped and "p_given_q" in clipped and "p_given_not_q" in clipped and "q" in clipped:
        a, b, c, d = clipped["p"], clipped["p_given_q"], clipped["p_given_not_q"], clipped["q"]
        rhs = b * d + c * (1.0 - d)
        var_ee = a * (1.0 - a) + (d ** 2) * b * (1.0 - b) + ((1.0 - d) ** 2) * c * (1.0 - c) + ((b - c) ** 2) * d * (1.0 - d) + beta_min
        z_ee = abs(rhs - a) / math.sqrt(var_ee)
        freq_z["ExpEvidence"] = round(z_ee, 6)
        if z_ee > z_thresh:
            violations.append(f"EXP_EVIDENCE_ARBITRAGE:z={z_ee:.3f}")

    max_v = max(lmsr.values()) if lmsr else 0.0
    max_z = max(freq_z.values()) if freq_z else 0.0
    return {
        "arbitrage_pass": len(violations) == 0,
        "lmsr_violations": lmsr,
        "frequentist_z_scores": freq_z,
        "z_threshold": round(z_thresh, 4),
        "max_lmsr_violation": round(max_v, 6),
        "max_freq_z": round(max_z, 6),
        "violations": violations,
        "goodhart_safe_no_posthoc_rewrite": True,
    }


def debiased_prevalence_ppi(
    pred_probs: Sequence[float],
    *,
    labeled_preds: Optional[Sequence[float]] = None,
    labeled_outcomes: Optional[Sequence[float]] = None,
    pvalues: Optional[Sequence[float]] = None,
    fdr_alpha: float = 0.05,
) -> Dict[str, Any]:
    """Compute arXiv:2612.07552 PPI debiased prevalence estimate + Benjamini-Hochberg FDR control."""
    p_unlab = np.asarray(pred_probs, dtype=np.float64)
    if len(p_unlab) == 0:
        raise ValueError("pred_probs must be non-empty")
    naive_mean = float(np.mean(p_unlab))
    rectifier = 0.0
    ppi_mean = naive_mean
    if labeled_preds is not None and labeled_outcomes is not None:
        lp = np.asarray(labeled_preds, dtype=np.float64)
        ly = np.asarray(labeled_outcomes, dtype=np.float64)
        if len(lp) != len(ly) or len(lp) == 0:
            raise ValueError("labeled_preds and labeled_outcomes must have equal non-zero length")
        rectifier = float(np.mean(lp - ly))
        ppi_mean = float(min(1.0, max(0.0, naive_mean - rectifier)))

    out: Dict[str, Any] = {
        "naive_prevalence": round(naive_mean, 6),
        "ppi_rectifier": round(rectifier, 6),
        "ppi_debiased_prevalence": round(ppi_mean, 6),
    }

    if pvalues is not None and len(pvalues) > 0:
        pv = np.clip(np.asarray(pvalues, dtype=np.float64), 0.0, 1.0)
        m = len(pv)
        order = np.argsort(pv)
        sorted_p = pv[order]
        bh_raw = sorted_p * m / np.arange(1, m + 1, dtype=np.float64)
        q_sorted = np.minimum.accumulate(bh_raw[::-1])[::-1]
        q_vals = np.empty(m, dtype=np.float64)
        q_vals[order] = np.clip(q_sorted, 0.0, 1.0)
        rejected = (q_vals <= float(fdr_alpha)).tolist()
        out["bh_qvalues"] = [round(float(q), 6) for q in q_vals]
        out["bh_rejected"] = rejected
        out["bh_rejected_count"] = int(sum(1 for r in rejected if r))

    return out


def evaluate_snap_loop_and_evidence_gate(
    action_history: Sequence[str],
    current_state_hash: str,
    *,
    state_hash_history: Optional[Sequence[str]] = None,
    max_repeat: int = 2,
    max_subgoal_steps: int = 12,
    evidence_noul_p_insufficient: Optional[float] = None,
    insufficiency_cutoff: float = 0.5,
    reasoning_tokens_used: int = 0,
    max_reasoning_tokens: int = 192,
) -> Dict[str, Any]:
    """Deterministic Program Control guard for Stage-3 JEV simulation & evidence-insufficiency triage."""
    reasons: List[str] = []
    history = [str(s) for s in (state_hash_history or ())]

    consecutive_repeats = 0
    for prev_hash in reversed(history):
        if prev_hash == str(current_state_hash):
            consecutive_repeats += 1
        else:
            break
    if consecutive_repeats >= int(max_repeat):
        reasons.append(f"BREAK_REPEAT_LOOP:{consecutive_repeats}>={max_repeat}")

    if len(action_history) >= int(max_subgoal_steps):
        reasons.append(f"BREAK_STEP_BUDGET:{len(action_history)}>={max_subgoal_steps}")

    if int(reasoning_tokens_used) > int(max_reasoning_tokens):
        reasons.append(f"BREAK_OVER_REASONING:{reasoning_tokens_used}>{max_reasoning_tokens}")

    insufficient_evidence = False
    if evidence_noul_p_insufficient is not None:
        p_insuff = float(evidence_noul_p_insufficient)
        if not math.isfinite(p_insuff) or not (0.0 <= p_insuff <= 1.0):
            raise ValueError("evidence_noul_p_insufficient must lie in [0, 1]")
        if p_insuff >= float(insufficiency_cutoff):
            insufficient_evidence = True
            reasons.append(f"INSUFFICIENT_EVIDENCE_PASS:{p_insuff:.3f}>={insufficiency_cutoff:.3f}")

    return {
        "allow_continue": len(reasons) == 0,
        "action": "INSUFFICIENT_EVIDENCE" if insufficient_evidence else ("BREAK" if reasons else "CONTINUE"),
        "reasons": reasons,
        "consecutive_state_repeats": int(consecutive_repeats),
        "steps_taken": int(len(action_history)),
        "reasoning_tokens_used": int(reasoning_tokens_used),
    }


def coarse_to_fine_permutation_readout(
    score_options_fn: Callable[[Any, Sequence[str]], Sequence[float]],
    state: Any,
    options: Sequence[str],
    *,
    num_orders_small: int = 3,
    screen_orders: int = 2,
    shortlist_k: int = 20,
    rescore_orders: int = 5,
    residual_mass: float = 0.01,
) -> Dict[str, Any]:
    """Run arXiv:2611.37474 JAMS permutation-averaged & coarse-to-fine decision readout."""
    opts = [str(o) for o in options]
    k_total = len(opts)
    if k_total < 2:
        raise ValueError("At least 2 options are required")

    def _run_orders(sub_opts: Sequence[str], n_ord: int) -> Tuple[np.ndarray, float]:
        m = len(sub_opts)
        accum = np.zeros(m, dtype=np.float64)
        per_order_max = []
        idx_map = {opt: i for i, opt in enumerate(sub_opts)}
        for o_idx in range(max(1, n_ord)):
            if o_idx % 2 == 1:
                perm = list(reversed(sub_opts))
            else:
                shift = (o_idx * max(1, m // max(1, n_ord))) % m
                perm = list(sub_opts[shift:]) + list(sub_opts[:shift])
            raw_p = np.asarray(score_options_fn(state, perm), dtype=np.float64)
            if len(raw_p) != m:
                raise ValueError("score_options_fn must return one score per ordered option")
            raw_p = np.clip(raw_p, 1e-9, None)
            raw_p = raw_p / np.sum(raw_p)
            aligned = np.empty(m, dtype=np.float64)
            for p_pos, opt_name in enumerate(perm):
                aligned[idx_map[opt_name]] = raw_p[p_pos]
            accum += aligned
            per_order_max.append(aligned)
        mean_p = accum / float(max(1, n_ord))
        flip_delta = float(np.max(np.max(np.vstack(per_order_max), axis=0) - np.min(np.vstack(per_order_max), axis=0)))
        return mean_p, flip_delta

    if k_total <= int(shortlist_k):
        probs_mean, flip_delta = _run_orders(opts, int(num_orders_small))
        best_i = int(np.argmax(probs_mean))
        return {
            "mode": "direct_permutation_average",
            "options": opts,
            "probs": probs_mean.tolist(),
            "best_option": opts[best_i],
            "max_order_flip_delta": round(flip_delta, 6),
            "shortlist_size": k_total,
        }

    screen_p, _ = _run_orders(opts, int(screen_orders))
    top_indices = np.argsort(-screen_p)[: int(shortlist_k)]
    shortlist = [opts[i] for i in top_indices]
    fine_p, flip_delta = _run_orders(shortlist, int(rescore_orders))

    keep_mass = 1.0 - float(residual_mass)
    pruned_n = k_total - len(shortlist)
    full_probs = np.full(k_total, float(residual_mass) / float(pruned_n), dtype=np.float64)
    for pos, orig_i in enumerate(top_indices):
        full_probs[orig_i] = keep_mass * fine_p[pos]
    best_i = int(np.argmax(full_probs))
    return {
        "mode": "coarse_to_fine_permutation",
        "options": opts,
        "probs": full_probs.tolist(),
        "best_option": opts[best_i],
        "max_order_flip_delta": round(flip_delta, 6),
        "shortlist_size": len(shortlist),
    }


__all__ = [
    "apply_prior_shift_and_clipped_platt",
    "audit_logical_consistency_arbitrage",
    "coarse_to_fine_permutation_readout",
    "compute_restricted_readout_diagnostics",
    "debiased_prevalence_ppi",
    "evaluate_snap_loop_and_evidence_gate",
    "fit_and_eval_policy_aware_calibrator",
]
