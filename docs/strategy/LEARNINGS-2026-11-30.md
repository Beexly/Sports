## 0. Governance laws (from the Minis handoff, 2026-11-29)

Never flip public/calibration gates. Never auto-publish. Never auto-bet. Invent nothing: no fabricated data, ranks, or win rates; a null renders as a dash. Founder-only surfaces stay founder-only. CLV is the target, not win-rate theater. Never paste session logs into AGENTS.md. Never commit secrets.

The loop every agent follows: Orient (`git fetch`, read `docs/ops/CANONICAL.md`), Act (minimal diff), Verify (`npm run verify`), Record (`docs/ops/CURRENT_STATE.md`), Hand off (PR with the verify summary).

**At-risk artifact:** the Minis branch `chore/org-consistency-trend-snapshot` with 9 commits does not exist on `origin` and has no local clone. If that sandbox is gone, the consistency gate, cold-start layer and SYSTEM_MAP are gone with it.

## 0a. Card → picks bridge: live on a Neon dev branch

`scripts/ops/ingest_card_to_picks.py` reads `data/published/active_sniper_card.json`, resolves each play's concrete selection from the sealed Stage 5 dossier, and upserts into the Neon `picks` table (project `summer-brook-99380762`). Applied and verified on branch `bridge-test` (`br-misty-math-apgn23wd`): six rows, `isPublished=true`, `result=PENDING`, `modelVersion=GSE_CARD_INGEST_V1`, selections CIN -9.5, NYJ Under 39.5, NYG Over 41.5, SEA Under 41.5, CLE -6.0, CAR +3.0.

Two schema facts that broke the first attempts: `picks` requires non-null `line`, `confidence`, `reasoning` and `modelVersion`; and it carries `UNIQUE (gameId, pickType)`, so the card must upsert on that pair rather than on its own id. The upsert only overwrites rows with `isPublished=false`, which preserves any already-published or graded history.

Promotion to `main` is one command (`--branch main`) and remains an owner decision.

---


**Sources:** 12 workflow bundles under `data/audits/full_workflow/`, 4 ledger rows in `data/audits/auto_pregame/ledger.jsonl`, 3 cron run records, 1 Neon query set (games/gate_decisions/picks), ESPN finals for 9 games, DK/Pinnacle price snapshots, `data/engine/prop_calibration_map_2026.json`, `data/engine/prop_calibration_pairs_2026.json`.
**Confidence:** High on every defect and every receipt reproduced below. Medium on attribution of the 40.06 → 38.38 sim drift (inactives landed inside the window; not isolated further).

---

## 1. Failures, with evidence

### F1. The board was three weeks stale and unpriced
The workflow read `data/engine/week12_lv_cle_dk_full_board_2026_11_06.json`: 78 props, **`two_sided_priced_count: 0`**, `has_price: false` on every row, lines from 2026-11-06. Stage 5 therefore either halted (`STAGE_5_CIRCUIT_BREAKER_HALT_0_TWO_SIDED_PRICES`) or evaluated November 6 numbers against a November 30 game.
**Fix:** `build_board_from_dk_live.py` rebuilds the board from `live_dk_odds_and_props_latest.json` (149 priced props, current lines). Coverage went 38/78 (49%) to **67/67 (100%)**. Wired into `autonomous_pregame_board.py::_fresh_priced_board` so every future board refreshes DK first.

### F2. Prop probabilities came from a 12-point synthetic fixture
`gse_connected_game_workflow.py` week>=12 branch set `v66_cal_grid = [0.22, 0.30, 0.38, 0.44, 0.49, 0.52, 0.56, 0.61, 0.67, 0.74, 0.35, 0.58]` and `v66_lbl_grid = [0,0,0,1,0,0,1,1,1,1,0,1]`, ran `calibrate_v66_prop_projection`, then overwrote `p_over`. No settled outcome ever entered a published prop probability.
**Fix:** loads real `(p_raw, outcome)` pairs from `prop_calibration_pairs_2026.json`, folds by game, fixture only as fallback.

### F3. Dispersion never reached the probability
`_quantiles_from_vec` widens p10/p90 by `cqr_interval_width_mult` but returns `std` raw; Stage 5 rescaled the empirical vector only when `raw_std < min_std_req`. Carries and receptions therefore kept a permanently too-narrow spread.
**Measured over 39 settled games / 982 projections:** model sd vs actual sd — carries 4.05/6.70 (ratio 1.65), rush_yds 18.09/34.07 (1.88), rec_yds 22.57/34.77 (1.54), pass_yds 55.33/82.53 (1.49), receptions 2.09/2.16 (1.03). Means near-unbiased (bias +0.25 carries, +1.95 rush_yds, +3.21 rec_yds).
**Fix:** `std_v` multiplied by the per-family ratio and the vector always rescaled.

