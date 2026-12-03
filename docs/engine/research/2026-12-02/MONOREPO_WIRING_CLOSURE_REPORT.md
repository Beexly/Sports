# Monorepo Wiring Closure Report (2026-12-02)

Generated: `2026-12-02 13:26:31 CST`
Audited Root: `packages/prediction-engine/src/` (non-test TS/JS modules: **1525**)

## Bucket Summary
- `A_WIRED_ACTIVE` (reachable from `apps/web`, `workers/`, or sibling `packages/`): **1044**
- `B_HIGH_SIGNAL_ORPHAN` (substantive module, zero consumer reachability): **381**
- `C_SCRIPT_OR_OFFLINE` (reachable only from `scripts/` offline/CLI runners): **30**
- `D_SUPERSEDED_OR_STUB` (legacy/deprecated/small stub `<25 LOC`): **70**

## Top 30 Bucket B High-Signal Unwired Modules
| Module (`packages/prediction-engine/src/...`) | LOC | Internal In-Degree | Notes |
|---|---:|---:|---|
| `tracking/cv-detector-contract.ts` | 102 | 11 | Unreachable from web/workers/scripts |
| `tracking/cv-field-landmarks.ts` | 932 | 3 | Unreachable from web/workers/scripts |
| `tracking/cv-homography.ts` | 388 | 3 | Unreachable from web/workers/scripts |
| `film/highlight-detector.ts` | 267 | 3 | Unreachable from web/workers/scripts |
| `tracking/cv-tracklet-association.ts` | 350 | 2 | Unreachable from web/workers/scripts |
| `research/registry.ts` | 117 | 2 | Unreachable from web/workers/scripts |
| `edge-lab/psql-readonly.ts` | 82 | 2 | Unreachable from web/workers/scripts |
| `edge-lab/loaders/mlb-season-boundaries.ts` | 39 | 2 | Unreachable from web/workers/scripts |
| `nfl/gse_belichick_omni_causal_world_model.ts` | 1530 | 1 | Unreachable from web/workers/scripts |
| `tracking/cv-camera-compensation.ts` | 400 | 1 | Unreachable from web/workers/scripts |
| `film/coverage-analyzer.ts` | 371 | 1 | Unreachable from web/workers/scripts |
| `edge-lab/refusal-census.ts` | 313 | 1 | Unreachable from web/workers/scripts |
| `edge-lab/loaders/statcast-features.ts` | 312 | 1 | Unreachable from web/workers/scripts |
| `edge-lab/loaders/mlb-platoon-splits.ts` | 267 | 1 | Unreachable from web/workers/scripts |
| `edge-lab/covariate-pfeatures.ts` | 265 | 1 | Unreachable from web/workers/scripts |
| `perception/cv-route-combinations.ts` | 264 | 1 | Unreachable from web/workers/scripts |
| `tracking/pinhole-jacobian.ts` | 246 | 1 | Unreachable from web/workers/scripts |
| `perception/cv-play-segmentation.ts` | 240 | 1 | Unreachable from web/workers/scripts |
| `film/film-splitter.ts` | 204 | 1 | Unreachable from web/workers/scripts |
| `expected-metrics/defensive-target-share.ts` | 196 | 1 | Unreachable from web/workers/scripts |
| `consensus.ts` | 170 | 1 | Unreachable from web/workers/scripts |
| `research/calibration.ts` | 157 | 1 | Unreachable from web/workers/scripts |
| `edge-lab/market-calibration-violation.ts` | 134 | 1 | Unreachable from web/workers/scripts |
| `tracking/cv-homography-source.ts` | 132 | 1 | Unreachable from web/workers/scripts |
| `tracking/cv-rotation-deskew.ts` | 131 | 1 | Unreachable from web/workers/scripts |
| `nfl-adv/composite-qb.ts` | 124 | 1 | Unreachable from web/workers/scripts |
| `edge-lab/run-real-backtest.ts` | 121 | 1 | Unreachable from web/workers/scripts |
| `nfl-adv/first-down-quadrants.ts` | 113 | 1 | Unreachable from web/workers/scripts |
| `backtest/harness.ts` | 111 | 1 | Unreachable from web/workers/scripts |
| `evidence/family-coefficients.ts` | 111 | 1 | Unreachable from web/workers/scripts |

## Closure Actions Triggered in Wave 3
1. Wire canonical zero-bookmaker `shadow4_logit_equal` fusion + Venn-ABERS epistemic `prob_se` -> Baker-McHale Kelly + `weathernext-physics-bridge` Open-Meteo adapter into `packages/prediction-engine/src/nfl/omega-v56-shadow4-fusion.ts` and export cleanly.
2. Verify with native `tsx --test` tests so all invariants are enforced without relying on external DBs.
