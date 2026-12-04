"""Unit tests for clean-room GSE Platform Phase P0 DuckDB warehouse & scoring."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
import sys

import duckdb
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from gse_platform_p0 import (  # noqa: E402
    APPROVED_PUBLIC_FEEDS,
    CANONICAL_SCHEMA_TABLES,
    PublicFeedSpec,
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


def test_duckdb_warehouse_bootstraps_idempotently_and_roundtrips_parquet(tmp_path: Path) -> None:
    db_file = tmp_path / "gse_p0.duckdb"
    conn = bootstrap_duckdb_warehouse(db_file)
    try:
        tables = set(list_warehouse_tables(conn))
        assert len(CANONICAL_SCHEMA_TABLES) == 20
        assert set(CANONICAL_SCHEMA_TABLES).issubset(tables)

        player_row = (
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
        )
        conn.execute("INSERT INTO dim_player VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", player_row)

        # Idempotent re-bootstrap preserves existing tables and rows
        conn.close()
        conn = bootstrap_duckdb_warehouse(db_file)
        assert conn.execute("SELECT * FROM dim_player").fetchall() == [player_row]

        xref_rows = build_player_xref_record(
            canonical_player_id="plr_001",
            ids_by_source={
                "gsis_id": "00-0036900",
                "espn_athlete_id": 4362628,
                "sleeper_id": "7564",
            },
        )
        conn.executemany("INSERT INTO player_id_xref VALUES (?, ?, ?)", xref_rows)

        # UNIQUE(source, source_id) prevents ambiguous provider-to-player mappings
        with pytest.raises(duckdb.ConstraintException):
            conn.execute("INSERT INTO player_id_xref VALUES (?, ?, ?)", ("plr_002", "sleeper_id", "7564"))

        pq_dir = tmp_path / "parquet"
        exported = export_tables_to_parquet(conn, pq_dir, tables=["dim_player", "player_id_xref"])
        assert exported["dim_player"].is_file()
        assert exported["player_id_xref"].is_file()
    finally:
        conn.close()

    # Fresh DB loads exported Parquet cleanly and checks exact row fidelity
    conn2 = bootstrap_duckdb_warehouse(":memory:")
    try:
        loaded_players = import_parquet_into_duckdb(conn2, "dim_player", pq_dir / "dim_player.parquet")
        loaded_xref = import_parquet_into_duckdb(conn2, "player_id_xref", pq_dir / "player_id_xref.parquet")
        assert loaded_players == 1
        assert loaded_xref == 3
        assert conn2.execute("SELECT * FROM dim_player").fetchall() == [player_row]
        assert conn2.execute(
            "SELECT player_id, source, source_id FROM player_id_xref ORDER BY source"
        ).fetchall() == xref_rows

        # Failed replace=True load rolls back cleanly without deleting existing rows
        bad_pq = tmp_path / "bad.parquet"
        conn2.execute("COPY (SELECT 'only_one_col' AS wrong_col) TO ? (FORMAT PARQUET)", [str(bad_pq)])
        with pytest.raises(ValueError, match="schema mismatch"):
            import_parquet_into_duckdb(conn2, "dim_player", bad_pq, replace=True)
        assert conn2.execute("SELECT * FROM dim_player").fetchall() == [player_row]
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

    # For exact same player-market, the Under view mirrors all 6 components symmetrically.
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
    assert under.game_total_component == 0.0
    assert under.matchup_component == 0.0
    assert under.l5_hit_rate_component == 0.0
    assert under.season_hit_rate_component == 0.0
    assert under.season_avg_step_component == 0.0
    assert under.l5_avg_step_component == 0.0
    assert under.composite_score == 0.0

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

    with pytest.raises(ValueError, match="game_total_span"):
        compute_composite_prop_rating(
            side="over",
            game_total=44.5,
            defensive_rank=17,
            l5_over_hit_rate=0.6,
            season_over_hit_rate=0.5,
            season_avg=68.0,
            l5_avg=74.0,
            line=70.5,
            game_total_span=0.0,
        )


def test_devig_probability_clamp_quarter_kelly_and_validation() -> None:
    assert abs(american_to_implied_prob(-110) - 0.5238095) < 1e-5
    with pytest.raises(ValueError, match=">= 100"):
        american_to_implied_prob(-50)
    with pytest.raises(ValueError, match=">= 100"):
        american_to_implied_prob(50)

    p_over, p_under = devig_two_way_probs(-110, -110)
    assert abs(p_over - 0.5) < 1e-6
    assert abs(p_under - 0.5) < 1e-6

    assert clamp_model_probability(0.95, 0.50) == 0.70
    assert clamp_model_probability(0.05, 0.50) == 0.30
    with pytest.raises(ValueError, match="market_implied_prob"):
        clamp_model_probability(0.5, 2.0)
    with pytest.raises(ValueError, match="max_delta"):
        clamp_model_probability(0.5, 0.5, max_delta=-0.2)
    with pytest.raises(ValueError, match="finite"):
        clamp_model_probability(float("nan"), 0.5)

    pos = compute_edge_and_quarter_kelly(raw_model_prob=0.90, side_odds=-110, opposite_odds=-110)
    assert pos.clamped_prob == 0.70
    assert pos.edge == 0.20
    assert pos.quarter_kelly_fraction > 0.0
    assert abs(pos.quarter_kelly_fraction - pos.full_kelly_fraction * 0.25) < 1e-5

    with pytest.raises(ValueError, match="kelly_multiplier"):
        compute_edge_and_quarter_kelly(
            raw_model_prob=0.60,
            side_odds=-110,
            opposite_odds=-110,
            kelly_multiplier=0.50,
        )


def test_public_feed_registry_validation_immutability_and_ledger_seal() -> None:
    reg = validate_feed_registry()
    assert reg["paid_feeds_integrated"] == 0
    assert reg["feed_count"] == 7

    with pytest.raises(TypeError):
        APPROVED_PUBLIC_FEEDS[0].required_headers["X-Injected"] = "1"  # type: ignore[index]

    bad_https = (
        *APPROVED_PUBLIC_FEEDS[:-1],
        PublicFeedSpec(
            source_id="fantasyfootballers_wp",
            base_url="https://",
            license_or_terms="public_wp_rest",
            auth_mode="none",
            env_key_name=None,
            required_headers={"Accept": "application/json"},
            join_key="ffb_player_id",
            refresh_cadence="weekly",
        ),
    )
    with pytest.raises(ValueError, match="Invalid HTTPS"):
        validate_feed_registry(bad_https)

    bad_unapproved = (
        *APPROVED_PUBLIC_FEEDS,
        PublicFeedSpec(
            source_id="paid_vendor_feed",
            base_url="https://api.example.com",
            license_or_terms="commercial",
            auth_mode="none",
            env_key_name=None,
            required_headers={},
            join_key="id",
            refresh_cadence="hourly",
        ),
    )
    with pytest.raises(ValueError, match="Unapproved source_id"):
        validate_feed_registry(bad_unapproved)

    with pytest.raises(ValueError, match="Duplicate normalized xref"):
        build_player_xref_record(
            canonical_player_id="plr_001",
            ids_by_source={"GSIS_ID": "00-1", "gsis_id": "00-2"},
        )

    h1, j1 = seal_ledger_payload_sha256({"b": 2, "a": 1})
    h2, j2 = seal_ledger_payload_sha256({"a": 1, "b": 2})
    expected_canonical = '{"a":1,"b":2}'
    expected_hash = hashlib.sha256(expected_canonical.encode("ascii")).hexdigest()
    assert j1 == expected_canonical and j2 == expected_canonical
    assert h1 == expected_hash and h2 == expected_hash
    h3, _ = seal_ledger_payload_sha256({"a": 1, "b": 3})
    assert h3 != h1

    with pytest.raises(ValueError):
        seal_ledger_payload_sha256({"bad": math.nan})
