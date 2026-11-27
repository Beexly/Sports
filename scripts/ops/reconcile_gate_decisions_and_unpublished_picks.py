"""Reconcile desynced gate_decisions vs unpublished picks and prune exact duplicates.

Safe by default: --dry-run inspects Neon PostgreSQL read-only (counts desynced
PUBLISHED gate_decisions linked to picks with isPublished=false, plus exact
duplicate gate_decisions rows) without mutating any table.

Passing --execute additionally requires --confirm-reconcile RECONCILE_GATE_DECISIONS
and wraps the status repair + duplicate pruning in a single transaction.
"""
from __future__ import annotations

import argparse
import json
import os
from typing import Any

CONFIRM_TOKEN = "RECONCILE_GATE_DECISIONS"

DESYNC_COUNT_SQL = """
SELECT
  COUNT(*)::bigint AS total_desynced,
  COUNT(*) FILTER (WHERE gd."modelVersion" = 'v5.3.1')::bigint AS v531_desynced
FROM public.gate_decisions gd
INNER JOIN public.picks p ON p.id = gd."pickId"
WHERE gd.status = 'PUBLISHED'
  AND p."isPublished" = FALSE;
""".strip()

DUPLICATE_COUNT_SQL = """
WITH ranked AS (
  SELECT
    id,
    ROW_NUMBER() OVER (
      PARTITION BY
        "gameId",
        COALESCE("pickId", ''),
        status,
        "reasonCode",
        "modelVersion",
        "isBootstrap",
        reason
      ORDER BY "evaluatedAt" DESC, id DESC
    ) AS rn
  FROM public.gate_decisions
)
SELECT
  (SELECT COUNT(*)::bigint FROM public.gate_decisions) AS total_rows,
  COUNT(*) FILTER (WHERE rn > 1)::bigint AS duplicate_rows
FROM ranked;
""".strip()

RECONCILE_DESYNC_SQL = """
UPDATE public.gate_decisions gd
SET
  status = 'GATED',
  "reasonCode" = 'PUBLICATION_GATE_HELD',
  reason = LEFT(
    CONCAT(
      'Reconciled unpublished pick (',
      p."pickType"::text,
      ' ',
      p.selection,
      '): prior gate_decisions status=PUBLISHED while picks.isPublished=false'
    ),
    240
  )
FROM public.picks p
WHERE p.id = gd."pickId"
  AND gd.status = 'PUBLISHED'
  AND p."isPublished" = FALSE;
""".strip()

DEDUPE_SQL = """
WITH ranked AS (
  SELECT
    id,
    ROW_NUMBER() OVER (
      PARTITION BY
        "gameId",
        COALESCE("pickId", ''),
        status,
        "reasonCode",
        "modelVersion",
        "isBootstrap",
        reason
      ORDER BY "evaluatedAt" DESC, id DESC
    ) AS rn
  FROM public.gate_decisions
)
DELETE FROM public.gate_decisions gd
USING ranked r
WHERE gd.id = r.id
  AND r.rn > 1;
""".strip()


def validate_execute_args(execute: bool, confirm_token: str) -> None:
    if execute and confirm_token != CONFIRM_TOKEN:
        raise ValueError(
            f"Refusing --execute without exact --confirm-reconcile {CONFIRM_TOKEN}"
        )


def run_reconciliation(
    conn: Any,
    *,
    execute: bool = False,
    confirm_token: str = "",
) -> dict[str, Any]:
    validate_execute_args(execute, confirm_token)

    with conn.cursor() as cur:
        cur.execute(DESYNC_COUNT_SQL)
        desync_row = cur.fetchone()
        total_desynced = int(desync_row[0] or 0)
        v531_desynced = int(desync_row[1] or 0)

        cur.execute(DUPLICATE_COUNT_SQL)
        dup_row = cur.fetchone()
        total_rows = int(dup_row[0] or 0)
        duplicate_rows = int(dup_row[1] or 0)

    report: dict[str, Any] = {
        "mode": "execute" if execute else "dry-run",
        "total_gate_decisions": total_rows,
        "desynced_published_decisions": total_desynced,
        "desynced_v531_decisions": v531_desynced,
        "exact_duplicate_rows": duplicate_rows,
        "desynced_updated": 0,
        "duplicates_deleted": 0,
    }

    if not execute:
        return report

    with conn.cursor() as cur:
        cur.execute(RECONCILE_DESYNC_SQL)
        report["desynced_updated"] = max(0, int(cur.rowcount or 0))
        cur.execute(DEDUPE_SQL)
        report["duplicates_deleted"] = max(0, int(cur.rowcount or 0))
    conn.commit()
    return report


def _connect_pg(database_url: str) -> Any:
    try:
        import psycopg  # type: ignore[import-not-found]

        return psycopg.connect(database_url)
    except ImportError:
        import psycopg2  # type: ignore[import-not-found]

        return psycopg2.connect(database_url)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit or reconcile gate_decisions vs unpublished picks and duplicate rows."
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Apply transactional UPDATE + DELETE instead of read-only dry-run.",
    )
    parser.add_argument(
        "--confirm-reconcile",
        default="",
        help=f"Required when --execute is set: {CONFIRM_TOKEN}",
    )
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL_UNPOOLED") or os.environ.get("DATABASE_URL", ""),
        help="PostgreSQL connection string (defaults to DATABASE_URL_UNPOOLED / DATABASE_URL).",
    )
    args = parser.parse_args(argv)

    validate_execute_args(args.execute, args.confirm_reconcile)
    if not args.database_url:
        raise SystemExit("DATABASE_URL_UNPOOLED / DATABASE_URL is not configured")

    conn = _connect_pg(args.database_url)
    try:
        report = run_reconciliation(
            conn,
            execute=args.execute,
            confirm_token=args.confirm_reconcile,
        )
    finally:
        conn.close()

    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
