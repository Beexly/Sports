"""Wave Y Deep-Source Mathematical, RL, Optimizer & Factor Kernels extracted cleanly
from actual source implementations across the 25 submitted GitHub repositories:
- karpathy/autoresearch (`train.py`: Polar Express Muon orthogonalization, NorMuon variance scaling, ResFormer VE gate, softcap)
- google-deepmind/acme (`mpo/learning.py`, `crr/losses.py`, `ars/learning.py`)
- SkyworkAI/DeepResearchAgent (`optimizer/reinforce_plus_plus_optimizer.py`)
- microsoft/RD-Agent (`app/benchmark/factor/`: cross-sectional IC / RankIC / ICIR)
- Alibaba-NLP/DeepResearch (`ParallelMuse` entropy/PPL trigger + `AgentFold` range compression)
- ByteDance-Seed/Agent-R (`path_collection.py`: contrastive bad->revision->good pair builder)
- bytedance/pasa (`paper_agent.py`: deduplicated BFS citation graph crawler)

Strict 7-bit ASCII, zero external binary/pickle loads, pure NumPy/SciPy/Python.
"""
from __future__ import annotations

from collections import deque
from typing import Any, Callable, Dict, List, Sequence, Tuple
import math
import numpy as np
from scipy import optimize, stats


POLAR_EXPRESS_COEFFS: Tuple[Tuple[float, float, float], ...] = (
    (8.156554524902461, -22.48329292557795, 15.878769915207462),
    (4.042929935166739, -2.808917465908714, 0.5000178451051316),
    (3.8916678022926607, -2.772484153217685, 0.5060648178503393),
    (3.285753657755655, -2.3681294933425376, 0.46449024233003106),
    (2.3465413258596377, -1.7097828382687081, 0.42323551169305323),
)


def polar_express_orthogonalize_matrix(g: np.ndarray, ns_steps: int = 5) -> np.ndarray:
    """karpathy/autoresearch (`train.py` lines 297-336):
    Polar Express polynomial Newton-Schulz orthogonalization (5 odd-polynomial steps)
    bringing a weight gradient matrix close to an orthogonal matrix without full SVD.
    """
    mat = np.asarray(g, dtype=np.float64)
    if mat.ndim != 2:
        raise ValueError("Expected 2D gradient matrix")
    steps = max(1, min(int(ns_steps), len(POLAR_EXPRESS_COEFFS)))
    norm_f = float(np.linalg.norm(mat, ord="fro"))
    X = mat / (norm_f * 1.02 + 1e-6)
    tall = mat.shape[0] > mat.shape[1]
    for a, b, c in POLAR_EXPRESS_COEFFS[:steps]:
        if tall:
            A = X.T @ X
            B = b * A + c * (A @ A)
            X = a * X + X @ B
        else:
            A = X @ X.T
            B = b * A + c * (A @ A)
            X = a * X + B @ X
    return X


