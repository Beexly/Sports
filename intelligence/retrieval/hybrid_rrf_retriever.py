"""Wave 3 Step 2 (C2): Hybrid BM25 + Dense Cosine Retriever with Reciprocal Rank Fusion (k_rrf = 60).

Closes the flagged knowledge-graph dense-retrieval gap from Wave 3 without requiring
external API keys: pairs Okapi BM25 (k1=1.2, b=0.75) lexical ranking with TF-IDF
sublinear dense n-gram cosine similarity, fused strictly by exact RRF (k_rrf = 60).
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CORPUS_DIR = REPO_ROOT / "docs" / "data-sources" / "research" / "2026-11-14" / "sweep-ingestion"
DEFAULT_RRF_AUDIT_PATH = REPO_ROOT / "data" / "ops" / "hybrid_rrf_corpus_audit_2026_11_29.json"

TOKEN_RE = re.compile(r"[a-z0-9_]+")


def _tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall((text or "").lower())


class HybridRRFRetriever:
    """BM25 + dense TF-IDF cosine hybrid retriever using exact RRF (k_rrf=60)."""

    def __init__(
        self,
        docs: Sequence[tuple[str, str]],
        k1: float = 1.2,
        b: float = 0.75,
        k_rrf: int = 60,
    ) -> None:
        self.doc_ids = [d[0] for d in docs]
        self.texts = [d[1] for d in docs]
        self.k1 = float(k1)
        self.b = float(b)
        self.k_rrf = int(k_rrf)
        self.n_docs = len(docs)

        self.tokenized = [_tokenize(t) for t in self.texts]
        self.doc_lens = np.asarray([len(toks) for toks in self.tokenized], dtype=np.float64)
        self.avgdl = float(np.mean(self.doc_lens)) if self.n_docs > 0 else 1.0

        self.tfs: list[Counter[str]] = [Counter(toks) for toks in self.tokenized]
        df: Counter[str] = Counter()
        for tf in self.tfs:
            for term in tf.keys():
                df[term] += 1
        self.idf: dict[str, float] = {
            term: math.log((self.n_docs - freq + 0.5) / (freq + 0.5) + 1.0)
            for term, freq in df.items()
        }

        if self.n_docs > 0:
            self.vectorizer = TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
                sublinear_tf=True,
                max_features=12000,
            )
            self.dense_matrix = self.vectorizer.fit_transform(self.texts)
        else:
            self.vectorizer = None
            self.dense_matrix = None

    @classmethod
    def from_directory(cls, corpus_dir: Path | None = None, k_rrf: int = 60) -> "HybridRRFRetriever":
        base = corpus_dir or DEFAULT_CORPUS_DIR
        docs: list[tuple[str, str]] = []
        if base.is_dir():
            for p in sorted(base.rglob("*.md")):
                rel = str(p.relative_to(REPO_ROOT)).replace("\\", "/")
                docs.append((rel, p.read_text(encoding="utf-8", errors="ignore")))
        return cls(docs=docs, k_rrf=k_rrf)

    def _bm25_scores(self, query_tokens: list[str]) -> np.ndarray:
        scores = np.zeros(self.n_docs, dtype=np.float64)
        if self.n_docs == 0:
            return scores
        for term in query_tokens:
            idf = self.idf.get(term)
            if idf is None:
                continue
            for idx, tf_map in enumerate(self.tfs):
                tf = tf_map.get(term, 0)
                if tf > 0:
                    denom = tf + self.k1 * (1.0 - self.b + self.b * (self.doc_lens[idx] / max(1e-9, self.avgdl)))
                    scores[idx] += idf * ((tf * (self.k1 + 1.0)) / denom)
        return scores

    def _dense_scores(self, query: str) -> np.ndarray:
        if self.n_docs == 0 or self.vectorizer is None or self.dense_matrix is None:
            return np.zeros(self.n_docs, dtype=np.float64)
        qv = self.vectorizer.transform([query])
        sims = (self.dense_matrix @ qv.T).toarray().ravel()
        return sims

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        if self.n_docs == 0:
            return []
        q_toks = _tokenize(query)
        bm25 = self._bm25_scores(q_toks)
        dense = self._dense_scores(query)

        bm25_order = np.argsort(-bm25)
        dense_order = np.argsort(-dense)
        bm25_rank = {int(doc_i): rank for rank, doc_i in enumerate(bm25_order, start=1)}
        dense_rank = {int(doc_i): rank for rank, doc_i in enumerate(dense_order, start=1)}

        fused: list[dict[str, Any]] = []
        for idx in range(self.n_docs):
            r_b = bm25_rank[idx]
            r_d = dense_rank[idx]
            rrf = (1.0 / (self.k_rrf + r_b)) + (1.0 / (self.k_rrf + r_d))
            fused.append({
                "doc_path": self.doc_ids[idx],
                "rrf_score": round(rrf, 6),
                "bm25_rank": r_b,
                "bm25_score": round(float(bm25[idx]), 4),
                "dense_rank": r_d,
                "dense_cosine": round(float(dense[idx]), 4),
            })
        fused.sort(key=lambda x: (-x["rrf_score"], x["bm25_rank"]))
        return fused[: max(1, int(top_k))]


def build_and_audit_hybrid_rrf(
    corpus_dir: Path | None = None,
    out_path: Path | None = None,
    write_artifact: bool = True,
) -> dict[str, Any]:
    """Index local sweep-ingestion + book-reads markdown corpus and benchmark 5 key queries."""
    ret = HybridRRFRetriever.from_directory(corpus_dir=corpus_dir, k_rrf=60)
    queries = [
        "anytime-valid e-process confidence sequences",
        "absorbing chain fundamental matrix Grinstead Snell",
        "CLIPP Ben Jenkins offensive linemen tracking",
        "Baker McHale forecasting exact scores NFL",
        "Michels dissertation kernel smoothing null pipeline",
    ]
    benchmarks = {q: ret.search(q, top_k=3) for q in queries}
    payload = {
        "schema": "hybrid_rrf_corpus_audit_v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "k_rrf": ret.k_rrf,
        "bm25_params": {"k1": ret.k1, "b": ret.b},
        "indexed_documents_count": ret.n_docs,
        "benchmarks": benchmarks,
    }
    if write_artifact:
        target = out_path or DEFAULT_RRF_AUDIT_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload
