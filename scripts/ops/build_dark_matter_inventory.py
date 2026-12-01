#!/usr/bin/env python3
"""PROC-08: mechanical Dark-Matter inventory (books/PDFs, datasets, charting tables, equations, papers).

Every asset gets exactly one of six statuses. The scanner never *claims* a wiring result it cannot prove:

  WIRED_LOAD_BEARING_PROVEN     only from an ablation receipt with ablation_l1_delta > 0
  WIRED_COSMETIC_ZERO_DELTA     only from an ablation receipt with ablation_l1_delta == 0
  TESTED_OOS_NEGATIVE_QUARANTINED  only from an OOS receipt with verdict == "negative"
  HELD_LOW_SAMPLE               equation family held below its min sample (equation_inventory_v2)
  UNTESTED_QUEUED               referenced by code or a mind feed but no receipt: "UNTESTED -- QUEUED FOR EVALUATION"
  ORPHAN_UNWIRED                no reference anywhere in code, feeds, or mind artifacts

Receipts live in data/ops/receipts/{ablation,oos}/*.json as {"asset_id": str, ...}. A code reference is
NOT proof of load-bearing: only a receipt is.

    python scripts/ops/build_dark_matter_inventory.py            # writes data/ops/dark_matter_inventory_2026.json + docs md
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
STATUSES = ["WIRED_LOAD_BEARING_PROVEN", "WIRED_COSMETIC_ZERO_DELTA", "HELD_LOW_SAMPLE",
            "ORPHAN_UNWIRED", "UNTESTED_QUEUED", "TESTED_OOS_NEGATIVE_QUARANTINED"]
CODE_DIRS = ["scripts", "src", "intelligence", "packages", "apps/web/lib"]
CODE_EXT = {".py", ".ts", ".tsx", ".mjs", ".cjs"}
MIND_DIRS = ["data/mind", "data/corpus", "docs/engine/research", "docs/data-sources"]
SKIP_FILES = {"downloads_pdf_manifest.json", "pdf_fulltext_manifest.json", "dark_matter_inventory_2026.json",
              "complete_458_book_registry.json", "book_domain_crosswalk_2026.json", "gdrive_folder_file_id_map_2026_11_10.json"}
MAX_BYTES = 2_000_000
EXCLUDE_PARTS = {"node_modules", "__pycache__", "pdf_fulltext", "pdf_digests", "pdfs", "full-tables"}
STAGE_DIRS = ["src/gse_engine", "intelligence"]
STAGE_FILES = ["scripts/ops/gse_connected_game_workflow.py"]
_DELETE = bytes(i for i in range(256) if not (48 <= i <= 57 or 97 <= i <= 122))



def _blob(dirs: list[str], exts: set[str] | None, root: Path) -> str:
    parts: list[str] = []
    for d in dirs:
        base = root / d
        if not base.is_dir():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or EXCLUDE_PARTS & set(p.parts) or p.name in SKIP_FILES:
                continue
            if exts is not None and p.suffix not in exts:
                continue
            if exts is None and p.suffix not in {".json", ".jsonl", ".md", ".txt", ".csv"}:
                continue
            try:
                if p.stat().st_size > MAX_BYTES:
                    continue
                parts.append(p.read_text(encoding="utf-8", errors="ignore").lower())
            except OSError:
                continue
    return "\n".join(parts)


def load_receipts(root: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for kind in ("ablation", "oos"):
        d = root / "data/ops/receipts" / kind
        if d.is_dir():
            for f in sorted(d.glob("*.json")):
                doc = json.loads(f.read_text(encoding="utf-8"))
                for r in (doc if isinstance(doc, list) else [doc]):
                    out.setdefault(str(r["asset_id"]), {})[kind] = {**r, "_file": f.name}
    return out


def classify(asset_id: str, code_ref: bool, feed_ref: bool, receipts: dict[str, dict[str, Any]], held: bool = False) -> tuple[str, str]:
    rec = receipts.get(asset_id, {})
    if "oos" in rec and str(rec["oos"].get("verdict")) == "negative":
        return "TESTED_OOS_NEGATIVE_QUARANTINED", f"oos receipt {rec['oos']['_file']}"
    if "ablation" in rec:
        delta = float(rec["ablation"].get("ablation_l1_delta", 0.0))
        return ("WIRED_LOAD_BEARING_PROVEN" if delta > 0 else "WIRED_COSMETIC_ZERO_DELTA"), f"ablation receipt {rec['ablation']['_file']} delta={delta}"
    if held:
        return "HELD_LOW_SAMPLE", "below min sample in equation_inventory_v2"
    if code_ref:
        return "UNTESTED_QUEUED", "referenced by code; no ablation/OOS receipt"
    if feed_ref:
        return "UNTESTED_QUEUED", "referenced by mind/corpus artifacts only; not code-consumed"
    return "ORPHAN_UNWIRED", "no reference in code, feeds, or mind artifacts"


def _key(stem: str) -> str | None:
    k = re.sub(r"[^a-z0-9]+", "", stem.lower())
    return k if len(k) >= 8 else None


def _squash(s: str) -> str:
    return s.lower().encode("ascii", "ignore").translate(None, _DELETE).decode("ascii")


def scan(root: Path = ROOT, pdf_manifest: Path | None = None) -> dict[str, Any]:
    receipts = load_receipts(root)
    code = _squash(_blob(CODE_DIRS, CODE_EXT, root))
    mind = _squash(_blob(MIND_DIRS, None, root))
    stage = _squash(_blob(STAGE_DIRS, CODE_EXT, root) + chr(10) + chr(10).join(
        (root / f).read_text(encoding="utf-8", errors="ignore").lower() for f in STAGE_FILES if (root / f).is_file()))
    assets: list[dict[str, Any]] = []

    # 1. PDFs / books (335 unique of 368 per downloads manifest)
    pm = pdf_manifest or (root / "data/corpus/downloads_pdf_manifest.json")
    pdf_summary: dict[str, Any] = {}
    if pm.is_file():
        man = json.loads(pm.read_text(encoding="utf-8"))
        seen: set[str] = set()
        for f in man["files"]:
            if f["sha256"] in seen:
                continue
            seen.add(f["sha256"])
            stem = Path(f["name"]).stem
            k = _key(stem)
            code_ref = bool(k and k in code) or f["sha256"][:12] in code
            feed_ref = bool(k and k in mind) or f["sha256"][:12] in mind
            aid = f"pdf:{f['sha256'][:12]}"
            st, why = classify(aid, code_ref, feed_ref, receipts)
            assets.append({"asset_id": aid, "kind": "pdf", "name": f["name"], "topic": f.get("topic"),
                           "est_words": f.get("est_words"), "status": st, "evidence": why})
        pdf_summary = {"n_pdfs": man["n_pdfs"], "n_unique": man["n_unique"], "est_total_words": man["est_total_words"]}

    # 2. nflverse datasets
    nd = root / "data/nflverse"
    if nd.is_dir():
        for p in sorted(nd.iterdir()):
            stem = p.stem if p.is_file() else p.name
            k = _key(stem) or _squash(stem)
            stage_ref = bool(k and k in stage)
            aid = f"dataset:{p.name}"
            st, why = classify(aid, stage_ref, False, receipts)
            if st == "ORPHAN_UNWIRED":
                why = "never referenced by Stage 0-4 code (src/gse_engine, intelligence, connected workflow)"
                if k and k in code:
                    why += "; referenced only by auxiliary scripts/packages"
            assets.append({"asset_id": aid, "kind": "dataset", "name": p.name, "status": st, "evidence": why})

    # 3. charting / social full-table CSVs
    for p in sorted(root.glob("docs/**/full-tables/*.csv")):
        k = _key(p.stem)
        code_ref = bool(k and k in code)
        feed_ref = bool(k and k in mind)
        aid = f"charting:{p.relative_to(root).as_posix()}"
        st, why = classify(aid, code_ref, feed_ref, receipts)
        assets.append({"asset_id": aid, "kind": "charting_table", "name": p.name, "status": st, "evidence": why})

    # 4. equations (aggregate: 21,419 template-quarantined legacy registry; see audit)
    eq: dict[str, Any] = {}
    inv = root / "data/mind/equation_inventory_v2.json"
    if inv.is_file():
        d = json.loads(inv.read_text(encoding="utf-8"))
        held = int(d.get("held_below_min_sample", 0))
        active = int(d.get("active_above_min_sample", 0))
        eq = {"total_equations": d.get("total_equations"), "active_above_min_sample": active, "held_below_min_sample": held,
              "status_counts": {"HELD_LOW_SAMPLE": held, "UNTESTED_QUEUED": active},
              "note": "legacy 21,419 rows are TEMPLATE_QUARANTINED_EVIDENCE (data/mind/legacy_21419_template_quarantine_audit_2026_11_10.json); "
                      "none is WIRED_LOAD_BEARING_PROVEN without an ablation receipt"}

    counts = Counter(a["status"] for a in assets)
    by_kind: dict[str, Counter] = {}
    for a in assets:
        by_kind.setdefault(a["kind"], Counter())[a["status"]] += 1
    return {
        "schema": "gse_dark_matter_inventory_v1",
        "statuses": STATUSES,
        "receipts_found": sum(len(v) for v in receipts.values()),
        "asset_counts": {s: counts.get(s, 0) for s in STATUSES},
        "total_assets": len(assets),
        "by_kind": {k: {s: v.get(s, 0) for s in STATUSES} for k, v in by_kind.items()},
        "pdf_summary": pdf_summary,
        "equations": eq,
        "assets": assets,
    }


def render_md(inv: dict[str, Any]) -> str:
    L = ["# Dark-Matter Inventory", "",
         "Generated by `scripts/ops/build_dark_matter_inventory.py`. Machine-readable: `data/ops/dark_matter_inventory_2026.json`.",
         "A code reference is not proof. Only an ablation/OOS receipt under `data/ops/receipts/` moves an asset out of",
         "`UNTESTED_QUEUED` / `ORPHAN_UNWIRED`.", "", f"Total assets scanned: {inv['total_assets']} | receipts found: {inv['receipts_found']}", "",
         "## Counts by status", ""]
    L += [f"- {s}: {inv['asset_counts'][s]}" for s in inv["statuses"]]
    L += ["", "## By kind", ""]
    for k, v in inv["by_kind"].items():
        L.append(f"- {k}: " + ", ".join(f"{s}={n}" for s, n in v.items() if n))
    if inv["pdf_summary"]:
        L += ["", "## PDFs", "", json.dumps(inv["pdf_summary"])]
    if inv["equations"]:
        L += ["", "## Equations", "", json.dumps(inv["equations"], indent=2)]
    return chr(10).join(L) + chr(10)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--date", default="2026-12-01")
    a = ap.parse_args(argv)
    root = Path(a.root)
    inv = scan(root)
    out = root / "data/ops/dark_matter_inventory_2026.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(inv, indent=1) + chr(10), encoding="utf-8")
    md = root / "docs/engine/research" / a.date / "DARK_MATTER_INVENTORY.md"
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text(render_md(inv), encoding="utf-8")
    print(json.dumps({"total_assets": inv["total_assets"], **inv["asset_counts"], "by_kind": {k: sum(v.values()) for k, v in inv["by_kind"].items()}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