def normuon_cautious_update(
    params: np.ndarray,
    grad: np.ndarray,
    momentum_buf: np.ndarray,
    second_buf: np.ndarray,
    lr: float = 0.02,
    momentum: float = 0.95,
    beta2: float = 0.95,
    weight_decay: float = 0.01,
    ns_steps: int = 5,
) -> Dict[str, Any]:
    """karpathy/autoresearch (`train.py` lines 317-354):
    Nesterov momentum + Polar Express orthogonalization + NorMuon variance-preserving
    second-moment row scaling + cautious sign-aligned weight decay.
    """
    p = np.array(params, dtype=np.float64, copy=True)
    g_raw = np.asarray(grad, dtype=np.float64)
    m_buf = np.array(momentum_buf, dtype=np.float64, copy=True)
    v_buf = np.array(second_buf, dtype=np.float64, copy=True)

    m_buf = momentum * m_buf + (1.0 - momentum) * g_raw
    g_nesterov = g_raw + momentum * (m_buf - g_raw)
    g_orth = polar_express_orthogonalize_matrix(g_nesterov, ns_steps=ns_steps)

    red_axis = 1 if p.shape[0] >= p.shape[1] else 0
    v_mean = np.mean(g_orth ** 2, axis=red_axis, keepdims=True)
    red_size = g_orth.shape[red_axis]
    v_norm = float(np.sqrt(np.sum(v_mean) * red_size))
    v_buf = beta2 * v_buf + (1.0 - beta2) * v_mean
    step_scale = 1.0 / np.sqrt(np.maximum(v_buf, 1e-10))
    scaled_sq_sum = float(np.sum((v_mean * red_size) * (step_scale ** 2)))
    v_norm_new = max(math.sqrt(max(scaled_sq_sum, 0.0)), 1e-10)
    final_scale = step_scale * (v_norm / v_norm_new)
    g_upd = g_orth * final_scale

    cautious_mask = ((g_upd * p) >= 0.0).astype(np.float64)
    p_next = p - float(lr) * g_upd - float(lr) * float(weight_decay) * p * cautious_mask
    return {
        "params_next": p_next,
        "momentum_buf_next": m_buf,
        "second_buf_next": v_buf,
        "update_fro_norm": float(np.linalg.norm(p_next - p, ord="fro")),
        "ortho_condition_std": float(np.std(np.linalg.svd(g_orth, compute_uv=False))),
    }


def apply_resformer_ve_gate_and_softcap(
    v: np.ndarray,
    ve: np.ndarray,
    gate_logits: np.ndarray,
    raw_logits: np.ndarray,
    softcap: float = 15.0,
) -> Dict[str, np.ndarray]:
    """karpathy/autoresearch (`train.py` lines 83-87 & 282-285):
    ResFormer Value-Residual sigmoid gating (`v + 2*sigmoid(g)*ve`) and tanh logit softcap.
    """
    v_arr = np.asarray(v, dtype=np.float64)
    ve_arr = np.asarray(ve, dtype=np.float64)
    g_arr = np.asarray(gate_logits, dtype=np.float64)
    sig = 1.0 / (1.0 + np.exp(-np.clip(g_arr, -30.0, 30.0)))
    gate = 2.0 * sig
    v_out = v_arr + gate * ve_arr

    sc = max(float(softcap), 1e-4)
    logits_arr = np.asarray(raw_logits, dtype=np.float64)
    capped = sc * np.tanh(logits_arr / sc)
    return {"v_gated": v_out, "logits_softcapped": capped}


def solve_mpo_estep_kl_policy(
    q_values: Sequence[float],
    kl_epsilon: float = 0.1,
) -> Dict[str, Any]:
    """google-deepmind/acme (`mpo/learning.py`):
    Maximum a Posteriori Policy Optimisation (MPO) E-step dual convex optimization:
      min_{eta > 0} eta * eps + eta * log(mean_a exp((Q(s, a) - Q_max) / eta)) + Q_max
    Computes exact KL-bounded non-parametric target distribution q(a | s).
    """
    q = np.asarray(q_values, dtype=np.float64)
    if q.size == 0:
        raise ValueError("q_values must be non-empty")
    q_max = float(np.max(q))
    eps = max(float(kl_epsilon), 1e-4)

    def _dual(eta: float) -> float:
        e = max(float(eta), 1e-5)
        scaled = (q - q_max) / e
        return float(e * eps + e * math.log(float(np.mean(np.exp(scaled)))) + q_max)

    res = optimize.minimize_scalar(_dual, bounds=(1e-4, 50.0), method="bounded")
    eta_star = max(float(res.x), 1e-5)
    logits = (q - q_max) / eta_star
    probs = np.exp(logits)
    probs /= np.sum(probs)
    k = float(q.size)
    kl_unif = float(np.sum(np.where(probs > 1e-12, probs * np.log(probs * k), 0.0)))
    return {
        "eta_star": eta_star,
        "policy_probs": [float(p) for p in probs],
        "expected_q": float(np.sum(probs * q)),
        "kl_to_uniform": kl_unif,
        "dual_value": float(res.fun),
    }


