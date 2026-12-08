"""
Pillar A: JEV Typed Decision Models, Selective Escalation, Over-Reasoning Penalty & Arbitrage Checks.

Primary arXiv sources wired:
  - 2612.07552v1 (Sifa et al.): When Can You Trust a Jev Probability? (Restricted Readout,
    Proper Scoring Brier Reward vs Correctness-Reward Collapse, Temperature Scaling vs AUROC)
  - 2609.26550v6 (Li et al.): JEV-as-a-Judge: Accept When Confident, Escalate When Unsure
    (Confidence-Threshold Cascade & Two-Order Presentation Symmetry)
  - 2508.15050v1 (Lacombe et al.): Don't Think Twice! Over-Reasoning Impairs Confidence Calibration
  - 2412.18544v2 (Consistency Checks for Language Model Forecasters): Arbitrage Coherence Checks
  - 2506.00723v1 (Paleka et al.): Pitfalls in Evaluating Language Model Forecasters
  - 2609.29769v3 (Rao & Callison-Burch): Decision Models vs LLMs Correlated Error Overlap
  - 2609.23986v1 (Jiang et al.): Jev-Mem System-One Controlled Retrieval Budget & Stopping Gate

GSI Clinical Ring-Fence (AGENTS.md Doctrine #7):
  The four clinical/EEG papers in Bib87 (`2611.31875v1`, `2610.24692v1`, `2610.35721v1`,
  `2612.09244v1`) are strictly ring-fenced for GSI R&D / LEARN_AND_REASON_ONLY and must
  never be loaded into consumer GSE betting or UI pipelines.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from scipy.stats import rankdata

BIB87_PILLAR_A_IDS: Tuple[str, ...] = (
    "2612.07552v1",
    "2609.26550v6",
    "2508.15050v1",
    "2412.18544v2",
    "2506.00723v1",
    "2609.29769v3",
    "2609.23986v1",
)

GSI_CLINICAL_RINGFENCED_IDS: Tuple[str, ...] = (
    "2611.31875v1",
    "2610.24692v1",
    "2610.35721v1",
    "2612.09244v1",
)


def _stable_softmax(x: np.ndarray) -> np.ndarray:
    arr = np.asarray(x, dtype=np.float64)
    shifted = arr - np.max(arr, axis=-1, keepdims=True)
    exps = np.exp(shifted)
    return exps / np.sum(exps, axis=-1, keepdims=True)


def restricted_readout_probabilities(
    logits_vocab: Sequence[float],
    declared_token_indices: Sequence[int],
    temperature: float = 1.0,
) -> Dict[str, Any]:
    """
    2612.07552v1 Definition 1 & Proposition 1 (Restricted Readout):
      - Compute temperature-adjusted unrestricted distribution p_v = softmax(z / T).
      - Partition declared token mass Z = sum_k p_{t_k} and conditional distribution q_j = p_{t_j} / Z.
      - Verify algebraic identity q == softmax(z_S / T).
    """
    z = np.asarray(logits_vocab, dtype=np.float64)
    if z.ndim != 1 or z.size == 0 or not np.all(np.isfinite(z)):
        raise ValueError("logits_vocab must be a non-empty finite 1D sequence")
    if temperature <= 0.0 or not math.isfinite(float(temperature)):
        raise ValueError("temperature must be positive and finite")
    idx = [int(i) for i in declared_token_indices]
    if len(idx) == 0:
        raise ValueError("declared_token_indices must be non-empty")
    if len(set(idx)) != len(idx):
        raise ValueError("declared_token_indices must be injective (unique indices)")
    if any(i < 0 or i >= int(z.size) for i in idx):
        raise ValueError("declared_token_indices contains out-of-range index")

    p_vocab = _stable_softmax(z / float(temperature))
    p_declared = p_vocab[idx]
    declared_mass_z = float(np.sum(p_declared))
    if declared_mass_z <= 0.0:
        raise ValueError("Declared token mass Z underflowed to zero")

    q_renorm = p_declared / declared_mass_z
    q_direct = _stable_softmax(z[idx] / float(temperature))
    max_abs_parity_diff = float(np.max(np.abs(q_renorm - q_direct)))

    return {
        "arxiv_id": "2612.07552v1",
        "temperature": float(temperature),
        "declared_mass_z": declared_mass_z,
        "mass_leakage": max(0.0, 1.0 - declared_mass_z),
        "probabilities": [float(v) for v in q_renorm],
        "direct_softmax_parity_max_diff": max_abs_parity_diff,
        "confidence": float(np.max(q_renorm)),
        "predicted_index": int(np.argmax(q_renorm)),
    }


def _mann_whitney_auroc(scores: np.ndarray, binary_labels: np.ndarray) -> float:
    pos = binary_labels == 1
    neg = binary_labels == 0
    n_pos = int(np.sum(pos))
    n_neg = int(np.sum(neg))
    if n_pos == 0 or n_neg == 0:
        return 1.0 if n_neg == 0 else 0.0
    ranks = rankdata(scores, method="average")
    pos_rank_sum = float(np.sum(ranks[pos]))
    u_stat = pos_rank_sum - (n_pos * (n_pos + 1)) / 2.0
    return float(u_stat / (n_pos * n_neg))


def audit_jev_calibration_vs_discrimination(
    logits_or_probs: Sequence[Sequence[float]],
    labels: Sequence[int],
    temperature: float = 1.0,
    max_ece: float = 0.05,
    min_auroc: float = 0.60,
    n_bins: int = 10,
) -> Dict[str, Any]:
    """
    2612.07552v1 Section 4:
      Temperature scaling restores binned ECE/Brier after RL correctness-reward collapse,
      but fails to restore correctness-separation AUROC if the confidence readout assigns
      uniformly high confidence to wrong vs right answers.
    """
    arr = np.asarray(logits_or_probs, dtype=np.float64)
    y = np.asarray(labels, dtype=np.int64)
    if arr.ndim != 2 or arr.shape[0] == 0 or arr.shape[1] < 2:
        raise ValueError("logits_or_probs must be a 2D array with at least 2 classes")
    if y.ndim != 1 or y.shape[0] != arr.shape[0]:
        raise ValueError("labels length must match batch size")
    if not np.all(np.isfinite(arr)):
        raise ValueError("logits_or_probs contains non-finite values")
    if temperature <= 0.0 or not math.isfinite(float(temperature)):
        raise ValueError("temperature must be positive and finite")
    n, k = arr.shape
    if np.any(y < 0) or np.any(y >= k):
        raise ValueError("labels contain invalid class index")
    if n_bins <= 0:
        raise ValueError("n_bins must be positive")

    is_simplex = (
        np.all(arr >= -1e-9)
        and np.all(arr <= 1.0 + 1e-9)
        and np.all(np.abs(np.sum(arr, axis=1) - 1.0) <= 1e-4)
    )
    if is_simplex:
        probs_base = np.clip(arr, 1e-12, 1.0)
        probs_base = probs_base / np.sum(probs_base, axis=1, keepdims=True)
        if abs(float(temperature) - 1.0) <= 1e-12:
            probs = probs_base
        else:
            probs = _stable_softmax(np.log(probs_base) / float(temperature))
    else:
        probs = _stable_softmax(arr / float(temperature))

    one_hot = np.zeros_like(probs)
    one_hot[np.arange(n), y] = 1.0
    brier = float(np.mean(np.sum((probs - one_hot) ** 2, axis=1)))

    preds = np.argmax(probs, axis=1)
    confs = np.max(probs, axis=1)
    correct = (preds == y).astype(np.int64)

    ece_val = 0.0
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    for b in range(n_bins):
        lo, hi = edges[b], edges[b + 1]
        if b < n_bins - 1:
            mask = (confs >= lo) & (confs < hi)
        else:
            mask = (confs >= lo) & (confs <= hi + 1e-12)
        cnt = int(np.sum(mask))
        if cnt > 0:
            ece_val += (cnt / float(n)) * abs(float(np.mean(confs[mask])) - float(np.mean(correct[mask])))

    auroc = _mann_whitney_auroc(confs, correct)
    collapse = bool((ece_val <= float(max_ece)) and (auroc < float(min_auroc)) and (0 < int(np.sum(correct)) < n))

    return {
        "arxiv_id": "2612.07552v1",
        "n_samples": int(n),
        "n_classes": int(k),
        "temperature": float(temperature),
        "accuracy": float(np.mean(correct)),
        "brier_score": brier,
        "ece": float(ece_val),
        "discrimination_auroc": float(auroc),
        "correctness_reward_collapse": collapse,
        "warning": "CORRECTNESS_REWARD_COLLAPSE" if collapse else None,
    }


def brier_proper_rl_reward(probs: Sequence[float], target_idx: int) -> float:
    """
    2612.07552v1 Proper Scoring Reward:
      r_Brier(q, y) = 1 - sum_k (q_k - 1[k == y])^2 in [-1, 1].
    Encourages truthful calibrated confidence rather than winner-take-all collapse.
    """
    q = np.asarray(probs, dtype=np.float64)
    if q.ndim != 1 or q.size < 2 or not np.all(np.isfinite(q)):
        raise ValueError("probs must be a finite 1D distribution with >=2 outcomes")
    if target_idx < 0 or target_idx >= int(q.size):
        raise ValueError("target_idx out of bounds")
    if np.any(q < -1e-9):
        raise ValueError("probs cannot contain negative probabilities")
    q = np.clip(q, 0.0, None)
    s = float(np.sum(q))
    if s <= 0.0:
        raise ValueError("probs sum must be strictly positive")
    q = q / s
    one_hot = np.zeros_like(q)
    one_hot[target_idx] = 1.0
    return float(1.0 - np.sum((q - one_hot) ** 2))


def evaluate_jev_accept_or_escalate(
    probs_fwd: Sequence[float],
    threshold: float = 0.85,
    probs_rev_swapped: Optional[Sequence[float]] = None,
    jev_cost: float = 0.0036,
    frontier_cost: float = 1.0,
    is_derived_reasoning_or_adversarial: bool = False,
) -> Dict[str, Any]:
    """
    2609.26550v6 Figure 2 & Two-Order Symmetry Cascade:
      - Optionally combines forward and reverse-order label probabilities q_sym = 0.5*(q_fwd + q_rev).
      - Accepts JEV verdict when q_max >= threshold AND task does not require multi-step derivation
        or adversarial handling; otherwise escalates to frontier reasoning judge.
    """
    qf = np.asarray(probs_fwd, dtype=np.float64)
    if qf.ndim != 1 or qf.size == 0 or not np.all(np.isfinite(qf)) or np.any(qf < 0.0):
        raise ValueError("probs_fwd must be a valid non-negative distribution")
    sf = float(np.sum(qf))
    if sf <= 0.0:
        raise ValueError("probs_fwd sum must be positive")
    qf = qf / sf

    if probs_rev_swapped is not None:
        qr = np.asarray(probs_rev_swapped, dtype=np.float64)
        if qr.shape != qf.shape or not np.all(np.isfinite(qr)) or np.any(qr < 0.0):
            raise ValueError("probs_rev_swapped must match probs_fwd shape and be non-negative")
        sr = float(np.sum(qr))
        if sr <= 0.0:
            raise ValueError("probs_rev_swapped sum must be positive")
        qr = qr / sr
        q_sym = 0.5 * (qf + qr)
        jev_calls = 2
    else:
        q_sym = qf
        jev_calls = 1

    if not (0.0 <= threshold <= 1.0) or not math.isfinite(float(threshold)):
        raise ValueError("threshold must lie in [0, 1]")
    if frontier_cost <= 0.0 or jev_cost < 0.0:
        raise ValueError("Cost parameters must be valid (frontier_cost > 0, jev_cost >= 0)")

    q_max = float(np.max(q_sym))
    verdict_idx = int(np.argmax(q_sym))
    escalated = bool(is_derived_reasoning_or_adversarial or (q_max < float(threshold)))
    action = "ESCALATE_FRONTIER" if escalated else "ACCEPT_JEV"
    expected_cost_ratio = float(jev_calls * float(jev_cost) + (float(frontier_cost) if escalated else 0.0))
    savings_vs_frontier = float(1.0 - expected_cost_ratio / float(frontier_cost))

    return {
        "arxiv_id": "2609.26550v6",
        "action": action,
        "escalated": escalated,
        "verdict_idx": verdict_idx,
        "confidence_q": q_max,
        "threshold": float(threshold),
        "symmetric_probabilities": [float(v) for v in q_sym],
        "jev_calls": jev_calls,
        "expected_cost_ratio": expected_cost_ratio,
        "savings_vs_frontier": savings_vs_frontier,
    }


def compute_overreasoning_calibration_penalty(
    raw_prob: float,
    reasoning_tokens: int,
    baseline_tokens: int = 256,
    evidence_grounded: bool = True,
    alpha: float = 0.35,
) -> Dict[str, Any]:
    """
    2508.15050v1 (Don't Think Twice!):
      Extended ungrounded chain-of-thought increases confidence bias and worsens calibration.
      When ungrounded and token budget exceeds baseline_tokens, soften log-odds by adaptive
      effective temperature t_eff = 1 + alpha * log1p(reasoning_tokens / baseline_tokens - 1).
    """
    p = float(raw_prob)
    if not math.isfinite(p) or p < 0.0 or p > 1.0:
        raise ValueError("raw_prob must lie in [0, 1]")
    if reasoning_tokens < 0 or baseline_tokens <= 0 or alpha < 0.0:
        raise ValueError("Invalid token budget or alpha parameter")

    p_clamped = min(1.0 - 1e-6, max(1e-6, p))
    if bool(evidence_grounded) or reasoning_tokens <= baseline_tokens:
        return {
            "arxiv_id": "2508.15050v1",
            "raw_prob": p,
            "adjusted_prob": p,
            "effective_temperature": 1.0,
            "confidence_haircut": 0.0,
            "penalty_applied": False,
            "warning": None,
        }

    ratio_excess = (float(reasoning_tokens) / float(baseline_tokens)) - 1.0
    t_eff = 1.0 + float(alpha) * math.log1p(max(0.0, ratio_excess))
    logit_p = math.log(p_clamped / (1.0 - p_clamped))
    adjusted_p = 1.0 / (1.0 + math.exp(-logit_p / t_eff))
    haircut = abs(p - adjusted_p)

    return {
        "arxiv_id": "2508.15050v1",
        "raw_prob": p,
        "adjusted_prob": float(adjusted_p),
        "effective_temperature": float(t_eff),
        "confidence_haircut": float(haircut),
        "penalty_applied": True,
        "warning": "OVERREASONING_UNGROUNDED_PENALTY",
    }


def audit_forecaster_arbitrage_consistency(
    p_a: float,
    p_not_a: Optional[float] = None,
    p_b: Optional[float] = None,
    p_a_and_b: Optional[float] = None,
    p_b_given_a: Optional[float] = None,
    p_b_given_not_a: Optional[float] = None,
    tol: float = 0.02,
) -> Dict[str, Any]:
    """
    2412.18544v2 (Consistency Checks for Language Model Forecasters):
      Verifies probabilistic coherence axioms (complementarity, Frechet-Hoeffding conjunction bounds,
      Bayes product identity, and Law of Total Probability). Any residual > tol breaks no-arbitrage.
    """
    vals = [
        ("p_a", p_a),
        ("p_not_a", p_not_a),
        ("p_b", p_b),
        ("p_a_and_b", p_a_and_b),
        ("p_b_given_a", p_b_given_a),
        ("p_b_given_not_a", p_b_given_not_a),
    ]
    for name, val in vals:
        if val is not None and (not math.isfinite(float(val)) or float(val) < 0.0 or float(val) > 1.0):
            raise ValueError(f"{name} must lie in [0, 1]")

    violations: List[str] = []
    residuals: List[float] = [0.0]

    if p_not_a is not None:
        comp_res = abs(float(p_a) + float(p_not_a) - 1.0)
        residuals.append(comp_res)
        if comp_res > tol:
            violations.append(f"COMPLEMENTARITY_VIOLATION:{comp_res:.4f}>{tol:.4f}")

    if p_b is not None and p_a_and_b is not None:
        lo_bound = max(0.0, float(p_a) + float(p_b) - 1.0)
        hi_bound = min(float(p_a), float(p_b))
        if float(p_a_and_b) < lo_bound - 1e-12:
            res = lo_bound - float(p_a_and_b)
            residuals.append(res)
            if res > tol:
                violations.append(f"FRECHET_LOWER_VIOLATION:{res:.4f}>{tol:.4f}")
        if float(p_a_and_b) > hi_bound + 1e-12:
            res = float(p_a_and_b) - hi_bound
            residuals.append(res)
            if res > tol:
                violations.append(f"FRECHET_UPPER_VIOLATION:{res:.4f}>{tol:.4f}")

    if p_a_and_b is not None and p_b_given_a is not None:
        bayes_res = abs(float(p_a_and_b) - float(p_a) * float(p_b_given_a))
        residuals.append(bayes_res)
        if bayes_res > tol:
            violations.append(f"BAYES_PRODUCT_VIOLATION:{bayes_res:.4f}>{tol:.4f}")

    if p_b is not None and p_b_given_a is not None and p_b_given_not_a is not None:
        total_b = float(p_a) * float(p_b_given_a) + (1.0 - float(p_a)) * float(p_b_given_not_a)
        ltp_res = abs(float(p_b) - total_b)
        residuals.append(ltp_res)
        if ltp_res > tol:
            violations.append(f"TOTAL_PROB_VIOLATION:{ltp_res:.4f}>{tol:.4f}")

    max_viol = float(max(residuals))
    return {
        "arxiv_id": "2412.18544v2",
        "coherent": len(violations) == 0,
        "arbitrage_violation_max": max_viol,
        "violations": violations,
        "tolerance": float(tol),
    }


def audit_forecaster_evaluation_pitfalls(
    forecast_ts_epoch: float,
    event_resolution_ts_epoch: float,
    model_cutoff_ts_epoch: float,
    *,
    evaluation_ts_epoch: Optional[float] = None,
    question_horizon_ts_epoch: Optional[float] = None,
    max_retrieved_doc_ts_epoch: Optional[float] = None,
    modern_ranker_on_retrodiction: bool = False,
    crowd_consensus_in_prompt: bool = False,
) -> Dict[str, Any]:
    """
    2506.00723v1 (Paleka et al., Sec. 2.1-2.3 & Sec. 3):
      Audits forecaster backtest episodes for temporal and logical leakage:
        1. post_cutoff_leakage: model knowledge cutoff >= event resolution time.
        2. post_resolution_forecast: forecast generated >= event resolution time.
        3. logical_resolution_leakage: retrodiction window ends at evaluation_ts_epoch
           while question_horizon_ts_epoch extends beyond evaluation_ts_epoch, leaking
           early resolution (e.g., Sec. 2.1 "before 2026" graded in 2025).
        4. retrieval_date_leakage: retrieved source timestamp > forecast_ts_epoch.
        5. retrieval_model_lookahead / human_forecast_piggybacking diagnostics.
    """
    vals = (
        ("forecast_ts_epoch", forecast_ts_epoch),
        ("event_resolution_ts_epoch", event_resolution_ts_epoch),
        ("model_cutoff_ts_epoch", model_cutoff_ts_epoch),
        ("evaluation_ts_epoch", evaluation_ts_epoch),
        ("question_horizon_ts_epoch", question_horizon_ts_epoch),
        ("max_retrieved_doc_ts_epoch", max_retrieved_doc_ts_epoch),
    )
    for name, val in vals:
        if val is not None and not math.isfinite(float(val)):
            raise ValueError(f"{name} must be finite")

    pitfalls: List[str] = []
    if float(model_cutoff_ts_epoch) >= float(event_resolution_ts_epoch):
        pitfalls.append("POST_CUTOFF_LEAKAGE")
    if float(forecast_ts_epoch) >= float(event_resolution_ts_epoch):
        pitfalls.append("POST_RESOLUTION_FORECAST")
    if evaluation_ts_epoch is not None and question_horizon_ts_epoch is not None:
        ev_t = float(evaluation_ts_epoch)
        qh_t = float(question_horizon_ts_epoch)
        res_t = float(event_resolution_ts_epoch)
        if qh_t > ev_t >= res_t:
            pitfalls.append("LOGICAL_RESOLUTION_LEAKAGE")
    if max_retrieved_doc_ts_epoch is not None and float(max_retrieved_doc_ts_epoch) > float(forecast_ts_epoch):
        pitfalls.append("RETRIEVAL_DATE_LEAKAGE")
    if bool(modern_ranker_on_retrodiction):
        pitfalls.append("RETRIEVAL_MODEL_LOOKAHEAD")
    if bool(crowd_consensus_in_prompt):
        pitfalls.append("HUMAN_FORECAST_PIGGYBACKING")

    return {
        "arxiv_id": "2506.00723v1",
        "eval_trustworthy": len(pitfalls) == 0,
        "pitfall_count": len(pitfalls),
        "pitfalls": pitfalls,
        "temporal_margin_sec": float(event_resolution_ts_epoch) - float(forecast_ts_epoch),
    }


def compute_judge_correlated_error_overlap(
    jev_verdicts: Sequence[int],
    llm_verdicts: Sequence[int],
    human_labels: Sequence[int],
    *,
    jev_confidences: Optional[Sequence[float]] = None,
    top_conf_quantile: float = 0.75,
) -> Dict[str, Any]:
    """
    2609.29769v3 (Rao & Callison-Burch, Sec. 1 RQ2-RQ3 & Sec. 5-6):
      Measures correlated failure between a typed decision model (Jev) and an LLM judge:
        - Joint error rate vs independence baseline e_jev * e_llm
        - Identical wrong-answer repeat rate on Jev errors and top-confidence errors
        - Oracle cascade ceiling over Jev confidence vs best single judge
    """
    n = len(human_labels)
    if n == 0 or len(jev_verdicts) != n or len(llm_verdicts) != n:
        raise ValueError("jev_verdicts, llm_verdicts, and human_labels must have equal non-zero length")
    if jev_confidences is not None and len(jev_confidences) != n:
        raise ValueError("jev_confidences must match human_labels length")
    if not (0.0 <= float(top_conf_quantile) < 1.0):
        raise ValueError("top_conf_quantile must lie in [0, 1)")

    jev_arr = np.asarray(jev_verdicts, dtype=np.int64)
    llm_arr = np.asarray(llm_verdicts, dtype=np.int64)
    hum_arr = np.asarray(human_labels, dtype=np.int64)

    jev_wrong = jev_arr != hum_arr
    llm_wrong = llm_arr != hum_arr
    joint_wrong = jev_wrong & llm_wrong
    same_wrong = joint_wrong & (jev_arr == llm_arr)

    jev_acc = float(np.mean(~jev_wrong))
    llm_acc = float(np.mean(~llm_wrong))
    jev_err = float(np.mean(jev_wrong))
    llm_err = float(np.mean(llm_wrong))
    joint_err = float(np.mean(joint_wrong))
    indep_joint_err = jev_err * llm_err

    jev_err_cnt = int(np.sum(jev_wrong))
    p_llm_wrong_given_jev_wrong = float(np.sum(joint_wrong) / jev_err_cnt) if jev_err_cnt > 0 else 0.0
    p_same_wrong_on_jev_err = float(np.sum(same_wrong) / jev_err_cnt) if jev_err_cnt > 0 else 0.0

    confs = np.asarray(jev_confidences, dtype=np.float64) if jev_confidences is not None else np.ones(n, dtype=np.float64)
    if not np.all(np.isfinite(confs)):
        raise ValueError("jev_confidences must be finite")

    conf_thresh = float(np.quantile(confs, float(top_conf_quantile)))
    top_err_mask = jev_wrong & (confs >= conf_thresh)
    top_err_cnt = int(np.sum(top_err_mask))
    confident_error_repeat_rate = (
        float(np.sum(top_err_mask & (llm_arr == jev_arr)) / top_err_cnt) if top_err_cnt > 0 else 0.0
    )

    oracle_cascade_acc = max(jev_acc, llm_acc)
    for c_cut in np.unique(confs):
        keep_jev = confs >= c_cut
        acc_c = float(np.mean(np.where(keep_jev, ~jev_wrong, ~llm_wrong)))
        if acc_c > oracle_cascade_acc:
            oracle_cascade_acc = acc_c

    best_single_acc = max(jev_acc, llm_acc)
    cascade_gain = oracle_cascade_acc - best_single_acc
    excess_joint = joint_err - indep_joint_err
    correlated_warning = bool(jev_err_cnt > 0 and (excess_joint > 0.02 or p_same_wrong_on_jev_err >= 0.70))

    return {
        "arxiv_id": "2609.29769v3",
        "n_pairs": n,
        "jev_accuracy": jev_acc,
        "llm_accuracy": llm_acc,
        "jev_error_rate": jev_err,
        "llm_error_rate": llm_err,
        "joint_error_rate": joint_err,
        "independence_joint_error_rate": indep_joint_err,
        "excess_joint_error": excess_joint,
        "p_llm_wrong_given_jev_wrong": p_llm_wrong_given_jev_wrong,
        "p_same_wrong_on_jev_errors": p_same_wrong_on_jev_err,
        "confident_error_repeat_rate": confident_error_repeat_rate,
        "oracle_cascade_accuracy": oracle_cascade_acc,
        "cascade_gain_over_best_single": cascade_gain,
        "correlated_blindspot_warning": correlated_warning,
    }


def allocate_jev_mem_system1_retrieval_control(
    graph_probs: Mapping[str, float],
    total_budget: int,
    *,
    multi_hop_prob: float = 0.0,
    max_depth: int = 3,
    theta_act: float = 0.35,
    gamma_conc: float = 1.5,
    min_graph_budget: int = 1,
    evidence_sufficiency: float = 0.0,
    expected_utility: float = 1.0,
    missing_evidence: float = 1.0,
    contradiction_score: float = 0.0,
    theta_suff: float = 0.75,
    theta_cont: float = 0.25,
) -> Dict[str, Any]:
    """
    2609.23986v1 (Jiang et al., Jev-Mem, Sec. 3.3 Eqs. 11-22):
      System-One retrieval routing, concentration budget allocation & stopping gate:
        - Active view set A(q) = { g : p_g(q) >= theta_act }   (Eq. 12)
        - Concentration weight w_g = p_g^gamma / sum_{j in A} p_j^gamma  (Eq. 13)
        - Integer budget b_g = m + LRound_g((B - m*|A|) * w_g)  (Eq. 14)
        - Multi-hop depth D(q) = min(D_max, max(1, ceil(D_max * h(q)))) (Eq. 15)
        - Stopping rule Eqs. (21)-(22): halt if (s_d >= theta_suff and m_d < theta_cont and c_d < theta_cont) or u_d < theta_cont.
    """
    if not graph_probs:
        raise ValueError("graph_probs must be non-empty")
    if int(total_budget) < 0 or int(max_depth) < 1 or int(min_graph_budget) < 0:
        raise ValueError("total_budget, min_graph_budget must be >= 0 and max_depth >= 1")
    if float(gamma_conc) <= 0.0 or not (0.0 <= float(theta_act) <= 1.0):
        raise ValueError("gamma_conc must be > 0 and theta_act in [0, 1]")

    probs_clean: Dict[str, float] = {}
    for g, val in graph_probs.items():
        pv = float(val)
        if not math.isfinite(pv) or pv < 0.0 or pv > 1.0:
            raise ValueError(f"Probability for graph {g!r} must lie in [0, 1]")
        probs_clean[str(g)] = pv

    active = [g for g, pv in probs_clean.items() if pv >= float(theta_act)]
    budgets: Dict[str, int] = {g: 0 for g in probs_clean}
    weights: Dict[str, float] = {g: 0.0 for g in probs_clean}

    b_total = int(total_budget)
    if active and b_total > 0:
        raw_pow = {g: probs_clean[g] ** float(gamma_conc) for g in active}
        denom = sum(raw_pow.values())
        if denom <= 0.0:
            for g in active:
                weights[g] = 1.0 / len(active)
        else:
            for g in active:
                weights[g] = raw_pow[g] / denom

        m_floor = min(int(min_graph_budget), b_total // len(active))
        rem_budget = b_total - m_floor * len(active)
        raw_extra = {g: rem_budget * weights[g] for g in active}
        int_extra = {g: int(math.floor(raw_extra[g])) for g in active}
        leftover = rem_budget - sum(int_extra.values())
        ranked_rem = sorted(
            active,
            key=lambda g: (raw_extra[g] - int_extra[g], probs_clean[g], g),
            reverse=True,
        )
        for idx in range(leftover):
            int_extra[ranked_rem[idx]] += 1
        for g in active:
            budgets[g] = m_floor + int_extra[g]

    h_clamped = min(1.0, max(0.0, float(multi_hop_prob)))
    allowed_depth = min(int(max_depth), max(1, int(math.ceil(int(max_depth) * h_clamped))))

    sufficient_stop = (
        float(evidence_sufficiency) >= float(theta_suff)
        and float(missing_evidence) < float(theta_cont)
        and float(contradiction_score) < float(theta_cont)
    )
    utility_stop = float(expected_utility) < float(theta_cont)
    should_stop = bool(sufficient_stop or utility_stop)

    return {
        "arxiv_id": "2609.23986v1",
        "active_graphs": sorted(active),
        "weights": weights,
        "budgets": budgets,
        "allocated_total": sum(budgets.values()),
        "allowed_depth": allowed_depth,
        "sufficient_stop": bool(sufficient_stop),
        "diminishing_utility_stop": bool(utility_stop),
        "should_stop": should_stop,
    }
