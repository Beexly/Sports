"""Tests for SEO crawl distribution hub and GSE surface quality audit CSV (gse_quality.csv)."""
from __future__ import annotations

import csv
from pathlib import Path

from scripts.ops.build_gse_surface_quality_audit import build_gse_surface_quality_audit


def test_gse_surface_quality_audit_and_link_targets() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    rows = build_gse_surface_quality_audit(repo_root)
    assert len(rows) >= 15

    home = next(r for r in rows if r["route"] == "/")
    assert 30 <= int(home["internal_link_count"]) <= 65
    assert int(home["jargon_violations"]) == 0
    assert int(home["paywall_leak_violations"]) == 0
    assert int(home["fenced_route_leaks"]) == 0
    assert int(home["quality_score_100"]) >= 90

    csv_path = repo_root / "data" / "audits" / "gse_quality.csv"
    assert csv_path.is_file()
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        parsed = list(csv.DictReader(fh))
    assert len(parsed) == len(rows)
