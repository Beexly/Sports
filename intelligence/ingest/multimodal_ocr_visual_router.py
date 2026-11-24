"""Unified Multimodal OCR, Document Layout, Equation Parsing & Visual-RAG Router.

Catalogs and routes all 17 OCR / layout / formula / visual-retrieval frameworks with
strict AGPL-3.0 copyleft isolation (`MinerU`, `PDF-Extract-Kit` kept research-only),
zero-waste CPU vs GPU hardware routing, real extracted algorithms from:
- `allenai/olmocr` (`anchor.py`, `prompts.py`): Union-Find bbox merging & positioned PDF anchor prompt
- `chatdoc-com/OCRFlux` (`table_format.py`): `<l>/<t>/<lt>` HTML<->matrix conversion & cross-page table merge
- `deepseek-ai/DeepSeek-OCR-2` (`ngram_norepeat.py`): sliding-window n-gram repetition guard + whitelist
- `datalab-to/chandra` (`prompts.py`): 19-label bbox HTML layout prompt
- `illuin-tech/colpali` (`maxsim.py`): batched `einsum` MaxSim & 1-bit binary quantization MaxSim
- `opendatalab/OmniDocBench` (`metrics.py`): normalized edit fidelity & table skeleton TEDS-style fidelity
"""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import re
from typing import Any

import numpy as np
import pymupdf as fitz

OCR_BACKEND_REGISTRY: dict[str, dict[str, Any]] = {
    "pymupdf_papermage_local": {
        "repo": "allenai/papermage",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "PRODUCTION_NATIVE",
        "hardware_tier": "cpu_native",
        "best_for": ["scientific_layout", "multi_page_equations", "fast_cpu_pdf"],
    },
    "paddleocr_cpu": {
        "repo": "PaddlePaddle/PaddleOCR",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "PRODUCTION_NATIVE",
        "hardware_tier": "cpu_native",
        "best_for": ["table_linearization", "general_ocr", "cpu_native_ocr"],
    },
    "surya_cpu": {
        "repo": "datalab-to/surya",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "PRODUCTION_NATIVE",
        "hardware_tier": "cpu_native",
        "best_for": ["scientific_layout", "table_linearization", "reading_order"],
    },
    "deepseek_ocr_2": {
        "repo": "deepseek-ai/DeepSeek-OCR-2",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "PRODUCTION_VLM_ENDPOINT",
        "hardware_tier": "gpu_vlm_endpoint",
        "model_id": "deepseek-ai/DeepSeek-OCR-2",
        "best_for": ["multi_page_equations", "visual_causal_flow"],
    },
    "olmocr": {
        "repo": "allenai/olmocr",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "PRODUCTION_VLM_ENDPOINT",
        "hardware_tier": "gpu_vlm_endpoint",
        "model_id": "allenai/olmOCR-2-7B-1025",
        "best_for": ["scientific_layout", "multi_page_equations"],
    },
    "dots_ocr": {
        "repo": "studio-dots-ai/dots.ocr",
        "license": "MIT",
        "production_allowed": True,
        "policy": "PRODUCTION_VLM_ENDPOINT",
        "hardware_tier": "gpu_vlm_endpoint",
        "model_id": "rednote-hilab/dots.ocr",
        "best_for": ["table_linearization", "scientific_layout"],
    },
    "glm_ocr": {
        "repo": "zai-org/GLM-OCR",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "PRODUCTION_VLM_ENDPOINT",
        "hardware_tier": "gpu_vlm_endpoint",
        "model_id": "zai-org/GLM-OCR",
        "best_for": ["multi_page_equations", "table_linearization"],
    },
    "ocrflux": {
        "repo": "chatdoc-com/OCRFlux",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "PRODUCTION_VLM_ENDPOINT",
        "hardware_tier": "gpu_vlm_endpoint",
        "model_id": "ChatDOC/OCRFlux-3B",
        "best_for": ["table_linearization", "cross_page_merge"],
    },
    "chandra": {
        "repo": "datalab-to/chandra",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "PRODUCTION_VLM_ENDPOINT",
        "hardware_tier": "gpu_vlm_endpoint",
        "model_id": "datalab-to/chandra",
        "best_for": ["table_linearization", "forms_handwriting"],
    },
    "monkeyocr": {
        "repo": "Yuliang-Liu/MonkeyOCR",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "PRODUCTION_VLM_ENDPOINT",
        "hardware_tier": "gpu_vlm_endpoint",
        "model_id": "echo840/MonkeyOCR",
        "best_for": ["scientific_layout", "multi_page_equations"],
    },
    "unimernet": {
        "repo": "opendatalab/UniMERNet",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "PRODUCTION_VLM_ENDPOINT",
        "hardware_tier": "gpu_vlm_endpoint",
        "model_id": "opendatalab/UniMERNet",
        "best_for": ["multi_page_equations", "latex_formulas"],
    },
    "colpali": {
        "repo": "illuin-tech/colpali",
        "license": "MIT",
        "production_allowed": True,
        "policy": "PRODUCTION_VISUAL_RAG",
        "hardware_tier": "gpu_or_cpu_rerank",
        "best_for": ["nfl_chart_visual_rag"],
    },
    "byaldi": {
        "repo": "AnswerDotAI/byaldi",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "PRODUCTION_VISUAL_RAG",
        "hardware_tier": "gpu_or_cpu_rerank",
        "best_for": ["nfl_chart_visual_rag"],
    },
    "vidore_benchmark": {
        "repo": "illuin-tech/vidore-benchmark",
        "license": "MIT",
        "production_allowed": True,
        "policy": "EVAL_BENCHMARK",
        "hardware_tier": "cpu_native",
        "best_for": ["ocr_benchmark", "nfl_chart_visual_rag"],
    },
    "omnidocbench": {
        "repo": "opendatalab/OmniDocBench",
        "license": "Apache-2.0",
        "production_allowed": True,
        "policy": "EVAL_BENCHMARK",
        "hardware_tier": "cpu_native",
        "best_for": ["ocr_benchmark"],
    },
    "mineru": {
        "repo": "opendatalab/MinerU",
        "license": "AGPL-3.0",
        "production_allowed": False,
        "policy": "RESEARCH_LEARN_ONLY_ISOLATED_CLI",
        "hardware_tier": "gpu_vlm_endpoint",
        "best_for": ["scientific_layout", "multi_page_equations"],
    },
    "pdf_extract_kit": {
        "repo": "opendatalab/PDF-Extract-Kit",
        "license": "AGPL-3.0",
        "production_allowed": False,
        "policy": "RESEARCH_LEARN_ONLY_ISOLATED_CLI",
        "hardware_tier": "gpu_vlm_endpoint",
        "best_for": ["scientific_layout"],
    },
}


