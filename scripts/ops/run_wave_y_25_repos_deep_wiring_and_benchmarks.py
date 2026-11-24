"""Wave Y: Deep-Source Live Wiring & Real 10-Season NFL Benchmark Execution Across All 25
Submitted GitHub Repositories.

Executes:
1. RD-Agent Quant Factor IC / RankIC / ICIR leaderboard across all 9 causal families (F1..F9)
   on the real 10-season (2016-2026) NFL game matrix (`build_10season_causal_game_matrix`).
2. DeepMind Acme ARS black-box search + MPO KL-regularized policy + Karpathy autoresearch
   simplicity gate trained strictly on 2018-2023 and evaluated OOS on 2024-2026 (zero leakage).
3. Karpathy Polar Express Newton-Schulz + NorMuon optimizer, Acme CRR advantage filtration,
   Skywork REINFORCE++, ParallelMuse token-perplexity branching, PaSa citation BFS, NVIDIA
   FreshQA breakdown, Meta ARE causal DAG verifier, Paper-Orchestra SxS aggregator, darkzOGx
   non-simulated deltas, rohunvora X beat ranker, and TradingDecisionMemoryBank.
4. ByteDance Agent-R contrastive self-revision pair generation over real graded records
   (`data/corpus/grading_feedback_records.jsonl`).
5. Full Orchestra-Research/AI-Research-SKILLs (`SKILL.md`) catalog harvest + additive
   LanceDB Mind rebuild + `EQ-WY-001..008` registration with synchronized `matrix_sha256`.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.corpus.lancedb_hybrid_mind_rag import (
    DEFAULT_DB_DIR,
    _load_mind_documents,
    build_mind_index,
    optimize_lancedb_index_segments,
    query_mind_with_agentfold_context,
)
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
from intelligence.features.unified_10season_game_intelligence_engine import (
    build_10season_causal_game_matrix,
)
from intelligence.features.wave_x_deep_research_rl_and_eval_kernels import (
    evaluate_autoresearch_experiment_step,
)
from intelligence.features.wave_y_deep_source_rl_muon_and_factor_engine import (
    apply_resformer_ve_gate_and_softcap,
    build_agent_r_revision_pairs,
    compute_crr_advantage_weights,
    compute_reinforce_plus_plus_loss,
    compute_step_logprob_perplexity_trigger,
    crawl_citation_graph_with_selector,
    evaluate_quant_factor_ic_icir,
    normuon_cautious_update,
    polar_express_orthogonalize_matrix,
    run_ars_blackbox_policy_search,
    solve_mpo_estep_kl_policy,
)

USER_PATH_RE = re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\s\"',;]+", re.IGNORECASE)


def sanitize_ascii(text: str) -> str:
    norm = unicodedata.normalize("NFKD", str(text))
    txt = norm.encode("ascii", "ignore").decode("ascii")
    return USER_PATH_RE.sub("data/nflverse/pbp/repos_wave_x", txt)


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def run_live_10yr_icir_and_ars_mpo(df: pd.DataFrame) -> Dict[str, Any]:
    settled = df[(df["is_settled"] == True) & df["margin_vs_spread"].notna() & df["total_vs_line"].notna()].copy()
    feat_cols = [c for c in settled.columns if re.match(r"^f[1-9]_", c)]
    X = settled[feat_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
    y_spread_resid = settled["margin_vs_spread"].to_numpy(dtype=np.float64)
    y_total_resid = settled["total_vs_line"].to_numpy(dtype=np.float64)
    seasons = settled["season"].to_numpy()

    spread_ic = evaluate_quant_factor_ic_icir(X, y_spread_resid, feat_cols, seasons, min_period_samples=40)
    total_ic = evaluate_quant_factor_ic_icir(X, y_total_resid, feat_cols, seasons, min_period_samples=40)

    # Select top 4 causal total signals by train-period IC (2016-2023 ONLY -> zero OOS leakage)
    non_push = pd.to_numeric(settled["over_hit"], errors="coerce").notna().to_numpy()
    tr_mask = non_push & (seasons >= 2016) & (seasons <= 2023)
    te_mask = non_push & (seasons >= 2024) & (seasons <= 2026)
    tr_ic = evaluate_quant_factor_ic_icir(
        X[tr_mask], y_total_resid[tr_mask], feat_cols, seasons[tr_mask], min_period_samples=40
    )
    top_names = [r["factor"] for r in tr_ic["leaderboard"][:4]]
    top_idxs = [feat_cols.index(n) for n in top_names]

    mu_tr = np.mean(X[tr_mask][:, top_idxs], axis=0)
    sd_tr = np.maximum(np.std(X[tr_mask][:, top_idxs], axis=0), 1e-6)
    X_tr = (X[tr_mask][:, top_idxs] - mu_tr) / sd_tr
    X_te = (X[te_mask][:, top_idxs] - mu_tr) / sd_tr

    y_tr = settled.loc[tr_mask, "over_hit"].to_numpy(dtype=np.float64)
    y_te = settled.loc[te_mask, "over_hit"].to_numpy(dtype=np.float64)

    base_p_tr = np.full(y_tr.shape[0], float(np.mean(y_tr)))
    base_brier_tr = float(np.mean((base_p_tr - y_tr) ** 2))
    base_p_te = np.full(y_te.shape[0], float(np.mean(y_tr)))
    base_brier_te = float(np.mean((base_p_te - y_te) ** 2))

    # Optimize linear logit policy via Acme ARS (derivative-free) strictly on 2016-2023 train
    def _ars_obj(theta: np.ndarray) -> float:
        p = _sigmoid(theta[0] + X_tr @ theta[1:])
        brier = float(np.mean((p - y_tr) ** 2))
        l2 = 0.002 * float(np.sum(theta[1:] ** 2))
        return -(brier + l2)

    ars_res = run_ars_blackbox_policy_search(
        _ars_obj,
        init_theta=np.zeros(1 + len(top_idxs), dtype=np.float64),
        num_iters=30,
        num_directions=12,
        top_directions=6,
        step_size=0.05,
        noise_std=0.04,
    )
    best_th = np.asarray(ars_res["best_theta"], dtype=np.float64)
    ars_p_te = _sigmoid(best_th[0] + X_te @ best_th[1:])
    ars_brier_te = float(np.mean((ars_p_te - y_te) ** 2))
    ars_hit_te = float(np.mean((ars_p_te >= 0.5) == (y_te >= 0.5)))

    # Evaluate Karpathy autoresearch gate on OOS 2024-2026 improvement
    gate_res = evaluate_autoresearch_experiment_step(
        baseline_metric=base_brier_te,
        candidate_metric=ars_brier_te,
        delta_loc=len(top_idxs),
        lower_is_better=True,
        loc_simplicity_threshold=0.0001,
        description="ARS 4-factor Total Over calibration OOS 2024-2026",
    )

    # Apply Acme MPO E-step KL-bounded weighting across the 4 train-selected factors
    tr_abs_ics = [abs(r["mean_ic"]) * 10.0 for r in tr_ic["leaderboard"][:4]]
    mpo_weights = solve_mpo_estep_kl_policy(tr_abs_ics, kl_epsilon=0.08)

    return {
        "n_settled_total": int(settled.shape[0]),
        "n_train_2016_2023": int(np.sum(tr_mask)),
        "n_oos_2024_2026": int(np.sum(te_mask)),
        "spread_top_5_factors": spread_ic["leaderboard"][:5],
        "total_top_5_factors": total_ic["leaderboard"][:5],
        "ars_selected_train_factors": top_names,
        "ars_train_brier_init": base_brier_tr,
        "ars_train_brier_best": float(-ars_res["best_score"]),
        "oos_2024_2026_baseline_brier": base_brier_te,
        "oos_2024_2026_ars_brier": ars_brier_te,
        "oos_2024_2026_ars_hit_rate": ars_hit_te,
        "autoresearch_gate": gate_res,
        "mpo_kl_factor_weights": mpo_weights,
    }


def harvest_skill_inventories() -> Dict[str, Any]:
    repos_root = REPO_ROOT / "data" / "nflverse" / "pbp" / "repos_wave_x"
    orch_dir = repos_root / "Orchestra-Research__AI-Research-SKILLs"
    orch_skills: List[str] = []
    if orch_dir.is_dir():
        orch_skills = sorted(
            p.relative_to(orch_dir).as_posix()
            for p in orch_dir.rglob("SKILL.md")
            if ".git/" not in p.as_posix()
        )

    med_dir = repos_root / "aipoch__medical-research-skills" / "awesome-med-research-skills"
    med_categories: List[str] = []
    if med_dir.is_dir():
        med_categories = sorted(d.name for d in med_dir.iterdir() if d.is_dir())

    return {
        "orchestra_skills_count": len(orch_skills),
        "orchestra_skills_list": [sanitize_ascii(x) for x in orch_skills],
        "aipoch_categories_count": len(med_categories),
        "aipoch_categories": [sanitize_ascii(x) for x in med_categories],
    }


def build_real_graded_revision_pairs() -> List[Dict[str, Any]]:
    fdbk_path = REPO_ROOT / "data" / "corpus" / "grading_feedback_records.jsonl"
    trajs: List[Dict[str, Any]] = []
    if fdbk_path.is_file():
        for line in fdbk_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                brier = float(rec.get("brier_score_error", 0.25))
                val = 1.0 - brier
                trajs.append(
                    {
                        "id": str(rec.get("game_id", "")),
                        "value": val,
                        "steps": [
                            f"Pre-game delta={rec.get('pre_game_reasoning_delta')}",
                            sanitize_ascii(str(rec.get("lesson_summary", ""))[:180]),
                        ],
                    }
                )
            except Exception:
                continue
    if len(trajs) < 4:
        return []
    pairs = build_agent_r_revision_pairs(trajs[:8], beta_margin=0.12)
    return pairs[:12]


def register_wave_y_equations() -> Dict[str, Any]:
    mat_path = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
    mat = json.loads(mat_path.read_text(encoding="utf-8"))
    eqs: List[Dict[str, Any]] = mat.get("equations", [])
    by_id = {e.get("id"): i for i, e in enumerate(eqs)}

    wave_y_eqs = [
        {
            "id": "EQ-WY-001",
            "family": "F_WY_Karpathy_Muon_NorMuon",
            "family_name": "Polar Express Orthogonalization, NorMuon Row Scaling & ResFormer VE Gate",
            "name": "5-Step Odd Polynomial Orthogonalizer + Cautious Weight Decay",
            "formula": "X_{k+1} = a_k X_k + X_k(b_k X_k^T X_k + c_k (X_k^T X_k)^2); v_out = v + 2*sig(g)*ve",
            "source": "karpathy/autoresearch (train.py lines 83-87 & 297-354)",
            "production_allowed": True,
        },
        {
            "id": "EQ-WY-002",
            "family": "F_WY_Acme_MPO_CRR_ARS",
            "family_name": "DeepMind Acme MPO Dual KL Policy, CRR Advantage Weights & ARS",
            "name": "MPO E-Step Dual Minimization + Antithetic Random Search Update",
            "formula": "min_{eta>0} eta*eps + eta*log(mean(exp(Q/eta))); dtheta = alpha/(k*std_R)*sum(delta*(R+ - R-))",
            "source": "google-deepmind/acme (mpo/learning.py, crr/losses.py, ars/learning.py)",
            "production_allowed": True,
        },
        {
            "id": "EQ-WY-003",
            "family": "F_WY_Skywork_REINFORCE_PlusPlus",
            "family_name": "Skywork REINFORCE++ Clipped Token-KL Policy Gradient",
            "name": "Critic-Free Clipped Advantage Surrogate with Reference KL",
            "formula": "A_i = norm(R_i - beta*(lp_new - lp_ref)); L = -mean(min(r*A, clip(r,1-eps,1+eps)*A))",
            "source": "SkyworkAI/DeepResearchAgent (src/optimizer/reinforce_plus_plus_optimizer.py)",
            "production_allowed": True,
        },
        {
            "id": "EQ-WY-004",
            "family": "F_WY_RDAgent_IC_ICIR",
            "family_name": "RD-Agent Cross-Sectional Factor IC, Spearman RankIC & ICIR",
            "name": "Temporal Stability Information Coefficient Ratio",
            "formula": "ICIR = mean_t(corr(X_t, y_t)) / std_t(corr(X_t, y_t))",
            "source": "microsoft/RD-Agent (rdagent/app/benchmark/factor/)",
            "production_allowed": True,
        },
        {
            "id": "EQ-WY-005",
            "family": "F_WY_ParallelMuse_AgentFold_PPL",
            "family_name": "Alibaba DeepResearch Entropy-Perplexity Trigger & AgentFold Range Compression",
            "name": "Shannon Entropy Perplexity Branching & Step Folding",
            "formula": "PPL_seg = exp(mean_{t in seg}(-sum_k p_{t,k} log p_{t,k})); branch iff PPL > tau",
            "source": "Alibaba-NLP/DeepResearch (ParallelMuse & AgentFold)",
            "production_allowed": True,
        },
        {
            "id": "EQ-WY-006",
            "family": "F_WY_AgentR_Revision_Pair",
            "family_name": "ByteDance Agent-R Divergence-Masked Contrastive Revision Pairs",
            "name": "First-Error Prefix Masking + Revision Thought Loss Assignment",
            "formula": "margin = V(good) - V(bad) > beta; mask(prefix)=False, loss(rev+recovery)=True",
            "source": "ByteDance-Seed/Agent-R (path_collection.py)",
            "production_allowed": True,
        },
        {
            "id": "EQ-WY-007",
            "family": "F_WY_ARE_Causal_DAG_FreshQA",
            "family_name": "Meta ARE Pre-Kickoff Causal Event DAG & NVIDIA FreshQA Volatility Audit",
            "name": "Kickoff Frontier Causality & 4-Tier Temporal Volatility Accuracy",
            "formula": "valid = all(ts(e) < kickoff_ts) AND all(ts(dep) <= ts(e)); Acc(fast|slow|static|false)",
            "source": "facebookresearch/meta-agents-research-environments + NVIDIA-AI-Blueprints/deep-researcher-agent",
            "production_allowed": True,
        },
        {
            "id": "EQ-WY-008",
            "family": "F_WY_Provenance_X_Beat_Memory",
            "family_name": "Non-Simulated Learning Deltas, X TTL Engagement Decay & Trading Memory Bank",
            "name": "Strict Simulation Exclusion & Time-Decayed Beat Signal Score",
            "formula": "Score = (L + 2*RT + 3*BM + 1.5*QT + 1)*exp(-age_h/6); drop iff simulated or age>TTL",
            "source": "darkzOGx/youtube-automation-agent + rohunvora/x-research-skill + SkyworkAI memory",
            "production_allowed": True,
        },
    ]

    for eq in wave_y_eqs:
        if eq["id"] in by_id:
            eqs[by_id[eq["id"]]] = eq
        else:
            by_id[eq["id"]] = len(eqs)
            eqs.append(eq)

    mat["equations"] = eqs
    mat["total_equations"] = len(eqs)
    sha = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    mat["matrix_sha256"] = sha
    mat_path.write_text(json.dumps(mat, indent=2, ensure_ascii=True), encoding="utf-8")
    return {"total_equations": len(eqs), "matrix_sha256": sha}


def _normalize_record(rec: Dict[str, Any], source_name: str, idx: int) -> Dict[str, Any]:
    raw_id = str(rec.get("doc_id") or rec.get("id") or rec.get("rec_id") or rec.get("slug") or f"{source_name}#{idx}")
    title = str(rec.get("title") or rec.get("name") or rec.get("slug") or raw_id)
    text_parts = [
        str(rec.get("text") or ""),
        str(rec.get("content") or ""),
        str(rec.get("excerpt") or ""),
        str(rec.get("extracted_summary") or ""),
        str(rec.get("extracted_improvement") or ""),
        str(rec.get("formula") or ""),
        str(rec.get("description") or ""),
    ]
    body = sanitize_ascii(" ".join(p for p in text_parts if p).strip())
    if not body:
        body = sanitize_ascii(json.dumps(rec, ensure_ascii=True))
    return {
        "doc_id": sanitize_ascii(raw_id)[:140],
        "source_type": sanitize_ascii(str(rec.get("source_type") or rec.get("record_type") or "mind_staging")),
        "family": sanitize_ascii(str(rec.get("family") or rec.get("domain") or source_name))[:80],
        "title": sanitize_ascii(title)[:160],
        "text": sanitize_ascii(body)[:1800],
    }


def main() -> None:
    df_10yr = build_10season_causal_game_matrix(REPO_ROOT, min_season=2016, max_season=2026, max_week_2026=11)
    live_10yr_bench = run_live_10yr_icir_and_ars_mpo(df_10yr)
    skill_inv = harvest_skill_inventories()
    revision_pairs = build_real_graded_revision_pairs()

    # Unit-benchmark the remaining Wave Y deep algorithms
    rng = np.random.default_rng(20261124)
    g0 = rng.standard_normal((16, 12))
    orth = polar_express_orthogonalize_matrix(g0, ns_steps=5)
    muon_step = normuon_cautious_update(
        np.ones((16, 12)) * 0.1,
        g0,
        np.zeros((16, 12)),
        np.zeros((16, 1)),
    )
    resformer = apply_resformer_ve_gate_and_softcap(np.ones(4), np.full(4, 0.5), np.zeros(4), np.array([25.0, -25.0]))
    crr = compute_crr_advantage_weights([0.7, 0.2], [[0.4, 0.5, 0.6], [0.5, 0.4, 0.3]])
    rpp = compute_reinforce_plus_plus_loss([-0.4, -0.8, -0.3], [-0.45, -0.75, -0.35], [-0.42, -0.78, -0.32], [1.0, 0.2, 0.9])
    ppl_res = compute_step_logprob_perplexity_trigger(
        [[-0.05, -3.5, -5.0], [-1.2, -1.3, -1.4], [-1.1, -1.2, -1.3]],
        think_slice=(0, 1),
        tool_slice=(1, 3),
        branch_ppl_threshold=2.2,
    )
    pasa_res = crawl_citation_graph_with_selector(
        ["root"],
        {"root": ["p1", "p2"], "p1": ["p3"], "p2": ["p4"]},
        {"root": 0.95, "p1": 0.85, "p2": 0.20, "p3": 0.72, "p4": 0.99},
    )
    fresh_res = compute_freshqa_temporal_breakdown(
        [
            {"volatility": "fast_changing", "is_correct": True},
            {"volatility": "slow_changing", "is_correct": True},
            {"volatility": "false_premise", "is_correct": True},
        ]
    )
    dag_res = verify_causal_event_dag_order(
        [{"event": "pbp", "ts": 100.0}, {"event": "router", "ts": 200.0}, {"event": "gate", "ts": 300.0}],
        {"router": ["pbp"], "gate": ["router"]},
        kickoff_ts=500.0,
    )
    sxs_res = aggregate_multi_reviewer_sxs(
        [{"score": 82.0}, {"score": 78.0}],
        [{"prefer": "A"}, {"prefer": "A"}, {"prefer": "TIE"}],
    )
    deltas_res = compute_non_simulated_learning_deltas(
        [{"simulated": False, "market_type": "total", "metrics": {"hit_rate": 0.54, "roi": 0.03}}],
        {"simulated": False, "market_type": "total", "metrics": {"hit_rate": 0.567, "roi": 0.08}},
    )
    x_rank = rank_x_beat_signals_with_ttl(
        [
            {"id": "t1", "conversation_id": "c1", "created_ts": 9900.0, "likes": 150, "retweets": 40, "bookmarks": 25, "text": "QB limited in Friday practice"},
            {"id": "t2", "conversation_id": "c2", "created_ts": 1000.0, "likes": 500, "retweets": 100, "bookmarks": 50, "text": "Stale report"},
        ],
        now_ts=10000.0,
        ttl_seconds=3600.0,
    )
    membank = TradingDecisionMemoryBank()
    membank.add_decision_outcome("wk11_gb_det", "spread", +1.0, "Covered dome spread edge", "winning_pattern")
    pdf_check = inspect_pdf_extractability([2100, 1850, 2400], image_count=3)

    # Test AG-UI public sanitization wiring directly
    agui_frame = format_agui_sse_event(
        "TEXT_MESSAGE_CONTENT",
        {"delta": "<think>secret</think>Clean analysis. [INSERT PICK]", "selection": "SECRET_TEAM"},
        run_id="wave-y-check",
    )

    mat_res = register_wave_y_equations()

    shard_rows: List[Dict[str, Any]] = [
        {
            "id": f"wave_y:skill:{idx}",
            "title": f"Orchestra AI-Research Skill: {sk}",
            "source_wave": "Wave_Y",
            "record_type": "orchestra_research_skill",
            "family": "Wave_Y_AI_Research_Skills",
            "production_allowed": True,
            "description": f"Executable research skill guide from Orchestra-Research/AI-Research-SKILLs: {sk}",
        }
        for idx, sk in enumerate(skill_inv["orchestra_skills_list"])
    ]
    for idx, rp in enumerate(revision_pairs):
        shard_rows.append(
            {
                "id": f"wave_y:agent_r:{idx}",
                "title": f"Agent-R Revision Pair: {rp['bad_id']} -> {rp['good_id']}",
                "source_wave": "Wave_Y",
                "record_type": "agent_r_revision_pair",
                "family": "Wave_Y_AgentR_Revisions",
                "production_allowed": True,
                "description": sanitize_ascii(json.dumps(rp, ensure_ascii=True)),
            }
        )

    shard_path = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_24_wave_y_agent_r_revision_and_25repos_deep.jsonl"
    shard_path.write_text("\n".join(json.dumps(r, ensure_ascii=True) for r in shard_rows) + "\n", encoding="utf-8")

    # Additive LanceDB Mind rebuild merging ALL docs + ALL mind_staging shards + Wave Y
    merged_by_id: Dict[str, Dict[str, Any]] = {}
    for d in _load_mind_documents(REPO_ROOT):
        merged_by_id[str(d["doc_id"])] = {
            "doc_id": sanitize_ascii(str(d["doc_id"])),
            "source_type": sanitize_ascii(str(d["source_type"])),
            "family": sanitize_ascii(str(d["family"])),
            "title": sanitize_ascii(str(d["title"])),
            "text": sanitize_ascii(str(d["text"])),
        }

    for sp in sorted((REPO_ROOT / "data" / "mind_staging").glob("*.jsonl")):
        for idx, line in enumerate(sp.read_text(encoding="utf-8", errors="ignore").splitlines()):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                norm = _normalize_record(rec, sp.stem, idx)
                key = f"{sp.stem}:{norm['doc_id']}"
                if norm["doc_id"] not in merged_by_id:
                    merged_by_id[norm["doc_id"]] = norm
                elif key not in merged_by_id:
                    norm["doc_id"] = key[:140]
                    merged_by_id[norm["doc_id"]] = norm
            except Exception:
                continue

    idx_summary = build_mind_index(REPO_ROOT, db_dir=DEFAULT_DB_DIR, docs_override=list(merged_by_id.values()))
    idx_summary["db_dir"] = "data/nflverse/pbp/lancedb_mind"
    opt_summary = optimize_lancedb_index_segments(DEFAULT_DB_DIR)

    for eval_rel in (
        "data/eval/wave_s_google_drive_lancedb_and_corpus_audit_2026_11_23.json",
        "data/eval/wave_v_osf_and_drive_books_audit_2026_11_23.json",
        "data/eval/wave_w_96_drive_links_and_kernels_audit_2026_11_23.json",
        "data/eval/wave_x_25_github_repos_benchmark_2026_11_23.json",
    ):
        ep = REPO_ROOT / eval_rel
        if ep.is_file():
            obj = json.loads(ep.read_text(encoding="utf-8"))
            obj.setdefault("lancedb_index_summary", {})["doc_count"] = int(idx_summary["doc_count"])
            obj["lancedb_index_summary"]["db_dir"] = "data/nflverse/pbp/lancedb_mind"
            ep.write_text(json.dumps(obj, indent=2, ensure_ascii=True), encoding="utf-8")

    # Verify AgentFold + LanceDB wired query function
    wired_mind_probe = query_mind_with_agentfold_context(
        query="Polar Express Muon orthogonalization MPO KL dual",
        prior_steps=[{"step_id": 1, "content": "Loaded 25 GitHub clones."}, {"step_id": 2, "content": "Extracted deep optimizers."}],
        fold_ranges=[(1, 1, "Stage 0 clones loaded cleanly.")],
        top_k=3,
    )

    catalog = {
        "wave": "Wave_Y",
        "date": "2026-11-24",
        "skill_inventory": skill_inv,
        "gpl2_quarantined_repos": ["google-deepmind/lab"],
        "wired_existing_modules": [
            "intelligence/eval/ag_ui_protocol_emitter.py (sanitize_public_agui_text + <think> & BLOCKER scrub)",
            "intelligence/corpus/lancedb_hybrid_mind_rag.py (query_mind_with_agentfold_context)",
        ],
        "agent_r_graded_revision_pairs_generated": len(revision_pairs),
        "total_equations_in_matrix": mat_res["total_equations"],
        "matrix_sha256": mat_res["matrix_sha256"],
    }
    eval_obj = {
        "wave": "Wave_Y",
        "date": "2026-11-24",
        "lancedb_index_summary": idx_summary,
        "lancedb_optimize_summary": opt_summary,
        "live_10season_icir_and_ars_mpo_benchmark": live_10yr_bench,
        "deep_algorithm_verifications": {
            "polar_express_ortho_std": float(np.std(np.linalg.svd(orth, compute_uv=False))),
            "normuon_update": {k: v for k, v in muon_step.items() if isinstance(v, (int, float))},
            "resformer_softcap_max": float(np.max(np.abs(resformer["logits_softcapped"]))),
            "crr_retained_fraction": crr["retained_fraction"],
            "reinforce_plus_plus": rpp,
            "parallel_muse_ppl": ppl_res,
            "pasa_bfs": pasa_res,
            "freshqa_temporal": fresh_res,
            "are_causal_dag": dag_res,
            "paper_orchestra_sxs": sxs_res,
            "darkzogx_non_simulated_deltas": deltas_res,
            "x_beat_ranker": {"expired_pruned": x_rank["expired_pruned"], "ranked_count": x_rank["ranked_count"]},
            "trading_memory_summary": membank.summarize(),
            "pdf_extractability": pdf_check,
            "agui_sanitized_frame_ok": ("secret" not in agui_frame and "SECRET_TEAM" not in agui_frame and "[REDACTED]" in agui_frame),
            "agentfold_wired_mind_probe_hits": len(wired_mind_probe["hits"]),
        },
    }

    cat_path = REPO_ROOT / "data" / "engine" / "wave_y_25_repos_deep_wiring_catalog_2026_11_24.json"
    ev_path = REPO_ROOT / "data" / "eval" / "wave_y_25_repos_live_icir_ars_mpo_benchmark_2026_11_24.json"
    doc_dir = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-24"
    doc_dir.mkdir(parents=True, exist_ok=True)
    doc_path = doc_dir / "wave_y_25_repos_deep_wiring_and_live_benchmark_2026_11_24.md"

    cat_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=True, allow_nan=False), encoding="utf-8")
    ev_path.write_text(json.dumps(eval_obj, indent=2, ensure_ascii=True, allow_nan=False), encoding="utf-8")

    top_sp = live_10yr_bench["spread_top_5_factors"][0] if live_10yr_bench["spread_top_5_factors"] else {}
    top_tot = live_10yr_bench["total_top_5_factors"][0] if live_10yr_bench["total_top_5_factors"] else {}
    md_lines = [
        "# Wave Y Audit: Deep Source RL/Muon/MPO/ICIR/Agent-R Live Wiring & 10-Season NFL Benchmark",
        "",
        f"- **Orchestra Research Skills Cataloged**: `{skill_inv['orchestra_skills_count']}` (`aipoch` categories `{skill_inv['aipoch_categories_count']}`)",
        f"- **Additive LanceDB Mind Index**: `{idx_summary['doc_count']}` docs (`native_lancedb={idx_summary['native_lancedb']}`)",
        f"- **Total Matrix Equations**: `{mat_res['total_equations']}` (`EQ-WY-001`..`EQ-WY-008`, `matrix_sha256` updated)",
        "",
        "## Live 10-Season NFL Factor IC/ICIR & OOS ARS/MPO Benchmark (2016-2023 Train -> 2024-2026 OOS)",
        f"- **Settled Games Evaluated**: `{live_10yr_bench['n_settled_total']}` (`train={live_10yr_bench['n_train_2016_2023']}`, `oos={live_10yr_bench['n_oos_2024_2026']}`)",
        f"- **Top Spread ICIR Factor**: `{top_sp.get('factor')}` (`IC={top_sp.get('mean_ic', 0):+.5f}`, `ICIR={top_sp.get('icir', 0):+.3f}`)",
        f"- **Top Total ICIR Factor**: `{top_tot.get('factor')}` (`IC={top_tot.get('mean_ic', 0):+.5f}`, `ICIR={top_tot.get('icir', 0):+.3f}`)",
        f"- **ARS OOS 2024-2026 Brier**: `baseline={live_10yr_bench['oos_2024_2026_baseline_brier']:.5f}` -> `ars={live_10yr_bench['oos_2024_2026_ars_brier']:.5f}` (`hit_rate={live_10yr_bench['oos_2024_2026_ars_hit_rate']:.4f}`, `autoresearch_gate={live_10yr_bench['autoresearch_gate']['status']}`)",
        f"- **Agent-R Revision Pairs Generated from Graded Feedback**: `{len(revision_pairs)}`",
        "",
    ]
    doc_path.write_text(sanitize_ascii("\n".join(md_lines)), encoding="utf-8")
    print(json.dumps({"orchestra_skills": skill_inv["orchestra_skills_count"], "lancedb_docs": idx_summary["doc_count"], "total_eqs": mat_res["total_equations"], "oos_ars_brier": live_10yr_bench["oos_2024_2026_ars_brier"]}))


if __name__ == "__main__":
    main()
