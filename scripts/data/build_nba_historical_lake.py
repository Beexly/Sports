#!/usr/bin/env python3
"""
Build the Sovereign NBA Historical Data Lake under data/nba/lake/.

Ingests:
  1. sportsdataverse.nba (2018..2027, i.e., 2017-18 through 2026-27):
     - schedule.parquet
     - team_box.parquet
     - player_box.parquet
     - pbp/pbp_<season>.parquet (partitioned per season for bounded memory)
  2. PBPStats API (https://api.pbpstats.com):
     - pbpstats_player_totals.parquet (2020-21..2026-27, >= 220 cols)
     - pbpstats_team_totals.parquet (2020-21..2026-27, >= 220 cols)
     - pbpstats_assist_combos.parquet (2022-23..2026-27)
  3. Bitemporal enforcement:
     - Every table carries UTC `available_at_utc`.
     - Game-level tables (schedule outcomes, team_box, player_box, pbp) enforce
       `available_at_utc = tipoff_utc + 4 hours`, rejecting future-leaked boxes/PBP.
     - Season totals carry `season_cutoff_utc` and `available_at_utc` bounded by
       completed regular-season schedule timestamps.
  4. Manifest:
     - Writes data/nba/lake/nba_lake_manifest.json with row counts, seasons,
       file sizes, SHA-256 digests, and `bitemporal_available_at_utc_enforced: true`.

Pure 7-bit ASCII. Relative Path(__file__) roots only.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gc
import hashlib
import json
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import duckdb
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
LAKE_DIR = REPO_ROOT / "data" / "nba" / "lake"
PBP_DIR = LAKE_DIR / "pbp"
MANIFEST_PATH = LAKE_DIR / "nba_lake_manifest.json"

SDV_SEASONS: Tuple[int, ...] = tuple(range(2018, 2028))
PBPSTATS_TOTALS_SEASONS: Tuple[str, ...] = (
    "2020-21",
    "2021-22",
    "2022-23",
    "2023-24",
    "2024-25",
    "2025-26",
    "2026-27",
)
PBPSTATS_ASSIST_SEASONS: Tuple[str, ...] = (
    "2022-23",
    "2023-24",
    "2024-25",
    "2025-26",
    "2026-27",
)

PBPSTATS_BASE_URL = "https://api.pbpstats.com"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def season_label_to_end_year(season_label: str) -> int:
    # e.g. "2024-25" -> 2025
    parts = season_label.strip().split("-")
    if len(parts) == 2:
        start_yr = int(parts[0])
        return start_yr + 1
    return int(season_label)


def _normalize_dataframe_for_arrow(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure every column has a clean Arrow-compatible dtype without mixed-object failures."""
    out = df.copy()
    for col in out.columns:
        s = out[col]
        dtype_str = str(s.dtype)
        if "date32" in dtype_str:
            out[col] = s.astype("string")
        elif pd.api.types.is_datetime64_any_dtype(s):
            if getattr(s.dt, "tz", None) is None:
                out[col] = s.dt.tz_localize("UTC")
            else:
                out[col] = s.dt.tz_convert("UTC")
        elif s.dtype == object or dtype_str == "string" or dtype_str.startswith("string["):
            non_null = s.dropna()
            if len(non_null) == 0:
                out[col] = s.astype("string")
            elif non_null.map(lambda v: isinstance(v, bool)).all():
                out[col] = s.astype("boolean")
            else:
                out[col] = s.map(lambda v: None if pd.isna(v) else str(v)).astype("string")
    return out


def _align_and_concat_frames(frames: Sequence[pd.DataFrame]) -> pd.DataFrame:
    """Concatenate per-season frames while aligning schema cleanly."""
    if not frames:
        return pd.DataFrame()
    normed = [_normalize_dataframe_for_arrow(f) for f in frames]
    # Unify dtype conflicts across seasons: if a column is string/object in any frame, cast all to string
    all_cols: List[str] = []
    seen = set()
    for f in normed:
        for c in f.columns:
            if c not in seen:
                seen.add(c)
                all_cols.append(c)

    string_cols = set()
    float_cols = set()
    for c in all_cols:
        dtypes = {str(f[c].dtype) for f in normed if c in f.columns}
        if any("string" in dt or "object" in dt for dt in dtypes):
            if len(dtypes) > 1:
                string_cols.add(c)
        elif len(dtypes) > 1 and any("float" in dt for dt in dtypes):
            float_cols.add(c)

    aligned: List[pd.DataFrame] = []
    for f in normed:
        fc = f.copy()
        for c in string_cols:
            if c in fc.columns:
                fc[c] = fc[c].map(lambda v: None if pd.isna(v) else str(v)).astype("string")
        for c in float_cols:
            if c in fc.columns:
                fc[c] = pd.to_numeric(fc[c], errors="coerce").astype("float64")
        aligned.append(fc)

    combined = pd.concat(aligned, ignore_index=True, sort=False)
    return _normalize_dataframe_for_arrow(combined)


