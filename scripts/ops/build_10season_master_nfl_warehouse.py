#!/usr/bin/env python3
"""Build the complete 10-season (2016-2026) multi-dataset local NFL warehouse.

Caches all 16 multi-season nflverse tables under `data/nflverse/pbp/warehouse_2016_2026/`
(gitignored by `data/nflverse/.gitignore`) and inventories local QBR, officials,
HuggingFace 4th-down/weather/rest, participation, combine, and draft-pick archives
into a pure 7-bit ASCII manifest.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any, Callable

import nflreadpy as nfl
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
WAREHOUSE_DIR = REPO_ROOT / "data" / "nflverse" / "pbp" / "warehouse_2016_2026"
MANIFEST_OUT = REPO_ROOT / "data" / "engine" / "nfl_10season_warehouse_manifest_2026_11_23.json"


def _to_pandas(df: Any) -> pd.DataFrame:
    if isinstance(df, pd.DataFrame):
        return df
    if hasattr(df, "to_pandas"):
        return df.to_pandas()
    return pd.DataFrame(df)


def _season_bounds(df: pd.DataFrame) -> tuple[int | None, int | None]:
    if "season" not in df.columns:
        return None, None
    s = pd.to_numeric(df["season"], errors="coerce").dropna()
    if s.empty:
        return None, None
    return int(s.min()), int(s.max())


def build_warehouse(force: bool = False) -> dict[str, Any]:
    WAREHOUSE_DIR.mkdir(parents=True, exist_ok=True)
    yrs_16_26 = list(range(2016, 2027))
    yrs_18_26 = list(range(2018, 2027))
    yrs_22_26 = list(range(2022, 2027))
    yrs_16_24 = list(range(2016, 2025))

    specs: list[tuple[str, Callable[[], Any]]] = [
        ("team_stats_2016_2026.parquet", lambda: nfl.load_team_stats(yrs_16_26)),
        ("player_stats_2016_2026.parquet", lambda: nfl.load_player_stats(yrs_16_26)),
        ("ngs_passing_2016_2026.parquet", lambda: nfl.load_nextgen_stats(yrs_16_26, stat_type="passing")),
        ("ngs_receiving_2016_2026.parquet", lambda: nfl.load_nextgen_stats(yrs_16_26, stat_type="receiving")),
        ("ngs_rushing_2016_2026.parquet", lambda: nfl.load_nextgen_stats(yrs_16_26, stat_type="rushing")),
        ("pfr_def_2018_2026.parquet", lambda: nfl.load_pfr_advstats(yrs_18_26, stat_type="def", summary_level="week")),
        ("pfr_pass_2018_2026.parquet", lambda: nfl.load_pfr_advstats(yrs_18_26, stat_type="pass", summary_level="week")),
        ("pfr_rush_2018_2026.parquet", lambda: nfl.load_pfr_advstats(yrs_18_26, stat_type="rush", summary_level="week")),
        ("pfr_rec_2018_2026.parquet", lambda: nfl.load_pfr_advstats(yrs_18_26, stat_type="rec", summary_level="week")),
        ("snap_counts_2016_2026.parquet", lambda: nfl.load_snap_counts(yrs_16_26)),
        ("ff_opportunity_2016_2026.parquet", lambda: nfl.load_ff_opportunity(yrs_16_26)),
        ("ftn_charting_2022_2026.parquet", lambda: nfl.load_ftn_charting(yrs_22_26)),
        ("injuries_2016_2024.parquet", lambda: nfl.load_injuries(yrs_16_24)),
        ("contracts_master.parquet", lambda: nfl.load_contracts()),
        ("ff_playerids.parquet", lambda: nfl.load_ff_playerids()),
        ("schedules_master.parquet", lambda: nfl.load_schedules(yrs_16_26)),
    ]

    tables: dict[str, Any] = {}
    for fname, loader in specs:
        out_p = WAREHOUSE_DIR / fname
        try:
            if out_p.is_file() and not force:
                pdf = pd.read_parquet(out_p)
                cached = True
            else:
                pdf = _to_pandas(loader())
                pdf.to_parquet(out_p, index=False)
                cached = False
            s_min, s_max = _season_bounds(pdf)
            max_w26 = None
            if "season" in pdf.columns and "week" in pdf.columns:
                s26 = pd.to_numeric(pdf.loc[pd.to_numeric(pdf["season"], errors="coerce") == 2026, "week"], errors="coerce").dropna()
                if not s26.empty:
                    max_w26 = int(s26.max())
            tables[fname] = {
                "ok": True,
                "cached": cached,
                "rows": int(len(pdf)),
                "cols": int(len(pdf.columns)),
                "season_min": s_min,
                "season_max": s_max,
                "max_week_2026": max_w26,
            }
        except Exception as exc:
            tables[fname] = {
                "ok": False,
                "error": f"{type(exc).__name__}: {exc}",
            }

    local_archives: dict[str, Any] = {}
    for fname in (
        "espn_qbr_week_through_2026_w10.parquet",
        "officials_through_2026_w10.parquet",
        "hf_4th_downs_1999_2025_zone1.parquet",
        "hf_karmane_weather_qb_zone1.parquet",
        "hf_karmane_rest_travel_zone1.parquet",
        "pbp_participation_2024.parquet",
        "pbp_participation_2025.parquet",
        "combine_2000_2026.parquet",
        "draft_picks_1980_2026.parquet",
        "injuries_2025.csv",
        "injuries_2026.csv",
    ):
        p = REPO_ROOT / "data" / "nflverse" / fname
        if p.is_file():
            df = pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p, low_memory=False)
            s_min, s_max = _season_bounds(df)
            local_archives[fname] = {
                "ok": True,
                "rows": int(len(df)),
                "cols": int(len(df.columns)),
                "season_min": s_min,
                "season_max": s_max,
            }
        else:
            local_archives[fname] = {"ok": False}

    manifest = {
        "schema": "gse.nfl_10season_warehouse.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "warehouse_rel_dir": "data/nflverse/pbp/warehouse_2016_2026",
        "table_count": len(tables),
        "tables_ok": sum(1 for v in tables.values() if v.get("ok")),
        "tables": tables,
        "local_archives": local_archives,
    }
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    m = build_warehouse(force=args.force)
    print(json.dumps({
        "ok": m["tables_ok"] == m["table_count"],
        "tables_ok": m["tables_ok"],
        "table_count": m["table_count"],
        "total_warehouse_rows": sum(v.get("rows", 0) for v in m["tables"].values()),
        "manifest_rel": "data/engine/nfl_10season_warehouse_manifest_2026_11_23.json",
    }, indent=2))
    return 0 if m["tables_ok"] == m["table_count"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
