#!/usr/bin/env python3
"""Cost-guarded Agent Platform RAG Engine manager with local AgentDB Tier-0 fallback."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
for _path in (str(REPO_ROOT), str(SRC_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

DEFAULT_PROJECT_ID = "galaxysportsedge"
DEFAULT_LOCATION = "us-central1"
DEFAULT_REGIONS: tuple[str, ...] = (
    "us-central1",
    "us-east4",
    "us-west1",
    "us-west4",
    "us-east1",
    "europe-west3",
    "europe-west4",
)
DEFAULT_SPEC_PATH = REPO_ROOT / "infra" / "gcp-agent-platform" / "rag-corpus-spec.json"
_MAIN_WORKTREE_AGENTDB = Path(r"C:\Users\Garrett\Sports\.agentdb\gse_vectors.sqlite")


class RagCostGuardError(RuntimeError):
    """Raised when an Agent Platform RAG operation violates cost or paywall guards."""


def resolve_default_agentdb_path() -> Path:
    """Resolve local SQLite AgentDB path, checking repo-local store before main checkout."""
    repo_db = REPO_ROOT / ".agentdb" / "gse_vectors.sqlite"
    if repo_db.exists():
        return repo_db
    return _MAIN_WORKTREE_AGENTDB


DEFAULT_AGENTDB_PATH = resolve_default_agentdb_path()


def load_rag_corpus_spec(spec_path: Path | None = None) -> dict[str, Any]:
    """Load the declarative Agent Platform RAG Engine specification JSON."""
    path = spec_path or DEFAULT_SPEC_PATH
    return json.loads(path.read_text(encoding="utf-8"))


def validate_rag_corpus_spec(spec_path: Path | None = None) -> dict[str, Any]:
    """Validate all cost, mode, and paywall invariants in rag-corpus-spec.json."""
    path = spec_path or DEFAULT_SPEC_PATH
    spec = load_rag_corpus_spec(path)
    violations: list[str] = []
    checks = 0

    def _check(cond: bool, msg: str) -> None:
        nonlocal checks
        checks += 1
        if not cond:
            violations.append(msg)

    _check(spec.get("project_id") == DEFAULT_PROJECT_ID, "project_id must equal galaxysportsedge")
    _check(spec.get("location") == DEFAULT_LOCATION, "location must equal us-central1")
    _check(spec.get("apply_mode") == "dry_run", "apply_mode must default to dry_run")

    cost_guard = spec.get("cost_guard") or {}
    _check(
        cost_guard.get("required_rag_engine_mode") == "serverless",
        "cost_guard.required_rag_engine_mode must be serverless",
    )
    _check(
        cost_guard.get("required_vector_db") == "RagManagedVertexVectorSearch",
        "cost_guard.required_vector_db must be RagManagedVertexVectorSearch",
    )
    blocked = set(cost_guard.get("blocked_rag_engine_modes") or [])
    _check(
        {"spanner.basic", "spanner.scaled"}.issubset(blocked),
        "cost_guard.blocked_rag_engine_modes must include spanner.basic and spanner.scaled",
    )
    _check(
        cost_guard.get("spanner_idle_billing_blocked") is True,
        "cost_guard.spanner_idle_billing_blocked must be true",
    )
    max_bytes = cost_guard.get("max_ingest_total_bytes")
    _check(
        isinstance(max_bytes, int) and 0 < max_bytes <= 26214400,
        "cost_guard.max_ingest_total_bytes must be within (0, 26214400]",
    )

    corpus = spec.get("corpus") or {}
    denied = [str(p).lower() for p in (corpus.get("denied_gcs_patterns") or [])]
    required_denied = {
        "live/live_ev_board.json",
        "live/master_connector_control_plane_latest.json",
        "hermes/batches/",
    }
    _check(
        required_denied.issubset(set(denied)),
        "corpus.denied_gcs_patterns missing required paywall or batch exclusions",
    )

    allowed = [str(u) for u in (corpus.get("allowed_gcs_uris") or [])]
    overlap = [
        uri for uri in allowed if any(pat in uri.lower() for pat in denied)
    ]
    _check(len(allowed) > 0 and len(overlap) == 0, "allowed_gcs_uris must be non-empty with zero denied overlap")

    tier_rc = spec.get("tier_rc_generation") or {}
    _check(
        tier_rc.get("requires_explicit_confirmation") is True,
        "tier_rc_generation.requires_explicit_confirmation must be true",
    )

    return {
        "ok": len(violations) == 0,
        "checks_passed": checks - len(violations),
        "checks_total": checks,
        "violations": violations,
        "spec_path": str(path),
    }


def classify_rag_engine_config(config_payload: Any) -> dict[str, Any]:
    """Classify RagEngineConfig into operational mode and idle Spanner billing risk."""
    if isinstance(config_payload, dict):
        cfg = config_payload.get("rag_managed_db_config") or config_payload
        if "serverless" in cfg:
            mode = "serverless"
        elif "unprovisioned" in cfg:
            mode = "unprovisioned"
        elif "scaled" in cfg or (isinstance(cfg.get("spanner"), dict) and "scaled" in cfg["spanner"]):
            mode = "spanner.scaled"
        elif "enterprise" in cfg:
            mode = "spanner.enterprise"
        elif "basic" in cfg or (isinstance(cfg.get("spanner"), dict) and "basic" in cfg["spanner"]):
            mode = "spanner.basic"
        else:
            mode = "unknown"
    else:
        text = str(config_payload).lower()
        if "serverless" in text:
            mode = "serverless"
        elif "unprovisioned" in text:
            mode = "unprovisioned"
        elif "scaled" in text:
            mode = "spanner.scaled"
        elif "enterprise" in text:
            mode = "spanner.enterprise"
        elif "basic" in text:
            mode = "spanner.basic"
        else:
            mode = "unknown"

    risk = mode.startswith("spanner.")
    if mode == "serverless":
        recommendation = "Safe serverless Vector Search 2.0 mode; no idle Spanner instance provisioned."
    elif mode == "unprovisioned":
        recommendation = "Unprovisioned mode; zero Spanner idle billing."
    elif risk:
        recommendation = (
            f"Blocked mode '{mode}' auto-provisions idle Cloud Spanner capacity on first corpus; "
            "switch to serverless (RagManagedVertexVectorSearch) or keep corpora at 0."
        )
    else:
        recommendation = "Unrecognized RagEngineConfig mode; fail closed before creating corpora."

    return {
        "mode": mode,
        "spanner_idle_billing_risk": risk,
        "recommendation": recommendation,
    }


def assert_cost_safe_rag_backend(
    mode_info: dict[str, Any],
    allow_spanner_billing: bool = False,
) -> None:
    """Fail closed if RagEngineConfig exposes idle Spanner billing risk."""
    if mode_info.get("spanner_idle_billing_risk") and not allow_spanner_billing:
        raise RagCostGuardError(
            f"Refusing RAG backend in mode '{mode_info.get('mode')}' due to idle Spanner billing risk."
        )


def filter_safe_gcs_ingest_uris(
    items: Sequence[dict[str, Any]],
    spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Filter GCS candidate objects against bucket, denylist, allowlist, and total byte cap."""
    active_spec = spec or load_rag_corpus_spec()
    cost_guard = active_spec.get("cost_guard") or {}
    corpus = active_spec.get("corpus") or {}

    allowed_buckets = set(corpus.get("allowed_buckets") or [])
    allowed_uris = set(corpus.get("allowed_gcs_uris") or [])
    denied_patterns = [str(p).lower() for p in (corpus.get("denied_gcs_patterns") or [])]
    max_bytes = int(cost_guard.get("max_ingest_total_bytes") or 26214400)

    allowed_items: list[dict[str, Any]] = []
    denied_items: list[dict[str, Any]] = []
    total_allowed_bytes = 0

    for raw_item in items:
        uri = str(raw_item.get("uri") or "")
        size_bytes = int(raw_item.get("size_bytes") or 0)
        reason: str | None = None

        if not uri.startswith("gs://"):
            reason = "unapproved_bucket"
        else:
            bucket = uri[5:].split("/", 1)[0]
            if bucket not in allowed_buckets:
                reason = "unapproved_bucket"

        if reason is None:
            lowered = uri.lower()
            for pat in denied_patterns:
                if pat in lowered:
                    reason = f"denied_pattern:{pat}"
                    break

        if reason is None and uri not in allowed_uris:
            reason = "not_in_allowlist"

        if reason is None and (size_bytes < 0 or (total_allowed_bytes + size_bytes) > max_bytes):
            reason = "exceeds_byte_cap"

        if reason is None:
            total_allowed_bytes += size_bytes
            allowed_items.append({"uri": uri, "size_bytes": size_bytes})
        else:
            denied_items.append({"uri": uri, "size_bytes": size_bytes, "reason": reason})

    return {
        "ok": len(denied_items) == 0 and total_allowed_bytes <= max_bytes,
        "allowed": allowed_items,
        "denied": denied_items,
        "total_allowed_bytes": total_allowed_bytes,
        "max_ingest_total_bytes": max_bytes,
    }


