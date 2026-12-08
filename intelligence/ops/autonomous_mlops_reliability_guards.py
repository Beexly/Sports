"""Autonomous MLOps Drift Retraining, CTTL ESRL Guards, Provenance DAG & Reliability Verifiers.

Compiled cleanly under INGEST-AND-LEARN from 2025-2026 arXiv systems & MLOps literature:
  - arXiv:2611.10313 (DARE): Conservative {defer, fine_tune} LinUCB retraining policy
    aligned strictly to rolling Brier/F1 deltas and wall-clock update cost with delayed-label guards.
  - arXiv:2611.37206 (ESRL): Population perturbation consensus ValidityGate (>= p_max),
    frozen theta_0 KL divergence anchor, and target guard-set Brier regression veto.
  - arXiv:2610.39981 (TRACEs), arXiv:2608.17824, arXiv:2609.21162: Artifact-embedded UUID
    provenance, Kahn topological DAG acyclicity, atomic config tuple c=(k,d,f,theta,p,e),
    and explicit Level B-D decision provenance checks.
  - arXiv:2608.29615, arXiv:2609.35316, arXiv:2604.01954: Bounded transition T(X_t, e)
    with explicit retry budget B_t(e), exposure-adjusted quasi-Poisson overdispersion SE_Q,
    and cost/makespan SLA compliance checks.
  - arXiv:2611.33700 (Sports Agent): Multi-event support threshold supp >= lambda_supp before
    harness edits and non-inferiority simplification guard score(H_cons) >= score(H_win) - eps_NI.
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Sequence

import numpy as np


def score_dare_linucb_retrain_trigger(
    psi_report: Mapping[str, Any],
    brier_delta_rolling: float,
    ece_delta_rolling: float,
    labels_settled_frac: float,
    est_update_wall_sec: float,
    linucb_state: Optional[Mapping[str, Any]] = None,
    *,
    alpha: float = 0.25,
    w_cost: float = 0.35,
    lambda_act: float = 0.15,
    lambda_def: float = 0.08,
    tau_d: float = 0.25,
    min_settled_frac: float = 0.60,
) -> Dict[str, Any]:
    """Run arXiv:2611.10313 DARE conservative {defer, fine_tune} LinUCB retraining decision."""
    feat_psis = [float(v.get("psi", 0.0)) for v in (psi_report.get("features") or {}).values()]
    max_psi = max(feat_psis) if feat_psis else 0.0
    mean_psi = float(np.mean(feat_psis)) if feat_psis else 0.0

    if float(labels_settled_frac) < float(min_settled_frac):
        return {
            "action": "defer",
            "reason": "DELAYED_LABELS_BELOW_MIN_SETTLED_FRAC",
            "max_psi": round(max_psi, 4),
            "labels_settled_frac": round(float(labels_settled_frac), 4),
        }

    x = np.array(
        [
            1.0,
            max_psi,
            mean_psi,
            float(brier_delta_rolling),
            float(ece_delta_rolling),
            min(1.0, max(0.0, float(est_update_wall_sec) / 600.0)),
        ],
        dtype=np.float64,
    )
    dim = len(x)
    state = linucb_state or {}
    scores: Dict[str, float] = {}
    for arm in ("defer", "fine_tune"):
        a_mat = np.asarray(state.get(f"A_{arm}", np.eye(dim)), dtype=np.float64)
        b_vec = np.asarray(state.get(f"b_{arm}", np.zeros(dim)), dtype=np.float64)
        a_inv = np.linalg.pinv(a_mat)
        theta = a_inv @ b_vec
        ucb = float(theta @ x + float(alpha) * np.sqrt(max(0.0, float(x @ a_inv @ x))))
        scores[arm] = ucb

    # Conservative default prior when LinUCB state is cold-started (identity A, zero b):
    # only override defer if drift + calibration decay clearly outweigh compute cost
    if state:
        action = "fine_tune" if scores["fine_tune"] > scores["defer"] else "defer"
    else:
        net_trigger = max_psi - float(tau_d) + 2.0 * float(brier_delta_rolling) - float(w_cost) * x[5] - float(lambda_act)
        action = "fine_tune" if net_trigger > 0.0 else "defer"

    return {
        "action": action,
        "ucb_scores": {k: round(v, 5) for k, v in scores.items()},
        "max_psi": round(max_psi, 4),
        "reward_spec": {
            "w_cost": float(w_cost),
            "lambda_act": float(lambda_act),
            "lambda_def": float(lambda_def),
            "tau_d": float(tau_d),
        },
    }


def evaluate_esrl_tta_stability_guard(
    perturbed_answers: Sequence[Any],
    kl_vs_frozen_ref: Sequence[float],
    guard_set_brier_before: float,
    guard_set_brier_after: float,
    *,
    p_max: float = 0.65,
    max_kl_nats: float = 0.15,
    max_guard_brier_reg: float = 0.0002,
) -> Dict[str, Any]:
    """Enforce arXiv:2611.37206 ESRL ValidityGate consensus, frozen theta_0 KL bound & guard-set check."""
    n = len(perturbed_answers)
    if n == 0 or len(kl_vs_frozen_ref) != n:
        return {
            "update_allowed": False,
            "reason": "EMPTY_OR_MISMATCHED_POPULATION",
            "reasons": ["EMPTY_OR_MISMATCHED_POPULATION"],
        }

    counts: Dict[Any, int] = {}
    for a in perturbed_answers:
        counts[a] = counts.get(a, 0) + 1
    top_ans, top_cnt = max(counts.items(), key=lambda kv: kv[1])
    consensus_ratio = top_cnt / float(n)
    mean_kl = float(np.mean(np.asarray(kl_vs_frozen_ref, dtype=np.float64)))
    brier_delta = float(guard_set_brier_after) - float(guard_set_brier_before)

    reasons: List[str] = []
    if consensus_ratio < float(p_max):
        reasons.append(f"LOW_CONSENSUS:{consensus_ratio:.3f}<{p_max}")
    if mean_kl > float(max_kl_nats):
        reasons.append(f"KL_ANCHOR_EXCEEDED:{mean_kl:.4f}>{max_kl_nats}")
    if brier_delta > float(max_guard_brier_reg):
        reasons.append(f"GUARD_SET_REGRESSION:+{brier_delta:.5f}>{max_guard_brier_reg}")

    return {
        "update_allowed": len(reasons) == 0,
        "majority_answer": top_ans,
        "consensus_ratio": round(consensus_ratio, 4),
        "mean_kl_nats": round(mean_kl, 5),
        "guard_brier_delta": round(brier_delta, 6),
        "reasons": reasons,
    }


def verify_embedded_provenance_dag_and_config(
    artifacts: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """Verify arXiv:2610.39981 TRACEs embedded provenance, Kahn DAG acyclicity & 2608.17824 c=(k,d,f,theta,p,e)."""
    required_embed_keys = (
        "uuid",
        "inputs",
        "application",
        "execution_command",
        "sha256",
        "timestamp",
        "config_tuple",
        "decision_context",
    )
    required_tuple_keys = ("k_commit", "d_snapshot", "f_features", "theta_weights", "p_prompt", "e_env")
    by_uuid: Dict[str, Mapping[str, Any]] = {}
    violations: List[str] = []

    for idx, art in enumerate(artifacts):
        uid = str(art.get("uuid") or "")
        if not uid or uid in by_uuid:
            violations.append(f"artifact[{idx}]:missing_or_duplicate_uuid")
            continue
        by_uuid[uid] = art
        missing = [k for k in required_embed_keys if k not in art or art[k] in (None, "")]
        if missing:
            violations.append(f"{uid}:missing_embedded_fields:{missing}")
        cfg = art.get("config_tuple") or {}
        missing_cfg = [ck for ck in required_tuple_keys if ck not in cfg]
        if missing_cfg:
            violations.append(f"{uid}:incomplete_tripartite_c:{missing_cfg}")

    indegree: Dict[str, int] = {uid: 0 for uid in by_uuid}
    children: Dict[str, List[str]] = {uid: [] for uid in by_uuid}
    for uid, art in by_uuid.items():
        for parent_uid in (art.get("inputs") or []):
            p_str = str(parent_uid)
            if p_str not in by_uuid:
                violations.append(f"{uid}:dangling_parent_uuid:{p_str}")
            else:
                indegree[uid] += 1
                children[p_str].append(uid)

    queue = [u for u, deg in indegree.items() if deg == 0]
    visited = 0
    topo_order: List[str] = []
    while queue:
        cur = queue.pop(0)
        visited += 1
        topo_order.append(cur)
        for nxt in children[cur]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)

    dag_acyclic = visited == len(by_uuid)
    if not dag_acyclic:
        violations.append(f"DAG_CYCLE_DETECTED:visited={visited}/total={len(by_uuid)}")

    return {
        "ok": len(violations) == 0,
        "artifact_count": len(by_uuid),
        "dag_acyclic": dag_acyclic,
        "topological_order": topo_order,
        "violations": violations,
    }


def evaluate_evidence_gated_transition_and_exposure_rate(
    predicates: Mapping[str, bool],
    retry_budget_remaining: int,
    incident_counts: Sequence[float],
    exposures: Sequence[float],
    *,
    max_sla_makespan_sec: float,
    observed_makespan_sec: float,
) -> Dict[str, Any]:
    """Run arXiv:2608.29615 T(X_t,e) state transition + 2609.35316 quasi-Poisson SE_Q + 2604.01954 SLA gate."""
    all_predicates_ok = bool(predicates) and all(bool(v) for v in predicates.values())
    sla_ok = float(observed_makespan_sec) <= float(max_sla_makespan_sec)
    gate_passed = all_predicates_ok and sla_ok

    if gate_passed:
        transition = "FORWARD_VERIFIED"
        next_budget = int(retry_budget_remaining)
    elif int(retry_budget_remaining) > 0:
        transition = "BOUNDED_CORRECTION_OR_ADAPTATION"
        next_budget = int(retry_budget_remaining) - 1
    else:
        transition = "AUDITABLE_TERMINAL_FAILURE"
        next_budget = 0

    y = np.asarray(incident_counts, dtype=np.float64)
    exp_arr = np.maximum(np.asarray(exposures, dtype=np.float64), 1e-9)
    total_exp = float(np.sum(exp_arr))
    rate_hat = float(np.sum(y) / total_exp) if total_exp > 0.0 else 0.0
    mu_hat = np.maximum(rate_hat * exp_arr, 1e-9)
    df = max(1, len(y) - 1)
    pearson_phi = float(np.sum(((y - mu_hat) ** 2) / mu_hat) / df) if len(y) > 1 else 1.0
    se_poisson = float(np.sqrt(np.sum(y)) / total_exp) if total_exp > 0.0 else 0.0
    se_quasi_poisson = float(se_poisson * np.sqrt(max(1.0, pearson_phi)))

    return {
        "transition": transition,
        "retry_budget_next": next_budget,
        "sla_ok": sla_ok,
        "failed_predicates": [k for k, v in predicates.items() if not v],
        "exposure_adjusted_failure_rate": round(rate_hat, 6),
        "pearson_overdispersion_phi": round(pearson_phi, 4),
        "se_quasi_poisson": round(se_quasi_poisson, 6),
    }


def check_harness_intent_and_non_inferiority(
    distinct_event_case_ids: Sequence[str],
    score_win: float,
    score_consolidated: float,
    *,
    lambda_supp: int = 3,
    eps_ni: float = 0.005,
) -> Dict[str, Any]:
    """Enforce arXiv:2611.33700 multi-event support supp >= lambda_supp & non-inferiority simplification guard."""
    supp = len({str(x).strip() for x in distinct_event_case_ids if str(x).strip()})
    ready_for_edit = supp >= int(lambda_supp)
    keep_consolidated = float(score_consolidated) >= (float(score_win) - float(eps_ni))
    return {
        "support_count": supp,
        "ready_for_edit": ready_for_edit,
        "selected_harness": "H_cons" if keep_consolidated else "H_win",
        "non_inferiority_passed": keep_consolidated,
        "margin": round(float(score_consolidated) - float(score_win), 6),
    }


__all__ = [
    "check_harness_intent_and_non_inferiority",
    "evaluate_esrl_tta_stability_guard",
    "evaluate_evidence_gated_transition_and_exposure_rate",
    "score_dare_linucb_retrain_trigger",
    "verify_embedded_provenance_dag_and_config",
]
