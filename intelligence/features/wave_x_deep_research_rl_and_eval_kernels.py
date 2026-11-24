"""Wave X Deep Learning, RL, MCTS, PERT DAG & Evolutionary Kernels extracted clean-room
from the 25 submitted GitHub repositories (google-deepmind/acme, ByteDance-Seed/Agent-R,
bytedance/pasa, karpathy/autoresearch, microsoft/RD-Agent, Alibaba-NLP/DeepResearch,
stepfun-ai/gelab-zero, alibaba/alpha, dzhng/deep-research, qx-labs/agents-deep-research,
and facebookresearch/meta-agents-research-environments).

Strict 7-bit ASCII, zero external pickle/binary loads, pure NumPy/Python math.
"""
from __future__ import annotations

from collections import deque
from typing import Any, Dict, Iterable, List, Sequence
import math
import re
import numpy as np


def compute_cql_conservative_q_penalty(
    q_behavior_actions: Sequence[float],
    q_candidate_actions: np.ndarray | Sequence[Sequence[float]],
    cql_alpha: float = 1.0,
    temperature: float = 1.0,
    grad_clip: float = 40.0,
) -> Dict[str, float]:
    """google-deepmind/acme (`cql/learning.py`, Kumar et al. 2020):
    Conservative Q-Learning (CQL) offline regularization gap:
      L_CQL = alpha * E_s[ temp * logsumexp(Q(s, a) / temp) - Q(s, a_behavior) ]
    Prevents offline betting / DFS RL policies from over-estimating unseen OOD actions.
    """
    q_beh = np.asarray(q_behavior_actions, dtype=np.float64)
    q_cand = np.asarray(q_candidate_actions, dtype=np.float64)
    if q_cand.ndim != 2 or q_beh.shape[0] != q_cand.shape[0]:
        raise ValueError("Expected q_candidate_actions shape (batch, n_actions) aligned with q_behavior_actions")

    temp = max(float(temperature), 1e-4)
    scaled = q_cand / temp
    row_max = np.max(scaled, axis=1, keepdims=True)
    lse = temp * (row_max[:, 0] + np.log(np.mean(np.exp(scaled - row_max), axis=1)))
    gap = lse - q_beh
    clipped_gap = np.clip(gap, -float(grad_clip), float(grad_clip))
    penalty = float(cql_alpha) * float(np.mean(clipped_gap))
    return {
        "mean_lse_q": float(np.mean(lse)),
        "mean_behavior_q": float(np.mean(q_beh)),
        "conservative_gap": float(np.mean(gap)),
        "cql_penalty": float(penalty),
    }


