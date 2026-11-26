"""Shared bounded LRU parquet cache and live Week-11+ resolver for causal coaching engines.

Owners:
  - One canonical LRU cache (keyed by resolved path, st_mtime_ns, st_size, and exact
    requested column tuple) shared across Streams 15P..16D and the Stage-2/walk-forward
    feature extractor so repeated PBP/FTN/Snap reads collapse to zero redundant disk I/O.
  - Callers MUST NOT mutate the returned DataFrame in place without `.copy()`.
  - Pure 7-bit ASCII.
"""
from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from typing import Sequence

import pandas as pd
import pyarrow.parquet as pq

REPO_ROOT = Path(__file__).resolve().parents[2]
MAX_PARQUET_CACHE_ENTRIES = 48

_LIVE_2026_CANDIDATES: dict[str, tuple[Path, ...]] = {
    "pbp": (
        REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "play_by_play_2026.parquet",
        REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w10.parquet",
    ),
    "stats_player_week": (
        REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "stats_player_week_2026.parquet",
        REPO_ROOT / "data" / "nflverse" / "stats_player_week_2026_w1_w10.parquet",
    ),
    "ftn": (
        REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "ftn_charting_2026.parquet",
        REPO_ROOT / "data" / "nflverse" / "ftn_charting_2026_w1_w10.parquet",
    ),
    "snap_counts": (
        REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "snap_counts_2026.parquet",
        REPO_ROOT / "data" / "nflverse" / "snap_counts_2026_w1_w10.parquet",
    ),
    "stats_team_week": (
        REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "stats_team_week_2026.parquet",
        REPO_ROOT / "data" / "nflverse" / "stats_team_week_2026_w1_w10.parquet",
    ),
    "games_nonmarket": (
        REPO_ROOT / "data" / "nflverse" / "games_2026_w11_settled_nonmarket.parquet",
        REPO_ROOT / "data" / "nflverse" / "schedules_games_through_2026_w10.parquet",
    ),
}

_PARQUET_CACHE: OrderedDict[tuple[str, int, int, tuple[str, ...] | None], pd.DataFrame] = OrderedDict()
_CACHE_STATS: dict[str, int] = {"hits": 0, "misses": 0, "evictions": 0}


def resolve_live_2026_parquet(kind: str) -> Path:
    """Resolve the freshest cleared 2026 nflverse parquet path with safe fallback."""
    candidates = _LIVE_2026_CANDIDATES.get(kind)
    if not candidates:
        raise ValueError(f"Unknown parquet kind: {kind!r}")
    for path in candidates:
        if path.is_file():
            return path
    return candidates[-1]


def read_parquet_cached(
    path: Path,
    columns: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Read a parquet slice through the bounded LRU cache keyed on (path, mtime, size, cols).

    Returned DataFrames are shared across callers; callers modifying columns in-place
    must invoke `.copy()` first.
    """
    resolved = Path(path).resolve()
    if not resolved.is_file():
        return pd.DataFrame(columns=list(columns) if columns is not None else [])

    st = resolved.stat()
    col_key = tuple(str(c) for c in columns) if columns is not None else None
    key = (str(resolved), int(st.st_mtime_ns), int(st.st_size), col_key)

    cached = _PARQUET_CACHE.get(key)
    if cached is not None:
        _PARQUET_CACHE.move_to_end(key)
        _CACHE_STATS["hits"] += 1
        return cached

    _CACHE_STATS["misses"] += 1
    if col_key is not None:
        schema_names = set(pq.read_schema(resolved).names)
        read_cols = [c for c in col_key if c in schema_names]
        df = pd.read_parquet(resolved, columns=read_cols) if read_cols else pd.DataFrame()
        for missing_c in col_key:
            if missing_c not in df.columns:
                df[missing_c] = pd.NA
    else:
        df = pd.read_parquet(resolved)

    _PARQUET_CACHE[key] = df
    _PARQUET_CACHE.move_to_end(key)
    while len(_PARQUET_CACHE) > MAX_PARQUET_CACHE_ENTRIES:
        _PARQUET_CACHE.popitem(last=False)
        _CACHE_STATS["evictions"] += 1
    return df


def clear_shared_nflverse_cache() -> None:
    """Reset the shared LRU parquet cache and counters."""
    _PARQUET_CACHE.clear()
    _CACHE_STATS["hits"] = 0
    _CACHE_STATS["misses"] = 0
    _CACHE_STATS["evictions"] = 0


def shared_nflverse_cache_stats() -> dict[str, int]:
    """Return live hits, misses, evictions, and resident entries."""
    return {
        "hits": int(_CACHE_STATS["hits"]),
        "misses": int(_CACHE_STATS["misses"]),
        "evictions": int(_CACHE_STATS["evictions"]),
        "entries": int(len(_PARQUET_CACHE)),
    }


__all__ = [
    "MAX_PARQUET_CACHE_ENTRIES",
    "resolve_live_2026_parquet",
    "read_parquet_cached",
    "clear_shared_nflverse_cache",
    "shared_nflverse_cache_stats",
]
