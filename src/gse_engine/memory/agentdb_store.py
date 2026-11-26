"""Zero-cost local SQLite AgentDB hybrid vector + lexical episodic memory store.

Supports coach-speak verification (Tuesday claim vs Sunday snap count),
post-game autopsies, and situational archetypes with strict bitemporal
`recorded_utc <= as_of_utc` no-lookahead enforcement for walk-forward replays,
plus AgentDB Vector Search capabilities:
- Deterministic L2-normalized dense embeddings (`compute_hash_embedding`)
- Quantization (`binary` 32x, `scalar` 4x, `product` 16x, `none` 1x)
- Vectorized NumPy distance metrics (`cosine`, `euclidean`, `dot`)
- OrderedDict LRU query cache automatically invalidated on writes
- Maximal Marginal Relevance (`use_mmr=True`) diversity reranking
- Metadata filters (`$gte`, `$lte`, `$in`, exact match)
- Dual-polarity / external-verification / AdMem utility eviction hooks
- Batch upsert + JSON import/export round-trip
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
from collections import OrderedDict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_ALLOWED_METRICS = frozenset({"cosine", "euclidean", "dot"})
_ALLOWED_QUANT = frozenset({"binary", "scalar", "product", "none"})
_ALLOWED_POLARITIES = frozenset({"success", "failure", "neutral"})


@dataclass(frozen=True, slots=True)
class MemoryEntry:
    """Stored episodic or semantic memory record with bitemporal stamp."""

    entry_id: str
    namespace: str
    text: str
    recorded_utc: str
    metadata: dict[str, Any]


@dataclass(frozen=True, slots=True)
class MemorySearchHit:
    """Hybrid dense-cosine + RRF-lexical retrieval result."""

    entry: MemoryEntry
    score: float
    cosine_similarity: float
    lexical_overlap: float


def _normalize_vector(vec: Sequence[float]) -> np.ndarray:
    """Converts a numeric sequence to a unit L2 float64 NumPy vector."""
    arr = np.asarray(vec, dtype=np.float64)
    if arr.ndim != 1 or arr.size == 0:
        raise ValueError("Embedding vector must be non-empty 1D.")
    norm = float(np.linalg.norm(arr))
    return arr / norm if norm > 0.0 else arr


def _tokenize(text: str) -> set[str]:
    """Extracts lowercase alphanumeric tokens for lexical Jaccard scoring."""
    return set(_TOKEN_RE.findall(text.lower()))


def compute_hash_embedding(text: str, dimension: int = 256) -> list[float]:
    """Compute a deterministic, L2-normalized feature-hashing embedding without API calls."""
    if dimension <= 0:
        raise ValueError("dimension must be > 0")
    tokens = _TOKEN_RE.findall(text.lower())
    if not tokens:
        tokens = ["empty"]

    grams: list[str] = list(tokens)
    for i in range(len(tokens) - 1):
        grams.append(f"{tokens[i]}_{tokens[i + 1]}")
    for tok in tokens:
        if len(tok) >= 3:
            for j in range(len(tok) - 2):
                grams.append(f"c3:{tok[j : j + 3]}")

    vec = np.zeros(dimension, dtype=np.float64)
    for gram in grams:
        digest = hashlib.sha256(gram.encode("utf-8")).digest()
        for off in range(0, min(len(digest), 16), 2):
            slot = ((digest[off] << 8) | digest[(off + 1) % len(digest)]) % dimension
            sign = 1.0 if (digest[(off + 3) % len(digest)] % 2 == 0) else -1.0
            mag = 0.5 + (digest[(off + 5) % len(digest)] / 255.0)
            vec[slot] += sign * mag

    norm = float(np.linalg.norm(vec))
    if norm > 0.0:
        vec /= norm
    else:
        vec[0] = 1.0
    return [round(float(x), 6) for x in vec]


def quantize_embedding(vec: Sequence[float], quantization: str = "scalar") -> dict[str, Any]:
    """Quantize a vector using binary (32x), scalar (4x), product (16x), or none (1x)."""
    qtype = quantization.strip().lower()
    if qtype not in _ALLOWED_QUANT:
        raise ValueError(f"Unsupported quantization '{quantization}'; expected one of {sorted(_ALLOWED_QUANT)}")

    arr = [float(x) for x in vec]
    dim = len(arr)
    if dim == 0:
        raise ValueError("Cannot quantize empty vector")
    raw_bytes = dim * 4

    if qtype == "binary":
        bits = [1 if v >= 0.0 else 0 for v in arr]
        compressed_bytes = max(1, math.ceil(dim / 8))
        return {
            "quantization": "binary",
            "dimension": dim,
            "compressed_bytes": compressed_bytes,
            "compression_ratio": round(raw_bytes / compressed_bytes, 2),
            "codes": bits,
        }

    if qtype == "scalar":
        vmin = min(arr)
        vmax = max(arr)
        span = (vmax - vmin) if (vmax > vmin) else 1.0
        uint8_codes = [int(round(255.0 * (v - vmin) / span)) for v in arr]
        return {
            "quantization": "scalar",
            "dimension": dim,
            "compressed_bytes": dim,
            "compression_ratio": round(raw_bytes / dim, 2),
            "vmin": round(vmin, 6),
            "vmax": round(vmax, 6),
            "codes": uint8_codes,
        }

    if qtype == "product":
        subspaces = max(1, dim // 8)
        centroids: list[int] = []
        for s in range(subspaces):
            chunk = arr[s * 8 : (s + 1) * 8]
            mean_val = sum(chunk) / float(len(chunk))
            # Pack 8 values into 1 byte centroid (-1..+1 -> 0..255) -> 16x over 8 floats if packed as uint16 or 32x as uint8; cap 2 bytes/subspace for 16x
            code = max(0, min(65535, int(round((mean_val + 1.0) * 32767.5))))
            centroids.append(code)
        compressed_bytes = subspaces * 2
        return {
            "quantization": "product",
            "dimension": dim,
            "compressed_bytes": compressed_bytes,
            "compression_ratio": round(raw_bytes / compressed_bytes, 2),
            "codes": centroids,
        }

    return {
        "quantization": "none",
        "dimension": dim,
        "compressed_bytes": raw_bytes,
        "compression_ratio": 1.0,
        "codes": [round(x, 6) for x in arr],
    }


def _metadata_matches(meta: Mapping[str, Any], filters: Mapping[str, Any] | None) -> bool:
    if not filters:
        return True
    for key, spec in filters.items():
        val = meta.get(key)
        if isinstance(spec, Mapping):
            if "$gte" in spec:
                if val is None or val < spec["$gte"]:
                    return False
            if "$lte" in spec:
                if val is None or val > spec["$lte"]:
                    return False
            if "$in" in spec:
                allowed = spec["$in"]
                if val not in allowed:
                    return False
            if "$ne" in spec:
                if val == spec["$ne"]:
                    return False
        else:
            if val != spec:
                return False
    return True


class AgentDbMemoryStore:
    """SQLite-backed hybrid vector and lexical memory store without cloud cost."""

    def __init__(
        self,
        db_path: Path | str = ":memory:",
        dimension: int = 256,
        quantization: str = "scalar",
        cache_size: int = 1000,
    ) -> None:
        """Initializes schema over an in-memory or file-backed SQLite database."""
        qtype = quantization.strip().lower()
        if qtype not in _ALLOWED_QUANT:
            raise ValueError(f"Unsupported quantization '{quantization}'")
        self.dimension = int(dimension)
        self.quantization = qtype
        self.cache_size = max(0, int(cache_size))
        self._query_cache: OrderedDict[str, list[MemorySearchHit]] = OrderedDict()

        self._db_target = str(db_path)
        if self._db_target != ":memory:":
            Path(self._db_target).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._db_target)
        if self._db_target != ":memory:":
            self._conn.execute("PRAGMA journal_mode=WAL;")

        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                entry_id TEXT PRIMARY KEY,
                namespace TEXT NOT NULL,
                text TEXT NOT NULL,
                recorded_utc TEXT NOT NULL,
                embedding_json TEXT NOT NULL,
                metadata_json TEXT NOT NULL,
                polarity TEXT NOT NULL DEFAULT 'neutral',
                utility_score REAL NOT NULL DEFAULT 0.5,
                external_verified INTEGER NOT NULL DEFAULT 0,
                quantization_json TEXT NOT NULL DEFAULT '{}'
            )
            """
        )
        # Idempotent migration for pre-existing DB files created with old schema
        existing_cols = {
            row[1] for row in self._conn.execute("PRAGMA table_info(memories)").fetchall()
        }
        migrations = {
            "polarity": "ALTER TABLE memories ADD COLUMN polarity TEXT NOT NULL DEFAULT 'neutral'",
            "utility_score": "ALTER TABLE memories ADD COLUMN utility_score REAL NOT NULL DEFAULT 0.5",
            "external_verified": "ALTER TABLE memories ADD COLUMN external_verified INTEGER NOT NULL DEFAULT 0",
            "quantization_json": "ALTER TABLE memories ADD COLUMN quantization_json TEXT NOT NULL DEFAULT '{}'",
        }
        for col, ddl in migrations.items():
            if col not in existing_cols:
                self._conn.execute(ddl)
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_memories_ns_time ON memories (namespace, recorded_utc)"
        )
        self._conn.commit()

    def close(self) -> None:
        """Closes the underlying SQLite connection."""
        self._conn.close()

    def _invalidate_cache(self) -> None:
        self._query_cache.clear()

    def _prepare_row_tuple(
        self,
        *,
        entry_id: str,
        namespace: str,
        text: str,
        embedding: Sequence[float] | None,
        recorded_utc: str,
        metadata: Mapping[str, Any] | None,
        polarity: str,
        utility_score: float,
        external_verified: bool,
    ) -> tuple[tuple[object, ...], MemoryEntry]:
        pol = polarity.strip().lower()
        if pol not in _ALLOWED_POLARITIES:
            pol = "neutral"
        raw_emb = embedding if embedding is not None else compute_hash_embedding(text, dimension=self.dimension)
        unit_vec = _normalize_vector(raw_emb)
        vec_list = unit_vec.tolist()
        quant_summary = quantize_embedding(vec_list, quantization=self.quantization)
        meta_dict = dict(metadata or {})
        row_tuple = (
            entry_id,
            namespace,
            text,
            recorded_utc,
            json.dumps(vec_list),
            json.dumps(meta_dict, sort_keys=True),
            pol,
            float(utility_score),
            1 if external_verified else 0,
            json.dumps(quant_summary, sort_keys=True),
        )
        entry = MemoryEntry(
            entry_id=entry_id,
            namespace=namespace,
            text=text,
            recorded_utc=recorded_utc,
            metadata=meta_dict,
        )
        return row_tuple, entry

    def upsert(
        self,
        entry_id: str,
        namespace: str,
        text: str,
        embedding: Sequence[float] | None,
        recorded_utc: str,
        metadata: Mapping[str, Any] | None = None,
        *,
        polarity: str = "neutral",
        utility_score: float = 0.5,
        external_verified: bool = False,
    ) -> MemoryEntry:
        """Inserts or updates a memory record with normalized dense vector."""
        row_tuple, entry = self._prepare_row_tuple(
            entry_id=entry_id,
            namespace=namespace,
            text=text,
            embedding=embedding,
            recorded_utc=recorded_utc,
            metadata=metadata,
            polarity=polarity,
            utility_score=utility_score,
            external_verified=external_verified,
        )
        self._conn.execute(
            """
            INSERT INTO memories (
                entry_id, namespace, text, recorded_utc, embedding_json, metadata_json,
                polarity, utility_score, external_verified, quantization_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(entry_id) DO UPDATE SET
                namespace = excluded.namespace,
                text = excluded.text,
                recorded_utc = excluded.recorded_utc,
                embedding_json = excluded.embedding_json,
                metadata_json = excluded.metadata_json,
                polarity = excluded.polarity,
                utility_score = excluded.utility_score,
                external_verified = excluded.external_verified,
                quantization_json = excluded.quantization_json
            """,
            row_tuple,
        )
        self._conn.commit()
        self._invalidate_cache()
        return entry

    def upsert_with_receipt(
        self,
        *,
        entry_id: str,
        namespace: str,
        text: str,
        receipt: Mapping[str, Any],
        verify_receipt_fn: Callable[[Mapping[str, Any]], bool],
        embedding: Sequence[float] | None = None,
        recorded_utc: str,
        metadata: Mapping[str, Any] | None = None,
        polarity: str = "success",
        utility_score: float = 0.85,
    ) -> MemoryEntry:
        """Epistemic Guard provenance boundary: reject failed or unverified MCP receipts."""
        if not bool(receipt.get("executed")) or not bool(receipt.get("ok")) or not verify_receipt_fn(receipt):
            raise PermissionError("unverified_or_failed_receipt")
        enriched_meta = dict(metadata or {})
        enriched_meta["receipt_id"] = str(receipt.get("receipt_id", ""))
        enriched_meta["merkle_leaf_sha256"] = str(receipt.get("merkle_leaf_sha256", ""))
        enriched_meta["schema_pin_sha256"] = str(receipt.get("schema_pin_sha256", ""))
        return self.upsert(
            entry_id=entry_id,
            namespace=namespace,
            text=text,
            embedding=embedding,
            recorded_utc=recorded_utc,
            metadata=enriched_meta,
            polarity=polarity,
            utility_score=utility_score,
            external_verified=True,
        )

    def batch_upsert(self, records: Sequence[Mapping[str, Any]]) -> int:
        """Inserts or updates many records inside a single SQLite transaction."""
        rows: list[tuple[object, ...]] = []
        for rec in records:
            row_tuple, _ = self._prepare_row_tuple(
                entry_id=str(rec["entry_id"]),
                namespace=str(rec.get("namespace", "default")),
                text=str(rec["text"]),
                embedding=rec.get("embedding"),
                recorded_utc=str(rec["recorded_utc"]),
                metadata=rec.get("metadata"),
                polarity=str(rec.get("polarity", "neutral")),
                utility_score=float(rec.get("utility_score", 0.5)),
                external_verified=bool(rec.get("external_verified", False)),
            )
            rows.append(row_tuple)
        if not rows:
            return 0
        self._conn.executemany(
            """
            INSERT INTO memories (
                entry_id, namespace, text, recorded_utc, embedding_json, metadata_json,
                polarity, utility_score, external_verified, quantization_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(entry_id) DO UPDATE SET
                namespace = excluded.namespace,
                text = excluded.text,
                recorded_utc = excluded.recorded_utc,
                embedding_json = excluded.embedding_json,
                metadata_json = excluded.metadata_json,
                polarity = excluded.polarity,
                utility_score = excluded.utility_score,
                external_verified = excluded.external_verified,
                quantization_json = excluded.quantization_json
            """,
            rows,
        )
        self._conn.commit()
        self._invalidate_cache()
        return len(rows)

    def hybrid_search(
        self,
        query_embedding: Sequence[float] | None,
        query_text: str,
        *,
        as_of_utc: str,
        top_k: int = 5,
        namespace: str | None = None,
        metric: str = "cosine",
        use_mmr: bool = False,
        mmr_lambda: float = 0.7,
        min_score: float = -1.0,
        filters: Mapping[str, Any] | None = None,
        polarity: str | None = None,
        require_external_verified: bool = False,
        utility_weight: float = 0.0,
    ) -> list[MemorySearchHit]:
        """Retrieves bitemporally valid memories (`recorded_utc <= as_of_utc`) via vectorized similarity + RRF + optional MMR."""
        metric_norm = metric.strip().lower()
        if metric_norm not in _ALLOWED_METRICS:
            raise ValueError(f"Unsupported metric '{metric}'; expected one of {sorted(_ALLOWED_METRICS)}")

        q_vec = _normalize_vector(
            query_embedding if query_embedding is not None else compute_hash_embedding(query_text, dimension=self.dimension)
        )
        q_tokens = _tokenize(query_text)

        cache_key = ""
        if self.cache_size > 0:
            key_blob = json.dumps(
                {
                    "q": [round(float(x), 5) for x in q_vec[:12]],
                    "qt": query_text,
                    "as_of": as_of_utc,
                    "k": top_k,
                    "ns": namespace,
                    "m": metric_norm,
                    "mmr": use_mmr,
                    "lam": mmr_lambda,
                    "min": min_score,
                    "flt": filters,
                    "pol": polarity,
                    "ext": require_external_verified,
                    "uw": utility_weight,
                },
                sort_keys=True,
                default=str,
            )
            cache_key = hashlib.sha256(key_blob.encode("utf-8")).hexdigest()[:24]
            if cache_key in self._query_cache:
                self._query_cache.move_to_end(cache_key)
                return list(self._query_cache[cache_key])

        sql = (
            "SELECT entry_id, namespace, text, recorded_utc, embedding_json, metadata_json, "
            "polarity, utility_score, external_verified "
            "FROM memories WHERE recorded_utc <= ?"
        )
        params: list[object] = [as_of_utc]
        if namespace is not None:
            sql += " AND namespace = ?"
            params.append(namespace)
        if polarity is not None:
            sql += " AND polarity = ?"
            params.append(polarity.strip().lower())
        if require_external_verified:
            sql += " AND external_verified = 1"

        rows = self._conn.execute(sql, params).fetchall()
        if not rows:
            return []

        entries: list[MemoryEntry] = []
        vecs: list[np.ndarray] = []
        lex_scores: list[float] = []
        utilities: list[float] = []

        for entry_id, ns, text, rec_utc, emb_json, meta_json, _pol, util_s, _ext in rows:
            vec = np.asarray(json.loads(emb_json), dtype=np.float64)
            if vec.shape != q_vec.shape:
                continue
            meta_dict = dict(json.loads(meta_json))
            if not _metadata_matches(meta_dict, filters):
                continue
            tokens = _tokenize(text)
            union_size = len(q_tokens | tokens)
            jaccard = (len(q_tokens & tokens) / union_size) if union_size > 0 else 0.0
            entries.append(
                MemoryEntry(
                    entry_id=str(entry_id),
                    namespace=str(ns),
                    text=str(text),
                    recorded_utc=str(rec_utc),
                    metadata=meta_dict,
                )
            )
            vecs.append(vec)
            lex_scores.append(jaccard)
            utilities.append(float(util_s))

        if not entries:
            return []

        mat = np.vstack(vecs)
        if metric_norm in {"cosine", "dot"}:
            sims = mat @ q_vec
        else:
            dists = np.linalg.norm(mat - q_vec, axis=1)
            sims = 1.0 / (1.0 + dists)

        keep_indices = [i for i in range(len(entries)) if float(sims[i]) >= min_score]
        if not keep_indices:
            return []

        cos_ranked = sorted(keep_indices, key=lambda i: float(sims[i]), reverse=True)
        lex_ranked = sorted(keep_indices, key=lambda i: lex_scores[i], reverse=True)
        cos_rank_map = {idx: r + 1 for r, idx in enumerate(cos_ranked)}
        lex_rank_map = {idx: r + 1 for r, idx in enumerate(lex_ranked)}

        rrf_k = 60.0
        scored_idx: list[tuple[int, float, float, float]] = []
        for idx in keep_indices:
            sim = float(sims[idx])
            lex = lex_scores[idx]
            rrf = (1.0 / (rrf_k + cos_rank_map[idx])) + (1.0 / (rrf_k + lex_rank_map[idx]))
            combined = 0.75 * max(0.0, sim) + 0.25 * lex + rrf + utility_weight * utilities[idx]
            scored_idx.append((idx, round(combined, 6), round(sim, 6), round(lex, 6)))

        scored_idx.sort(key=lambda item: item[1], reverse=True)
        k_limit = max(1, int(top_k))

        if use_mmr and len(scored_idx) > 1:
            pool_cap = max(k_limit * 4, 24)
            candidates = scored_idx[:pool_cap]
            chosen: list[tuple[int, float, float, float]] = [candidates.pop(0)]
            while len(chosen) < k_limit and candidates:
                best_pos = 0
                best_mmr = -1e9
                sel_vecs = np.vstack([vecs[item[0]] for item in chosen])
                for pos, (c_idx, c_comb, _c_sim, _c_lex) in enumerate(candidates):
                    red = float(np.max(sel_vecs @ vecs[c_idx]))
                    mmr_score = mmr_lambda * c_comb - (1.0 - mmr_lambda) * red
                    if mmr_score > best_mmr:
                        best_mmr = mmr_score
                        best_pos = pos
                chosen.append(candidates.pop(best_pos))
            final_items = chosen
        else:
            final_items = scored_idx[:k_limit]

        hits = [
            MemorySearchHit(
                entry=entries[idx],
                score=comb,
                cosine_similarity=sim,
                lexical_overlap=lex,
            )
            for idx, comb, sim, lex in final_items
        ]

        if self.cache_size > 0 and cache_key:
            if len(self._query_cache) >= self.cache_size:
                self._query_cache.popitem(last=False)
            self._query_cache[cache_key] = list(hits)

        return hits

    def consolidate_by_utility(
        self,
        min_utility: float = 0.20,
        max_entries: int = 10000,
    ) -> dict[str, int]:
        """AdMem-inspired utility pruning and capacity-bounded consolidation."""
        before = int(self._conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0])
        self._conn.execute("DELETE FROM memories WHERE utility_score < ?", (float(min_utility),))
        after_thresh = int(self._conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0])
        if after_thresh > max_entries:
            self._conn.execute(
                """
                DELETE FROM memories
                WHERE entry_id NOT IN (
                    SELECT entry_id FROM memories
                    ORDER BY external_verified DESC, utility_score DESC, recorded_utc DESC
                    LIMIT ?
                )
                """,
                (int(max_entries),),
            )
        self._conn.commit()
        after = int(self._conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0])
        self._invalidate_cache()
        return {"before": before, "after": after, "pruned": before - after}

    def export_json(self, out_path: Path | str) -> int:
        """Export all stored vectors and metadata to a portable JSON file."""
        rows = self._conn.execute(
            """
            SELECT entry_id, namespace, text, recorded_utc, embedding_json, metadata_json,
                   polarity, utility_score, external_verified
            FROM memories ORDER BY recorded_utc ASC, entry_id ASC
            """
        ).fetchall()
        payload = [
            {
                "entry_id": r[0],
                "namespace": r[1],
                "text": r[2],
                "recorded_utc": r[3],
                "embedding": json.loads(r[4]),
                "metadata": json.loads(r[5]),
                "polarity": r[6],
                "utility_score": r[7],
                "external_verified": bool(r[8]),
            }
            for r in rows
        ]
        out_p = Path(out_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return len(payload)

    def import_json(self, in_path: Path | str) -> int:
        """Import vectors and metadata from a JSON export created by `export_json`."""
        payload = json.loads(Path(in_path).read_text(encoding="utf-8"))
        return self.batch_upsert(payload)

    def stats(self) -> dict[str, int]:
        """Returns memory counts grouped by namespace."""
        rows = self._conn.execute(
            "SELECT namespace, COUNT(*) FROM memories GROUP BY namespace ORDER BY namespace"
        ).fetchall()
        return {str(ns): int(cnt) for ns, cnt in rows}

    def detailed_stats(self) -> dict[str, Any]:
        """Return extended vector store diagnostics (dimension, quantization, cache, polarities)."""
        ns_counts = self.stats()
        pol_rows = self._conn.execute(
            "SELECT polarity, COUNT(*) FROM memories GROUP BY polarity ORDER BY polarity"
        ).fetchall()
        ext_count = int(
            self._conn.execute("SELECT COUNT(*) FROM memories WHERE external_verified = 1").fetchone()[0]
        )
        total = sum(ns_counts.values())
        return {
            "db_target": self._db_target,
            "total_records": total,
            "dimension": self.dimension,
            "quantization": self.quantization,
            "cache_entries": len(self._query_cache),
            "cache_capacity": self.cache_size,
            "external_verified_count": ext_count,
            "namespaces": ns_counts,
            "polarities": {str(p): int(c) for p, c in pol_rows},
        }
