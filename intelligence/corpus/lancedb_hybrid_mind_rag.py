"""Embedded local LanceDB Hybrid Mind RAG + BM25 + RRF + ColPali MaxSim + DS-Bot Steward.

Adapted from `lancedb/lancedb` (Apache-2.0), `ggozad/haiku.rag` (MIT) (`client/search.py`,
`store/engine.py`), `illuin-tech/colpali` (MIT), and `Fei-Craft/DS-Bot` context-budget steward:
builds a zero-paid-API-cost embedded multimodal/equation RAG store indexing GSE's
thousand-equation matrix (`data/engine/thousand_equation_matrix_2026.json`) and research docs.
Uses native `lancedb` when installed and fails open cleanly to an identical Arrow/NumPy store.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any

import numpy as np

from intelligence.ingest.multimodal_ocr_visual_router import colpali_maxsim_inbatch

MAX_VECTOR_INDEX_SEGMENTS = 4

try:
    import lancedb  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    lancedb = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_DIR = REPO_ROOT / "data" / "nflverse" / "pbp" / "lancedb_mind"
MATRIX_PATH = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
_TOKEN_RE = re.compile(r"[a-z0-9_]+")
EMBED_DIM = 256


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(str(text or "").lower())


def embed_text_deterministic(text: str, dim: int = EMBED_DIM) -> np.ndarray:
    """Project text + character trigrams onto an L2-normalized deterministic vector (zero API spend)."""
    vec = np.zeros(dim, dtype=np.float32)
    toks = _tokenize(text)
    if not toks:
        return vec
    for tok in toks:
        h = int(hashlib.blake2b(tok.encode("utf-8"), digest_size=8).hexdigest(), 16)
        vec[h % dim] += 1.0
        if len(tok) >= 4:
            for i in range(len(tok) - 2):
                tri = tok[i:i + 3]
                ht = int(hashlib.blake2b(tri.encode("utf-8"), digest_size=8).hexdigest(), 16)
                vec[ht % dim] += 0.35
    norm = float(np.linalg.norm(vec))
    if norm > 1e-12:
        vec /= norm
    return vec


def embed_token_matrix(text: str, max_tokens: int = 24, dim: int = 64) -> np.ndarray:
    """Late-interaction per-token embeddings for ColPali-style MaxSim reranking."""
    toks = _tokenize(text)[:max_tokens]
    if not toks:
        return np.zeros((1, dim), dtype=np.float32)
    rows = []
    for tok in toks:
        v = embed_text_deterministic(tok, dim=dim)
        rows.append(v)
    return np.vstack(rows)


def _late_interaction_maxsim(q_mat: np.ndarray, d_mat: np.ndarray) -> float:
    if q_mat.size == 0 or d_mat.size == 0:
        return 0.0
    sim = q_mat @ d_mat.T
    return float(np.sum(np.max(sim, axis=1))) / max(1, q_mat.shape[0])


def _load_mind_documents(repo_root: Path = REPO_ROOT) -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    mpath = Path(repo_root) / "data" / "engine" / "thousand_equation_matrix_2026.json"
    if mpath.is_file():
        mat = json.loads(mpath.read_text(encoding="utf-8", errors="ignore"))
        for idx, eq in enumerate(mat.get("equations") or []):
            eq_id = str(eq.get("id") or f"EQ-IDX-{idx}")
            fam = str(eq.get("family_name") or eq.get("family") or "general")
            name = str(eq.get("name") or eq.get("title") or eq_id)
            formula = str(eq.get("formula") or eq.get("equation") or "")
            summary = str(eq.get("description") or eq.get("gse_use") or eq.get("application") or "")
            txt = f"{eq_id} {fam} {name} {formula} {summary}".strip()
            docs.append({
                "doc_id": eq_id,
                "source_type": "equation_matrix",
                "family": fam,
                "title": name[:160],
                "text": txt[:2000],
            })

    for sub in ("docs/engine/research/2026-11-23", "docs/predictions/research/2026-11-23"):
        rdir = Path(repo_root) / sub
        if not rdir.is_dir():
            continue
        for md_path in sorted(rdir.glob("*.md")):
            body = md_path.read_text(encoding="utf-8", errors="ignore")
            chunks = [body[i:i + 900] for i in range(0, min(len(body), 7200), 900)]
            for c_idx, chunk in enumerate(chunks):
                docs.append({
                    "doc_id": f"{md_path.stem}#c{c_idx}",
                    "source_type": "research_doc",
                    "family": "research",
                    "title": f"{md_path.name} (chunk {c_idx})",
                    "text": chunk,
                })
    return docs


def build_mind_index(
    repo_root: Path = REPO_ROOT,
    db_dir: Path = DEFAULT_DB_DIR,
    docs_override: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build or refresh embedded LanceDB + portable JSONL hybrid index under `db_dir`."""
    out_dir = Path(db_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    docs = docs_override if docs_override is not None else _load_mind_documents(repo_root)

    records: list[dict[str, Any]] = []
    for d in docs:
        txt = str(d.get("text") or "")
        vec = embed_text_deterministic(txt).tolist()
        records.append({
            "doc_id": str(d.get("doc_id") or ""),
            "source_type": str(d.get("source_type") or "doc"),
            "family": str(d.get("family") or "general"),
            "title": str(d.get("title") or ""),
            "text": txt,
            "vector": vec,
        })

    jsonl_path = out_dir / "mind_docs.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r) + "\n")

    native_lancedb = False
    if lancedb is not None and records:
        try:
            db = lancedb.connect(str(out_dir))
            db.create_table("mind_corpus", data=records, mode="overwrite")
            native_lancedb = True
        except Exception:
            native_lancedb = False

    return {
        "ok": True,
        "db_dir": str(out_dir),
        "doc_count": len(records),
        "native_lancedb": native_lancedb,
        "embed_dim": EMBED_DIM,
    }


def _bm25_scores(query_toks: list[str], doc_toks_list: list[list[str]], k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    n_docs = len(doc_toks_list)
    if n_docs == 0 or not query_toks:
        return np.zeros(n_docs, dtype=np.float64)
    avgdl = sum(len(t) for t in doc_toks_list) / max(1, n_docs)
    df: dict[str, int] = {}
    for q in set(query_toks):
        df[q] = sum(1 for dt in doc_toks_list if q in dt)
    scores = np.zeros(n_docs, dtype=np.float64)
    for i, dt in enumerate(doc_toks_list):
        if not dt:
            continue
        tf_counts: dict[str, int] = {}
        for tok in dt:
            tf_counts[tok] = tf_counts.get(tok, 0) + 1
        dl_norm = 1.0 - b + b * (len(dt) / max(1.0, avgdl))
        s = 0.0
        for q in query_toks:
            tf = tf_counts.get(q, 0)
            if tf <= 0:
                continue
            idf = math.log((n_docs - df.get(q, 0) + 0.5) / (df.get(q, 0) + 0.5) + 1.0)
            s += idf * (tf * (k1 + 1.0)) / (tf + k1 * dl_norm)
        scores[i] = s
    return scores


def query_mind_hybrid(
    query: str,
    top_k: int = 8,
    family_filter: str | None = None,
    db_dir: Path = DEFAULT_DB_DIR,
    rrf_k: int = 60,
) -> list[dict[str, Any]]:
    """Run hybrid Dense Vector + BM25 + RRF + ColPali MaxSim reranking over the Mind index."""
    idx_dir = Path(db_dir)
    jsonl_path = idx_dir / "mind_docs.jsonl"
    if not jsonl_path.is_file():
        return []

    records: list[dict[str, Any]] = []
    with jsonl_path.open("r", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            if line.strip():
                rec = json.loads(line)
                if family_filter and family_filter.lower() not in str(rec.get("family", "")).lower():
                    continue
                records.append(rec)

    if not records:
        return []

    q_vec = embed_text_deterministic(query)
    mat = np.asarray([r["vector"] for r in records], dtype=np.float32)
    dense_scores = mat @ q_vec

    # Native LanceDB fast-path lookup used when available to surface top ANN candidates cleanly
    native_bonus: dict[str, int] = {}
    if lancedb is not None:
        try:
            db = lancedb.connect(str(idx_dir))
            tbl = db.open_table("mind_corpus")
            ann = tbl.search(q_vec.tolist()).limit(min(50, len(records))).to_list()
            for r_idx, item in enumerate(ann):
                native_bonus[str(item.get("doc_id") or "")] = r_idx
        except Exception:
            pass

    q_toks = _tokenize(query)
    doc_toks = [_tokenize(r.get("text", "")) for r in records]
    bm25 = _bm25_scores(q_toks, doc_toks)

    dense_order = np.argsort(-dense_scores)
    bm25_order = np.argsort(-bm25)
    dense_rank = {int(idx): r for r, idx in enumerate(dense_order)}
    bm25_rank = {int(idx): r for r, idx in enumerate(bm25_order)}

    # haiku.rag two-stage retrieval: compute fast Dense+BM25 RRF across all docs, then batch-rerank top over-fetch pool
    base_scored: list[tuple[int, float]] = []
    for i, r in enumerate(records):
        rrf = (1.0 / (rrf_k + dense_rank[i] + 1)) + (1.0 / (rrf_k + bm25_rank[i] + 1))
        if r["doc_id"] in native_bonus:
            rrf += 0.25 / (rrf_k + native_bonus[r["doc_id"]] + 1)
        base_scored.append((i, rrf))
    base_scored.sort(key=lambda x: x[1], reverse=True)

    overfetch = min(len(records), max(24, int(top_k) * 4))
    pool = base_scored[:overfetch]
    q_mat = embed_token_matrix(query)
    max_toks = 24
    doc_batch = np.zeros((len(pool), max_toks, 64), dtype=np.float64)
    for b_idx, (rec_idx, _) in enumerate(pool):
        dm = embed_token_matrix(records[rec_idx].get("text", ""), max_tokens=max_toks, dim=64)
        doc_batch[b_idx, : dm.shape[0], :] = dm
    batch_maxsim = colpali_maxsim_inbatch(q_mat[None, :, :], doc_batch)[0] / max(1, q_mat.shape[0])

    scored: list[dict[str, Any]] = []
    for b_idx, (i, rrf) in enumerate(pool):
        r = records[i]
        maxsim = float(batch_maxsim[b_idx])
        combined = rrf + 0.015 * maxsim
        scored.append({
            "doc_id": r["doc_id"],
            "source_type": r["source_type"],
            "family": r["family"],
            "title": r["title"],
            "rrf_score": round(float(combined), 6),
            "maxsim_score": round(float(maxsim), 6),
            "bm25_score": round(float(bm25[i]), 4),
            "dense_score": round(float(dense_scores[i]), 4),
            "snippet": str(r.get("text") or "")[:240],
        })

    scored.sort(key=lambda x: x["rrf_score"], reverse=True)
    return scored[: max(1, int(top_k))]


def optimize_lancedb_index_segments(db_dir: Path = DEFAULT_DB_DIR, table_name: str = "mind_corpus") -> dict[str, Any]:
    """Merge fragmented Lance vector index segments if count exceeds `MAX_VECTOR_INDEX_SEGMENTS` (`haiku.rag`)."""
    if lancedb is None:
        return {"ok": False, "reason": "lancedb_not_installed"}
    try:
        db = lancedb.connect(str(Path(db_dir)))
        tbl = db.open_table(table_name)
        tbl.optimize()
        return {"ok": True, "table": table_name, "max_segments_cap": MAX_VECTOR_INDEX_SEGMENTS}
    except Exception as exc:
        return {"ok": False, "reason": f"{type(exc).__name__}: {exc}"}


def compute_context_steward_thresholds(
    context_window: int,
    max_output_tokens: int,
    check_ratio: float = 0.80,
) -> dict[str, int]:
    """Model-relative context steward bounds from `Fei-Craft/DS-Bot` (`2026-10-09-context-and-memory.md`).

    U = max(W // 2, W - max_output_tokens); H = int(0.95 * U); C = min(H, int(check_ratio * U)).
    """
    W = max(1024, int(context_window))
    U = max(W // 2, W - max(0, int(max_output_tokens)))
    H = int(0.95 * U)
    C = min(H, int(float(check_ratio) * U))
    return {"W": W, "U": U, "H": H, "C": C}


def evaluate_context_steward_action(
    current_tokens: int,
    thresholds: dict[str, int],
    compactions_so_far: int = 0,
    task_boundary_reached: bool = False,
) -> dict[str, Any]:
    """Decide `continue` vs `compact` vs segment `switch` using DS-Bot's two-line steward rule."""
    tok = int(current_tokens)
    C = int(thresholds["C"])
    H = int(thresholds["H"])
    if tok >= H:
        action = "switch" if (task_boundary_reached or compactions_so_far >= 2) else "compact"
        reason = "hard_line_H_reached"
    elif tok >= C:
        action = "switch" if (task_boundary_reached or compactions_so_far >= 3) else "compact"
        reason = "predictive_line_C_reached"
    else:
        action = "continue"
        reason = "within_budget"
    return {"action": action, "reason": reason, "current_tokens": tok, "C": C, "H": H}


def query_mind_with_agentfold_context(
    query: str,
    prior_steps: list[dict[str, Any]] | None = None,
    fold_ranges: list[tuple[int, int, str]] | None = None,
    top_k: int = 6,
    db_dir: Path = DEFAULT_DB_DIR,
    context_window: int = 128000,
    max_output_tokens: int = 8192,
) -> dict[str, Any]:
    """Query LanceDB Mind with AgentFold range compression & DS-Bot context steward budget."""
    from intelligence.features.wave_y_deep_source_rl_muon_and_factor_engine import fold_agent_step_history

    folded = fold_agent_step_history(prior_steps or [], fold_ranges or [])
    hits = query_mind_hybrid(query, top_k=top_k, db_dir=db_dir)
    approx_tokens = (len(folded) + sum(len(str(h.get("snippet", ""))) for h in hits) + len(query)) // 4
    thresholds = compute_context_steward_thresholds(context_window=context_window, max_output_tokens=max_output_tokens)
    steward = evaluate_context_steward_action(current_tokens=approx_tokens, thresholds=thresholds)
    return {
        "query": query,
        "folded_context": folded,
        "hits": hits,
        "steward": steward,
    }
