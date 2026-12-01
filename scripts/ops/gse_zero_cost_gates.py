#!/usr/bin/env python3
"""Three $0, deterministic gates (no model call). Each is fail-closed and returns a structured verdict.

  paid_pick_leak_guard(text_or_json)  public copy must not leak official tickets, unit sizing, % confidence, voided ledgers,
                                      or sportsbook-affiliate links. Covers the same ground a Valen single-pass check would,
                                      with explicit rule ids so every block is explainable.
  real_footage_qa_gate(video, manifest)  provenance gate for @GalaxySportsHQ media. It does NOT detect synthetic pixels
                                      (nothing deterministic can). It requires a sidecar manifest with an allowed source kind,
                                      a matching sha256, and rejects files whose container/stream metadata names a known
                                      generator. No manifest => blocked.
  parlay_mri_slip_bbox_crop(image)    segments a bet-slip screenshot into per-leg row boxes (horizontal-projection on edges)
                                      and returns/crops them before OCR.

A Valen-Decision backend can be plugged in later by calling these first and only escalating ambiguous cases;
that backend is NOT stood up here (no GPU on host, ~21 GB ONNX repo, custom runtime).
CLI:  python scripts/ops/gse_zero_cost_gates.py leak <file>|footage <video> <manifest.json>|slip <image> [--out DIR]
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ----------------------------------------------------------------------------- paid_pick_leak_guard
VOIDED_LEDGERS = ("62-23-1", "16-5", "31-11", "14-6")
PICK_WORDS = r"(?:official|lock|best bet|play|pick|bet|take|hammer|ticket|wager|sgp|parlay)"
SIDE_LINE = r"(?:[A-Z]{2,4}\s?[+-]\d{1,2}(?:\.\d)?|(?:over|under|o|u)\s?\d{2,3}(?:\.\d)?|[A-Z]{2,4}\s?ML)"
RULES = [
    ("LEAK-01-official-ticket", re.compile(rf"{PICK_WORDS}[^\n]{{0,40}}{SIDE_LINE}|{SIDE_LINE}[^\n]{{0,40}}{PICK_WORDS}", re.I)),
    ("LEAK-02-unit-sizing", re.compile(r"\b\d+(?:\.\d+)?\s?(?:u|units?)\b(?=[^\w]|$)", re.I)),
    ("LEAK-03-confidence-percent", re.compile(r"confidence[^\n]{0,20}\d{1,3}\s?%|\b\d{1,3}\s?%\s?(?:confidence|confident|sure|certain)", re.I)),
    ("LEAK-04-staking-math", re.compile(r"\bkelly\b|\bstake\b[^\n]{0,15}\$?\d|\bbankroll\b", re.I)),
    ("LEAK-05-affiliate-link", re.compile(r"https?://[^\s\"')>]*(?:draftkings|fanduel|betmgm|caesars)[^\s\"')>]*", re.I)),
]
PAID_KEYS = {"official_plays", "official_tickets", "ticket", "tickets", "stake_units", "units", "kelly_fraction", "sgp_legs", "official_ledger"}


@dataclass
class Verdict:
    ok: bool
    findings: list = field(default_factory=list)
    detail: dict = field(default_factory=dict)

    def as_dict(self):
        return {"ok": self.ok, "findings": self.findings, **self.detail}


def _walk_json(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield f"{path}.{k}", k, v
            yield from _walk_json(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _walk_json(v, f"{path}[{i}]")


def paid_pick_leak_guard(payload) -> Verdict:
    """payload: str (public HTML/MD/text) or JSON-able (public API payload). Block on any finding."""
    findings = []
    if isinstance(payload, (dict, list)):
        for p, k, v in _walk_json(payload):
            if str(k).lower() in PAID_KEYS and v not in (None, [], {}, "", 0, False):
                findings.append({"rule": "LEAK-06-paid-key-in-public-payload", "where": p})
        text = json.dumps(payload, ensure_ascii=False)
    else:
        text = str(payload)
    for rid, rx in RULES:
        for m in rx.finditer(text):
            findings.append({"rule": rid, "at": m.start(), "excerpt": re.sub(r"\s+", " ", m.group(0))[:60]})
    for v in VOIDED_LEDGERS:
        for m in re.finditer(rf"(?<![\d-]){re.escape(v)}(?![\d-])", text):
            findings.append({"rule": "LEAK-07-voided-ledger", "at": m.start(), "excerpt": v})
    return Verdict(ok=not findings, findings=findings)


# ----------------------------------------------------------------------------- real_footage_qa_gate
ALLOWED_SOURCES = {"nfl_broadcast_licensed", "nfl_all22_licensed", "own_capture", "bdb_tracking_render", "partner_licensed"}
GENERATOR_MARKERS = ("sora", "runway", "gen-2", "gen-3", "pika", "kling", "veo", "luma", "dream machine", "wava", "hailuo",
                     "minimax", "stable video", "svd", "animatediff", "synthesia", "heygen", "d-id", "ai generated", "ai-generated",
                     "c2pa.ai", "trainedalgorithmicmedia", "compositewithtrainedalgorithmicmedia")


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _ffprobe_tags(p: Path) -> str:
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(p)],
                           capture_output=True, text=True, timeout=60)
        return r.stdout.lower() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def real_footage_qa_gate(media: str | Path, manifest: str | Path | dict | None) -> Verdict:
    media = Path(media)
    f = []
    if not media.is_file():
        return Verdict(False, [{"rule": "FOOT-00-missing-media", "path": str(media)}])
    if manifest is None:
        return Verdict(False, [{"rule": "FOOT-01-no-manifest", "note": "fail-closed: provenance manifest required"}])
    m = manifest if isinstance(manifest, dict) else json.loads(Path(manifest).read_text(encoding="utf-8"))
    if m.get("source_kind") not in ALLOWED_SOURCES:
        f.append({"rule": "FOOT-02-source-kind-not-allowed", "got": m.get("source_kind")})
    if not (m.get("source_ref") or "").strip():
        f.append({"rule": "FOOT-03-no-source-ref"})
    if str(m.get("sha256", "")).lower() != _sha256(media):
        f.append({"rule": "FOOT-04-sha256-mismatch"})
    if m.get("synthetic") not in (False,):
        f.append({"rule": "FOOT-05-synthetic-flag-not-explicit-false", "got": m.get("synthetic")})
    blob = _ffprobe_tags(media) + " " + json.dumps(m).lower()
    for g in GENERATOR_MARKERS:
        if re.search(rf"(?<![a-z0-9]){re.escape(g)}(?![a-z0-9])", blob):
            f.append({"rule": "FOOT-06-generator-marker", "marker": g})
    return Verdict(not f, f, {"sha256": _sha256(media)})


# ----------------------------------------------------------------------------- parlay_mri_slip_bbox_crop
def _runs(mask):
    runs, start = [], None
    for y, v in enumerate(mask):
        if v and start is None:
            start = y
        if (not v) and start is not None:
            runs.append((start, y - 1)); start = None
    if start is not None:
        runs.append((start, len(mask) - 1))
    return runs


def parlay_mri_slip_bbox_crop(image_path: str | Path, out_dir: str | Path | None = None, min_row_h: int = 36) -> dict:
    """Return per-leg row bboxes (x, y, w, h) for a bet-slip screenshot; optionally write crops.
    Primary method: long horizontal lines (card borders / dividers, >= 60 percent of width) delimit rows; a row is the span
    between consecutive line runs, kept if tall enough and containing text energy. Fallback (no lines found): large-gutter
    bands of edge energy. Layout heuristic: verify on real slips before trusting n_legs."""
    import cv2
    import numpy as np
    img = cv2.imdecode(np.fromfile(str(image_path), dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"cannot read image: {image_path}")
    H, W = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), 50, 150)
    bg = int(np.median(gray))
    fg = (np.abs(gray.astype(int) - bg) > 40).astype(np.uint8)
    longk = cv2.getStructuringElement(cv2.MORPH_RECT, (max(20, int(0.6 * W)), 1))
    lines = cv2.morphologyEx(fg, cv2.MORPH_OPEN, longk)
    line_runs = _runs(lines.sum(axis=1) > 0)
    spans = []
    if len(line_runs) >= 2:
        for (a0, a1), (b0, b1) in zip(line_runs[:-1], line_runs[1:]):
            y0, y1 = a1 + 1, b0 - 1
            if y1 - y0 >= min_row_h and (y1 - y0) <= 0.6 * H and edges[y0:y1 + 1].sum() / 255.0 > 20:
                spans.append((y0, y1))
    if not spans:  # fallback: gutter bands
        prof = np.convolve(edges.sum(axis=1).astype(float) / 255.0, np.ones(5) / 5, mode="same")
        bands = _runs(prof > max(2.0, 0.08 * prof.max()))
        gutter, merged = max(14, int(0.03 * H)), []
        for bnd in bands:
            if merged and bnd[0] - merged[-1][1] <= gutter:
                merged[-1] = (merged[-1][0], bnd[1])
            else:
                merged.append(bnd)
        spans = [(y0, y1) for y0, y1 in merged if y1 - y0 >= min_row_h]
    boxes = []
    for y0, y1 in spans:
        cols = np.where(edges[y0:y1 + 1].sum(axis=0) > 0)[0]
        x0, x1 = (int(cols.min()), int(cols.max())) if len(cols) else (0, W - 1)
        pad = 4
        bx, by = max(0, x0 - pad), max(0, y0 - pad)
        boxes.append((bx, by, min(W, x1 + pad) - bx, min(H, y1 + pad) - by))
    crops = []
    if out_dir:
        out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
        for i, (x, y, w, h) in enumerate(boxes, 1):
            pth = out / f"leg_{i:02d}.png"
            cv2.imencode(".png", img[y:y + h, x:x + w])[1].tofile(str(pth)); crops.append(str(pth))
    return {"image": str(image_path), "size": [W, H], "n_legs": len(boxes), "boxes_xywh": boxes, "crops": crops,
            "note": "layout heuristic; verify on real slips before trusting n_legs"}


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    if len(a) < 2:
        print(__doc__); return 64
    if a[0] == "leak":
        p = Path(a[1]); t = p.read_text(encoding="utf-8", errors="replace")
        v = paid_pick_leak_guard(json.loads(t) if p.suffix == ".json" else t)
    elif a[0] == "footage" and len(a) >= 3:
        v = real_footage_qa_gate(a[1], a[2])
    elif a[0] == "slip":
        out = a[a.index("--out") + 1] if "--out" in a else None
        r = parlay_mri_slip_bbox_crop(a[1], out); print(json.dumps(r, indent=2)); return 0 if r["n_legs"] else 1
    else:
        print(__doc__); return 64
    print(json.dumps(v.as_dict(), indent=2)); return 0 if v.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
