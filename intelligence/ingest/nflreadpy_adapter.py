"""nflreadpy adapter for GSE NFL ingestion.

Wraps nflreadpy (nflverse/nflreadpy) play-by-play loading in a minimal
adapter that does not modify existing ingestion code.

API note (nflreadpy 0.1.5): ``nflreadpy.load_pbp(seasons)`` loads full
season(s) and returns a Polars DataFrame. It has no week/game filter
parameter, so week filtering is done client-side after the load.
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
from pathlib import Path
from typing import Any

import pandas as pd

try:
    import nflreadpy
except ImportError:  # pragma: no cover
    class _NflReadPyStub:
        @staticmethod
        def load_pbp(season):
            raise ImportError("nflreadpy is not installed")

        @staticmethod
        def load_ff_opportunity(seasons):
            raise ImportError("nflreadpy is not installed")

        @staticmethod
        def load_ff_playerids():
            raise ImportError("nflreadpy is not installed")

    nflreadpy = _NflReadPyStub()  # type: ignore[assignment]

_REQUIRED_COLUMNS = (
    "game_id",
    "play_id",
    "posteam",
    "defteam",
    "down",
    "ydstogo",
    "yards_gained",
    "epa",
    "wp",
)


def _clean(value):
    """Convert NaN floats to None; pass everything else through."""
    if isinstance(value, float) and math.isnan(value):
        return None
    return value


def load_game_pbp(season: int, week: int | None = None) -> list[dict]:
    """Load play-by-play rows for one season and (optionally) one week.

    Args:
        season: NFL season year (e.g. 2024), passed to ``nflreadpy.load_pbp``.
        week: NFL week number to keep. If None, returns the whole season.

    Returns:
        List of dicts, one per play, each with exactly the keys
        ``{game_id, play_id, posteam, defteam, down, ydstogo, yards_gained,
        epa, wp}``. Nulls/NaNs from the source are surfaced as ``None``.
        Values are otherwise passed through with their nflreadpy/Polars
        types (e.g. ``play_id``/``down`` are floats, ``game_id`` is str).
    """
    df = nflreadpy.load_pbp(season)
    if week is not None:
        df = df.filter(df["week"] == week)
    df = df.select(list(_REQUIRED_COLUMNS))
    return [{k: _clean(v) for k, v in row.items()} for row in df.to_dicts()]


def _to_pandas(df: Any) -> pd.DataFrame:
    """Convert a Polars or pandas DataFrame into a pandas DataFrame."""
    if isinstance(df, pd.DataFrame):
        return df
    if hasattr(df, "to_pandas"):
        return df.to_pandas()
    return pd.DataFrame(df)


def load_ff_opportunity_frame(seasons: list[int] | int = 2026) -> pd.DataFrame:
    """Load nflverse expected-opportunity metrics (`ff_opportunity`) via `nflreadpy`."""
    df = nflreadpy.load_ff_opportunity(seasons)
    return _to_pandas(df)


def load_ff_playerids_crosswalk() -> pd.DataFrame:
    """Load DynastyProcess/nflverse multi-platform player ID crosswalk via `nflreadpy`."""
    df = nflreadpy.load_ff_playerids()
    return _to_pandas(df)


def refresh_nflreadpy_w11_and_opportunity_cache(
    repo_root: Path,
    season: int = 2026,
) -> dict[str, Any]:
    """Pull live nflverse tables through Week 11 + `ff_opportunity` into gitignored cache.

    Saves binary parquet files inside `data/nflverse/pbp/nflreadpy_live/` (covered by
    `data/nflverse/.gitignore`) so git status stays free of large binary artifacts.
    """
    cache_dir = Path(repo_root) / "data" / "nflverse" / "pbp" / "nflreadpy_live"
    cache_dir.mkdir(parents=True, exist_ok=True)

    loaders: dict[str, Any] = {
        "player_stats_2026_live.parquet": lambda: nflreadpy.load_player_stats(season),
        "team_stats_2026_live.parquet": lambda: nflreadpy.load_team_stats(season),
        "snap_counts_2026_live.parquet": lambda: nflreadpy.load_snap_counts(season),
        "ngs_passing_2026_live.parquet": lambda: nflreadpy.load_nextgen_stats(season, stat_type="passing"),
        "ngs_rushing_2026_live.parquet": lambda: nflreadpy.load_nextgen_stats(season, stat_type="rushing"),
        "ngs_receiving_2026_live.parquet": lambda: nflreadpy.load_nextgen_stats(season, stat_type="receiving"),
        "pfr_def_2026_live.parquet": lambda: nflreadpy.load_pfr_advstats(season, stat_type="def", summary_level="week"),
        "pfr_pass_2026_live.parquet": lambda: nflreadpy.load_pfr_advstats(season, stat_type="pass", summary_level="week"),
        "pfr_rec_2026_live.parquet": lambda: nflreadpy.load_pfr_advstats(season, stat_type="rec", summary_level="week"),
        "pfr_rush_2026_live.parquet": lambda: nflreadpy.load_pfr_advstats(season, stat_type="rush", summary_level="week"),
        "ftn_charting_2026_live.parquet": lambda: nflreadpy.load_ftn_charting(season),
        "ff_opportunity_2025.parquet": lambda: nflreadpy.load_ff_opportunity(2025),
        "ff_opportunity_2026.parquet": lambda: nflreadpy.load_ff_opportunity(season),
        "ff_playerids.parquet": lambda: nflreadpy.load_ff_playerids(),
        "participation_2025.parquet": lambda: nflreadpy.load_participation(2025),
    }

    tables: dict[str, Any] = {}
    for fname, loader in loaders.items():
        out_path = cache_dir / fname
        try:
            pdf = _to_pandas(loader())
            pdf.to_parquet(out_path, index=False)
            max_wk = None
            if "week" in pdf.columns:
                wk_num = pd.to_numeric(pdf["week"], errors="coerce").dropna()
                if len(wk_num):
                    max_wk = int(wk_num.max())
            tables[fname] = {
                "ok": True,
                "rows": int(len(pdf)),
                "cols": int(len(pdf.columns)),
                "max_week": max_wk,
            }
        except Exception as exc:  # pragma: no cover
            tables[fname] = {
                "ok": False,
                "error": f"{type(exc).__name__}: {exc}",
            }

    return {
        "schema": "gse.nflreadpy_live_sync.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "season": int(season),
        "cache_rel_dir": "data/nflverse/pbp/nflreadpy_live",
        "tables": tables,
    }
