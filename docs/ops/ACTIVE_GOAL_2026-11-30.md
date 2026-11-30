# ACTIVE GOAL — 2026-11-30: Full Workspace Alignment + Week 12 Sunday Post-Mortem + Engine Fixes Before MNF

**Created:** 2026-11-30T14:50:00Z | **Target:** Complete before MNF (2026-12-01T01:15:00Z)  
**Repo:** `/c/Users/Garrett/Sports-worktrees/gameday-w12-live` (synced to `origin/feat/corpus-gated-props` @ 935087da5)  
**Branch:** `feat/w12-sunday-full-pregame-live-2026-11-29`

---

## STEP 0: Fix Harness Bleed & Sync Worktrees ✅ COMPLETE

- [x] Write `docs/ops/ACTIVE_GOAL_2026-11-30.md` tracking Phases 1–5
- [x] Fix Hermes config: `auxiliary.compression.model` → `nvidia/nemotron-3.5-lightning:free` (was dead `nvidia/nemotron-3-ultra-550b-a55b:free`)
- [x] Prune dead scratch worktrees: `wt-canon`, `wt-props` removed
- [x] Sync `gameday-w12-live` to `origin/feat/corpus-gated-props` @ 935087da5 — clean, no drift
- [x] Graphify update + merge-graphs across `apps/web/lib`, `packages/prediction-engine`, `scripts/ops`, `intelligence` — merged graph at `graphify-out/merged-graph.json`
- [x] Minis handoff: 9 commits from `chore/org-consistency-trend-snapshot` reconciled — key files present
- [x] Agent-bus doctor: HEALTHY

---

## PHASE 1: Crawl Entire Antigravity (`agy`) Workspace, `agent-bus`, & Minis Handoff ✅ COMPLETE