def select_optimal_ocr_backend(
    doc_kind: str,
    cuda_available: bool = False,
    remote_vlm_url: str | None = None,
    allow_copyleft_research_only: bool = False,
) -> dict[str, Any]:
    """Select the optimal OCR/layout backend honoring license isolation & zero-waste hardware tiers."""
    kind = str(doc_kind or "scientific_layout").strip().lower()
    has_gpu_or_vlm = bool(cuda_available or (remote_vlm_url and str(remote_vlm_url).strip()))

    if kind == "nfl_chart_visual_rag":
        return {"backend_key": "colpali" if has_gpu_or_vlm else "byaldi", **OCR_BACKEND_REGISTRY["colpali" if has_gpu_or_vlm else "byaldi"]}

    candidates = [
        (k, v)
        for k, v in OCR_BACKEND_REGISTRY.items()
        if (allow_copyleft_research_only or v["production_allowed"])
        and v["policy"] != "EVAL_BENCHMARK"
    ]

    if not has_gpu_or_vlm:
        cpu_cands = [(k, v) for k, v in candidates if v["hardware_tier"] == "cpu_native"]
        for k, v in cpu_cands:
            if kind in v["best_for"]:
                return {"backend_key": k, **v}
        k, v = cpu_cands[0]
        return {"backend_key": k, **v}

    vlm_priority = ("deepseek_ocr_2", "glm_ocr", "olmocr", "dots_ocr", "ocrflux", "monkeyocr", "chandra", "unimernet")
    for k in vlm_priority:
        v = OCR_BACKEND_REGISTRY[k]
        if (allow_copyleft_research_only or v["production_allowed"]) and kind in v["best_for"]:
            return {"backend_key": k, **v}
    return {"backend_key": "deepseek_ocr_2", **OCR_BACKEND_REGISTRY["deepseek_ocr_2"]}


