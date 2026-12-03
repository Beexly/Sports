"""Tests for GSE Dad-Test readability gate, Vale rule validation, and renderer benchmark probe."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_pdf_renderers as bpr
import dad_test_readability_gate as drg


def test_readability_gate_passes_healthy_html_and_blocks_jargon_and_hype(tmp_path: Path) -> None:
    good = tmp_path / "good_redline_briefing.html"
    good.write_text(
        """<!doctype html><html><head><style>.t{font-size:12px;}.s{font-size:11px;}</style></head>
        <body>
          <div class="t">Dallas plays at Seattle on Sunday night.</div>
          <div class="t">Both teams fight hard inside the twenty yard line.</div>
          <svg width="100" height="40"><text x="5" y="15" font-size="11">50 NFL Avg</text></svg>
          <div>Public matchup preview only. Official verified sides remain behind galaxysportsedge.com/packages.</div>
        </body></html>""",
        encoding="utf-8",
    )
    res_good = drg.inspect_briefing_html(good)
    assert res_good["passed"] is True
    assert res_good["violations"] == []
    assert res_good["min_css_font_px"] == 12.0 or res_good["min_css_font_px"] == 11.0
    assert res_good["min_svg_font_px"] == 11.0

    bad = tmp_path / "bad_redline_briefing.html"
    bad.write_text(
        """<!doctype html><html><head><style>.t{font-size:8.5px;}</style></head>
        <body>
          <div class="t">Team EPA and CPOE guarantee free money with 72.9% open-room winners.</div>
          <svg width="100" height="40"><text x="5" y="15" font-size="9">8px</text></svg>
        </body></html>""",
        encoding="utf-8",
    )
    res_bad = drg.inspect_briefing_html(bad)
    assert res_bad["passed"] is False
    assert res_bad["status"] == "RED"
    assert len(res_bad["violations"]) >= 5


def test_vale_ruleset_parses_cleanly() -> None:
    res = drg.validate_vale_ruleset(
        drg.WT / ".vale.ini",
        drg.WT / "docs" / "ops" / "vale-plain-language",
    )
    assert res["ok"] is True
    assert res["rules_validated"] == 4


def test_renderer_benchmark_probe_returns_honest_availability() -> None:
    engines = bpr.probe_local_engines()
    assert engines["playwright_python"]["installed"] is True
    assert isinstance(engines["typst"]["installed"], bool)
    assert isinstance(engines["takumi"]["installed"], bool)
    payload = json.loads(json.dumps(engines))
    assert "playwright_python" in payload
