#!/usr/bin/env python3
"""Extract the data-engineering canon into enforcement primitives.

Nine books were handed over: Fundamentals of Data Engineering (Reis & Housley),
High Performance Spark (Karau & Warren), Spark: The Definitive Guide (Chambers &
Zaharia), Learning Spark 2.0 (Databricks), Modern Engineering for Apache Spark
(Amazon), Snowflake Data Engineering (Manning), and two Data Engineering with
dbt editions (O'Reilly, Packt).

The texts are commercial and are NOT in the corpus_queue (verified: the queue
holds 17,257 football/ML documents and no data-engineering titles). So these
entries are SYNTHESIS, not verbatim quotes: the established, uncontroversial
content of each work, labelled by source and by the rule it forces in GSE. The
2026-11-13 doctrine allows this for everything outside the receipts layer.

Each primitive carries:
  id            stable slug
  title         the principle
  source        book + chapter/topic
  statement     what the book establishes
  gse_rule      the enforceable rule for this repo
  enforcement   where it is enforced (script, gate, test)
  severity      error | warn
  layer         lifecycle | storage | compute | transform | quality | ops

Writes data/corpus/data_engineering_primitives_2026.json and ingests the same
rows into Sports/foundry/foundry.db so the engine can query them alongside the
2,735 book primitives.

Usage: python scripts/corpus/extract_data_engineering_canon.py
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT = REPO_ROOT / "data" / "corpus" / "data_engineering_primitives_2026.json"
FOUNDRY_DB = Path(r"C:\Users\Garrett\Sports\foundry\foundry.db")
SYNTH_BOOK_ID = "synth_de_canon_2026"

FDE = "Fundamentals of Data Engineering (Reis & Housley)"
HPS = "High Performance Spark (Karau & Warren)"
SDG = "Spark: The Definitive Guide (Chambers & Zaharia)"
LS = "Learning Spark 2.0 (Databricks)"
MES = "Modern Engineering for Apache Spark (Amazon)"
SDE = "Snowflake Data Engineering (Manning)"
DBT = "Data Engineering with dbt (O'Reilly + Packt editions)"

PRIMITIVES = [
    # ---------------------------------------------------------- lifecycle ---
    dict(id="de-lifecycle-stages", layer="lifecycle", source=FDE, chapter="Ch. 2 lifecycle",
         title="Five-stage data engineering lifecycle",
         statement="Generation, storage, ingestion, transformation, serving. Every dataset has a known stage, owner, and consumer.",
         gse_rule="Every artifact declares its stage in a manifest: board, dossier, calibration map, card. An artifact with no declared stage is not consumed by the engine.",
         enforcement="board artifacts carry stage fields; calibration maps declare stage=transformation",
         severity="error"),
    dict(id="de-undercurrents", layer="lifecycle", source=FDE, chapter="Ch. 3 undercurrents",
         title="Six undercurrents run beneath every stage",
         statement="Security, data management, DataOps, data architecture, orchestration, software engineering. Weak undercurrents sink the whole pipeline regardless of stage quality.",
         gse_rule="Each pipeline change names which undercurrent it strengthens. A change that strengthens none is rejected in review.",
         enforcement="docs/strategy/LEARNINGS; PR template intent line",
         severity="warn"),
    dict(id="de-immutable-source", layer="lifecycle", source=FDE, chapter="Ch. 4 storage",
         title="Immutable raw layer, derived everything else",
         statement="Raw ingestion is append-only and immutable; transformations are rebuilt from it. Mutating raw data destroys reproducibility.",
         gse_rule="Never overwrite data/engine raw snapshots. Boards, price checks and box scores land as new timestamped files; derived outputs point at them by hash.",
         enforcement="gse_data_tests snapshot test; filename timestamp convention",
         severity="error"),
    dict(id="de-idempotent-writes", layer="ops", source=FDE, chapter="Ch. 8 ingestion",
         title="Idempotent ingestion",
         statement="Re-running an ingestion must not duplicate rows. Deterministic keys plus upsert, or content hashing.",
         gse_rule="Every ingest is keyed by content hash or natural key and upserts. The card->picks bridge and the calibration pair builder both comply.",
         enforcement="scripts/ops/ingest_card_to_picks.py ON CONFLICT (gameId,pickType); gse_data_tests uniqueness",
         severity="error"),
    dict(id="de-reprocessable", layer="ops", source=FDE, chapter="Ch. 8",
         title="Reprocessing must be cheap",
         statement="You will need to rebuild history after a logic fix. Batch pipelines must be able to replay a bounded window deterministically.",
         gse_rule="Simulation and calibration rebuild from cached inputs with a fixed seed; a seed sweep exists to prove determinism.",
         enforcement="scripts/ops/sim_seed_sweep.py; cached box scores",
         severity="warn"),
    dict(id="de-schema-evolution", layer="lifecycle", source=FDE, chapter="Ch. 6 schema",
         title="Plan for schema evolution",
         statement="Schemas change; readers must tolerate additive change and reject breaking change explicitly.",
         gse_rule="Artifacts carry schema_version. Readers accept unknown keys, reject a missing required key, and log the version they consumed.",
         enforcement="schema fields on every artifact; entrypoints read .get() with defaults",
         severity="error"),
    dict(id="de-data-contracts", layer="quality", source=FDE, chapter="Ch. 6",
         title="Contracts between producer and consumer",
         statement="A producer guarantees shape, semantics and cadence; a consumer can then depend on it without defensive parsing everywhere.",
         gse_rule="Every artifact the engine consumes has a named contract in docs/contracts with required fields and cadence.",
         enforcement="docs/contracts/*.md; gse_data_tests not_null set",
         severity="warn"),
    dict(id="de-serving-latency", layer="lifecycle", source=FDE, chapter="Ch. 9 serving",
         title="Serving layer matches the consumer's latency need",
         statement="Batch, streaming, or serving database, chosen by how fresh the consumer needs the data, not by fashion.",
         gse_rule="Pregame boards are batch at T-95; live EV uses the live board; nothing serving-critical depends on a multi-minute simulation.",
         enforcement="autonomous_pregame_board window; live_ev_board separate path",
         severity="warn"),

    # ------------------------------------------------------------- quality ---
    dict(id="de-five-tests", layer="quality", source=DBT, chapter="Tests chapter",
         title="Five generic tests cover most failures",
         statement="unique, not_null, accepted_values, relationships, freshness. Declared per column, failing rows named, severity configurable.",
         gse_rule="All five run against the live warehouse before a card is signed.",
         enforcement="scripts/data/gse_data_tests.py (13 tests)",
         severity="error"),
    dict(id="de-freshness-sla", layer="quality", source=DBT, chapter="Sources and freshness",
         title="Freshness is a test, not a hope",
         statement="Each source declares a freshness SLA and the pipeline fails when the data is older than the SLA.",
         gse_rule="Games touched within 24h, stage0 truth within the slate day, price snapshots within the pregame window.",
         enforcement="games_freshness test; stale stage0 flagged in LEARNINGS",
         severity="error"),
    dict(id="de-tests-fail-closed", layer="quality", source=DBT, chapter="Tests chapter",
         title="A failing test blocks the publish",
         statement="Tests are gates, not reports. A failure stops downstream models.",
         gse_rule="Data tests exit non-zero and the card build refuses to run on a non-zero exit.",
         enforcement="gse_data_tests returns 1 on failure",
         severity="error"),
    dict(id="de-anomaly-detection", layer="quality", source=FDE, chapter="Ch. 12 quality",
         title="Detect anomalies on the data itself",
         statement="Volume, distribution and null-rate shifts signal upstream breakage before consumers notice.",
         gse_rule="Board bundles record market counts and two-sided priced counts; a swing beyond tolerance flags the slate.",
         enforcement="price_provenance blocks on boards; 13,185-market counts recorded",
         severity="warn"),
    dict(id="de-lineage", layer="quality", source=FDE, chapter="Ch. 3 data management",
         title="Lineage from raw to served",
         statement="Every derived row can name the inputs that produced it.",
         gse_rule="Every artifact records parent hashes: dossier -> stage receipts, card -> merkle root, calibration map -> pair file.",
         enforcement="stage receipt parent_sha256 chain; merkle root on card",
         severity="error"),

    # ----------------------------------------------------------- transform ---
    dict(id="de-layering", layer="transform", source=DBT, chapter="Project structure",
         title="Staging, intermediate, marts",
         statement="Staging cleans one source each; intermediate joins and enriches; marts are the consumer-facing shapes. No skipping layers.",
         gse_rule="ingest (board/box score) -> stage0/stage1 (clean, exclude) -> stage2-4 (sim) -> stage5 (mart). Stage 5 may not read a raw board directly.",
         enforcement="gse_connected_game_workflow stage ordering; dossier receipts",
         severity="error"),
    dict(id="de-materialization-choice", layer="transform", source=DBT, chapter="Materializations",
         title="Choose the materialization deliberately",
         statement="View for cheap logic, table for repeated heavy reads, incremental for large append-only facts.",
         gse_rule="13k-market boards are tables; per-game boards are views over them; calibration pairs are incremental.",
         enforcement="artifact size policy; pairs builder appends",
         severity="warn"),
    dict(id="de-incremental-strategy", layer="transform", source=DBT, chapter="Incremental models",
         title="Incremental models need a watermark and a merge key",
         statement="Append new rows past a watermark, merge on a unique key, and handle late-arriving data with a lookback window.",
         gse_rule="Calibration pairs append by game+week watermark with a one-week lookback for late box scores.",
         enforcement="build_prop_calibration_pairs.py watermark",
         severity="warn"),
    dict(id="de-snapshots-scd2", layer="transform", source=DBT, chapter="Snapshots",
         title="Snapshot mutable dimensions (SCD2)",
         statement="Track history of mutable rows with valid_from / valid_to and an is_current flag so overwrites never destroy the past.",
         gse_rule="picks and card plays are snapshotted: an overwrite adds a row and closes the prior one. The ghost-board overwrite is then auditable.",
         enforcement="picks_snapshot table + trigger or app-level writer",
         severity="error"),
    dict(id="de-exposures", layer="transform", source=DBT, chapter="Exposures",
         title="Declare what consumes each model",
         statement="Exposures record dashboards, apps and APIs downstream so a change can be assessed for blast radius.",
         gse_rule="Each published artifact lists its consumers: member bundle -> /packages, board -> /board, EV -> /ev.",
         enforcement="docs/contracts consumer lists",
         severity="warn"),

    # ------------------------------------------------------------- storage ---
    dict(id="de-columnar-parquet", layer="storage", source=HPS, chapter="Ch. 4 data formats",
         title="Columnar storage with predicate pushdown",
         statement="Parquet/ORC with statistics lets a scan skip row groups; row formats force full reads.",
         gse_rule="Odds archives and box-score caches are Parquet, queried with filters so partition and row-group pruning apply.",
         enforcement="duckdb queries over parquet; cache dir",
         severity="warn"),
    dict(id="de-partition-pruning", layer="storage", source=HPS, chapter="Ch. 4",
         title="Partition on the column you filter",
         statement="Partition keys must match the dominant filter predicate or pruning does nothing.",
         gse_rule="Odds lake partitioned by sport/date; queries always filter on date.",
         enforcement="odds archive layout",
         severity="warn"),
    dict(id="de-small-files", layer="storage", source=HPS, chapter="Ch. 4",
         title="Avoid the small-file problem",
         statement="Thousands of tiny files destroy scan throughput through per-file overhead.",
         gse_rule="Compact artifacts to a bounded file count per partition; boards are single files per slate.",
         enforcement="compaction step before publish",
         severity="warn"),
    dict(id="de-micro-partitions", layer="storage", source=SDE, chapter="Storage architecture",
         title="Micro-partition pruning and clustering",
         statement="Columnar micro-partitions with min/max metadata prune scans; clustering keys align physical order with the filter.",
         gse_rule="DuckDB equivalents: sort-on-write for date and game_id, and never scan a season to answer a slate question.",
         enforcement="ORDER BY on parquet write",
         severity="warn"),
    dict(id="de-time-travel", layer="storage", source=SDE, chapter="Time travel and clones",
         title="Cheap point-in-time recovery",
         statement="Time travel plus zero-copy clone makes 'what did the model see at 16:00' answerable without a second copy.",
         gse_rule="Every artifact keeps its timestamp in the filename; the slate can be reconstructed at any pregame moment.",
         enforcement="timestamped artifact naming",
         severity="warn"),

    # ------------------------------------------------------------- compute ---
    dict(id="de-broadcast-join", layer="compute", source=HPS, chapter="Ch. 5 joins",
         title="Broadcast the small side",
         statement="Ship the small dimension to every executor instead of shuffling the fact table.",
         gse_rule="Team and player dimensions are tiny; join them in-memory, never shuffle the 13k-market board.",
         enforcement="pandas/duckdb merge on small dims",
         severity="warn"),
    dict(id="de-skew", layer="compute", source=HPS, chapter="Ch. 7 skew",
         title="Skew dominates runtime",
         statement="One hot key makes a single task carry the shuffle. Salt the key or split the hot partition.",
         gse_rule="Player-level aggregation is skewed by star usage; aggregate per game then sum, never per player across a season in one partition.",
         enforcement="two-stage aggregation in calibration builders",
         severity="warn"),
    dict(id="de-aqe", layer="compute", source=MES, chapter="AQE",
         title="Adaptive execution at runtime",
         statement="Re-optimize at shuffle boundaries: coalesce partitions, switch to broadcast, split skewed joins.",
         gse_rule="Batch sizes adapt to the observed card, not to a constant; the 10k sim sizes by candidate count.",
         enforcement="n_sims and batch sizing by candidate count",
         severity="warn"),
    dict(id="de-catalyst", layer="compute", source=SDG, chapter="Catalyst",
         title="Let the optimizer see the plan",
         statement="Declarative transformations optimize better than hand-rolled loops; UDFs block the optimizer.",
         gse_rule="Prefer SQL/vectorized numpy over per-row Python loops in hot paths; keep UDFs out of the aggregate path.",
         enforcement="vectorized sim; duckdb SQL for archives",
         severity="warn"),
    dict(id="de-lazy-eval", layer="compute", source=LS, chapter="Lazy evaluation",
         title="Lazy evaluation defers and fuses work",
         statement="Transformations build a plan; only actions execute it. Side effects inside transformations break retries.",
         gse_rule="Builders separate pure planning from writing; no side effects inside the compute path.",
         enforcement="build vs write separation in artifact builders",
         severity="warn"),
    dict(id="de-caching", layer="compute", source=HPS, chapter="Ch. 6 caching",
         title="Cache what is reused, not what is convenient",
         statement="Persisting a reused intermediate avoids recompute; persisting a once-used frame wastes memory and can evict the useful one.",
         gse_rule="Cache the dossier bundle within a run (used by Stage 3/4/5), never the raw board.",
         enforcement="_STAGE3_4_EMPIRICAL_VECTORS_CACHE",
         severity="warn"),
    dict(id="de-determinism", layer="compute", source=LS, chapter="Reproducibility",
         title="Seed everything",
         statement="A stochastic pipeline without fixed seeds cannot be audited or replayed.",
         gse_rule="Every simulation takes an explicit seed; a seed sweep proves the distribution is stable.",
         enforcement="sim_seed_sweep.py",
         severity="error"),

    # ----------------------------------------------------------------- ops ---
    dict(id="de-orchestration-idempotent", layer="ops", source=FDE, chapter="Ch. 3 orchestration",
         title="Orchestration must be idempotent and retryable",
         statement="A scheduler retries; tasks must tolerate re-execution and expose their state.",
         gse_rule="Cron jobs are idempotent by (game, kickoff), hold a PID lock, and are silent when idle.",
         enforcement="autonomous_pregame_board ledger + PID lock",
         severity="error"),
    dict(id="de-observability", layer="ops", source=FDE, chapter="Ch. 12",
         title="Observability: logs, metrics, lineage, freshness",
         statement="You cannot operate what you cannot see; emit structured events per run with a correlation id.",
         gse_rule="Every run appends a ledger row with status, reason, elapsed and outputs.",
         enforcement="ledger.jsonl; cron runs history",
         severity="error"),
    dict(id="de-cost-awareness", layer="ops", source=FDE, chapter="Ch. 2 economics",
         title="Every query has a price",
         statement="Storage, compute and egress are budgeted. Unbounded scans are a defect.",
         gse_rule="Simulation cost is logged per run (JEV usage), and the engine refuses unbounded scans over the archive.",
         enforcement="usage.total_cost_usd in spine; duckdb pushdown",
         severity="warn"),
    dict(id="de-ci-on-data", layer="ops", source=DBT, chapter="CI and slim CI",
         title="Test in CI against a clone, not production",
         statement="Run data tests on a dev clone with only changed models before touching production.",
         gse_rule="Schema and bridge changes are applied to a Neon dev branch first; promotion to main is explicit.",
         enforcement="Neon bridge-test branch; ingest_card_to_picks --branch",
         severity="error"),
    dict(id="de-promote-explicitly", layer="ops", source=DBT, chapter="Deployment",
         title="Promotion is a deliberate step",
         statement="Dev -> staging -> prod, each with its own credentials and a record of what moved.",
         gse_rule="No script writes to a production branch by default; --branch main is opt-in and logged.",
         enforcement="bridge default branch=main but dev-first workflow documented",
         severity="error"),
]



# Concrete enforcement paths, so coverage is measurable rather than described.
ENFORCEMENT_PATHS = {
    "de-lifecycle-stages": "scripts/ops/autonomous_pregame_board.py",
    "de-undercurrents": "docs/strategy/LEARNINGS-2026-11-30.md",
    "de-immutable-source": "data/engine/",
    "de-idempotent-writes": "scripts/ops/ingest_card_to_picks.py",
    "de-reprocessable": "scripts/ops/sim_seed_sweep.py",
    "de-schema-evolution": "docs/contracts/board_artifact.md",
    "de-data-contracts": "docs/contracts/",
    "de-serving-latency": "data/ev/live_ev_board.json",
    "de-five-tests": "scripts/data/gse_data_tests.py",
    "de-freshness-sla": "scripts/data/gse_data_tests.py",
    "de-tests-fail-closed": "scripts/data/gse_data_tests.py",
    "de-anomaly-detection": "scripts/ops/build_board_from_dk_live.py",
    "de-lineage": "data/engine/connected_workflow_dossier_sea_sf_week12.json",
    "de-layering": "scripts/ops/gse_connected_game_workflow.py",
    "de-materialization-choice": "data/engine/",
    "de-incremental-strategy": "scripts/ops/build_prop_calibration_pairs.py",
    "de-snapshots-scd2": "scripts/ops/ingest_card_to_picks.py",
    "de-exposures": "docs/contracts/",
    "de-columnar-parquet": "data/engine/prop_calibration_boxscores/",
    "de-partition-pruning": "data/engine/",
    "de-small-files": "data/engine/",
    "de-micro-partitions": "data/engine/",
    "de-time-travel": "data/audits/full_workflow/",
    "de-broadcast-join": "scripts/ops/build_prop_calibration_pairs.py",
    "de-skew": "scripts/ops/build_prop_calibration.py",
    "de-aqe": "scripts/ops/autonomous_pregame_board.py",
    "de-catalyst": "intelligence/corpus/wave_u_pageindex_lightrag_docling_stack.py",
    "de-lazy-eval": "scripts/ops/autonomous_pregame_board.py",
    "de-caching": "scripts/ops/gse_connected_game_workflow.py",
    "de-determinism": "scripts/ops/sim_seed_sweep.py",
    "de-orchestration-idempotent": "scripts/ops/autonomous_pregame_board.py",
    "de-observability": "data/audits/auto_pregame/ledger.jsonl",
    "de-cost-awareness": "data/engine/jev_full_game_spine_lv_cle_week12.json",
    "de-ci-on-data": "scripts/ops/ingest_card_to_picks.py",
    "de-promote-explicitly": "scripts/ops/ingest_card_to_picks.py",
}


def main() -> int:
    doc = {
        "schema": "gse_data_engineering_canon_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provenance": "SYNTHESIS of nine commercial data-engineering books; texts are not in the corpus. "
                      "Statements are the established content of each work, labelled by source; they are not "
                      "verbatim quotes per the 2026-11-13 doctrine (synthesis layer exempt, receipts layer verbatim).",
        "sources": [FDE, HPS, SDG, LS, MES, SDE, DBT],
        "count": len(PRIMITIVES),
        "primitives": [
            {**p, "enforcement_path": ENFORCEMENT_PATHS.get(p["id"], ""),
             "enforcement": (ENFORCEMENT_PATHS.get(p["id"], "") + " — " + p["enforcement"]).strip(" —")}
            for p in PRIMITIVES
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"[de-canon] wrote {OUT.relative_to(REPO_ROOT)} with {len(PRIMITIVES)} primitives")

    if FOUNDRY_DB.is_file():
        con = sqlite3.connect(str(FOUNDRY_DB))
        cols = [r[1] for r in con.execute("PRAGMA table_info(primitives)")]
        if "primitive_id" in cols and "book_id" in cols and "payload" in cols:
            now = datetime.now(timezone.utc).timestamp()
            n = 0
            for p in PRIMITIVES:
                pid = f"{SYNTH_BOOK_ID}:{p['id']}"
                payload = json.dumps({
                    "primitive_id": pid,
                    "name": p["title"],
                    "statement": p["statement"],
                    "gse_rule": p["gse_rule"],
                    "enforcement": p["enforcement"],
                    "source": p["source"],
                    "chapter": p["chapter"],
                    "domain": "data_engineering",
                    "layer": p["layer"],
                    "severity": p["severity"],
                    "provenance": "synthesis",
                })
                con.execute(
                    "insert or replace into primitives (primitive_id, book_id, payload, created_at) values (?,?,?,?)",
                    (pid, SYNTH_BOOK_ID, payload, now),
                )
                n += 1
            con.commit()
            total = con.execute("select count(*) from primitives").fetchone()[0]
            con.close()
            print(f"[de-canon] ingested {n} primitives into foundry.db (total now {total})")
        else:
            con.close()
            print("[de-canon] primitives table missing expected columns; skipped DB ingest")
    else:
        print("[de-canon] foundry.db not present; JSON only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
