#!/usr/bin/env python3
"""CLI for GSE local SQLite AgentDB hybrid vector search, corpus indexing & benchmarking."""

from __future__ import annotations

import argparse
import glob
import json
import sys
import time
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
for p in (str(REPO_ROOT), str(SRC_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from gse_engine.memory.agentdb_store import (
    AgentDbMemoryStore,
    compute_hash_embedding,
    quantize_embedding,
)

DEFAULT_DB_PATH = REPO_ROOT / ".agentdb" / "gse_vectors.sqlite"


def collect_gse_corpus_records(repo_root: Path | None = None) -> list[dict[str, Any]]:
    """Collect real local GSE lessons, 2026-11-26 mind feeds, and skill telemetry records."""
    root = repo_root or REPO_ROOT
    records: list[dict[str, Any]] = []

    ledger = root / "data" / "engine" / "lessons_learned_permanent_ledger.jsonl"
    if ledger.exists():
        for idx, raw in enumerate(ledger.read_text(encoding="utf-8").splitlines(), 1):
            line = raw.strip()
            if not line:
                continue
            obj = json.loads(line)
            lid = str(obj.get("lesson_id") or f"LL-{idx:04d}")
            date_s = str(obj.get("date") or "2026-11-01")
            ts = str(obj.get("timestamp_utc") or f"{date_s}T12:00:00Z")
            parts = [
                str(obj.get("topic") or ""),
                str(obj.get("fix") or obj.get("summary") or obj.get("content") or ""),
                str(obj.get("root_cause") or ""),
            ]
            text = " | ".join(p for p in parts if p).strip() or line[:240]
            rule_num = obj.get("rule_number")
            records.append(
                {
                    "entry_id": f"lesson:{lid}",
                    "namespace": "lessons_ledger",
                    "text": text,
                    "recorded_utc": ts,
                    "polarity": "failure",
                    "utility_score": 0.85 if isinstance(rule_num, int) and rule_num >= 69 else 0.65,
                    "external_verified": bool(isinstance(rule_num, int) and rule_num >= 69),
                    "metadata": {
                        "lesson_id": lid,
                        "rule_number": rule_num if isinstance(rule_num, int) else 0,
                        "source_file": "data/engine/lessons_learned_permanent_ledger.jsonl",
                    },
                }
            )

    for feed_str in sorted(glob.glob(str(root / "brain" / "feeds" / "2026-11-26" / "*.jsonl"))):
        feed_p = Path(feed_str)
        for idx, raw in enumerate(feed_p.read_text(encoding="utf-8").splitlines(), 1):
            line = raw.strip()
            if not line:
                continue
            obj = json.loads(line)
            fid = str(obj.get("feed_id") or obj.get("lesson_id") or f"{feed_p.stem}-{idx}")
            text = " | ".join(
                str(x)
                for x in (obj.get("topic"), obj.get("content"))
                if x
            ).strip()
            records.append(
                {
                    "entry_id": f"feed:{feed_p.stem}:{fid}",
                    "namespace": "mind_feeds_2026_11_26",
                    "text": text,
                    "recorded_utc": f"{obj.get('date', '2026-11-26')}T13:00:00Z",
                    "polarity": "success",
                    "utility_score": 0.90,
                    "external_verified": True,
                    "metadata": {
                        "feed_id": fid,
                        "pillar": obj.get("pillar") or obj.get("source") or feed_p.stem,
                        "tags": obj.get("tags", []),
                    },
                }
            )

    tel_p = root / "data" / "engine" / "skill_eval_telemetry.jsonl"
    if tel_p.exists():
        for raw in tel_p.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line:
                continue
            obj = json.loads(line)
            iid = str(obj["invocation_id"])
            text = (
                f"Skill {obj['skill_name']} status={obj['status']} "
                f"expected={obj.get('expected_outcome')} realized={obj.get('realized_outcome')}"
            )
            records.append(
                {
                    "entry_id": f"skill:{iid}",
                    "namespace": "skill_telemetry",
                    "text": text,
                    "recorded_utc": str(obj.get("timestamp_utc") or "2026-11-26T13:37:00Z"),
                    "polarity": str(obj.get("polarity", "neutral")),
                    "utility_score": 0.80 if obj.get("external_proof_passed") else 0.30,
                    "external_verified": bool(obj.get("external_proof_passed")),
                    "metadata": {
                        "skill_name": obj["skill_name"],
                        "status": obj["status"],
                        "latency_ms": float(obj.get("latency_ms", 0.0)),
                    },
                }
            )

    try:
        from intelligence.mcp.mcp_v70_code_mode_epistemic_gateway import (
            build_mcp_tool_agentdb_records,
        )

        records.extend(build_mcp_tool_agentdb_records())
    except Exception:
        pass

    return records


def cmd_index_gse(db_path: Path, quantization: str, dimension: int) -> dict[str, Any]:
    records = collect_gse_corpus_records(REPO_ROOT)
    store = AgentDbMemoryStore(db_path=db_path, dimension=dimension, quantization=quantization)
    try:
        t0 = time.perf_counter()
        inserted = store.batch_upsert(records)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        dstats = store.detailed_stats()
    finally:
        store.close()
    return {
        "ok": True,
        "action": "index-gse",
        "records_indexed": inserted,
        "index_elapsed_ms": elapsed_ms,
        "stats": dstats,
    }


def cmd_query(
    *,
    db_path: Path,
    text: str,
    as_of: str,
    top_k: int,
    metric: str,
    use_mmr: bool,
    namespace: str | None,
    verified_only: bool,
    quantization: str,
    dimension: int,
) -> dict[str, Any]:
    store = AgentDbMemoryStore(db_path=db_path, dimension=dimension, quantization=quantization)
    try:
        t0 = time.perf_counter()
        hits = store.hybrid_search(
            None,
            text,
            as_of_utc=as_of,
            top_k=top_k,
            namespace=namespace,
            metric=metric,
            use_mmr=use_mmr,
            require_external_verified=verified_only,
        )
        cold_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        t1 = time.perf_counter()
        _ = store.hybrid_search(
            None,
            text,
            as_of_utc=as_of,
            top_k=top_k,
            namespace=namespace,
            metric=metric,
            use_mmr=use_mmr,
            require_external_verified=verified_only,
        )
        warm_ms = round((time.perf_counter() - t1) * 1000.0, 3)
    finally:
        store.close()

    return {
        "ok": True,
        "query": text,
        "metric": metric,
        "use_mmr": use_mmr,
        "cold_latency_ms": cold_ms,
        "warm_cache_latency_ms": warm_ms,
        "hits": [
            {
                "entry_id": h.entry.entry_id,
                "namespace": h.entry.namespace,
                "score": h.score,
                "cosine_similarity": h.cosine_similarity,
                "lexical_overlap": h.lexical_overlap,
                "recorded_utc": h.entry.recorded_utc,
                "text": h.entry.text[:220],
            }
            for h in hits
        ],
    }


def cmd_benchmark(db_path: Path, dimension: int, out_path: Path | None) -> dict[str, Any]:
    index_res = cmd_index_gse(db_path=db_path, quantization="scalar", dimension=dimension)
    sample_vec = compute_hash_embedding("Merkle pre-kickoff member delivery manifest verification", dimension=dimension)
    quant_ratios = {
        q: quantize_embedding(sample_vec, quantization=q)["compression_ratio"]
        for q in ("binary", "scalar", "product", "none")
    }

    store = AgentDbMemoryStore(db_path=db_path, dimension=dimension, quantization="scalar")
    queries = [
        ("Merkle pre-kickoff member delivery manifest fail closed", "cosine", True),
        ("AdMem noisy-OR utility eviction dual polarity memory", "cosine", False),
        ("XGBoost calibration Brier closed-loop Hedge update", "euclidean", True),
        ("Windows PowerShell Copy-Item slug bracket trap", "dot", False),
    ]
    benchmarks: list[dict[str, Any]] = []
    try:
        for qtext, metric, use_mmr in queries:
            t0 = time.perf_counter()
            hits = store.hybrid_search(
                None,
                qtext,
                as_of_utc="2026-11-26T23:59:59Z",
                top_k=3,
                metric=metric,
                use_mmr=use_mmr,
            )
            cold_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            t1 = time.perf_counter()
            _ = store.hybrid_search(
                None,
                qtext,
                as_of_utc="2026-11-26T23:59:59Z",
                top_k=3,
                metric=metric,
                use_mmr=use_mmr,
            )
            warm_ms = round((time.perf_counter() - t1) * 1000.0, 3)
            benchmarks.append(
                {
                    "query": qtext,
                    "metric": metric,
                    "use_mmr": use_mmr,
                    "cold_latency_ms": cold_ms,
                    "warm_cache_latency_ms": warm_ms,
                    "top_hits": [
                        {
                            "entry_id": h.entry.entry_id,
                            "namespace": h.entry.namespace,
                            "score": h.score,
                            "cosine_similarity": h.cosine_similarity,
                            "lexical_overlap": h.lexical_overlap,
                        }
                        for h in hits
                    ],
                }
            )
        dstats = store.detailed_stats()
    finally:
        store.close()

    report = {
        "schema_version": "1.0.0",
        "ok": True,
        "db_target": str(db_path),
        "records_indexed": index_res["records_indexed"],
        "index_elapsed_ms": index_res["index_elapsed_ms"],
        "quantization_compression_ratios": quant_ratios,
        "corpus_stats": dstats,
        "query_benchmarks": benchmarks,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GSE SQLite AgentDB Vector Search CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_idx = sub.add_parser("index-gse", help="Index local GSE lessons, feeds, and skill telemetry")
    p_idx.add_argument("--db", default=str(DEFAULT_DB_PATH))
    p_idx.add_argument("--quantization", default="scalar", choices=["binary", "scalar", "product", "none"])
    p_idx.add_argument("--dimension", type=int, default=256)

    p_q = sub.add_parser("query", help="Run hybrid vector + lexical search")
    p_q.add_argument("--db", default=str(DEFAULT_DB_PATH))
    p_q.add_argument("--text", required=True)
    p_q.add_argument("--as-of", default="2026-11-26T23:59:59Z")
    p_q.add_argument("--top-k", type=int, default=5)
    p_q.add_argument("--metric", default="cosine", choices=["cosine", "euclidean", "dot"])
    p_q.add_argument("--mmr", action="store_true")
    p_q.add_argument("--namespace", default=None)
    p_q.add_argument("--verified-only", action="store_true")
    p_q.add_argument("--quantization", default="scalar", choices=["binary", "scalar", "product", "none"])
    p_q.add_argument("--dimension", type=int, default=256)

    p_b = sub.add_parser("benchmark", help="Index GSE corpus and benchmark real query latencies")
    p_b.add_argument("--db", default=str(DEFAULT_DB_PATH))
    p_b.add_argument("--dimension", type=int, default=256)
    p_b.add_argument("--out", default=None)

    p_s = sub.add_parser("stats", help="Print AgentDB SQLite index statistics")
    p_s.add_argument("--db", default=str(DEFAULT_DB_PATH))
    p_s.add_argument("--dimension", type=int, default=256)

    p_e = sub.add_parser("export", help="Export vectors and metadata to JSON")
    p_e.add_argument("--db", default=str(DEFAULT_DB_PATH))
    p_e.add_argument("--out", required=True)

    p_st = sub.add_parser("search-tools", help="RAG-MCP / Code Mode search over indexed MCP tools")
    p_st.add_argument("--db", default=str(DEFAULT_DB_PATH))
    p_st.add_argument("--query", required=True)
    p_st.add_argument("--role", default="research_readonly")
    p_st.add_argument("--top-k", type=int, default=5)
    p_st.add_argument("--dimension", type=int, default=256)

    args = parser.parse_args(argv)
    if args.cmd == "index-gse":
        res = cmd_index_gse(Path(args.db), args.quantization, args.dimension)
    elif args.cmd == "query":
        res = cmd_query(
            db_path=Path(args.db),
            text=args.text,
            as_of=args.as_of,
            top_k=args.top_k,
            metric=args.metric,
            use_mmr=args.mmr,
            namespace=args.namespace,
            verified_only=args.verified_only,
            quantization=args.quantization,
            dimension=args.dimension,
        )
    elif args.cmd == "search-tools":
        from intelligence.mcp.mcp_v70_code_mode_epistemic_gateway import (
            gse_code_mode_search_tools,
            index_mcp_tools_into_agentdb,
        )

        st = AgentDbMemoryStore(db_path=Path(args.db), dimension=args.dimension)
        try:
            if st.stats().get("mcp_tools", 0) == 0:
                index_mcp_tools_into_agentdb(st)
            res = gse_code_mode_search_tools(
                query=args.query,
                store=st,
                role=args.role,
                top_k=args.top_k,
            )
        finally:
            st.close()
    elif args.cmd == "benchmark":
        res = cmd_benchmark(Path(args.db), args.dimension, Path(args.out) if args.out else None)
    elif args.cmd == "stats":
        st = AgentDbMemoryStore(db_path=Path(args.db), dimension=args.dimension)
        try:
            res = st.detailed_stats()
        finally:
            st.close()
    else:
        st = AgentDbMemoryStore(db_path=Path(args.db))
        try:
            count = st.export_json(Path(args.out))
            res = {"ok": True, "exported": count, "out": args.out}
        finally:
            st.close()

    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
