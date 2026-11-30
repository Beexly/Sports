# CURRENT_STATE

Updated: **2026-08-10** (sliding OGD + Hedge analysis + Brier steps · model **v5.2.6**)

**MAIN HEAD (repo):** production SHA via `/api/ops/public-surface-truth`  
**SoT:** Production `/api/health` + `/api/ops/public-surface-truth` + this file

## Law (do not violate)

LIVE_BOARD=off · PERFORMANCE_STATS_ENABLED=off · PUBLISH_LEDGER=off (PUBLIC_PICKS_ENABLED=on, **observed** on `/api/ops/public-surface-truth` 2026-09-02 — an observation, not a founder YES: founder approval and the `FORCE_NO_BET_IF_STALE=true` confirmation are still pending; see `FOUNDER_ONLY_CHECKLIST.md`. Confirm `gates.forceNoBetIfStale` on `/api/ops/public-surface-truth` (or the "stale-data kill switch" verdict from `npm run launch:ready`) reports `true` before treating the public surface as safe.)  
oddsApiRequired=false on free path · refuse-default · CPA blocked · no auto-publish · no auto-bet  
CALIBRATION_ADJUSTMENTS_ENABLED off · CALIBRATION_AUTO_PUBLISH false  
RANKING_PAUSE_APPLY durable ON (MLB ML+SPREAD founder-yes) · env default OFF  
MODEL_VERSION **v5.2.6** · ranking polarity: never edge-as-p · free-path ABSENT-only for books

## Live class (remeasure after each calib tick — do not invent)

| Metric | Approx live | Floor | Status |
|---|---|---|---|
| Eligibility n | ~339 | ≥100 | OK |
| Brier | **0.2478** | ≤0.22 | **RED** |
| ECE | **0.0357** | ≤0.05 | GREEN |
| Murphy RES | **0.0048** | need ~0.03 | thin |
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

# Update — 2026-11-30 (supersedes the numbers above, not the Law)

The header above is a 2026-08-10 snapshot pinned to v5.2.6. The **Law section still
stands** and nothing here flips a gate. Everything below is measured state.

## Model version

`packages/types` exported `CANONICAL_MODEL_VERSION = "v5.3.0"` while
`packages/prediction-engine` pinned `MODEL_VERSION = "v5.3.1"`. The ingestion
pipeline stamps every `gate_decision` with the first, so production received
simultaneous writes from a retired version (2,114 `NO_CONVICTION_EDGE` rows at
02:02Z) and the live one. Both constants now read **v5.3.1** and
`packages/types/src/__tests__/constants-parity.test.ts` fails the build on drift.

**Action still pending:** the three GSE Windows scheduled tasks
(`GSE feed runner`, `GSE-Master-Connector-Control-Plane`,
`GSE-SiteWide-Autonomous-Fabric`) run the pre-fix build until restarted.

## Gates that now exist beyond the August set

| Gate | Where | Effect |
|---|---|---|
| Antigrift 8-check recomputed at final probability | Stage 5 | stopped vetoing every UNDER that calibrates upward |
| Corpus gates (selection bias, Hoeffding floor, multinomial CI, shrinkage, mean-risk) | Stage 5 + board builder | 20 → 3 props on LV@CLE |
| Canon family weighting | `corpus_derived_prop_gates.py` | 103 primitives, weight 280, 25 verbatim Kimball |
| JEV → v61 posterior coupling | Stage 2 | priors move (l1 0.2089), conservation holds |
| Warehouse data tests | `gse_data_tests.py` | 17/17 green against live Neon |

## Calibration readings

The August Brier 0.2478 / ECE 0.0357 table above predates the current engine.
This cycle's measured numbers: prop Brier 0.2433 → **0.2300** and log loss
0.6990 → **0.6516** on 272 real pairs, temperature k=0.55 stable at 0.50–0.65
leave-one-game-out. Totals remain the weak family, which is
why no total play ships. The earlier "+4.2 under-projection" figure was not
reproduced on settled 2026 games: n=150 closing lines vs actuals give a mean
residual of only +1.02, and an expanding-week shrunk bias correction *worsens*
OOF MAE (10.3867 -> 10.4428, artifact `DO_NOT_APPLY`). No totals correction
ships until real OOS lift is shown.

## Sample floor: partially broken (2026-11-30 correction)

The earlier "cannot be broken from the warehouse" claim was wrong. Neon holds
146,860 `player_receptions` closing snapshots across 56 games (the-odds-api,
2026-08-22..10-13). Joining `odds_line_snapshots.gameId -> games.id` and
`games` team names -> nflverse week codes, slug -> `players.fullName` ->
`playerId`, then `player_game_stats(season=2026, week)` yields **361 walk-forward
receptions pairs across 30 NFL games (weeks 1,2,3,4,6)**, clearing the n=358
floor. 76 pairs carry >=3 prior player games. Receptions-only: carries and
rushing-yards props are genuinely absent (0 rows), so those families still
require forward DK capture.

Expanding-window PAVA isotonic (folded by week, 330 OOF rows) *degrades* Brier
0.250474 -> 0.282255 (+0.031781): market de-vig probabilities are already
near-optimal at this sample size. Artifact marked `DO_NOT_APPLY`; no map ships.

## F7 ghost writer: still live (2026-11-30 correction)

Code is fixed (`CANONICAL_MODEL_VERSION = "v5.3.1"` + parity test 2/2), but
`public.gate_decisions` is still receiving v5.3.0 writes at 06:47Z
(`NO_CONVICTION_EDGE`, `isBootstrap=false`, evidenceRefs markets/bookmakerCount,
315 rows in 3 days). Neon `cron.job` has only vacuum/analyze jobs, so the
emitter is a deployed build (Vercel cron or GCP Cloud Run `gse-ml-service`),
not repo source. Needs owner redeploy; repo-side fix cannot reach it.

## Proven this cycle

- F9 coupling: 168 snaps, reliability 0.4059/0.4175, `away_pass_rate_adj -0.0798`,
  `away_off_epa_adj -0.0318`, five share tilts per team, l1 0.2089, sim 42.33 → 42.31,
  conservation rec 0.0 / rush -0.016. (Corrected: see 2026-11-30 note above —
  deployed v5.3.0 ghost writer still active; repo code is fixed.)
- SCD2 on `main`: ghost row captured as `pre_card_overwrite`, live row replaced.
- Merged cross-repo graph: 43,571 nodes, 97,729 edges.

## Not done

Minis branch recovery, contract validator, board-age fitness gate, exposure blast
radius, Kalshi third feed, kicker derivatives, totals bias, Downloads PDF
extraction, and the unified Antigravity state document.