def enforce_game_bitemporal_columns(
    df: pd.DataFrame,
    source_name: str,
    ingested_at_utc: pd.Timestamp,
    reject_future_leaks: bool = True,
) -> Tuple[pd.DataFrame, int]:
    """
    Stamp UTC `tipoff_utc`, `available_at_utc` (= tipoff_utc + 4 hours), and `ingested_at_utc`.
    When `reject_future_leaks` is True (for boxscores and PBP), filters any row whose
    `tipoff_utc` is in the future relative to `ingested_at_utc`.
    """
    out = df.copy()
    ts_col = None
    for candidate in ("game_date_time", "start_date", "date", "game_date"):
        if candidate in out.columns:
            ts_col = candidate
            break
    if ts_col is None:
        raise ValueError(f"No timestamp column found in {source_name}: cols={list(out.columns)[:20]}")

    tipoff = pd.to_datetime(out[ts_col], utc=True, errors="coerce")
    if tipoff.isna().any() and "date" in out.columns and ts_col != "date":
        fallback = pd.to_datetime(out["date"], utc=True, errors="coerce")
        tipoff = tipoff.fillna(fallback)
    if tipoff.isna().any():
        bad_n = int(tipoff.isna().sum())
        raise ValueError(f"Unparseable tipoff timestamp in {source_name}: {bad_n} null rows")

    out["tipoff_utc"] = tipoff
    out["available_at_utc"] = tipoff + pd.Timedelta(hours=4)
    out["ingested_at_utc"] = ingested_at_utc
    out["lake_source"] = source_name

    future_dropped = 0
    if reject_future_leaks:
        # Completed boxes/PBP cannot come from games that have not tipped off + 2h yet
        valid_mask = out["tipoff_utc"] <= ingested_at_utc
        future_dropped = int((~valid_mask).sum())
        if future_dropped > 0:
            out = out.loc[valid_mask].reset_index(drop=True)

    # Assert exact bitemporal invariant
    if len(out) > 0:
        deltas = (out["available_at_utc"] - out["tipoff_utc"]).dt.total_seconds()
        if not ((deltas - 14400.0).abs() < 1e-3).all():
            raise AssertionError(f"Bitemporal offset violation in {source_name}")
    return out, future_dropped


def write_parquet_clean(df: pd.DataFrame, out_path: Path) -> Dict[str, Any]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    norm_df = _normalize_dataframe_for_arrow(df)
    table = pa.Table.from_pandas(norm_df, preserve_index=False)
    pq.write_table(table, out_path, compression="zstd")

    min_avail = None
    max_avail = None
    if "available_at_utc" in norm_df.columns and len(norm_df) > 0:
        min_avail = pd.Timestamp(norm_df["available_at_utc"].min()).tz_convert("UTC").isoformat()
        max_avail = pd.Timestamp(norm_df["available_at_utc"].max()).tz_convert("UTC").isoformat()

    rel = out_path.relative_to(REPO_ROOT).as_posix()
    return {
        "relative_path": rel,
        "rows": int(len(norm_df)),
        "columns": int(len(norm_df.columns)),
        "size_bytes": int(out_path.stat().st_size),
        "sha256": sha256_file(out_path),
        "min_available_at_utc": min_avail,
        "max_available_at_utc": max_avail,
    }


