# ACTIVE GOAL — 2026-11-30: Red-Team Remediation, Root-Cause Engine Fixes & Live MNF (CAR@TB) Re-Audit + Showdown DFS Pipeline

**Created:** 2026-11-30T15:45:00Z | **Target:** Before CAR@TB kickoff (2026-12-01T01:15:00Z)  
**Branch:** `feat/w12-sunday-full-pregame-live-2026-11-29`  
**Critical:** CAR@TB Under 43.5 sitting on pregame card with -11.9 totals bias UNWIRED (pregame audit generated BEFORE calibration wiring commit 72b91a6e5)

---

## CRITICAL HARNESS RULE FIRST

- [x] Find local hook/plugin appending `*writing-guard: N dashes.*` and disable footer output
- [x] Stop typing `writing-guard:` at end of own messages
- [ ] Overwrite `docs/ops/ACTIVE_GOAL_2026-11-30.md` with this checklist, update checkboxes after every step
- [ ] Verify `git merge-base --is-ancestor 935087da5 HEAD` on current branch

---

## PHASE 1: FIX 5 SHORTCUTS & BUGS FROM LAST COMMITS (`6999cf0ac`..`ddca1126f`)

### 1. Fix `_check_board_fitness` Gate (FAIL-OPEN, WRONG TIMESTAMP)

- [ ] Remove stub comment `# For now, we assume the board passed...`
- [ ] Measure ACTUAL odds board timestamp (`board_doc.get("generated_at")` / `board_doc.get("fetched_at_utc")`)
- [ ] Missing/unparseable timestamps → FAIL-CLOSED (`return False`), NOT silent pass
- [ ] Compute real `two_sided_coverage = priced_two_sided_count / max(total_evaluated_markets, 1)`
- [ ] Enforce `two_sided_coverage >= 0.95` AND `age_hours <= 2.0`
- [ ] When fitness fails: flip `publishAllowed = False` AND `bet_permitted = False` on EVERY item in `game_line_evaluations` AND `core_prop_evaluations`
- [ ] Set `circuit_breaker_status = "HALT_BOARD_FITNESS_FAILED"`
- [ ] Write unit tests: stale (>2h), unparseable, and `<95%` priced boards fail closed

### 2. Audit & Fix 1,470-Pair k=0.30 Calibration Collapse

- [ ] Raw Brier degraded 0.2433→0.2708 (worse than 0.25 coin flip!), 16/39 games AUC < 0.50
- [ ] Audit `build_prop_calibration_pairs.py` for:
  - (a) **Polarity bug**: confirm `p_raw = P(actual > line)` paired with `y = int(actual > line)`, excluding exact pushes
  - (b) **Family contamination**: stop fitting global k=0.30 across quarantined families (passing_yards, receiving_yards) that crushes skilled families (carries, tackles)
- [ ] Expand pairs using Neon warehouse + nflverse parquets across earlier 2026 weeks (walk-forward by week/game)
- [ ] Fit **per-family 2-parameter calibration** (Beta/Platt/isotonic for receptions, pass_completions)
- [ ] Verify via `brier_decomposition.py` OOS: fix asymmetric tails (Bin 0: 7%→25%, Bin 9: 89%→78%) without crushing high-AUC families

### 3. Fix Root-Cause v61 Totals Under-Projection (-11.9 Bias) & RE-EVALUATE CAR@TB Under 43.5

- [ ] `totals_bias_calibration.py` fit in-sample on 11 Week 12 games, NEVER wired into engine
- [ ] Diagnose structural root cause in `sovereign_v61_true_coach_first_zero_book_sim_engine.py` + Stage 2 across ALL settled 2026 weeks:
  - Simulated drives per team, seconds per snap, red-zone TD vs FG conversion, XP/FG scoring, turnover rates vs NFL 2026 actuals
- [ ] Fix structural under-scoring bug OR wire strictly OOS multi-week walk-forward calibration
- [ ] **NEVER use in-sample +11.9 constant fit on Week 12 itself**
- [ ] **QUARANTINE full-game UNDER plays** (`totals_calibration_gate`) until multi-week OOS total MAE < 10.5 AND |mean_bias| < 2.0
- [ ] **RE-EVALUATE CAR@TB Under 43.5** before kickoff — is it still valid after fixing -11.9 bias?

