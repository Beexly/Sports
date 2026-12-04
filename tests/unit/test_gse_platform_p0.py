"""Unit tests for clean-room GSE Platform Phase P0 DuckDB warehouse & scoring."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from gse_platform_p0 import (  # noqa: E402
    CANONICAL_SCHEMA_TABLES,
    american_to_implied_prob,
    bootstrap_duckdb_warehouse,
    build_player_xref_record,
    clamp_model_probability,
    compute_composite_prop_rating,
    compute_edge_and_quarter_kelly,
    devig_two_way_probs,
    export_tables_to_parquet,
    import_parquet_into_duckdb,
    list_warehouse_tables,
    seal_ledger_payload_sha256,
    validate_feed_registry,
)


def test_duckdb_warehouse_bootstraps_all_20_tables_and_roundtrips_parquet(tmp_path: Path) -> None:
    db_file = tmp_path / "gse_p0.duckdb"
    conn = bootstrap_duckdb_warehouse(db_file)
    try:
        tables = set(list_warehouse_tables(conn))
        assert len(CANONICAL_SCHEMA_TABLES) == 20
        assert set(CANONICAL_SCHEMA_TABLES).issubset(tables)

        # Idempotent re-bootstrap succeeds without error
        conn.close()
        conn = bootstrap_duckdb_warehouse(db_file)

        conn.execute(
            "INSERT INTO dim_player VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                "plr_001",
                "00-0036900",
                "Ja'Marr Chase",
                "Ja'Marr",
                "Chase",
                "WR",
                "LSU",
                2021,
                72,
                201,
                "2000-03-01",
                1,
            ),
        )
        xref_rows = build_player_xref_record(
            canonical_player_id="plr_001",
            ids_by_source={
                "gsis_id": "00-0036900",
                "espn_athlete_id": 4362628,
                "sleeper_id": "7564",
            },
        )
        conn.executemany("INSERT INTO player_id_xref VALUES (?, ?, ?)", xref_rows)

        pq_dir = tmp_path / "parquet"
        exported = export_tables_to_parquet(conn, pq_dir, tables=["dim_player", "player_id_xref"])
        assert exported["dim_player"].is_file()
        assert exported["player_id_xref"].is_file()
    finally:
        conn.close()

    # Fresh DB loads exported Parquet cleanly
    conn2 = bootstrap_duckdb_warehouse(":memory:")
    try:
        loaded_players = import_parquet_into_duckdb(conn2, "dim_player", pq_dir / "dim_player.parquet")
        loaded_xref = import_parquet_into_duckdb(conn2, "player_id_xref", pq_dir / "player_id_xref.parquet")
        assert loaded_players == 1
        assert loaded_xref == 3
    finally:
        conn2.close()


def test_composite_prop_rating_worked_example_and_over_under_symmetry() -> None:
    over = compute_composite_prop_rating(
        side="over",
        game_total=56.5,
        defensive_rank=32,
        l5_over_hit_rate=1.0,
        season_over_hit_rate=1.0,
        season_avg=82.5,
        l5_avg=91.0,
        line=72.5,
    )
    assert over.game_total_component == 100.0
    assert over.matchup_component == 100.0
    assert over.l5_hit_rate_component == 100.0
    assert over.season_hit_rate_component == 100.0
    assert over.season_avg_step_component == 100.0
    assert over.l5_avg_step_component == 100.0
    assert over.composite_score == 100.0

    # For exact same player-market, the Under view mirrors non-GT components symmetrically.
    under = compute_composite_prop_rating(
        side="under",
        game_total=56.5,
        defensive_rank=32,
        l5_over_hit_rate=1.0,
        season_over_hit_rate=1.0,
        season_avg=82.5,
        l5_avg=91.0,
        line=72.5,
    )
    assert under.game_total_component == 100.0
    assert under.matchup_component == 0.0
    assert under.l5_hit_rate_component == 0.0
    assert under.season_hit_rate_component == 0.0
    assert under.season_avg_step_component == 0.0
    assert under.l5_avg_step_component == 0.0
    assert under.composite_score == 15.0

    # Partial worked example: exact linear combination check
    mid = compute_composite_prop_rating(
        side="over",
        game_total=44.5,
        defensive_rank=17,
        l5_over_hit_rate=0.60,
        season_over_hit_rate=0.50,
        season_avg=68.0,
        l5_avg=74.0,
        line=70.5,
    )
    expected = (
        0.15 * mid.game_total_component
        + 0.20 * mid.matchup_component
        + 0.20 * 60.0
        + 0.15 * 50.0
        + 0.10 * 0.0
        + 0.20 * 100.0
    )
    assert abs(mid.composite_score - expected) < 1e-3


def test_devig_probability_clamp_quarter_kelly_and_public_feeds() -> None:
    assert abs(american_to_implied_prob(-110) - 0.5238095) < 1e-5
    p_over, p_under = devig_two_way_probs(-110, -110)
    assert abs(p_over - 0.5) < 1e-6
    assert abs(p_under - 0.5) < 1e-6

    # Raw extreme model prob clamped to market +- 0.20
    assert clamp_model_probability(0.95, 0.50) == 0.70
    assert clamp_model_probability(0.05, 0.50) == 0.30

    pos = compute_edge_and_quarter_kelly(raw_model_prob=0.90, side_odds=-110, opposite_odds=-110)
    assert pos.clamped_prob == 0.70
    assert pos.edge == 0.20
    assert pos.quarter_kelly_fraction > 0.0
    assert abs(pos.quarter_kelly_fraction - pos.full_kelly_fraction * 0.25) < 1e-5

    neg = compute_edge_and_quarter_kelly(raw_model_prob=0.45, side_odds=-110, opposite_odds=-110)
    assert neg.edge < 0.0
    assert neg.quarter_kelly_fraction == 0.0

    reg = validate_feed_registry()
    assert reg["paid_feeds_integrated"] == 0
    assert reg["feed_count"] == 7

    h1, j1 = seal_ledger_payload_sha256({"b": 2, "a": 1})
    h2, j2 = seal_ledger_payload_sha256({"a": 1, "b": 2})
    assert len(h1) == 64
    assert h1 == h2 and j1 == j2