def compute_quantile_huber_bellman_loss(
    predicted_quantiles: np.ndarray | Sequence[Sequence[float]],
    target_quantiles: np.ndarray | Sequence[Sequence[float]],
    kappa: float = 1.0,
) -> Dict[str, float]:
    """google-deepmind/acme (`dqn/losses.py` QrDqn, Dabney et al. 2017):
    Distributional Quantile-Huber Bellman loss across midpoint quantiles
    tau_i = (i + 0.5) / N for bankroll return distributions.
    """
    pred = np.asarray(predicted_quantiles, dtype=np.float64)
    targ = np.asarray(target_quantiles, dtype=np.float64)
    if pred.shape != targ.shape or pred.ndim != 2:
        raise ValueError("predicted_quantiles and target_quantiles must share 2D shape (batch, num_atoms)")

    n_atoms = pred.shape[1]
    taus = (np.arange(n_atoms, dtype=np.float64) + 0.5) / n_atoms
    # Pairwise TD residuals u_{i,j} = target_j - pred_i -> shape (batch, n_atoms, n_atoms)
    td_err = targ[:, None, :] - pred[:, :, None]
    abs_u = np.abs(td_err)
    k = max(float(kappa), 1e-6)
    huber = np.where(abs_u <= k, 0.5 * (td_err ** 2), k * (abs_u - 0.5 * k)) / k
    asym = np.abs(taus[None, :, None] - (td_err < 0.0).astype(np.float64))
    loss_matrix = asym * huber
    per_sample = np.mean(np.sum(loss_matrix, axis=1), axis=1)
    return {
        "num_atoms": float(n_atoms),
        "quantile_huber_loss": float(np.mean(per_sample)),
        "mean_predicted_ev": float(np.mean(pred)),
        "predicted_cvar_10": float(np.mean(np.sort(pred, axis=1)[:, : max(1, n_atoms // 10)])),
    }


def compute_per_importance_weights(
    sampling_probs: Sequence[float],
    exponent: float = 0.2,
) -> List[float]:
    """google-deepmind/acme (`PrioritizedDoubleQLearning`):
    Normalized inverse-probability importance sampling weights (1 / p_i)^beta / max(w).
    """
    probs = np.maximum(np.asarray(sampling_probs, dtype=np.float64), 1e-8)
    w = (1.0 / probs) ** max(0.0, float(exponent))
    w /= max(float(np.max(w)), 1e-12)
    return [float(x) for x in w]


def select_mcts_puct_child(
    children: Sequence[Dict[str, Any]],
    parent_visits: int,
    coef: float = 0.25,
) -> int:
    """ByteDance-Seed/Agent-R (`mcts_utils/mcts_raw.py`):
    Select best non-terminal child using UCB1/PUCT:
      score = (value / visits) + coef * sqrt(ln(parent_visits) / visits)
    Prioritizes unvisited non-terminal nodes before exploitation. Returns child index (-1 if none).
    """
    best_idx = -1
    best_score = -float("inf")
    p_vis = max(1, int(parent_visits))
    for idx, ch in enumerate(children):
        if bool(ch.get("is_terminal", False)):
            continue
        vis = int(ch.get("visits", 0))
        if vis <= 0:
            return idx
        q_val = float(ch.get("value", 0.0)) / vis
        u_val = float(coef) * math.sqrt(max(0.0, math.log(p_vis)) / vis)
        score = q_val + u_val
        if score > best_score:
            best_score = score
            best_idx = idx
    return best_idx


def compute_crawler_efficiency_reward(
    retrieved_items: Sequence[Dict[str, Any]],
    ground_truth_titles: Iterable[str],
    select_threshold: float = 0.5,
    action_penalty: float = 0.1,
) -> Dict[str, float]:
    """bytedance/pasa (`metrics.py`):
    Evaluates hierarchical crawler / evidence retriever with action cost penalty
    (-0.1 per candidate expanded, +1.0 per selected item > threshold) plus Precision/Recall/F1.
    """
    gt_set = {re.sub(r"[^a-z0-9]", "", str(t).lower()) for t in ground_truth_titles if str(t).strip()}
    crawled_set = set()
    selected_set = set()
    reward = 0.0
    for item in retrieved_items:
        reward -= float(action_penalty)
        norm_t = re.sub(r"[^a-z0-9]", "", str(item.get("title", "")).lower())
        if not norm_t:
            continue
        crawled_set.add(norm_t)
        if float(item.get("select_score", 0.0)) > float(select_threshold):
            selected_set.add(norm_t)
            reward += 1.0

    tp = len(selected_set & gt_set)
    prec = tp / max(len(selected_set), 1)
    rec = tp / max(len(gt_set), 1)
    f1 = (2.0 * prec * rec) / max(prec + rec, 1e-12) if (prec + rec) > 0 else 0.0
    crawler_recall = len(crawled_set & gt_set) / max(len(gt_set), 1)
    return {
        "crawler_reward": float(reward),
        "crawler_recall": float(crawler_recall),
        "selected_precision": float(prec),
        "selected_recall": float(rec),
        "selected_f1": float(f1),
        "actions_taken": float(len(retrieved_items)),
    }


def evaluate_autoresearch_experiment_step(
    baseline_metric: float,
    candidate_metric: float,
    delta_loc: int,
    crashed: bool = False,
    lower_is_better: bool = True,
    loc_simplicity_threshold: float = 0.0005,
    peak_memory_gb: float = 0.0,
    commit_hash: str = "HEAD",
    description: str = "",
) -> Dict[str, Any]:
    """karpathy/autoresearch (`program.md`) simplicity-gated experiment arbiter:
    Decides 'keep', 'discard', or 'crash' under a fixed compute budget, favoring
    simplifications (delta_loc < 0) and rejecting noisy bloat.
    """
    if crashed:
        return {
            "status": "crash",
            "improvement": 0.0,
            "tsv_row": f"{commit_hash[:7]}\t0.000000\t0.0\tcrash\t{description[:80]}",
        }
    diff = (float(baseline_metric) - float(candidate_metric)) if lower_is_better else (float(candidate_metric) - float(baseline_metric))
    loc_d = int(delta_loc)
    keep = False
    if diff > 1e-9:
        # Meaningful gain OR trivial code bloat guard
        if loc_d <= 0 or diff >= max(loc_d * 5e-5, float(loc_simplicity_threshold)):
            keep = True
    elif abs(diff) <= 1e-4 and loc_d < 0:
        # Pure simplification win
        keep = True

    status = "keep" if keep else "discard"
    tsv_row = f"{commit_hash[:7]}\t{float(candidate_metric):.6f}\t{float(peak_memory_gb):.1f}\t{status}\t{description[:80]}"
    return {
        "status": status,
        "improvement": float(diff),
        "delta_loc": loc_d,
        "tsv_row": tsv_row,
    }


def schedule_pert_task_dag(
    tasks: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """alibaba/alpha PERT DAG asynchronous execution planner:
    Given tasks with `id`, `after` (dependency list), and `est_ms`, computes topological
    parallel execution waves, rejects cycles cleanly, and calculates critical-path duration.
    """
    by_id = {str(t["id"]): t for t in tasks}
    indeg: Dict[str, int] = {tid: 0 for tid in by_id}
    adj: Dict[str, List[str]] = {tid: [] for tid in by_id}
    for tid, t in by_id.items():
        for dep in t.get("after", []) or []:
            d_str = str(dep)
            if d_str not in by_id:
                raise ValueError(f"Task {tid} depends on unknown task {d_str}")
            adj[d_str].append(tid)
            indeg[tid] += 1

    q = deque(sorted(tid for tid, deg in indeg.items() if deg == 0))
    waves: List[List[str]] = []
    earliest_finish: Dict[str, float] = {tid: float(by_id[tid].get("est_ms", 1.0)) for tid in by_id}
    visited = 0

    while q:
        wave = list(q)
        q.clear()
        waves.append(wave)
        next_ready: List[str] = []
        for u in wave:
            visited += 1
            for v in adj[u]:
                earliest_finish[v] = max(earliest_finish[v], earliest_finish[u] + float(by_id[v].get("est_ms", 1.0)))
                indeg[v] -= 1
                if indeg[v] == 0:
                    next_ready.append(v)
        for v in sorted(next_ready):
            q.append(v)

    if visited != len(by_id):
        raise ValueError("Cycle detected in PERT task DAG")

    total_seq_ms = sum(float(t.get("est_ms", 1.0)) for t in by_id.values())
    crit_ms = max(earliest_finish.values(), default=0.0)
    return {
        "waves": waves,
        "wave_count": len(waves),
        "critical_path_ms": float(crit_ms),
        "sequential_ms": float(total_seq_ms),
        "parallel_speedup": float(total_seq_ms / max(crit_ms, 1e-9)),
    }


def schedule_costeer_evolution_tasks(
    sub_tasks: Sequence[str],
    solved_tasks: Iterable[str],
    prior_failed_tasks: Iterable[str],
    improve_mode: bool = False,
) -> Dict[str, List[str]]:
    """microsoft/RD-Agent (`CoSTEER/evolving_strategy.py`):
    Partition subtasks into knowledge-reused (skip recompute) vs queued for implementation.
    """
    solved = set(solved_tasks)
    failed = set(prior_failed_tasks)
    reused: List[str] = []
    queued: List[str] = []
    for t in sub_tasks:
        if t in solved:
            reused.append(t)
        elif (not improve_mode) or (t in failed):
            queued.append(t)
    return {"reused_from_knowledge": reused, "queued_for_evolution": queued}


def compress_and_vote_reasoning_trajectories(
    candidates: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Alibaba-NLP/DeepResearch (`ParallelMuse`) + stepfun-ai/gelab-zero:
    Strips internal <think>...</think> blocks, penalizes vague hedged answers, deduplicates
    supporting steps in order, and picks the highest weighted-consensus final answer.
    """
    votes: Dict[str, float] = {}
    cleaned_traces: List[str] = []
    for cand in candidates:
        raw_text = str(cand.get("text", ""))
        no_think = re.sub(r"<think>.*?</think>", " ", raw_text, flags=re.S | re.I)
        if "</think>" in no_think.lower():
            no_think = re.split(r"</think>", no_think, flags=re.I)[-1]
        lines = []
        seen = set()
        for ln in no_think.splitlines():
            s = ln.strip()
            if s and s not in seen:
                seen.add(s)
                lines.append(s)
        cleaned_traces.append(" | ".join(lines)[:400])

        ans = str(cand.get("answer", "")).strip()
        if not ans or "uncertain" in ans.lower() or "or " in ans.lower():
            continue
        conf = float(cand.get("confidence", 0.5))
        votes[ans] = votes.get(ans, 0.0) + max(0.05, conf)

    if not votes:
        return {"selected_answer": "", "vote_share": 0.0, "cleaned_traces": cleaned_traces}
    best_ans, best_score = max(votes.items(), key=lambda kv: kv[1])
    total_score = sum(votes.values())
    return {
        "selected_answer": best_ans,
        "vote_share": float(best_score / max(total_score, 1e-12)),
        "votes": votes,
        "cleaned_traces": cleaned_traces,
    }


def compute_breadth_depth_research_budget(
    depth: int,
    breadth: int,
    open_gaps: int,
) -> Dict[str, int]:
    """dzhng/deep-research (`src/deep-research.ts`) + qx-labs (`iterative_research.py`):
    Halves query breadth at deeper recursion hops once knowledge gaps remain > 0.
    """
    d = max(0, int(depth))
    b = max(1, int(breadth))
    if d <= 0 or int(open_gaps) <= 0:
        return {"should_continue": 0, "next_depth": 0, "next_breadth": 0}
    next_b = max(1, int(math.ceil(b / 2.0)))
    return {"should_continue": 1, "next_depth": d - 1, "next_breadth": next_b}


__all__ = [
    "compute_cql_conservative_q_penalty",
    "compute_quantile_huber_bellman_loss",
    "compute_per_importance_weights",
    "select_mcts_puct_child",
    "compute_crawler_efficiency_reward",
    "evaluate_autoresearch_experiment_step",
    "schedule_pert_task_dag",
    "schedule_costeer_evolution_tasks",
    "compress_and_vote_reasoning_trajectories",
    "compute_breadth_depth_research_budget",
]
