"""Read-only zero-cost Pinecone data-plane exporter and integrity verifier.

Exports all namespaces from `gse-200-book-hybrid-index` using only free read-only
data-plane endpoints (`POST /describe_index_stats`, paginated `GET /vectors/list`,
chunked `GET /vectors/fetch`) without invoking paid Backup API operations, and
verifies compact snapshot manifests and local JSONL archives against SHA-256.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.retrieval.pinecone_hybrid_corpus_index import (  # noqa: E402
    PineconeBM25HybridCorpusRetriever,
    is_pinecone_paused_or_billing_error,
)

RequestFn = Callable[[str, str, Optional[Dict[str, Any]]], Dict[str, Any]]


def _clean_host(index_host: str) -> str:
    return index_host.replace("https://", "").replace("http://", "").strip("/")


def list_namespace_vector_ids(
    request_fn: RequestFn,
    index_host: str,
    namespace: str,
    limit: int = 100,
    max_pages: int = 1000,
) -> List[str]:
    """List every vector ID in a namespace by following pagination.next tokens."""
    host = _clean_host(index_host)
    ids: List[str] = []
    seen_tokens: set[str] = set()
    pagination_token: Optional[str] = None

    for _ in range(max_pages):
        params: List[tuple[str, str]] = [
            ("namespace", namespace),
            ("limit", str(max(1, int(limit)))),
        ]
        if pagination_token:
            params.append(("paginationToken", pagination_token))
        url = f"https://{host}/vectors/list?{urllib.parse.urlencode(params)}"
        resp = request_fn("GET", url, None)
        for item in resp.get("vectors") or []:
            vid = item.get("id")
            if vid:
                ids.append(str(vid))
        next_tok = (resp.get("pagination") or {}).get("next")
        if not next_tok or next_tok in seen_tokens:
            break
        seen_tokens.add(str(next_tok))
        pagination_token = str(next_tok)

    return ids


def fetch_vectors_in_chunks(
    request_fn: RequestFn,
    index_host: str,
    namespace: str,
    ids: Sequence[str],
    chunk_size: int = 50,
) -> Dict[str, Dict[str, Any]]:
    """Fetch full vector records (values, sparseValues, metadata) in bounded ID chunks."""
    host = _clean_host(index_host)
    step = max(1, int(chunk_size))
    merged: Dict[str, Dict[str, Any]] = {}
    id_list = [str(i) for i in ids if i]

    for start in range(0, len(id_list), step):
        batch = id_list[start : start + step]
        params: List[tuple[str, str]] = [("namespace", namespace)]
        for vid in batch:
            params.append(("ids", vid))
        url = f"https://{host}/vectors/fetch?{urllib.parse.urlencode(params)}"
        resp = request_fn("GET", url, None)
        vectors = resp.get("vectors") or {}
        if isinstance(vectors, dict):
            for k, v in vectors.items():
                merged[str(k)] = dict(v)

    return merged


def _build_record_summary(rec_id: str, rec: Dict[str, Any]) -> Dict[str, Any]:
    meta = dict(rec.get("metadata") or {})
    return {
        "id": rec_id,
        "title": str(meta.get("title") or rec_id),
        "category": str(meta.get("category") or "corpus_snapshot"),
        "metadata_keys": sorted(str(k) for k in meta.keys()),
    }


def export_index_snapshot(
    retriever: PineconeBM25HybridCorpusRetriever,
    output_jsonl: Optional[Path] = None,
    manifest_out: Optional[Path] = None,
    chunk_size: int = 50,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Export all namespaces from Pinecone data plane to local JSONL + compact manifest."""
    idx_info = retriever.ensure_serverless_index()
    status_state = str((idx_info.get("status") or {}).get("state") or "")
    index_host = str(idx_info.get("host") or retriever.index_host or "")

    if status_state.startswith("OfflineFallback") or not index_host or index_host.startswith("offline"):
        return {
            "status": "paused_or_offline_fallback",
            "index_name": retriever.index_name,
            "state": status_state or "OfflineFallback",
            "fallback_reason": idx_info.get("fallback_reason", "offline_mode"),
            "exported_total_vectors": 0,
        }

    host = _clean_host(index_host)
    try:
        stats = retriever._request_json("POST", f"https://{host}/describe_index_stats", {})
    except Exception as exc:
        return {
            "status": "paused_or_offline_fallback" if is_pinecone_paused_or_billing_error(exc) else "error_fallback",
            "index_name": retriever.index_name,
            "state": "OfflineFallbackAccountPaused" if is_pinecone_paused_or_billing_error(exc) else "OfflineFallback",
            "fallback_reason": str(exc)[:300],
            "exported_total_vectors": 0,
        }

    ns_stats = stats.get("namespaces") or {}
    expected_total = int(stats.get("totalVectorCount") or sum(int((v or {}).get("vectorCount", 0)) for v in ns_stats.values()))

    exported_lines: List[str] = []
    namespaces_manifest: Dict[str, Dict[str, Any]] = {}
    exported_total = 0

    try:
        for ns in sorted(ns_stats.keys()):
            expected_ns = int((ns_stats.get(ns) or {}).get("vectorCount", 0))
            ns_ids = list_namespace_vector_ids(retriever._request_json, host, ns)
            fetched = fetch_vectors_in_chunks(retriever._request_json, host, ns, ns_ids, chunk_size=chunk_size)

            records_summary: List[Dict[str, Any]] = []
            exported_ids: List[str] = []
            for vid in ns_ids:
                if vid not in fetched:
                    continue
                rec = dict(fetched[vid])
                rec.setdefault("id", vid)
                rec["namespace"] = ns
                exported_ids.append(vid)
                records_summary.append(_build_record_summary(vid, rec))
                exported_lines.append(json.dumps(rec, ensure_ascii=True, separators=(",", ":")))

            exported_total += len(exported_ids)
            namespaces_manifest[ns] = {
                "expected_count": expected_ns,
                "exported_count": len(exported_ids),
                "sample_and_all_ids": exported_ids,
                "records_summary": records_summary,
            }
    except Exception as exc:
        return {
            "status": "paused_or_offline_fallback" if is_pinecone_paused_or_billing_error(exc) else "error_fallback",
            "index_name": retriever.index_name,
            "state": "OfflineFallbackAccountPaused" if is_pinecone_paused_or_billing_error(exc) else "OfflineFallback",
            "fallback_reason": str(exc)[:300],
            "exported_total_vectors": exported_total,
        }

    jsonl_payload = ("\n".join(exported_lines) + "\n") if exported_lines else ""
    jsonl_bytes = jsonl_payload.encode("utf-8")
    jsonl_sha256 = hashlib.sha256(jsonl_bytes).hexdigest()

    if not dry_run and output_jsonl is not None:
        out_path = Path(output_jsonl)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(jsonl_bytes)

    manifest: Dict[str, Any] = {
        "schema_version": "2026-11-26.pinecone-pre-cliff-manifest.v1",
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "index_name": retriever.index_name,
        "index_host": host,
        "dimension": int(idx_info.get("dimension") or stats.get("dimension") or 1024),
        "metric": str(idx_info.get("metric") or "dotproduct"),
        "expected_total_vectors": expected_total,
        "exported_total_vectors": exported_total,
        "namespaces": namespaces_manifest,
        "backup_jsonl_bytes": len(jsonl_bytes),
        "backup_jsonl_sha256": jsonl_sha256,
    }

    if not dry_run and manifest_out is not None:
        m_path = Path(manifest_out)
        m_path.parent.mkdir(parents=True, exist_ok=True)
        m_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=True), encoding="utf-8")

    return {
        "status": "dry_run" if dry_run else "exported",
        "index_name": retriever.index_name,
        "expected_total_vectors": expected_total,
        "exported_total_vectors": exported_total,
        "backup_jsonl_bytes": len(jsonl_bytes),
        "backup_jsonl_sha256": jsonl_sha256,
        "manifest": manifest,
    }


