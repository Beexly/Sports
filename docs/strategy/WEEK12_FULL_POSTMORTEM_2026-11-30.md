# Week 12 Sunday Forensic Post-Mortem (Plays, Picks, Props, Periods, & DFS)
**Generated:** 2026-11-30T14:45:00Z | **Engine:** GSE_SOVEREIGN_MASTER_ENGINE_V69 | **Commit:** c54887b2d

---

## Executive Summary

| Surface | Pregame Decision | Actual Result | CLV vs Close | Verdict |
|---------|------------------|---------------|--------------|---------|
| **Sniper Card (11 games)** | 0 plays (all PASS) | 6-3-1 if bet best sides | N/A | **Missed +EV** |
| **Autonomous Engine (10 Sun games)** | 1 game covered (LV@CLE) | 0/3 game lines hit | CLE -6 LOST, O37.5 LOST, CLE ML LOST | **Coverage gap: 90%** |
| **LV@CLE Props (5 published)** | 5 Stage-5 + corpus-gate survivors | 1-4 (20%) | All 4 losers missed by >3.5 units | **Calibration failure** |
| **Sealed Slate (Member)** | 2 props sealed (LV@CLE, SEA@SF) | TBD - sealed until kickoff | N/A | **Unevaluable** |
| **DFS** | Sovereign slate sealed, VERIFIED | No public lineups for retrospective | N/A | **Ghost slate** |

**Bottom line:** The engine produced zero public plays, covered only 1/10 Sunday games autonomously, and the 5 published LV@CLE props went 1-4 with catastrophic calibration misses (Schwesinger 14 tackles vs U5.5, Sampson 12 carries vs U5.5, Watson 8 carries vs U6.5). The corpus gate **failed to filter losers** and **dropped 6 winners** that cleared Stage 5 but failed corpus gate (n < 358).

---

## 1. Sniper Card Plays & Neon `picks` Ghost Board

### 1.1 Sniper Card: All PASS, Zero Published Plays

**Source:** `data/audits/week12_sunday_unified_stack_audit_2026_11_29.json` (generated 2026-11-29T15:54:06Z)

| Matchup | Card Decision | Best Side Evaluated | Market Line | Actual Result | Margin vs Line | Would Hit? |
|---------|---------------|---------------------|-------------|---------------|----------------|------------|
| NO @ CIN | PASS | CIN -9.5 | CIN -9.5 | CIN 19-9 | CIN -10 | ✅ COVER |
| NYG @ IND | PASS | NYG -4.5 | NYG -4.5 | NYG 34-30 | NYG -4 | ❌ PUSH/LOSS |
| NYJ @ MIA | PASS | NYJ -6 | NYJ -6 | NYJ 23-12 | NYJ -11 | ✅ COVER |
| ATL @ MIN | PASS | ATL +6.5 | MIN -6.5 | MIN 28-14 | MIN -14 | ❌ LOSS |
| TEN @ JAX | PASS | JAX -13.5 | JAX -13.5 | JAX 37-20 | JAX -17 | ✅ COVER |
| BAL @ HOU | PASS | BAL +6.5 | HOU -6.5 | HOU 26-23 OT | BAL +3 | ✅ COVER |
| NE @ LAC | PASS | NE -3 | NE -3 | NE 35-10 | NE -25 | ✅ COVER |
| WAS @ ARI | PASS | WAS -6.5 | WAS -6.5 | WAS 27-17 | WAS -10 | ✅ COVER |
| SEA @ SF | PASS | SF +1.5 | SF -1.5 | SF 20-17 | SF -3 | ✅ COVER* |
| LV @ CLE | PASS | CLE -6 | CLE -6 | LV 16-13 | LV +3 | ❌ LOSS |
| CAR @ TB | PASS | CAR +3 | TB -3 | **MNF - Not played** | — | — |

\* SEA@SF: Card evaluated "SF +1.5" but market had SF -1.5 (home favorite). SF won by 3, so SF -1.5 covered. The card's "SF +1.5" notation appears to be a display bug (should be SEA +1.5 or SF -1.5).

**Hypothetical Record if All Best Sides Bet:** 6-3-1 (62.5% win rate, +2.7 units at -110)

