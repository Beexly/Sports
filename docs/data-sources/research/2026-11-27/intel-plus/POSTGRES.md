# Postgres mirror (Neon, project `sports-db`)

One paragraph: the corpora now mirror into Neon so they survive the box and are queryable from anywhere.
`engines/pg_load.py` writes the schema from the SQLite source, COPYs the rows, and indexes the join keys;
the loader runs from `/opt/data/pgvenv/bin/python` because the Hermes runtime venv has no pip. SQLite stays
the write source - the pollers keep writing locally - and the mirror is a snapshot, refreshed on demand.

## Verified loads, 2026-11-27

| table | rows | target |
|---|---|---|
| `intel.ladder` | 228,677 | Kalshi + Polymarket + Pinnacle, four sports |
| `intel.splits` | 41,204 | 12 books, public money and ticket share |
| `intel.rule` | 144 | 6 books, verbatim quote + URL |

Database size 49 MB. Counts confirmed by `select count(*)` on Neon, not from the local file.

## Use

```sh
export DATABASE_URL=postgresql://...@ep-...-pooler.c-7.us-east-1.aws.neon.tech/neondb
/opt/data/pgvenv/bin/python engines/pg_load.py --db engines/ladders.db --tables ladder --schema intel --replace
```

`NEON_DATABASE_URL` is set in `/opt/data/.env`, so `pg_load.py` picks it up with no arguments. Schema is
`intel` - `public` is left alone on both projects.

## Why not write straight to Postgres

The pollers run at ~470 rows/s. Neon's pooler handles that, but a dropped connection mid-poll loses the
cycle, while SQLite buffers locally and never blocks. Snapshot-and-load keeps the hot path dumb and the
mirror consistent.

## Projects

| project | use |
|---|---|
| `sports-db` (wild-tooth-31983487) | the intel mirror, schema `intel` |
| `gse-postgres` (summer-brook-99380762) | the product database, untouched by this run |