def verify_snapshot_manifest(
    manifest_path: Path,
    jsonl_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Validate manifest namespace counts and optional JSONL file size, line count, and SHA-256."""
    m_path = Path(manifest_path)
    errors: List[str] = []
    if not m_path.is_file():
        return {"verified": False, "errors": [f"Manifest not found: {m_path}"]}

    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    namespaces = manifest.get("namespaces") or {}
    sum_exported = 0
    for ns_name, ns_data in namespaces.items():
        exp_c = int(ns_data.get("exported_count", 0))
        recs = ns_data.get("records_summary") or []
        sum_exported += exp_c
        if len(recs) != exp_c:
            errors.append(f"Namespace {ns_name} records_summary len {len(recs)} != exported_count {exp_c}")

    declared_total = int(manifest.get("exported_total_vectors", 0))
    if sum_exported != declared_total:
        errors.append(f"Sum of namespace exported_count {sum_exported} != exported_total_vectors {declared_total}")

    jsonl_checked = False
    observed_sha256: Optional[str] = None
    observed_bytes: Optional[int] = None
    observed_lines: Optional[int] = None

    if jsonl_path is not None:
        j_path = Path(jsonl_path)
        jsonl_checked = True
        if not j_path.is_file():
            errors.append(f"JSONL archive not found: {j_path}")
        else:
            raw = j_path.read_bytes()
            observed_bytes = len(raw)
            observed_sha256 = hashlib.sha256(raw).hexdigest()
            observed_lines = sum(1 for line in raw.splitlines() if line.strip())
            if observed_lines != declared_total:
                errors.append(f"JSONL line count {observed_lines} != exported_total_vectors {declared_total}")
            expected_bytes = int(manifest.get("backup_jsonl_bytes", -1))
            if observed_bytes != expected_bytes:
                errors.append(f"JSONL bytes {observed_bytes} != expected {expected_bytes}")
            expected_sha = str(manifest.get("backup_jsonl_sha256", ""))
            if observed_sha256 != expected_sha:
                errors.append(f"JSONL sha256 {observed_sha256} != expected {expected_sha}")

    return {
        "verified": len(errors) == 0,
        "manifest_path": str(m_path),
        "exported_total_vectors": declared_total,
        "namespace_count": len(namespaces),
        "jsonl_checked": jsonl_checked,
        "observed_bytes": observed_bytes,
        "observed_lines": observed_lines,
        "observed_sha256": observed_sha256,
        "errors": errors,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Pinecone zero-cost read-only snapshot exporter and verifier.")
    parser.add_argument("--index-name", default="gse-200-book-hybrid-index")
    parser.add_argument("--output-jsonl", type=Path, default=None)
    parser.add_argument("--manifest-out", type=Path, default=None)
    parser.add_argument("--verify-manifest", type=Path, default=None)
    parser.add_argument("--jsonl-path", type=Path, default=None)
    parser.add_argument("--chunk-size", type=int, default=50)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    if args.verify_manifest is not None:
        result = verify_snapshot_manifest(args.verify_manifest, jsonl_path=args.jsonl_path)
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return 0 if result.get("verified") else 1

    retriever = PineconeBM25HybridCorpusRetriever(index_name=args.index_name)
    export_res = export_index_snapshot(
        retriever=retriever,
        output_jsonl=args.output_jsonl,
        manifest_out=args.manifest_out,
        chunk_size=args.chunk_size,
        dry_run=args.dry_run,
    )
    summary = {k: v for k, v in export_res.items() if k != "manifest"}
    print(json.dumps(summary, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