def compute_crr_advantage_weights(
    q_behavior: Sequence[float],
    q_sampled_actions: np.ndarray | Sequence[Sequence[float]],
    mode: str = "exp",
    beta: float = 1.0,
    ratio_upper_bound: float = 20.0,
) -> Dict[str, Any]:
    """google-deepmind/acme (`crr/losses.py` lines 33-85):
    Critic Regularized Regression (CRR) offline policy filtration weights:
      A(s, a) = Q(s, a) - mean_k Q(s, a_k)
      w_exp = min(exp(A / beta), ratio_upper_bound)
      w_ind = I(A > 0)
    """
    qb = np.asarray(q_behavior, dtype=np.float64)
    qs = np.asarray(q_sampled_actions, dtype=np.float64)
    if qs.ndim != 2 or qs.shape[0] != qb.shape[0]:
        raise ValueError("Expected q_sampled_actions shape (batch, num_samples)")
    v_est = np.mean(qs, axis=1)
    adv = qb - v_est
    if mode.lower() == "indicator":
        weights = (adv > 0.0).astype(np.float64)
    else:
        b = max(float(beta), 1e-6)
        weights = np.minimum(np.exp(np.clip(adv / b, -40.0, 40.0)), float(ratio_upper_bound))
    return {
        "advantages": [float(x) for x in adv],
        "weights": [float(x) for x in weights],
        "mean_advantage": float(np.mean(adv)),
        "retained_fraction": float(np.mean(adv > 0.0)),
    }


def run_ars_blackbox_policy_search(
    objective_fn: Callable[[np.ndarray], float],
    init_theta: Sequence[float],
    num_iters: int = 25,
    num_directions: int = 12,
    top_directions: int = 6,
    step_size: float = 0.05,
    noise_std: float = 0.04,
    seed: int = 20261124,
) -> Dict[str, Any]:
    """google-deepmind/acme (`ars/learning.py` lines 124-223):
    Augmented Random Search (Mania et al. 2018) with antithetic perturbations,
    top-direction filtering, and reward-std scaling for derivative-free policy optimization.
    """
    theta = np.array(init_theta, dtype=np.float64, copy=True)
    dim = int(theta.size)
    rng = np.random.default_rng(int(seed))
    n_dir = max(2, int(num_directions))
    k_top = max(1, min(int(top_directions), n_dir))

    init_score = float(objective_fn(theta))
    best_theta = theta.copy()
    best_score = init_score
    history: List[float] = [init_score]

    for _ in range(max(1, int(num_iters))):
        deltas = rng.standard_normal(size=(n_dir, dim))
        scored: List[Tuple[float, float, float, int]] = []
        for i in range(n_dir):
            r_fwd = float(objective_fn(theta + float(noise_std) * deltas[i]))
            r_rev = float(objective_fn(theta - float(noise_std) * deltas[i]))
            scored.append((max(r_fwd, r_rev), r_fwd, r_rev, i))
        scored.sort(key=lambda x: x[0], reverse=True)
        top = scored[:k_top]

        all_rewards = []
        grad_sum = np.zeros(dim, dtype=np.float64)
        for _, r_fwd, r_rev, idx in top:
            all_rewards.extend([r_fwd, r_rev])
            grad_sum += deltas[idx] * (r_fwd - r_rev)
        r_std = max(float(np.std(all_rewards)), 1e-6)
        theta = theta + (float(step_size) / (k_top * r_std)) * grad_sum
        cur_score = float(objective_fn(theta))
        history.append(cur_score)
        if cur_score > best_score:
            best_score = cur_score
            best_theta = theta.copy()

    return {
        "init_score": init_score,
        "final_score": float(history[-1]),
        "best_score": best_score,
        "best_theta": [float(x) for x in best_theta],
        "history": history,
        "improved": bool(best_score > init_score + 1e-9),
    }


