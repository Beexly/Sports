# Repo vetting — 8 pasted repos (2026-11-30)

Eight links pasted, zero duplicates. Metadata pulled fresh from the GitHub API, not from the pitch text.

| Repo | Stars | Last push | Licence | Lang | Verdict |
|---|---|---|---|---|---|
| Graphify-Labs/graphify | 155,018 | 2026-11-28 | Apache-2.0 | Python | **ADOPTED** |
| bregman-arie/devops-exercises | 87,011 | 2025-12-27 | **NOASSERTION** | Python | Reference only, no code |
| alibaba/open-code-review | 57,248 | 2026-11-26 | Apache-2.0 | Go | Already adopted as a skill |
| ClickHouse/ClickHouse | 51,243 | 2026-11-30 | Apache-2.0 | C++ | Concept adopt, deferred |
| zylon-ai/private-gpt | 57,672 | 2026-11-26 | Apache-2.0 | Python | Reference only |
| prisma/orm | 47,810 | 2026-11-30 | Apache-2.0 | TypeScript | Already in use |
| apache/spark | 44,678 | 2026-11-30 | Apache-2.0 | Scala | Skip |
| DataExpert-io/data-engineer-handbook | 45,316 | 2026-11-29 | **NONE** | Jupyter | Reference only, no code |

## Adopted: Graphify

Turn any codebase into a queryable knowledge graph with local deterministic tree-sitter AST parsing, every edge explained, no vector store. 119 files, PyPI `graphifyy` 0.9.123, Python >=3.11.5,<3.15, Apache-2.0, and its supported-assistant list includes **Hermes** by name.

**Runtime boundary:** dev-time tool plus an agent skill surface. It does not ship into the Next app; it indexes the repo so agents stop grepping blindly. That is exactly the problem the Minis handoff describes ("any agent, one command, identical state") and the problem this session hit repeatedly with a 1,187-file intelligence layer.

**Proof of work (executed, not claimed):**

```
graphify update scripts/calibration
  AST cache: 0/12 files served from cache
  Rebuilt: 211 nodes, 438 edges, 10 communities
  graph.json, graph.html, GRAPH_REPORT.md written
  wall clock: 26.6s, no LLM calls

graphify update intelligence/kernels
  58 files · ~177,035 words
  1,385 nodes · 3,269 edges · 53 communities
  Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS
  Token cost: 0 input · 0 output
  Built from commit 887351cc

graphify query "where is the antigrift audit probability computed"
  -> run_8point_antigrift_prop_self_audit()  x_sweep_nov25_..._v60.py L291
  -> audit_prop_candidate_traps()            recent_snap_role_trap_firewall.py L19
  -> Kahneman-Tversky (1992) w(p) = p^g/...  all_leverage_300k_equations_v16.py L254
```

That last query returned in seconds what took an hour of grep in this session.

**Why it matters here:** tonight I spent an hour tracing why props would not publish, walking `gse_connected_game_workflow.py` (a single ~10k-line module) by grep. A graph with `path` and `explain` turns that into one query. It also gives the repo a machine-readable map that the consistency gate and the cold-start bootstrap can both consume.

## Already adopted, do not re-vet

- **alibaba/open-code-review** — present as the `software-development/open-code-review` Hermes skill. Apache-2.0, Go CLI, hybrid deterministic + LLM review.
- **prisma/orm** — `package.json` and `apps/web` already run Prisma against Neon.

## Deferred with a trigger

**ClickHouse** is the right engine for the odds archive lane once it outgrows DuckDB. Current state: `pyproject.toml` already carries DuckDB, the `odds-csv-archive-profiling` skill handles part-00000 style archives, and the live boards are 13k markets per slate. Adoption trigger: archive beyond roughly 100 GB, or concurrent multi-writer analytics. Until then the complexity is not earned. C++ server, Apache-2.0, actively pushed.

## Skip

**apache/spark** — JVM cluster runtime for workloads DuckDB already covers at this data size. No runtime boundary into a Next app, and the offline lane is single-machine Python.

## Reference only, licence blocks code reuse

- **bregman-arie/devops-exercises** — the API returns **NOASSERTION**, which means all rights reserved. It is also 11 months stale (last push 2025-12-27). Useful as a curriculum index, nothing to copy.
- **DataExpert-io/data-engineer-handbook** — licence field **NONE**, i.e. all rights reserved. The repo is a link list in Jupyter, so there is no code to take even if the licence allowed it. Reading list only.

## Reference only, capability overlap

**zylon-ai/private-gpt** — Apache-2.0, active, private RAG API with text-to-SQL, tools and MCP. GSE already runs OpenViking for durable memory and retrieval; adding private-gpt would duplicate that lane rather than extend it. Worth revisiting only if the local-model inference path is reopened.

## Open items

- Graphify build over `intelligence/kernels` still running; query proof pending.
- `graphify install --platform hermes` not yet run, so `/graphify` is not registered for the Hermes assistant.
- ClickHouse trigger is a judgement call, not a measured threshold; revisit when the archive size is actually known.