def build_tier_rc_confirmation_prompt(corpus_name: str, model: str, query: str) -> str:
    """Format the Tier RC interactive confirmation prompt with exact target parameters."""
    return (
        "I will perform grounded content generation with the following parameters. "
        "Please confirm this information before I proceed:\n\n"
        f"* Target Corpus ID: `{corpus_name}`\n"
        f"* Target Model: `{model}`\n"
        f"* Query Text: \"{query}\"\n\n"
        "Do you confirm? [Yes/No]"
    )


def _infer_file_type(display_name: str) -> str:
    lower = display_name.lower()
    if lower.endswith(".pdf"):
        return "PDF"
    if lower.endswith(".txt"):
        return "Plain Text"
    if lower.endswith(".md"):
        return "Markdown"
    if lower.endswith(".json") or lower.endswith(".jsonl"):
        return "JSON/JSONL"
    return "Other"


def _read_local_agentdb_summary(db_path: Path | None) -> dict[str, Any]:
    target = db_path or resolve_default_agentdb_path()
    if not target.exists():
        return {"present": False, "db_path": str(target), "total_records": 0}
    from gse_engine.memory.agentdb_store import AgentDbMemoryStore

    store = AgentDbMemoryStore(db_path=target)
    try:
        stats = store.detailed_stats()
    finally:
        store.close()
    return {
        "present": True,
        "db_path": str(target),
        "total_records": int(stats.get("total_records", 0)),
        "external_verified_count": int(stats.get("external_verified_count", 0)),
        "namespaces": stats.get("namespaces", {}),
    }