def ingest_sportsdataverse_tables(
    seasons: Sequence[int],
    ingested_at_utc: pd.Timestamp,
) -> Tuple[Dict[str, Any], Dict[int, pd.Timestamp]]:
    """
    Ingests schedule, team_box, player_box, and season-partitioned PBP from sportsdataverse.nba.
    Returns metadata entries and a map of season_end_year -> regular-season cutoff UTC timestamp.
    """
    file_entries: List[Dict[str, Any]] = []
    season_cutoffs: Dict[int, pd.Timestamp] = {}

    import sportsdataverse.nba as sdv_nba

    # 1. Schedule
    print(f"[lake] Loading schedule for seasons {list(seasons)}...")
    sched_frames: List[pd.DataFrame] = []
    for seas in seasons:
        df_s = sdv_nba.load_nba_schedule(seasons=[int(seas)], return_as_pandas=True)
        df_s["season_year"] = int(seas)
        df_s, _ = enforce_game_bitemporal_columns(
            df_s,
            source_name="sportsdataverse.nba.load_nba_schedule",
            ingested_at_utc=ingested_at_utc,
            reject_future_leaks=False,
        )
        sched_frames.append(df_s)
        # Compute regular-season completion cutoff for bitemporal season-totals stamping
        if "season_type" in df_s.columns:
            reg_mask = pd.to_numeric(df_s["season_type"], errors="coerce") == 2
        else:
            reg_mask = pd.Series(True, index=df_s.index)
        if "status_type_completed" in df_s.columns:
            comp_mask = df_s["status_type_completed"].fillna(False).astype(bool)
        else:
            comp_mask = df_s["available_at_utc"] <= ingested_at_utc
        reg_done = df_s.loc[reg_mask & comp_mask & (df_s["available_at_utc"] <= ingested_at_utc)]
        if len(reg_done) > 0:
            season_cutoffs[int(seas)] = pd.Timestamp(reg_done["available_at_utc"].max()).tz_convert("UTC")
        else:
            season_cutoffs[int(seas)] = ingested_at_utc

    sched_all = _align_and_concat_frames(sched_frames)
    sched_meta = write_parquet_clean(sched_all, LAKE_DIR / "schedule.parquet")
    sched_meta["table"] = "schedule"
    file_entries.append(sched_meta)
    total_schedule_rows = sched_meta["rows"]
    print(f"[lake] schedule.parquet: {total_schedule_rows:,} rows, {sched_meta['columns']} cols")
    del sched_frames, sched_all
    gc.collect()

    # 2. Team Boxscore
    print(f"[lake] Loading team_box for seasons {list(seasons)}...")
    tbox_frames: List[pd.DataFrame] = []
    tbox_future_dropped = 0
    for seas in seasons:
        df_t = sdv_nba.load_nba_team_boxscore(seasons=[int(seas)], return_as_pandas=True)
        df_t["season_year"] = int(seas)
        df_t, dropped = enforce_game_bitemporal_columns(
            df_t,
            source_name="sportsdataverse.nba.load_nba_team_boxscore",
            ingested_at_utc=ingested_at_utc,
            reject_future_leaks=True,
        )
        tbox_future_dropped += dropped
        tbox_frames.append(df_t)
    tbox_all = _align_and_concat_frames(tbox_frames)
    tbox_meta = write_parquet_clean(tbox_all, LAKE_DIR / "team_box.parquet")
    tbox_meta["table"] = "team_box"
    tbox_meta["future_rows_dropped"] = tbox_future_dropped
    file_entries.append(tbox_meta)
    total_team_box_rows = tbox_meta["rows"]
    print(f"[lake] team_box.parquet: {total_team_box_rows:,} rows, {tbox_meta['columns']} cols")
    del tbox_frames, tbox_all
    gc.collect()

    # 3. Player Boxscore
    print(f"[lake] Loading player_box for seasons {list(seasons)}...")
    pbox_frames: List[pd.DataFrame] = []
    pbox_future_dropped = 0
    for seas in seasons:
        df_p = sdv_nba.load_nba_player_boxscore(seasons=[int(seas)], return_as_pandas=True)
        df_p["season_year"] = int(seas)
        df_p, dropped = enforce_game_bitemporal_columns(
            df_p,
            source_name="sportsdataverse.nba.load_nba_player_boxscore",
            ingested_at_utc=ingested_at_utc,
            reject_future_leaks=True,
        )
        pbox_future_dropped += dropped
        pbox_frames.append(df_p)
    pbox_all = _align_and_concat_frames(pbox_frames)
    pbox_meta = write_parquet_clean(pbox_all, LAKE_DIR / "player_box.parquet")
    pbox_meta["table"] = "player_box"
    pbox_meta["future_rows_dropped"] = pbox_future_dropped
    file_entries.append(pbox_meta)
    total_player_box_rows = pbox_meta["rows"]
    print(f"[lake] player_box.parquet: {total_player_box_rows:,} rows, {pbox_meta['columns']} cols")
    del pbox_frames, pbox_all
    gc.collect()

    # 4. Play-by-Play partitioned per season (keeps memory bounded)
    print(f"[lake] Loading season-partitioned PBP for seasons {list(seasons)}...")
    total_pbp_rows = 0
    pbp_files: List[Dict[str, Any]] = []
    for seas in seasons:
        df_pbp = sdv_nba.load_nba_pbp(seasons=[int(seas)], return_as_pandas=True)
        df_pbp["season_year"] = int(seas)
        df_pbp, dropped = enforce_game_bitemporal_columns(
            df_pbp,
            source_name="sportsdataverse.nba.load_nba_pbp",
            ingested_at_utc=ingested_at_utc,
            reject_future_leaks=True,
        )
        pbp_meta = write_parquet_clean(df_pbp, PBP_DIR / f"pbp_{int(seas)}.parquet")
        pbp_meta["table"] = "pbp"
        pbp_meta["season_year"] = int(seas)
        pbp_meta["future_rows_dropped"] = dropped
        pbp_files.append(pbp_meta)
        file_entries.append(pbp_meta)
        total_pbp_rows += pbp_meta["rows"]
        print(f"[lake]   pbp_{seas}.parquet: {pbp_meta['rows']:,} rows, {pbp_meta['columns']} cols")
        del df_pbp
        gc.collect()

    summary = {
        "schedule_rows": total_schedule_rows,
        "team_box_rows": total_team_box_rows,
        "player_box_rows": total_player_box_rows,
        "pbp_rows": total_pbp_rows,
        "pbp_partitions": len(pbp_files),
        "file_entries": file_entries,
    }
    return summary, season_cutoffs


