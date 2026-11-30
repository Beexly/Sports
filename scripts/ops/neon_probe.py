#!/usr/bin/env python3
"""Read-only Neon probe: run the doctrine's two read checks against a live branch.

Takes the connection string from $DATABASE_URL or --url-file (default
/opt/data/work/dburl) and never prints it. Read-only by construction: every statement is a
SELECT, so it is safe on `main` and on `bridge-test` alike.

  python scripts/ops/neon_probe.py                 # both checks
  python scripts/ops/neon_probe.py --check recency # gate_decisions only
"""
from __future__ import annotations

import argparse
import os
from datetime import datetime, timezone
from pathlib import Path

try:
    import psycopg
except ImportError:  # pragma: no cover
    raise SystemExit("psycopg not installed: pip install 'psycopg[binary]'")


def _url(path: str) -> str:
    env = os.environ.get("DATABASE_URL", "").strip()
    if env:
        return env
    p = Path(path)
    if not p.is_file():
        raise SystemExit(f"no DATABASE_URL and no url file at {path}")
    return p.read_text(encoding="utf-8").strip()


def _connect(url: str):
    if "sslmode=" not in url:
        url += ("&" if "?" in url else "?") + "sslmode=require"
    # This box has no IPv6 route; Neon publishes AAAA first, which buries the real error
    # under "Network is unreachable". Pin to an A record.
    try:
        import socket
        from urllib.parse import urlsplit, urlunsplit

        parts = urlsplit(url)
        infos = socket.getaddrinfo(parts.hostname, parts.port or 5432, socket.AF_INET, socket.SOCK_STREAM)
        if infos:
            host = parts.hostname
            netloc = parts.netloc.replace(host, host)  # keep credentials in the URL
            url = urlunsplit(parts._replace(netloc=netloc)) + f"&hostaddr={infos[0][4][0]}"
    except Exception:  # noqa: BLE001 - fall back to the URL as given
        pass
    return psycopg.connect(url, connect_timeout=20)


def check_schema(conn) -> int:
    rows = conn.execute(
        """select table_name from information_schema.tables
           where table_schema='public' order by table_name""").fetchall()
    required = {"picks", "picks_snapshot", "gate_decisions", "player_game_stats",
                "historical_games", "odds_line_snapshots", "closing_lines"}
    names = {r[0] for r in rows}
    missing = sorted(required - names)
    print(f"public tables: {len(names)}")
    print("expected tables missing:", missing or "none")
    return 1 if missing else 0


def check_recency(conn) -> int:
    """Is a stale writer still emitting? The doctrine's F7 check, verbatim."""
    rows = conn.execute(
        """select "modelVersion", count(*) from public.gate_decisions
           where "evaluatedAt" > now() - interval '30 minutes'
           group by 1 order by 2 desc""").fetchall()
    if not rows:
        print("gate_decisions last 30 min: 0 rows (no live writer)")
        return 0
    for version, n in rows:
        flag = "  <-- GHOST WRITER, still live" if str(version).startswith("v5.3.0") else ""
        print(f"gate_decisions last 30 min: {version} x{n}{flag}")
    return 1 if any(str(v).startswith("v5.3.0") for v, _ in rows) else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url-file", default="/opt/data/work/dburl")
    ap.add_argument("--check", choices=["schema", "recency", "all"], default="all")
    args = ap.parse_args()
    url = _url(args.url_file)
    print(f"probe at {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    with _connect(url) as conn:
        conn.read_only = True
        rc = 0
        if args.check in ("schema", "all"):
            rc |= check_schema(conn)
        if args.check in ("recency", "all"):
            rc |= check_recency(conn)
    print("PASS" if rc == 0 else "ATTENTION")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
