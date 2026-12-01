#!/usr/bin/env python3
"""Extract text from image-only PDFs in book-reads-2026-11-28/links-2026-11-28/.

Primary target stack: docling + chandra / paddleocr; fast local runtime uses pypdfium2 + rapidocr_onnxruntime.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

DEFAULT_PDF_DIR = Path("C:/Users/Garrett/Sports/book-reads-2026-11-28/links-2026-11-28")
DEFAULT_OUT_DIR = Path("C:/Users/Garrett/Sports/book-reads-2026-11-28/extracted-2026-12-01")


def extract_pdf_sample(pdf_path: Path, max_pages: int = 3, scale: float = 1.5) -> dict:
    import numpy as np
    import pypdfium2 as pdfium
    from rapidocr_onnxruntime import RapidOCR

    ocr = RapidOCR()
    doc = pdfium.PdfDocument(str(pdf_path))
    total_pages = len(doc)
    pages_out = []
    for idx in range(min(max_pages, total_pages)):
        page = doc[idx]
        bitmap = page.render(scale=scale)
        img = np.array(bitmap.to_pil())
        result, _ = ocr(img)
        lines = [row[1] for row in (result or []) if len(row) >= 2]
        pages_out.append({"page": idx + 1, "lines": len(lines), "text": "\n".join(lines)})
    return {
        "file": pdf_path.name,
        "total_pages": total_pages,
        "pages_extracted": len(pages_out),
        "total_chars": sum(len(p["text"]) for p in pages_out),
        "pages": pages_out,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf-dir", type=Path, default=DEFAULT_PDF_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--max-pages", type=int, default=3)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    summary = []
    for pdf in sorted(args.pdf_dir.glob("*.pdf")):
        res = extract_pdf_sample(pdf, max_pages=args.max_pages)
        out_txt = args.out_dir / f"{pdf.stem}.sample.txt"
        out_txt.write_text(
            "\n\n".join(f"--- PAGE {p['page']} ---\n{p['text']}" for p in res["pages"]),
            encoding="utf-8",
        )
        summary.append({k: v for k, v in res.items() if k != "pages"} | {"output": str(out_txt)})
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
