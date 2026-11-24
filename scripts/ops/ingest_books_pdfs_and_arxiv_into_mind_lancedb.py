#!/usr/bin/env python3
"""Extract & ingest textbooks, ArXiv PDFs, and GSN/ArXiv research docs into LanceDB Hybrid Mind Store.

Scans non-personal quantitative books/PDFs, runs equation validation through
`intelligence/equations/honest_equation_executor.py` (ZERO fabricated bindings), writes a
pure 7-bit ASCII Direct-to-Mind trainer shard (`data/mind_staging/`), never modifies
`brain/mind.jsonl`, and rebuilds the embedded local LanceDB Hybrid Mind index.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import unicodedata
from typing import Any

import pymupdf as fitz

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.corpus.lancedb_hybrid_mind_rag import (
    DEFAULT_DB_DIR,
    _load_mind_documents,
    build_mind_index,
    query_mind_hybrid,
)
from intelligence.equations.honest_equation_executor import (
    STATUS_PARSED_EVALUATED,
    STATUS_PARSED_SYMBOLIC_ONLY,
    parse_and_execute_honestly,
)

FORBIDDEN_SINGLE_WRITER = (REPO_ROOT / "brain" / "mind.jsonl").resolve()
DOWNLOADS_DIR = Path.home() / "Downloads"
ONEDRIVE_GSE_DIR = Path.home() / "OneDrive" / "Documents" / "Galaxy Sports Edge"

OUT_SHARD = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_l_books_pdfs_10yr_corpus.jsonl"
OUT_MANIFEST = REPO_ROOT / "data" / "engine" / "wave_l_books_pdfs_extraction_manifest_2026_11_23.json"

EXCLUDE_PDF_RE = re.compile(
    r"dinner|resume|paystub|receipt|rejection|eeoc|lease|tax|bank|invoice|medical|insurance|passport|"
    r"license|birth|ssn|charcuterie|cp_575|occult|parapsychology|cia-rdp|retracted|_quarantine_stubs",
    re.I,
)
EQ_CAND_RE = re.compile(r"(?:=|<=|>=|≈|\\frac|\\sum|\\sigma|logit|sigmoid|Phi\(|P\(|E\[)")


def _ascii(txt: Any) -> str:
    s = unicodedata.normalize("NFKD", str(txt or "")).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"(?:[A-Za-z]:)?[/\\]+Users[/\\]+[^\s\"'`]+", "<redacted_path>", s, flags=re.I)
    return re.sub(r"\s+", " ", s).strip()


def _sample_page_indices(n_pages: int, max_pages: int = 40) -> list[int]:
    if n_pages <= max_pages:
        return list(range(n_pages))
    front = list(range(min(15, n_pages)))
    step = max(1, (n_pages - 15) // (max_pages - 15))
    body = list(range(15, n_pages, step))[: (max_pages - 15)]
    return sorted(set(front + body))


def extract_pdf_record(pdf_path: Path) -> dict[str, Any]:
    doc = fitz.open(pdf_path)
    n_pages = len(doc)
    meta_title = (doc.metadata or {}).get("title") or ""
    page_indices = _sample_page_indices(n_pages, max_pages=40)

    chunks: list[str] = []
    eq_candidates: list[str] = []
    title = _ascii(meta_title)
    try:
        for idx in page_indices:
            txt = doc[idx].get_text("text") or ""
            clean_page = _ascii(txt)
            if not clean_page:
                continue
            if not title:
                first_lines = [_ascii(ln) for ln in txt.splitlines() if len(_ascii(ln)) >= 8]
                if first_lines:
                    title = first_lines[0][:140]
            if len(clean_page) >= 80:
                chunks.append(clean_page[:900])
            for raw_line in txt.splitlines():
                line = _ascii(raw_line)
                if 8 <= len(line) <= 160 and EQ_CAND_RE.search(line) and "=" in line:
                    if len(eq_candidates) < 25:
                        eq_candidates.append(line)
    finally:
        doc.close()

    parsed_valid = 0
    parsed_eval = 0
    verified_eqs: list[dict[str, str]] = []
    for cand in eq_candidates[:12]:
        try:
            res = parse_and_execute_honestly(cand, bindings=None, allow_domain_probe=False)
            st = res.status
            if st in (STATUS_PARSED_EVALUATED, STATUS_PARSED_SYMBOLIC_ONLY):
                parsed_valid += 1
                if st == STATUS_PARSED_EVALUATED:
                    parsed_eval += 1
                verified_eqs.append({"expr": cand[:140], "status": st})
        except Exception:
            continue

    return {
        "filename": _ascii(pdf_path.name),
        "title": title[:160] or _ascii(pdf_path.stem),
        "pages_total": n_pages,
        "pages_sampled": len(page_indices),
        "chunks": chunks[:16],
        "equation_candidates": len(eq_candidates),
        "parsed_valid": parsed_valid,
        "parsed_evaluated": parsed_eval,
        "verified_equations": verified_eqs[:6],
    }


def run_ingestion() -> dict[str, Any]:
    if OUT_SHARD.resolve() == FORBIDDEN_SINGLE_WRITER:
        raise ValueError("Refusing to write to single-writer brain/mind.jsonl")

    pdf_files: list[Path] = []
    if DOWNLOADS_DIR.is_dir():
        for p in sorted(DOWNLOADS_DIR.glob("*.pdf")):
            if not EXCLUDE_PDF_RE.search(p.name):
                pdf_files.append(p)

    pdf_records: list[dict[str, Any]] = []
    errors = 0
    for p in pdf_files:
        try:
            rec = extract_pdf_record(p)
            if rec["chunks"] or rec["verified_equations"]:
                pdf_records.append(rec)
        except Exception:
            errors += 1

    # Gather research Markdown / ArXiv synthesis docs
    research_paths: list[tuple[str, Path]] = [
        ("arxiv_master_index", REPO_ROOT / "docs" / "arxiv-program" / "research" / "MASTER-PAPER-INDEX.md"),
        ("arxiv_596_synthesis", REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-10-17" / "ARXIV_596_DEEP_REASONING_SYNTHESIS.md"),
        ("arxiv_betting_canon", REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-10-17" / "ARXIV_BETTING_CANONICAL.json"),
        ("arxiv_nfl_310", REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-10-17" / "ARXIV_NFL_310_FULL_PARSED.json"),
        ("gsn_rd_master", ONEDRIVE_GSE_DIR / "research" / "gsn" / "GSN_R_AND_D_MASTER.md"),
        ("frontier_atlas", ONEDRIVE_GSE_DIR / "FRONTIER_UNTAPPED_ATLAS.md"),
        ("weather_spec", ONEDRIVE_GSE_DIR / "gse-weather-edge-INTEGRATION_SPEC.md"),
    ]

    mind_docs: list[dict[str, Any]] = _load_mind_documents(REPO_ROOT)
    OUT_SHARD.parent.mkdir(parents=True, exist_ok=True)
    shard_rows = 0
    total_valid_eqs = 0
    total_eval_eqs = 0

    with OUT_SHARD.open("w", encoding="ascii", errors="replace") as fh:
        for rec in pdf_records:
            total_valid_eqs += rec["parsed_valid"]
            total_eval_eqs += rec["parsed_evaluated"]
            shard_row = {
                "record_type": "wave_l_book_pdf_summary",
                "filename": rec["filename"],
                "title": rec["title"],
                "pages_total": rec["pages_total"],
                "parsed_valid_equations": rec["parsed_valid"],
                "verified_equations": rec["verified_equations"],
            }
            fh.write(json.dumps(shard_row, ensure_ascii=True) + "\n")
            shard_rows += 1
            for ci, ch in enumerate(rec["chunks"]):
                mind_docs.append({
                    "doc_id": f"PDF:{rec['filename']}#c{ci}",
                    "source_type": "book_or_arxiv_pdf",
                    "family": "literature_books_pdfs",
                    "title": rec["title"],
                    "text": f"{rec['title']} ({rec['filename']}): {ch}",
                })

        for tag, rpath in research_paths:
            if not rpath.is_file():
                continue
            raw = _ascii(rpath.read_text(encoding="utf-8", errors="ignore"))
            if not raw:
                continue
            step = 1000
            max_chars = min(len(raw), 40000)
            for idx, pos in enumerate(range(0, max_chars, step)):
                chunk = raw[pos : pos + step]
                mind_docs.append({
                    "doc_id": f"CORPUS:{tag}#c{idx}",
                    "source_type": "arxiv_or_gsn_synthesis",
                    "family": "literature_research_synthesis",
                    "title": f"{tag} ({rpath.name}) part {idx}",
                    "text": chunk,
                })
            fh.write(json.dumps({
                "record_type": "wave_l_corpus_synthesis",
                "tag": tag,
                "filename": rpath.name,
                "chars_indexed": max_chars,
            }, ensure_ascii=True) + "\n")
            shard_rows += 1

    rag_build = build_mind_index(repo_root=REPO_ROOT, db_dir=DEFAULT_DB_DIR, docs_override=mind_docs)

    smoke_queries = {
        "outdoor_weather_drag": [
            {"doc_id": h["doc_id"], "title": h["title"][:90], "rrf": h["rrf_score"]}
            for h in query_mind_hybrid("aerodynamic drag crosswind temperature suppression passing yards outdoor", top_k=4)
        ],
        "ol_continuity_trench": [
            {"doc_id": h["doc_id"], "title": h["title"][:90], "rrf": h["rrf_score"]}
            for h in query_mind_hybrid("offensive line continuity pass rush pressure disruption sack rate", top_k=4)
        ],
        "turnover_luck_regression": [
            {"doc_id": h["doc_id"], "title": h["title"][:90], "rrf": h["rrf_score"]}
            for h in query_mind_hybrid("fumble recovery luck turnover margin regression empirical bayes", top_k=4)
        ],
        "prop_hierarchical_shrinkage": [
            {"doc_id": h["doc_id"], "title": h["title"][:90], "rrf": h["rrf_score"]}
            for h in query_mind_hybrid("law of total variance hierarchical gamma poisson negative binomial props", top_k=4)
        ],
    }

    manifest = {
        "schema": "gse.wave_l_books_pdfs_extraction.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pdfs_scanned_nonpersonal": len(pdf_files),
        "pdfs_extracted": len(pdf_records),
        "pdf_errors": errors,
        "total_parsed_valid_equations": total_valid_eqs,
        "total_parsed_evaluated_equations": total_eval_eqs,
        "mind_shard_rel_path": "data/mind_staging/mind_2026_11_23_wave_l_books_pdfs_10yr_corpus.jsonl",
        "mind_shard_rows": shard_rows,
        "lancedb_total_docs": rag_build["doc_count"],
        "native_lancedb": rag_build["native_lancedb"],
        "smoke_queries": smoke_queries,
        "sample_books_and_papers": [
            {
                "filename": r["filename"],
                "title": r["title"],
                "pages_total": r["pages_total"],
                "parsed_valid": r["parsed_valid"],
            }
            for r in sorted(pdf_records, key=lambda x: -x["pages_total"])[:30]
        ],
    }
    OUT_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")
    return manifest


def main() -> int:
    m = run_ingestion()
    print(json.dumps({
        "ok": True,
        "pdfs_extracted": m["pdfs_extracted"],
        "total_parsed_valid_equations": m["total_parsed_valid_equations"],
        "lancedb_total_docs": m["lancedb_total_docs"],
        "native_lancedb": m["native_lancedb"],
        "manifest_rel": "data/engine/wave_l_books_pdfs_extraction_manifest_2026_11_23.json",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
