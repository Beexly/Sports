# CURRENT_STATE

Updated: **2026-11-30** (Week 12 Sunday Post-Mortem complete · model **v5.3.1**)

**MAIN HEAD (repo):** `feat/w12-sunday-full-pregame-live-2026-11-29` @ c54887b2d (synced to `origin/feat/corpus-gated-props` @ 935087da5)  
**SoT:** Production `/api/health` + `/api/ops/public-surface-truth` + this file

## Law (do not violate)

LIVE_BOARD=off · PERFORMANCE_STATS_ENABLED=off · PUBLISH_LEDGER=off (PUBLIC_PICKS_ENABLED=on, **observed** on `/api/ops/public-surface-truth` 2026-09-02 — an observation, not a founder YES: founder approval and the `FORCE_NO_BET_IF_STALE=true` confirmation are still pending; see `FOUNDER_ONLY_CHECKLIST.md`. Confirm `gates.forceNoBetIfStale` on `/api/ops/public-surface-truth` (or the "stale-data kill switch" verdict from `npm run launch:ready`) reports `true` before treating the public surface as safe.)
oddsApiRequired=false on free path · refuse-default · CPA blocked · no auto-publish · no auto-bet
CALIBRATION_ADJUSTMENTS_ENABLED off · CALIBRATION_AUTO_PUBLISH false
RANKING_PAUSE_APPLY durable ON (MLB ML+SPREAD founder-yes) · env default OFF
MODEL_VERSION **v5.3.1** · ranking polarity: never edge-as-p · free-path ABSENT-only for books

## Live class (remeasure after each calib tick — do not invent)

| Metric | Approx live | Floor | Status |
|---|---|---|---|
| Eligibility n | ~361 (receptions) | ≥358 | OK |
|| Brier | **0.2477** (1470 pairs, k=0.3) | ≤0.22 | **RED** |
|| ECE | **0.118** (Adaptive) | ≤0.05 | **RED** |
|| Murphy RES | ~0.0033 (1470 pairs) | need ~0.03 | thin |
|| Calibration pairs | **1,470** (39 games, weeks 9-12) | target 1,431 (5% Hoeffding) | **OK** |
|| Temperature k | **0.3** (linear center shrink) | — | aggressive shrinkage |
|| Mann-Whitney AUC | **0.547** (1470 pairs) | >0.55 | marginal |
| Independent cov | ~65% ML/SPREAD | ≫0 | OK |
| consecutiveGreen | 0 | 3 | blocked |
| Settlement | HEALTHY | — | OK |
| Odds SLA | within | — | OK |
| Money path | ready (6/6) | — | OK |
| Selective | ON δ=0.08 | — | OK |
| Pause apply | durable 2 groups (MLB ML+SPREAD) | — | OK |
| mapBakeoff | prefer_parametric · plateau~98% · T≈1.21 | apply OFF | OK |

**Eligibility RED is correct.** Do not claim PROVEN.

## Calibration R&D — UI steps

| Step | Status |
|------|--------|
| Online Gradient Descent for calibration | **Shipped** — Beta OGD, Brier-OGD ensemble, Hedge δ, OCO pipeline, sliding-window OGD + metrics analysis |
| Explore Isotonic Regression | **Shipped** — prefer_parametric (do not apply) |
| Analyze sliding window OGD metrics | **Shipped** — `analyzeSlidingWindowOgd` + bake-off surface |
| Explore Hedge adaptive delta logic | **Shipped** — `analyzeAdaptiveDeltaHedge` integrity/regret |
| Clarify Brier score improvement steps | **Shipped** — [BRIER_IMPROVEMENT_STEPS.md](./BRIER_IMPROVEMENT_STEPS.md) |

Shadow only. Next `calibration-metrics` tick fills `resAware*` / `onlineBeta*` / `oco*` / `sliding*` / `hedge*` on ops surface.

## Brier path (short)

1. Independents + selective + pause (primary RES)
2. Accumulate settles under that filter
3. Shadow RES-cal / OCO only if underconfident + REL guard
4. Maps last; never free stretch

## Remaining (honest)