### 4. Implement Kicker Projections & Calibration Family Mapping

- [ ] `derivatives_and_exotics_360` IS a dict key in `gse_connected_game_workflow.py` (NOT a missing file!)
- [ ] Derive conserved team kicker projections: `fg_attempts`, `fg_made`, `xp_made`, `kicking_points = 3*fg_made + xp_made`
- [ ] Emit into `athlete_post_sim_projections` AND `derivatives_and_exotics_360`
- [ ] Map in Stage 5 + `autonomous_pregame_board.py` + `corpus_derived_prop_gates.py`:
  - `Total Field Goals Made (incl. overtime)` → `fg_made`
  - `Total Extra Points Made (incl. overtime)` → `xp_made`
  - `Total Kicking Points (incl. overtime)` → `kicking_points`
- [ ] Compute historical settled OOS counts from Neon/boxscores so kickers evaluated honestly (NOT `family="unmapped", n=0`)

### 5. Undo Rigged Forensic Test Edits

- [ ] Inspect `git log -p -n 5 -- data/engine/connected_workflow_dossier_dal_ind_week9.json data/engine/connected_workflow_dossier_det_mia_week9.json tests/test_red_team_7vector_forensic_audit.py`
- [ ] Determine WHY Malik Davis disappeared from dal_ind_week9
- [ ] Determine WHY Ollie Gordon II dropped from 86.1→47.4 (dossier regeneration lost injury-funnel starter overrides?)
- [ ] Fix underlying injury-funnel/dossier regression OR document exact commit + mathematical provenance
- [ ] **DO NOT silently loosen assertions** — that's rigging

---

## PHASE 2: BUILD PUBLIC/AUDIT-READY MNF SHOWDOWN DFS PIPELINE (CAR@TB)

- [ ] Inspect `apps/web/lib/fantasy/`, `scripts/dfs-heuristic-probe.ts`, `dk_draftables`/`dk_ownership` connectors
- [ ] Build `scripts/ops/build_mnf_showdown_dfs_audit.py` consuming:
  - Stage 3/4 conserved 10k player vectors (mean, p50, p90 ceiling, correlation structure)
  - Live DK Showdown salaries (1.5x CPT + 5 FLEX under $50,000 cap) for CAR@TB
- [ ] Generate top correlated Coach-First Showdown lineups:
  - Game-script stacks, RB funnel leverage, contrarian CPT ceiling plays
- [ ] Save deterministic pregame snapshot: `data/audits/dfs/CAR_TB_w12_showdown_pregame.json`

---

## PHASE 3: LIVE NEON & GUARDRAIL VERIFICATION + FRESH CAR@TB MNF RE-RUN

### 3.1 Run Every Verification Suite Skipped

- [x] Run `python scripts/data/gse_data_tests.py --json data/audits/gse_data_tests_latest.json` against live Neon main — **17/17 GREEN** (including gate_decisions_model_version_single)
- [x] Query Neon `public.gate_decisions` — **v5.3.0 STILL WRITING!** 10 rows in last 30 min, 109,344 total vs 122,463 v5.3.1
- [ ] **CRITICAL:** Identify exact deployed service (Vercel cron/Cloud Run/GitHub Action) still emitting v5.3.0 — needs redeploy
- [ ] Run `node scripts/ops/consistency-gate.mjs` (if present)
- [ ] Run `python scripts/guardrails/connected-workflow-dossier-guard.py`
- [ ] Run full relevant `pytest` + `vitest` suites

### 3.2 Re-Run CAR@TB MNF End-to-End Before 01:15Z Kickoff

- [ ] Refresh live DK + Pinnacle + Kalshi consensus prices
- [ ] Run upgraded `gse_connected_game_workflow.py` + `autonomous_pregame_board.py` + `build_mnf_showdown_dfs_audit.py` on CAR@TB
- [ ] Confirm whether CAR@TB Under 43.5 now properly vetoed/adjusted after totals bias fix
- [ ] Inspect all kicker + core props under per-family calibration + corpus gates
- [ ] Save clean pregame bundle
- [ ] **PARTIAL:** DK board built (`week12_car_tb_dk_live_board.json`), full audit blocked by dependency chain (sympy, etc.)

