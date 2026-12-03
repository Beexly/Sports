#!/usr/bin/env python3
"""Isolated DuckDB Prop-CLV audit table builder with hard Zero-Bookmaker-Anchoring lock.

Sportsbook/DFS closing lines are strictly quarantined inside `audit_only.prop_clv_audit`
for post-hoc `/ev`, prop-CLV, and settlement verification. Exporting these columns as
model priors or training features is permanently forbidden (`PermissionError`).
"""

from __future__ import annotations

import pathlib
from typing import Any, Sequence

import duckdb

MODEL_PRIOR_EXPORT_FORBIDDEN = True
FORBIDDEN_PURPOSES = frozenset({"training", "prior", "model_feature", "feature_store"})


def american_to_implied_prob(odds: int) -> float:
    if odds == 0:
        raise ValueError("American odds cannot be 0")
    if odds > 0:
        return 100.0 / (float(odds) + 100.0)
    return float(-odds) / (float(-odds) + 100.0)


def devig_two_way(over_odds: int, under_odds: int) -> tuple[float, float]:
    p_o = american_to_implied_prob(over_odds)
    p_u = american_to_implied_prob(under_odds)
    total = p_o + p_u
    return p_o / total, p_u / total


def build_isolated_prop_clv_db(
    rows: Sequence[dict[str, Any]],
    db_path: str | pathlib.Path,
    parquet_out: str | pathlib.Path | None = None,
) -> dict[str, Any]:
    """Create isolated `audit_only.prop_clv_audit` DuckDB table & compute de-vigged CLV."""
    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS audit_only;")
        con.execute("DROP TABLE IF EXISTS audit_only.prop_clv_audit;")
        con.execute(
            """
            CREATE TABLE audit_only.prop_clv_audit (
                pick_id VARCHAR PRIMARY KEY,
                game_id VARCHAR NOT NULL,
                player_id VARCHAR NOT NULL,
                market VARCHAR NOT NULL,
                side VARCHAR NOT NULL,
                model_prob DOUBLE NOT NULL,
                open_fair_prob DOUBLE NOT NULL,
                close_fair_prob DOUBLE NOT NULL,
                clv_vs_close DOUBLE NOT NULL,
                settled_hit INTEGER
            );
            """
        )
        for r in rows:
            p_open_o, p_open_u = devig_two_way(int(r["open_over_odds"]), int(r["open_under_odds"]))
            p_close_o, p_close_u = devig_two_way(int(r["close_over_odds"]), int(r["close_under_odds"]))
            side = str(r["side"]).lower()
            if side not in {"over", "under"}:
                raise ValueError(f"Unsupported side {side!r}")
            open_fair = p_open_o if side == "over" else p_open_u
            close_fair = p_close_o if side == "over" else p_close_u
            clv = float(r["model_prob"]) - close_fair
            con.execute(
                "INSERT INTO audit_only.prop_clv_audit VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    str(r["pick_id"]),
                    str(r["game_id"]),
                    str(r["player_id"]),
                    str(r["market"]),
                    side,
                    float(r["model_prob"]),
                    float(open_fair),
                    float(close_fair),
                    float(clv),
                    r.get("settled_hit"),
                ],
            )
        if parquet_out is not None:
            out_p = pathlib.Path(parquet_out)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            con.execute(
                f"COPY audit_only.prop_clv_audit TO '{out_p.as_posix()}' (FORMAT PARQUET);"
            )
        summary = con.execute(
            "SELECT COUNT(*), AVG(clv_vs_close), AVG(CASE WHEN clv_vs_close > 0 THEN 1.0 ELSE 0.0 END) "
            "FROM audit_only.prop_clv_audit;"
        ).fetchone()
        return {
            "schema": "audit_only",
            "table": "audit_only.prop_clv_audit",
            "row_count": int(summary[0]),
            "mean_clv_vs_close": round(float(summary[1] or 0.0), 6),
            "positive_clv_rate": round(float(summary[2] or 0.0), 4),
            "model_prior_export_forbidden": MODEL_PRIOR_EXPORT_FORBIDDEN,
        }
    finally:
        con.close()


def read_prop_clv_audit(db_path: str | pathlib.Path, purpose: str) -> list[dict[str, Any]]:
    """Fail-closed reader: allows only settlement/ev_audit/clv_report; blocks model priors."""
    norm = purpose.strip().lower()
    if norm in FORBIDDEN_PURPOSES or norm not in {"settlement", "ev_audit", "clv_report"}:
        raise PermissionError(
            f"Zero-Bookmaker-Anchoring violation: purpose={purpose!r} is forbidden from reading prop odds."
        )
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        cur = con.execute("SELECT * FROM audit_only.prop_clv_audit ORDER BY pick_id;")
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        con.close()