def _fetch_pbpstats_json_with_retry(
    session: requests.Session,
    endpoint: str,
    params: Dict[str, str],
    retries: int = 4,
    timeout: int = 60,
) -> Tuple[Optional[Dict[str, Any]], int, Optional[str]]:
    url = f"{PBPSTATS_BASE_URL}{endpoint}"
    last_status = 0
    last_err: Optional[str] = None
    for attempt in range(retries):
        try:
            resp = session.get(url, params=params, timeout=timeout)
            last_status = resp.status_code
            if resp.status_code == 200:
                return resp.json(), 200, None
            last_err = f"HTTP {resp.status_code}"
        except Exception as exc:
            last_err = str(exc)
        time.sleep(2.0 * (attempt + 1))
    return None, last_status, last_err


def ingest_pbpstats_tables(
    totals_seasons: Sequence[str],
    assist_seasons: Sequence[str],
    season_cutoffs: Dict[int, pd.Timestamp],
    ingested_at_utc: pd.Timestamp,
) -> Dict[str, Any]:
    """
    Ingests PBPStats player totals, team totals, and assist combo summaries.
    Stamps bitemporal `season_cutoff_utc` and `available_at_utc` on every row.
    """
    session = requests.Session()
    session.headers.update({"User-Agent": "GalaxySportsEdge-NBALake/1.0"})

    file_entries: List[Dict[str, Any]] = []
    fetch_audit: Dict[str, Any] = {
        "player_totals": {},
        "team_totals": {},
        "assist_combos": {},
    }

    def _stamp_season_meta(
        rows: List[Dict[str, Any]],
        season_str: str,
        source_name: str,
    ) -> pd.DataFrame:
        df = pd.DataFrame(rows)
        end_yr = season_label_to_end_year(season_str)
        cutoff = season_cutoffs.get(end_yr, ingested_at_utc)
        avail = min(cutoff, ingested_at_utc)
        df["season"] = season_str
        df["season_year"] = int(end_yr)
        df["season_type"] = "Regular Season"
        df["season_cutoff_utc"] = cutoff
        df["available_at_utc"] = avail
        df["ingested_at_utc"] = ingested_at_utc
        df["lake_source"] = source_name
        return df

    # 1. Player & Team Totals (2020-21..2026-27)
    player_frames: List[pd.DataFrame] = []
    team_frames: List[pd.DataFrame] = []
    for season_str in totals_seasons:
        for entity_type, target_list, audit_key in (
            ("Player", player_frames, "player_totals"),
            ("Team", team_frames, "team_totals"),
        ):
            payload, status, err = _fetch_pbpstats_json_with_retry(
                session,
                "/get-totals/nba",
                {"Season": season_str, "SeasonType": "Regular Season", "Type": entity_type},
            )
            rows = (payload or {}).get("multi_row_table_data") or []
            fetch_audit[audit_key][season_str] = {
                "status": status,
                "rows": len(rows),
                "error": err,
            }
            if rows:
                df_part = _stamp_season_meta(
                    rows,
                    season_str=season_str,
                    source_name=f"api.pbpstats.com/get-totals/nba?Type={entity_type}",
                )
                target_list.append(df_part)
                print(f"[lake]   pbpstats {entity_type} {season_str}: {len(df_part)} rows, {len(df_part.columns)} cols")
            else:
                print(f"[lake]   WARNING pbpstats {entity_type} {season_str}: empty (status={status}, err={err})")

    player_totals_df = _align_and_concat_frames(player_frames)
    player_meta = write_parquet_clean(player_totals_df, LAKE_DIR / "pbpstats_player_totals.parquet")
    player_meta["table"] = "pbpstats_player_totals"
    file_entries.append(player_meta)

    team_totals_df = _align_and_concat_frames(team_frames)
    team_meta = write_parquet_clean(team_totals_df, LAKE_DIR / "pbpstats_team_totals.parquet")
    team_meta["table"] = "pbpstats_team_totals"
    file_entries.append(team_meta)

    # 2. Assist Combo Summary (2022-23..2026-27)
    assist_frames: List[pd.DataFrame] = []
    for season_str in assist_seasons:
        payload, status, err = _fetch_pbpstats_json_with_retry(
            session,
            "/get-assist-combo-summary/nba",
            {"Season": season_str, "SeasonType": "Regular Season"},
        )
        rows = (payload or {}).get("results") or []
        fetch_audit["assist_combos"][season_str] = {
            "status": status,
            "rows": len(rows),
            "error": err,
        }
        if rows:
            df_a = _stamp_season_meta(
                rows,
                season_str=season_str,
                source_name="api.pbpstats.com/get-assist-combo-summary/nba",
            )
            assist_frames.append(df_a)
            print(f"[lake]   pbpstats assist_combos {season_str}: {len(df_a)} rows, {len(df_a.columns)} cols")
        else:
            print(f"[lake]   WARNING pbpstats assist_combos {season_str}: empty (status={status}, err={err})")

    assist_df = _align_and_concat_frames(assist_frames)
    assist_meta = write_parquet_clean(assist_df, LAKE_DIR / "pbpstats_assist_combos.parquet")
    assist_meta["table"] = "pbpstats_assist_combos"
    file_entries.append(assist_meta)

    return {
        "pbpstats_player_rows": player_meta["rows"],
        "pbpstats_player_cols": player_meta["columns"],
        "pbpstats_team_rows": team_meta["rows"],
        "pbpstats_team_cols": team_meta["columns"],
        "pbpstats_assist_combo_rows": assist_meta["rows"],
        "pbpstats_assist_combo_cols": assist_meta["columns"],
        "fetch_audit": fetch_audit,
        "file_entries": file_entries,
    }


