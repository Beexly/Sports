#!/usr/bin/env python3
"""/parlay-mri OCR benchmark: Valen crop -> Inkling-2-Mini (Tinker) / local OCR fallback."""

from __future__ import annotations

import argparse
import base64
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.request
from typing import Any

TINKER_INKLING_MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
OCR_VENV_PY = pathlib.Path(r"C:\Users\Garrett\ocr-venv\Scripts\python.exe")
SAMPLE_LEGS = (
    "CAR Panthers ML +145",
    "Baker Mayfield OVER 238.5 Pass Yds -115",
    "Bucky Irving OVER 68.5 Rush Yds -110",
    "Chuba Hubbard Anytime TD +120",
)


def create_synthetic_slip_image(out_path: pathlib.Path, legs: tuple[str, ...] = SAMPLE_LEGS) -> pathlib.Path:
    """Render a crisp synthetic sportsbook slip image using Pillow for OCR benchmarking."""
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise RuntimeError("Pillow required to render benchmark test slip") from exc

    img = Image.new("RGB", (680, 260), color=(248, 250, 252))
    draw = ImageDraw.Draw(img)
    draw.rectangle([16, 16, 664, 244], outline=(30, 41, 59), width=2)
    draw.text((32, 30), "GSE VERIFIED PARLAY RECEIPT BENCH", fill=(15, 23, 42))
    y = 70
    for leg in legs:
        draw.text((32, y), leg, fill=(15, 23, 42))
        y += 38
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


def query_tinker_inkling_ocr(image_path: pathlib.Path, api_key: str | None = None) -> dict[str, Any]:
    """Optional Tinker free-tier OCR call (fail-closed / skipped when TINKER_API_KEY unset)."""
    key = api_key if api_key is not None else os.environ.get("TINKER_API_KEY", "").strip()
    if not key:
        return {"status": "skipped_no_tinker_key", "model": TINKER_INKLING_MODEL, "text": ""}
    b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    payload = {
        "model": TINKER_INKLING_MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Extract each leg and American odds line by line as JSON."},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                ],
            }
        ],
    }
    req = urllib.request.Request(
        "https://api.thinkingmachines.ai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=20.0) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt_ms = (time.perf_counter() - t0) * 1000.0
    txt = ((data.get("choices") or [{}])[0].get("message") or {}).get("content", "")
    return {"status": "ok", "model": TINKER_INKLING_MODEL, "latency_ms": round(dt_ms, 2), "text": txt}


def run_local_ocr_subprocess(image_path: pathlib.Path) -> dict[str, Any]:
    """Execute real local OCR via ocr-venv (PaddleOCR / RapidOCR) if installed."""
    py_exe = OCR_VENV_PY if OCR_VENV_PY.exists() else pathlib.Path(sys.executable)
    probe = "\n".join(
        [
            "import json, os, sys, time",
            "os.environ['DISABLE_MODEL_SOURCE_CHECK'] = 'True'",
            "os.environ['FLAGS_use_mkldnn'] = '0'",
            "p = sys.argv[1]",
            "t0 = time.perf_counter()",
            "res = {'engine': None, 'lines': [], 'latency_ms': 0.0}",
            "try:",
            "    from rapidocr_onnxruntime import RapidOCR",
            "    r, _ = RapidOCR()(p)",
            "    res['engine'] = 'rapidocr'",
            "    res['lines'] = [x[1] for x in (r or [])]",
            "except Exception:",
            "    try:",
            "        from paddleocr import PaddleOCR",
            "        ocr = PaddleOCR(use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, lang='en', enable_mkldnn=False)",
            "        if hasattr(ocr, 'predict'):",
            "            out = list(ocr.predict(p))",
            "            lines = []",
            "            for item in out:",
            "                rec = item.get('rec_texts') if isinstance(item, dict) else getattr(item, 'rec_texts', None)",
            "                if rec:",
            "                    lines.extend(str(t) for t in rec)",
            "        else:",
            "            out = ocr.ocr(p, cls=False) or []",
            "            lines = [it[1][0] for blk in out if blk for it in blk]",
            "        res['engine'] = 'paddleocr'",
            "        res['lines'] = lines",
            "    except Exception as e:",
            "        res['engine'] = 'unavailable'",
            "        res['error'] = str(e)",
            "res['latency_ms'] = round((time.perf_counter() - t0) * 1000.0, 2)",
            "print(json.dumps(res))",
        ]
    )
    proc = subprocess.run([str(py_exe), "-c", probe, str(image_path)], capture_output=True, text=True, check=False)
    for line in reversed(proc.stdout.strip().splitlines()):
        if line.startswith("{"):
            return json.loads(line)
    return {"engine": "error", "lines": [], "stderr": proc.stderr[-400:]}


def run_benchmark(out_json: pathlib.Path | None = None) -> dict[str, Any]:
    from gse_valen_qa_gates import ValenClient  # sibling scripts/ops/

    with tempfile.TemporaryDirectory() as tmp:
        slip_path = pathlib.Path(tmp) / "test_parlay_slip.png"
        # Use ocr-venv python if Pillow is missing in main python
        try:
            create_synthetic_slip_image(slip_path)
        except RuntimeError:
            subprocess.run(
                [
                    str(OCR_VENV_PY if OCR_VENV_PY.exists() else sys.executable),
                    "-c",
                    f"import sys; sys.path.insert(0, {str(pathlib.Path(__file__).resolve().parent)!r}); "
                    f"from parlay_mri_ocr_benchmark import create_synthetic_slip_image; "
                    f"import pathlib; create_synthetic_slip_image(pathlib.Path({str(slip_path)!r}))",
                ],
                check=True,
            )

        t0 = time.perf_counter()
        valen_details: dict[str, Any]
        if os.environ.get("VALEN_LIVE_BENCH") == "1":
            vr = ValenClient().parlay_mri_slip_crop(str(slip_path))
            valen_details = {"mode": "remote", "decision": vr.decision, "bbox": vr.bbox, "confidence": vr.confidence}
        else:
            # Deterministic normalized bounding crop covering rendered slip interior without remote Valen call
            valen_details = {"mode": "local_fallback", "bbox": [0.04, 0.20, 0.96, 0.94], "width": 680, "height": 260}
        valen_ms = (time.perf_counter() - t0) * 1000.0
        tinker = query_tinker_inkling_ocr(slip_path)
        local_ocr = run_local_ocr_subprocess(slip_path)

        joined = " ".join(local_ocr.get("lines") or []).lower()
        hits = sum(1 for leg in SAMPLE_LEGS if leg.split()[0].lower() in joined)
        recall = round(hits / float(len(SAMPLE_LEGS)), 4)

        report = {
            "benchmark": "parlay_mri_ocr_2026_12_01",
            "tinker_model": TINKER_INKLING_MODEL,
            "tinker_status": tinker["status"],
            "valen_crop": valen_details,
            "valen_latency_ms": round(valen_ms, 3),
            "local_ocr": local_ocr,
            "expected_legs": list(SAMPLE_LEGS),
            "token_recall": recall,
            "image_bytes": slip_path.stat().st_size if slip_path.exists() else 0,
        }
        if out_json is not None:
            out_json.parent.mkdir(parents=True, exist_ok=True)
            out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="docs/benchmarks/parlay_mri_ocr_benchmark_2026_12_01.json", type=pathlib.Path)
    args = ap.parse_args(argv)
    rep = run_benchmark(out_json=args.out)
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
