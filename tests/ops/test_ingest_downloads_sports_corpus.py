"""Tests for Downloads corpus extractor, OFFENSIVE_KB quarantine, Brand Firewall, and 7-bit ASCII audit."""

from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts" / "ops"))
import ingest_downloads_sports_corpus_2026_12_02 as ingest  # noqa: E402


def test_quarantine_and_brand_firewall() -> None:
    assert ingest.is_quarantined_filename("OFFENSIVE_KB (2).md") is True
    assert ingest.is_quarantined_filename("Sharp Sports Betting PDF.pdf") is False

    dirty = "Test Lumera and Charcuterie Chick plus Etsy Store"
    cleaned = ingest.sanitize_brand_firewall(dirty)
    assert "lumera" not in cleaned.lower()
    assert "charcuterie" not in cleaned.lower()
    assert "etsy" not in cleaned.lower()


def test_generated_feed_and_report_invariants() -> None:
    root = pathlib.Path(__file__).resolve().parents[2]
    jsonl_path = root / "brain" / "feeds" / "2026-12-02" / "downloads_sports_analytics_ml_corpus_2026_12_02.jsonl"
    report_path = (
        root / "docs" / "engine" / "research" / "2026-12-02" / "DOWNLOADS-CORPUS-AND-RED-TEAM-AUDIT-2026-12-02.md"
    )
    assert jsonl_path.exists()
    assert report_path.exists()

    report_txt = report_path.read_text(encoding="utf-8")
    assert all(ord(c) < 128 for c in report_txt), "Dossier must be strict 7-bit ASCII"
    assert not ingest.FORBIDDEN_BRAND_RE.search(report_txt)

    rows = [json.loads(line) for line in jsonl_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) >= 40
    summary = rows[-1]
    assert summary["record_type"] == "corpus_batch_summary"
    assert summary["quarantined_files"][0]["source_file"] == "OFFENSIVE_KB (2).md"
    for row in rows[:-1]:
        assert row["never_touch_mind_jsonl"] is True
        assert row["zero_bookmaker_anchoring_compliant"] is True
        assert not ingest.is_quarantined_filename(row["source_file"])
        assert not ingest.FORBIDDEN_BRAND_RE.search(json.dumps(row))
