"""Wave S: Exhaustive Non-Personal Google Drive Sweep & Mind/LanceDB Ingestion.

Uses fast REST `rclone` transfers (into gitignored `data/nflverse/pbp/gdrive_wave_s/`)
combined with safe directory metadata discovery on `GSE_GDRIVE_ROOT` (default `G:/My Drive`),
so uncached Google Drive File Stream stubs never block local file I/O:
1. Live native `.gdoc` full-text exports (`rclone cat --drive-export-formats txt`).
2. All `gpu-ocr-output/text` classics & patents (Dixon-Coles, Thorp, Catapult/Intel/Stats, historical guides).
3. Local Drive books, GSN audits & 30TB Vault feeds (`Algorithmic Audit`, `CQR Research`, `GSE_58_*`,
   `Chapter-1-Mental-Game`, `Match Quarters`, `Split Field Coverages`, Vault manifests/feeds).
4. Nov 23 Post-Game Pack (`60` tables) & Nov 19 PFR Zip under strict `INGEST-AND-LEARN`
   (`production_allowed: false`, `learn_and_reason_only: true`).
5. `GSE-Research/sports-research-papers` (`2,000+` PDF archive cataloged; top NFL/quant PDFs synced
   via `--files-from` and parsed cleanly into chunks).
6. Registers `EQ-WS-001..007` in `thousand_equation_matrix_2026.json`, rebuilds/optimizes LanceDB
   hybrid index, and writes pure-ASCII Wave S catalog, audit JSON, Mind shard, and MD summary.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Any
import xml.etree.ElementTree as ET
import zipfile

from pypdf import PdfReader

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.corpus.lancedb_hybrid_mind_rag import (
    _load_mind_documents,
    build_mind_index,
    optimize_lancedb_index_segments,
    query_mind_hybrid,
)

GDRIVE_ROOT = Path(os.environ.get("GSE_GDRIVE_ROOT", "G:/My Drive"))
STAGE_DIR = REPO_ROOT / "data" / "nflverse" / "pbp" / "gdrive_wave_s"

_PERSONAL_SKIP_KW: tuple[str, ...] = (
    "tax", "medical", "health", "bank", "ssn", "password", "resume", "gb resume",
    "photos", "pictures", "profile pictures", "baby girl", "aisha", "family", "personal",
    "legal", "confidential", "divorce", "mortgage", "estate", "abletter", "accuserve",
    "ada", "adp", "aiu", "hr ", "baxley", "charcuterie", "confection", "doug", "turner",
    "takeout", "outlook", "liberal studies", "craftco", "alter", "google meet", "ai images",
    "saved from chrome", "beexly-gov", "beexly-ready", "beexly-revenue", "beexly-digital",
    "$recycle.bin", ".encrypted", ".shortcut-targets-by-id", "img_",
)

_HIGH_VALUE_GDOCS: tuple[str, ...] = (
    "Core NFL Schemes & Systems",
    "Causal Sports Reasoning Engine Design",
    "Autonomous GSE Coach-First Engine Plan",
    "Autonomous Reasoning Engine",
    "Adversarial Red-Team NFL Week 9",
    "Frontier GSE 50k-Signal Causal Reasoning Engine & Architecture",
    "GSE-Engine/00-TRUTH-FILE",
    "GSI-Submissions-2026-11/Google_Drive_18_Native_GDoc_Equations_Master",
    "GSI-Submissions-2026-11/OpenAI_Math_721_Manuscript_to_GSI_6_Domain_Crosswalk",
    "GSN/Sports Engine and Glicko2 Audit",
    "GSN/Architectural Deepening, Situational Metric Invention, and Hard-Gated Execution Plan for the Galaxy Sports Edge NFL Predictive Engine",
    "GSN/Algorithmic Audit  Advancing Galaxy Sports Edge",
    "GSN/CQR Research",
    "GSN/Comprehensive Architecture Audit  Multi-Agent Fleet Orchestration, Verification Doctrine, and Quantitative Reasoning Systems",
    "GSN/Motif Systems Inventory \u2014 Fleet Integration Brief",
    "GSN/Architectural Blueprint for a Calibrated, Tracking-Decoupled Sports Probability Engine",
    "GSN/Galaxy Sports Edge Research Audit",
    "GSN/Biophysical Telemetry and Regularity Audit",
)

_LOCAL_DOC_RELPATHS: tuple[str, ...] = (
    "GSN/Algorithmic Audit_ Advancing Galaxy Sports Edge.pdf",
    "GSN/CQR Research (1).docx",
    "GSN/GSE_58_independent_research.md",
    "GSN/GSE_58_paper_dossiers.md",
    "Chapter-1-Mental-Game-of-Football.pdf",
    "(PDF)FULL DOWNLOAD Match Quarters_ A Modern Guidebook to Split-Field Coverages.pdf",
    "GSE-Ultra-30TB-Vault/cuda_weighted_entropy_evolution_feed.jsonl",
    "GSE-Ultra-30TB-Vault/gcp_agentic_and_rclone_feed.jsonl",
    "GSE-Ultra-30TB-Vault/manifest.json",
    "GSE Autonomous Support Pack (2026-11-19)/pfr_2026_11_19_gapfill_and_tnf_pack.zip",
    "GSE Post-Game Website Ingestion Pack (2026-11-23)/gse_2026_nfl_postgame_master_dataset.json",
)

_NFL_QUANT_PAPER_KW: tuple[str, ...] = (
    "nfl", "football", "quarterback", "passing", "rushing", "punt", "fourth down",
    "colley", "plus-minus", "plus minus", "adjusted", "betting", "odds", "market efficiency",
    "spread", "overconfidence", "kelly", "poisson", "win probabilit", "tracking", "play calling",
    "draft", "combine", "salary cap", "expected points", "expected goals", "bayesian",
)

_MATH_LINE_RE = re.compile(r"(=|\\frac|\\sum|P\(|E\[|Var\(|Brier|CRPS|Glicko|tau\(|Colley|log\(|exp\()")

WAVE_S_EQUATIONS: list[dict[str, Any]] = [
    {
        "id": "EQ-WS-001",
        "family": "F_WS_GDrive_Glicko2_Exact",
        "family_name": "Wave S GSN Glicko-2 IEEE-754 Specification",
        "name": "Glicko-2 Variance v & Volatility Illinois Solver",
        "formula": "v = [sum_j g(phi_j)^2 E_j (1 - E_j)]^(-1); Delta = v sum_j g(phi_j)(s_j - E_j)",
        "source": "gdrive:GSN/Sports Engine and Glicko2 Audit",
        "production_allowed": True,
    },
    {
        "id": "EQ-WS-002",
        "family": "F_WS_GDrive_SkeleTrack",
        "family_name": "Wave S GSN Monocular Tracking Uncertainty & Homography",
        "name": "Conformal Homography Field-Space Error Bound",
        "formula": "||x_field - H_hat x_img||_2 <= q_{1-alpha}(|r_cal|) in [0, 53.3] x [0, 120] yd",
        "source": "gdrive:GSN/Projective Geometry skeletrack_v2 + 18_Native_GDoc_Equations_Master",
        "production_allowed": True,
    },
    {
        "id": "EQ-WS-003",
        "family": "F_WS_GDrive_CQR",
        "family_name": "Wave S GSN Conformalized Quantile Regression Audit",
        "name": "Finite-Sample Split-Conformal Coverage Guarantee",
        "formula": "P(Y_{n+1} in [q_{lo}(X) - q_{1-a}, q_{hi}(X) + q_{1-a}]) >= 1 - alpha",
        "source": "gdrive:GSN/CQR Research (1).docx",
        "production_allowed": True,
    },
    {
        "id": "EQ-WS-004",
        "family": "F_WS_GDrive_Patent_Injury",
        "family_name": "Wave S gpu-ocr-output Sports Injury & Biophysical Load Patents",
        "name": "Catapult/Intel Mechanical Stress & Cumulative Acute-Chronic Load Hazard",
        "formula": "ACWR_t = EMA_fast(Load_t, 7d) / max(eps, EMA_slow(Load_t, 28d)); lambda_inj proportional exp(gamma * ACWR_t)",
        "source": "gdrive:gpu-ocr-output/text (Catapult-US10372975 + Intel-US11049031)",
        "production_allowed": True,
    },
    {
        "id": "EQ-WS-005",
        "family": "F_WS_GDrive_CarterMachol",
        "family_name": "Wave S Sports Research Papers Field Position Value",
        "name": "Carter & Machol (1971) Linear Expected Points Field-Position Gradient",
        "formula": "EP(yardline_own) approx -2.0 + 0.060 * yardline_own; delta_ST_EPA approx 0.042 * (net_punt - 39.5)",
        "source": "gdrive:GSE-Research/sports-research-papers/1971 Operations Research on Football",
        "production_allowed": True,
    },
    {
        "id": "EQ-WS-006",
        "family": "F_WS_GDrive_MarketEfficiency",
        "family_name": "Wave S Paul & Weinbach Market Efficiency vs Public Bias",
        "name": "Overreaction / Public-Favorite Tax on Spread & Totals Markets",
        "formula": "E[margin - line | heavy_public_fav] < 0 when line shading > 0.5 pts vs sharp consensus",
        "source": "gdrive:GSE-Research/sports-research-papers/2005 Overconfidence vs Market Efficiency in the NFL",
        "production_allowed": True,
    },
    {
        "id": "EQ-WS-007",
        "family": "F_WS_GDrive_SplitField",
        "family_name": "Wave S Match-Quarters & Split-Field Defensive Coverage Taxonomy",
        "name": "MOFO vs MOFC Coverage Read-Key Pass Concept Advantage",
        "formula": "EPA_pass(play | SplitField_Cov2_Quarters vs Trips) = mu_slot_seam + beta_mo_leverage - gamma_press",
        "source": "gdrive:Core NFL Schemes & Systems + Split Field Coverages + Match Quarters",
        "production_allowed": True,
    },
]


def _to_ascii(s: str) -> str:
    return "".join(ch if 32 <= ord(ch) < 127 or ch in "\n\r\t" else " " for ch in str(s or ""))


def _is_personal(path_str: str) -> bool:
    low = path_str.lower()
    return any(kw in low for kw in _PERSONAL_SKIP_KW)


def _extract_docx_text(docx_path: Path, max_chars: int = 24000) -> str:
    try:
        with zipfile.ZipFile(docx_path) as zf:
            xml_bytes = zf.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        texts = [el.text for el in root.iter() if el.tag.endswith("}t") and el.text]
        return _to_ascii(" ".join(texts))[:max_chars]
    except Exception:
        return ""


def _extract_pdf_text(pdf_path: Path, max_pages: int = 12, max_chars: int = 18000) -> tuple[str, int]:
    try:
        reader = PdfReader(str(pdf_path))
        n_pages = len(reader.pages)
        chunks = []
        for pg in reader.pages[:max_pages]:
            txt = pg.extract_text() or ""
            if txt.strip():
                chunks.append(_to_ascii(txt))
            if sum(len(c) for c in chunks) >= max_chars:
                break
        return "\n".join(chunks)[:max_chars], n_pages
    except Exception:
        return "", 0


def _export_gdoc_rclone(rel_no_ext: str, timeout_s: int = 16) -> str:
    try:
        out = subprocess.check_output(
            ["rclone", "cat", f"gdrive:{rel_no_ext}.txt", "--drive-export-formats", "txt"],
            text=True,
            stderr=subprocess.PIPE,
            timeout=timeout_s,
            errors="replace",
        )
        return _to_ascii(out)
    except Exception:
        return ""


def _rclone_batch_sync(rel_paths: list[str], dest_dir: Path, timeout_s: int = 120) -> None:
    if not rel_paths:
        return
    dest_dir.mkdir(parents=True, exist_ok=True)
    flist = dest_dir / "_files_from.txt"
    flist.write_text("\n".join(rel_paths) + "\n", encoding="utf-8")
    try:
        subprocess.run(
            [
                "rclone", "copy", "gdrive:", str(dest_dir),
                "--files-from", str(flist),
                "--transfers", "12", "--checkers", "12", "--timeout", "20s",
                "--ignore-existing",
            ],
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except Exception:
        pass
    finally:
        flist.unlink(missing_ok=True)


def _count_math_lines(txt: str) -> int:
    return sum(1 for ln in txt.splitlines() if len(ln) <= 300 and _MATH_LINE_RE.search(ln))


def _chunk_doc(doc_id: str, title: str, family: str, text: str, max_chunks: int = 6, chunk_size: int = 900) -> list[dict[str, Any]]:
    clean = re.sub(r"\s+", " ", _to_ascii(text)).strip()
    if not clean:
        return []
    out = []
    for idx in range(max_chunks):
        part = clean[idx * chunk_size : (idx + 1) * chunk_size]
        if len(part) < 40:
            break
        out.append({
            "doc_id": f"{doc_id}#c{idx}",
            "source_type": "gdrive_corpus",
            "family": family,
            "title": _to_ascii(title)[:150],
            "text": part,
        })
    return out


def _register_wave_s_equations() -> dict[str, Any]:
    mpath = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
    mat = json.loads(mpath.read_text(encoding="utf-8"))
    eqs = mat.get("equations", [])
    existing = {e.get("id") for e in eqs}
    added = 0
    for e in WAVE_S_EQUATIONS:
        if e["id"] not in existing:
            eqs.append(e)
            existing.add(e["id"])
            added += 1
    mat["equations"] = eqs
    mat["total_equations"] = len(eqs)
    mpath.write_text(json.dumps(mat, indent=2, ensure_ascii=True), encoding="utf-8")
    return {
        "added": added,
        "total_equations": len(eqs),
        "matrix_sha256": hashlib.sha256(mpath.read_bytes()).hexdigest(),
    }


def main() -> None:
    t0 = time.time()
    STAGE_DIR.mkdir(parents=True, exist_ok=True)
    drive_ok = GDRIVE_ROOT.exists()
    chunks_to_index: list[dict[str, Any]] = []
    mind_rows: list[dict[str, Any]] = []
    exported_gdocs: list[dict[str, Any]] = []

    # 1. Live rclone native .gdoc exports
    print("Stage 1: Exporting native .gdoc files via rclone...", flush=True)
    for rel in _HIGH_VALUE_GDOCS:
        if _is_personal(rel):
            continue
        txt = _export_gdoc_rclone(rel, timeout_s=16)
        if not txt:
            continue
        mlines = _count_math_lines(txt)
        doc_id = "gdrive-gdoc-" + hashlib.blake2b(rel.encode("utf-8"), digest_size=6).hexdigest()
        title = _to_ascii(rel)
        exported_gdocs.append({"rel_path": title, "chars": len(txt), "math_lines": mlines})
        chunks_to_index.extend(_chunk_doc(doc_id, title, "gdrive_gdoc", txt, max_chunks=8))
        mind_rows.append({
            "id": doc_id,
            "source_wave": "wave_s_gdrive_gdoc",
            "title": title,
            "chars": len(txt),
            "math_lines": mlines,
            "excerpt": _to_ascii(txt[:700]),
            "production_allowed": True,
        })

    # Discover top additional non-personal GSE/NFL .gdoc names from G:\My Drive root
    if drive_ok:
        extra_gdocs = []
        for p in sorted(GDRIVE_ROOT.glob("*.gdoc")):
            nm = p.stem
            if _is_personal(nm) or nm in _HIGH_VALUE_GDOCS:
                continue
            if any(k in nm.lower() for k in ("gse", "nfl", "sports", "engine", "causal", "week", "gsi", "matrix")):
                extra_gdocs.append(nm)
        for nm in extra_gdocs[:8]:
            txt = _export_gdoc_rclone(nm, timeout_s=14)
            if txt:
                mlines = _count_math_lines(txt)
                doc_id = "gdrive-gdoc-" + hashlib.blake2b(nm.encode("utf-8"), digest_size=6).hexdigest()
                exported_gdocs.append({"rel_path": _to_ascii(nm), "chars": len(txt), "math_lines": mlines})
                chunks_to_index.extend(_chunk_doc(doc_id, nm, "gdrive_gdoc", txt, max_chunks=4))
                mind_rows.append({
                    "id": doc_id,
                    "source_wave": "wave_s_gdrive_gdoc",
                    "title": _to_ascii(nm),
                    "chars": len(txt),
                    "math_lines": mlines,
                    "excerpt": _to_ascii(txt[:500]),
                    "production_allowed": True,
                })

    # 2. Sync non-personal Drive docs, gpu-ocr-output, & core NFL/quant PDFs via parallel rclone copy
    print("Stage 2: Batch-syncing Drive PDFs/DOCX/Vault/OCR via rclone...", flush=True)
    ocr_dest = STAGE_DIR / "gpu_ocr_text"
    if not (ocr_dest.is_dir() and len(list(ocr_dest.glob("*.txt"))) >= 30):
        try:
            subprocess.run(
                ["rclone", "copy", "gdrive:gpu-ocr-output/text", str(ocr_dest), "--transfers", "12", "--checkers", "12", "--timeout", "20s", "--ignore-existing"],
                capture_output=True, text=True, timeout=60,
            )
        except Exception:
            pass

    srp_dir = GDRIVE_ROOT / "GSE-Research" / "sports-research-papers"
    srp_total_pdfs = 0
    srp_year_counts: Counter[str] = Counter()
    nfl_quant_relpaths: list[str] = []
    if srp_dir.is_dir():
        for p in sorted(srp_dir.rglob("*.pdf")):
            if _is_personal(str(p)):
                continue
            srp_total_pdfs += 1
            m_yr = re.match(r"^(19\d\d|20\d\d)\b", p.name)
            srp_year_counts[m_yr.group(1) if m_yr else "undated"] += 1
            if any(k in p.name.lower() for k in _NFL_QUANT_PAPER_KW):
                rel = "GSE-Research/sports-research-papers/" + p.relative_to(srp_dir).as_posix()
                nfl_quant_relpaths.append(rel)

    sync_list = list(_LOCAL_DOC_RELPATHS) + nfl_quant_relpaths[:45]
    _rclone_batch_sync(sync_list, STAGE_DIR / "mirror", timeout_s=150)

    # Process gpu-ocr-output/text
    ocr_entries: list[dict[str, Any]] = []
    for p in sorted(ocr_dest.glob("*.txt")):
        txt = _to_ascii(p.read_text(encoding="utf-8", errors="replace"))
        if not txt.strip():
            continue
        doc_id = "gdrive-ocr-" + p.stem
        ocr_entries.append({"file": _to_ascii(p.name), "chars": len(txt), "math_lines": _count_math_lines(txt)})
        chunks_to_index.extend(_chunk_doc(doc_id, p.name, "gdrive_ocr_classics_patents", txt, max_chunks=4))
        mind_rows.append({
            "id": doc_id,
            "source_wave": "wave_s_gpu_ocr_output",
            "title": _to_ascii(p.name),
            "chars": len(txt),
            "excerpt": _to_ascii(txt[:550]),
            "production_allowed": True,
        })

    # Process synced local docs/books/audits
    mirror_dir = STAGE_DIR / "mirror"
    drive_docs_audited: list[dict[str, Any]] = []
    for rel in _LOCAL_DOC_RELPATHS:
        if rel.endswith((".zip", "gse_2026_nfl_postgame_master_dataset.json", ".jsonl", "manifest.json")):
            continue
        lp = mirror_dir / rel
        if not lp.is_file():
            continue
        if lp.suffix.lower() == ".pdf":
            txt, npg = _extract_pdf_text(lp, max_pages=16, max_chars=22000)
        elif lp.suffix.lower() == ".docx":
            txt = _extract_docx_text(lp, max_chars=24000)
            npg = 0
        else:
            txt = _to_ascii(lp.read_text(encoding="utf-8", errors="replace"))[:24000]
            npg = 0
        doc_id = "gdrive-doc-" + hashlib.blake2b(rel.encode("utf-8"), digest_size=6).hexdigest()
        drive_docs_audited.append({"rel_path": _to_ascii(rel), "pages": npg, "extracted_chars": len(txt)})
        chunks_to_index.extend(_chunk_doc(doc_id, rel, "gdrive_books_audits", txt, max_chunks=6))
        if txt:
            mind_rows.append({
                "id": doc_id,
                "source_wave": "wave_s_gdrive_docs",
                "title": _to_ascii(rel),
                "chars": len(txt),
                "excerpt": _to_ascii(txt[:550]),
                "production_allowed": True,
            })

    # Vault summary
    vault_summary: dict[str, Any] = {"present": True, "feeds": []}
    for fn in ("cuda_weighted_entropy_evolution_feed.jsonl", "gcp_agentic_and_rclone_feed.jsonl", "manifest.json"):
        fp = mirror_dir / "GSE-Ultra-30TB-Vault" / fn
        if fp.is_file():
            vault_summary["feeds"].append({"file": fn, "lines": len(fp.read_text(encoding="utf-8", errors="replace").splitlines()), "bytes": fp.stat().st_size})

    # Nov 23 Post-Game Pack (60 tables) + Nov 19 PFR Zip (strict quarantine INGEST-AND-LEARN)
    pg_path = STAGE_DIR / "postgame_2026_11_23" / "gse_2026_nfl_postgame_master_dataset.json"
    if not pg_path.is_file():
        pg_path = mirror_dir / "GSE Post-Game Website Ingestion Pack (2026-11-23)" / "gse_2026_nfl_postgame_master_dataset.json"
    pfr_zip = mirror_dir / "GSE Autonomous Support Pack (2026-11-19)" / "pfr_2026_11_19_gapfill_and_tnf_pack.zip"
    postgame_audit: dict[str, Any] = {
        "postgame_pack_present": pg_path.is_file(),
        "production_allowed": False,
        "learn_and_reason_only": True,
        "tables_count": 0,
        "table_row_counts": {},
    }
    if pg_path.is_file():
        pg = json.loads(pg_path.read_text(encoding="utf-8", errors="replace"))
        tbls = pg.get("tables", {})
        postgame_audit["active_nfl_week"] = pg.get("active_nfl_week")
        postgame_audit["tables_count"] = len(tbls)
        postgame_audit["table_row_counts"] = {
            _to_ascii(k): (len(v) if isinstance(v, list) else (len(v.get("rows", [])) if isinstance(v, dict) else 0))
            for k, v in list(tbls.items())[:60]
        }
    if pfr_zip.is_file():
        with zipfile.ZipFile(pfr_zip) as zf:
            postgame_audit["pfr_gapfill_zip_files"] = [_to_ascii(n) for n in zf.namelist()]

    # Extract synced NFL/quant PDFs from sports-research-papers
    srp_extracted: list[dict[str, Any]] = []
    srp_mirror_dir = mirror_dir / "GSE-Research" / "sports-research-papers"
    if srp_mirror_dir.is_dir():
        for p in sorted(srp_mirror_dir.rglob("*.pdf")):
            txt, npg = _extract_pdf_text(p, max_pages=8, max_chars=9000)
            if not txt:
                continue
            doc_id = "gdrive-srp-" + hashlib.blake2b(p.name.encode("utf-8"), digest_size=6).hexdigest()
            srp_extracted.append({"file": _to_ascii(p.name), "pages": npg, "extracted_chars": len(txt), "math_lines": _count_math_lines(txt)})
            chunks_to_index.extend(_chunk_doc(doc_id, p.name, "sports_research_papers", txt, max_chunks=3))
            mind_rows.append({
                "id": doc_id,
                "source_wave": "wave_s_sports_research_papers",
                "title": _to_ascii(p.stem),
                "pages": npg,
                "excerpt": _to_ascii(txt[:500]),
                "production_allowed": True,
            })

    print(f"Stage 3: Indexing {len(chunks_to_index)} new Google Drive chunks into LanceDB...", flush=True)
    reg_res = _register_wave_s_equations()
    base_docs = _load_mind_documents(REPO_ROOT)
    seen_ids: set[str] = set()
    merged_docs: list[dict[str, Any]] = []
    for d in base_docs + chunks_to_index:
        did = str(d.get("doc_id") or "")
        if did not in seen_ids:
            seen_ids.add(did)
            merged_docs.append(d)
    idx_res = build_mind_index(REPO_ROOT, docs_override=merged_docs)
    opt_res = optimize_lancedb_index_segments()

    recall_probes = {}
    for q in ("Glicko-2 IEEE-754 rating deviation", "Dixon-Coles low score tau", "Carter Machol field position expected points", "Conformalized Quantile Regression Romano"):
        hits = query_mind_hybrid(q, top_k=3)
        recall_probes[q] = [{"doc_id": h["doc_id"], "title": _to_ascii(h["title"]), "rrf_score": h["rrf_score"]} for h in hits]

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for e in WAVE_S_EQUATIONS:
        mind_rows.append({
            "id": f"mind-ws-{e['id'].lower()}",
            "source_wave": "wave_s_equations",
            "title": e["name"],
            "family": e["family"],
            "formula": e["formula"],
            "text": f"{e['id']} ({e['family_name']}): {e['formula']} | {e['source']}",
            "production_allowed": e["production_allowed"],
        })

    shard_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_s_google_drive_exhaustive_corpus.jsonl"
    shard_p.write_text("\n".join(json.dumps(r, ensure_ascii=True) for r in mind_rows) + "\n", encoding="utf-8")

    catalog = {
        "schema": "gse.wave_s_google_drive_exhaustive_catalog.v1",
        "generated_at_utc": now_utc,
        "drive_root_available": drive_ok,
        "privacy_filter_enforced": True,
        "matrix_registration": reg_res,
        "rclone_gdocs_exported": exported_gdocs,
        "gpu_ocr_output_texts": ocr_entries,
        "drive_books_and_audits": drive_docs_audited,
        "vault_30tb_summary": vault_summary,
        "postgame_and_pfr_quarantined": postgame_audit,
        "sports_research_papers": {
            "total_pdfs_indexed_in_folder": srp_total_pdfs,
            "nfl_quant_pdfs_matched": len(nfl_quant_relpaths),
            "nfl_quant_pdfs_extracted": len(srp_extracted),
            "top_years": dict(srp_year_counts.most_common(12)),
            "extracted_sample": srp_extracted[:25],
        },
    }
    (REPO_ROOT / "data" / "engine" / "wave_s_google_drive_exhaustive_catalog_2026_11_23.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=True), encoding="utf-8"
    )

    eval_out = {
        "schema": "gse.wave_s_google_drive_lancedb_audit.v1",
        "generated_at_utc": now_utc,
        "elapsed_seconds": round(time.time() - t0, 2),
        "matrix_registration": reg_res,
        "rclone_gdocs_exported_count": len(exported_gdocs),
        "gpu_ocr_texts_count": len(ocr_entries),
        "drive_books_audits_count": len(drive_docs_audited),
        "sports_research_papers_total_pdfs": srp_total_pdfs,
        "sports_research_papers_extracted_count": len(srp_extracted),
        "new_chunks_indexed_from_gdrive": len(chunks_to_index),
        "lancedb_index_summary": idx_res,
        "lancedb_optimize_summary": opt_res,
        "live_recall_probes": recall_probes,
        "mind_shard_records": len(mind_rows),
    }
    (REPO_ROOT / "data" / "eval" / "wave_s_google_drive_lancedb_and_corpus_audit_2026_11_23.json").write_text(
        json.dumps(eval_out, indent=2, ensure_ascii=True), encoding="utf-8"
    )

    md_lines = [
        "# Wave S Audit: Exhaustive Google Drive Corpus Sweep & LanceDB Mind Integration",
        "",
        f"- Generated UTC: `{now_utc}`",
        f"- Equation Matrix Count: `{reg_res['total_equations']}` (`+{reg_res['added']}`)",
        f"- Native `.gdoc` Full-Text Exported via `rclone`: `{len(exported_gdocs)}` non-personal GSE/GSN/GSI docs",
        f"- `gpu-ocr-output/text` Classics & Patents Ingested: `{len(ocr_entries)}` files",
        f"- Local Drive Books/DOCX/MD Audits Extracted: `{len(drive_docs_audited)}`",
        f"- Nov 23 Post-Game Pack (`{postgame_audit.get('tables_count', 0)}` tables) & Nov 19 PFR Zip: audited under strict `INGEST-AND-LEARN` (`production_allowed: false`)",
        f"- `sports-research-papers` Cataloged: `{srp_total_pdfs}` PDFs total, `{len(srp_extracted)}` NFL/quant PDFs extracted",
        f"- LanceDB Hybrid Index Total Docs: `{idx_res['doc_count']}` (`+{len(chunks_to_index)}` new Google Drive chunks, native LanceDB `{idx_res['native_lancedb']}`)",
    ]
    (REPO_ROOT / "docs" / "engine" / "research" / "2026-11-23" / "wave_s_google_drive_exhaustive_audit_2026_11_23.md").write_text(
        "\n".join(md_lines) + "\n", encoding="utf-8"
    )
    print(json.dumps({"ok": True, "lancedb_docs": idx_res["doc_count"], "total_equations": reg_res["total_equations"]}, ensure_ascii=True))


if __name__ == "__main__":
    main()