def build_vlm_ocr_chat_payload(
    backend_key: str,
    image_b64_list: list[str],
    task_prompt: str = "Convert page(s) to structured Markdown preserving all tables and LaTeX equations.",
) -> dict[str, Any]:
    """Build OpenAI-compatible multimodal chat payload for GPU VLM OCR endpoints."""
    spec = OCR_BACKEND_REGISTRY.get(backend_key)
    if not spec:
        raise ValueError(f"Unknown OCR backend '{backend_key}'")
    if not spec["production_allowed"]:
        raise PermissionError(f"Backend '{backend_key}' ({spec['license']}) is isolated as RESEARCH_LEARN_ONLY_ISOLATED_CLI")
    content: list[dict[str, Any]] = [
        {"type": "image_url", "image_url": {"url": b64 if b64.startswith("data:") else f"data:image/png;base64,{b64}"}}
        for b64 in image_b64_list
    ]
    content.append({"type": "text", "text": task_prompt})
    return {
        "model": spec.get("model_id", backend_key),
        "messages": [{"role": "user", "content": content}],
        "temperature": 0.0,
        "max_tokens": max(4096, 6144 * max(1, len(image_b64_list))),
    }


def colpali_maxsim_score(query_token_vecs: np.ndarray, doc_patch_vecs: np.ndarray) -> float:
    """Compute exact ColPali / Byaldi late-interaction MaxSim: sum_i max_j <q_i, d_j>."""
    q = np.asarray(query_token_vecs, dtype=np.float64)
    d = np.asarray(doc_patch_vecs, dtype=np.float64)
    if q.ndim != 2 or d.ndim != 2 or q.shape[1] != d.shape[1] or q.shape[0] == 0 or d.shape[0] == 0:
        raise ValueError("Expected compatible non-empty 2D arrays (Nq, D) and (Nd, D)")
    q_norm = q / np.clip(np.linalg.norm(q, axis=1, keepdims=True), 1e-12, None)
    d_norm = d / np.clip(np.linalg.norm(d, axis=1, keepdims=True), 1e-12, None)
    sim = q_norm @ d_norm.T
    return float(np.sum(np.max(sim, axis=1)))


def vidore_ndcg_at_k(ranked_doc_ids: list[str], relevant_doc_ids: set[str] | list[str], k: int = 5) -> float:
    """Compute ViDoRe retrieval nDCG@k for binary relevance judgments."""
    rel = set(relevant_doc_ids)
    if not rel or k <= 0:
        return 0.0
    dcg = 0.0
    for idx, doc_id in enumerate(ranked_doc_ids[:k]):
        if doc_id in rel:
            dcg += 1.0 / np.log2(idx + 2.0)
    ideal_hits = min(k, len(rel))
    idcg = sum(1.0 / np.log2(i + 2.0) for i in range(ideal_hits))
    return float(dcg / idcg) if idcg > 0.0 else 0.0


