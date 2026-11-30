# DuckDB ecosystem vetting (2026-11-30)

Vetted against the `repo-list-vetting` protocol: fresh `gh api` metadata, licence
gate, runtime boundary, then a verdict. We already run DuckDB 2.0.1 — the
`ASOF JOIN` causal lane in `intelligence/corpus/wave_u_pageindex_lightrag_docling_stack.py`
is built on it — so this is about extensions, not adoption of the engine.

| Repo | Stars | Last push | Licence | Archived | Language |
|---|---|---|---|---|---|
| duckdb/duckdb | 43,500 | 2026-11-29 | MIT | no | C++ |
| duckdb/ducklake | 3,399 | 2026-11-27 | MIT | no | C++ |
| duckdb/pg_duckdb | 3,321 | 2026-11-23 | MIT | no | C++ |
| duckdb/dbt-duckdb | 1,377 | 2026-11-26 | Apache-2.0 | no | Python |
| duckdb/duckdb-spatial | 725 | 2026-11-25 | MIT | no | C |
| duckdb/duckdb-iceberg | 454 | 2026-11-27 | MIT | no | C++ |
| duckdb/duckdb-vss | 272 | 2026-11-25 | MIT | no | C++ |
| duckdb/duckdb-python | 207 | 2026-11-24 | MIT | no | Python |
| duckdb/duckdb-httpfs | 65 | 2026-11-27 | MIT | no | C++ |

Every licence is permissive (MIT, one Apache-2.0), nothing archived, everything
pushed inside the last week. The licence gate does not block any of them, which
is unusual for a pasted list and worth stating plainly.

## Verdicts

**duckdb/duckdb — ALREADY ADOPTED.** `duckdb==2.0.1` is a declared dependency and
the ASOF JOIN lane depends on it. No action.

**duckdb/duckdb-httpfs — ADOPT.** Runtime boundary: reads Parquet/JSON over
HTTP(S) and S3 directly, so the GCS `live/` artifacts (24 objects, 57 MiB of
dossiers, EV board, context snapshots) can be queried in place instead of being
downloaded first. That removes a copy step from every audit. Installs as an
extension, no code change to the site.

**duckdb/ducklake — CONCEPT ADOPT, DEFERRED.** An open lakehouse table format on
DuckDB. The odds archive currently lives in Neon (`odds_line_snapshots`,
6,230,969 rows) and in local CSVs. DuckLake is the right target *if* that archive
moves to files. Trigger: when archive queries start competing with the serving
database, or when we need time travel over odds snapshots at file cost. Not
before — the same "boring technology" rule that kept ClickHouse deferred.

**duckdb/pg_duckdb — REFERENCE, BLOCKED.** Would run DuckDB analytics inside
Postgres, which is exactly our shape (Neon + analytics). Blocked on extension
availability in Neon's managed Postgres; it requires an installable extension
and superuser-ish setup. Revisit only if Neon ships it as a supported extension.

**duckdb/duckdb-iceberg — REFERENCE.** Reads Iceberg tables. We have no Iceberg
tables anywhere in the estate, and the lakehouse path is DuckLake-first. Prior art
if a partner hands us an Iceberg catalog.

**duckdb/dbt-duckdb — SKIP.** A dbt adapter. We deliberately implemented the dbt
semantics natively (`gse_data_tests.py`: unique, not_null, accepted_values,
relationships, freshness, plus Kimball rules). Adding dbt would insert a
framework between the tests and the warehouse without adding a check we lack.
Revisit if the transformation graph grows beyond what the contracts express.

**duckdb/duckdb-vss — SKIP.** Vector similarity search. OpenViking already owns
retrieval; a second vector index would duplicate the memory lane, which is the
same reasoning that declined private-gpt.

**duckdb/duckdb-spatial — SKIP.** Geometry types and spatial joins. Nothing in
GSE is geographic in a way PostGIS-free DuckDB needs; venue coordinates are
scalars.

**duckdb/duckdb-python — ALREADY IMPLIED.** The Python client is what we import
as `duckdb`. No separate action.

## What was actually run

`duckdb 2.0.1` is installed in the Hermes venv and exercised by the calibration
builder and the ASOF JOIN lane. The httpfs adoption is the only new install, and
it is additive: `INSTALL httpfs; LOAD httpfs;` inside a session, no build step.

## Open items

- httpfs not yet installed; the GCS reads in this session still downloaded first.
- pg_duckdb availability on Neon unverified — that is a support question, not a
  code question.
- DuckLake trigger is a judgement call backed by row counts (6.2M odds rows), not
  by a measured query-latency problem.
