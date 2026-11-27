"""Offline verification suite for Pinecone zero-cost snapshot backup, pause fallback, and live NVIDIA NIM catalog alignment."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.providers.enterprise_ecosystem_and_cloud_router import (
    verify_enterprise_programs_and_services,
)
from intelligence.retrieval.pinecone_hybrid_corpus_index import (
    PineconeBM25HybridCorpusRetriever,
    PineconeHTTPStatusError,
)
from intelligence.routing.zero_waste_model_router import (
    TIER_DEFAULT_ENDPOINTS,
    TaskTier,
    get_cloud_credit_lanes_summary,
)
from scripts.ops.pinecone_zero_cost_snapshot_backup import (
    export_index_snapshot,
    verify_snapshot_manifest,
)
from scripts.ops.research_org import opencode_research_subagent_runner


def test_pinecone_http_402_403_429_degrades_gracefully_without_paid_create(monkeypatch: Any) -> None:
    for code in (402, 403, 429):
        calls: List[tuple[str, str]] = []
        retriever = PineconeBM25HybridCorpusRetriever(
            api_key="pc-test-placeholder",
            index_host="example-host.svc.pinecone.io",
            force_offline=False,
        )

        def fake_request(method: str, url: str, payload: Optional[Dict[str, Any]] = None, timeout: int = 30) -> Dict[str, Any]:
            calls.append((method, url))
            raise PineconeHTTPStatusError(code, method, url, "Standard Trial expired; account on pause")

        monkeypatch.setattr(retriever, "_request_json", fake_request)

        idx_res = retriever.ensure_serverless_index()
        assert idx_res["status"]["ready"] is True
        assert idx_res["status"]["state"] == "OfflineFallbackAccountPaused"
        assert all(m == "GET" for m, _ in calls), f"Unexpected create attempt on HTTP {code}: {calls}"

        bak_res = retriever.list_or_create_backup()
        assert bak_res["mode"] == "offline_fallback_paused"
        assert bak_res["backups"] == []


def test_pinecone_404_attempts_create_and_degrades_on_create_402(monkeypatch: Any) -> None:
    calls: List[tuple[str, str]] = []
    retriever = PineconeBM25HybridCorpusRetriever(
        api_key="pc-test-placeholder",
        force_offline=False,
    )

    def fake_request(method: str, url: str, payload: Optional[Dict[str, Any]] = None, timeout: int = 30) -> Dict[str, Any]:
        calls.append((method, url))
        if method == "GET":
            raise PineconeHTTPStatusError(404, method, url, "Index not found")
        raise PineconeHTTPStatusError(402, method, url, "Payment required")

    monkeypatch.setattr(retriever, "_request_json", fake_request)
    res = retriever.ensure_serverless_index()
    assert [m for m, _ in calls] == ["GET", "POST"]
    assert res["status"]["ready"] is True
    assert res["status"]["state"] == "OfflineFallbackAccountPaused"


def test_zero_cost_snapshot_exporter_pagination_and_sha256(monkeypatch: Any, tmp_path: Path) -> None:
    retriever = PineconeBM25HybridCorpusRetriever(
        api_key="pc-test-placeholder",
        index_host="mock-index.svc.pinecone.io",
        force_offline=False,
    )

    sample_vectors = {
        "v-1": {"id": "v-1", "values": [0.1, 0.2], "metadata": {"title": "Alpha Doc", "text": "Sinkhorn optimal transport", "category": "book"}},
        "v-2": {"id": "v-2", "values": [0.3, 0.4], "metadata": {"title": "Beta Doc", "text": "Conformal CQR prediction", "category": "book"}},
        "v-3": {"id": "v-3", "values": [0.5, 0.6], "metadata": {"title": "Gamma Repo", "text": "NFL play by play analytics", "category": "repo"}},
    }

    def fake_request(method: str, url: str, payload: Optional[Dict[str, Any]] = None, timeout: int = 30) -> Dict[str, Any]:
        if "/indexes/" in url and method == "GET":
            return {"name": "gse-200-book-hybrid-index", "host": "mock-index.svc.pinecone.io", "dimension": 1024, "metric": "dotproduct", "status": {"ready": True, "state": "Ready"}}
        if url.endswith("/describe_index_stats") and method == "POST":
            return {"dimension": 1024, "totalVectorCount": 3, "namespaces": {"ns-alpha": {"vectorCount": 3}}}
        if "/vectors/list?" in url:
            if "paginationToken=page2" in url:
                return {"vectors": [{"id": "v-3"}], "pagination": {}}
            return {"vectors": [{"id": "v-1"}, {"id": "v-2"}], "pagination": {"next": "page2"}}
        if "/vectors/fetch?" in url:
            ids = []
            for part in url.split("?")[1].split("&"):
                if part.startswith("ids="):
                    ids.append(part.split("=", 1)[1])
            return {"vectors": {vid: sample_vectors[vid] for vid in ids if vid in sample_vectors}}
        raise AssertionError(f"Unexpected call: {method} {url}")

    monkeypatch.setattr(retriever, "_request_json", fake_request)

    out_jsonl = tmp_path / "backup.jsonl"
    out_manifest = tmp_path / "manifest.json"
    exp = export_index_snapshot(retriever, output_jsonl=out_jsonl, manifest_out=out_manifest, chunk_size=2, dry_run=False)
    assert exp["status"] == "exported"
    assert exp["exported_total_vectors"] == 3

    ver_ok = verify_snapshot_manifest(out_manifest, jsonl_path=out_jsonl)
    assert ver_ok["verified"] is True
    assert ver_ok["exported_total_vectors"] == 3

    out_jsonl.write_text(out_jsonl.read_text(encoding="utf-8") + '{"id":"tamper"}\n', encoding="utf-8")
    ver_bad = verify_snapshot_manifest(out_manifest, jsonl_path=out_jsonl)
    assert ver_bad["verified"] is False
    assert ver_bad["errors"]


def test_retriever_hydrates_from_committed_manifest_and_searches_offline(tmp_path: Path) -> None:
    manifest_path = REPO_ROOT / "data" / "engine" / "pinecone_pre_cliff_snapshot_manifest_2026_11_26.json"
    assert manifest_path.is_file()

    retriever = PineconeBM25HybridCorpusRetriever(force_offline=True)
    loaded = retriever.load_local_snapshot_corpus(manifest_path)
    assert loaded == 748
    assert len({d.namespace for d in retriever.documents}) == 8

    hits = retriever.search("Sinkhorn-Knopp optimal transport", top_k=5, use_rerank=True)
    assert len(hits) == 5
    assert hits[0].bm25_plus_score > 0.0

    ver = verify_snapshot_manifest(manifest_path)
    assert ver["verified"] is True
    assert ver["exported_total_vectors"] == 748

    temp_jsonl = tmp_path / "sample.jsonl"
    temp_jsonl.write_text(
        json.dumps({"id": "doc-1", "namespace": "gse-200-book-corpus", "metadata": {"title": "Optimal Transport Notes", "text": "Sinkhorn entropic scaling", "category": "book", "year": 2026}}) + "\n",
        encoding="utf-8",
    )
    retriever2 = PineconeBM25HybridCorpusRetriever(force_offline=True)
    assert retriever2.load_local_snapshot_corpus(temp_jsonl) == 1
    assert retriever2.documents[0].doc_id == "doc-1"


def test_nvidia_nim_live_catalog_and_router_alignment() -> None:
    catalog_path = REPO_ROOT / "data" / "engine" / "nvidia_nim_live_models_2026_11_26.json"
    assert catalog_path.is_file()
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    assert catalog["total_models"] == 30
    live_ids = {m["id"] for m in catalog["models"]}
    assert len(live_ids) == 30

    retired = set(catalog["retired_models_replaced"])

    nim_ep = TIER_DEFAULT_ENDPOINTS[TaskTier.TIER_1B_NVIDIA_NIM_GOVERNED]
    nim_model = nim_ep.split("/v1/", 1)[1]
    assert nim_model in live_ids
    assert nim_model not in retired

    lanes = get_cloud_credit_lanes_summary()
    for mid in lanes["nvidia_nim"]["live_verified_models"]:
        assert mid in live_ids
        assert mid not in retired

    ent = verify_enterprise_programs_and_services()
    for mid in ent["nvidia_inception_and_developer_program"]["nim_models_configured"]:
        assert mid in live_ids
        assert mid not in retired

    runner_src = Path(opencode_research_subagent_runner.__file__).read_text(encoding="utf-8")
    for dead_id in retired:
        assert dead_id not in runner_src, f"Retired NVIDIA NIM model {dead_id} still referenced in subagent runner"
    assert "nvidia/nemotron-3.5-lightning-30b-a3b" in runner_src


def test_zero_secrets_and_ascii_on_cloud_quad_artifacts() -> None:
    ascii_paths = [
        REPO_ROOT / "intelligence" / "retrieval" / "pinecone_hybrid_corpus_index.py",
        REPO_ROOT / "intelligence" / "providers" / "enterprise_ecosystem_and_cloud_router.py",
        REPO_ROOT / "scripts" / "ops" / "pinecone_zero_cost_snapshot_backup.py",
        REPO_ROOT / "data" / "engine" / "pinecone_pre_cliff_snapshot_manifest_2026_11_26.json",
        REPO_ROOT / "data" / "engine" / "nvidia_nim_live_models_2026_11_26.json",
        REPO_ROOT / "docs" / "engine" / "research" / "2026-11-26" / "CLOUD-QUAD-AUDIT-MONGODB-PINECONE-NVIDIA-AWS-2026-11-26.md",
        REPO_ROOT / "brain" / "feeds" / "2026-11-26" / "cloud_quad_audit_mongodb_pinecone_nvidia_aws.jsonl",
        REPO_ROOT / "tests" / "test_pinecone_zero_cost_snapshot_and_fallback.py",
    ]
    paths = ascii_paths + [
        REPO_ROOT / "intelligence" / "routing" / "zero_waste_model_router.py",
        REPO_ROOT / "scripts" / "ops" / "research_org" / "opencode_research_subagent_runner.py",
    ]
    etc_re = re.compile(r"\betc\.", re.IGNORECASE)
    secret_re = re.compile(r"(pcsk_[A-Za-z0-9_]{12,}|nvapi-[A-Za-z0-9_-]{12,}|AKIA[0-9A-Z]{16}|mongodb\+srv://[^:\s\"']+:[^@\s\"']+@[^\s\"']+)")
    for p in paths:
        assert p.is_file(), f"Missing artifact: {p}"
        assert p.stat().st_size < 2 * 1024 * 1024, f"File exceeds 2MB cap: {p}"
        raw = p.read_bytes()
        if p in ascii_paths:
            text = raw.decode("ascii")
        else:
            text = raw.decode("utf-8")
        assert not etc_re.search(text), f"Forbidden abbreviation found in {p}"
        assert not secret_re.search(text), f"Forbidden credential pattern found in {p}"
