#!/usr/bin/env python3
"""Dimensional-modeling + architecture canon, extracted and ingested.

Eight titles were handed over. One of them is a lawfully public PDF — The Data
Warehouse Toolkit (Kimball) — so its primitives are VERBATIM with page numbers
(receipts layer). The other seven are commercial and not in the corpus, so their
primitives are SYNTHESIS, labelled as such per the 2026-11-13 doctrine.

Sources:
  Kimball & Ross, The Data Warehouse Toolkit (public PDF, 601 pp)
  Building Evolutionary Architectures (O'Reilly)
  Deciphering Data Architectures (O'Reilly)
  97 Things Every Data Engineer Should Know (O'Reilly)
  Pandas Cookbook (Packt)
  Apache Iceberg: The Definitive Guide (O'Reilly)
  Architecting an Apache Iceberg Lakehouse (Manning)
  Practical DataOps (Apress)

Writes data/corpus/dimensional_modeling_primitives_2026.json and appends the same
rows to Sports/foundry/foundry.db.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT = REPO_ROOT / "data" / "corpus" / "dimensional_modeling_primitives_2026.json"
FOUNDRY_DB = Path(r"C:\Users\Garrett\Sports\foundry\foundry.db")
BOOK_ID = "synth_dim_canon_2026"

KIM = "The Data Warehouse Toolkit (Kimball & Ross)"
EVO = "Building Evolutionary Architectures (O'Reilly)"
DEC = "Deciphering Data Architectures (O'Reilly)"
N97 = "97 Things Every Data Engineer Should Know (O'Reilly)"
PAN = "Pandas Cookbook (Packt)"
ICE = "Apache Iceberg: The Definitive Guide (O'Reilly)"
LAK = "Architecting an Apache Iceberg Lakehouse (Manning)"
OPS = "Practical DataOps (Apress)"

P = [
    # ------------------------------------------------ Kimball, verbatim ------
    dict(id="dim-four-step", layer="model", source=KIM, page=74, provenance="verbatim",
         title="Four-step dimensional design process",
         quote="The four key decisions made during the design of a dimensional model include: 1. Select the business process. 2. Declare the grain. 3. Identify the dimensions. 4. Identify the facts.",
         gse_rule="Every GSE fact artifact names its business process, grain, dimensions and facts before a column is written.",
         enforcement="docs/contracts/", severity="error"),
    dict(id="dim-declare-grain", layer="model", source=KIM, page=107, provenance="verbatim",
         title="Not declaring the grain is the most frequent design error",
         quote="Declaring the grain is a critical step that can't be taken lightly. In debugging thousands of dimensional designs over the years, the most frequent error is not declaring the grain of the fact table at the beginning of the design process.",
         gse_rule="A fact table without a declared grain is rejected. picks is one row per (game, market); gate_decisions one row per (game, market, evaluation); prop pairs one row per (game, player, stat).",
         enforcement="scripts/data/gse_data_tests.py", severity="error"),
    dict(id="dim-conformed", layer="model", source=KIM, page=58, provenance="verbatim",
         title="Without conformed dimensions the model becomes a stovepipe",
         quote="Without shared, conformed dimensions, a dimensional model becomes a standalone application. Isolated stovepipe data sets that cannot be tied together are the bane of the DW/BI movement.",
         gse_rule="Team, player and game dimensions are shared across boards, dossiers, picks and settlement. No lane invents its own team naming.",
         enforcement="scripts/data/gse_data_tests.py", severity="error"),
    dict(id="dim-surrogate-keys", layer="model", source=KIM, page=56, provenance="verbatim",
         title="Surrogate keys are assigned during dimension processing",
         quote="Many of these defined subsystems focus on dimension table processing, such as surrogate key assignments, code lookups to provide appropriate descriptions, splitting, or combining columns to present the appropriate data values.",
         gse_rule="Every dimension row has an internal key independent of the source id; external ids (ESPN, GSIS) are attributes, not primary keys.",
         enforcement="scripts/data/gse_data_tests.py", severity="warn"),
    dict(id="dim-default-member", layer="model", source=KIM, page=78, provenance="verbatim",
         title="Every dimension needs an unknown / not-applicable row",
         quote="associated dimension table must have a default row (and surrogate key) representing the unknown or not applicable condition.",
         gse_rule="Dimensions carry a sentinel row so a fact never points at a NULL foreign key; unknown is a member, not an absence.",
         enforcement="scripts/data/gse_data_tests.py", severity="warn"),
    dict(id="dim-nulls-in-facts", layer="model", source=KIM, page=78, provenance="verbatim",
         title="Null measurements are acceptable, null keys are not",
         quote="Null-valued measurements behave gracefully in fact tables. The aggregate functions (SUM, COUNT, MIN, MAX, and AVG) all do the right thing with null facts.",
         gse_rule="A fact may have a null measure but never a null dimension key. picks.line is the measure and is required; picks.gameId is the key and is required.",
         enforcement="scripts/data/gse_data_tests.py", severity="error"),
    dict(id="dim-conformed-facts", layer="model", source=KIM, page=78, provenance="verbatim",
         title="Conformed facts share one technical definition",
         quote="If the same measurement appears in separate fact tables, care must be taken to make sure the technical definitions of the facts are identical if they are to be compared.",
         gse_rule="edge, probability and kelly units have one definition each across board, dossier, picks and settlement. A second definition is a defect.",
         enforcement="docs/contracts/calibration_pairs.md", severity="error"),
    dict(id="dim-bus-matrix", layer="model", source=KIM, page=69, provenance="verbatim",
         title="The bus matrix aligns processes with shared dimensions",
         quote="The prime deliverable for this activity, the enterprise data warehouse bus matrix, will be fully vetted in Chapter 4. The matrix also serves as a useful tool for touting the potential benefits of a more rigorous master data management platform.",
         gse_rule="A GSE bus matrix exists: rows are processes (board, dossier, sim, gate, card, settlement), columns are dimensions (game, team, player, market, time).",
         enforcement="docs/contracts/", severity="warn"),
    dict(id="dim-factless", layer="model", source=KIM, page=80, provenance="verbatim",
         title="Factless fact tables record events without measures",
         quote="Although most measurement events capture numerical results, it is possible that the event merely records a set of dimensional entities coming together at a moment in time.",
         gse_rule="gate_decisions is a factless fact: it records that an evaluation happened for a (game, market) at a time, with the verdict as a dimension attribute.",
         enforcement="scripts/data/gse_data_tests.py", severity="warn"),
    dict(id="dim-snapshot-types", layer="model", source=KIM, page=46, provenance="verbatim",
         title="Transaction, periodic and accumulating snapshots are different facts",
         quote="OLAP cubes gracefully support transaction and periodic snapshot fact tables, but do not handle accumulating snapshot fact tables because of the limitations on overwriting data.",
         gse_rule="A board is a periodic snapshot; a pick is an accumulating snapshot (open -> settled); a settlement event is a transaction. They are separate facts, never one mutable row.",
         enforcement="scripts/ops/ingest_card_to_picks.py", severity="error"),

    # ---------------------------------------------- synthesis, 7 books -------
    dict(id="arch-fitness-functions", layer="arch", source=EVO, provenance="synthesis",
         title="Architecture rules must be executable fitness functions",
         statement="Architectural intent that lives only in a document decays. Encode it as automated checks that run on every change, with an explicit evolvability budget.",
         gse_rule="Every architectural rule in this canon has a test or a gate; a rule without one is deleted from the canon rather than kept as prose.",
         enforcement="scripts/data/gse_data_tests.py", severity="error"),
    dict(id="arch-last-responsible-moment", layer="arch", source=EVO, provenance="synthesis",
         title="Defer irreversible decisions, decide at the last responsible moment",
         statement="Delay choices that lock you in until the information needed to make them is available; keep reversible options open.",
         gse_rule="Storage, warehouse and price-source choices stay swappable behind a contract; DuckDB today, ClickHouse only on a measured trigger.",
         enforcement="docs/strategy/repo-vetting-2026-11-30.md", severity="warn"),
    dict(id="arch-coupling-dimensions", layer="arch", source=DEC, provenance="synthesis",
         title="Separate the architecture into named, independently evolvable layers",
         statement="A data architecture is a set of coupled decisions about storage, ingestion, processing and serving; naming each layer makes the coupling visible and testable.",
         gse_rule="The six GSE layers are named and each artifact declares which layer produced it.",
         enforcement="docs/contracts/", severity="warn"),
    dict(id="arch-monolith-vs-mesh", layer="arch", source=DEC, provenance="synthesis",
         title="Choose centralisation or domain ownership deliberately",
         statement="A central warehouse and a data mesh solve different problems; mixing them accidentally produces neither.",
         gse_rule="GSE runs a central warehouse (Neon) with domain-owned producers (boards, sims, calibration). Producers own their contracts; the warehouse owns conformance.",
         enforcement="docs/contracts/", severity="warn"),
    dict(id="eng-one-thing-versioning", layer="eng", source=N97, provenance="synthesis",
         title="Version your data, not only your code",
         statement="Data changes shape and meaning; a dataset without a version cannot be reproduced or rolled back.",
         gse_rule="Every artifact carries schema_version and a build commit; the calibration map, pairs and dossiers all record provenance.",
         enforcement="docs/strategy/LEARNINGS-2026-11-30.md", severity="error"),
    dict(id="eng-small-batches", layer="eng", source=N97, provenance="synthesis",
         title="Prefer many small idempotent batches over one large run",
         statement="Small batches bound the blast radius, shorten feedback and make retries cheap.",
         gse_rule="Slates are built per game and merged, never as one monolith; a failing game does not block the others.",
         enforcement="scripts/ops/autonomous_pregame_board.py", severity="warn"),
    dict(id="pandas-vectorise", layer="compute", source=PAN, provenance="synthesis",
         title="Vectorise, never iterate rows",
         statement="Row-wise iteration in Python is one to two orders of magnitude slower than columnar operations; use vectorised expressions and avoid apply where a vector exists.",
         gse_rule="Hot paths use numpy/pandas vectorised ops; a per-row Python loop over a 10k vector is a defect.",
         enforcement="scripts/ops/build_prop_calibration.py", severity="warn"),
    dict(id="pandas-dtype-discipline", layer="compute", source=PAN, provenance="synthesis",
         title="Dtypes are a contract",
         statement="Category, nullable integers and explicit float widths prevent silent coercion and memory blowups.",
         gse_rule="Calibration and pair builders declare dtypes and never rely on inference for keys or counts.",
         enforcement="scripts/ops/build_prop_calibration_pairs.py", severity="warn"),
    dict(id="iceberg-hidden-partitioning", layer="storage", source=ICE, provenance="synthesis",
         title="Hidden partitioning keeps queries partition-pruned automatically",
         statement="Partition transforms are declared on the table, not the query, so a filter on the logical column prunes without the user knowing the layout.",
         gse_rule="Archive tables declare partition transforms on date/sport so a slate query prunes without hand-written filters.",
         enforcement="docs/contracts/board_artifact.md", severity="warn"),
    dict(id="iceberg-snapshots", layer="storage", source=ICE, provenance="synthesis",
         title="Every write creates an immutable snapshot",
         statement="Table state advances by appending a snapshot, enabling time travel, rollback and incremental reads.",
         gse_rule="Artifacts are append-only snapshots addressed by timestamp; a rebuild writes a new snapshot rather than mutating the old one.",
         enforcement="data/audits/full_workflow/", severity="error"),
    dict(id="lakehouse-medallion", layer="arch", source=LAK, provenance="synthesis",
         title="Bronze, silver, gold with rising guarantees",
         statement="Raw landing, cleaned and conformed, then business-level aggregates, each layer with its own quality contract.",
         gse_rule="Board (bronze) -> stage0/1 (silver) -> stage2-5 and calibration (gold). A gold artifact may not read bronze directly.",
         enforcement="scripts/ops/gse_connected_game_workflow.py", severity="error"),
    dict(id="dataops-feedback-loop", layer="ops", source=OPS, provenance="synthesis",
         title="Measure the data pipeline like a product",
         statement="Cycle time, defect escape rate and change failure rate are the data pipeline's SLOs; without them, quality work is anecdotal.",
         gse_rule="The ledger records runs, failures and elapsed time; the reconciliation between card and settlement is the defect-escape metric.",
         enforcement="data/audits/auto_pregame/ledger.jsonl", severity="warn"),
    dict(id="dataops-automate-gates", layer="ops", source=OPS, provenance="synthesis",
         title="Automate the gate, not the vigilance",
         statement="Manual review does not scale; encode the check and let humans review exceptions.",
         gse_rule="Every rule in this canon that can be a test is a test; human review is reserved for exceptions the tests surface.",
         enforcement="scripts/data/gse_data_tests.py", severity="error"),
]


def main() -> int:
    doc = {
        "schema": "gse_dimensional_and_architecture_canon_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provenance": "Kimball primitives are VERBATIM from the public PDF with page numbers (receipts layer). "
                      "The other seven titles are commercial and absent from the corpus; their primitives are "
                      "SYNTHESIS, labelled as such.",
        "sources": [KIM, EVO, DEC, N97, PAN, ICE, LAK, OPS],
        "count": len(P),
        "verbatim_count": sum(1 for x in P if x["provenance"] == "verbatim"),
        "primitives": P,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"[dim-canon] wrote {OUT.relative_to(REPO_ROOT)} with {len(P)} primitives "
          f"({doc['verbatim_count']} verbatim, {len(P)-doc['verbatim_count']} synthesis)")

    if FOUNDRY_DB.is_file():
        con = sqlite3.connect(str(FOUNDRY_DB))
        now = datetime.now(timezone.utc).timestamp()
        n = 0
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
                "severity": p["severity"],
                "provenance": p["provenance"],
            })
            con.execute("insert or replace into primitives (primitive_id, book_id, payload, created_at) values (?,?,?,?)",
                        (pid, BOOK_ID, payload, now))
            n += 1
        con.commit()
        total = con.execute("select count(*) from primitives").fetchone()[0]
        con.close()
        print(f"[dim-canon] ingested {n} primitives (corpus total now {total})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
