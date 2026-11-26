"""Tests for the cost-guarded Agent Platform RAG Engine manager and spec."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from gse_engine.memory.agentdb_store import AgentDbMemoryStore
from scripts.ops.agent_platform_rag_manager import (
    RagCostGuardError,
    assert_cost_safe_rag_backend,
    classify_rag_engine_config,
    filter_safe_gcs_ingest_uris,
    generate_grounded_answer,
    hybrid_retrieve,
    validate_rag_corpus_spec,
)


def test_rag_corpus_spec_passes_all_cost_and_paywall_invariants() -> None:
    report = validate_rag_corpus_spec()
    assert report["ok"] is True, f"Spec violations: {report['violations']}"
    assert report["violations"] == []
    assert report["checks_passed"] == report["checks_total"]


def test_classify_and_cost_guard_blocks_spanner_and_allows_serverless() -> None:
    spanner_proto_text = (
        'name: "projects/galaxysportsedge/locations/us-central1/ragEngineConfig"\n'
        "rag_managed_db_config {\n  basic {\n  }\n  spanner {\n    basic {\n    }\n  }\n}\n"
    )
    spanner_info = classify_rag_engine_config(spanner_proto_text)
    assert spanner_info["mode"] == "spanner.basic"
    assert spanner_info["spanner_idle_billing_risk"] is True
    with pytest.raises(RagCostGuardError):
        assert_cost_safe_rag_backend(spanner_info)

    serverless_info = classify_rag_engine_config({"rag_managed_db_config": {"serverless": {}}})
    assert serverless_info["mode"] == "serverless"
    assert serverless_info["spanner_idle_billing_risk"] is False
    assert_cost_safe_rag_backend(serverless_info)

    unprov_info = classify_rag_engine_config({"rag_managed_db_config": {"unprovisioned": {}}})
    assert unprov_info["mode"] == "unprovisioned"
    assert unprov_info["spanner_idle_billing_risk"] is False
    assert_cost_safe_rag_backend(unprov_info)


def test_gcs_ingest_filter_blocks_paywall_secrets_and_embedding_bomb() -> None:
    candidates = [
        {
            "uri": "gs://galaxysportsedge-gse-data/live/current_nfl_context_snapshot.json",
            "size_bytes": 70108,
        },
        {
            "uri": "gs://galaxysportsedge-gse-data/live/current_breaking_news_turbulence.json",
            "size_bytes": 199605,
        },
        {
            "uri": "gs://galaxysportsedge-gse-data/live/live_ev_board.json",
            "size_bytes": 1409,
        },
        {
            "uri": "gs://galaxysportsedge-gse-data/live/master_connector_control_plane_latest.json",
            "size_bytes": 10922,
        },
        {
            "uri": "gs://galaxysportsedge-gse-data/hermes/batches/deepseek_batch_tasks.jsonl",
            "size_bytes": 2936557702,
        },
        {
            "uri": "gs://other-unapproved-bucket/public.json",
            "size_bytes": 1024,
        },
    ]
    res = filter_safe_gcs_ingest_uris(candidates)
    allowed_uris = [item["uri"] for item in res["allowed"]]
    assert allowed_uris == [
        "gs://galaxysportsedge-gse-data/live/current_nfl_context_snapshot.json",
        "gs://galaxysportsedge-gse-data/live/current_breaking_news_turbulence.json",
    ]
    assert res["total_allowed_bytes"] == 70108 + 199605
    denied_map = {item["uri"]: item["reason"] for item in res["denied"]}
    assert denied_map["gs://galaxysportsedge-gse-data/live/live_ev_board.json"].startswith("denied_pattern:")
    assert denied_map["gs://galaxysportsedge-gse-data/live/master_connector_control_plane_latest.json"].startswith(
        "denied_pattern:"
    )
    assert denied_map["gs://galaxysportsedge-gse-data/hermes/batches/deepseek_batch_tasks.jsonl"].startswith(
        "denied_pattern:"
    )
    assert denied_map["gs://other-unapproved-bucket/public.json"] == "unapproved_bucket"


def test_tier_rc_generation_requires_explicit_confirmation_and_formats_prompt() -> None:
    corpus_id = "projects/401722503155/locations/us-central1/ragCorpora/12345"
    res = generate_grounded_answer(
        project_id="galaxysportsedge",
        location="us-central1",
        corpus_name=corpus_id,
        query="Summarize Week 12 NFL weather turbulence.",
        model="gemini-2.5-flash",
        confirmed=False,
    )
    assert res["executed"] is False
    assert res["requires_confirmation"] is True
    prompt = res["confirmation_prompt"]
    assert corpus_id in prompt
    assert "gemini-2.5-flash" in prompt
    assert "Summarize Week 12 NFL weather turbulence." in prompt
    assert "Do you confirm? [Yes/No]" in prompt


def test_hybrid_retrieve_uses_zero_cost_local_agentdb_when_no_cloud_corpus(tmp_path: Path) -> None:
    db_file = tmp_path / "local_agentdb.sqlite"
    store = AgentDbMemoryStore(db_path=db_file)
    try:
        store.upsert(
            entry_id="doc-conformal-1",
            namespace="engine_docs",
            text="Conformal prediction calibration produces distribution-free prediction intervals.",
            embedding=None,
            recorded_utc="2026-11-26T12:00:00Z",
            metadata={"source": "unit_test"},
            polarity="positive",
            utility_score=0.9,
            external_verified=True,
        )
    finally:
        store.close()

    res = hybrid_retrieve(query="conformal calibration", top_k=2, db_path=db_file)
    assert res["backend"] == "local_agentdb_zero_cost"
    assert res["estimated_cloud_cost_usd"] == 0.0
    assert res["hit_count"] == 1
    assert res["hits"][0]["entry_id"] == "doc-conformal-1"


def test_no_attribution_leak_and_pure_ascii_in_generated_artifacts() -> None:
    forbidden_a = "CLOUDSDK_" + "METRICS_REQUEST_ATTRIBUTION"
    forbidden_b = "agent-" + "skills/1.0"
    targets = [
        REPO_ROOT / "infra" / "gcp-agent-platform" / "rag-corpus-spec.json",
        REPO_ROOT / "scripts" / "ops" / "agent_platform_rag_manager.py",
        REPO_ROOT / "tests" / "test_agent_platform_rag_manager.py",
    ]
    posture_file = REPO_ROOT / "data" / "ops" / "agent_platform_rag_posture_2026_11_26.json"
    if posture_file.exists():
        json.loads(posture_file.read_text(encoding="utf-8"))
        targets.append(posture_file)

    for path in targets:
        raw = path.read_text(encoding="utf-8")
        assert raw.isascii(), f"Non-ASCII character in {path}"
        assert forbidden_a not in raw, f"Attribution env var leaked in {path}"
        assert forbidden_b not in raw, f"Attribution token leaked in {path}"