def discover_corpora_and_posture(
    project_id: str = DEFAULT_PROJECT_ID,
    regions: Sequence[str] = DEFAULT_REGIONS,
    local_db_path: Path | None = None,
) -> dict[str, Any]:
    """Run Tier R read-only RAG Engine corpus discovery and cost-posture inspection."""
    import vertexai
    from google.cloud import aiplatform_v1beta1
    from vertexai.preview import rag

    region_reports: list[dict[str, Any]] = []
    spanner_blocked_regions: list[str] = []
    total_corpora = 0

    for region in regions:
        entry: dict[str, Any] = {"region": region, "status": "ok", "corpora": []}
        try:
            vertexai.init(project=project_id, location=region)
            corpora = list(rag.list_corpora())
            entry["corpora_count"] = len(corpora)
            for c in corpora:
                total_corpora += 1
                detail = rag.get_corpus(name=c.name)
                files = list(rag.list_files(corpus_name=c.name))
                entry["corpora"].append(
                    {
                        "name": c.name,
                        "display_name": c.display_name,
                        "description": getattr(detail, "description", None),
                        "files": [
                            {
                                "name": f.name,
                                "display_name": f.display_name,
                                "file_type": _infer_file_type(f.display_name or ""),
                            }
                            for f in files
                        ],
                    }
                )
        except Exception as exc:
            entry["status"] = "error"
            entry["error"] = f"{type(exc).__name__}: {exc}"
            entry["corpora_count"] = 0

        try:
            cfg_client = aiplatform_v1beta1.VertexRagDataServiceClient(
                client_options={"api_endpoint": f"{region}-aiplatform.googleapis.com"}
            )
            cfg = cfg_client.get_rag_engine_config(
                name=f"projects/{project_id}/locations/{region}/ragEngineConfig"
            )
            mode_info = classify_rag_engine_config(cfg)
            entry["rag_engine_config"] = mode_info
            if mode_info.get("spanner_idle_billing_risk"):
                spanner_blocked_regions.append(region)
        except Exception as exc:
            entry["rag_engine_config"] = {
                "mode": "error",
                "spanner_idle_billing_risk": False,
                "error": f"{type(exc).__name__}: {exc}",
            }

        region_reports.append(entry)

    local_summary = _read_local_agentdb_summary(local_db_path)
    recommended = (
        "Keep cloud RAG corpora at 0 until RagEngineConfig is switched to serverless "
        "(RagManagedVertexVectorSearch) and ADK ReasoningEngine is promoted; serve retrieval "
        "from local SQLite AgentDB ($0.00/mo)."
        if total_corpora == 0 and spanner_blocked_regions
        else "Cloud corpora active; verify serverless mode before adding data."
    )

    return {
        "schema": "gse.agent_platform_rag_posture.v1",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "project_id": project_id,
        "regions_checked": list(regions),
        "total_corpora_found": total_corpora,
        "spanner_idle_billing_blocked_regions": spanner_blocked_regions,
        "regions": region_reports,
        "local_agentdb_tier0": local_summary,
        "spec_validation": validate_rag_corpus_spec(),
        "recommended_action": recommended,
    }


