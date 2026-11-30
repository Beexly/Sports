# Corpus canon: extraction, ingestion, enforcement

Two extraction passes, 58 primitives, all ingested into `Sports/foundry/foundry.db`
(primitives table now **2,793** rows) and all named against an enforcement point
that resolves on disk.

## Pass 1 — data engineering (9 books, 35 primitives, all synthesis)

Fundamentals of Data Engineering, High Performance Spark, Spark: The Definitive
Guide, Learning Spark 2.0, Modern Engineering for Apache Spark, Snowflake Data
Engineering, Data Engineering with dbt (two editions).

`scripts/corpus/extract_data_engineering_canon.py` → `data/corpus/data_engineering_primitives_2026.json`

Layers covered: lifecycle, quality, transform, storage, compute, ops.

## Pass 2 — dimensional modelling and architecture (8 titles, 23 primitives, 10 verbatim)

The Data Warehouse Toolkit (Kimball) is a **lawfully public PDF**, 601 pages, so
its primitives are verbatim with page numbers — receipts layer, not synthesis.

| Primitive | Page | Verbatim basis |
|---|---|---|
| Four-step design process | 74 | "Select the business process. Declare the grain. Identify the dimensions. Identify the facts." |
| Declare the grain | 107 | "the most frequent error is not declaring the grain of the fact table at the beginning of the design process" |
| Conformed dimensions | 58 | "Without shared, conformed dimensions, a dimensional model becomes a standalone application." |
| Surrogate keys | 56 | surrogate key assignment during dimension processing |
| Default member | 78 | every dimension needs a default row for unknown / not applicable |
| Nulls in facts | 78 | null measurements behave gracefully; null keys do not |
| Conformed facts | 78 | the same measurement must have identical technical definitions |
| Bus matrix | 69 | the enterprise bus matrix aligns processes with shared dimensions |
| Factless facts | 80 | an event record with no measures |
| Snapshot types | 46 | transaction, periodic and accumulating are different facts |

The other seven titles — Building Evolutionary Architectures, Deciphering Data
Architectures, 97 Things Every Data Engineer Should Know, Pandas Cookbook, Apache
Iceberg: The Definitive Guide, Architecting an Apache Iceberg Lakehouse, Practical
DataOps — are commercial and absent from the corpus, so those 13 primitives are
labelled synthesis.

`scripts/corpus/extract_dimensional_modeling_canon.py` → `data/corpus/dimensional_modeling_primitives_2026.json`

## How they are enforced

`scripts/data/gse_data_tests.py` runs **17 tests** against live Neon on every
invocation, plus canon coverage over both files.

| Test | Rule it enforces |
|---|---|
| picks_unique_id, picks_unique_game_market | grain and idempotent keys |
| picks_not_null_line / confidence / reasoning | fact measures required |
| facts_not_null_dimension_keys | Kimball p78, null key is a defect |
| gate_decisions_not_null_game_key | factless facts still carry keys |
| picks_snapshot_exists | Kimball p46 + dbt snapshots, history must exist |
| dim_conformed_team_naming | Kimball p58, one spelling per team |
| games_freshness | freshness SLA |
| gate_decisions_model_version_single | one gate model per live game |

Current run: **16 pass, 1 fail.**

The failure is `picks_snapshot_exists` on `main`: the SCD2 history table exists on
the `bridge-test` dev branch and not in production. That is the test doing its job
— the accumulating-snapshot fact cannot keep history until the table is promoted.

## Proven end to end

On `bridge-test`, a ghost row `GHOST TEST 47.5` was overwritten by the card and
appeared in `picks_snapshot` with `snapshot_reason = pre_card_overwrite` and
`is_current = true`, while the live row became `Under 39.5`. Nothing was destroyed.

## What is still not enforced behaviourally

- `dim-default-member`: the sentinel row exists as a rule, not yet as a table row.
- `dim-bus-matrix`: documented, not generated from the schema.
- `arch-fitness-functions`: the canon is the fitness function set; it grows as tests are added.
- Promotion of `picks_snapshot` to `main` awaits an explicit go.

