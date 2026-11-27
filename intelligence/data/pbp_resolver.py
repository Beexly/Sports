"""Canonical resolver and health inspector for 2026 NFL play-by-play parquet.

Addresses [WinError 2] failures when callers look for the legacy worktree path
`data/nflverse/play_by_play_2026.parquet`, which is absent on origin/main.
Resolves the canonical committed parquet files without duplicating binary blobs
and detects broken symlinks or cloud-only OneDrive reparse placeholders.
"""
from __future__ import annotations

import os
import stat
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

REPO_ROOT = Path(__file__).resolve().parents[2]

PBP_2026_CANDIDATES: tuple[str, ...] = (
    "data/nflverse/pbp_2026_w1_w10.parquet",
    "intelligence/coaching/data/play_by_play_2026.parquet",
    "data/nflverse/pbp/play_by_play_2026.parquet",
    "data/nflverse/play_by_play_2026.parquet",
)

REQUIRED_PBP_COLUMNS: tuple[str, ...] = (
    "game_id",
    "play_id",
    "season",
    "week",
    "epa",
    "wp",
)

# Windows file attribute flag for cloud-only / offline OneDrive placeholders
_FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS = 0x00400000
_FILE_ATTRIBUTE_OFFLINE = 0x00001000


def _diagnose_candidate(path: Path) -> str | None:
    """Return None if readable parquet with rows > 0, else diagnostic error string."""
    try:
        lst = os.lstat(path)
    except OSError as exc:
        return f"lstat_failed({exc.__class__.__name__}: {exc})"

    if stat.S_ISLNK(lst.st_mode) and not path.exists():
        return "broken_symlink"

    attrs = getattr(lst, "st_file_attributes", 0)
    if attrs & (_FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS | _FILE_ATTRIBUTE_OFFLINE):
        return "cloud_only_reparse_placeholder"

    try:
        st = os.stat(path)
    except OSError as exc:
        return f"stat_failed({exc.__class__.__name__}: {exc})"

    if st.st_size <= 0:
        return "zero_byte_file"

    try:
        pf = pq.ParquetFile(str(path))
        if pf.metadata is None or pf.metadata.num_rows <= 0:
            return "empty_parquet_rows"
    except Exception as exc:
        return f"parquet_open_failed({exc.__class__.__name__}: {exc})"

    return None


def resolve_pbp_2026_path(
    repo_root: Path | str | None = None,
    *,
    candidates: tuple[str, ...] = PBP_2026_CANDIDATES,
) -> Path:
    """Resolve the first existing, readable 2026 PBP parquet path."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    failures: list[str] = []

    for rel in candidates:
        candidate = Path(rel)
        if not candidate.is_absolute():
            candidate = root / candidate
        err = _diagnose_candidate(candidate)
        if err is None:
            return candidate
        failures.append(f"{candidate}: {err}")

    raise FileNotFoundError(
        "No readable 2026 play-by-play parquet found. Checked: " + "; ".join(failures)
    )


def inspect_pbp_2026(
    repo_root: Path | str | None = None,
    *,
    candidates: tuple[str, ...] = PBP_2026_CANDIDATES,
) -> dict[str, Any]:
    """Inspect resolved 2026 PBP parquet metadata, weeks, games, and required columns."""
    resolved = resolve_pbp_2026_path(repo_root=repo_root, candidates=candidates)
    pf = pq.ParquetFile(str(resolved))
    col_names = set(pf.schema_arrow.names)
    missing_cols = [c for c in REQUIRED_PBP_COLUMNS if c not in col_names]
    if missing_cols:
        raise ValueError(f"Resolved PBP {resolved} missing required columns: {missing_cols}")

    table = pq.read_table(str(resolved), columns=["week", "game_id"])
    weeks = sorted({int(w) for w in table["week"].to_pylist() if w is not None})
    unique_games = len({g for g in table["game_id"].to_pylist() if g is not None})

    return {
        "resolved_path": str(resolved),
        "size_bytes": resolved.stat().st_size,
        "num_rows": int(pf.metadata.num_rows),
        "num_columns": int(pf.metadata.num_columns),
        "weeks": weeks,
        "unique_games": int(unique_games),
        "required_columns_present": True,
    }