def inspect_corpus(project_id: str, location: str, corpus_name: str) -> dict[str, Any]:
    """Tier R read-only inspection of a specific RAG Engine corpus and its files."""
    import vertexai
    from vertexai.preview import rag

    vertexai.init(project=project_id, location=location)
    corpus = rag.get_corpus(name=corpus_name)
    files = list(rag.list_files(corpus_name=corpus_name))
    return {
        "name": corpus.name,
        "display_name": corpus.display_name,
        "description": getattr(corpus, "description", None),
        "file_count": len(files),
        "files": [
            {
                "name": f.name,
                "display_name": f.display_name,
                "file_type": _infer_file_type(f.display_name or ""),
            }
            for f in files
        ],
    }


def retrieve_contexts(
    project_id: str,
    location: str,
    corpus_name: str,
    query: str,
    similarity_top_k: int = 3,
) -> dict[str, Any]:
    """Tier R read-only retrieval query against a Vertex AI RAG Engine corpus."""
    import vertexai
    from vertexai.preview import rag

    vertexai.init(project=project_id, location=location)
    response = rag.retrieval_query(
        rag_corpora=[corpus_name],
        text=query,
        similarity_top_k=similarity_top_k,
    )
    contexts = [
        {
            "text": getattr(ctx, "text", ""),
            "source_uri": getattr(ctx, "source_uri", None),
            "distance": getattr(ctx, "distance", None),
            "score": getattr(ctx, "score", None),
        }
        for ctx in response.contexts.contexts
    ]
    return {
        "backend": "vertexai_rag_engine",
        "project_id": project_id,
        "location": location,
        "corpus_name": corpus_name,
        "query": query,
        "hit_count": len(contexts),
        "contexts": contexts,
    }