def omnidocbench_normalized_edit_fidelity(pred_text: str, ref_text: str) -> float:
    """Compute OmniDocBench normalized Levenshtein edit fidelity: 1 - edit_dist / max(|p|, |r|, 1)."""
    p = str(pred_text or "")
    r = str(ref_text or "")
    if p == r:
        return 1.0
    n, m = len(p), len(r)
    if n == 0 or m == 0:
        return 0.0
    prev = list(range(m + 1))
    for i, ca in enumerate(p, start=1):
        curr = [i]
        for j, cb in enumerate(r, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[-1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    dist = prev[-1]
    return float(max(0.0, 1.0 - dist / max(n, m, 1)))


def parse_scientific_pdf_structure(pdf_path: Path, max_pages: int = 12) -> dict[str, Any]:
    """PaperMage-style layered span extraction (`title`, `sections`, `equations`, `tables`, `citations`)."""
    p = Path(pdf_path)
    if not p.is_file():
        raise FileNotFoundError(f"PDF not found: {p}")
    doc = fitz.open(p)
    sections: list[str] = []
    equations: list[str] = []
    tables: list[str] = []
    citations: list[str] = []
    eq_re = re.compile(r"(?:=|<=|>=|\\sum|\\frac|\bPr\s*\(|\(\d+\)$)")
    doi_re = re.compile(r"(?:10\.\d{4,9}/[-._;()/:A-Za-z0-9]+|arXiv:\d{4}\.\d{4,5})")
    title = ""
    try:
        for i, page in enumerate(doc):
            if i >= max_pages:
                break
            text = page.get_text("text") or ""
            for line in text.splitlines():
                s = line.strip()
                if not s:
                    continue
                if not title and len(s) >= 8:
                    title = s[:180]
                if len(s) < 90 and re.match(r"^(?:\d+(?:\.\d+)?\s+[A-Z]|Abstract|Introduction|Conclusion)", s):
                    sections.append(s)
                if eq_re.search(s):
                    equations.append(s[:240])
                if "|" in s or ("\t" in line) or len(re.findall(r"\s{3,}", line)) >= 2:
                    tables.append(s[:240])
                for match in doi_re.findall(s):
                    if match not in citations:
                        citations.append(match)
    finally:
        doc.close()
    return {
        "title": title,
        "sections": sections[:40],
        "equations": equations[:100],
        "tables": tables[:60],
        "citations": citations[:40],
    }


def merge_overlapping_bboxes_union_find(
    boxes: list[tuple[float, float, float, float]],
    tolerance: float = 0.5,
) -> list[tuple[float, float, float, float]]:
    """Exact Union-Find with path compression bbox merger (`allenai/olmocr/prompts/anchor.py`)."""
    n = len(boxes)
    if n <= 1:
        return [tuple(float(v) for v in b) for b in boxes]
    parent = list(range(n))

    def _find(i: int) -> int:
        root = i
        while parent[root] != root:
            root = parent[root]
        while parent[i] != i:
            nxt = parent[i]
            parent[i] = root
            i = nxt
        return root

    def _union(i: int, j: int) -> None:
        ri, rj = _find(i), _find(j)
        if ri != rj:
            parent[ri] = rj

    for i in range(n):
        x0a, y0a, x1a, y1a = boxes[i]
        for j in range(i + 1, n):
            x0b, y0b, x1b, y1b = boxes[j]
            h_dist = max(0.0, max(x0a, x0b) - min(x1a, x1b))
            v_dist = max(0.0, max(y0a, y0b) - min(y1a, y1b))
            if h_dist <= tolerance and v_dist <= tolerance:
                _union(i, j)

    groups: dict[int, list[tuple[float, float, float, float]]] = {}
    for i, b in enumerate(boxes):
        groups.setdefault(_find(i), []).append(tuple(float(v) for v in b))
    merged: list[tuple[float, float, float, float]] = []
    for members in groups.values():
        merged.append((
            min(b[0] for b in members),
            min(b[1] for b in members),
            max(b[2] for b in members),
            max(b[3] for b in members),
        ))
    return merged


def extract_olmocr_pdf_anchor_text(
    pdf_path: Path,
    page_1idx: int = 1,
    target_length: int = 4000,
) -> dict[str, Any]:
    """Extract olmOCR positioned PDF anchor report & V2 LaTeX/HTML prompt (`allenai/olmocr`)."""
    p = Path(pdf_path)
    if not p.is_file():
        raise FileNotFoundError(f"PDF not found: {p}")
    doc = fitz.open(p)
    try:
        idx = max(0, min(len(doc) - 1, int(page_1idx) - 1))
        page = doc[idx]
        rect = page.rect
        raw_img_boxes: list[tuple[float, float, float, float]] = []
        for img_info in page.get_images(full=True):
            for bbox in page.get_image_rects(img_info[0]):
                raw_img_boxes.append((float(bbox.x0), float(bbox.y0), float(bbox.x1), float(bbox.y1)))
        merged_imgs = merge_overlapping_bboxes_union_find(raw_img_boxes, tolerance=2.0)

        lines: list[str] = [f"Page dimensions: {rect.width:.1f}x{rect.height:.1f}"]
        for b in merged_imgs:
            lines.append(f"[Image {int(b[0])}x{int(b[1])} to {int(b[2])}x{int(b[3])}]")
        for blk in page.get_text("blocks") or []:
            bx0, by0, _, _, btxt, *_ = blk
            cleaned = re.sub(r"\s+", " ", str(btxt or "")).strip()
            if cleaned:
                lines.append(f"[{int(bx0)}x{int(by0)}]{cleaned}")
        joined = "\n".join(lines)[: int(target_length)]
    finally:
        doc.close()

    prompt = (
        "Below is one page of a PDF document plus extracted positioned anchor content. "
        "Turn inline equations into \\( ... \\) and block math into \\[ ... \\], tables into HTML format, "
        "and preserve cross-page sentence continuity without hallucinating.\n"
        f"RAW_TEXT_START\n{joined}\nRAW_TEXT_END"
    )
    return {
        "page": int(page_1idx),
        "merged_image_count": len(merged_imgs),
        "anchor_text": joined,
        "olmocr_v2_prompt": prompt,
    }


class _SimpleHTMLTableParser(HTMLParser):
    """Stdlib-only parser extracting `<tr>` rows and `(text, rowspan, colspan)` cells."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[tuple[str, int, int]]] = []
        self._in_tr = False
        self._in_cell = False
        self._cur_row: list[tuple[str, int, int]] = []
        self._cur_buf: list[str] = []
        self._cur_rs = 1
        self._cur_cs = 1

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        adict = dict(attrs)
        if t == "tr":
            self._in_tr = True
            self._cur_row = []
        elif t in {"td", "th"} and self._in_tr:
            self._in_cell = True
            self._cur_buf = []
            try:
                self._cur_rs = max(1, int(adict.get("rowspan") or 1))
            except ValueError:
                self._cur_rs = 1
            try:
                self._cur_cs = max(1, int(adict.get("colspan") or 1))
            except ValueError:
                self._cur_cs = 1
        elif self._in_cell and t in {"l", "t", "lt"}:
            self._cur_buf.append(f"<{t}>")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in {"td", "th"} and self._in_cell:
            txt = "".join(self._cur_buf).strip()
            self._cur_row.append((txt, self._cur_rs, self._cur_cs))
            self._in_cell = False
        elif t == "tr" and self._in_tr:
            if self._cur_row:
                self.rows.append(self._cur_row)
            self._in_tr = False

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._cur_buf.append(data)


def _html_table_to_matrix_rows(html_table: str) -> list[list[str]]:
    parser = _SimpleHTMLTableParser()
    parser.feed(str(html_table or ""))
    if not parser.rows:
        raise ValueError("No HTML table rows found")
    rownum = len(parser.rows)
    colnum = sum(cs for _, _, cs in parser.rows[0])
    matrix: list[list[str | None]] = [[None for _ in range(colnum)] for _ in range(rownum)]
    for rid, tr in enumerate(parser.rows):
        cid = 0
        for txt, rs, cs in tr:
            while cid < colnum and matrix[rid][cid] is not None:
                cid += 1
            if cid >= colnum:
                raise ValueError("HTML table column overflow")
            for r in range(rid, rid + rs):
                if r >= rownum:
                    raise ValueError("HTML table rowspan overflow")
                for c in range(cid, cid + cs):
                    if c >= colnum or matrix[r][c] is not None:
                        raise ValueError("HTML table span collision")
                    if r == rid and c == cid:
                        matrix[r][c] = txt
                    elif r == rid:
                        matrix[r][c] = "<l>"
                    elif c == cid:
                        matrix[r][c] = "<t>"
                    else:
                        matrix[r][c] = "<lt>"
            cid += cs
    return [[("" if v is None else v) for v in row] for row in matrix]


def _matrix_rows_to_html(matrix: list[list[str]]) -> str:
    rownum = len(matrix)
    colnum = len(matrix[0]) if rownum else 0
    cell_dict: dict[tuple[int, int], str] = {
        (r, c): matrix[r][c] for r in range(rownum) for c in range(colnum)
    }
    out = ["<table>"]
    for rid in range(rownum):
        out.append("<tr>")
        for cid in range(colnum):
            if (rid, cid) not in cell_dict:
                continue
            text = cell_dict[(rid, cid)]
            if text in {"<l>", "<t>", "<lt>"}:
                raise ValueError("Unanchored span marker in matrix table")
            rs, cs = 1, 1
            for r in range(rid + 1, rownum):
                if cell_dict.get((r, cid)) == "<t>":
                    rs += 1
                    del cell_dict[(r, cid)]
                else:
                    break
            for c in range(cid + 1, colnum):
                if cell_dict.get((rid, c)) == "<l>":
                    cs += 1
                    del cell_dict[(rid, c)]
                else:
                    break
            for r in range(rid + 1, rid + rs):
                for c in range(cid + 1, cid + cs):
                    if cell_dict.get((r, c)) != "<lt>":
                        raise ValueError("Mismatched <lt> block in matrix table")
                    del cell_dict[(r, c)]
            attrs = ""
            if rs > 1:
                attrs += f' rowspan="{rs}"'
            if cs > 1:
                attrs += f' colspan="{cs}"'
            out.append(f"<td{attrs}>{text}</td>")
        out.append("</tr>")
    out.append("</table>")
    return "".join(out)


def ocrflux_table_html2matrix(html_table: str) -> str:
    """Exact OCRFlux `<l>/<t>/<lt>` matrix serializer (`chatdoc-com/OCRFlux/ocrflux/table_format.py`)."""
    matrix = _html_table_to_matrix_rows(html_table)
    return "<table>" + "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in matrix
    ) + "</table>"


def ocrflux_table_matrix2html(matrix_table: str) -> str:
    """Exact OCRFlux matrix -> rowspan/colspan HTML reconstruction (`ocrflux/table_format.py`)."""
    parser = _SimpleHTMLTableParser()
    parser.feed(str(matrix_table or ""))
    matrix = [[cell[0] for cell in row] for row in parser.rows]
    if not matrix or any(len(r) != len(matrix[0]) for r in matrix):
        raise ValueError("Matrix table must be non-empty with uniform columns")
    return _matrix_rows_to_html(matrix)


def merge_cross_page_html_tables(page1_html: str, page2_html: str) -> dict[str, Any]:
    """Merge multi-page HTML tables across page breaks (`OCRFlux` matrix alignment + header dedup)."""
    m1 = _html_table_to_matrix_rows(page1_html)
    m2 = _html_table_to_matrix_rows(page2_html)
    if len(m1[0]) != len(m2[0]):
        return {"merged": False, "reason": "column_count_mismatch", "merged_html": page1_html}
    header_dedup = len(m1) > 0 and len(m2) > 0 and m1[0] == m2[0]
    combined = m1 + (m2[1:] if header_dedup else m2)
    return {
        "merged": True,
        "header_deduplicated": header_dedup,
        "row_count": len(combined),
        "col_count": len(combined[0]),
        "merged_html": _matrix_rows_to_html(combined),
    }


def deepseek_ngram_repetition_guard(
    tokens: list[str] | str,
    ngram_size: int = 6,
    window_size: int = 100,
    whitelist_tokens: set[str] | None = None,
) -> dict[str, Any]:
    """Sliding-window NoRepeatNGram guard (`DeepSeek-OCR-2` `ngram_norepeat.py`) preventing VLM OCR loops."""
    seq = tokens.split() if isinstance(tokens, str) else [str(t) for t in tokens]
    n = max(2, int(ngram_size))
    w = max(n, int(window_size))
    wl = whitelist_tokens if whitelist_tokens is not None else {"|", "<td>", "</td>", "<tr>", "</tr>", "&", "\\\\"}

    seen_loops = 0
    cleaned: list[str] = []
    banned_next: set[str] = set()
    for tok in seq:
        if len(cleaned) >= n - 1 and tok not in wl:
            prefix = tuple(cleaned[-(n - 1):])
            start = max(0, len(cleaned) - w)
            end = len(cleaned) - n + 1
            banned = {
                cleaned[i + n - 1]
                for i in range(start, max(start, end))
                if tuple(cleaned[i:i + n - 1]) == prefix
            } - wl
            if tok in banned:
                seen_loops += 1
                continue
        cleaned.append(tok)

    if len(cleaned) >= n - 1:
        prefix = tuple(cleaned[-(n - 1):])
        start = max(0, len(cleaned) - w)
        end = len(cleaned) - n + 1
        banned_next = {
            cleaned[i + n - 1]
            for i in range(start, max(start, end))
            if tuple(cleaned[i:i + n - 1]) == prefix
        } - wl

    return {
        "loop_detected": seen_loops > 0,
        "removed_tokens": seen_loops,
        "banned_next_tokens": sorted(banned_next),
        "cleaned_text": " ".join(cleaned) if isinstance(tokens, str) else cleaned,
    }


CHANDRA_LAYOUT_LABELS: tuple[str, ...] = (
    "Caption", "Footnote", "Equation-Block", "List-Group", "Page-Header", "Page-Footer",
    "Image", "Section-Header", "Table", "Text", "Complex-Block", "Code-Block",
    "Form", "Table-Of-Contents", "Figure", "Chemical-Block", "Diagram", "Bibliography", "Blank-Page",
)


def build_chandra_layout_html_prompt(include_bboxes: bool = True) -> str:
    """Build exact `datalab-to/chandra` HTML/KaTeX layout extraction prompt."""
    labels_txt = "\n".join(f"- {lbl}" for lbl in CHANDRA_LAYOUT_LABELS)
    header = (
        "OCR this image to HTML, arranged as layout blocks with 0-1000 normalized `data-bbox` "
        f"and `data-label` from:\n{labels_txt}"
        if include_bboxes
        else "OCR this image to HTML."
    )
    return (
        f"{header}\n\nGuidelines:\n"
        "* Inline & block math: KaTeX-compatible LaTeX in `<math>` tags.\n"
        "* Tables: preserve exact `colspan` and `rowspan` attributes."
    )


def colpali_maxsim_inbatch(query_batch: np.ndarray, doc_batch: np.ndarray) -> np.ndarray:
    """Exact ColPali batched late-interaction MaxSim (`colpali_engine/utils/maxsim.py`)."""
    q = np.asarray(query_batch, dtype=np.float64)
    d = np.asarray(doc_batch, dtype=np.float64)
    if q.ndim != 3 or d.ndim != 3 or q.shape[2] != d.shape[2]:
        raise ValueError("Expected 3D arrays (Bq, Lq, D) and (Bd, Ld, D)")
    return np.einsum("bnd,csd->bcns", q, d).max(axis=3).sum(axis=2)


def colpali_binary_quantize_maxsim(query_vecs: np.ndarray, doc_vecs: np.ndarray) -> float:
    """1-bit binary sign-quantized MaxSim approximation (32x index compression)."""
    qb = np.where(np.asarray(query_vecs, dtype=np.float64) >= 0.0, 1.0, -1.0)
    db = np.where(np.asarray(doc_vecs, dtype=np.float64) >= 0.0, 1.0, -1.0)
    d_dim = max(1, qb.shape[1])
    return float(np.sum(np.max((qb @ db.T) / float(d_dim), axis=1)))


def omnidocbench_table_structure_fidelity(pred_html: str, ref_html: str) -> float:
    """Compute structural HTML table tag skeleton edit fidelity (`OmniDocBench` TEDS-lite)."""
    tag_re = re.compile(r"<(?:table|tr|td|th|thead|tbody)(?:[^>]*)>|</td>|</tr>|</table>|</th>", re.I)

    def _skel(h: str) -> str:
        toks = []
        for m in tag_re.findall(str(h or "")):
            low = m.lower()
            rs = re.search(r"rowspan=['\"]?(\d+)", low)
            cs = re.search(r"colspan=['\"]?(\d+)", low)
            base = re.sub(r"\s+.*", "", low.rstrip(">")) + ">"
            if rs:
                base = base[:-1] + f" r={rs.group(1)}>"
            if cs:
                base = base[:-1] + f" c={cs.group(1)}>"
            toks.append(base)
        return "".join(toks)

    return omnidocbench_normalized_edit_fidelity(_skel(pred_html), _skel(ref_html))