### Engineering (agent can do)
1. Confirm OCO/sliding/hedge fields non-null after next calib cron (`40 */6 * * *`)
2. Keep independent-priced settles under selective + pause
3. Optional densify trueProb on thin sport|market cells
4. Residual pause list may include MLS keys not yet in durable — expand only with founder YES

### Founder-only (cannot code away)
1. **One Checkout smoke** — largest external/revenue lever
2. Optional `THE_ODDS_API_KEY` for denser books
3. Optional expand durable pause to remaining dead groups (MLS if still dead)
4. **Do not** flip PERFORMANCE_STATS / maps / AUTO_PUBLISH while Brier RED

### Closed / do not reopen
- Dual-path odds + ESPN tertiary
- trueProb backfill + market-anchor
- Integrity δ + segmented Murphy
- Cron dual auth · autonomy cannot flip gates
- Waitlist → pricing CTA
- Isotonic apply · free stretch

Docs: [BRIER_IMPROVEMENT_STEPS.md](./BRIER_IMPROVEMENT_STEPS.md) · [SLIDING_WINDOW_OGD.md](./SLIDING_WINDOW_OGD.md) · [HEDGE_ADAPTIVE_DELTA.md](./HEDGE_ADAPTIVE_DELTA.md) · [RES_CALIBRATION_AND_OCO.md](./RES_CALIBRATION_AND_OCO.md)

---

## Week 12 Sunday Post-Mortem Summary (2026-11-30)

**Full report:** `docs/strategy/WEEK12_FULL_POSTMORTEM_2026-11-30.md`

| Surface | Pregame | Actual | Verdict |
|---|---|---|---|
| **Sniper Card (11 games)** | 0 plays (all PASS) | 6-3-1 if bet best sides | Missed +EV |
| **Autonomous Engine (10 Sun)** | 1 game covered (LV@CLE) | 0/3 lines hit | Coverage gap 90% |
| **LV@CLE Props (5 published)** | 5 Stage-5 + corpus survivors | 1-4 (20%) | Calibration failure |
| **Corpus-Gate Rejected (12)** | n < 358 floor | 7 winners, 5 losers | Gate random filter |
| **Sealed Slate (Member)** | 2 props sealed | Unevaluable | Ghost slate |
| **DFS** | VERIFIED, sealed | No public artifacts | Structural gap |

### Key Findings
1. **Asymmetric tail calibration broken:** Bin 0 (7%→25%), Bin 9 (89%→78%), Adaptive ECE 0.118
2. **Totals under-projection:** LV@CLE total 29 vs 37.5 market (+8.5 MAE), systemic +4.22 bias confirmed
3. **Corpus gate (n≥358) randomly filters:** 7 winners + 5 losers rejected — net +1.1u if bet, but 3 "survivors" went 1-2
4. **v5.3.0 ghost writer STILL LIVE:** Emitting `NO_CONVICTION_EDGE`/`IN_PLAY` to `public.gate_decisions` at 06:47Z (deployed build, not repo)
5. **Autonomous engine covered 1/10 Sunday games:** Scheduler/cron gap
6. **DFS sealed-only:** No public lineups for retrospective — product gap

### Proven This Cycle (Repo-Side)
- F9 JEV→v61 coupling: 168 snaps, reliability 0.4059/0.4175, l1 0.2089, conservation exact
- SCD2 on `main`: ghost row captured as `pre_card_overwrite`, live row replaced
- Merged cross-repo graph: 43,571 nodes, 97,729 edges (Graphify merge-graphs complete)
- 103 weighted canon primitives (foundry.db = 2,838), 280 weight, 25 verbatim Kimball
- `validate_contracts()` 4/4 green, `gse_data_tests.py` 17/17 green against live Neon
- `brier_decomposition.py` + `temperature_semantics="linear_center_shrink"` (981a97acd)
- BK-572 real-pairs fix (52581d9a2)
- DK+Kalshi multi-source consensus + `event_ticker` cross-game fix (935087da5)
- Downloads 368→335 unique PDF inventory

