# Monorepo Wiring Closure Report (2026-12-02)

Generated: `2026-12-02 08:10:06 CST`
Audited Root: `packages/prediction-engine/src/` (non-test TS/JS modules: **1521**)

## Bucket Summary
- `A_WIRED_ACTIVE` (reachable from `apps/web`, `workers/`, or sibling `packages/`): **953**
- `B_HIGH_SIGNAL_ORPHAN` (substantive module, zero consumer reachability): **465**
- `C_SCRIPT_OR_OFFLINE` (reachable only from `scripts/` offline/CLI runners): **33**
- `D_SUPERSEDED_OR_STUB` (legacy/deprecated/small stub `<25 LOC`): **70**

## Top 30 Bucket B High-Signal Unwired Modules
| Module (`packages/prediction-engine/src/...`) | LOC | Internal In-Degree | Notes |
|---|---:|---:|---|
| `tracking/cv-detector-contract.ts` | 102 | 11 | Unreachable from web/workers/scripts |
| `tracking/cv-movement-primitive.ts` | 272 | 6 | Unreachable from web/workers/scripts |
| `perception/cv-route-extract.ts` | 248 | 6 | Unreachable from web/workers/scripts |
| `film-features/film-provenance.ts` | 68 | 6 | Unreachable from web/workers/scripts |
| `film-features/film-types.ts` | 58 | 6 | Unreachable from web/workers/scripts |
| `perception/cv-separation-metrics.ts` | 169 | 4 | Unreachable from web/workers/scripts |
| `perception/cv-play.ts` | 116 | 4 | Unreachable from web/workers/scripts |
| `perception/cv-field-model.ts` | 85 | 4 | Unreachable from web/workers/scripts |
| `tracking/cv-field-landmarks.ts` | 932 | 3 | Unreachable from web/workers/scripts |
| `tracking/cv-homography.ts` | 388 | 3 | Unreachable from web/workers/scripts |
| `film/highlight-detector.ts` | 267 | 3 | Unreachable from web/workers/scripts |
| `perception/cv-formation-classify.ts` | 241 | 3 | Unreachable from web/workers/scripts |
| `perception/cv-tendencies.ts` | 177 | 3 | Unreachable from web/workers/scripts |
| `film-features/player-film-features.ts` | 138 | 3 | Unreachable from web/workers/scripts |
| `tracking/cv-tracklet-association.ts` | 350 | 2 | Unreachable from web/workers/scripts |
| `perception/cv-scorebug-ocr.ts` | 300 | 2 | Unreachable from web/workers/scripts |
| `film-features/film-priors.ts` | 164 | 2 | Unreachable from web/workers/scripts |
| `edge-lab/falsify.ts` | 141 | 2 | Unreachable from web/workers/scripts |
| `perception/cv-audio-align.ts` | 134 | 2 | Unreachable from web/workers/scripts |
| `research/registry.ts` | 117 | 2 | Unreachable from web/workers/scripts |
| `edge-lab/psql-readonly.ts` | 82 | 2 | Unreachable from web/workers/scripts |
| `edge-lab/loaders/mlb-season-boundaries.ts` | 39 | 2 | Unreachable from web/workers/scripts |
| `nfl/gse_belichick_omni_causal_world_model.ts` | 1530 | 1 | Unreachable from web/workers/scripts |
| `reasoning-trace.ts` | 1389 | 1 | Unreachable from web/workers/scripts |
| `calibration/jackknife-plus.ts` | 732 | 1 | Unreachable from web/workers/scripts |
| `edge-lab/kernel/slots/neg-binomial.ts` | 422 | 1 | Unreachable from web/workers/scripts |
| `tracking/cv-camera-compensation.ts` | 400 | 1 | Unreachable from web/workers/scripts |
| `film/coverage-analyzer.ts` | 371 | 1 | Unreachable from web/workers/scripts |
| `edge-lab/kernel/slots/ess.ts` | 369 | 1 | Unreachable from web/workers/scripts |
| `edge-lab/refusal-census.ts` | 313 | 1 | Unreachable from web/workers/scripts |

## Closure Actions Triggered in Wave 3
1. Wire canonical zero-bookmaker `shadow4_logit_equal` fusion + Venn-ABERS epistemic `prob_se` -> Baker-McHale Kelly + `weathernext-physics-bridge` Open-Meteo adapter into `packages/prediction-engine/src/nfl/omega-v56-shadow4-fusion.ts` and export cleanly.
2. Verify with native `tsx --test` tests so all invariants are enforced without relying on external DBs.
