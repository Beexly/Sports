"""Tests for isolated DuckDB Prop-CLV audit & Zero-Bookmaker-Anchoring guard."""

from __future__ import annotations

import pathlib
import sys

import duckdb
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts" / "ops"))
import prop_clv_audit_duckdb as audit  # noqa: E402


def test_prop_clv_audit_isolation_and_devig_math(tmp_path: pathlib.Path) -> None:
    db_file = tmp_path / "prop_audit.duckdb"
    pq_file = tmp_path / "prop_audit.parquet"
    rows = [
        {
            "pick_id": "p1",
            "game_id": "2025_12_CAR_TB",
            "player_id": "pl_1",
            "market": "passing_yards",
            "side": "over",
            "model_prob": 0.56,
            "open_over_odds": -110,
            "open_under_odds": -110,
            "close_over_odds": -125,
            "close_under_odds": 105,
            "settled_hit": 1,
        },
        {
            "pick_id": "p2",
            "game_id": "2025_12_CAR_TB",
            "player_id": "pl_2",
            "market": "receiving_yards",
            "side": "under",
            "model_prob": 0.49,
            "open_over_odds": -110,
            "open_under_odds": -110,
            "close_over_odds": -130,
            "close_under_odds": 108,
            "settled_hit": 0,
        },
    ]
    res = audit.build_isolated_prop_clv_db(rows, db_file, parquet_out=pq_file)
    assert res["row_count"] == 2
    assert res["model_prior_export_forbidden"] is True
    assert pq_file.exists()

    # Allowed audit read succeeds and verifies both over (p1) & under (p2) de-vig + CLV math
    fetched = audit.read_prop_clv_audit(db_file, purpose="clv_report")
    assert len(fetched) == 2
    p1, p2 = fetched[0], fetched[1]
    assert p1["side"] == "over"
    assert 0.52 <= p1["close_fair_prob"] <= 0.54
    assert p1["clv_vs_close"] == pytest.approx(0.56 - p1["close_fair_prob"], abs=1e-6)
    assert p2["side"] == "under"
    assert 0.45 <= p2["close_fair_prob"] <= 0.48
    assert p2["clv_vs_close"] == pytest.approx(0.49 - p2["close_fair_prob"], abs=1e-6)

    # Verify Parquet round-trip directly via DuckDB read_parquet
    pq_con = duckdb.connect(":memory:")
    try:
        pq_rows = pq_con.execute(
            "SELECT pick_id, side, close_fair_prob, clv_vs_close FROM read_parquet(?) ORDER BY pick_id;",
            [str(pq_file)],
        ).fetchall()
    finally:
        pq_con.close()
    assert len(pq_rows) == 2
    assert pq_rows[0][0] == "p1"
    assert pq_rows[0][2] == pytest.approx(p1["close_fair_prob"], abs=1e-6)
    assert pq_rows[1][0] == "p2"
    assert pq_rows[1][3] == pytest.approx(p2["clv_vs_close"], abs=1e-6)

    # Forbidden training/prior read MUST raise PermissionError
    for bad in ("training", "prior", "model_feature", "feature_store"):
        with pytest.raises(PermissionError):
            audit.read_prop_clv_audit(db_file, purpose=bad)