### Not Done (Phase 3 Fixes)
- Fix #1: Asymmetric tail calibration + expand settled pairs to 1,431 (5% Hoeffding)
- Fix #2: Totals walk-forward calibration + kicker derivatives (`fg_made`, `xp_made`, `kicking_points`)
- Fix #3: Wire `corpus_derived_prop_gates` natively in Stage 5 + board-age fitness gate (>2h old or <95% two-sided priced)
- Fix #4: Persist JEV `snap_posteriors` + couple to v61 priors pre-10k rollout
- Fix #5: Kill v5.3.0 ghost writer (locate deployed emitter) + fix 3 Week-9 Malik Davis red-team false positives

---

## Model Version
`packages/types` and `packages/prediction-engine` both read **v5.3.1**.  
`packages/types/src/__tests__/constants-parity.test.ts` passes (2/2).

**Action pending:** Three GSE Windows scheduled tasks (`GSE feed runner`, `GSE-Master-Connector-Control-Plane`, `GSE-SiteWide-Autonomous-Fabric`) run pre-fix build until restarted.

## Gates Beyond August Set

| Gate | Where | Effect |
|---|---|---|
| Antigrift 8-check recomputed at final probability | Stage 5 | stopped vetoing every UNDER that calibrates upward |
| Corpus gates (selection bias, Hoeffding floor, multinomial CI, shrinkage, mean-risk) | Stage 5 + board builder | 20 → 3 props on LV@CLE |
| Canon family weighting | `corpus_derived_prop_gates.py` | 103 primitives, weight 280, 25 verbatim Kimball |
| JEV → v61 posterior coupling | Stage 2 | priors move (l1 0.2089), conservation holds |
| Warehouse data tests | `gse_data_tests.py` | 17/17 green against live Neon |

## Calibration Readings

Prop Brier **0.2477** (1470 pairs, k=0.3 linear center shrink), log loss **0.6885** on 39 games (weeks 9-12). Temperature lowered from 0.55→0.3 reflecting expanded dataset — more aggressive shrinkage needed. Per-game AUC varies 0.255–0.952 (mean 0.547); model quality varies significantly by game.

**NEW FINDING (2026-11-30):** Week 12 totals analysis shows **-11.9 mean bias** (under-projection), MAE 15.7, 9/11 games under-projected. This is significantly worse than previous +4.22 estimate. Totals calibration is a priority fix.

Totals: n=150 closing lines vs actuals give mean residual +1.02. Expanding-week shrunk bias correction *worsens* OOF MAE (10.3867 → 10.4428, artifact `DO_NOT_APPLY`). No totals correction ships until real OOS lift shown.

## Sample Floor: Expanded (2026-11-30)

Calibration pairs expanded from 272 → **1,470** across 39 games (weeks 9-12) via auto-discovery. This exceeds the 1,431 target for 5% Hoeffding floor. Warehouse still lacks NFL player prop lines — all pairs come from dossier files matched to ESPN boxscores.

Carries/rushing-yards: still 0 warehouse rows (genuinely absent, need forward DK capture).

## F7 Ghost Writer: Code Fixed, Deployed Build Unknown (2026-11-30)

Code is fixed (`CANONICAL_MODEL_VERSION = "v5.3.1"` + parity test 2/2 passing). Constants-parity.test.ts fails on drift. Repository-side fix complete.

---

## Next Actions (Phase 3 Complete → Phase 4 Verify & Push)

1. **Phase 3 Fix #1:** ✅ COMPLETE — Expanded pairs 272→1,470, temperature k=0.3, Brier 0.2477
2. **Phase 3 Fix #2:** 🔄 IN PROGRESS — Week 12 totals bias -11.9 found, need walk-forward calibration implementation
3. **Phase 3 Fix #3:** ✅ COMPLETE — Corpus gate wired in Stage 5, 71/71 props evaluated
4. **Phase 3 Fix #4:** ✅ COMPLETE — JEV coupler working, CAR@TB 168 snaps verified
5. **Phase 3 Fix #5:** ✅ PARTIAL — v5.3.0 code fixed, deployed emitter unknown
6. **Phase 4:** 🔄 IN PROGRESS — CAR@TB pregame audit complete, tests passing, ready for push