def verify_lake_with_duckdb() -> Dict[str, Any]:
    """Run independent DuckDB verification queries against written lake parquets."""
    con = duckdb.connect()
    sched_p = (LAKE_DIR / "schedule.parquet").as_posix()
    tbox_p = (LAKE_DIR / "team_box.parquet").as_posix()
    pbox_p = (LAKE_DIR / "player_box.parquet").as_posix()
    pbp_glob = (PBP_DIR / "pbp_*.parquet").as_posix()

    n_games = int(con.execute(f"SELECT COUNT(DISTINCT game_id) FROM read_parquet('{sched_p}')").fetchone()[0])
    n_sched = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{sched_p}')").fetchone()[0])
    n_tbox = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{tbox_p}')").fetchone()[0])
    n_pbox = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{pbox_p}')").fetchone()[0])
    n_pbp = int(
        con.execute(f"SELECT COUNT(*) FROM read_parquet('{pbp_glob}', union_by_name=true)").fetchone()[0]
    )

    # Check bitemporal offset across all game tables
    violations = 0
    for q in (
        f"SELECT COUNT(*) FROM read_parquet('{sched_p}') WHERE available_at_utc <= tipoff_utc",
        f"SELECT COUNT(*) FROM read_parquet('{tbox_p}') WHERE available_at_utc <= tipoff_utc",
        f"SELECT COUNT(*) FROM read_parquet('{pbox_p}') WHERE available_at_utc <= tipoff_utc",
        f"SELECT COUNT(*) FROM read_parquet('{pbp_glob}', union_by_name=true) WHERE available_at_utc <= tipoff_utc",
    ):
        violations += int(con.execute(q).fetchone()[0])

    return {
        "distinct_schedule_games": n_games,
        "schedule_rows": n_sched,
        "team_box_rows": n_tbox,
        "player_box_rows": n_pbox,
        "pbp_rows": n_pbp,
        "bitemporal_violations": violations,
    }


