#!/usr/bin/env python3
"""Extract full page text from every unique PDF in Downloads (resumable).

Reads data/corpus/downloads_pdf_manifest.json, dedupes by sha256, and writes one
UTF-8 text file per document under data/corpus/pdf_fulltext/<topic>/ with a
small provenance header. Existing outputs are skipped, so reruns are cheap.

Usage:
    python scripts/corpus/extract_all_pdf_text.py --limit 3   # smoke test
    python scripts/corpus/extract_all_pdf_text.py            # all 335 unique
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import pymupdf

REPO = Path(__file__).resolve().parents[2]
MANIFEST = REPO / "data/corpus/downloads_pdf_manifest.json"
OUT_ROOT = REPO / "data/corpus/pdf_fulltext"
OUT_MANIFEST = REPO / "data/corpus/pdf_fulltext_manifest.json"


def slugify(name: str) -> str:
    s = re.sub(r"\.pdf$", "", name, flags=re.I)
    s = re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("._")
    return (s or "doc")[:90]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--topic", default="")
    args = ap.parse_args()

    src = json.loads(MANIFEST.read_text(encoding="utf-8"))
    seen: set[str] = set()
    docs = []
    for f in src["files"]:
        if f.get("read_error") or not f.get("sha256"):
            continue
        if f["sha256"] in seen:
            continue
        seen.add(f["sha256"])
        if args.topic and f.get("topic") != args.topic:
            continue
        docs.append(f)

    if args.limit:
        docs = docs[: args.limit]

    OUT_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    results = []
    t0 = time.time()
    for i, f in enumerate(docs, 1):
        topic = f.get("topic") or "other"
        out_dir = OUT_ROOT / topic
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / f"{f['sha256'][:12]}_{slugify(f['name'])}.txt"
        if out.exists() and out.stat().st_size > 0:
            results.append({"sha256": f["sha256"], "file": str(out.relative_to(REPO)),
                            "status": "cached", "chars": out.stat().st_size})
            continue
        try:
            doc = pymupdf.open(f["path"])
            parts = []
            for pno, page in enumerate(doc, 1):
                parts.append(f"\n\n===== PAGE {pno} =====\n\n{page.get_text('text')}")
            body = "".join(parts)
            doc.close()
            header = (
                f"SOURCE: {f['path']}\nNAME: {f['name']}\nSHA256: {f['sha256']}\n"
                f"TOPIC: {topic}\nPAGES_IN_MANIFEST: {f.get('pages')}\n"
                f"EXTRACTED_CHARS: {len(body)}\nEXTRACTION: pymupdf get_text('text'), page-tagged\n\n"
            )
            out.write_text(header + body, encoding="utf-8")
            results.append({"sha256": f["sha256"], "file": str(out.relative_to(REPO)),
                            "status": "extracted", "chars": len(body)})
        except Exception as exc:  # noqa: BLE001 - report every failure honestly
            results.append({"sha256": f["sha256"], "source": f["path"],
                            "status": "FAILED", "error": str(exc)[:300]})
        if i % 25 == 0 or i == len(docs):
            print(f"[{i}/{len(docs)}] {time.time()-t0:.1f}s", flush=True)

    payload = {
        "source_manifest": str(MANIFEST.relative_to(REPO)),
        "n_documents": len(results),
        "n_extracted": sum(r["status"] == "extracted" for r in results),
        "n_cached": sum(r["status"] == "cached" for r in results),
        "n_failed": sum(r["status"] == "FAILED" for r in results),
        "total_chars": sum(r.get("chars", 0) for r in results),
        "elapsed_seconds": round(time.time() - t0, 2),
        "documents": results,
    }
    OUT_MANIFEST.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"docs={payload['n_documents']} extracted={payload['n_extracted']} "
          f"cached={payload['n_cached']} failed={payload['n_failed']} "
          f"chars={payload['total_chars']} elapsed={payload['elapsed_seconds']}s")
    print(f"wrote {OUT_MANIFEST}")
    return 0 if payload["n_failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
