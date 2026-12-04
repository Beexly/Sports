#!/usr/bin/env python3
"""Tests for Field 4 Dual-Lens research sweep & API probe compliance."""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_LOG = REPO_ROOT / "data" / "engine" / "overnight_api_probe_log_2026_12_03.json"
OUT_DOC = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-12-03" / "DUAL-LENS-OVERNIGHT-RESEARCH-SWEEP-2026-12-03.md"
OUT_FEED = REPO_ROOT / "brain" / "feeds" / "2026-12-03" / "overnight_dual_lens_research_2026_12_03.jsonl"


def test_dual_lens_sweep_outputs_and_compliance() -> None:
    assert OUT_LOG.is_file()
    log = json.loads(OUT_LOG.read_text(encoding="utf-8"))
    probes = log["source_probes"]
    assert probes["core"]["status"] == "BLOCKED"
    assert "semantic_scholar" in probes
    assert "europe_pmc" in probes
    assert "openaire" in probes
    assert "arxiv" in probes
    assert "backbone_nflverse" in probes
    assert "backbone_espn_nfl" in probes
    assert "backbone_draftkings_espn" in probes
    assert "backbone_sleeper_state" in probes
    assert log["dossier_count"] >= 18
    for d in log["dossiers"]:
        assert d["gse_verdict"] in ("TEST", "LEARN-ONLY")
        assert d["gsi_verdict"] in ("TEST", "LEARN-ONLY")

    assert OUT_DOC.is_file()
    assert OUT_FEED.is_file()
    OUT_DOC.read_text(encoding="utf-8").encode("ascii")
