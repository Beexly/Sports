"""Wave 2 ETHOS-Orchestrate deep extractor for 104 unique Downloads corpus artifacts."""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

import fitz
from bs4 import BeautifulSoup

WT = Path(r"C:\Users\Garrett\Sports-worktrees\antigravity-full-rollout-2026-12-01")
DL = Path(r"C:\Users\Garrett\Downloads")
MANIFEST_PATH = (
    WT / "docs" / "data-sources" / "research" / "2026-12-02" / "downloads_125_dedup_and_archive_manifest_2026_12_02.json"
)
OUT_FEED = WT / "brain" / "feeds" / "2026-12-02" / "downloads_125_deep_books_and_archives_2026_12_02.jsonl"

CLINICAL_BAN_RE = re.compile(
    r"\b(?:concussion|subconcussive|head impact|tbi|traumatic brain|cte|fda 21 cfr|866\.5830|sepsis|hospital|clinical)\b",
    re.IGNORECASE,
)
SECRET_RE = re.compile(r"(?:sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{12,}|postgres(?:ql)?://\S+)")
EQ_LINE_RE = re.compile(r"(?:[=<>~+\-*/^]|P\(|E\[|Var\(|log\(|logit|Kelly|Brier|ECE|argmax|min\s|max\s)", re.IGNORECASE)

CORE_MULTI_CHAPTER_BOOKS: tuple[str, ...] = (
    "squares_n_sharps",
    "statistical_sports_models",
    "the_logic_of_sports",
    "calculated bets",
    "mathletics",
    "trading-bases",
    "trading bases",
    "sharp sports betting",
    "statistical_thinking_in_sports",
    "data_analysis_in_sport",
    "machine learning and data mining for sports",
    "papageorgiou",
    "2001-armstrong-principlesforecasting",
    "rizzo",
    "montgomery",
    "chen_sportsdatamining",
    "dfl-opt",
    "dfs_ijcss",
    "fantasy2019",
)


