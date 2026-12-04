"""Clean-room DuckDB + Parquet canonical warehouse bootstrapper (Phase P0)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

import duckdb

CANONICAL_DDL_STATEMENTS: tuple[tuple[str, str], ...] = (
    (
        "dim_team",
        """
        CREATE TABLE IF NOT EXISTS dim_team (
            team_id VARCHAR PRIMARY KEY,
            league VARCHAR NOT NULL,
            abbr VARCHAR NOT NULL,
            gsis_abbr VARCHAR,
            city VARCHAR,
            nickname VARCHAR,
            conf VARCHAR,
            division VARCHAR,
            colors_json VARCHAR,
            start_season INTEGER,
            end_season INTEGER
        );
        """,
    ),
    (
        "dim_player",
        """
        CREATE TABLE IF NOT EXISTS dim_player (
            player_id VARCHAR PRIMARY KEY,
            gsis_id VARCHAR,
            full_name VARCHAR NOT NULL,
            first_name VARCHAR,
            last_name VARCHAR,
            pos VARCHAR,
            college VARCHAR,
            class_yr INTEGER,
            height_in INTEGER,
            weight_lb INTEGER,
            birth_date VARCHAR,
            jersey INTEGER
        );
        """,
    ),
    (
        "player_id_xref",
        """
        CREATE TABLE IF NOT EXISTS player_id_xref (
            player_id VARCHAR NOT NULL,
            source VARCHAR NOT NULL,
            source_id VARCHAR NOT NULL,
            PRIMARY KEY (player_id, source),
            UNIQUE (source, source_id)
        );
        """,
    ),
    (
        "fact_schedule",
        """
        CREATE TABLE IF NOT EXISTS fact_schedule (
            season INTEGER NOT NULL,
            week INTEGER NOT NULL,
            game_id VARCHAR PRIMARY KEY,
            gsis_game_id VARCHAR,
            home_team VARCHAR NOT NULL,
            away_team VARCHAR NOT NULL,
            kickoff_ts VARCHAR,
            venue_id VARCHAR,
            roof VARCHAR,
            surface VARCHAR
        );
        """,
    ),
    (
        "fact_weather",
        """
        CREATE TABLE IF NOT EXISTS fact_weather (
            game_id VARCHAR NOT NULL,
            fetched_at VARCHAR NOT NULL,
            temp_f DOUBLE,
            wind_mph DOUBLE,
            precip_in DOUBLE,
            forecast_24h_json VARCHAR,
            PRIMARY KEY (game_id, fetched_at)
        );
        """,
    ),
    (
        "fact_team_stats",
        """
        CREATE TABLE IF NOT EXISTS fact_team_stats (
            game_id VARCHAR NOT NULL,
            team_id VARCHAR NOT NULL,
            stats_json VARCHAR NOT NULL,
            PRIMARY KEY (game_id, team_id)
        );
        """,
    ),
    (
        "fact_player_stats",
        """
        CREATE TABLE IF NOT EXISTS fact_player_stats (
            game_id VARCHAR NOT NULL,
            player_id VARCHAR NOT NULL,
            stats_json VARCHAR NOT NULL,
            PRIMARY KEY (game_id, player_id)
        );
        """,
    ),
    (
        "fact_ngs_metrics",
        """
        CREATE TABLE IF NOT EXISTS fact_ngs_metrics (
            season INTEGER NOT NULL,
            season_type VARCHAR NOT NULL,
            player_id VARCHAR NOT NULL,
            category VARCHAR NOT NULL,
            metrics_json VARCHAR NOT NULL,
            PRIMARY KEY (season, season_type, player_id, category)
        );
        """,
    ),
    (
        "prop_market",
        """
        CREATE TABLE IF NOT EXISTS prop_market (
            market_id VARCHAR PRIMARY KEY,
            game_id VARCHAR NOT NULL,
            player_id VARCHAR NOT NULL,
            book VARCHAR NOT NULL,
            market_type VARCHAR NOT NULL,
            line DOUBLE NOT NULL,
            over_odds INTEGER NOT NULL,
            under_odds INTEGER NOT NULL,
            captured_at VARCHAR NOT NULL
        );
        """,
    ),
    (
        "prop_rating",
        """
        CREATE TABLE IF NOT EXISTS prop_rating (
            rating_id VARCHAR PRIMARY KEY,
            market_id VARCHAR NOT NULL,
            computed_at VARCHAR NOT NULL,
            prob_over DOUBLE NOT NULL,
            edge_vs_devig DOUBLE NOT NULL,
            composite_score DOUBLE NOT NULL,
            components_json VARCHAR NOT NULL
        );
        """,
    ),
    (
        "hit_rate_profile",
        """
        CREATE TABLE IF NOT EXISTS hit_rate_profile (
            player_id VARCHAR NOT NULL,
            market_type VARCHAR NOT NULL,
            "window" VARCHAR NOT NULL,
            hit_pct DOUBLE NOT NULL,
            attempts INTEGER NOT NULL,
            computed_at VARCHAR NOT NULL,
            PRIMARY KEY (player_id, market_type, "window")
        );
        """,
    ),
    (
        "dfs_slate",
        """
        CREATE TABLE IF NOT EXISTS dfs_slate (
            slate_id VARCHAR PRIMARY KEY,
            source VARCHAR NOT NULL,
            date VARCHAR NOT NULL,
            style VARCHAR NOT NULL,
            salary_cap INTEGER NOT NULL,
            roster_slots VARCHAR NOT NULL
        );
        """,
    ),
    (
        "dfs_salary",
        """
        CREATE TABLE IF NOT EXISTS dfs_salary (
            slate_id VARCHAR NOT NULL,
            player_id VARCHAR NOT NULL,
            salary INTEGER NOT NULL,
            proj_pts DOUBLE NOT NULL,
            ceiling DOUBLE NOT NULL,
            floor DOUBLE NOT NULL,
            confidence DOUBLE NOT NULL,
            notes VARCHAR,
            PRIMARY KEY (slate_id, player_id)
        );
        """,
    ),
    (
        "dfs_rule_config",
        """
        CREATE TABLE IF NOT EXISTS dfs_rule_config (
            rule_id VARCHAR PRIMARY KEY,
            slate_id VARCHAR NOT NULL,
            rule_json VARCHAR NOT NULL
        );
        """,
    ),
    (
        "lineup_batch",
        """
        CREATE TABLE IF NOT EXISTS lineup_batch (
            batch_id VARCHAR PRIMARY KEY,
            slate_id VARCHAR NOT NULL,
            generated_at VARCHAR NOT NULL,
            n_lineups INTEGER NOT NULL,
            params_hash VARCHAR NOT NULL
        );
        """,
    ),
    (
        "lineup",
        """
        CREATE TABLE IF NOT EXISTS lineup (
            batch_id VARCHAR NOT NULL,
            idx INTEGER NOT NULL,
            players_json VARCHAR NOT NULL,
            total_salary INTEGER NOT NULL,
            proj_pts DOUBLE NOT NULL,
            exposures_json VARCHAR NOT NULL,
            PRIMARY KEY (batch_id, idx)
        );
        """,
    ),
    (
        "draft_prospect",
        """
        CREATE TABLE IF NOT EXISTS draft_prospect (
            player_id VARCHAR PRIMARY KEY,
            draft_class INTEGER NOT NULL,
            school VARCHAR,
            pff_style_warp DOUBLE,
            board_rank INTEGER,
            adp DOUBLE,
            notes_text VARCHAR
        );
        """,
    ),
    (
        "draft_factor",
        """
        CREATE TABLE IF NOT EXISTS draft_factor (
            draft_id VARCHAR NOT NULL,
            pick_no INTEGER NOT NULL,
            player_id VARCHAR NOT NULL,
            board_value DOUBLE NOT NULL,
            need_value DOUBLE NOT NULL,
            pos_value DOUBLE NOT NULL,
            warp_expected DOUBLE NOT NULL,
            PRIMARY KEY (draft_id, pick_no)
        );
        """,
    ),
    (
        "ledger_seal",
        """
        CREATE TABLE IF NOT EXISTS ledger_seal (
            seal_id VARCHAR PRIMARY KEY,
            published_at VARCHAR NOT NULL,
            content_hash VARCHAR NOT NULL,
            payload_json VARCHAR NOT NULL
        );
        """,
    ),
    (
        "calibration_check",
        """
        CREATE TABLE IF NOT EXISTS calibration_check (
            seal_id VARCHAR PRIMARY KEY,
            settled_at VARCHAR NOT NULL,
            predicted_p DOUBLE NOT NULL,
            outcome DOUBLE NOT NULL,
            roi_delta DOUBLE NOT NULL,
            band_low DOUBLE NOT NULL,
            band_high DOUBLE NOT NULL
        );
        """,
    ),
)

CANONICAL_SCHEMA_TABLES: tuple[str, ...] = tuple(name for name, _ in CANONICAL_DDL_STATEMENTS)

# Static literal SQL dispatch tables avoid dynamic SQL interpolation in static security scanners.
_DELETE_SQL_BY_TABLE: dict[str, str] = {
    "dim_team": 'DELETE FROM "dim_team"',
    "dim_player": 'DELETE FROM "dim_player"',
    "player_id_xref": 'DELETE FROM "player_id_xref"',
    "fact_schedule": 'DELETE FROM "fact_schedule"',
    "fact_weather": 'DELETE FROM "fact_weather"',
    "fact_team_stats": 'DELETE FROM "fact_team_stats"',
    "fact_player_stats": 'DELETE FROM "fact_player_stats"',
    "fact_ngs_metrics": 'DELETE FROM "fact_ngs_metrics"',
    "prop_market": 'DELETE FROM "prop_market"',
    "prop_rating": 'DELETE FROM "prop_rating"',
    "hit_rate_profile": 'DELETE FROM "hit_rate_profile"',
    "dfs_slate": 'DELETE FROM "dfs_slate"',
    "dfs_salary": 'DELETE FROM "dfs_salary"',
    "dfs_rule_config": 'DELETE FROM "dfs_rule_config"',
    "lineup_batch": 'DELETE FROM "lineup_batch"',
    "lineup": 'DELETE FROM "lineup"',
    "draft_prospect": 'DELETE FROM "draft_prospect"',
    "draft_factor": 'DELETE FROM "draft_factor"',
    "ledger_seal": 'DELETE FROM "ledger_seal"',
    "calibration_check": 'DELETE FROM "calibration_check"',
}

_INSERT_BY_NAME_SQL_BY_TABLE: dict[str, str] = {
    "dim_team": 'INSERT INTO "dim_team" BY NAME SELECT * FROM read_parquet(?)',
    "dim_player": 'INSERT INTO "dim_player" BY NAME SELECT * FROM read_parquet(?)',
    "player_id_xref": 'INSERT INTO "player_id_xref" BY NAME SELECT * FROM read_parquet(?)',
    "fact_schedule": 'INSERT INTO "fact_schedule" BY NAME SELECT * FROM read_parquet(?)',
    "fact_weather": 'INSERT INTO "fact_weather" BY NAME SELECT * FROM read_parquet(?)',
    "fact_team_stats": 'INSERT INTO "fact_team_stats" BY NAME SELECT * FROM read_parquet(?)',
    "fact_player_stats": 'INSERT INTO "fact_player_stats" BY NAME SELECT * FROM read_parquet(?)',
    "fact_ngs_metrics": 'INSERT INTO "fact_ngs_metrics" BY NAME SELECT * FROM read_parquet(?)',
    "prop_market": 'INSERT INTO "prop_market" BY NAME SELECT * FROM read_parquet(?)',
    "prop_rating": 'INSERT INTO "prop_rating" BY NAME SELECT * FROM read_parquet(?)',
    "hit_rate_profile": 'INSERT INTO "hit_rate_profile" BY NAME SELECT * FROM read_parquet(?)',
    "dfs_slate": 'INSERT INTO "dfs_slate" BY NAME SELECT * FROM read_parquet(?)',
    "dfs_salary": 'INSERT INTO "dfs_salary" BY NAME SELECT * FROM read_parquet(?)',
    "dfs_rule_config": 'INSERT INTO "dfs_rule_config" BY NAME SELECT * FROM read_parquet(?)',
    "lineup_batch": 'INSERT INTO "lineup_batch" BY NAME SELECT * FROM read_parquet(?)',
    "lineup": 'INSERT INTO "lineup" BY NAME SELECT * FROM read_parquet(?)',
    "draft_prospect": 'INSERT INTO "draft_prospect" BY NAME SELECT * FROM read_parquet(?)',
    "draft_factor": 'INSERT INTO "draft_factor" BY NAME SELECT * FROM read_parquet(?)',
    "ledger_seal": 'INSERT INTO "ledger_seal" BY NAME SELECT * FROM read_parquet(?)',
    "calibration_check": 'INSERT INTO "calibration_check" BY NAME SELECT * FROM read_parquet(?)',
}


def bootstrap_duckdb_warehouse(db_path: str | Path = ":memory:") -> duckdb.DuckDBPyConnection:
    """Create all canonical Phase P0 domain tables idempotently in DuckDB."""
    target = str(db_path)
    if target != ":memory:":
        Path(target).parent.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(target)
    for _, ddl in CANONICAL_DDL_STATEMENTS:
        conn.execute(ddl)
    return conn


def list_warehouse_tables(conn: duckdb.DuckDBPyConnection) -> list[str]:
    """Return sorted table names present in the main DuckDB schema."""
    rows = conn.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = 'main' ORDER BY table_name"
    ).fetchall()
    return [str(r[0]) for r in rows]


def export_tables_to_parquet(
    conn: duckdb.DuckDBPyConnection,
    out_dir: str | Path,
    tables: Sequence[str] | None = None,
) -> dict[str, Path]:
    """Export requested (or all canonical) tables to Parquet using DuckDB relation API."""
    dest_dir = Path(out_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    selected = tuple(tables) if tables is not None else CANONICAL_SCHEMA_TABLES
    written: dict[str, Path] = {}
    for table in selected:
        if table not in _DELETE_SQL_BY_TABLE:
            raise ValueError(f"Unknown canonical table: {table!r}")
        pq_path = (dest_dir / f"{table}.parquet").resolve()
        conn.table(table).write_parquet(str(pq_path))
        written[table] = pq_path
    return written


def import_parquet_into_duckdb(
    conn: duckdb.DuckDBPyConnection,
    table: str,
    parquet_path: str | Path,
    *,
    replace: bool = False,
) -> int:
    """Validate schema, load Parquet BY NAME atomically, and return imported row count."""
    if table not in _INSERT_BY_NAME_SQL_BY_TABLE:
        raise ValueError(f"Unknown canonical table: {table!r}")
    pq_path = Path(parquet_path).resolve()
    if not pq_path.is_file():
        raise FileNotFoundError(f"Parquet file not found: {pq_path}")

    pq_str = str(pq_path)
    expected_cols = {
        str(r[0])
        for r in conn.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'main' AND table_name = ?",
            [table],
        ).fetchall()
    }
    pq_cols = {
        str(r[0])
        for r in conn.execute(
            "SELECT column_name FROM (DESCRIBE SELECT * FROM read_parquet(?))",
            [pq_str],
        ).fetchall()
    }
    if pq_cols != expected_cols:
        raise ValueError(
            f"Parquet schema mismatch for {table!r}: expected {sorted(expected_cols)}, "
            f"got {sorted(pq_cols)}"
        )

    count_row = conn.execute("SELECT COUNT(*) FROM read_parquet(?)", [pq_str]).fetchone()
    incoming_count = int(count_row[0]) if count_row else 0

    conn.begin()
    try:
        if replace:
            conn.execute(_DELETE_SQL_BY_TABLE[table])
        conn.execute(_INSERT_BY_NAME_SQL_BY_TABLE[table], [pq_str])
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return incoming_count


def seal_ledger_payload_sha256(payload: Mapping[str, Any]) -> tuple[str, str]:
    """Serialize payload deterministically and return (content_hash, canonical_json)."""
    canonical_json = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )
    content_hash = hashlib.sha256(canonical_json.encode("ascii")).hexdigest()
    return content_hash, canonical_json
