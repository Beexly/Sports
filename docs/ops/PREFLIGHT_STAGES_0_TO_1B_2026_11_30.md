# Pre-flight: stages 0 → 1B proven for CAR @ TB

Run against the live priced board and the 23:57Z stage-0 context, with the operator hold
lifted (`GSE_OPERATOR_APPROVED_SIM_WEEKS=12`). Purpose: find every failure that would
otherwise surface *inside* a 158-snap, 10k-world run.

| Stage | Result |
|---|---|
| Stage 0 roster/board allowlist | **OK** — live as_of 2026-11-29, 344 excluded, 32 QB1s resolved, board accepted |
| Stage 1A, 38 coaching/scheme layers + 31 domains | **OK** — receipt `ddd2e30bdcb5`, 101 subpackages, CAR×18 / TB×18 in the telemetry (zero JAX) |
| Stage 1B, 5,367 equations / 22 engines | **OK** — receipt `c33c481874b3`, `engines_executed_count = 22` |
| Stage 2, 10k worlds + JEV spine | **BLOCKED** — `no_key` |

## What stage 1B actually logged

`equation_corpus_inventory` from this run, for CAR@TB rather than copied from a dossier:

```
equation_execution_registry_21419_evaluated : 21419
equations_active_above_min_sample          : 20019   (93.46%)
equations_held_below_min_sample            : 1400    ( 6.54%)
total_equations_and_scientific_premises_reviewed : 20644
gse_213_athlete_crossings_evaluated        : 7455
mind_staging_trainer_ready_records         : 1292
```

The 21,419 / 20,019 / 1,400 split reproduces the dossier exactly, so the ledger is stable
across runs and the held set is a genuine minimum-sample hold, not a per-run artifact.

`family_consumption_census` returns 4 families only — that is the thin surface the layer
audit flagged (26 layers exist as a weight table, not as 26 addressed families).

## Implication

Everything up to the model call is exercised end to end on tonight's real inputs. When a key
lands, stage 2 starts from a proven state rather than discovering stage-1 breakage at snap 1.
