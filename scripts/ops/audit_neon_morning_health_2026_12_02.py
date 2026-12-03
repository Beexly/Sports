"""Strictly read-only Neon morning health & ghost-writer audit (outside quiet window)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import psycopg2

WT = Path(r"C:\Users\Garrett\Sports-worktrees\antigravity-full-rollout-2026-12-01")
ROOT_ENV = Path(r"C:\Users\Garrett\Sports\.env.local")
WT_ENV = WT / ".env.local"
OUT_PATH = WT / "docs" / "ops" / "neon_morning_health_audit_2026_12_02.json"


def _load_db_url() -> str:
    for env_path in (ROOT_ENV, WT_ENV):
        if not env_path.is_file():
            continue
        for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            if k.strip() == "DATABASE_URL":
                return v.strip().strip('"').strip("'")
    raise RuntimeError("DATABASE_URL not found in env files")


def main() -> int:
    report: dict[str, Any] = {
        "generated_at_cst": datetime.now().strftime("%Y-%m-%d %H:%M:%S CST"),
        "read_only": True,
        "status": "unknown",
    }
    try:
        db_url = _load_db_url()
        conn = psycopg2.connect(
            db_url,
            connect_timeout=15,
        )
        conn.set_session(readonly=True)
        try:
            with conn.cursor() as cur:
                cur.execute("SET statement_timeout = 45000")
                cur.execute(
                    """
                    SELECT
                      COALESCE("modelVersion", 'NULL') AS model_version,
                      COALESCE(result::text, 'PENDING') AS result,
                      COALESCE(tier::text, 'NULL') AS tier,
                      "isPublished" AS is_published,
                      COUNT(*) AS cnt,
                      MAX("generatedAt") AS latest_generated_at
                    FROM public.picks
                    WHERE "generatedAt" >= NOW() - INTERVAL '7 days'
                    GROUP BY 1, 2, 3, 4
                    ORDER BY cnt DESC, model_version ASC
                    """
                )
                picks_rows = cur.fetchall()

                cur.execute(
                    """
                    SELECT
                      MAX(valid_from) AS latest_snapshot_at,
                      COUNT(*) FILTER (WHERE valid_from >= NOW() - INTERVAL '7 days') AS snapshots_7d,
                      COUNT(*) FILTER (WHERE is_current = true AND valid_from >= NOW() - INTERVAL '7 days') AS current_snapshots_7d
                    FROM public.picks_snapshot
                    """
                )
                snap_row = cur.fetchone()

                cur.execute("SELECT MAX(\"fetchedAt\") FROM public.odds")
                max_odds_at = cur.fetchone()[0]
                cur.execute(
                    """
                    SELECT COUNT(*)
                    FROM public.odds
                    WHERE "fetchedAt" >= NOW() - INTERVAL '48 hours'
                    """
                )
                rows_48h = int(cur.fetchone()[0] or 0)

                report["status"] = "ok"
                report["odds"] = {
                    "latest_fetched_at": str(max_odds_at) if max_odds_at else None,
                    "rows_48h": rows_48h,
                }
                report["picks_last_7d_by_model_result_tier"] = [
                    {
                        "modelVersion": str(r[0]),
                        "result": str(r[1]),
                        "tier": str(r[2]),
                        "isPublished": bool(r[3]),
                        "count": int(r[4]),
                        "latestGeneratedAt": str(r[5]) if r[5] else None,
                    }
                    for r in picks_rows
                ]
                report["picks_snapshot"] = {
                    "latest_snapshot_at": str(snap_row[0]) if snap_row and snap_row[0] else None,
                    "snapshots_7d": int(snap_row[1] or 0) if snap_row else 0,
                    "current_snapshots_7d": int(snap_row[2] or 0) if snap_row else 0,
                }
        finally:
            conn.close()
    except Exception as exc:
        report["status"] = "error"
        report["error_type"] = type(exc).__name__
        report["error_message"] = str(exc)[:300]

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=True), encoding="ascii")
    print(json.dumps({"status": report["status"], "out": str(OUT_PATH)}, ensure_ascii=True))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
