#!/usr/bin/env python3
"""Inventory every PDF in Downloads: hash, pages, words, duplicate clusters, topic class.

The Downloads folder is the largest un-ingested corpus on the workstation. Before
extracting a single primitive we need to know what is actually there, which files
are byte-identical under different names, which are truncated previews rather than
full books, and which carry the material the engine needs (forecasting, proper
scoring, DFS optimisation, NFL tracking data).

Writes data/corpus/downloads_pdf_manifest.json and prints a decision summary.

Usage:
    python scripts/corpus/index_downloads_pdfs.py [--root C:/Users/Garrett/Downloads]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

# Topic routing. Order matters: first match wins, so the most specific patterns
# sit at the top. Anything unmatched lands in "other" and is triaged by hand.
TOPICS: list[tuple[str, str]] = [
    ("nfl_tracking", r"nfl|football|pass protection|pass rush|defender positioning|step-and-turn|combine|ghost"),
    ("dfs_optimisation", r"dfs|daily fantasy|draftkings|fanduel|lineup|fantasy|dfl-opt|optimis|optimiz"),
    ("forecasting", r"forecast|verification|brier|proper scoring|principlesforecasting|armstrong|picking ?winners"),
    ("sports_analytics", r"sports|athlet|performance analysis|statistical thinking in sport|sports statistics"),
    ("betting_market", r"pinnacle|betting|line value|sportsbook|market|odds"),
    ("probability_stats", r"probability|statistic|stochastic|random process|inference|bayes|regression|sampl"),
    ("ml_datascience", r"machine learning|data science|python|pandas|spark|data analysis|algorithm|neural|supervised"),
    ("qualitative", r"qualitative|sage|content analysis|kippendorf|cramer|field_2012|flick"),
    ("physics_other", r"quantum|molecul|atmospheric|humanoid|simulator"),
]

PREVIEW_MARK = re.compile(r"preview-|sample|excerpt", re.IGNORECASE)
GSE_MARK = re.compile(r"gse|sovereign|atlas|compendium", re.IGNORECASE)


def classify(name: str) -> str:
    low = name.lower()
    if GSE_MARK.search(low):
        return "gse_own_artifact"
    for topic, pat in TOPICS:
        if re.search(pat, low):
            return topic
    return "other"


def pdf_stats(path: Path) -> tuple[int | None, int | None, str | None]:
    """Return (pages, words, error). Reads the text layer with pymupdf when present."""
    try:
        import fitz  # pymupdf
    except Exception:
        return None, None, "pymupdf_missing"
    try:
        with fitz.open(path) as doc:
            pages = doc.page_count
            words = 0
            # Sample up to 40 pages; a 400-page book does not need a full read to
            # know whether it has a text layer at all.
            step = max(1, pages // 40)
            sampled = 0
            for i in range(0, pages, step):
                words += len(doc[i].get_text("text").split())
                sampled += 1
            est = int(words / max(sampled, 1) * pages)
            return pages, est, None
    except Exception as exc:  # noqa: BLE001
        return None, None, f"{type(exc).__name__}: {exc}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"C:/Users/Garrett/Downloads")
    ap.add_argument("--out", default="data/corpus/downloads_pdf_manifest.json")
    args = ap.parse_args()

    root = Path(args.root)
    if not root.is_dir():
        print(f"root not found: {root}", file=sys.stderr)
        return 2

    rows = []
    by_hash: dict[str, list[str]] = defaultdict(list)

    pdfs = sorted(root.rglob("*.pdf"))
    print(f"scanning {len(pdfs)} PDFs under {root}")
    for i, p in enumerate(pdfs, 1):
        try:
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
        except OSError as exc:
            print(f"  skip {p.name}: {exc}")
            continue
        pages, words, err = pdf_stats(p)
        by_hash[digest].append(p.name)
        rows.append(
            {
                "path": str(p),
                "name": p.name,
                "bytes": p.stat().st_size,
                "sha256": digest,
                "pages": pages,
                "est_words": words,
                "topic": classify(p.name),
                "is_preview": bool(PREVIEW_MARK.search(p.name)),
                "read_error": err,
            }
        )
        if i % 25 == 0:
            print(f"  {i}/{len(pdfs)}")

    # Duplicate clusters: same bytes, different filenames. Every member after the
    # first is wasted context and must never be extracted twice.
    for digest, names in by_hash.items():
        if len(names) > 1:
            for r in rows:
                if r["sha256"] == digest:
                    r["duplicate_cluster"] = sorted(names)
                    r["is_duplicate"] = r["name"] != sorted(names)[0]

    unique = [r for r in rows if not r.get("is_duplicate")]
    by_topic: dict[str, list[dict]] = defaultdict(list)
    for r in unique:
        by_topic[r["topic"]].append(r)

    def weight(r: dict) -> int:
        # Extraction priority: real books over truncated previews, and text-bearing
        # files over scanned ones (no text layer means OCR before anything else).
        w = 0
        if not r["is_preview"]:
            w += 2
        if r["est_words"] and r["est_words"] > 20_000:
            w += 2
        if r["read_error"]:
            w -= 5
        return w

    for topic in by_topic:
        by_topic[topic].sort(key=lambda r: (-weight(r), -(r["est_words"] or 0)))

    total_words = sum(r["est_words"] or 0 for r in unique)
    doc = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "n_pdfs": len(rows),
        "n_unique": len(unique),
        "n_duplicate_files": len(rows) - len(unique),
        "n_previews": sum(1 for r in unique if r["is_preview"]),
        "n_no_text_layer": sum(1 for r in unique if r["read_error"]),
        "est_total_words": total_words,
        "topics": {k: len(v) for k, v in sorted(by_topic.items(), key=lambda kv: -len(kv[1]))},
        "files": rows,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2), encoding="utf-8")

    print()
    print(f"unique PDFs        {len(unique)} of {len(rows)}  ({len(rows) - len(unique)} duplicates)")
    print(f"previews           {doc['n_previews']}")
    print(f"no text layer      {doc['n_no_text_layer']}")
    print(f"est total words    {total_words:,}")
    print()
    print("by topic (unique, extraction priority order):")
    for topic, items in sorted(by_topic.items(), key=lambda kv: -len(kv[1])):
        top = ", ".join(f"{x['name'][:44]}" for x in items[:3])
        print(f"  {topic:<18} {len(items):>3}   {top}")
    print()
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