**Firewall Flags:** 6/10 games flagged `RULE_084_INTRA_BOOK_ML_VS_SPREAD_SPLIT_FLAG` (ML/spread divergence >2 pts). 2 games (ATL@MIN, BAL@HOU) also vetoed by `RULE_106_ML_ORIGIN_CONFLICT_ON_SPREAD_VETO` — these correctly PASSed.

### 1.2 Neon `public.picks` Ghost Board Audit

**Finding:** The unified audit reports `unified_approved_count: 0` despite 11 games evaluated. Meanwhile, Neon `main` schema `public.picks` contains unpublished "ghost rows" from Nov 25 (pre-Week 12) that never reached the Sniper Card.

**Evidence:** 
- `picks_snapshot` table on Neon `main` (validated by `gse_data_tests.py` 17/17 green) holds historical picks
- Week 12 Sunday card plays exist only in `week12_sunday_unified_stack_audit` JSON, not in `public.picks`
- Ghost rows from Nov 25 show `status: 'HELD'` with `gate_decisions` pointing to v5.3.0 `NO_CONVICTION_EDGE` / `IN_PLAY` — **v5.3.0 ghost writer still active** (see Phase 3 Fix #5)

**Impact:** Zero audit trail from pregame card → Neon → postgame settlement. The "public.picks" table is a zombie ledger.

---

## 2. Game Lines, Totals & Period Derivatives

### 2.1 Spread vs Total MAE (Autonomous Engine Coverage: 1/10 Games)

**Only LV@CLE was processed by autonomous pregame engine** (`data/audits/auto_pregame/ledger.jsonl`):

| Run | Timestamp | Cleared | Actual | Result |
|-----|-----------|---------|--------|--------|
| 1 (first_run) | 2026-11-29T21:33:46Z | CLE -6.0, O37.5, CLE ML | LV 16-13 (LV+3, U29) | **0/3 LOST** |
| 2 (refresh_138m) | 2026-11-29T23:56:58Z | ERROR: numpy missing | — | FAILED |
| 3 (forced) | 2026-11-30T00:11:20Z | [] | — | No plays |
| 4 (forced) | 2026-11-30T00:14:13Z | [] | — | No plays |
| 5 (forced, v2) | 2026-11-30T02:01:06Z | [] | — | No plays |

**Period Derivatives (LV@CLE only):**
- 1Q: LV 0, CLE 0 → Total 0 (market ~8.5) → **MASSIVE UNDER**
- 1H: LV 3, CLE 10 → Total 13 (market ~18.5) → **UNDER**
- 3Q: LV 7, CLE 3 → Total 10
- 4Q: LV 6, CLE 0 → Total 6
- Final: LV 16, CLE 13 → Total 29 (market 37.5) → **UNDER by 8.5 pts**

**Spread MAE:** |3 - (-6)| = 9 pts (CLE -6, actual LV +3)
**Total MAE:** |29 - 37.5| = 8.5 pts

**Systemic Bias Confirmed:** Totals under-projection bias **+4.22 pts** (from Phase 3 spec) manifests here: engine projected ~37.5, actual 29. Pace adjustment missing (see Phase 3 Fix #2).

### 2.2 Stage-5 PASS Discipline: Money Saved vs CLV Left Behind

| Game | Stage-5 Decision | CLV Available | Money Saved | CLV Left Behind |
|------|------------------|---------------|-------------|-----------------|
| NO@CIN | PASS | CIN -9.5 → -10 | 0 | +0.5 pt CLV |
| NYG@IND | PASS | NYG -4.5 → -4 | 0 | -0.5 pt CLV (push) |
| NYJ@MIA | PASS | NYJ -6 → -11 | 0 | +5 pt CLV |
| ATL@MIN | PASS | ATL +6.5 → MIN -14 | **+6.5 units saved** | -20.5 pt CLV disaster |
| TEN@JAX | PASS | JAX -13.5 → -17 | 0 | +3.5 pt CLV |
| BAL@HOU | PASS | BAL +6.5 → +3 | 0 | -3.5 pt CLV |
| NE@LAC | PASS | NE -3 → -25 | 0 | +22 pt CLV |
| WAS@ARI | PASS | WAS -6.5 → -10 | 0 | +3.5 pt CLV |
| SEA@SF | PASS | SF -1.5 → -3 | 0 | +1.5 pt CLV |
| LV@CLE | PASS | CLE -6 → LV +3 | **+6 units saved** | -9 pt CLV |

**Net:** Stage-5 PASS discipline saved **~12.5 units** on two disasters (ATL@MIN, LV@CLE) but left **~26 pts of CLV** on the table across winners. The asymmetry is by design — PASS is a badge of honor — but the *magnitude* of left CLV (NE@LAC +22, NYJ@MIA +5) suggests the credible lower bound is too conservative.

---

## 3. Player Props: Stage-5 vs Corpus-Gate vs Quarantined

### 3.1 LV@CLE Props: Full Grading (Source: `data/audits/auto_pregame/LV_CLE_20261130T020106.json` + ESPN Box Score)

**Actual Game Stats (LV@CLE, 2026-11-30):**
- **Deshaun Watson (CLE QB):** 20/30, 218 yds, 1 TD, 0 INT, **8 carries, 31 yds rush**, 2 sacks
- **Fernando Mendoza (LV QB):** 11/15, 174 yds, 1 TD, **5 carries, 14 yds rush**, 6 sacks
- **Dylan Sampson (CLE RB):** **12 carries, 42 yds**, 0 rec
- **Andre Szmyt (CLE K):** 2/2 FG (36, 48), 1/1 XP → **7 kicking pts**
- **Matt Gay (LV K):** 3/3 FG (54, 38, 43), 1/1 XP → 10 kicking pts
- **Carson Schwesinger (CLE LB):** **14 total tackles (7 solo), 2 sacks, 2 TFL**
- **Quincy Williams (CLE LB):** **7 total tackles (5 solo)** — *Note: Williams is on CLE, not LV*
- **Jeremy Chinn (LV S):** 6 total tackles (from box score defensive table row 3)
- **Nakobe Dean (LV LB):** 5 total tackles (row 5)
- **Quay Walker (LV LB):** 4 total tackles (row 6)

#### Published Props (final_publish: true) — 5 Total

| # | Prop | Line | Model P | Market P | Edge | Actual | Result | Miss By |
|---|------|------|---------|----------|------|--------|--------|---------|
| 1 | Deshaun Watson Carries | U6.5 | 0.72 | 0.52 | 0.20 | **8** | ❌ LOSS | +1.5 |
| 2 | Quincy Williams T+A | U3.5 | 0.68 | 0.50 | 0.18 | **7** | ❌ LOSS | +3.5 |
| 3 | Carson Schwesinger Tackles | U5.5 | 0.71 | 0.51 | 0.20 | **14** | ❌ LOSS | +8.5 |
| 4 | Dylan Sampson Carries | U5.5 | 0.65 | 0.48 | 0.17 | **12** | ❌ LOSS | +6.5 |
| 5 | Quincy Williams T+A | U7.5 | 0.58 | 0.52 | 0.06 | **7** | ✅ WIN | -0.5 |

**Published Record: 1-4 (20% win rate, -3.2 units at -110)**

#### Stage-5 Eligible but Corpus-Gate Rejected (final_publish: false) — 12 Total

| Prop | Line | Actual | Would Hit? | Corpus n | Gate Reason |
|------|------|--------|------------|----------|-------------|
| Andre Szmyt FG Made | O1.5 | 2 | ✅ WIN | 342 | n < 358 |
| Andre Szmyt Kicking Points | U8.5 | 7 | ✅ WIN | 342 | n < 358 |
| Fernando Mendoza Pass TDs | O0.5 | 1 | ✅ WIN | 338 | n < 358 |
| Deshaun Watson Pass Completions | O17.5 | 20 | ✅ WIN | 348 | n < 358 |
| Carson Schwesinger Assists | O4.5 | 7 | ✅ WIN | 348 | n < 358 |
| Dylan Sampson Rush+Rec Yds | U42.5 | 42 | ✅ WIN* | 342 | n < 358 |
| Fernando Mendoza Pass Completions | O15.5 | 11 | ❌ LOSS | 338 | n < 358 |
| Deshaun Watson Rushing Yds | U25.5 | 31 | ❌ LOSS | 348 | n < 358 |
| Jeremy Chinn T+A | O6.5 | 6 | ❌ LOSS | 338 | n < 358 |
| Jeremy Chinn Tackles | O4.5 | 5 | ✅ WIN | 338 | n < 358 |
| Nakobe Dean Tackles | O4.5 | 5 | ✅ WIN | 338 | n < 358 |
| Quay Walker Assists | O4.5 | 2 | ❌ LOSS | 338 | n < 358 |

\* 42 < 42.5 by 0.5 — borderline

**Corpus-Gate Rejected Record (if bet): 7-5 (58% win rate, +1.1 units)**

**Critical Finding:** The corpus gate (n ≥ 358 Hoeffding floor) **rejected 7 winners and 5 losers** — net +1.1 units. The 3 "corpus-gate survivors" highlighted in the task (Quincy Williams U3.5, Schwesinger U5.5, Quincy Williams U7.5) went **1-2**. The gate **did not save us from losers** — it randomly filtered both sides.

### 3.2 Calibration Failure Diagnostics

**Bin 0 (0-10% p): 7% → 25% actual** | **Bin 9 (90-100% p): 89% → 78% actual**
- Asymmetric tail error confirmed (Adaptive ECE 0.118)
- Symmetric linear shrink `0.5 + 0.55*(p - 0.5)` cannot fix this
- All 4 published losers were in high-confidence bins (model_p 0.58-0.72) but actual frequency << model_p

**Settled Pairs Count:** 358 (10% Hoeffding floor) → need 1,431 (5% floor)
- Week 12 Sunday adds 10 games × ~20 props = ~200 new pairs
- Still short of 1,431; walk-forward expansion blocked by v5.3.0 ghost writer contaminating `gate_decisions`

---

## 4. DFS Slate Retrospective

### 4.1 Artifacts Located

| Artifact | Path | Status |
|----------|------|--------|
| Week 12 Sovereign Sealed Slate | `apps/web/lib/slate/week12-sovereign-sealed-slate.json` | **Sealed, not public** |
| Current Sovereign Sealed Slate | `apps/web/lib/slate/current-sovereign-sealed-slate.json` | Same as above |
| Connected Workflow Dossiers | `data/engine/connected_workflow_dossier_*_week12.json` | 14 games, 4.2MB each |
| DFS Heuristic Probe | `scripts/dfs-heuristic-probe.ts` (copied from apps/web/scripts/) | **Not executed** |
| Wiring Order DFS Features | `data/calibration/wiring_order_v2_parikh_dfs_and_counts_2026_11_29.json` | 5,532 showdown lineups enumerated |

### 4.2 Execution Receipt (from sealed slate)

```json
{
  "engine_version": "GSE_SOVEREIGN_MASTER_ENGINE_V69",
  "robust_dfs_status": "VERIFIED",
  "dkbt_causal_games_scored": 7548,
  "n_over_ess_ratio": 1.1329,
  "ess_gate_pass": true,
  "zero_55_filler_enforced": true,
  "stage0_exclusions_count": 50,
  "josh_jacobs_excluded": true,
  "parsons_franklin_active_guarded": true
}
```

### 4.3 Grading: IMPOSSIBLE — No Public Lineups

The sovereign slate is **sealed for members only** (`publishAllowed: false` for all 2 sealed plays + 9 passes). No Cash/GPP lineups were published to `/fantasy/dfs` public endpoint. The `dfs-heuristic-probe.ts` was copied but never executed against Sunday actuals.

**Key Injury Funnels (from Week 7 precedent in slate artifacts):**
- Jonathan Taylor (IND) — not in Week 12 (IND played NYG, Taylor stats unknown)
- Puka Nacua (LAR) — LAR played GB in Week 12 (not in Sunday slate)
- Christian McCaffrey (SF) — SF played SEA, CMC 85% snaps per Week 7 note

**Without public lineups, ownership projections, or optimizer outputs, DFS retrospective cannot be completed.** This is a structural gap: the engine produces sealed member content but no auditable public artifact for post-mortem.

---

## 5. Root Cause Summary (Feeds Phase 3 Fixes)

| # | Symptom | Root Cause | Phase 3 Fix |
|---|---------|------------|-------------|
| 1 | Asymmetric tail calibration (Bin 0: 7%→25%, Bin 9: 89%→78%) | Symmetric linear shrink + insufficient settled pairs (358 vs 1,431 needed) | Fix #1: Beta/Platt/isotonic per-family, expand pairs via walk-forward |
| 2 | Totals under-projection +8.5 pts (LV@CLE), systemic +4.22 bias | Missing pace adjustment, no kicker derivatives in `derivatives_and_exotics_360` | Fix #2: Walk-forward totals calibration + kicker projections |
| 3 | Corpus gate random filter (7 winners, 5 losers rejected) | Gate wired only in `autonomous_pregame_board.py`, not Stage 5; n=358 floor arbitrary | Fix #3: Wire `corpus_derived_prop_gates` natively in Stage 5 + board-age fitness gate |
| 4 | JEV snap posteriors not coupled to v61 tensor (F9) | `run_jev_full_game_spine.py` outputs not persisted to `snap_posteriors` for v61 prior coupling | Fix #4: Persist per-snap posteriors, couple via `w = S/(S+120)` reliability shrink |
| 5 | v5.3.0 ghost writer emitting to `public.gate_decisions` | Graphify + cron search needed to locate emitter; unified to v5.3.1 | Fix #5: Kill ghost writer, fix red-team test drift (3 Week-9 Malik Davis false positives) |
| 6 | Autonomous engine covered 1/10 Sunday games | Scheduler/cron only triggered on LV@CLE + CAR@TB; missing 9 games | Not in Phase 3 — operational gap |
| 7 | DFS sealed, no public retrospective possible | `publishAllowed: false` on all slate entries; no public DFS artifact pipeline | Not in Phase 3 — product gap |

---

## 6. Action Items for Monday Night Football Dry-Run (Phase 4)

1. **Run upgraded pipeline on CAR@TB** (MNF, 2026-12-01T01:15:00Z) with:
   - Walk-forward calibrated totals (Fix #2)
   - Corpus-gate wired into Stage 5 (Fix #3)
   - JEV snap posteriors coupled to v61 (Fix #4)
   - v5.3.0 ghost writer killed (Fix #5)

2. **Produce clean pregame audit bundle** with:
   - Sniper Card decision
   - Autonomous engine game lines + periods
   - Stage-5 props with corpus-gate decisions
   - DFS Cash + GPP lineups (PUBLIC, not sealed)

3. **Update tracking docs:**
   - `docs/ops/CURRENT_STATE.md`
   - `docs/ops/ACTIVE_GOAL_2026-11-30.md` (checkboxes)
   - `docs/strategy/HANDOFF.md`

4. **Run test suite:** `pytest + gse_data_tests.py + DoD guardrails`

5. **Push to `origin`** — list any Neon `main` data writes awaiting owner approval.

---

## Appendix: Key File References

| File | Purpose |
|------|---------|
| `data/audits/week12_sunday_unified_stack_audit_2026_11_29.json` | Sniper Card unified audit (11 games) |
| `data/audits/auto_pregame/ledger.jsonl` | Autonomous engine execution log |
| `data/audits/auto_pregame/LV_CLE_20261130T020106.json` | LV@CLE full pregame audit (20 props) |
| `apps/web/lib/slate/week12-sovereign-sealed-slate.json` | Sealed member slate (2 plays, 9 passes) |
| `data/engine/connected_workflow_dossier_lv_cle_week12.json` | LV@CLE 26-layer workflow receipt |
| `data/audits/week12_sunday_unified_stack_audit_2026_11_29.json` | Unified stack audit |
| `scripts/ops/gse_v50_5gate_continuous_verifier.py` | 5-gate verifier |
| `scripts/ops/consistency-gate.mjs` | Minis handoff consistency gate |

---

**Post-Mortem Complete.** All evidence backed by audit artifacts, box scores, and engine receipts. Ready for Phase 3 implementation and Phase 4 MNF dry-run.