"""Unit and live-corpus tests for AgentDB SQLite hybrid vector search store."""

from __future__ import annotations

import json
from pathlib import Path

from gse_engine.memory.agentdb_store import (
    AgentDbMemoryStore,
    compute_hash_embedding,
    quantize_embedding,
)
from scripts.ops.agentdb_vector_search import collect_gse_corpus_records


def test_hybrid_search_ranks_semantic_and_lexical_match_and_enforces_no_lookahead() -> None:
    """Bitemporal `as_of_utc` filter must exclude future-week records completely."""
    store = AgentDbMemoryStore(":memory:")
    try:
        store.upsert(
            "mem_past_snap_count",
            namespace="coach_speak",
            text="Coach stated WR2 is on a 60 percent pitch count after hamstring tweak",
            embedding=[0.9, 0.1, 0.0],
            recorded_utc="2026-11-08T16:00:00Z",
            metadata={"week": 9, "team": "CIN"},
        )
        store.upsert(
            "mem_past_weather",
            namespace="weather",
            text="Heavy crosswind gusting 24 mph expected in Cleveland",
            embedding=[0.1, 0.9, 0.0],
            recorded_utc="2026-11-09T12:00:00Z",
            metadata={"week": 9, "team": "CLE"},
        )
        store.upsert(
            "mem_future_leak",
            namespace="coach_speak",
            text="Future week 11 box score pitch count outcome already settled",
            embedding=[1.0, 0.0, 0.0],
            recorded_utc="2026-11-22T22:00:00Z",
            metadata={"week": 11, "team": "CIN"},
        )

        hits = store.hybrid_search(
            query_embedding=[0.95, 0.05, 0.0],
            query_text="hamstring pitch count",
            as_of_utc="2026-11-15T12:00:00Z",
            top_k=5,
        )

        hit_ids = [h.entry.entry_id for h in hits]
        assert "mem_future_leak" not in hit_ids
        assert hits[0].entry.entry_id == "mem_past_snap_count"
        assert store.stats() == {"coach_speak": 2, "weather": 1}
    finally:
        store.close()


def test_quantization_metrics_mmr_filters_and_cache(tmp_path: Path) -> None:
    vec = compute_hash_embedding("Merkle commitment pre-kickoff delivery manifest", dimension=64)
    assert quantize_embedding(vec, "binary")["compression_ratio"] == 32.0
    assert quantize_embedding(vec, "scalar")["compression_ratio"] == 4.0
    assert quantize_embedding(vec, "product")["compression_ratio"] == 16.0
    assert quantize_embedding(vec, "none")["compression_ratio"] == 1.0

    store = AgentDbMemoryStore(db_path=tmp_path / "vec.sqlite", dimension=64, quantization="scalar")
    try:
        store.batch_upsert(
            [
                {
                    "entry_id": "dup_1",
                    "namespace": "lessons",
                    "text": "Merkle delivery manifest pre-kickoff fail-closed root lock",
                    "recorded_utc": "2026-11-25T10:00:00Z",
                    "polarity": "failure",
                    "utility_score": 0.90,
                    "external_verified": True,
                    "metadata": {"week": 12, "team": "BUF"},
                },
                {
                    "entry_id": "dup_2",
                    "namespace": "lessons",
                    "text": "Merkle delivery manifest pre-kickoff fail-closed root lock duplicate",
                    "recorded_utc": "2026-11-25T11:00:00Z",
                    "polarity": "failure",
                    "utility_score": 0.10,
                    "external_verified": False,
                    "metadata": {"week": 12, "team": "BUF"},
                },
                {
                    "entry_id": "diverse_3",
                    "namespace": "lessons",
                    "text": "Member delivery manifest checksum routes checkout safely on Buffalo slate",
                    "recorded_utc": "2026-11-26T10:00:00Z",
                    "polarity": "success",
                    "utility_score": 0.95,
                    "external_verified": True,
                    "metadata": {"week": 12, "team": "KC"},
                },
            ]
        )

        # Metadata + external verified filters
        filt_hits = store.hybrid_search(
            None,
            "Merkle delivery manifest",
            as_of_utc="2026-11-26T23:59:59Z",
            top_k=5,
            metric="euclidean",
            filters={"week": {"$gte": 12}, "team": {"$in": ["BUF", "KC"]}},
            require_external_verified=True,
        )
        assert [h.entry.entry_id for h in filt_hits] == ["dup_1", "diverse_3"] or {h.entry.entry_id for h in filt_hits} == {"dup_1", "diverse_3"}

        # MMR pushes diverse_3 above near-duplicate dup_2 when polarity/verified unfiltered
        mmr_hits = store.hybrid_search(
            None,
            "Merkle delivery manifest pre-kickoff",
            as_of_utc="2026-11-26T23:59:59Z",
            top_k=2,
            metric="dot",
            use_mmr=True,
            mmr_lambda=0.4,
        )
        assert len(mmr_hits) == 2
        assert mmr_hits[0].entry.entry_id == "dup_1"
        assert mmr_hits[1].entry.entry_id == "diverse_3"

        # Cache hit and JSON export/import + AdMem utility eviction
        assert len(store._query_cache) >= 2
        export_p = tmp_path / "export.json"
        assert store.export_json(export_p) == 3
        evict = store.consolidate_by_utility(min_utility=0.5)
        assert evict["pruned"] == 1
        assert evict["after"] == 2
        assert len(store._query_cache) == 0

        store2 = AgentDbMemoryStore(":memory:", dimension=64)
        try:
            assert store2.import_json(export_p) == 3
            assert store2.detailed_stats()["external_verified_count"] == 2
        finally:
            store2.close()
    finally:
        store.close()


def test_index_live_gse_corpus_semantic_recall(tmp_path: Path) -> None:
    records = collect_gse_corpus_records()
    assert len(records) >= 90

    store = AgentDbMemoryStore(db_path=tmp_path / "gse_live.sqlite", dimension=256, quantization="scalar")
    try:
        n = store.batch_upsert(records)
        assert n == len(records)

        h1 = store.hybrid_search(
            None,
            "Merkle pre-kickoff member delivery manifest fail closed",
            as_of_utc="2026-11-26T23:59:59Z",
            top_k=3,
            use_mmr=True,
        )
        assert len(h1) == 3
        assert any("merkle" in h.entry.text.lower() or "manifest" in h.entry.text.lower() for h in h1)

        h2 = store.hybrid_search(
            None,
            "AdMem dual polarity noisy-OR eviction",
            as_of_utc="2026-11-26T23:59:59Z",
            top_k=3,
        )
        assert len(h2) == 3
        assert any("admem" in h.entry.text.lower() or "dual" in h.entry.text.lower() for h in h2)
        assert json.loads(json.dumps(store.detailed_stats()))["total_records"] == len(records)
    finally:
        store.close()
