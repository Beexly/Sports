"""Dark-matter inventory: statuses come from receipts and real references, never from vibes."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("dmi", REPO / "scripts/ops/build_dark_matter_inventory.py")
dmi = importlib.util.module_from_spec(_spec)
sys.modules["dmi"] = dmi
_spec.loader.exec_module(dmi)


def test_code_reference_alone_is_never_load_bearing():
    st, _ = dmi.classify("pdf:x", True, True, {})
    assert st == "UNTESTED_QUEUED"


def test_no_reference_is_orphan():
    assert dmi.classify("pdf:x", False, False, {})[0] == "ORPHAN_UNWIRED"


def test_feed_only_reference_is_queued_not_wired():
    assert dmi.classify("pdf:x", False, True, {})[0] == "UNTESTED_QUEUED"


def test_ablation_receipt_decides_load_bearing_vs_cosmetic():
    rec = {"a": {"ablation": {"ablation_l1_delta": 0.02, "_file": "r.json"}}, "b": {"ablation": {"ablation_l1_delta": 0.0, "_file": "r.json"}}}
    assert dmi.classify("a", False, False, rec)[0] == "WIRED_LOAD_BEARING_PROVEN"
    assert dmi.classify("b", True, True, rec)[0] == "WIRED_COSMETIC_ZERO_DELTA"


def test_negative_oos_receipt_wins_and_is_quarantined_not_deleted():
    rec = {"a": {"oos": {"verdict": "negative", "_file": "o.json"}, "ablation": {"ablation_l1_delta": 0.5, "_file": "r.json"}}}
    assert dmi.classify("a", True, True, rec)[0] == "TESTED_OOS_NEGATIVE_QUARANTINED"


def test_held_low_sample_status():
    assert dmi.classify("eq", True, True, {}, held=True)[0] == "HELD_LOW_SAMPLE"


def _tmp_root(tmp_path):
    (tmp_path / "data/corpus").mkdir(parents=True)
    (tmp_path / "data/nflverse").mkdir(parents=True)
    (tmp_path / "src/gse_engine").mkdir(parents=True)
    (tmp_path / "data/mind").mkdir(parents=True)
    files = [
        {"name": "Wired Book Title Alpha.pdf", "sha256": "a" * 64, "topic": "other", "est_words": 10},
        {"name": "Dusty Orphan Book Beta.pdf", "sha256": "b" * 64, "topic": "other", "est_words": 10},
        {"name": "Dusty Orphan Book Beta copy.pdf", "sha256": "b" * 64, "topic": "other", "est_words": 10},
    ]
    (tmp_path / "data/corpus/downloads_pdf_manifest.json").write_text(
        json.dumps({"n_pdfs": 3, "n_unique": 2, "est_total_words": 30, "files": files}), encoding="utf-8")
    (tmp_path / "src/gse_engine/uses.py").write_text('# see "Wired Book Title Alpha" and ngs_receiving_2025\n', encoding="utf-8")
    (tmp_path / "data/nflverse/ngs_receiving_2025.csv").write_text("a\n", encoding="utf-8")
    (tmp_path / "data/nflverse/never_used_dataset_zzz.csv").write_text("a\n", encoding="utf-8")
    (tmp_path / "data/mind/equation_inventory_v2.json").write_text(
        json.dumps({"total_equations": 10, "active_above_min_sample": 8, "held_below_min_sample": 2}), encoding="utf-8")
    return tmp_path


def test_scan_end_to_end_on_synthetic_tree(tmp_path):
    inv = dmi.scan(_tmp_root(tmp_path))
    by = {a["asset_id"]: a for a in inv["assets"]}
    assert len([a for a in inv["assets"] if a["kind"] == "pdf"]) == 2  # duplicate sha collapsed
    assert by["pdf:" + "a" * 12]["status"] == "UNTESTED_QUEUED"
    assert by["pdf:" + "b" * 12]["status"] == "ORPHAN_UNWIRED"
    assert by["dataset:ngs_receiving_2025.csv"]["status"] == "UNTESTED_QUEUED"
    assert by["dataset:never_used_dataset_zzz.csv"]["status"] == "ORPHAN_UNWIRED"
    assert inv["equations"]["status_counts"] == {"HELD_LOW_SAMPLE": 2, "UNTESTED_QUEUED": 8}
    assert sum(inv["asset_counts"].values()) == inv["total_assets"]
    assert inv["asset_counts"]["WIRED_LOAD_BEARING_PROVEN"] == 0  # no receipts => nothing claimed proven


def test_receipt_file_promotes_asset(tmp_path):
    root = _tmp_root(tmp_path)
    (root / "data/ops/receipts/ablation").mkdir(parents=True)
    (root / "data/ops/receipts/ablation/r.json").write_text(
        json.dumps({"asset_id": "dataset:ngs_receiving_2025.csv", "ablation_l1_delta": 0.013}), encoding="utf-8")
    inv = dmi.scan(root)
    st = {a["asset_id"]: a["status"] for a in inv["assets"]}["dataset:ngs_receiving_2025.csv"]
    assert st == "WIRED_LOAD_BEARING_PROVEN"


def test_main_writes_json_and_markdown(tmp_path):
    root = _tmp_root(tmp_path)
    assert dmi.main(["--root", str(root), "--date", "2026-12-01"]) == 0
    assert json.loads((root / "data/ops/dark_matter_inventory_2026.json").read_text(encoding="utf-8"))["schema"] == "gse_dark_matter_inventory_v1"
    assert "Counts by status" in (root / "docs/engine/research/2026-12-01/DARK_MATTER_INVENTORY.md").read_text(encoding="utf-8")