def compute_reinforce_plus_plus_loss(
    logprobs_new: Sequence[float],
    logprobs_old: Sequence[float],
    logprobs_ref: Sequence[float],
    rewards: Sequence[float],
    clip_ratio: float = 0.2,
    beta_kl: float = 0.01,
) -> Dict[str, float]:
    """SkyworkAI/DeepResearchAgent (`src/optimizer/reinforce_plus_plus_optimizer.py`):
    REINFORCE++ with per-sample ref-policy KL penalty, global batch advantage standardization,
    and clipped PPO policy-gradient surrogate (no critic network required).
    """
    lp_n = np.asarray(logprobs_new, dtype=np.float64)
    lp_o = np.asarray(logprobs_old, dtype=np.float64)
    lp_r = np.asarray(logprobs_ref, dtype=np.float64)
    rew = np.asarray(rewards, dtype=np.float64)
    kl_pen = lp_n - lp_r
    adj_returns = rew - float(beta_kl) * kl_pen
    std_ret = max(float(np.std(adj_returns)), 1e-6)
    adv = (adj_returns - float(np.mean(adj_returns))) / std_ret
    ratio = np.exp(np.clip(lp_n - lp_o, -10.0, 10.0))
    eps = max(float(clip_ratio), 1e-4)
    surr1 = ratio * adv
    surr2 = np.clip(ratio, 1.0 - eps, 1.0 + eps) * adv
    policy_loss = -float(np.mean(np.minimum(surr1, surr2)))
    return {
        "policy_loss": policy_loss,
        "mean_kl": float(np.mean(kl_pen)),
        "mean_adjusted_return": float(np.mean(adj_returns)),
        "clip_fraction": float(np.mean(np.abs(ratio - 1.0) > eps)),
    }


def evaluate_quant_factor_ic_icir(
    factor_matrix: np.ndarray | Sequence[Sequence[float]],
    forward_returns: Sequence[float],
    feature_names: Sequence[str],
    period_ids: Sequence[Any],
    min_period_samples: int = 12,
) -> Dict[str, Any]:
    """microsoft/RD-Agent (`app/benchmark/factor/`):
    Compute per-period cross-sectional Pearson IC, Spearman RankIC, ICIR (= mean/std),
    RankICIR, and positive-IC period hit rate across a panel of quant/NFL factors.
    """
    X = np.asarray(factor_matrix, dtype=np.float64)
    y = np.asarray(forward_returns, dtype=np.float64)
    pids = np.asarray(list(period_ids))
    if X.ndim != 2 or X.shape[0] != y.shape[0] or X.shape[1] != len(feature_names):
        raise ValueError("Aligned factor_matrix (N, F), forward_returns (N,), and feature_names (F,) required")

    uniq_periods = np.unique(pids)
    rows: List[Dict[str, Any]] = []
    for f_idx, fname in enumerate(feature_names):
        col = X[:, f_idx]
        ic_list: List[float] = []
        ric_list: List[float] = []
        for per in uniq_periods:
            mask = (pids == per) & np.isfinite(col) & np.isfinite(y)
            if int(np.sum(mask)) < int(min_period_samples):
                continue
            xc = col[mask]
            yc = y[mask]
            if np.std(xc) <= 1e-12 or np.std(yc) <= 1e-12:
                continue
            ic = float(np.corrcoef(xc, yc)[0, 1])
            ric = float(stats.spearmanr(xc, yc).statistic)
            if math.isfinite(ic):
                ic_list.append(ic)
            if math.isfinite(ric):
                ric_list.append(ric)
        if not ic_list:
            continue
        ic_arr = np.asarray(ic_list, dtype=np.float64)
        ric_arr = np.asarray(ric_list, dtype=np.float64) if ric_list else ic_arr
        m_ic = float(np.mean(ic_arr))
        s_ic = float(np.std(ic_arr))
        m_ric = float(np.mean(ric_arr))
        s_ric = float(np.std(ric_arr))
        rows.append(
            {
                "factor": str(fname),
                "periods": int(ic_arr.size),
                "mean_ic": m_ic,
                "icir": float(m_ic / max(s_ic, 1e-9)),
                "mean_rank_ic": m_ric,
                "rank_icir": float(m_ric / max(s_ric, 1e-9)),
                "abs_icir": float(abs(m_ic / max(s_ic, 1e-9))),
                "positive_ic_rate": float(np.mean(ic_arr > 0.0)),
            }
        )

    rows.sort(key=lambda r: r["abs_icir"], reverse=True)
    return {"factors_evaluated": len(rows), "leaderboard": rows}


