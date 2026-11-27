"""Unit tests for canonical 2026 play-by-play parquet resolution and diagnosis."""
from __future__ import annotations

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from intelligence.data.pbp_resolver import (
    REQUIRED_PBP_COLUMNS,
    inspect_pbp_2026,
    resolve_pbp_2026_path,
)


def test_resolve_and_inspect_live_pbp_2026_worktree() -> None:
    report = inspect_pbp_2026()
    resolved = Path(report["resolved_path"])
    assert resolved.is_file()
    assert report["size_bytes"] >= 11_000_000
    assert report["num_rows"] == 26246
    assert report["num_columns"] == 372
    assert report["weeks"] == list(range(1, 11))
    assert report["unique_games"] == 150
    assert report["required_columns_present"] is True


def test_resolver_falls_back_past_missing_and_corrupt_files(tmp_path: Path) -> None:
    missing_rel = "data/nflverse/play_by_play_2026.parquet"
    corrupt_rel = "data/nflverse/corrupt.parquet"
    valid_rel = "intelligence/coaching/data/play_by_play_2026.parquet"

    corrupt_file = tmp_path / corrupt_rel
    corrupt_file.parent.mkdir(parents=True, exist_ok=True)
    corrupt_file.write_bytes(b"NOT_A_PARQUET")

    valid_file = tmp_path / valid_rel
    valid_file.parent.mkdir(parents=True, exist_ok=True)
    table = pa.table(
        {
            "game_id": ["2026_01_KC_BAL", "2026_01_KC_BAL"],
            "play_id": [1, 2],
            "season": [2026, 2026],
            "week": [1, 1],
            "epa": [0.25, -0.10],
            "wp": [0.52, 0.50],
        }
    )
    pq.write_table(table, str(valid_file))

    resolved = resolve_pbp_2026_path(
        repo_root=tmp_path,
        candidates=(missing_rel, corrupt_rel, valid_rel),
    )
    assert resolved == valid_file

    info = inspect_pbp_2026(
        repo_root=tmp_path,
        candidates=(missing_rel, corrupt_rel, valid_rel),
    )
    assert info["num_rows"] == 2
    assert info["num_columns"] == len(REQUIRED_PBP_COLUMNS)
    assert info["weeks"] == [1]
    assert info["unique_games"] == 1


def test_resolver_raises_diagnostic_error_when_no_valid_file(tmp_path: Path) -> None:
    empty_file = tmp_path / "empty.parquet"
    empty_file.write_bytes(b"")
    with pytest.raises(FileNotFoundError) as exc_info:
        resolve_pbp_2026_path(
            repo_root=tmp_path,
            candidates=("missing.parquet", "empty.parquet"),
        )
    msg = str(exc_info.value)
    assert "lstat_failed" in msg
    assert "zero_byte_file" in msg