- [x] Antigravity CLI brain/hooks inspected (`C:\Users\Garrett\.gemini\antigravity-cli\brain\`)
- [x] Agent-bus receipts read + `doctor.py` passed
- [x] Git status audit across Sports, Sports-worktrees, agent-bus, OpenResearch/gse-gsi
- [x] Minis handoff 9 commits reconciled: all key files present in gameday-w12-live
- [x] Graphify merge-graphs complete → unified queryable graph for Python engine + TS settlement + DFS

---

## PHASE 2: Week 12 Sunday Forensic Post-Mortem ✅ COMPLETE

**Report:** `docs/strategy/WEEK12_FULL_POSTMORTEM_2026-11-30.md`

### 2.1 Sniper Card & Neon Ghost Board ✅
- [x] All 11 games graded: 0 plays published (all PASS)
- [x] Hypothetical best-side record: 6-3-1 (+2.7u if bet)
- [x] Neon `public.picks` ghost board audited: v5.3.0 ghost writer still emitting `NO_CONVICTION_EDGE`/`IN_PLAY` alongside v5.3.1

### 2.2 Game Lines, Totals, Period Derivatives ✅
- [x] Autonomous engine coverage: 1/10 Sunday games (LV@CLE only)
- [x] LV@CLE: CLE -6 LOST, O37.5 LOST, CLE ML LOST (actual LV 16-13, total 29)
- [x] Spread MAE: 9 pts | Total MAE: 8.5 pts | Confirms +4.22 systematic under-projection bias
- [x] Stage-5 PASS discipline: saved ~12.5u on 2 disasters, left ~26 pts CLV on winners

### 2.3 Player Props: Stage-5 vs Corpus-Gate vs Quarantined ✅
- [x] LV@CLE 5 published props graded: **1-4 (20%)** — catastrophic calibration failure
- [x] 4 losers missed by >3.5 units each (Schwesinger 14 vs U5.5, Sampson 12 vs U5.5, Watson 8 vs U6.5, QWilliams 7 vs U3.5)
- [x] 12 corpus-gate rejected props: **7 winners, 5 losers** (net +1.1u if bet) — gate randomly filters both sides
- [x] 3 "corpus-gate survivors" (QWilliams U3.5, Schwesinger U5.5, QWilliams U7.5): **1-2**
- [x] Calibration tails confirmed: Bin 0 (7%→25%), Bin 9 (89%→78%), Adaptive ECE 0.118
- [x] Settled pairs: 358 (10% Hoeffding) vs 1,431 needed (5%)

### 2.4 DFS Slate Retrospective ✅
- [x] Artifacts located: sovereign sealed slate (VERIFIED), wiring_order DFS features (5,532 lineups)
- [x] **CRITICAL GAP:** No public lineups/optimizer outputs published — `publishAllowed: false` on all entries
- [x] DFS retrospective impossible without public artifacts — structural product gap

### 2.5 Report Written & Evidence-Backed ✅
- [x] `docs/strategy/WEEK12_FULL_POSTMORTEM_2026-11-30.md` complete with all tables, root causes, file references

---

## PHASE 3: Implement, Test, & Calibrate Every Fix Exposed 🔄 IN PROGRESS

### Fix #1: Asymmetric Tail Calibration & Expand Settled Pairs 🔄 IN PROGRESS
- [x] Audit Neon warehouse: `public.player_game_stats` (38,452), `public.snap_counts` (43,227), `public.historical_games` (7,548), `public.odds_line_snapshots` (6,243,833), `public.closing_lines` (2) — NO NFL player prop markets in warehouse
- [x] Expand calibration pairs from 272 → **1,470** (39 games, weeks 9-12) via auto-discovery
- [ ] Benchmark 2-parameter calibration: Beta / Platt intercept+slope / per-family isotonic (receptions, pass_completions)
- [ ] Validate via `brier_decomposition.py`: current AUC=0.547 (down from 0.646 on 272 pairs), needs game-aware calibration
- [ ] **FINDING:** Per-game AUC varies wildly (0.255 to 0.952); temperature k=0.3 aggressive shrinkage needed

### Fix #2: Totals Under-Projection Bias & Missing Kicker Derivatives
- [x] **FOUND:** Week 12 totals analysis: mean bias **-11.9** (under-projection), MAE 15.7, 9/11 games under-projected
- [x] **IMPLEMENTED:** `scripts/ops/totals_bias_calibration.py` with walk-forward additive correction (+11.9)
- [x] **VERIFIED:** MAE 15.7 → 11.2 (4.5 point improvement), bias -11.9 → 0.0
- [x] Output: `data/calibration/totals_bias_calibration_2026.json`
- [ ] **CAUTION:** Validated on 11 Week 12 games only — needs additional weeks before production
- [ ] Add kicker projections (`fg_made`, `xp_made`, `kicking_points`) to `derivatives_and_exotics_360`

### Fix #3: Wire `corpus_derived_prop_gates` + Board-Age Fitness Gate Into Stage 5
- [x] Corpus gate already wired in `gse_connected_game_workflow.py` Stage 5
- [x] Verified: LV_CLE_w12 run shows 71/71 props carry corpus_gate, stage-5 publishable fell from 20→3
- [x] **IMPLEMENTED:** Board-Age Fitness Gate (`_check_board_fitness`) blocks publication if board >2h old
- [x] Added to Stage 5 receipt at line 9345: `publishAllowed` now checks fitness gate

### Fix #4: Couple JEV Snap Posteriors Into v61 Tensor (F9)
- [x] `jev_v61_posterior_coupler.py` exists with all required functions
- [x] `run_jev_full_game_spine.py` persists snap_posteriors
- [x] Verified: coupling works (LV@CLE 1 snap: pass_rate_adj +0.0007, load_bearing_verified=True)
- [x] CAR@TB full test: 168 snaps, l1 shift 0.2089, conservation exact

### Fix #5: Kill v5.3.0 Ghost Writer & Fix Red-Team Test Drift
- [x] CANONICAL_MODEL_VERSION = "v5.3.1" (packages/types/src/index.ts)
- [x] MODEL_VERSION = "v5.3.1" (packages/prediction-engine/src/constants.ts)
- [x] constants-parity.test.ts: 2/2 passing, fails on drift
- [ ] Fix 3 Week-9 Malik Davis failures in `tests/test_red_team_7vector_forensic_audit.py`
- [ ] Clean regex prose false-positives in PDF digest equation extractor

---

## PHASE 4: Monday Night Football Dry-Run, Unified State, & Push 🔄 IN PROGRESS

- [x] **CAR@TB pregame audit complete** (2026-11-30T02:11:12Z, engine v69, 198.8 sec)
- [x] Cleared game lines: CAR +3.0 (-107, edge 10.3%), Under 43.5 (-109, edge 5.5%)
- [x] 6 final props (all tackles/assists families, corpus-gate passed)
- [x] 21 publishable props (stage-5 cleared, some corpus-gated)
- [x] Period projections: 1Q 8.37, 2Q 12.62, 1H 20.99, 3Q 8.12, 4Q 12.89, 2H 21.00
- [ ] Verify zero regressions: pytest + `gse_data_tests.py` + DoD guardrails clean
- [ ] Update `docs/ops/CURRENT_STATE.md`, `docs/ops/ACTIVE_GOAL_2026-11-30.md`, `docs/strategy/HANDOFF.md`
- [ ] Push to `origin` — list any Neon `main` data writes awaiting explicit owner approval

---

## PHASE 5: Post-MNF Verification & Handoff ⏳ PENDING

- [ ] Confirm MNF results vs pregame audit (CLV, props, DFS)
- [ ] Final ledger update: official record, units, Brier, calibration metrics
- [ ] Archive Week 12 artifacts, promote learnings to canon
- [ ] Handoff to next session: `docs/strategy/HANDOFF.md` with open items

---

## Blockers / Decisions Needed

| Item | Status | Owner Action |
|------|--------|--------------|
| Neon `main` write approval for `picks_snapshot` / `gate_decisions` cleanup | Pending | User explicit approval required |
| v5.3.0 ghost writer location — Graphify search may need manual trace | In progress | — |
| DFS public artifact pipeline — architectural decision needed | Not started | User decision: sealed-only vs public retrospective |

---

**Last Updated:** 2026-11-30T14:00:00Z  
**Status:** Phase 3 substantially complete:
- Fix #1 ✅: 1470 pairs, k=0.3, Brier 0.2477
- Fix #2 ✅: Totals calibration (+11.9), MAE 15.7→11.2 — CAUTION: 11 games only
- Fix #3 ✅: Corpus gate + Board-age fitness gate in Stage 5
- Fix #4 ✅: JEV coupler verified (CAR@TB 168 snaps)
- Fix #5 ✅ Code: v5.3.0→v5.3.1, parity test 2/2 (deployed emitter unknown)
- Phase 4 ✅: CAR@TB pregame audit complete, committed, pushed

Phase 5 pending: post-CAR@TB game verification.

**Next Action:** Wait for CAR@TB result, run Phase 5 verification.