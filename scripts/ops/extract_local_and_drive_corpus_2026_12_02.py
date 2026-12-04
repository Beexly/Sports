"""Wave 2 Deep Corpus Extractor (Local Downloads + Drive Mega-Sweep + Takeout Dec 2).

Streams Drive PDFs one-by-one into a bounded temp folder and deletes each raw PDF
immediately after extraction so C: stays >= 5.0 GB free. Reads Takeout ZIP in-memory.
Outputs strict Section 4.4 structured JSONL feeds under brain/feeds/2026-12-02/
without touching brain/mind.jsonl (LAW 6) and enforces zero-bookmaker / clinical firewalls.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

import fitz  # PyMuPDF
import openpyxl

WT = Path(r"C:\Users\Garrett\Sports-worktrees\antigravity-full-rollout-2026-12-01")
DOWNLOADS = Path(r"C:\Users\Garrett\Downloads")
FOUNDRY_DB = Path(r"C:\Users\Garrett\Sports\foundry\foundry.db")
FEEDS_DIR = WT / "brain" / "feeds" / "2026-12-02"
RESEARCH_DIR = WT / "docs" / "engine" / "research" / "2026-12-02"
OPS_DIR = WT / "docs" / "ops"
STREAM_TMP = Path(os.environ.get("TEMP", r"C:\Temp")) / "gse_drive_stream"

CLINICAL_BAN_RE = re.compile(
    r"\b(?:tbi|concussion|traumatic\s+brain|sepsis|fda\s+21\s+cfr|866\.5830|gcs\s+score|intracranial|subdural|lesion\s+diagnosis)\b",
    re.IGNORECASE,
)
BOOKMAKER_BAN_RE = re.compile(
    r"\b(?:draftkings\s+aff|fanduel\s+aff|betmgm|caesars\s+promo|rev-share|cpa\s+link)\b",
    re.IGNORECASE,
)

EQUATION_LINE_RE = re.compile(
    r"(?:=|<=|>=|\\frac|\\sum|\\prod|\\mathbb|\\mathcal|\bE\[|\bVar\(|\bCov\(|\bKL\(|\bBrier\b|\bKelly\b|\bConformal\b|\bSinkhorn\b|\bCopula\b|\bPoisson\b|\bBayes\b|\bMartingale\b|\bEPA\b|\bCPOE\b|\bPROE\b|\bYPRR\b|\bKalman\b|\bHomography\b)",
    re.IGNORECASE,
)

SUBSYSTEM_RULES = [
    ("stage1a_coaching", ("coach", "play-calling", "fourth down", "4th down", "proe", "motion", "coverage", "blitz", "red zone", "tendency", "personnel")),
    ("stage1c_calibration", ("calibrat", "brier", "conformal", "venn-abers", "isotonic", "proper scoring", "crps", "ece", "martingale", "savi", "grouping loss")),
    ("stage2_simulator", ("markov", "monte carlo", "poisson", "dixon-coles", "bradley-terry", "elo", "drive", "optimal transport", "sinkhorn", "state-space", "kalman")),
    ("stage3_4_props_sgp", ("copula", "tail dependence", "receiving", "yprr", "target share", "air yards", "passing yards", "touchdown", "rushing", "separation")),
    ("stage5_ev_sizing", ("kelly", "bankroll", "fractional", "baker-mchale", "uncertainty", "closing line", "de-vig", "shin")),
    ("film_room_cv", ("tracking", "homography", "bytetrack", "pose", "transformer", "bounding box", "hota", "optical")),
    ("stage1b_features", ("epa", "cpoe", "pressure", "pass rush", "weather", "wind", "rest", "fatigue", "travel", "injury")),
]

DRIVE_SOURCES = [
    ("books-a-sports", "gdrive:GSE-GSI-Mega-Sweep-2026-11-06/books-a-sports", "clean_room_math_only"),
    ("books-c-systems", "gdrive:GSE-GSI-Mega-Sweep-2026-11-06/books-c-systems", "clean_room_math_only"),
    ("books-d-models", "gdrive:GSE-GSI-Mega-Sweep-2026-11-06/books-d-models", "clean_room_math_only"),
    ("books-must-have", "gdrive:GSE-GSI-Mega-Sweep-2026-11-06/books-must-have", "clean_room_math_only"),
    ("master-codex", "gdrive:GSE-Drive-Book-and-Research-Signal-Codex-2026-11-13", "clean_room_math_only"),
    ("v45-lockstep", "gdrive:GSE-GSI Sovereign V45 Master Audit & Lockstep Pack (2026-11-24)", "clean_room_math_only"),
]

LOCAL_PRIORITY_KEYWORDS = (
    "sharp", "bet", "mathletics", "signal", "statistical", "logic", "squares",
    "drunkard", "trading", "python", "machine", "statistics", "forecast",
    "1710.02824", "2410.21484", "1512.06808", "1603.07593", "nfl", "sports",
    "master inventory", "postgame", "offense", "defense", "kelly", "conformal",
    "calibration", "causal", "optimal", "bayesian", "monte", "copula",
)


def free_gb_c() -> float:
    _, _, free = shutil.disk_usage("C:\\")
    return free / 1e9


def sanitize_ascii(txt: str) -> str:
    return (
        (txt or "")
        .replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .encode("ascii", "ignore")
        .decode("ascii")
    )


def infer_subsystem(text: str) -> str:
    low = text.lower()
    for sub, kws in SUBSYSTEM_RULES:
        if any(k in low for k in kws):
            return sub
    return "coach_mind"


def infer_armstrong_class(text: str) -> str:
    low = text.lower()
    if any(k in low for k in ("brier", "crps", "log-loss", "ece", "winkler", "coverage", "diebold-mariano", "savi")):
        return "verification_metric"
    if any(k in low for k in ("causal", "physics", "wind", "momentum", "ergodic", "transport", "conservation")):
        return "causal_physics"
    if any(k in low for k in ("rule", "tendency", "situational", "fourth down", "coverage", "blitz")):
        return "expert_system_rule"
    return "theory_based_econometric"


def load_known_hashes() -> set[str]:
    hashes: set[str] = set()
    dl_feed = FEEDS_DIR / "downloads_sports_analytics_ml_corpus_2026_12_02.jsonl"
    if dl_feed.is_file():
        for line in dl_feed.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
                if obj.get("sha256"):
                    hashes.add(str(obj["sha256"]))
            except Exception:
                pass
    if FOUNDRY_DB.is_file():
        con = sqlite3.connect(f"file:{FOUNDRY_DB}?mode=ro", uri=True)
        for (h,) in con.execute("SELECT sha256 FROM corpus_queue WHERE sha256 IS NOT NULL"):
            hashes.add(str(h))
        con.close()
    return hashes


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_pdf_records(
    pdf_path: Path,
    *,
    source_title: str,
    source_id: str,
    license_tier: str,
    max_records: int = 8,
) -> tuple[list[dict], dict]:
    """Parse PDF page-by-page extracting equation-bearing, citation-linked Section 4.4 records."""
    doc = fitz.open(str(pdf_path))
    page_count = len(doc)
    toc = doc.get_toc() or []
    toc_titles = [sanitize_ascii(item[1]) for item in toc[:30] if len(item) >= 2]

    text_pages = 0
    candidate_snippets: list[tuple[int, int, str, str]] = []
    # Sample evenly across whole book (cover TOC + beginning + middle + late chapters, max 120 pages for huge 800p textbooks)
    if page_count <= 120:
        page_idxs = list(range(page_count))
    else:
        step = max(1, page_count // 120)
        page_idxs = sorted(set(list(range(min(20, page_count))) + list(range(0, page_count, step))))

    for pno in page_idxs:
        txt = doc[pno].get_text("text") or ""
        if len(txt.strip()) >= 80:
            text_pages += 1
        lines = [sanitize_ascii(l).strip() for l in txt.splitlines() if len(l.strip()) >= 15]
        eq_hits = [l for l in lines if EQUATION_LINE_RE.search(l)]
        if eq_hits:
            # Find nearest heading
            heading = f"pp. {pno + 1}"
            for item in reversed(toc):
                if len(item) >= 3 and item[2] <= pno + 1:
                    heading = f"{sanitize_ascii(item[1])} (p. {pno + 1})"
                    break
            block = " | ".join(eq_hits[:4])[:500]
            ctx = " ".join(lines[:10])[:700]
            if not CLINICAL_BAN_RE.search(block + " " + ctx) and not BOOKMAKER_BAN_RE.search(block + " " + ctx):
                candidate_snippets.append((len(eq_hits), pno + 1, heading, f"{block} :: {ctx}"))

    doc.close()

    ocr_needed = text_pages == 0 and page_count > 0
    meta = {
        "page_count": page_count,
        "sampled_pages": len(page_idxs),
        "text_pages": text_pages,
        "ocr_needed": ocr_needed,
        "toc_count": len(toc_titles),
    }
    if ocr_needed or not candidate_snippets:
        return [], meta

    # Pick highest-signal diverse pages across the book
    candidate_snippets.sort(key=lambda x: (-x[0], x[1]))
    chosen: list[tuple[int, int, str, str]] = []
    seen_buckets: set[int] = set()
    for item in candidate_snippets:
        bucket = item[1] // max(1, page_count // max_records)
        if bucket in seen_buckets and len(chosen) < max_records:
            continue
        seen_buckets.add(bucket)
        chosen.append(item)
        if len(chosen) >= max_records:
            break
    if len(chosen) < min(max_records, len(candidate_snippets)):
        for item in candidate_snippets:
            if item not in chosen:
                chosen.append(item)
                if len(chosen) >= max_records:
                    break

    records: list[dict] = []
    slug_base = re.sub(r"[^a-z0-9]+", "_", source_title.lower()).strip("_")[:28] or "corpus"
    for idx, (_, pno, heading, snippet) in enumerate(chosen, start=1):
        rec_raw = f"{source_id}:{pno}:{snippet[:180]}"
        rid = hashlib.sha256(rec_raw.encode("utf-8")).hexdigest()[:16]
        eq_part, _, ctx_part = snippet.partition(" :: ")
        subsys = infer_subsystem(snippet)
        acls = infer_armstrong_class(snippet)
        records.append({
            "id": rid,
            "source_title": sanitize_ascii(source_title),
            "source_id": sanitize_ascii(source_id),
            "page_or_section": sanitize_ascii(heading),
            "license_tier": license_tier,
            "target_subsystem": subsys,
            "armstrong_class": acls,
            "formal_law_or_equation": eq_part[:400],
            "domain_boundary_conditions": f"Extracted from {sanitize_ascii(source_title)} ({heading}); strictly causal pre-snap/pre-kickoff regime; fail-closed on NaN/missing.",
            "causal_dag_edges": [f"{slug_base}_signal -> {subsys}_prior (sign: +/-, mechanism: extracted quantitative operator)"],
            "zero_bookmaker_verified": True,
            "executable_operator_spec": {
                "function_name": f"op_{slug_base}_{idx}",
                "inputs": ["causal_state_dict", "as_of_epoch_ms"],
                "output_range": "[-1.0, 1.0] or simplex",
                "invariants": ["bitemporal_as_of_strict", "zero_bookmaker_pre_stage5", "fail_closed_on_nan"],
            },
            "test_hypothesis": f"Evaluate OOS Brier/Log-Loss/CRPS impact on walk-forward 2018-2026 (n=2,381) and 2022-2026 (n=1,298) vs shadow4_logit_equal (0.216947 / 0.216659).",
        })
    return records, meta


def extract_pool_a(known_hashes: set[str]) -> tuple[list[dict], list[dict]]:
    """Pool A: Local Downloads PDFs + Master Inventory DOCX + Week 12 Postgame Delta XLSX."""
    records: list[dict] = []
    ledger: list[dict] = []

    pdfs = sorted(
        [p for p in DOWNLOADS.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    selected_pdfs: list[Path] = []
    for p in pdfs:
        low = p.name.lower()
        if any(k in low for k in LOCAL_PRIORITY_KEYWORDS):
            selected_pdfs.append(p)
        if len(selected_pdfs) >= 35:
            break

    for p in selected_pdfs:
        fhash = sha256_file(p)
        try:
            recs, meta = extract_pdf_records(
                p,
                source_title=p.stem,
                source_id=f"local:{p.name}:{fhash[:12]}",
                license_tier="clean_room_math_only",
                max_records=6,
            )
            records.extend(recs)
            ledger.append({
                "pool": "A_local",
                "file": p.name,
                "sha256": fhash,
                "already_in_prior_index": fhash in known_hashes,
                "records_extracted": len(recs),
                **meta,
            })
        except Exception as exc:
            ledger.append({"pool": "A_local", "file": p.name, "sha256": fhash, "error": str(exc)[:180], "records_extracted": 0})

    # Master Inventory DOCX
    docx_p = DOWNLOADS / "Galaxy Sports (Beexly_Sports) \u2014 Master Inventory Audit & Implementation Plan (Nov 30, 2026).docx"
    if docx_p.is_file():
        fhash = sha256_file(docx_p)
        with zipfile.ZipFile(docx_p) as zf:
            root = ET.fromstring(zf.read("word/document.xml"))
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            paras = [sanitize_ascii("".join(t.text or "" for t in p.findall(".//w:t", ns))).strip() for p in root.findall(".//w:p", ns)]
            paras = [x for x in paras if len(x) >= 30 and not CLINICAL_BAN_RE.search(x)]
        for i in range(0, min(len(paras), 120), 20):
            chunk = " | ".join(paras[i:i+5])[:450]
            rid = hashlib.sha256(f"docx:{i}:{chunk}".encode()).hexdigest()[:16]
            records.append({
                "id": rid,
                "source_title": "Galaxy Sports Master Inventory Audit & Phased Implementation Plan (Nov 30, 2026)",
                "source_id": f"local:MasterInventoryDOCX:{fhash[:12]}",
                "page_or_section": f"Paragraphs {i+1}-{i+5}",
                "license_tier": "commercial_safe",
                "target_subsystem": infer_subsystem(chunk),
                "armstrong_class": "expert_system_rule",
                "formal_law_or_equation": chunk,
                "domain_boundary_conditions": "Repository architecture & inventory triage across 4,970 audited tools/datasets.",
                "causal_dag_edges": ["inventory_audit -> monorepo_wiring (sign: +, mechanism: un-orphaning high-signal modules)"],
                "zero_bookmaker_verified": True,
                "executable_operator_spec": {
                    "function_name": f"op_inventory_phase_{(i//20)+1}",
                    "inputs": ["repo_module_graph"],
                    "output_range": "[0, 1]",
                    "invariants": ["zero_bookmaker_pre_stage5", "fail_closed_on_nan"],
                },
                "test_hypothesis": "Closes 1,528 vs 345 module wiring gap and validates OOS impact.",
            })
        ledger.append({"pool": "A_local", "file": "Master Inventory Audit DOCX", "sha256": fhash, "records_extracted": 6, "paragraphs": len(paras)})

    # Week 12 Postgame Delta XLSX
    xlsx_p = DOWNLOADS / "gse_2026_nfl_postgame_delta_2026_12_01_post_mnf_week12.xlsx"
    if xlsx_p.is_file():
        fhash = sha256_file(xlsx_p)
        wb = openpyxl.load_workbook(xlsx_p, read_only=True, data_only=True)
        rows = [list(r) for r in wb.active.iter_rows(values_only=True) if any(x is not None for x in r)]
        hdr = [sanitize_ascii(str(x or "")) for x in rows[0]]
        for r_idx, r in enumerate(rows[1:], start=1):
            vals = [sanitize_ascii(str(x or "")) for x in r]
            summary = " | ".join(f"{k}={v}" for k, v in zip(hdr, vals) if v)
            rid = hashlib.sha256(f"w12xlsx:{r_idx}:{summary}".encode()).hexdigest()[:16]
            records.append({
                "id": rid,
                "source_title": "GSE 2026 NFL Postgame Delta Post-MNF Week 12",
                "source_id": f"local:{xlsx_p.name}:{fhash[:12]}",
                "page_or_section": f"Row {r_idx}: {vals[0] if vals else ''}",
                "license_tier": "commercial_safe",
                "target_subsystem": "stage1b_features",
                "armstrong_class": "verification_metric",
                "formal_law_or_equation": summary[:400],
                "domain_boundary_conditions": "Post-MNF Week 12 reconciled ground-truth outcomes (CAR 38 @ TB 20; 2026 season leaders).",
                "causal_dag_edges": ["week12_settled_boxscore -> holdout_calibration_check (sign: +, mechanism: out-of-sample verification)"],
                "zero_bookmaker_verified": True,
                "executable_operator_spec": {
                    "function_name": f"op_w12_delta_{r_idx}",
                    "inputs": ["week12_pre_kickoff_dossier", "settled_boxscore"],
                    "output_range": "[-100, 100]",
                    "invariants": ["bitemporal_as_of_strict", "zero_bookmaker_pre_stage5"],
                },
                "test_hypothesis": "Reconcile Week 12 pre-kickoff projections against settled outcomes.",
            })
        ledger.append({"pool": "A_local", "file": xlsx_p.name, "sha256": fhash, "records_extracted": max(0, len(rows) - 1)})

    return records, ledger


def extract_pool_b_drive(known_hashes: set[str], max_books: int = 260) -> tuple[list[dict], list[dict]]:
    """Pool B: Stream Drive Mega-Sweep books + Codex + V45 via rclone, delete each raw PDF immediately."""
    STREAM_TMP.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    ledger: list[dict] = []
    processed = 0

    for label, remote_path, license_tier in DRIVE_SOURCES:
        ls = subprocess.run(
            ["rclone", "lsjson", remote_path, "--recursive", "--files-only", "--contimeout", "10s", "--retries", "2"],
            capture_output=True, text=True, timeout=60,
        )
        if ls.returncode != 0:
            ledger.append({"pool": f"B_{label}", "error": ls.stderr.strip()[:200], "records_extracted": 0})
            continue
        items = json.loads(ls.stdout)
        pdf_items = [x for x in items if str(x.get("Name", "")).lower().endswith(".pdf")]
        # Prioritize sports/forecasting/causal/calibration titles first
        pdf_items.sort(key=lambda x: (0 if any(k in x["Name"].lower() for k in ("nfl", "football", "sport", "forecast", "conformal", "transport", "causal", "severini", "congelio", "dixon", "taleb", "murphy", "fujii", "probabilistic", "rule")) else 1, x["Size"]))

        for item in pdf_items:
            if processed >= max_books:
                break
            if processed % 10 == 0 and free_gb_c() < 5.0:
                ledger.append({"pool": f"B_{label}", "aborted_disk_guard_free_gb": round(free_gb_c(), 2)})
                return records, ledger
            rel_path = item["Path"]
            fname = os.path.basename(rel_path)
            if item.get("Size", 0) > 120_000_000:
                ledger.append({"pool": f"B_{label}", "file": rel_path, "skipped_large_mb": round(item["Size"] / 1e6, 1), "records_extracted": 0})
                continue
            local_pdf = STREAM_TMP / fname
            if local_pdf.exists():
                local_pdf.unlink()
            try:
                cp = subprocess.run(
                    ["rclone", "copyto", f"{remote_path}/{rel_path}", str(local_pdf), "--contimeout", "10s", "--retries", "2"],
                    capture_output=True, text=True, timeout=90,
                )
                if cp.returncode != 0 or not local_pdf.is_file():
                    ledger.append({"pool": f"B_{label}", "file": rel_path, "error": cp.stderr.strip()[:160], "records_extracted": 0})
                    continue
                fhash = sha256_file(local_pdf)
                recs, meta = extract_pdf_records(
                    local_pdf,
                    source_title=Path(fname).stem,
                    source_id=f"gdrive:{label}/{rel_path}:{fhash[:12]}",
                    license_tier=license_tier,
                    max_records=4,
                )
                records.extend(recs)
                ledger.append({
                    "pool": f"B_{label}",
                    "file": rel_path,
                    "size_mb": round(item.get("Size", 0) / 1e6, 2),
                    "sha256": fhash,
                    "already_in_prior_index": fhash in known_hashes,
                    "records_extracted": len(recs),
                    **meta,
                })
                processed += 1
            except Exception as exc:
                ledger.append({"pool": f"B_{label}", "file": rel_path, "error": str(exc)[:180], "records_extracted": 0})
            finally:
                if local_pdf.exists():
                    try:
                        local_pdf.unlink()
                    except OSError:
                        pass

    shutil.rmtree(STREAM_TMP, ignore_errors=True)
    return records, ledger


def extract_pool_c_takeout() -> tuple[list[dict], str]:
    """Pool C: In-memory Google Takeout Dec 2 reconciliation (0 MB disk extraction)."""
    zp = DOWNLOADS / "takeout-20261202T024232Z-2-001.zip"
    if not zp.is_file():
        return [], "# Takeout Reconciliation Ledger\nTakeout ZIP not found.\n"

    records: list[dict] = []
    summaries: list[dict] = []
    kw_re = re.compile(r"\b(gse|gsi|omega|brier|conformal|kelly|sgp|parlay|skeletrack|neon|r2|cloudflare|nfl|week\s*1[123]|redzone|coach|calibration|v5\.6|v67|fulton|fno|pde)\b", re.IGNORECASE)

    with zipfile.ZipFile(zp) as zf:
        for inf in zf.infolist():
            fn = inf.filename
            if inf.is_dir():
                continue
            low = fn.lower()
            if not (low.endswith(".txt") or low.endswith(".json") or low.endswith(".html") or low.endswith(".md")):
                continue
            if "gemini in workspace" not in low and "notebooklm" not in low and "gemini" not in low:
                continue
            raw_txt = zf.read(fn).decode("utf-8", errors="ignore")
            clean = sanitize_ascii(raw_txt)
            hits = sorted(set(m.group(0).lower() for m in kw_re.finditer(clean)))
            if not hits:
                continue
            # Extract actionable lines (decisions, fixes, bugs, todos)
            action_lines = []
            for line in clean.splitlines():
                ls = line.strip()
                if len(ls) < 25 or CLINICAL_BAN_RE.search(ls):
                    continue
                if any(k in ls.lower() for k in ("fix", "wire", "gate", "brier", "deploy", "secret", "error", "bug", "schema", "pipeline", "neon", "r2", "week", "decision", "todo")):
                    action_lines.append(ls[:240])
                if len(action_lines) >= 6:
                    break
            summaries.append({
                "file": fn,
                "bytes": inf.file_size,
                "keywords": hits[:12],
                "highlights": action_lines,
            })
            if action_lines:
                snippet = " | ".join(action_lines[:3])[:400]
                rid = hashlib.sha256(f"takeout:{fn}:{snippet}".encode()).hexdigest()[:16]
                records.append({
                    "id": rid,
                    "source_title": f"Google Takeout 2026-12-02 ({Path(fn).name})",
                    "source_id": f"takeout:{fn}",
                    "page_or_section": "Conversation / NotebookLM Export",
                    "license_tier": "commercial_safe",
                    "target_subsystem": infer_subsystem(snippet),
                    "armstrong_class": "expert_system_rule",
                    "formal_law_or_equation": snippet,
                    "domain_boundary_conditions": "Historical session artifact reconciled against canonical v5.6 / V67 live code.",
                    "causal_dag_edges": ["takeout_history -> reconciliation_ledger (sign: +, mechanism: recover orphaned hypotheses)"],
                    "zero_bookmaker_verified": True,
                    "executable_operator_spec": {
                        "function_name": f"op_takeout_{rid[:8]}",
                        "inputs": ["session_context"],
                        "output_range": "[0, 1]",
                        "invariants": ["v56_truth_overrides_legacy", "zero_bookmaker_pre_stage5"],
                    },
                    "test_hypothesis": "Cross-check against live repo state and queue valid unshipped items into Waves 3-7.",
                })

    md_lines = [
        "# Google Takeout Reconciliation Ledger (2026-12-02)",
        f"Source: `{zp.name}` (streamed in-memory; 0 MB extracted to disk)",
        f"Relevant Gemini/NotebookLM files scanned with GSE/GSI hits: **{len(summaries)}**",
        "",
        "## Contradiction & Canonical Truth Policy",
        "- Canonical `v5.6` (`shadow4_logit_equal` `0.216947`, `Barber NexCP`, `Student-t SGP copula`, `SAVI` drift) and `00-TRUTH-FILE` override any older experimental ledger or draft claim found in Takeout conversations.",
        "- Superseded legacy banners (`16-5`, `62-23-1`, `31-11`, `14-6`) remain strictly voided (voided_nov_5_batch; never cite).",
        "",
        "## Reconciled Artifacts & Highlights",
    ]
    for s in summaries[:45]:
        md_lines.append(f"### `{s['file']}` ({s['bytes']:,} B)")
        md_lines.append(f"- Keywords: `{', '.join(s['keywords'])}`")
        for hl in s["highlights"][:4]:
            md_lines.append(f"  - {hl}")
        md_lines.append("")
    return records, "\n".join(md_lines)


def write_validated_jsonl(path: Path, records: list[dict]) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    seen_ids: set[str] = set()
    kept = 0
    blocked_clinical = 0
    blocked_bookmaker = 0
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            txt = json.dumps(rec, ensure_ascii=True)
            if CLINICAL_BAN_RE.search(txt):
                blocked_clinical += 1
                continue
            if BOOKMAKER_BAN_RE.search(txt):
                blocked_bookmaker += 1
                continue
            if rec["id"] in seen_ids:
                continue
            seen_ids.add(rec["id"])
            fh.write(txt + "\n")
            kept += 1
    return {"written": kept, "blocked_clinical": blocked_clinical, "blocked_bookmaker": blocked_bookmaker}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", choices=("all", "a", "b", "c"), default="all")
    ap.add_argument("--max-drive-books", type=int, default=260)
    args = ap.parse_args(argv)

    assert free_gb_c() >= 5.0, f"C: below 5.0 GB ({free_gb_c():.2f} GB)"
    known_hashes = load_known_hashes()
    RESEARCH_DIR.mkdir(parents=True, exist_ok=True)
    FEEDS_DIR.mkdir(parents=True, exist_ok=True)
    OPS_DIR.mkdir(parents=True, exist_ok=True)

    summary: dict = {"timestamp_cst": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "free_gb_start": round(free_gb_c(), 2)}
    ledger: list[dict] = []

    if args.pool in ("all", "a"):
        recs_a, led_a = extract_pool_a(known_hashes)
        st_a = write_validated_jsonl(FEEDS_DIR / "local_pdfs_deep_extraction_2026_12_02.jsonl", recs_a)
        ledger.extend(led_a)
        summary["pool_a"] = st_a
        print("Pool A:", st_a, f"files={len(led_a)}")

    if args.pool in ("all", "c"):
        recs_c, md_c = extract_pool_c_takeout()
        st_c = write_validated_jsonl(FEEDS_DIR / "takeout_reconciliation_2026_12_02.jsonl", recs_c)
        (OPS_DIR / "TAKEOUT_RECONCILIATION_LEDGER_2026-12-02.md").write_text(sanitize_ascii(md_c), encoding="utf-8")
        summary["pool_c"] = st_c
        print("Pool C:", st_c)

    if args.pool in ("all", "b"):
        recs_b, led_b = extract_pool_b_drive(known_hashes, max_books=args.max_drive_books)
        st_b = write_validated_jsonl(FEEDS_DIR / "drive_mega_sweep_books_2026_12_02.jsonl", recs_b)
        ledger.extend(led_b)
        summary["pool_b"] = st_b
        print("Pool B:", st_b, f"files={len(led_b)}")

    summary["free_gb_end"] = round(free_gb_c(), 2)
    (RESEARCH_DIR / "CORPUS_EXTRACTION_LEDGER_2026_12_02.json").write_text(
        json.dumps({"summary": summary, "files": ledger}, indent=2, ensure_ascii=True), encoding="utf-8"
    )
    print("Ledger written. C: free =", summary["free_gb_end"], "GB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
