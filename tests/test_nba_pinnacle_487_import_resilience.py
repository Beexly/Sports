#!/usr/bin/env python3
"""Regression tests pinning NBA Pinnacle 487 import resilience without pymupdf installed."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def test_nba_487_capture_and_live_feeds_import_without_pymupdf() -> None:
    code = (
        "import sys; sys.modules['pymupdf'] = None; "
        "import intelligence.nba.nba_live_feeds as nlf; "
        "import scripts.ops.capture_nba_pinnacle_closing_and_settle as cap; "
        "assert nlf.pymupdf is None; "
        "assert nlf.normalize_nba_team('Lakers') == 'LAL'; "
        "assert cap.classify_prop_priority('Player Props', 'Nikola Jokic Total Rebounds') == ('REB', 1); "
        "print('IMPORT_OK')"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"stderr={proc.stderr}"
    assert "IMPORT_OK" in proc.stdout


def test_parse_injury_report_pdf_bytes_raises_clear_error_when_pymupdf_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from intelligence.nba import nba_live_feeds

    monkeypatch.setattr(nba_live_feeds, "pymupdf", None)
    monkeypatch.setitem(sys.modules, "pymupdf", None)
    with pytest.raises(RuntimeError, match="pymupdf is required"):
        nba_live_feeds.parse_injury_report_pdf_bytes(b"%PDF-1.4")


def test_nba_487_workflow_installs_pymupdf_and_pyarrow_without_dead_env_vars() -> None:
    wf_path = REPO_ROOT / ".github" / "workflows" / "nba-pinnacle-487-paper-loop.yml"
    src = wf_path.read_text(encoding="utf-8")
    assert "pip install" in src
    assert "numpy" in src
    assert "requests" in src
    assert "pymupdf" in src
    assert "pyarrow" in src
    assert "PINNACLE_487_CAPTURE_WINDOW" not in src
    assert "PINNACLE_487_UPSERT_KEY" not in src
