# Monorepo Wiring Closure Report (2026-12-02)

Generated: `2026-12-01 23:49:20 CST`
Audited Root: `packages/prediction-engine/src/` (non-test TS/JS modules: **1519**)

## Bucket Summary
- `A_WIRED_ACTIVE` (reachable from `apps/web`, `workers/`, or sibling `packages/`): **942**
- `B_HIGH_SIGNAL_ORPHAN` (substantive module, zero consumer reachability): **474**
- `C_SCRIPT_OR_OFFLINE` (reachable only from `scripts/` offline/CLI runners): **33**
- `D_SUPERSEDED_OR_STUB` (legacy/deprecated/small stub `<25 LOC`): **70**

## Top 30 Bucket B High-Signal Unwired Modules
| Module (`packages/prediction-engine/src/...`) | LOC | Internal In-Degree | Notes |
|---|---:|---:|---|
| `edge-lab/kernel/contract.ts` | 494 | 17 | Unreachable from web/workers/scripts |
| `tracking/cv-detector-contract.ts` | 102 | 11 | Unreachable from web/workers/scripts |
| `edge-lab/kernel/numeric.ts` | 216 | 7 | Unreachable from web/workers/scripts |
| `backtest/types.ts` | 118 | 7 | Unreachable from web/workers/scripts |
| `tracking/cv-movement-primitive.ts` | 272 | 6 | Unreachable from web/workers/scripts |
| `perception/cv-route-extract.ts` | 248 | 6 | Unreachable from web/workers/scripts |
| `film-features/film-provenance.ts` | 68 | 6 | Unreachable from web/workers/scripts |
| `film-features/film-types.ts` | 58 | 6 | Unreachable from web/workers/scripts |
| `research/types.ts` | 72 | 5 | Unreachable from web/workers/scripts |
| `perception/cv-separation-metrics.ts` | 169 | 4 | Unreachable from web/workers/scripts |
| `perception/cv-play.ts` | 116 | 4 | Unreachable from web/workers/scripts |
| `perception/cv-field-model.ts` | 85 | 4 | Unreachable from web/workers/scripts |
| `tracking/cv-field-landmarks.ts` | 932 | 3 | Unreachable from web/workers/scripts |
| `tracking/cv-homography.ts` | 388 | 3 | Unreachable from web/workers/scripts |
| `film/highlight-detector.ts` | 267 | 3 | Unreachable from web/workers/scripts |
| `perception/cv-formation-classify.ts` | 241 | 3 | Unreachable from web/workers/scripts |
| `perception/cv-tendencies.ts` | 177 | 3 | Unreachable from web/workers/scripts |
| `film-features/player-film-features.ts` | 138 | 3 | Unreachable from web/workers/scripts |
| `backtest/validate.ts` | 66 | 3 | Unreachable from web/workers/scripts |
| `tracking/cv-tracklet-association.ts` | 350 | 2 | Unreachable from web/workers/scripts |
| `perception/cv-scorebug-ocr.ts` | 300 | 2 | Unreachable from web/workers/scripts |
| `multiple-testing.ts` | 200 | 2 | Unreachable from web/workers/scripts |
| `film-features/film-priors.ts` | 164 | 2 | Unreachable from web/workers/scripts |
| `edge-lab/falsify.ts` | 141 | 2 | Unreachable from web/workers/scripts |
| `perception/cv-audio-align.ts` | 134 | 2 | Unreachable from web/workers/scripts |
| `edge-lab/features/log-odds-pool.ts` | 118 | 2 | Unreachable from web/workers/scripts |
| `research/registry.ts` | 117 | 2 | Unreachable from web/workers/scripts |
| `research/weighting.ts` | 102 | 2 | Unreachable from web/workers/scripts |
| `edge-lab/psql-readonly.ts` | 82 | 2 | Unreachable from web/workers/scripts |
| `backtest/grading.ts` | 71 | 2 | Unreachable from web/workers/scripts |

## Closure Actions Triggered in Wave 3
1. Wire canonical zero-bookmaker `shadow4_logit_equal` fusion + Venn-ABERS epistemic `prob_se` -> Baker-McHale Kelly + `weathernext-physics-bridge` Open-Meteo adapter into `packages/prediction-engine/src/nfl/omega-v56-shadow4-fusion.ts` and export cleanly.
2. Verify with native `tsx --test` tests so all invariants are enforced without relying on external DBs.