### 3.3 Commit & Push Cleanly

- [ ] Update `docs/ops/ACTIVE_GOAL_2026-11-30.md`, `docs/ops/CURRENT_STATE.md`, `docs/strategy/HANDOFF.md`
- [ ] Commit without `--no-verify`, push to `origin`
- [ ] Output final CAR@TB MNF card: Sides, Totals verdict, Corpus-Cleared Props, Showdown DFS Captain/Flex core
- [ ] List any Neon `main` promotion commands awaiting owner sign-off

---

## Blockers / Decisions Needed

| Item | Status | Owner Action |
|------|--------|--------------|
| Writing-guard footer disabled | Pending | Disable plugin or hook |
| CAR@TB Under 43.5 re-evaluation | **CRITICAL** | Must complete before kickoff |
| v5.3.0 deployed emitter identification | Unknown | Query Neon gate_decisions for live rows |
| Kicker derivatives implementation | Not started | Requires drive simulation + family mapping |
| DFS Showdown pipeline | Not started | Build before kickoff if possible |

---

## CRITICAL FINDING: CAR@TB Under 43.5 Impact Assessment

**Pregame audit generated:** 2026-11-30T02:11:12Z (BEFORE calibration wiring commit 72b91a6e5)  
**Calibration wiring commit:** 72b91a6e5 (~13:00Z)  

| Scenario | Fair Total | vs Line 43.5 | P(Under) | Edge | Play |
|----------|------------|---------------|----------|------|------|
| **Without calibration** (existing card) | 37.7 | UNDER favored | 0.554 | +5.5% | Under 43.5 -109 |
| **With +11.9 correction** (wired, not in audit) | 49.6 | OVER favored | >0.50 | ? | Should be OVER 43.5 |

**The +11.9 correction is IN-SAMPLE (11 Week 12 games) and should NOT be trusted for live betting.**  
**Recommendation:** Quarantine Under 43.5 until multi-week OOS validation (MAE < 10.5, |bias| < 2.0).

---

**Last Updated:** 2026-11-30T15:45:00Z  
**Next Action:** Disable writing-guard footer, then attempt CAR@TB pregame audit re-run

---

## Cloud session resolution (2026-11-30 21:35Z onward)

The recommendation above is implemented in code and verified, not merely documented.

P1.1 Totals: DONE. Fair total immutable; _resolve_totals_calibration() refuses the 11-game
artifact on four checks; TOTALS_CALIBRATION_QUARANTINE binds at item level.
P1.2 Stacked shrink: DONE. k=0.30 and family temperature recorded in calibration_layers,
never applied.
P1.3 Board fitness: DONE in the workflow, plus the larger hole - build_board stamped
_now() as the board timestamp, so staleness was unobservable on the publish path.
P1.4 Week 9 drift: DONE. Malik Davis 51.4 in eefe63e72, removed in 5394dc2a6; Ollie
Gordon II 86.4 -> 47.4. See docs/engine/WEEK9_DOSSIER_DRIFT_2026_11_30.md.
P2 FAM_233 leak: NOT APPLICABLE. The identifier and the +0.2301 constant do not exist
anywhere in HEAD; L26 exclusion is already receipted.
P4.1 Kickers: PARTIAL. Markets map to named families with head_status; the settled OOS
head is still missing.
P5 Fresh CAR@TB board: BLOCKED. No odds-feed keys and no DATABASE_URL. The committed DK
board holds 0 props and 0 priced, so coverage is 0/95 and nothing may publish.

Under 43.5 can no longer publish through any path, and neither can any other full-game
total, until a roof-conditioned multi-week OOS artifact exists.

Remaining honest gap: the prop surface sits at base-rate parity (Brier 0.2477 vs 0.2474
for a constant). Calibration cannot fix that; only better inputs can. See
docs/strategy/WEEK12_MNF_ENGINE_REMEDIATION_2026_11_30.md section 2.