def hybrid_retrieve(
    query: str,
    project_id: str = DEFAULT_PROJECT_ID,
    location: str = DEFAULT_LOCATION,
    corpus_name: str | None = None,
    top_k: int = 3,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Retrieve from cloud RAG corpus if provided, otherwise fall back to $0 local AgentDB."""
    if corpus_name:
        return retrieve_contexts(
            project_id=project_id,
            location=location,
            corpus_name=corpus_name,
            query=query,
            similarity_top_k=top_k,
        )

    from gse_engine.memory.agentdb_store import AgentDbMemoryStore

    target = db_path or resolve_default_agentdb_path()
    if not target.exists():
        raise FileNotFoundError(f"Local AgentDB store not found at {target}")

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    store = AgentDbMemoryStore(db_path=target)
    try:
        hits = store.hybrid_search(
            query_embedding=None,
            query_text=query,
            as_of_utc=now_utc,
            top_k=top_k,
        )
    finally:
        store.close()

    return {
        "backend": "local_agentdb_zero_cost",
        "estimated_cloud_cost_usd": 0.0,
        "db_path": str(target),
        "query": query,
        "top_k": top_k,
        "hit_count": len(hits),
        "hits": [
            {
                "entry_id": h.entry.entry_id,
                "namespace": h.entry.namespace,
                "recorded_utc": h.entry.recorded_utc,
                "score": h.score,
                "cosine_similarity": h.cosine_similarity,
                "lexical_overlap": h.lexical_overlap,
                "text": h.entry.text,
                "metadata": h.entry.metadata,
            }
            for h in hits
        ],
    }


def generate_grounded_answer(
    project_id: str,
    location: str,
    corpus_name: str,
    query: str,
    model: str = "gemini-2.5-flash",
    top_k: int = 3,
    vector_similarity_threshold: float = 0.5,
    confirmed: bool = False,
) -> dict[str, Any]:
    """Tier RC grounded generation gated behind explicit confirmation."""
    prompt = build_tier_rc_confirmation_prompt(corpus_name=corpus_name, model=model, query=query)
    if not confirmed:
        return {
            "executed": False,
            "requires_confirmation": True,
            "confirmation_prompt": prompt,
        }

    from google import genai
    from google.genai import types

    client = genai.Client(enterprise=True, project=project_id, location=location)
    rag_tool = types.Tool(
        retrieval=types.Retrieval(
            vertex_rag_store=types.VertexRagStore(
                rag_resources=[types.VertexRagStoreRagResource(rag_corpus=corpus_name)],
                rag_retrieval_config=types.RagRetrievalConfig(
                    top_k=top_k,
                    filter=types.RagRetrievalConfigFilter(
                        vector_similarity_threshold=vector_similarity_threshold,
                    ),
                ),
            )
        )
    )
    response = client.models.generate_content(
        model=model,
        contents=query,
        config=types.GenerateContentConfig(tools=[rag_tool]),
    )
    return {
        "executed": True,
        "requires_confirmation": False,
        "corpus_name": corpus_name,
        "model": model,
        "query": query,
        "text": getattr(response, "text", ""),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Cost-guarded Agent Platform RAG Engine manager + local AgentDB fallback."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit-spec", help="Validate declarative rag-corpus-spec.json invariants.")
    p_audit.add_argument("--spec", type=Path, default=None)

    p_disc = sub.add_parser("discover", help="Run Tier R read-only RAG Engine discovery across regions.")
    p_disc.add_argument("--project", default=DEFAULT_PROJECT_ID)
    p_disc.add_argument("--regions", nargs="+", default=list(DEFAULT_REGIONS))
    p_disc.add_argument("--db", type=Path, default=None)
    p_disc.add_argument("--out", type=Path, default=None)

    p_insp = sub.add_parser("inspect", help="Tier R inspect a specific RAG Engine corpus and files.")
    p_insp.add_argument("--project", default=DEFAULT_PROJECT_ID)
    p_insp.add_argument("--location", default=DEFAULT_LOCATION)
    p_insp.add_argument("--corpus", required=True)

    p_ret = sub.add_parser("retrieve", help="Tier R rag.retrieval_query on a specific corpus.")
    p_ret.add_argument("--project", default=DEFAULT_PROJECT_ID)
    p_ret.add_argument("--location", default=DEFAULT_LOCATION)
    p_ret.add_argument("--corpus", required=True)
    p_ret.add_argument("--query", required=True)
    p_ret.add_argument("--top-k", type=int, default=3)

    p_hyb = sub.add_parser("hybrid-retrieve", help="Retrieve via cloud RAG if given else $0 local AgentDB.")
    p_hyb.add_argument("--query", required=True)
    p_hyb.add_argument("--project", default=DEFAULT_PROJECT_ID)
    p_hyb.add_argument("--location", default=DEFAULT_LOCATION)
    p_hyb.add_argument("--corpus", default=None)
    p_hyb.add_argument("--db", type=Path, default=None)
    p_hyb.add_argument("--top-k", type=int, default=3)

    p_plan = sub.add_parser("plan-generation", help="Build Tier RC confirmation prompt without executing.")
    p_plan.add_argument("--corpus", required=True)
    p_plan.add_argument("--model", default="gemini-2.5-flash")
    p_plan.add_argument("--query", required=True)

    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "audit-spec":
        payload = validate_rag_corpus_spec(args.spec)
        print(json.dumps(payload, indent=2))
        return 0 if payload["ok"] else 1

    if args.command == "discover":
        payload = discover_corpora_and_posture(
            project_id=args.project,
            regions=args.regions,
            local_db_path=args.db,
        )
        encoded = json.dumps(payload, indent=2) + "\n"
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(encoded, encoding="utf-8")
        print(encoded, end="")
        return 0

    if args.command == "inspect":
        payload = inspect_corpus(args.project, args.location, args.corpus)
        print(json.dumps(payload, indent=2))
        return 0

    if args.command == "retrieve":
        payload = retrieve_contexts(args.project, args.location, args.corpus, args.query, args.top_k)
        print(json.dumps(payload, indent=2))
        return 0

    if args.command == "hybrid-retrieve":
        payload = hybrid_retrieve(
            query=args.query,
            project_id=args.project,
            location=args.location,
            corpus_name=args.corpus,
            top_k=args.top_k,
            db_path=args.db,
        )
        print(json.dumps(payload, indent=2))
        return 0

    if args.command == "plan-generation":
        payload = generate_grounded_answer(
            project_id=DEFAULT_PROJECT_ID,
            location=DEFAULT_LOCATION,
            corpus_name=args.corpus,
            query=args.query,
            model=args.model,
            confirmed=False,
        )
        print(json.dumps(payload, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
