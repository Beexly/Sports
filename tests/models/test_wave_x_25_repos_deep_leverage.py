"""Wave X tests: 25 GitHub RL/autoresearch/deep-research repositories, GPL quarantine,
all 18 clean-room kernels/harnesses, additive LanceDB recall, and ASCII/path hygiene.
"""
from __future__ import annotations

import pytest
import hashlib
import json
import re
from pathlib import Path

from intelligence.corpus.lancedb_hybrid_mind_rag import query_mind_hybrid
from intelligence.eval.wave_x_research_harness_and_preflight import (
    compute_p0_p1_citation_f1,
    decode_sse_or_mojibake_payload,
    evaluate_deterministic_trace_checks,
    plan_rate_limited_x_queries,
    scan_ai_artifact_residue,
    score_verifiable_grpo_completion,
    validate_mcp_acceptance_cases,
    validate_orx_plan_and_metrics,
)
from intelligence.features.wave_x_deep_research_rl_and_eval_kernels import (
    compress_and_vote_reasoning_trajectories,
    compute_breadth_depth_research_budget,
    compute_cql_conservative_q_penalty,
    compute_crawler_efficiency_reward,
    compute_per_importance_weights,
    compute_quantile_huber_bellman_loss,
    evaluate_autoresearch_experiment_step,
    schedule_costeer_evolution_tasks,
    schedule_pert_task_dag,
    select_mcts_puct_child,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_wave_x_rl_mcts_dag_and_autoresearch_kernels() -> None:
    cql = compute_cql_conservative_q_penalty(
        [0.4, 0.2],
        [[0.4, 0.9, 0.1], [0.2, 0.8, 0.5]],
        cql_alpha=1.0,
    )
    assert cql["cql_penalty"] > 0.0
    assert cql["mean_lse_q"] > cql["mean_behavior_q"]

    qr = compute_quantile_huber_bellman_loss(
        [[0.1, 0.2, 0.3], [0.0, 0.5, 1.0]],
        [[0.15, 0.25, 0.35], [0.05, 0.55, 1.05]],
    )
    assert qr["num_atoms"] == 3.0
    assert qr["quantile_huber_loss"] > 0.0

    pw = compute_per_importance_weights([0.9, 0.3, 0.1], exponent=0.5)
    assert max(pw) == 1.0 and pw[2] > pw[0]

    assert select_mcts_puct_child([{"visits": 4, "value": 3.0}, {"visits": 0, "value": 0.0}], 4) == 1
    assert select_mcts_puct_child([{"visits": 4, "value": 3.0}, {"visits": 4, "value": 1.0}], 8) == 0

    cr = compute_crawler_efficiency_reward(
        [{"title": "Paper A", "select_score": 0.9}, {"title": "Paper B", "select_score": 0.2}],
        ["Paper A"],
    )
    assert abs(cr["crawler_reward"] - 0.8) < 1e-9
    assert cr["selected_f1"] == 1.0

    keep = evaluate_autoresearch_experiment_step(0.250, 0.245, delta_loc=-5)
    disc = evaluate_autoresearch_experiment_step(0.250, 0.251, delta_loc=40)
    crsh = evaluate_autoresearch_experiment_step(0.250, 0.0, delta_loc=0, crashed=True)
    assert keep["status"] == "keep" and disc["status"] == "discard" and crsh["status"] == "crash"

    pert = schedule_pert_task_dag(
        [
            {"id": "a", "after": [], "est_ms": 10},
            {"id": "b", "after": ["a"], "est_ms": 20},
            {"id": "c", "after": ["a"], "est_ms": 15},
            {"id": "d", "after": ["b", "c"], "est_ms": 5},
        ]
    )
    assert pert["waves"] == [["a"], ["b", "c"], ["d"]]
    assert pert["parallel_speedup"] > 1.2

    cos = schedule_costeer_evolution_tasks(["t1", "t2", "t3"], ["t1"], ["t2"], improve_mode=True)
    assert cos["reused_from_knowledge"] == ["t1"] and cos["queued_for_evolution"] == ["t2"]

    vot = compress_and_vote_reasoning_trajectories(
        [
            {"text": "<think>hidden</think>\nClean step", "answer": "CHI -2.5", "confidence": 0.7},
            {"text": "Clean step 2", "answer": "uncertain or skip", "confidence": 0.99},
        ]
    )
    assert vot["selected_answer"] == "CHI -2.5"
    assert "<think>" not in vot["cleaned_traces"][0]

    bd = compute_breadth_depth_research_budget(2, 5, 2)
    assert bd == {"should_continue": 1, "next_depth": 1, "next_breadth": 3}


def test_wave_x_eval_preflight_mcp_and_sse() -> None:
    dirty = scan_ai_artifact_residue("As an AI language model, [INSERT PICK HERE]")
    assert dirty["clean"] is False and dirty["counts"]["BLOCKER"] == 2
    assert scan_ai_artifact_residue("Clean football trench matchup report.")["clean"] is True

    cit = compute_p0_p1_citation_f1(["Paper1", "Paper2"], ["Paper1"], ["Paper2"])
    assert cit["p0_recall"] == 1.0 and cit["citation_f1"] == 1.0

    grpo = score_verifiable_grpo_completion("<reasoning>ok</reasoning><answer>12.5</answer>", 12.5)
    assert grpo["total_reward"] == 2.5

    mcp = validate_mcp_acceptance_cases(
        [{"name": "ok1", "tool": "search", "arguments": {"q": "nfl"}, "expected_subset": {"ok": True}}],
        expected_tools=["search"],
    )
    assert mcp["valid"] is True

    tr = evaluate_deterministic_trace_checks(
        ["trajectory_contains:Verified", "trajectory_not_contains:LEAK"],
        "Verified clean pass.",
    )
    assert tr["all_passed"] is True

    orx_bad = validate_orx_plan_and_metrics(["a", "a"], {"bad-key": True})
    assert orx_bad["valid"] is False
    assert validate_orx_plan_and_metrics(["ingest", "eval"], {"val_brier": 0.24})["valid"] is True

    sse = decode_sse_or_mojibake_payload('data: {"result":{"content":[{"text":"{\\"alpha\\": 1}"}]}}')
    assert sse["ok"] is True and sse["payload"]["alpha"] == 1

    xp = plan_rate_limited_x_queries(["@AdamSchefter", "@RapSheet"], since_window="1h")
    assert xp["within_15m_quota"] is True and xp["query_count"] == 2


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_wave_x_catalog_matrix_lancedb_and_hygiene() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_x_25_github_repos_catalog_2026_11_23.json"
    ev_p = REPO_ROOT / "data" / "eval" / "wave_x_25_github_repos_benchmark_2026_11_23.json"
    sh_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_x_25_github_research_rl_repos.jsonl"
    doc_p = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-23" / "wave_x_25_github_repos_deep_leverage_audit_2026_11_23.md"
    mod1 = REPO_ROOT / "intelligence" / "features" / "wave_x_deep_research_rl_and_eval_kernels.py"
    mod2 = REPO_ROOT / "intelligence" / "eval" / "wave_x_research_harness_and_preflight.py"

    for p in (cat_p, ev_p, sh_p, doc_p, mod1, mod2):
        assert p.is_file(), f"Missing {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {p}"
        assert not re.search(r"C:\\Users|C:/Users", txt, re.I), f"Local user path leak in {p}"
        assert not re.search(r"(ssn|password|divorce|mortgage|baxley|charcuterie)", txt, re.I)

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["repo_count"] == 25
    assert cat["cloned_count"] == 25
    by_slug = {r["slug"]: r for r in cat["repos"]}
    assert by_slug["google-deepmind/lab"]["license_verified"] == "GPL-2.0"
    assert by_slug["google-deepmind/lab"]["production_allowed"] is False
    assert by_slug["google-deepmind/lab"]["learn_and_reason_only"] is True
    assert by_slug["karpathy/autoresearch"]["production_allowed"] is True

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk
    eq_ids = {e.get("id") for e in mat.get("equations", [])}
    assert {f"EQ-WX-00{i}" for i in range(1, 8)}.issubset(eq_ids)

    ev = json.loads(ev_p.read_text(encoding="utf-8"))
    assert ev["lancedb_index_summary"]["doc_count"] >= 20000
    hits = query_mind_hybrid("Conservative Q-Learning CQL penalty", top_k=5)
    assert len(hits) == 5
