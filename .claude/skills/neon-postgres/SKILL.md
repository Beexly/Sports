---
name: neon-postgres
description: Neon Postgres pooled vs direct connections for Prisma 5.22 migrations and serverless runtime queries.
---

# Neon Postgres (GSE Pointer)

Canonical vendor guide: `.agents/skills/neon-postgres/SKILL.md`.

## GSE Repo Overrides (Mandatory)
- **Canonical ORM:** Use Prisma 5.22 (`packages/db/prisma/schema.prisma`), **not** Drizzle or ad hoc DDL.
- **Connection Routing:** Use pooled `-pooler` `DATABASE_URL` for runtime Next.js API routes and direct/unpooled `DIRECT_URL` for `prisma migrate` and `pg_dump`.
- **Secrets Discipline:** Never read/edit `.env*` directly or commit database strings; use operator-managed Vercel/GitHub Secrets.
- **Research / Telemetry Mirror Isolation (`intel` Schema Only — Rule 92):** NEVER mirror `pg_load.py`, `tape.db`, `ladders.db`, `rules.db`, or Action Network split tables into `public` where production Prisma tables live. Always validate target schemas through `intelligence/storage/neon_intel_schema_contract.py` (`assert_safe_intel_schema("intel")`) and roll up raw tick tapes into 1-minute `intel.tape_ohlc_1m` candles before loading so Neon's 4.2 GB OLTP heap and `VACUUM` stay lean.
