#!/usr/bin/env python3
"""Tests for BDB 2027 Pass-Set Distance 3-Fold GroupKFold CV & Asymmetry Cut."""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = REPO_ROOT / "data" / "engine" / "bdb2027_cv_and_asymmetry_2026_12_03.json"
OUT_NB = REPO_ROOT / "reports" / "bdb2027" / "gse_bdb2027_pass_set_distance_notebook.ipynb"
OUT_DOC = REPO_ROOT / "docs" / "engine" / "research" / "2026-12-03" / "BDB2027-PASS-SET-DISTANCE-WRITEUP-OUTLINE-2026-12-03.md"


def test_cv_and_asymmetry_json_valid() -> None:
    assert OUT_JSON.is_file()
    doc = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    assert doc["dataset_counts"]["rookies"] == 510
    assert doc["dataset_counts"]["player_play_rows"] >= 314000
    assert doc["dataset_counts"]["combine_tracking_rows"] >= 463000

    yr = doc["cv_all_positions_by_draft_year"]
    assert yr["baseline_weights"] == [0.42, 0.36, 0.14, 0.08]
    assert len(yr["fold_selected_weights"]) == 3
    assert 0.0 <= yr["baseline_oof"]["brier"] <= 0.5
    assert 0.0 <= yr["inner_tuned_oof"]["roc_auc"] <= 1.0

    nid = doc["cv_all_positions_by_nfl_id"]
    assert len(nid["fold_selected_weights"]) == 3
    assert "naive_all_drills_vs_inj_per_1k" in doc["asymmetry_decomposition"]
    assert "symmetric_drills_only_vs_inj_per_1k" in doc["asymmetry_decomposition"]
    assert "OL" in doc["ingame_directional_play_splits"]


def test_notebook_executed_cleanly_and_outline_dual_lens() -> None:
    assert OUT_NB.is_file()
    nb = json.loads(OUT_NB.read_text(encoding="utf-8"))
    assert len(nb["cells"]) >= 8
    code_cells = [c for c in nb["cells"] if c.get("cell_type") == "code"]
    assert len(code_cells) >= 4
    for cell in code_cells:
        assert cell.get("execution_count") is not None
        assert len(cell.get("outputs") or []) >= 1
        for out in cell.get("outputs") or []:
            assert out.get("output_type") != "error"

    assert OUT_DOC.is_file()
    txt = OUT_DOC.read_text(encoding="utf-8")
    assert "GSE Verdict" in txt
    assert "GSI Verdict" in txt
    txt.encode("ascii")
