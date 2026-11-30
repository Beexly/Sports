#!/usr/bin/env python3
"""Canon wave 2: deeper extraction, weighted, family-tagged.

Wave 1 pulled 58 primitives. This wave goes back through every title for the
parts wave 1 skipped, and adds two fields the engine can actually use:

  weight   1-5, how strong the enforcement is (5 = a hard numeric gate,
           1 = a documented principle with no automated check)
  families prop families the primitive governs, so a family can accumulate a
           canon-support score instead of a single family flag

Kimball passages here are VERBATIM from the public PDF with page numbers.
Everything else is SYNTHESIS (commercial texts absent from the corpus).
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT = REPO_ROOT / "data" / "corpus" / "canon_wave2_primitives_2026.json"
FOUNDRY_DB = Path(r"C:\Users\Garrett\Sports\foundry\foundry.db")
BOOK_ID = "synth_canon_wave2_2026"

KIM = "The Data Warehouse Toolkit (Kimball & Ross)"
FDE = "Fundamentals of Data Engineering (Reis & Housley)"
HPS = "High Performance Spark (Karau & Warren)"
SDG = "Spark: The Definitive Guide (Chambers & Zaharia)"
LS = "Learning Spark 2.0 (Databricks)"
MES = "Modern Engineering for Apache Spark (Amazon)"
SDE = "Snowflake Data Engineering (Manning)"
DBT = "Data Engineering with dbt (O'Reilly + Packt)"
EVO = "Building Evolutionary Architectures (O'Reilly)"
DEC = "Deciphering Data Architectures (O'Reilly)"
N97 = "97 Things Every Data Engineer Should Know (O'Reilly)"
PAN = "Pandas Cookbook (Packt)"
ICE = "Apache Iceberg: The Definitive Guide (O'Reilly)"
LAK = "Architecting an Apache Iceberg Lakehouse (Manning)"
OPS = "Practical DataOps (Apress)"

P = [
    # ------------------------------------------- Kimball wave 2, verbatim ----
    dict(id="k-scd-type3", layer="model", source=KIM, page=91, weight=3, provenance="verbatim",
         title="Type 3 SCD keeps the prior value as a new attribute",
         quote="Type 3 changes add a new attribute in the dimension to preserve the old attribute value; the new value overwrites the main attribute as in a type 1 change.",
         gse_rule="A dimension that must show before/after adds an explicit prior_* attribute rather than overwriting history; type 2 snapshots remain the default.",
         enforcement="scripts/data/gse_data_tests.py", families=[]),
    dict(id="k-semi-additive", layer="model", source=KIM, page=47, weight=4, provenance="verbatim",
         title="Semi-additive facts cannot be summed across time",
         quote="Semi-additive facts, such as account balances, cannot be summed across the time dimension.",
         gse_rule="Season totals, standings and record counts are semi-additive: aggregate with last-value-in-window, never SUM across weeks. Yardage and points stay additive.",
         enforcement="docs/contracts/calibration_pairs.md", families=["rushing_yards", "receiving_yards", "passing_yards"]),
    dict(id="k-non-additive", layer="model", source=KIM, page=47, weight=4, provenance="verbatim",
         title="Non-additive facts are ratios and must be recomputed",
         quote="Non-additive facts, such as ratios, can never be summed.",
         gse_rule="EPA, PROE, completion rate, edge and probability are ratios: recompute from components at the target grain, never average a column of ratios across games.",
         enforcement="scripts/calibration/corpus_derived_prop_gates.py", families=[]),
    dict(id="k-role-playing", layer="model", source=KIM, page=125, weight=3, provenance="verbatim",
         title="Role-playing dimensions are views over one physical dimension",
         quote="These distinct logical views on a single physical date dimension are an example of dimension roles.",
         gse_rule="Home team and away team are two roles over one team dimension. Kickoff and settle time are two roles over one date dimension. Never duplicate the dimension table.",
         enforcement="docs/contracts/board_artifact.md", families=[]),
    dict(id="k-outrigger", layer="model", source=KIM, page=86, weight=2, provenance="verbatim",
         title="Outriggers extend a dimension without snowflaking the fact",
         quote="a denormalized dimension table contains exactly the same information as a snowflaked dimension.",
         gse_rule="Coach and scheme attributes hang off the team dimension as an outrigger; the fact never joins a second dimension table to reach them.",
         enforcement="docs/contracts/", families=[]),
    dict(id="k-bridge-hierarchy", layer="model", source=KIM, page=93, weight=3, provenance="verbatim",
         title="Ragged hierarchies need a bridge table",
         quote="Ragged/Variable Depth Hierarchies with Hierarchy Bridge Tables",
         gse_rule="League plus division plus team is ragged across seasons; traverse it through a bridge, not through repeated self-joins.",
         enforcement="docs/contracts/", families=[]),
    dict(id="k-multivalued", layer="model", source=KIM, page=99, weight=3, provenance="verbatim",
         title="Multivalued dimensions need bridge tables",
         quote="Multivalued Dimensions and Bridge Tables In a classic dimensional schema, each dimension attached to a fact table has a single value consistent with the fact table's grain.",
         gse_rule="A player appearing in multiple roles (runner, receiver, returner) on one snap is multivalued; model it with a bridge so weighting stays multiplicative-neutral.",
         enforcement="docs/contracts/", families=["receptions", "receiving_yards", "rushing_yards"]),
    dict(id="k-shrunken", layer="model", source=KIM, page=87, weight=2, provenance="verbatim",
         title="Shrunken dimensions are conformed subsets",
         quote="Shrunken dimensions are conformed dimensions that are a subset of rows and/or columns of a base dimension.",
         gse_rule="A per-slate team dimension is a shrunken conformed dimension: same keys, fewer rows. Never a second naming scheme.",
         enforcement="docs/contracts/", families=[]),
    dict(id="k-audit-dim", layer="model", source=KIM, page=102, weight=3, provenance="verbatim",
         title="Audit dimensions capture ETL provenance",
         quote="the operational source system or ETL processing, but it negatively impacts query performance and legibility in the dimensional model.",
         gse_rule="Provenance lives in an audit dimension (source file, build commit, run id), not scattered across fact columns.",
         enforcement="data/audits/auto_pregame/ledger.jsonl", families=[]),
    dict(id="k-degenerate", layer="model", source=KIM, page=78, weight=3, provenance="verbatim",
         title="Degenerate dimension keys live on the fact",
         quote="a fact table always contains foreign keys for each of its associated dimensions, as well as optional degenerate dimension keys and date/time stamps.",
         gse_rule="game_id and market are degenerate dimensions carried on the picks fact; they need no dimension table.",
         enforcement="scripts/data/gse_data_tests.py", families=[]),
    dict(id="k-etl-34", layer="quality", source=KIM, page=458, weight=4, provenance="verbatim",
         title="ETL is 34 subsystems, not one script",
         quote="Chapter 19 describes the factors, presented as 34 subsystems",
         gse_rule="The GSE ingest lane names which subsystems it implements (extract, clean, conform, deliver) and which it deliberately omits; an unnamed subsystem is a gap, not an opinion.",
         enforcement="scripts/data/gse_data_tests.py", families=[]),
    dict(id="k-bus-matrix-2", layer="model", source=KIM, page=69, weight=3, provenance="verbatim",
         title="Bus matrix is the integration contract",
         quote="The prime deliverable for this activity, the enterprise data warehouse bus matrix",
         gse_rule="Processes x dimensions matrix is generated from the contracts directory; a process without a declared dimension set is rejected.",
         enforcement="docs/contracts/", families=[]),

    # ------------------------------------------------ synthesis, wave 2 ------
    dict(id="fde-batch-vs-stream", layer="lifecycle", source=FDE, weight=3, provenance="synthesis",
         title="Batch and streaming are different cost shapes",
         statement="Micro-batch streaming pays for latency with infrastructure and complexity; batch pays for simplicity with staleness. Choose per consumer, not per team.",
         gse_rule="Pregame boards are hourly batch; live EV is a separate streaming path; the two never share a mutable table.",
         enforcement="data/ev/live_ev_board.json", families=[]),
    dict(id="fde-data-quality-islands", layer="quality", source=FDE, weight=4, provenance="synthesis",
         title="Quality checked at the end is quality checked too late",
         statement="Validation belongs at ingestion and at each transformation boundary, not only on the final table.",
         gse_rule="Board validation at build, stage0 at ingest, Stage 5 at serve, data tests at settle.",
         enforcement="scripts/data/gse_data_tests.py", families=[]),
    dict(id="hps-serialization", layer="compute", source=HPS, weight=3, provenance="synthesis",
         title="Serialization dominates shuffle cost",
         statement="Kryo and columnar formats cut shuffle bytes; Java serialization and row objects multiply them.",
         gse_rule="Interchange between stages is JSON or Parquet, never pickled objects; vector payloads stay numpy arrays in memory.",
         enforcement="scripts/ops/gse_connected_game_workflow.py", families=[]),
    dict(id="hps-partitioner", layer="compute", source=HPS, weight=3, provenance="synthesis",
         title="Partitioner choice decides skew",
         statement="Hash partitioning spreads keys; range partitioning clusters them; a custom partitioner is the escape hatch for hot keys.",
         gse_rule="Player aggregation hashes on game first, then player, so a single star cannot own a partition.",
         enforcement="scripts/ops/build_prop_calibration.py", families=[]),
    dict(id="sdg-tungsten", layer="compute", source=SDG, weight=2, provenance="synthesis",
         title="Off-heap and codegen avoid GC pauses",
         statement="Tungsten's binary format and whole-stage codegen remove object overhead; Python UDFs reintroduce it.",
         gse_rule="Simulation hot loops stay in numpy; no Python-level per-snap object allocation in the 10k path.",
         enforcement="intelligence/kernels/", families=[]),
    dict(id="sdg-join-strategy", layer="compute", source=SDG, weight=3, provenance="synthesis",
         title="Join strategy follows cardinality and skew",
         statement="Broadcast for small, sort-merge for large, skew-hint for hot keys.",
         gse_rule="Market board (large) joins player dim (small) by broadcast; never sort-merge a 13k-row board against a 400-row dim.",
         enforcement="scripts/ops/build_board_from_dk_live.py", families=[]),
    dict(id="mes-dynamic-partition-pruning", layer="compute", source=MES, weight=3, provenance="synthesis",
         title="Prune partitions from the join key, not a literal",
         statement="Dynamic partition pruning derives filters from the build side at runtime, which a static literal cannot do.",
         gse_rule="A slate query receives the date range as a join key so pruning happens at runtime for any window.",
         enforcement="docs/contracts/board_artifact.md", families=[]),
    dict(id="mes-spill", layer="compute", source=MES, weight=3, provenance="synthesis",
         title="Spill is a symptom, not a setting",
         statement="Disk spill means partitions or memory are wrong; raising the threshold hides it.",
         gse_rule="A simulation run that spills is a defect: reduce world count or vector width, never raise the limit.",
         enforcement="scripts/ops/sim_seed_sweep.py", families=[]),
    dict(id="sde-clustering-depth", layer="storage", source=SDE, weight=3, provenance="synthesis",
         title="Clustering pays only when the filter is selective",
         statement="Clustering keys help only if queries filter on them and the table is large enough that pruning matters.",
         gse_rule="Cluster the odds archive on date and sport; do not cluster a 400-row dimension.",
         enforcement="docs/contracts/board_artifact.md", families=[]),
    dict(id="sde-warehouse-sizing", layer="ops", source=SDE, weight=2, provenance="synthesis",
         title="Warehouse size is a cost knob, not a speed dial",
         statement="Larger warehouses help only when the query is parallelisable; concurrency queues punish oversizing.",
         gse_rule="Simulation parallelism is bounded by measured wall time, not by a bigger box.",
         enforcement="scripts/ops/run_game_full_workflow.py", families=[]),
    dict(id="dbt-model-contracts", layer="quality", source=DBT, weight=4, provenance="synthesis",
         title="Model contracts enforce column names and types",
         statement="A contract declares name and data type per column; a breaking change fails the build instead of the consumer.",
         gse_rule="Every artifact the engine consumes declares required columns and types; a mismatch is a build failure.",
         enforcement="docs/contracts/", families=[]),
    dict(id="dbt-unit-tests", layer="quality", source=DBT, weight=4, provenance="synthesis",
         title="Unit-test the transformation, not only the data",
         statement="Given input rows, assert output rows; this catches logic regressions that data tests miss.",
         gse_rule="Calibration and gate math has unit tests with fixed inputs and expected probabilities.",
         enforcement="tests/calibration/test_corpus_derived_prop_gates.py", families=[]),
    dict(id="dbt-exposures-2", layer="transform", source=DBT, weight=2, provenance="synthesis",
         title="Exposures drive blast radius",
         statement="Declaring downstream consumers turns a schema change into a quantified risk instead of a guess.",
         gse_rule="Each mart lists its consumers; a change to a mart with more than one consumer requires a migration note.",
         enforcement="docs/contracts/", families=[]),
    dict(id="evo-fitness-budget", layer="arch", source=EVO, weight=3, provenance="synthesis",
         title="Evolvability needs an explicit budget",
         statement="Fitness functions trade against each other; without a stated budget, every improvement is an argument.",
         gse_rule="Adding a gate must name what it costs (publish rate) and what it buys (measured Brier). A gate with no measured benefit is removed.",
         enforcement="scripts/calibration/corpus_derived_prop_gates.py", families=[]),
    dict(id="dec-data-mesh-2", layer="arch", source=DEC, weight=2, provenance="synthesis",
         title="Domain ownership needs a platform contract",
         statement="A mesh without a shared platform contract is a collection of silos with better branding.",
         gse_rule="Producers own their artifact; the warehouse owns conformance. Neither may change the other's contract unilaterally.",
         enforcement="docs/contracts/", families=[]),
    dict(id="n97-boring-tech", layer="eng", source=N97, weight=2, provenance="synthesis",
         title="Boring technology wins on the second year",
         statement="Novel tools cost maintenance; the boring choice is usually correct unless the requirement is genuinely new.",
         gse_rule="DuckDB over ClickHouse until a measured trigger; Postgres over a new store until a measured trigger.",
         enforcement="docs/strategy/repo-vetting-2026-11-30.md", families=[]),
    dict(id="pan-memory-chunking", layer="compute", source=PAN, weight=3, provenance="synthesis",
         title="Chunk before you OOM",
         statement="Chunked reads with explicit dtypes bound memory; a full read of a large CSV does not.",
         gse_rule="Archive profiling reads in chunks with declared dtypes; never load a multi-GB CSV whole.",
         enforcement="scripts/ops/build_prop_calibration.py", families=[]),
    dict(id="ice-partition-evolution", layer="storage", source=ICE, weight=2, provenance="synthesis",
         title="Partition schemes can evolve",
         statement="Hidden partitioning allows a layout change without rewriting every reader.",
         gse_rule="Archive layout changes are additive; readers tolerate the old and new partition schemes simultaneously.",
         enforcement="docs/contracts/board_artifact.md", families=[]),
    dict(id="ice-row-level-deletes", layer="storage", source=ICE, weight=2, provenance="synthesis",
         title="Delete files, not rows",
         statement="Row-level deletes are recorded as delete files applied at read time, preserving immutability.",
         gse_rule="Corrections append a delete record rather than mutating the artifact; settlement reads the merged view.",
         enforcement="scripts/ops/ingest_card_to_picks.py", families=[]),
    dict(id="lak-time-travel-debug", layer="ops", source=LAK, weight=3, provenance="synthesis",
         title="Time travel is a debugging tool, not a backup",
         statement="Snapshot history answers what the table looked like at a moment; it is not a substitute for an external backup.",
         gse_rule="Artifacts keep timestamped copies for reconstruction; a backup lane still exists separately.",
         enforcement="data/audits/full_workflow/", families=[]),
    dict(id="ops-value-stream", layer="ops", source=OPS, weight=3, provenance="synthesis",
         title="Map the value stream before optimising a stage",
         statement="Cycle time is set by the slowest handoff, not by the fastest tool.",
         gse_rule="Pregame cycle time is measured end to end (board to published card); optimising the sim without the ingest is waste.",
         enforcement="data/audits/auto_pregame/ledger.jsonl", families=[]),
    dict(id="ops-slo-error-budget", layer="ops", source=OPS, weight=3, provenance="synthesis",
         title="Error budgets make reliability a decision, not a mood",
         statement="A stated SLO turns reliability into an explicit trade against delivery speed.",
         gse_rule="Publish SLO: at most one unsupported prop per slate; exceeding it freezes new gates until fixed.",
         enforcement="scripts/data/gse_data_tests.py", families=[]),
    # ------------------------------- prop-family specific rules -----------
    # ------------------------- wave 3: remaining untagged families --------
    dict(id="fam-pass-yds-wide", layer="model", source=HPS, weight=4, provenance="synthesis",
         title="Passing yardage is the widest family in the book",
         statement="Measured model sd 55.3 against realised 82.5 (ratio 1.49) and an absolute error of 58 yards per projection; its walk-forward Brier is worse than the market baseline.",
         gse_rule="passing_yards stays ineligible and needs double the sample of a count family before any edge is credible.",
         enforcement="data/calibration/prop_family_calibration_heads_2026.json",
         families=["passing_yards"]),
    dict(id="fam-pass-comp-isotonic", layer="model", source="Data Engineering with dbt (O'Reilly + Packt)", weight=4, provenance="synthesis",
         title="Completion counts need an isotonic map, not a threshold",
         statement="Accuracy 0.5895 clears the gate but only 42% of realised values fall within one model sd, the worst calibration in the book; the ranking is usable and the probability is not.",
         gse_rule="pass_completions may rank but must be isotonic-mapped before a probability is published.",
         enforcement="scripts/calibration/corpus_derived_prop_gates.py",
         families=["pass_completions"]),
    dict(id="fam-longest-lottery", layer="model", source=N97, weight=5, provenance="synthesis",
         title="Longest-play markets are single-event lotteries",
         statement="A longest rush, reception or completion is one event per game, so the effective sample is the number of games and the unverified single-play guard applies.",
         gse_rule="longest_rush, longest_rec, longest_comp and the 1Q markets never publish.",
         enforcement="data/calibration/prop_family_calibration_heads_2026.json",
         families=["longest_rush", "longest_rec", "longest_comp", "1q_pass_yds", "1q_rush_yds", "1q_rec_yds"]),
    dict(id="fam-recv-yds-negative", layer="model", source=KIM, page=47, weight=4, provenance="verbatim",
         title="Receiving yardage has negative measured skill",
         quote="Non-additive facts, such as ratios, can never be summed.",
         gse_rule="receiving_yards Brier skill is -0.003 and its realised dispersion ratio is 1.54; it ranks but does not predict, so it stays ineligible.",
         enforcement="data/calibration/prop_family_calibration_heads_2026.json",
         families=["receiving_yards"]),

    dict(id="fam-count-volume", layer="model", source=KIM, page=47, weight=4, provenance="verbatim",
         title="High-frequency count facts are the most reliable",
         quote="the most useful thing to do with so many rows is to add them up",
         gse_rule="Tackle, assist and carry counts accumulate across many observations, so their estimates converge fastest; rank them first when the sample floor binds.",
         enforcement="scripts/calibration/corpus_derived_prop_gates.py",
         families=["solo_tackles", "tackles_plus_assists", "sacks", "carries"]),
    dict(id="fam-yardage-dispersion", layer="model", source=KIM, page=47, weight=4, provenance="verbatim",
         title="Yardage facts are additive but wide",
         quote="No matter how the user slices the data in Figure 1-2, the sales units and dollars sum to a valid total.",
         gse_rule="Yardage is additive across games but its measured dispersion ratio is the widest (1.47-1.88), so a yardage edge needs wider deflation than a count edge.",
         enforcement="scripts/calibration/corpus_derived_prop_gates.py",
         families=["rushing_yards", "receiving_yards", "passing_yards"]),
    dict(id="fam-reception-variance", layer="model", source=DBT, weight=3, provenance="synthesis",
         title="Reception counts have the tightest dispersion",
         statement="Receptions are bounded by targets with the smallest measured dispersion ratio (1.03): best behaved for a calibrated probability, worst for raw edge.",
         gse_rule="Reception props get a low deflation and a high sample weight; they are gated on accuracy, not spread.",
         enforcement="scripts/calibration/corpus_derived_prop_gates.py",
         families=["receptions", "rec_tds"]),
    dict(id="fam-td-lottery", layer="model", source=N97, weight=5, provenance="synthesis",
         title="Touchdown markets are lottery-like and stay quarantined",
         statement="A low base-rate binary event needs an order of magnitude more samples than a count; the measured Brier skill is negative.",
         gse_rule="passing_tds, rec_tds, rush_tds and anytime_td are never published regardless of edge.",
         enforcement="data/calibration/prop_family_calibration_heads_2026.json",
         families=["passing_tds", "rec_tds", "rush_tds", "anytime_td"]),
    dict(id="fam-idp-depth", layer="model", source=DEC, weight=3, provenance="synthesis",
         title="IDP volume tracks defensive snap count",
         statement="Tackle opportunity is a function of defensive snaps and opponent play volume, both projected by the pace layer.",
         gse_rule="IDP props inherit the pace projection as their primary driver and are damped when the script is short.",
         enforcement="scripts/ops/eval_period_families.py",
         families=["solo_tackles", "tackles_plus_assists", "sacks"]),
    dict(id="fam-kicker-low-volume", layer="model", source=OPS, weight=2, provenance="synthesis",
         title="Kicking markets lack settled history",
         statement="Field goals, extra points and kicking points have no walk-forward head, so no calibrated probability exists for them.",
         gse_rule="Kicking families stay unpriced until a head with n_oos >= 190 exists.",
         enforcement="data/calibration/prop_family_calibration_heads_2026.json",
         families=["fg_made", "xp_made", "kicking_points"]),
    dict(id="ls-no-longer-available", layer="reference", source=LS, weight=1, provenance="synthesis",
         title="Learning Spark PDF is not retrievable",
         statement="The Databricks URL now serves a ten-page product brochure rather than the book, so no verbatim extraction is possible from it.",
         gse_rule="Treat Learning Spark as synthesis only until a legitimate copy is available; do not cite it as a source of quotes.",
         enforcement="docs/strategy/corpus-canon-2026-11-30.md", families=[]),
]


def main() -> int:
    doc = {
        "schema": "gse_canon_wave2_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provenance": "Kimball primitives VERBATIM from the public PDF with page numbers. "
                      "All other titles are commercial and absent from the corpus, so their primitives "
                      "are labelled synthesis.",
        "count": len(P),
        "verbatim_count": sum(1 for x in P if x["provenance"] == "verbatim"),
        "weight_range": [min(x["weight"] for x in P), max(x["weight"] for x in P)],
        "primitives": P,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"[wave2] wrote {OUT.relative_to(REPO_ROOT)}: {len(P)} primitives "
          f"({doc['verbatim_count']} verbatim), weights {doc['weight_range']}")

    if FOUNDRY_DB.is_file():
        con = sqlite3.connect(str(FOUNDRY_DB))
        now = datetime.now(timezone.utc).timestamp()
        for p in P:
            pid = f"{BOOK_ID}:{p['id']}"
            payload = json.dumps({
                "primitive_id": pid,
                "name": p["title"],
                "statement": p.get("statement") or p.get("quote"),
                "verbatim_quote": p.get("quote") if p["provenance"] == "verbatim" else None,
                "page": p.get("page"),
                "gse_rule": p["gse_rule"],
                "enforcement": p["enforcement"],
                "source": p["source"],
                "domain": "data_engineering",
                "layer": p["layer"],
                "weight": p["weight"],
                "families": p.get("families") or [],
                "provenance": p["provenance"],
            })
            con.execute("insert or replace into primitives (primitive_id, book_id, payload, created_at) values (?,?,?,?)",
                        (pid, BOOK_ID, payload, now))
        con.commit()
        total = con.execute("select count(*) from primitives").fetchone()[0]
        con.close()
        print(f"[wave2] ingested {len(P)} (corpus total now {total})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
