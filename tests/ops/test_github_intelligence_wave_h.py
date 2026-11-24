from __future__ import annotations

import json
from pathlib import Path
import pytest

from scripts.ops.ingest_github_intelligence_wave_h import (
    DUPLICATE_URLS_IN_PROMPT,
    FORBIDDEN_SINGLE_WRITER,
    WAVE_H_UNIQUE_REPOS,
    generate_wave_h_artifacts,
)


def _assert_ascii_no_local_paths(text: str) -> None:
    for ch in text:
        assert ord(ch) <= 127, f"Non-ASCII char {ch!r}"
    assert "users/garrett" not in text.lower()
    assert "users\\garrett" not in text.lower()


def test_wave_h_catalog_has_exact_64_unique_repos_and_single_writer_guard(tmp_path: Path):
    assert len(WAVE_H_UNIQUE_REPOS) == 64
    assert len({r["slug"] for r in WAVE_H_UNIQUE_REPOS}) == 64
    assert len(DUPLICATE_URLS_IN_PROMPT) == 2

    with pytest.raises(ValueError, match="single-writer"):
        generate_wave_h_artifacts(mind_path=FORBIDDEN_SINGLE_WRITER)

    cat_p = tmp_path / "catalog.json"
    mind_p = tmp_path / "shard.jsonl"
    md_p = tmp_path / "audit.md"
    res = generate_wave_h_artifacts(
        catalog_path=cat_p,
        mind_path=mind_p,
        audit_md_path=md_p,
        register_matrix=False,
    )
    assert res["ok"] is True
    assert res["unique_repos"] == 64
    assert res["shard_records"] == 75

    cat_txt = cat_p.read_text(encoding="ascii")
    mind_txt = mind_p.read_text(encoding="ascii")
    md_txt = md_p.read_text(encoding="ascii")
    for txt in (cat_txt, mind_txt, md_txt):
        _assert_ascii_no_local_paths(txt)

    rows = [json.loads(line) for line in mind_txt.splitlines() if line.strip()]
    assert len(rows) == 75
    assert any(r["rec_id"] == "EQ-GR-UQ-ECE-SHIFT-001" for r in rows)
    assert any(r["rec_id"] == "EQ-GR-VC-COMPRESS-007" for r in rows)
    assert any(r["rec_id"] == "EQ-GR-FOOTBALL-RL-011" for r in rows)
