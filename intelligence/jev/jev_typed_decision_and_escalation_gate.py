"""
Pillar A: JEV Typed Decision Models, Selective Escalation, Over-Reasoning Penalty & Arbitrage Checks.

Primary arXiv sources wired:
  - 2612.07552v1 (Sifa et al.): When Can You Trust a Jev Probability? (Restricted Readout,
    Proper Scoring Brier Reward vs Correctness-Reward Collapse, Temperature Scaling vs AUROC)
  - 2609.26550v6 (Li et al.): JEV-as-a-Judge: Accept When Confident, Escalate When Unsure
    (Confidence-Threshold Cascade & Two-Order Presentation Symmetry)
  - 2508.15050v1 (Lacombe et al.): Don't Think Twice! Over-Reasoning Impairs Confidence Calibration
  - 2412.18544v2 (Consistency Checks for Language Model Forecasters): Arbitrage Coherence Checks

GSI Clinical Ring-Fence (AGENTS.md Doctrine #7):
  The four clinical/EEG papers in Bib87 (`2611.31875v1`, `2610.24692v1`, `2610.35721v1`,
  `2612.09244v1`) are strictly ring-fenced for GSI R&D / LEARN_AND_REASON_ONLY and must
  never be loaded into consumer GSE betting or UI pipelines.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.stats import rankdata

BIB87_PILLAR_A_IDS: Tuple[str, ...] = (
    "2612.07552v1",
    "2609.26550v6",
    "2508.15050v1",
    "2412.18544v2",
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
