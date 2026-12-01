# REMOTE EXECUTION TRACKER — CAR @ TB (2026-12-01T01:15Z)

Live state of the cloud takeover. Updated on disk after every commit so compaction cannot
drop a requirement. Branch `feat/mnf-w12-gate-remediation-2026-11-30` → PR #1313.

## STEP 0
- [x] Attachments read (5 doctrine/red-team docs).
- [x] Both CLI branches fetched; **zero stranded commits** — `feat/corpus-gated-props` (`981a97ac`)
      is a full ancestor of the W12 head, and `935087da5` is an ancestor too.
- [x] Reconciliation done by stacking off the W12 branch (they are the same line of history).
- [x] Python deps in one environment: numpy, pandas, scipy, scikit-learn, pytest, pyyaml, pyarrow,
      jevkit, plus every in-repo package now importable.
- [ ] Node deps (`tsx`, `vitest`) — not exercised; no Node test was required by any change.
- [ ] `graphify update` / `merge-graphs` — not run (the UA graph artifact regenerates on guard runs).
- [ ] `docs/ops/CANONICAL.md` — absent on this branch (Minis handoff item).

## PHASE 1
- [x] 1.1 `posted_total` no longer mutated; `_resolve_totals_calibration()` refuses the in-sample
      artifact on 4 checks; `TOTALS_CALIBRATION_QUARANTINE` binds at item level. `Under 43.5` was
      already off the active card at HEAD (only 2 unrelated pending plays) — nothing to remove.
- [x] 1.2 Both shrink layers removed (recorded in `calibration_layers`). Polarity audit: **no
      inversion** (AUC 0.547, 0 pushes). Root cause is different from the doctrine's guess — the prop
      head is at base-rate parity (0.2477 vs 0.2474 constant); 16/39 AUC<0.5 is real but is not a sign bug.
- [x] 1.3 `_check_board_fitness` fail-closed, real coverage, board timestamp authoritative, item-level
      disarm + `HALT_BOARD_FITNESS_FAILED`. Plus the bigger hole: the compiler stamped `_now()`.
- [x] 1.4 Week 9 drift root-caused (`5394dc2a6` regeneration), assertions tightened, provenance doc added.
- [ ] LV@CLE grading — **blocked**: no LV@CLE boxscore is committed; "LV 16-13" is unverifiable in-repo.

## PHASE 2
- [ ] 2.1 Equation/layer audit — done as an audit (`docs/engine/CAR_TB_LAYER_AND_EQUATION_AUDIT_2026_11_30.md`):
      26-layer stack is a weight table + counters, no per-layer output, 236 equations vanish between
      router B and C. **FAM_233 / +0.2301 does not exist anywhere in HEAD** — L26 exclusion already receipted.
- [ ] 2.2 JEV coupler load-bearing — spine runnable but **blocked on `OPENROUTER_API_KEY`**.

## PHASE 3
- [x] Arxiv pass recorded (3 citations) with the explicit call that no new calibration engine was wired.
- [ ] RQMC / copula work — not started.

## PHASE 4
- [x] 4.1 Kickers wired (`fg_made`, `xp_made`, `kicking_points`) from pbp + aliases; heads regenerated
      (n=204, all eligible); extraction re-verified 52/52 vs boxscores.
- [ ] 4.2 Period markets — projection surfaces only, no publish flags.
- [x] 4.3 Showdown DFS — not built; no DK draftables feed (Akamai 403).

## PHASE 5
- [x] Pinnacle prices full_game / 1H / 1Q (spread, total, ML, team totals, alternates) for
      CAR@TB — captured into the stage-0 context as `period_market_prices`. 1Q total 7.5
      (+100/-117), 1H 21.5, full 43.5: the market leans under early, consistent with an
      outdoor rock-fight and with the totals quarantine.

- [x] 5.1 Fresh live context pulled from ESPN (outdoor, Raymond James, 69F gust 7, 7 officials,
      both teams' injury reports — **Bobby Okereke OUT** for CAR). Written to
      `data/engine/car_tb_w12_stage0_live_context_2026_11_30.json`.
- [x] 5.2 Live board rebuilt from ESPN/DK lines (TB −3.5, O/U 43.5, 169 props) + 28 Pinnacle two-sided
      prices attached. **Coverage 28/169 = 17%**, well under the 95% gate.
- [~] 5.3 Stages 0, 1A and 1B all run green on live inputs (`docs/ops/PREFLIGHT_STAGES_0_TO_1B_2026_11_30.md`).
      Stage 2 is the only key-gated stage — **blocked on `OPENROUTER_API_KEY`**.

## PHASE 6
- [x] `pytest` 39/39 across four new suites; `connected-workflow-dossier-guard` PASS;
      `consistency-gate.mjs` 0 errors.
- [ ] `gse_data_tests.py` 17/17 — needs Neon `DATABASE_URL`.
- [x] Commits + pushes on every change (14 commits, PR #1313).

## BLOCKED — one key unblocks 5.3 and 2.2
```
export OPENROUTER_API_KEY=***
GSE_OPERATOR_APPROVED_SIM_WEEKS=12 python scripts/ops/build_week12_sunday_jev_spines.py --force --games "CAR@TB"
GSE_OPERATOR_APPROVED_SIM_WEEKS=12 python scripts/ops/gse_connected_game_workflow.py --away CAR --home TB --week 12
```
Even with the key the card cannot clear the 95% coverage gate tonight on free sources (17% priced).
Relaxing the gate is a one-line change and would weaken the invariant that caught the stale card.
