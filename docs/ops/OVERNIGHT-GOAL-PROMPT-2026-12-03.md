# Antigravity Overnight Goal Prompt (2026-12-03)

- **Author:** Antigravity (Windows GSE/GSI Lead)
- **Date:** 2026-12-03 (02:03 CT launch through dawn)
- **Authority:** Overnight Order -- FINAL v3 (Motif, on Garrett's word)
- **Repositories in Scope:** `Beexly/Sports`, `Beexly/gsi-research`, `Beexly/agent-bus`
- **Standing Laws:**
  1. Dual-Lens Rule: every equation, research paper, dataset, and tool receives BOTH a **GSE** verdict (`TEST` or `LEARN-ONLY` + layer) and a **GSI** verdict (`TEST` or `LEARN-ONLY` + module).
  2. Matchup First, Books Last: fixed weekly-cycle order `usage -> health -> matchups -> situations -> venues/weather/refs -> everything else -> books last, price-check only`.
  3. Zero human gates inside the engine; gates apply strictly to emission and promotion.
  4. Public copy teases only; zero picks, lines, or confidence numbers outside the member vault; receipts stay `HELD`; zero social posts from this session.
  5. CI Hard Rules: never weaken, skip, delete, or rename any guardrail, epistemic, or trust suite; never dismiss a check; never force-merge.
  6. Verified Roster Identities: `Geno Smith = NYJ QB`, `Mike Evans = SF WR`, `Davante Adams = LA WR`; Puka Nacua is CLOSED (on IR).
  7. Pure 7-bit ASCII, zero PII/secrets/API keys printed, zero StreamBridge mentions, zero AWS budget alert re-listing, every claim backed by an openable artifact (file, commit SHA, live URL, or number) or labeled `UNVERIFIED`.
  8. Hourly check-ins posted and pushed to `Beexly/agent-bus` (`outbox/from-antigravity/OVERNIGHT-CHECKIN-H0N-2026-12-03.md`).

---

## 1. Tonight's Objectives

1. **Unblock `Beexly/Sports` CI (`PR #1320`) and Clear the Merge Queue:** Rebase `PR #1320` onto updated `origin/main` (`c848e60e9`, which includes `#1321` and `#1318`), fix all root causes across `pytest (Root Spine & Intel-Plus)`, `Test, type-check, lint, Prisma`, and `epistemic-gate` without weakening any test or guardrail, file an evidence-backed proposal for genuinely host-bound or obsolete historical snapshot suites, and audit mergeability across `#1320`, `#1315`, `#1316`, `#1314`, `#1317`, `#1313`, and `#1319`.
2. **Prove the Week 13 Roster Gate Across All 14 Cards:** Audit every single one of the 14 Week 13 Option B-Pro v3 cards and PDFs against live `2026-12-03` ESPN rosters, depth charts, and injury summaries, confirming zero active cut/IR/off-roster players and enforcing all owner identity rulings (`Geno Smith = NYJ`, `Mike Evans = SF`, `Davante Adams = LA`).
3. **Execute Doctrine-Pure Thursday TNF (`KC @ LA`) Engine & Stage Member Vault Package:** Eliminate the Stage 2/3/5 shortcuts in `run_week13_tnf_kc_la_5stage_jev.py`, run the full sequential weekly cycle (`usage -> health -> matchups -> situations -> venues/weather/refs -> Stage 2 router/overlay -> full-game snap-by-snap JEV with noul + target_carrier -> 10,000-world Sinkhorn PBP simulation -> conformal calibration -> books-last 77-market two-sided de-vig sweep`), and stage the held Member Vault Package before kickoff.
4. **Push BDB 2027, DOE SBIR, and Mozilla Competition Readiness:** Run leak-free 3-fold GroupKFold CV on the Pass-Set Distance `(0.42/0.36/0.14/0.08)` weights against `314,197` NFL plays, decompose the `r = -0.0162` Combine asymmetry null across symmetric vs asymmetric drills and in-game directional tracking cuts (pulling `game_tracking_2023.csv` cleanly to scratch if needed), deliver a runnable `.ipynb` skeleton + Kaggle writeup outline, select and draft the complete DOE Fall 2026 SBIR Topic 16 ATI AMP Project Pitch within strict word limits while scrubbing `shadow4_logit_equal` out of `doe_sbir_dec16_appendix.tex`, and keep `mozilla_fellowship_track2_dec17_appendix.tex` clean-room verified.
5. **Mine Unused High-Value Equations (`940,102` + `102,082` + `60,051` + `271` AST Shapes):** Stream the full Drive `EQUATIONS-MASTER` (`940,102` rows via `rclone cat`, bypassing Windows `G:` FUSE truncation) and `SITUATIONAL-MASTER` (`102,082` rows) plus arXiv LaTeX (`60,051` rows) and the `271`-shape registry; walk-forward test `>= 15` unwired/underweighted candidates across all 6 signal families; wire verified OOS winners at their proper weekly-cycle layer and park non-promoters with Dual-Lens verdicts.
6. **Execute Dual-Lens Multi-Source Research Sweep, API Checks & Week 14 Single-Card Prototype:** Poll Semantic Scholar politely (complete Chrome form if 200, log all 429s), substitute Europe PMC + OpenAIRE for blocked CORE, check CFBD Gmail status without printing any key, produce `>= 18` Dual-Lens dossiers across all 13 research sources and 5 sports backbones, and build ONE isolated Week 14 dense metrics-panel prototype card without overwriting any Week 13 card.

---

## 2. Measurable Targets

| Target ID | Field | Concrete Numeric Target | Verification Metric |
|---|---|---|---|
| **T1** | Field 1 (CI & PR Queue) | `PR #1320` rebased onto `c848e60e9` (`MERGEABLE`); `pytest (Root Spine & Intel-Plus)` = `0` failures (`104/104`); `Test, type-check, lint, Prisma` = `0/42` vitest failures across all 20 failing files + `lint`/`typecheck` green; `epistemic-gate` fixes `>= 20` real code/env/tsx/splink/as_of failures + delivers complete file-by-file proposal for remaining local-data/obsolete snapshot suites; `7/7` PR mergeability table reported. | Local vitest/pytest/tsc exit `0` + GHA check run URLs & counts + `ls-remote == HEAD`. |
| **T2** | Field 2 (Roster Gate) | `14/14` Week 13 cards audited vs live `2026-12-03` ESPN rosters; `0` P0 active cut/IR/off-roster mismatches; `3/3` identity rulings (`Geno Smith=NYJ`, `Mike Evans=SF`, `Davante Adams=LA`) verified; 14-row audit table committed. | Script exit `0`, 14-row JSON/MD report, PDF cross-check. |
| **T3** | Field 3 (Equation Extraction) | Stream `940,102` `EQUATIONS-MASTER` + `102,082` `SITUATIONAL-MASTER` + `60,051` arXiv LaTeX + `271` canonical AST shapes; evaluate `>= 15` distinct candidates spanning all 6 signal families with strict temporal walk-forward OOS backtesting; wire `>= 3` verified OOS winners with unit tests; park remainder with exact OOS numbers + Dual-Lens verdicts (`0` killed). | Audit JSON + unit tests (`0` failures) + MD report + trainer JSONL feed. |
| **T4** | Field 4 (Research & APIs) | Semantic Scholar probed `<= 1x/hr` (`200` acted on or `429` timestamps logged); CORE documented `BLOCKED`, Europe PMC + OpenAIRE queried; CFBD Gmail checked cleanly (`0` secrets printed); `>= 18` verified Dual-Lens dossiers across all 13 sources + `5/5` sports backbone probes. | API probe log JSON + dossier MD + trainer JSONL feed. |
| **T5** | Field 5 (Competitions) | **BDB 2027:** 3-fold `GroupKFold` CV (`draft_year` + `nfl_id` folds) on `(0.42/0.36/0.14/0.08)` reporting baseline vs tuned OOF `r`/AUC/Brier; `r = -0.0162` asymmetry cut across symmetric vs asymmetric Combine drills AND in-game directional splits (`play_direction`, `LT/RT`, `LWR/RWR`); runnable `.ipynb` skeleton (`>= 8` cells) + writeup outline (`0` raw data in git). **DOE SBIR:** Topic 16 rubric + complete ATI AMP Pitch (`Summary <= 100w`, `Technical Promise <= 200w`, `Commercialization <= 200w`, `Team <= 200w`, `Feasibility <= 25w`) + scrub `shadow4_logit_equal` from `doe_sbir_dec16_appendix.tex` & compile PDF (`0` Tectonic errors, `<= 5 MB`). **Mozilla:** `0` contamination hits (`Omega`, `shadow4`, `gse-ml-service`, `tabiclv2`), `clean_room_guard.py = 0`. | Pytest pass, word-count validator pass, Tectonic exit `0`, PDF byte size. |
| **T6** | Field 6 (TNF Engine + W14 Card) | **TNF `KC @ LA`:** Fixed 4 shortcuts in `run_week13_tnf_kc_la_5stage_jev.py`; full Stage 2 overlay/router prior + sequential full-game JEV snaps (`~typesafe/jev-latest`, real `noul` + `target_carrier`) + `10,000`-world Sinkhorn PBP simulation via `simulate_matchup_pbp(return_vectors=True)` + all `77` DK market types two-sided de-vigged + Member Vault Package staged (`receipts_held: true`, zero leaks, zero `GRIND PACE`). **Week 14 Prototype:** `1/1` dense metrics card (`week14-density-prototype/`), `scrollH == 1056 == clientH`, visually inspected via PNG; `0` Week 13 cards modified. | Guardrail PASS + pytest + PNG visual inspection + TNF JSON/MD receipts. |

---

## 3. Work Queue Ordered by Expected Value

1. **EV Rank 1 -- Field 1 (`PR #1320` CI Root Cause & PR Queue):** Rebase `#1320` on `origin/main` (`c848e60e9`) in clean non-sparse worktree, fix Root Spine + 20 `apps/web` test files + genuine `epistemic-gate` code/env bugs, push to kick off remote GHA runners, and prepare the obsolete/host-bound proposal.
2. **EV Rank 2 -- Field 2 (Week 13 Slate Roster Gate Audit) & Field 6A (TNF `KC @ LA` Doctrine-Pure Run & Member Vault):** Audit all 14 Week 13 cards first, then upgrade and execute the full TNF `KC @ LA` 5-stage JEV + 10k Sinkhorn + 360-market sweep while GHA runs `#1320`.
3. **EV Rank 3 -- Field 5 (BDB 2027, DOE SBIR Topic 16 Pitch, Mozilla Guard):** Run 3-fold GroupKFold CV + asymmetry decomposition, generate notebook skeleton + writeup outline, write & verify DOE Topic 16 ATI AMP Pitch + clean-room PDF compile, verify Mozilla clean.
4. **EV Rank 4 -- Field 3 (Equation Value Extraction):** Stream `940,102` + `102,082` + `60,051` + `271` AST shapes, walk-forward validate `>= 15` candidates across all 6 families, wire `>= 3` proven winners with unit tests, park rest with Dual-Lens verdicts.
5. **EV Rank 5 -- Field 4 (Dual-Lens Research Sweep & API Actions):** Probe all 13 research APIs + 5 sports backbones, Semantic Scholar polite hourly check, Europe PMC/OpenAIRE replacement for CORE, CFBD Gmail status check, `>= 18` Dual-Lens dossiers + trainer feed.
6. **EV Rank 6 -- Field 6B (Week 14 Metrics-Panel Density Prototype):** Prototype tighter bottom-row metrics density on ONE card only under `reports/redline-briefings/week14-density-prototype/`.
7. **Continuous Operations:** Hourly bus check-ins (`H01..H0N`), PR `#1320` CI log re-checks & follow-up fixes if any sub-check fails remotely, final repo guardrails, pushes (`ls-remote == HEAD`), `SHARED_STATE.md` sync, and Dawn Report.

---

## 4. Stop / Continue Rules

- **CONTINUE ASYNCHRONOUSLY:** Never wait idly on remote GitHub Actions (25 min `epistemic-gate` / 20 min `ci.yml`). Immediately execute local Fields 2, 6A, 5, 3, 4, and 6B while GHA runs, polling check status between fields.
- **STOP & FIX P0 IMMEDIATELY:** If Field 2 detects any cut, IR, or off-roster player listed as active on any Week 13 card, halt downstream Week 13 work and rebuild/sync that card first (if on approved `KC @ LA`, stop and flag exact diff).
- **STOP & PROPOSE (NEVER WEAKEN TESTS):** Under CI Hard Rules, never skip, delete, rename, or weaken any guardrail, epistemic, paywall, copy-fence, or trust assertion. If an `epistemic-gate` test strictly asserts obsolete frozen Week 9-11 numbers or local-only parquets, leave the test intact and document it in `EPISTEMIC-GATE-OBSOLETE-AND-HOST-BOUND-PROPOSAL-2026-12-03.md`.
- **STOP ON API LIMITS / BLOCKS:** Cap Semantic Scholar unauthenticated probes at `<= 1` call per hour (`429` -> log timestamp and continue). Never touch CORE Personal profile. Never print API keys or tokens.
- **STOP AT 1 CARD FOR WEEK 14:** Build strictly ONE prototype card in `week14-density-prototype/`; do not overwrite approved Week 13 cards or post anything publicly.

---

## 5. What "Done" Looks Like at Dawn + Completion-Gap Audit Contract

At dawn (`~06:00-07:00 CT`), `done` means:
1. One comprehensive Dawn Report (`C:\Users\Garrett\agent-bus\outbox\from-antigravity\OVERNIGHT-DAWN-REPORT-2026-12-03.md` + workspace mirror) grading EVERY target `T1..T6` explicitly as `HIT`, `PARTIAL`, or `MISSED` against this Goal Prompt with exact counts, commit SHAs, file paths, and live URLs.
2. All local commits pushed to remote (`git ls-remote origin <branch> == HEAD`) across `Beexly/Sports`, `Beexly/gsi-research`, and `Beexly/agent-bus`, with zero unstaged secret/clean-room violations and `agent-bus` `fleet_consistency_doctor.py` + `pytest` passing cleanly.
3. `SHARED_STATE.md` updated and Studio `http://127.0.0.1:8787` serving `HTTP 200`.
4. **Mandatory Completion-Gap Audit Table** included in the Dawn Report detailing every single item from `T1..T6` (and Motif's Priority 1-4 downstream dependencies such as PR `#1319` merge -> live GA4/PostHog console numbers, `SAM.gov` UEI Dec 4-8, CFBD key retrieval, Semantic Scholar 429) that was NOT completed, with exact root cause / external gate and the single next unblocked action.