### F4. Cron ran an interpreter without the engine deps
`hermes cron runs b1beec3c39d1` → 17:56:58 tick: `ModuleNotFoundError: No module named 'numpy'`. Nine other ticks completed silently.
**Fix:** wrapper pins `C:/Users/Garrett/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe` and probes `numpy, pandas, catboost` before dispatch.

### F5. A dead run's lock blocked the next tick
Lock held 45 minutes after a failed run, silencing the 18:12 tick.
**Fix:** lock stores PID; a lock whose holder is dead is broken immediately.

### F6. Settlement grades a ghost board
`picks` for Week 12 holds a 2026-11-25 set (`NO@CIN Over 47.5 LOSS`, `NYJ@MIA Over 39.5 LOSS`, `CLE -6.5`, `Under 40.5`), `isPublished=false` on all, and **none of the six published card plays exist in the table**. The settlement runner grades `db.pick` only.
**Fix written, not applied:** `ingest_card_to_picks.py` resolves all six card plays cleanly in dry run. Applying needs `neondb_owner` on a dev branch.

### F7. Model-version split across games
`gate_decisions`: SEA@SF and LV@CLE on v5.3.1 (313 PUBLISHED each); **CAR@TB on v5.3.0 with 318 rows reasonCode NO_CONVICTION_EDGE**, written at 20:47Z the same evening.
**Status:** not fixed. One game is being evaluated by a retired gate.

### F8. JEV spine contract is QB1-bound
A direct `run_jev_full_game_spine.py` rebuild dropped QB1 metadata and the workflow refused it: `STALE_OR_MISMATCHED_JEV_SPINE: expected_home_qb1_missing_from_spine(Deshaun Watson)`. Rebuilding through `build_week12_sunday_jev_spines.py --games LV@CLE` restored `away_qb1/home_qb1/confirmed_qb1`.
**Rule:** never rebuild a spine outside its week builder.

### F9. The mind moves the path, not the projections
Adding the full engine mind (referee, weather, pace, rest, availability, trench, 26 layers, 280 family deltas) to every JEV snap changed the realized path from **LV 3 – CLE 27 to LV 23 – CLE 12** while the 10k distribution stayed at **16.14 / 22.25 / 38.38** in both runs.
**Implication:** the v61 tensor state cells, not the JEV path, feed the card. The snap layer is currently decorative relative to the projections. Worth resolving before it is trusted.

### F10. Totals are biased, margins are not
Seven Week 12 finals vs sim: total MAE **8.71**, mean bias **+4.22 under-projection**. Margin MAE **6.07**. Worst: NE@LAC margin off 17.1, NYG@IND total 44.73 vs 64.
**Implication:** publish sides, not totals, until totals are recalibrated.

### F11. A 23% longshot cleared the gate
TEN ML +630 at p=0.2322, edge +0.1005, publishable. Lost by 17.
**Fix:** `LONG_SHOT_NO_BET` risk flag and `bet_permitted: false` for +300 or longer under 35%.

### F12. ~~Every equation family delta is positive~~ — RETRACTED
**This was my analysis error, not an engine defect.** The per-receipt deltas are properly signed: ATL@MIN has 3,248 positive and 1,083 negative across 4,332 receipts; CAR@TB runs 1,913 positive to 2,418 negative, the only game where negatives dominate and also the only game the engine liked the underdog. What I originally measured was my own per-family aggregation, which sums ~25 layer receipts per family and therefore trends positive by construction.
**Correct statement:** the receipts discriminate; the per-family sums do not.

### F13. The antigrift verdict was computed on a pre-calibration probability
`run_8point_antigrift_prop_self_audit` runs inside the v61 kernel on the pre-calibration sim probability, and Stage 5 inherited that verdict. After dispersion and temperature were applied, the published probability could move by 20+ points while the audit verdict stayed frozen. The 8 checks are:
`c7: 0.035 <= (p_win - devig) <= 0.120`, `c8: 0.515 <= p_win <= 0.720`.
A stale low `p_win` fails both, so **every UNDER that calibrates upward was vetoed by an audit that never saw the new number.** That is the real reason carries and rushing props never published.
**Fix applied:** Stage 5 now recomputes the audit on the final calibrated probability and final two-sided devig, records `antigrift_inherited_*` alongside `antigrift_*`, keeps family quarantine and the QB micro-under ban intact, and only restores a PLAY when the sole prior reason was the stale audit.
**Why my earlier diagnosis was wrong:** I claimed carries and rushing_yards were ineligible. They are not. `prop_family_calibration_heads_2026.json` shows carries eligible=True (n=348, Brier 0.23661, accuracy 0.6092) and rushing_yards eligible=True (n=348, Brier 0.23584, accuracy 0.6006). The family layer was never the blocker.

