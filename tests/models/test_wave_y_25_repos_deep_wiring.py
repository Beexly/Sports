"""Wave Y tests: deep-source Karpathy Muon/ResFormer, Acme MPO/CRR/ARS, Skywork REINFORCE++,
RD-Agent IC/ICIR, Agent-R revision pairs, AgentFold, FreshQA, Meta ARE DAG, Paper-Orchestra SxS,
non-simulated learning deltas, X beat ranker, live AG-UI & LanceDB wiring, and ASCII hygiene.
"""
from __future__ import annotations

import pytest
import hashlib
import json
import re
from pathlib import Path
import numpy as np

from intelligence.corpus.lancedb_hybrid_mind_rag import query_mind_with_agentfold_context
from intelligence.eval.ag_ui_protocol_emitter import format_agui_sse_event
from intelligence.eval.wave_y_freshqa_are_sxs_and_beat_engine import (
    TradingDecisionMemoryBank,
    aggregate_multi_reviewer_sxs,
    compute_freshqa_temporal_breakdown,
    compute_non_simulated_learning_deltas,
    inspect_pdf_extractability,
    rank_x_beat_signals_with_ttl,
    verify_causal_event_dag_order,
)
from intelligence.features.wave_y_deep_source_rl_muon_and_factor_engine import (
    apply_resformer_ve_gate_and_softcap,
    build_agent_r_revision_pairs,
    compute_crr_advantage_weights,
    compute_reinforce_plus_plus_loss,
    compute_step_logprob_perplexity_trigger,
    crawl_citation_graph_with_selector,
    evaluate_quant_factor_ic_icir,
    fold_agent_step_history,
    normuon_cautious_update,
    polar_express_orthogonalize_matrix,
    run_ars_blackbox_policy_search,
    solve_mpo_estep_kl_policy,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_wave_y_muon_mpo_crr_ars_reinforce_icir_kernels() -> None:
    rng = np.random.default_rng(7)
    g = rng.standard_normal((12, 8))
    orth = polar_express_orthogonalize_matrix(g, ns_steps=5)
    svals = np.linalg.svd(orth, compute_uv=False)
    assert np.std(svals) < 0.25

    mu = normuon_cautious_update(np.ones((12, 8)) * 0.1, g, np.zeros((12, 8)), np.zeros((12, 1)))
    assert mu["update_fro_norm"] > 0.0

    rf = apply_resformer_ve_gate_and_softcap(np.ones(3), np.ones(3) * 0.5, np.zeros(3), np.array([50.0, -50.0]), softcap=15.0)
    assert np.allclose(rf["v_gated"], 1.5)
    assert np.max(np.abs(rf["logits_softcapped"])) <= 15.0

    mpo = solve_mpo_estep_kl_policy([0.1, 0.4, 0.9, 0.2], kl_epsilon=0.08)
    assert abs(sum(mpo["policy_probs"]) - 1.0) < 1e-6
    assert mpo["kl_to_uniform"] <= 0.085

    crr = compute_crr_advantage_weights([0.8, 0.2], [[0.4, 0.5], [0.5, 0.6]], mode="indicator")
    assert crr["weights"] == [1.0, 0.0]

    ars = run_ars_blackbox_policy_search(lambda th: -float(np.sum((th - 0.3) ** 2)), [0.0, 0.0], num_iters=20, noise_std=0.05)
    assert ars["improved"] is True and ars["best_score"] > ars["init_score"]

    rpp = compute_reinforce_plus_plus_loss([-0.3, -0.9], [-0.35, -0.85], [-0.32, -0.88], [1.0, 0.1])
    assert isinstance(rpp["policy_loss"], float)

    X = rng.standard_normal((120, 3))
    y = 0.6 * X[:, 0] + rng.normal(0.0, 0.3, size=120)
    p = np.repeat([2022, 2023, 2024], 40)
    ic_res = evaluate_quant_factor_ic_icir(X, y, ["sig", "noise1", "noise2"], p, min_period_samples=20)
    assert ic_res["leaderboard"][0]["factor"] == "sig"
    assert ic_res["leaderboard"][0]["icir"] > 2.0

    ppl = compute_step_logprob_perplexity_trigger([[-0.01, -5.0], [-1.1, -1.2]], think_slice=(0, 1), tool_slice=(1, 2), branch_ppl_threshold=1.8)
    assert ppl["should_branch"] is True

    folded = fold_agent_step_history(
        [{"step_id": 1, "content": "a"}, {"step_id": 2, "content": "b"}, {"step_id": 3, "content": "live"}],
        fold_ranges=[(1, 2, "Done 1-2")],
    )
    assert "[Compressed Steps 1-2]" in folded and "[Step 3]" in folded

    pairs = build_agent_r_revision_pairs(
        [{"id": "b", "value": 0.2, "steps": ["s0", "bad"]}, {"id": "g", "value": 0.9, "steps": ["s0", "good"]}]
    )
    assert len(pairs) == 1 and pairs[0]["messages"][0]["loss"] is False and pairs[0]["messages"][-1]["loss"] is True

    bfs = crawl_citation_graph_with_selector(["s"], {"s": ["a", "b"], "a": ["c"]}, {"s": 0.9, "a": 0.8, "b": 0.1, "c": 0.7})
    assert "c" in bfs["selected_ids"] and "b" not in bfs["selected_ids"]


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_wave_y_eval_harnesses_and_live_gse_wiring() -> None:
    fq = compute_freshqa_temporal_breakdown(
        [{"volatility": "fast_changing", "is_correct": True}, {"volatility": "false_premise", "is_correct": False}]
    )
    assert fq["by_volatility"]["fast_changing"]["accuracy"] == 1.0
    assert fq["overall_accuracy"] == 0.5

    dag_ok = verify_causal_event_dag_order([{"event": "a", "ts": 10.0}, {"event": "b", "ts": 20.0}], {"b": ["a"]}, kickoff_ts=50.0)
    dag_bad = verify_causal_event_dag_order([{"event": "a", "ts": 60.0}], {"a": []}, kickoff_ts=50.0)
    assert dag_ok["valid"] is True and dag_bad["valid"] is False

    sxs = aggregate_multi_reviewer_sxs([{"score": 80}, {"score": 90}], [{"prefer": "A"}, {"prefer": "B"}])
    assert sxs["mean_score"] == 85.0 and sxs["sxs_win_rate_a"] == 0.5

    assert compute_non_simulated_learning_deltas([], {"simulated": True, "metrics": {"roi": 0.1}})["excluded_from_learning"] is True
    real_d = compute_non_simulated_learning_deltas(
        [{"simulated": False, "market_type": "spread", "metrics": {"hit_rate": 0.50}}],
        {"simulated": False, "market_type": "spread", "metrics": {"hit_rate": 0.60}},
    )
    assert real_d["deltas"]["hit_rate"] == 20.0

    xr = rank_x_beat_signals_with_ttl(
        [{"id": "1", "conversation_id": "c1", "created_ts": 950.0, "likes": 100}, {"id": "2", "created_ts": 10.0, "likes": 999}],
        now_ts=1000.0,
        ttl_seconds=100.0,
    )
    assert xr["expired_pruned"] == 1 and xr["ranked_count"] == 1

    bank = TradingDecisionMemoryBank(max_summaries=2, max_insights=5)
    for i in range(3):
        bank.add_decision_outcome(f"d{i}", "total", 1.0 if i > 0 else -1.0, "lesson")
    assert bank.summarize()["summary_count"] == 2 and bank.summarize()["win_rate"] == 1.0

    assert inspect_pdf_extractability([40, 20], 4)["looks_scanned"] is True

    # Verify live AG-UI <think> & AI artifact blocker scrubbing
    sse = format_agui_sse_event("TEXT_MESSAGE_CONTENT", {"delta": "<think>internal</think>Clean view [INSERT LINE]", "selection": "HID"}, run_id="wave-y-test")
    assert "internal" not in sse and "HID" not in sse and "[REDACTED]" in sse

    # Verify live LanceDB + AgentFold wired helper
    res = query_mind_with_agentfold_context("Polar Express Muon", [{"step_id": 1, "content": "init"}], [(1, 1, "ok")], top_k=3)
    assert len(res["hits"]) == 3 and "[Compressed Step 1]" in res["folded_context"]


def test_wave_y_benchmark_matrix_lancedb_and_hygiene() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_y_25_repos_deep_wiring_catalog_2026_11_24.json"
    ev_p = REPO_ROOT / "data" / "eval" / "wave_y_25_repos_live_icir_ars_mpo_benchmark_2026_11_24.json"
    sh_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_24_wave_y_agent_r_revision_and_25repos_deep.jsonl"
    doc_p = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-24" / "wave_y_25_repos_deep_wiring_and_live_benchmark_2026_11_24.md"

    for p in (cat_p, ev_p, sh_p, doc_p):
        assert p.is_file(), f"Missing {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {p}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {p}"

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["skill_inventory"]["orchestra_skills_count"] >= 50
    assert "google-deepmind/lab" in cat["gpl2_quarantined_repos"]

    ev = json.loads(ev_p.read_text(encoding="utf-8"))
    assert ev["lancedb_index_summary"]["doc_count"] >= 20000
    bench = ev["live_10season_icir_and_ars_mpo_benchmark"]
    assert bench["n_settled_total"] >= 2000
    assert np.isfinite(bench["oos_2024_2026_ars_brier"]) and 0.15 < bench["oos_2024_2026_ars_brier"] < 0.30

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk
    eq_ids = {e.get("id") for e in mat.get("equations", [])}
    assert {f"EQ-WY-00{i}" for i in range(1, 9)}.issubset(eq_ids)
