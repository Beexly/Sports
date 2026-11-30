#!/usr/bin/env python3
"""Extract a structured digest from a PDF: metadata, outline, headings, equations, tables.

Why a digest and not "extract primitives" directly: automated primitive extraction
from an arbitrary 800-page book produces noise, and noise in the canon is worse than
an empty canon because everything downstream is weighted by it. A digest keeps the
page-citable skeleton (outline, heading hierarchy, every equation-like line, table
captions) at ~1% of the token cost, so a human or a model can curate real primitives
from it with provenance intact, and a second pass can pull full page text for the
handful of pages that actually matter.

Usage:
    python scripts/corpus/extract_pdf_digest.py <pdf> [<pdf> ...]
    python scripts/corpus/extract_pdf_digest.py --from-manifest --top 12 --topic forecasting

Writes data/corpus/pdf_digests/<slug>.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "data" / "corpus" / "pdf_digests"

# A line counts as equation-like when it carries a relation between quantities.
# Prose with a stray "=" is filtered out by the length and word-density guards.
EQ_HINT = re.compile(
    r"(=|\u2248|\u2264|\u2265|\u2211|\u222b|\u2202|\u03c3|\u03bc|\u03b8|\u03b2|\u03bb|\u2208|\u2192|\u00b1)"
)
EQ_EXCLUDE = re.compile(r"(https?://|@|www\.|\.com|phone|fax|isbn|copyright)", re.IGNORECASE)
MATH_TOKEN = re.compile(r"(\b[a-zA-Z]\b|\^|_\{|\bsqrt\b|\blog\b|\bexp\b|\bsum\b|\bmean\b|\bvar\b|\bstd\b)")

TABLE_HINT = re.compile(r"^\s*(table|tab\.|figure|fig\.)\s*\d", re.IGNORECASE)


@dataclass
class Heading:
    level: int
    text: str
    page: int


@dataclass
class Equation:
    page: int
    text: str


@dataclass
class Digest:
    source_path: str
    name: str
    sha256: str
    title: str | None = None
    author: str | None = None
    subject: str | None = None
    pages: int = 0
    words_sampled: int = 0
    outline: list[dict] = field(default_factory=list)
    headings: list[dict] = field(default_factory=list)
    equations: list[dict] = field(default_factory=list)
    tables: list[dict] = field(default_factory=list)
    page_index: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    generated_at_utc: str = ""


def slugify(name: str) -> str:
    s = re.sub(r"\.pdf$", "", name, flags=re.IGNORECASE)
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return s[:80] or hashlib.sha256(name.encode()).hexdigest()[:12]


def is_equation(text: str) -> bool:
    t = text.strip()
    if len(t) < 8 or len(t) > 220:
        return False
    if EQ_EXCLUDE.search(t):
        return False
    if not EQ_HINT.search(t):
        return False
    words = len(t.split())
    if words > 28:
        return False
    # Require some mathematical shape: symbols either side of a relation, or
    # greek/operator characters in a short line, or an explicit function form.
    return bool(MATH_TOKEN.search(t) or re.search(r"\S\s*[=\u2248\u2264\u2265]\s*\S", t))


def extract(path: Path) -> Digest:
    import fitz  # pymupdf

    raw = path.read_bytes()
    d = Digest(
        source_path=str(path),
        name=path.name,
        sha256=hashlib.sha256(raw).hexdigest(),
        generated_at_utc=datetime.now(timezone.utc).isoformat(),
    )

    try:
        doc = fitz.open(path)
    except Exception as exc:  # noqa: BLE001
        d.errors.append(f"open: {type(exc).__name__}: {exc}")
        return d

    with doc:
        d.pages = doc.page_count
        meta = doc.metadata or {}
        d.title = (meta.get("title") or "").strip() or None
        d.author = (meta.get("author") or "").strip() or None
        d.subject = (meta.get("subject") or "").strip() or None

        try:
            toc = doc.get_toc(simple=True) or []
            d.outline = [{"level": lv, "title": t, "page": pg} for lv, t, pg in toc[:400]]
        except Exception as exc:  # noqa: BLE001
            d.errors.append(f"toc: {type(exc).__name__}: {exc}")

        # Heading detection by font size: the modal body size is the baseline, and
        # anything materially larger on a short line is a heading. Bookmarks are
        # better when present, but most of these files have none.
        size_hist: dict[float, int] = {}
        page_lines: list[tuple[int, list[tuple[float, str]]]] = []
        for pno in range(d.pages):
            try:
                blocks = doc[pno].get_text("dict").get("blocks", [])
            except Exception:  # noqa: BLE001
                continue
            lines: list[tuple[float, str]] = []
            for b in blocks:
                for ln in b.get("lines", []):
                    spans = ln.get("spans", [])
                    if not spans:
                        continue
                    txt = "".join(s.get("text", "") for s in spans).strip()
                    if not txt:
                        continue
                    size = max(round(float(s.get("size", 0)), 1) for s in spans)
                    lines.append((size, txt))
                    size_hist[size] = size_hist.get(size, 0) + 1
            page_lines.append((pno + 1, lines))

        body = max(size_hist, key=size_hist.get) if size_hist else 10.0
        heading_cut = body * 1.15

        for pno, lines in page_lines:
            words_here = 0
            for size, txt in lines:
                words_here += len(txt.split())
                if size >= heading_cut and 2 <= len(txt.split()) <= 18 and not TABLE_HINT.search(txt):
                    d.headings.append(asdict(Heading(level=2 if size < body * 1.5 else 1,
                                                    text=txt[:160], page=pno)))
                if is_equation(txt):
                    d.equations.append(asdict(Equation(page=pno, text=re.sub(r"\s+", " ", txt)[:220])))
                if TABLE_HINT.search(txt) and len(txt) < 200:
                    d.tables.append({"page": pno, "caption": txt[:160]})
            d.words_sampled += words_here
            d.page_index.append({"page": pno, "words": words_here})

    # Cap the collections: a 1000-page book can emit thousands of candidate lines
    # and the digest must stay cheap to read. Keep the first and the spread.
    d.headings = d.headings[:1200]
    d.equations = d.equations[:800]
    d.tables = d.tables[:400]
    return d


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdfs", nargs="*")
    ap.add_argument("--from-manifest", action="store_true")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--topic", default="")
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    args = ap.parse_args()

    targets: list[Path] = [Path(p) for p in args.pdfs]

    if args.from_manifest:
        man = json.loads((REPO_ROOT / "data" / "corpus" / "downloads_pdf_manifest.json").read_text(encoding="utf-8"))
        rows = [r for r in man["files"] if not r.get("is_duplicate") and not r["read_error"] and not r["is_preview"]]
        if args.topic:
            rows = [r for r in rows if r["topic"] == args.topic]
        rows.sort(key=lambda r: -(r["est_words"] or 0))
        targets = [Path(r["path"]) for r in rows[: args.top]]

    if not targets:
        print("no targets; pass pdfs or --from-manifest", file=sys.stderr)
        return 2

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for p in targets:
        if not p.is_file():
            print(f"skip missing {p}")
            continue
        d = extract(p)
        out = out_dir / f"{slugify(p.name)}.json"
        out.write_text(json.dumps(asdict(d), indent=1), encoding="utf-8")
        print(
            f"{p.name[:56]:<58} {d.pages:>4}p  headings {len(d.headings):>4}  "
            f"equations {len(d.equations):>3}  tables {len(d.tables):>3}  -> {out.name}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