def compute_step_logprob_perplexity_trigger(
    token_top_logprobs: Sequence[Sequence[float]],
    think_slice: Tuple[int, int] | None = None,
    tool_slice: Tuple[int, int] | None = None,
    branch_ppl_threshold: float = 2.5,
) -> Dict[str, Any]:
    """Alibaba-NLP/DeepResearch (`ParallelMuse/functionality_specified_partial_rollout.py`):
    Compute token Shannon entropies -> segment perplexities (`think_ppl`, `tool_call_ppl`,
    `all_ppl`) and trigger speculative branching when step perplexity exceeds threshold.
    """
    entropies: List[float] = []
    for lp_seq in token_top_logprobs:
        vals = np.asarray(lp_seq, dtype=np.float64)
        if vals.size == 0:
            continue
        p = np.exp(vals - np.max(vals))
        p /= np.sum(p)
        entropies.append(float(-np.sum(p * np.log(np.maximum(p, 1e-12)))))

    if not entropies:
        return {"think_ppl": -1.0, "tool_call_ppl": -1.0, "all_ppl": -1.0, "should_branch": False}
    ent_arr = np.asarray(entropies, dtype=np.float64)
    all_ppl = float(math.exp(float(np.mean(ent_arr))))
    think_ppl = (
        float(math.exp(float(np.mean(ent_arr[think_slice[0] : think_slice[1]]))))
        if think_slice and think_slice[1] > think_slice[0]
        else -1.0
    )
    tool_ppl = (
        float(math.exp(float(np.mean(ent_arr[tool_slice[0] : tool_slice[1]]))))
        if tool_slice and tool_slice[1] > tool_slice[0]
        else -1.0
    )
    trigger = (tool_ppl > branch_ppl_threshold) or (all_ppl > branch_ppl_threshold)
    return {
        "think_ppl": think_ppl,
        "tool_call_ppl": tool_ppl,
        "all_ppl": all_ppl,
        "should_branch": bool(trigger),
    }


def fold_agent_step_history(
    steps: Sequence[Dict[str, Any]],
    fold_ranges: Sequence[Tuple[int, int, str]] = (),
) -> str:
    """Alibaba-NLP/DeepResearch (`AgentFold/infer.py` lines 147-165):
    Fold historical contiguous steps `(start, end, summary)` into compact blocks while
    keeping uncompressed steps and the latest active `[Step k]` intact.
    """
    covered = set()
    items: List[Tuple[int, str]] = []
    for s, e, summary in fold_ranges:
        s_i, e_i = int(s), int(e)
        for k in range(s_i, e_i + 1):
            covered.add(k)
        header = f"[Compressed Step {s_i}]" if s_i == e_i else f"[Compressed Steps {s_i}-{e_i}]"
        items.append((s_i, f"{header}\n{str(summary).strip()}"))

    max_step = max((int(st.get("step_id", idx + 1)) for idx, st in enumerate(steps)), default=0)
    for idx, st in enumerate(steps):
        sid = int(st.get("step_id", idx + 1))
        if sid in covered:
            continue
        header = f"[Step {sid}]" if sid == max_step else f"[Compressed Step {sid}]"
        items.append((sid, f"{header}\n{str(st.get('content', '')).strip()}"))

    items.sort(key=lambda x: x[0])
    return "\n\n".join(text for _, text in items)