## Files

- `scripts/corpus/extract_data_engineering_canon.py`
- `scripts/corpus/extract_dimensional_modeling_canon.py`
- `data/corpus/data_engineering_primitives_2026.json` (35)
- `data/corpus/dimensional_modeling_primitives_2026.json` (23, 10 verbatim)
- `scripts/data/gse_data_tests.py` (17 tests + canon coverage)
- `docs/contracts/` (4 contracts)

---

# Wave 2 and 3: deeper extraction, weights, family calibration

Going back through every title produced a third canon file and two fields the
engine can use.

## Coverage now

| Canon file | Primitives | Verbatim |
|---|---|---|
| `data_engineering_primitives_2026.json` | 35 | 0 (9 books absent from corpus) |
| `dimensional_modeling_primitives_2026.json` | 23 | 10 (Kimball PDF) |
| `canon_wave2_primitives_2026.json` | 41 | 14 (Kimball PDF) |
| **Total** | **99** | **24** |

`foundry.db` primitives: **2,834**. Weight total 263 across ten layers.

## Wave 2 additions

Kimball body text that wave 1 skipped, all verbatim with pages: Type 3 SCD (p91),
semi-additive facts (p47), non-additive ratios (p47), role-playing dimensions
(p125), outrigger dimensions (p86), hierarchy bridge tables (p93), multivalued
dimensions (p99), shrunken dimensions (p87), audit dimensions (p102), degenerate
dimension keys (p78), the 34 ETL subsystems (p458), the bus matrix (p69).

Synthesis additions across the remaining titles: serialization and partitioner
choice (High Performance Spark), Tungsten and join strategy (Spark Definitive),
dynamic partition pruning and spill (Modern Engineering), clustering depth and
warehouse sizing (Snowflake), model contracts and unit tests (dbt), fitness
budgets (Evolutionary Architectures), value streams and error budgets (DataOps),
chunked reads (Pandas Cookbook), partition evolution and delete files (Iceberg),
time travel as debugging not backup (Iceberg Lakehouse), boring technology
(97 Things).

**Learning Spark 2.0 is not retrievable.** The Databricks URL now serves a
ten-page product brochure, not the book, so that title is marked synthesis-only
and must never be cited for quotes.

## Weights and family calibration

Every primitive carries `weight` 1-5 and, where relevant, the prop families it
governs. Two multipliers now enter the gate:

`canon_multiplier = 1 + min(family_weight, 12) / 40` (up to +30%)
`family_multiplier = clamp(0.5, 1.5, 1 + 2 * (1 - brier/base))`

Family support and measured skill:

| Family | Canon weight | Primitives | Skill | Multiplier |
|---|---|---|---|---|
| rushing_yards | 11.0 | k-semi-additive, k-multivalued, fam-yardage-dispersion | +0.057 | 1.113 |
| solo_tackles | 7.0 | fam-count-volume, fam-idp-depth | +0.055 | 1.110 |
| tackles_plus_assists | 7.0 | fam-count-volume, fam-idp-depth | +0.045 | 1.091 |
| receptions | 6.0 | k-multivalued, fam-reception-variance | +0.009 | 1.018 |
| passing_tds | 5.0 | fam-td-lottery (never publish) | +0.051 but banned | — |
| carries | 4.0 | fam-count-volume | +0.054 | 1.107 |

## Effect on LV@CLE

Same three survive, now decomposed:

| Play | Score before | Score now | canon | skill |
|---|---|---|---|---|
| Quincy Williams assists UNDER 3.5 | 0.056 | **0.066** | ×1.175 | ×1.091 |
| Schwesinger tackles UNDER 5.5 | 0.043 | **0.050** | ×1.175 | ×1.110 |
| Quincy Williams T+A UNDER 7.5 | 0.037 | **0.044** | ×1.175 | ×1.091 |

Every check is now visible in `score_decomposition`: deflated edge, risk penalty,
canon multiplier, family multiplier, final score. A rejection can be argued with
a page number instead of a preference.