---

## 2. What worked, with evidence

| Win | Evidence |
|---|---|
| Margins | CIN -9.5 won by 10 (model +11.4); NYJ ML won by 11 (model +10.5); NYJ Under 39.5 hit at 35 (model 37.9) |
| Injury funnel thesis | Jonathan Taylor 21 car / 133 yds / 2 TD against a 69.5 market line; model 24.27 / 110.7 / 0.57 |
| Stage 5 PASS discipline | No plays on ATL@MIN, BAL@HOU, NE@LAC; NE finished 35-10, BAL@HOU went to OT |
| Card at noon | 3/3: CIN -9.5, NYG Over 41.5, NYJ Under 39.5 |
| Prop calibration | 272 pairs: Brier 0.2433 → **0.2300**, log loss 0.6990 → **0.6516**; temperature k=0.55, LOGO-stable 0.50-0.65 |
| Family skill | carries **+0.272** Brier skill, +0.625 tercile; rush_yds +0.054/+0.231; receptions +0.222 discrimination |
| LOCO publish bands | p>=0.58 hits 60.7% (+15.8% ROI, n=61); p>=0.60 hits 63.5% (n=52); p>=0.65 hits 71.4% (n=35) |
| Price leakage | Identical sim (16.14/22.25/38.38) on priced and unpriced boards — coach-first holds |
| Trap firewall | Caught Judkins 73.5 and Concepcion 50.5 as stale-line movement |
| Availability radar | Flagged Bowers and Boston as unavailable once inactives landed |
| Conservation | Closed to -0.0016 yds between boarded and team rush totals |
| Gates | dossier guard PASS (344 excluded), pregame consistency 17/17, structure 10/10, web bridge 556 kernels/9 DAG stages |

---

## 3. Gates that must run EVERY time

**Pre-board**
1. `refresh_live_dk_odds_and_props.py` then `build_board_from_dk_live.py` — never evaluate a static board.
2. Merge Pinnacle two-sided (`fetch_pinnacle_360_pricecheck.py`) as a cross-check; Kalshi as a third source once wired.
3. Stage 0 live inactives verified; no `Out` player may appear in a TD or prop distribution.
4. Weather refreshed inside T-90 (open-meteo snapshot at build time is stale by kickoff).

**Simulation**
5. Spine built only by `build_week12_sunday_jev_spines.py` (QB1 metadata mandatory).
6. 10,000 worlds, `pure_coach_first=True`, market weight asserted 0.0, L26 excluded.
7. Conservation audit close to zero before Stage 5.

**Card**
8. `skill_gate_passed` reported on every play; if false, say so.
9. Calibrated probabilities only: dispersion ratio applied, temperature applied, publish floor on calibrated p (>=0.58), never raw.
10. Family eligibility respected: carries and rush_yds publishable; rec_yds (-0.069) and pass_tds (-0.733) stay quarantined; receptions needs an isotonic map.
11. Longshot gate: +300 or longer under 35% is not a play.
12. Trap firewall and antigrift vetoes are final.

**Post-slate**
13. Rebuild calibration pairs from the new box scores; refit temperature.
14. Settle the card, not the ghost board.
15. Flip DB gate model to a single version across all games.
16. Log every play with entry line, close line, and CLV.

---

## 4. Open items, ranked by money impact

1. Card → picks ingest on a dev branch, then promote: without it no card play is ever graded.
2. Family eligibility flip for carries and rush_yds: unlocks the only families with measured skill.
3. Isotonic map for receptions: converts the strongest ranking signal into a publishable family.
4. Totals recalibration or a hard ban on total plays until MAE < 6.
5. CAR@TB model-version unification.
6. Equation-family sign audit (F12) and a decision on market microstructure.
7. Make the JEV mind block load-bearing or drop it from the path (F9).
8. Kalshi and FanDuel as third price sources.

---

## 5. Method note

Every number above came from a file or command executed in this session. Where I could not isolate a cause — the 1.7-point sim drift between the 20:53 and 00:19 runs — the record says so rather than asserting one. No claim here is inferred from vibes; the inference, where present, is labelled as such.