def build_agent_r_revision_pairs(
    trajectories: Sequence[Dict[str, Any]],
    beta_margin: float = 0.15,
) -> List[Dict[str, Any]]:
    """ByteDance-Seed/Agent-R (`path_collection.py` lines 34-160):
    Construct contrastive self-revision training pairs `(bad_traj -> revision_thought -> good_recovery)`
    where `good.value - bad.value > beta_margin`. Masks loss on bad prefix (`loss=False`) and
    focuses gradient on revision + recovery suffix (`loss=True`).
    """
    sorted_t = sorted(trajectories, key=lambda t: float(t.get("value", 0.0)), reverse=True)
    pairs: List[Dict[str, Any]] = []
    for good in sorted_t:
        for bad in sorted_t:
            margin = float(good.get("value", 0.0)) - float(bad.get("value", 0.0))
            if margin <= float(beta_margin):
                continue
            bad_steps = list(bad.get("steps", []))
            good_steps = list(good.get("steps", []))
            # Identify first divergent / low-quality step
            div_idx = 0
            for k in range(min(len(bad_steps), len(good_steps))):
                if bad_steps[k] == good_steps[k]:
                    div_idx = k + 1
                else:
                    break
            messages = []
            for st in bad_steps[: max(1, div_idx + 1)]:
                messages.append({"role": "assistant", "content": str(st), "loss": False})
            messages.append(
                {
                    "role": "assistant",
                    "content": "Thought: Previous step deviated from calibrated optimal evidence; revising path cleanly.",
                    "loss": True,
                }
            )
            for st in good_steps[div_idx:]:
                messages.append({"role": "assistant", "content": str(st), "loss": True})
            pairs.append(
                {
                    "bad_id": str(bad.get("id", "")),
                    "good_id": str(good.get("id", "")),
                    "value_margin": float(margin),
                    "divergence_step": int(div_idx),
                    "messages": messages,
                }
            )
    return pairs


def crawl_citation_graph_with_selector(
    seed_ids: Sequence[str],
    graph_edges: Dict[str, Sequence[str]],
    selector_scores: Dict[str, float],
    expand_layers: int = 2,
    score_threshold: float = 0.5,
) -> Dict[str, Any]:
    """bytedance/pasa (`paper_agent.py` lines 80-160):
    Deduplicated multi-layer BFS citation/reference expansion retaining nodes with
    `selector_scores[id] > score_threshold`.
    """
    touched: set[str] = set()
    selected: List[str] = []
    q = deque((str(sid), 0) for sid in seed_ids)
    while q:
        nid, depth = q.popleft()
        if nid in touched:
            continue
        touched.add(nid)
        sc = float(selector_scores.get(nid, 0.0))
        if sc > float(score_threshold):
            selected.append(nid)
        if depth < int(expand_layers) and sc > float(score_threshold):
            for nxt in graph_edges.get(nid, ()):
                if str(nxt) not in touched:
                    q.append((str(nxt), depth + 1))
    return {"touched_count": len(touched), "selected_ids": selected}


__all__ = [
    "POLAR_EXPRESS_COEFFS",
    "polar_express_orthogonalize_matrix",
    "normuon_cautious_update",
    "apply_resformer_ve_gate_and_softcap",
    "solve_mpo_estep_kl_policy",
    "compute_crr_advantage_weights",
    "run_ars_blackbox_policy_search",
    "compute_reinforce_plus_plus_loss",
    "evaluate_quant_factor_ic_icir",
    "compute_step_logprob_perplexity_trigger",
    "fold_agent_step_history",
    "build_agent_r_revision_pairs",
    "crawl_citation_graph_with_selector",
]