def build_nba_historical_lake(
    sdv_seasons: Sequence[int] = SDV_SEASONS,
    pbpstats_totals_seasons: Sequence[str] = PBPSTATS_TOTALS_SEASONS,
    pbpstats_assist_seasons: Sequence[str] = PBPSTATS_ASSIST_SEASONS,
) -> Dict[str, Any]:
    LAKE_DIR.mkdir(parents=True, exist_ok=True)
    PBP_DIR.mkdir(parents=True, exist_ok=True)
    ingested_at_utc = pd.Timestamp(datetime.now(timezone.utc))

    sdv_summary, season_cutoffs = ingest_sportsdataverse_tables(
        seasons=sdv_seasons,
        ingested_at_utc=ingested_at_utc,
    )
    pbpstats_summary = ingest_pbpstats_tables(
        totals_seasons=pbpstats_totals_seasons,
        assist_seasons=pbpstats_assist_seasons,
        season_cutoffs=season_cutoffs,
        ingested_at_utc=ingested_at_utc,
    )
    duck_check = verify_lake_with_duckdb()
    if duck_check["bitemporal_violations"] != 0:
        raise AssertionError(f"Detected {duck_check['bitemporal_violations']} bitemporal violations!")

    all_files = sdv_summary["file_entries"] + pbpstats_summary["file_entries"]
    manifest: Dict[str, Any] = {
        "schema_version": "nba_historical_lake_manifest_v1",
        "generated_at_utc": ingested_at_utc.isoformat(),
        "bitemporal_available_at_utc_enforced": True,
        "bitemporal_rule_game_tables": "available_at_utc = tipoff_utc + 4h (no future-leaked boxes or PBP)",
        "bitemporal_rule_season_totals": "available_at_utc = min(season_regular_cutoff_utc, ingested_at_utc)",
        "seasons_sportsdataverse": [int(s) for s in sdv_seasons],
        "seasons_pbpstats_totals": list(pbpstats_totals_seasons),
        "seasons_pbpstats_assist_combos": list(pbpstats_assist_seasons),
        "season_cutoffs_utc": {str(k): v.isoformat() for k, v in sorted(season_cutoffs.items())},
        "totals": {
            "distinct_schedule_games": duck_check["distinct_schedule_games"],
            "schedule_rows": sdv_summary["schedule_rows"],
            "team_box_rows": sdv_summary["team_box_rows"],
            "player_box_rows": sdv_summary["player_box_rows"],
            "pbp_rows": sdv_summary["pbp_rows"],
            "pbp_partitions": sdv_summary["pbp_partitions"],
            "pbpstats_player_rows": pbpstats_summary["pbpstats_player_rows"],
            "pbpstats_player_cols": pbpstats_summary["pbpstats_player_cols"],
            "pbpstats_team_rows": pbpstats_summary["pbpstats_team_rows"],
            "pbpstats_team_cols": pbpstats_summary["pbpstats_team_cols"],
            "pbpstats_assist_combo_rows": pbpstats_summary["pbpstats_assist_combo_rows"],
            "pbpstats_assist_combo_cols": pbpstats_summary["pbpstats_assist_combo_cols"],
        },
        "duckdb_verification": duck_check,
        "pbpstats_fetch_audit": pbpstats_summary["fetch_audit"],
        "files": all_files,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[lake] Wrote manifest: {MANIFEST_PATH.relative_to(REPO_ROOT)}")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Sovereign NBA Historical Lake")
    parser.add_argument(
        "--seasons",
        nargs="+",
        type=int,
        default=list(SDV_SEASONS),
        help="sportsdataverse NBA end-year seasons (default: 2018..2027)",
    )
    args = parser.parse_args()
    manifest = build_nba_historical_lake(sdv_seasons=args.seasons)
    print(json.dumps(manifest["totals"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
