#!/usr/bin/env python3
"""pg_load — mirror the SQLite corpora into Postgres (Neon) with schema written from the source.

Reads the DSN from --dsn or $DATABASE_URL / $NEON_DATABASE_URL. Types are mapped from SQLite declared types,
COPY is used for the rows, and an index is created on the same keys the local schema uses. Re-running with
--replace drops and recreates the table.

  DATABASE_URL=postgres://… python3 pg_load.py --db ladders.db --tables ladder
  python3 pg_load.py --db tape.db --tables tape --dsn postgres://… --schema intel

Needs psycopg 3: /opt/data/pgvenv/bin/python (stdlib python here has no pip).
"""
import argparse, os, pathlib, sqlite3, sys

import psycopg

TYPE = {"INTEGER": "bigint", "REAL": "double precision", "TEXT": "text", "BLOB": "bytea", "NUMERIC": "numeric"}


def map_type(t):
    return TYPE.get((t or "TEXT").split("(")[0].upper(), "text")


def mirror(db_path, tables, dsn, schema, replace):
    lite = sqlite3.connect(db_path)
    with psycopg.connect(dsn, connect_timeout=25) as pg:
        pg.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
        for t in tables:
            cols = lite.execute(f"PRAGMA table_info({t})").fetchall()
            if not cols:
                print(f"  {t}: not in {db_path}", file=sys.stderr)
                continue
            if replace:
                pg.execute(f'DROP TABLE IF EXISTS "{schema}"."{t}"')
            collist = ", ".join(f'"{c[1]}" {map_type(c[2])}' for c in cols)
            pg.execute(f'CREATE TABLE IF NOT EXISTS "{schema}"."{t}" ({collist})')
            n = 0
            with pg.cursor().copy(f'COPY "{schema}"."{t}" FROM STDIN') as cp:
                for row in lite.execute(f"SELECT * FROM {t}"):
                    cp.write_row(row)
                    n += 1
            pg.commit()
            print(f"  {t}: {n} rows -> {schema}.{t}")
            for c in cols:
                if c[1] in ("ts", "market", "event_id", "fixture", "series"):
                    pg.execute(f'CREATE INDEX IF NOT EXISTS "ix_{t}_{c[1]}" ON "{schema}"."{t}" ("{c[1]}")')
            pg.commit()


def main():
    ap = argparse.ArgumentParser(description="SQLite -> Postgres mirror")
    ap.add_argument("--db", required=True)
    ap.add_argument("--tables", nargs="+", required=True)
    ap.add_argument("--dsn", default=os.environ.get("DATABASE_URL") or os.environ.get("NEON_DATABASE_URL"))
    ap.add_argument("--schema", default="intel")
    ap.add_argument("--replace", action="store_true")
    a = ap.parse_args()
    if not a.dsn:
        sys.exit("no DSN: pass --dsn or set DATABASE_URL / NEON_DATABASE_URL")
    if not pathlib.Path(a.db).exists():
        sys.exit(f"{a.db} not found")
    host = a.dsn.split("@")[-1].split("/")[0]
    print(f"loading {a.db} -> {host}")
    mirror(a.db, a.tables, a.dsn, a.schema, a.replace)


if __name__ == "__main__":
    main()
