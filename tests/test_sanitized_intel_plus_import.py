"""Tests for sanitized intel/2026-11-27-plus import and Rule 97 cookie/journal hygiene gate."""
from __future__ import annotations

from pathlib import Path

from scripts.ops.import_sanitized_intel_plus_2026_11_27 import is_allowed_intel_blob
from scripts.ops.run_pregame_consistency_gate import scan_repo_hygiene_violations


def test_inv08_blocks_cookie_and_sqlite_journal_artifacts(tmp_path: Path) -> None:
    assert is_allowed_intel_blob("engines/ud_cookies.txt", 1521) is False
    assert is_allowed_intel_blob("engines/tape.db-journal", 8720) is False
    assert is_allowed_intel_blob("engines/tape.db-wal", 4096) is False
    assert is_allowed_intel_blob("engines/ladders.db", 18_997_248) is False
    assert is_allowed_intel_blob("engines/odds.db", 8_220_672) is False
    assert is_allowed_intel_blob("engines/rules.db", 61_440) is False
    assert is_allowed_intel_blob("engines/steam.db", 8_192) is False
    assert is_allowed_intel_blob("docs/ENGINES_PATENTS.md", 2961) is True
    assert is_allowed_intel_blob("docs/patents/US20240202391A1.txt", 12000) is True
    assert is_allowed_intel_blob("engines/public_betting.csv", 3983) is True
    assert is_allowed_intel_blob("engines/pinnacle.py", 4224) is True

    bad_cookie = tmp_path / "ud_cookies.txt"
    bad_cookie.write_text("session=secret", encoding="utf-8")
    bad_journal = tmp_path / "tape.db-journal"
    bad_journal.write_bytes(b"SQLITE_JOURNAL")
    violations = scan_repo_hygiene_violations(tmp_path, candidate_paths=[bad_cookie, bad_journal])
    assert len(violations) == 2
    assert any("RULE_097" in v for v in violations)