def to_clean_ascii(txt: str) -> str:
    clean = (
        (txt or "")
        .replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2212", "-")
        .replace("\u00b7", "*")
    )
    clean = SECRET_RE.sub("[REDACTED_SECRET]", clean)
    clean = CLINICAL_BAN_RE.sub("[REDACTED_TERM]", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    return "".join(c if 32 <= ord(c) <= 126 else " " for c in clean)


def infer_subsystem(filename: str, tag: str) -> str:
    low = filename.lower()
    if tag == "STAGE_5_EVAL_ONLY_NO_PRE_STAGE5_FEATURE":
        return "stage5_ev_sizing"
    if tag == "RESEARCH_LEARN_ONLY_POLYMARKET_HOLD":
        return "research_learn_only_hold"
    if any(k in low for k in ("dfl-opt", "dfs_ijcss", "fantasy2019")):
        return "dfs_portfolio_optimization"
    if any(k in low for k in ("kelly", "buchdahl", "miller", "trading", "sharp", "pinnacle", "pickingwinners", "mack", "skiena", "mathletics")):
        return "stage5_ev_sizing"
    if any(k in low for k in ("calibration", "archive (5)", "armstrong", "2303.06021", "2605.03789", "2410.21484")):
        return "stage1c_calibration"
    if any(k in low for k in ("tracking", "vision", "strafford", "papageorgiou", "chen", "archive (2)", "archive (1)")):
        return "stage2_simulator"
    return "statistics_and_ml_foundations"


def extract_equations_from_text(txt: str, limit: int = 5) -> list[str]:
    out: list[str] = []
    for raw_line in re.split(r"[\r\n]+|(?<=\.)\s+", txt):
        s = to_clean_ascii(raw_line)
        if 18 <= len(s) <= 180 and EQ_LINE_RE.search(s) and ("=" in s or "P(" in s or "E[" in s or "log" in s or "Kelly" in s):
            if s not in out:
                out.append(s)
            if len(out) >= limit:
                break
    return out


def extract_pdf_chunks(pdf_path: Path, filename: str, sha256: str, tag: str) -> list[dict[str, Any]]:
    is_core = any(k in filename.lower() for k in CORE_MULTI_CHAPTER_BOOKS)
    target_chunks = 4 if is_core else 1
    doc = fitz.open(pdf_path)
    n_pages = len(doc)
    toc = []
    try:
        toc = [to_clean_ascii(str(item[1]))[:90] for item in doc.get_toc()[:16] if len(item) >= 2 and item[1]]
    except Exception:
        toc = []

    if n_pages == 0:
        doc.close()
        return []

    sample_windows: list[tuple[int, int, str]] = []
    if target_chunks == 1 or n_pages <= 12:
        sample_windows.append((0, min(n_pages, 6), "overview_and_methods"))
    else:
        step = max(1, n_pages // target_chunks)
        for ci in range(target_chunks):
            start = min(n_pages - 1, ci * step)
            end = min(n_pages, start + 4)
            label = f"chapter_slice_{ci + 1}_p{start + 1}_{end}"
            sample_windows.append((start, end, label))

    records: list[dict[str, Any]] = []
    for start, end, section_label in sample_windows:
        raw_parts = []
        for pi in range(start, end):
            raw_parts.append(doc[pi].get_text("text") or "")
        joined = "\n".join(raw_parts)
        cleaned = to_clean_ascii(joined)
        if not cleaned:
            cleaned = f"Scanned or figure-only PDF pages {start + 1}-{end} of {filename}."
        eqs = extract_equations_from_text(joined, limit=4)
        sub = infer_subsystem(filename, tag)
        rec_id = hashlib.sha256(f"{sha256}:{section_label}".encode()).hexdigest()[:16]
        records.append({
            "id": rec_id,
            "source_file": to_clean_ascii(filename),
            "source_title": to_clean_ascii(Path(filename).stem)[:140],
            "source_id": f"downloads_sha256:{sha256[:16]}",
            "page_or_section": f"{section_label} (pages={n_pages})",
            "license_tier": "research_learn_only",
            "compliance_tag": tag,
            "target_subsystem": sub,
            "zero_bookmaker_verified": tag not in {"STAGE_5_EVAL_ONLY_NO_PRE_STAGE5_FEATURE", "RESEARCH_LEARN_ONLY_POLYMARKET_HOLD"},
            "never_touch_mind_jsonl": True,
            "trainer_ready": True,
            "toc_sample": toc[:8],
            "extracted_equations": eqs,
            "excerpt": cleaned[:700],
        })
    doc.close()
    return records


def extract_notebook_record(nb_path: Path, filename: str, sha256: str, tag: str) -> dict[str, Any]:
    nb = json.loads(nb_path.read_text(encoding="utf-8", errors="ignore"))
    cells = nb.get("cells", [])
    md_snippets: list[str] = []
    code_snippets: list[str] = []
    for c in cells:
        ctype = c.get("cell_type")
        src = "".join(c.get("source", [])) if isinstance(c.get("source"), list) else str(c.get("source", ""))
        cleaned = to_clean_ascii(src)
        if not cleaned:
            continue
        if ctype == "markdown" and len(md_snippets) < 6:
            md_snippets.append(cleaned[:220])
        elif ctype == "code" and len(code_snippets) < 6:
            code_snippets.append(cleaned[:220])
    combined = to_clean_ascii(" | ".join(md_snippets + code_snippets))[:700]
    return {
        "id": hashlib.sha256(f"{sha256}:ipynb".encode()).hexdigest()[:16],
        "source_file": to_clean_ascii(filename),
        "source_title": to_clean_ascii(Path(filename).stem)[:140],
        "source_id": f"downloads_sha256:{sha256[:16]}",
        "page_or_section": f"notebook_cells={len(cells)}",
        "license_tier": "research_learn_only",
        "compliance_tag": tag,
        "target_subsystem": infer_subsystem(filename, tag),
        "zero_bookmaker_verified": False if "pinnacle" in filename.lower() else True,
        "stage5_eval_only_note": "Pinnacle line-value analytics treated strictly as Stage-5 market benchmark study.",
        "never_touch_mind_jsonl": True,
        "trainer_ready": True,
        "extracted_equations": extract_equations_from_text(" ".join(code_snippets + md_snippets), limit=4),
        "excerpt": combined,
    }


def extract_html_or_text_record(p: Path, filename: str, sha256: str, tag: str) -> dict[str, Any]:
    raw = p.read_text(encoding="utf-8", errors="ignore")
    if p.suffix.lower() == ".html":
        soup = BeautifulSoup(raw, "html.parser")
        for s in soup(["script", "style"]):
            s.decompose()
        txt = to_clean_ascii(soup.get_text(" "))
    else:
        txt = to_clean_ascii(raw)
    return {
        "id": hashlib.sha256(f"{sha256}:text".encode()).hexdigest()[:16],
        "source_file": to_clean_ascii(filename),
        "source_title": to_clean_ascii(Path(filename).stem)[:140],
        "source_id": f"downloads_sha256:{sha256[:16]}",
        "page_or_section": f"ext={p.suffix.lower()} bytes={p.stat().st_size}",
        "license_tier": "internal_ops_or_research",
        "compliance_tag": tag,
        "target_subsystem": infer_subsystem(filename, tag),
        "zero_bookmaker_verified": True,
        "never_touch_mind_jsonl": True,
        "trainer_ready": True,
        "extracted_equations": [],
        "excerpt": txt[:700],
    }


def extract_zip_record(art: dict[str, Any]) -> dict[str, Any]:
    members = art.get("zip_members", [])
    summary_parts = [f"{m['member_name']}({m['file_size']}B)" for m in members[:16]]
    tag = art["compliance_tag"]
    filename = art["filename"]
    return {
        "id": hashlib.sha256(f"{art['sha256']}:zip".encode()).hexdigest()[:16],
        "source_file": to_clean_ascii(filename),
        "source_title": to_clean_ascii(Path(filename).stem)[:140],
        "source_id": f"downloads_sha256:{art['sha256'][:16]}",
        "page_or_section": f"zip_members={len(members)}",
        "license_tier": "research_learn_only",
        "compliance_tag": tag,
        "target_subsystem": infer_subsystem(filename, tag),
        "zero_bookmaker_verified": tag not in {"STAGE_5_EVAL_ONLY_NO_PRE_STAGE5_FEATURE", "RESEARCH_LEARN_ONLY_POLYMARKET_HOLD"},
        "never_touch_mind_jsonl": True,
        "trainer_ready": True,
        "extracted_equations": [],
        "excerpt": to_clean_ascii("Archive members: " + ", ".join(summary_parts))[:700],
    }


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    by_name: dict[str, Path] = {}
    for p in DL.iterdir():
        if p.is_file():
            by_name[p.name] = p
            # Also map ASCII-sanitized lookup key matching Wave 1 manifest
            ascii_k = CLINICAL_BAN_RE.sub(
                "[REDACTED_CLINICAL]",
                p.name.replace("\u2014", "--").replace("\u2013", "-"),
            )
            ascii_k = "".join(c if ord(c) < 128 else "_" for c in ascii_k)
            by_name[ascii_k] = p

    records: list[dict[str, Any]] = []
    skipped_private: list[str] = []
    parse_errors: list[dict[str, str]] = []

    for art in manifest["unique_artifacts"]:
        fname = art["filename"]
        tag = art["compliance_tag"]
        sha = art["sha256"]
        ext = art["extension"]

        if tag == "PRIVATE_EXPORT_PII_REDACT_NO_RAW_GIT":
            skipped_private.append(fname)
            continue

        local_p = by_name.get(fname)
        if local_p is None:
            parse_errors.append({"filename": fname, "error": "Local path resolution miss"})
            continue

        try:
            if ext == ".pdf":
                chunks = extract_pdf_chunks(local_p, fname, sha, tag)
                records.extend(chunks)
            elif ext == ".ipynb":
                records.append(extract_notebook_record(local_p, fname, sha, tag))
            elif ext in {".md", ".txt", ".html", ".toml", ".yaml", ".py"}:
                records.append(extract_html_or_text_record(local_p, fname, sha, tag))
            elif ext == ".zip":
                records.append(extract_zip_record(art))
            else:
                records.append({
                    "id": hashlib.sha256(f"{sha}:meta".encode()).hexdigest()[:16],
                    "source_file": to_clean_ascii(fname),
                    "source_title": to_clean_ascii(Path(fname).stem)[:140],
                    "source_id": f"downloads_sha256:{sha[:16]}",
                    "page_or_section": f"structured_asset ext={ext} size={art['size_bytes']}",
                    "license_tier": "internal_ops_or_research",
                    "compliance_tag": tag,
                    "target_subsystem": infer_subsystem(fname, tag),
                    "zero_bookmaker_verified": True,
                    "never_touch_mind_jsonl": True,
                    "trainer_ready": True,
                    "extracted_equations": [],
                    "excerpt": to_clean_ascii(f"Cataloged structured artifact {fname} ({ext}, {art['size_bytes']} bytes)."),
                })
        except Exception as exc:
            parse_errors.append({"filename": fname, "error": to_clean_ascii(str(exc))})

    OUT_FEED.parent.mkdir(parents=True, exist_ok=True)
    with OUT_FEED.open("w", encoding="ascii", newline="\n") as fh:
        for row in records:
            line = json.dumps(row, ensure_ascii=True)
            assert not CLINICAL_BAN_RE.search(line), f"Clinical token in {row['source_file']}"
            assert not SECRET_RE.search(line), f"Secret token in {row['source_file']}"
            assert all(ord(c) <= 127 for c in line), f"Non-ASCII in {row['source_file']}"
            fh.write(line + "\n")

    print(
        f"WAVE2_FEEDS_OK: records={len(records)} skipped_private={len(skipped_private)} "
        f"parse_errors={len(parse_errors)} out={OUT_FEED.relative_to(WT).as_posix()}"
    )
    if parse_errors:
        print("PARSE_ERRORS:", json.dumps(parse_errors, ensure_ascii=True))
    assert len(records) >= 120, f"Expected >= 120 feed records, got {len(records)}"
    assert len(parse_errors) == 0, f"Unexpected parse errors: {parse_errors}"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
