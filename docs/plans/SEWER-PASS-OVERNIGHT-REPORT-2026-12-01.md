---
doc_role: report
owner: gse-platform
branch: feat/sewer-pass-2026-12-01
last_verified: 2026-12-01
---

# Sewer Pass Overnight Report - 2026-12-01 (rev 2, re-verified)

Rev 1 of this report contained errors, corrected here (also: HF asset dates/file counts and SkeleTrack v2 described as a stub): it said CodeQL was removed (it is live on `main`),
quoted benchmark numbers that did not match the artifact on disk (2,777 games / MAE 10.752 vs the real
2,761 / 10.746), and claimed a 44.8x ETL speedup (re-measured: 2.7x). Sections marked "first pass, not
re-verified" were not re-run in rev 2.

## 1. Commits, branches, PRs, tests

Branches pushed to origin (verified with `git ls-remote`):

| Branch | Head | What |
|---|---|---|
| `feat/sewer-pass-2026-12-01` | `41a6da39e` + rev-2 commit | Sewer-pass scaffolds, benchmark module, extended experiment runner |
| `feat/mnf-w12-gate-remediation-2026-11-30` (PR #1313) | `8ce829ab4` | One-command runner, canonical process registry, dark-matter inventory, Stage B->C ledger, merged with `origin/main` (one HANDOFF.md conflict, resolved by keeping both) |
| `fix/f7-canonical-model-version-2026-12-01` (PR #1314) | `e12a668af` | `CANONICAL_MODEL_VERSION` v5.3.0 -> v5.3.1 + parity test |

Tests run this pass (all pass):
- `tests/ops/test_run_pregame_one_command.py` 38, `test_autonomous_pregame_board_pricing.py` 4,
  `test_dark_matter_inventory.py` 9, `test_canonical_process_registry.py` 5,
  `test_stage_b_to_c_ledger.py` 5 (61 total, `PYTHONPATH=.:src`, Python 3.13).
- `packages/types/src/__tests__/constants-parity.test.ts` 2/2 with v5.3.1; deliberately reverted to v5.3.0 it
  fails (`expected 'v5.3.0' to be 'v5.3.1'`), so the test is not vacuous.
- Pre-commit hooks on each commit: staged secret-scan clean, dossier guard PASS.
- NOT re-run this pass: full pytest sweep, `gse_data_tests.py` (17/17 claim), `consistency-gate.mjs`,
  repo-wide `secret-scan --all`. Treat rev-1's "16/16, 17/17, PASS" lines as unverified.
- PR #1313 CI is red (Test/type-check/lint/Prisma, epistemic-gate, FABLE evidence, pytest x2, ~10 guardrail
  suites). Not diagnosed; unknown whether they are pre-existing on `main`.

Findings with evidence:
- **Neon v5.3.0 "ghost writer" is not a rogue deployment.** `main` has `CANONICAL_MODEL_VERSION = "v5.3.0"`
  (`packages/types/src/index.ts:1200`); production on `main` therefore stamps the retired version. Fix exists
  only on PR #1313. Read-only Neon (hermes_ro), last 24h: v5.3.0 = 59 rows (44 `NO_CONVICTION_EDGE`,
  15 `IN_PLAY`, last 2026-12-01 16:47Z); v5.3.1 = 115 rows. All-time v5.3.0 = 109,391 rows. PR #1314 carries
  only the fix. `neon_probe.py` cannot report PASS until #1314 merges, deploys, and one ingestion cycle runs.
- **236 equations "vanishing" between Router Stage B and C are a disclosed-nowhere weather gate.** The Stage B
  loop `continue`s past signal-family bits (`f%29==0` indoor, `f%37==0` wind < 12 mph) before Stage C counts
  them. Replaying the real 10,414-row matrix at CAR@TB conditions (outdoor, 5.3 mph) reproduces exactly 236
  = A45 B6 C17 D16 E16 F118 G18, all `calm_wind_high_wind_only_bit`. Now a per-cluster ledger
  (`equations_in_stage_b`, `dropped_between_b_and_c`), numerics unchanged.
- **CAR@TB is outdoor.** The dossier has `is_indoor: false`, wind 5.3 mph. The "-11.9 dome-shootout bias"
  framing in the brief does not match the dossier; do not build a dome-conditioned totals fix for this game
  without re-checking the roof flag.
- **CodeQL**: `.github/workflows/codeql.yml` is on `origin/main`; the workflow runs green. Rev-1's "delete it /
  `gh workflow disable`" owner action is withdrawn.
- **Worktree audit** (21 listed, read-only, nothing pruned): 1 path missing (`C:/c/wt-wp22`). Work at risk of
  loss: `dfs-stale-slate-2026-11-28` 7 unpushed commits; `motif-sweep-ingestion` 7 unpushed + 14 dirty;
  `overnight-goal-2026-11-21` 1 unpushed + 47 dirty; `thanksgiving-v69-full360` 93 dirty, branch has no
  remote; `gameday-w12-live` 49 dirty; `wt-owner` 10 dirty; `ci-red-fix-2026-11-26` 1 dirty, no remote;
  primary `Sports` checkout 250 dirty on `feat/hermes-research-wiring-2026-11-11`.

New artifacts: `scripts/ops/run_pregame_one_command.py` (+ `npm run gse:pregame`), `docs/ops/CANONICAL_PROCESSES.md`,
`data/ops/canonical_process_registry.json` (575 `scripts/ops` files: 23 CANONICAL, 462 SUPPORTING,
11 LEGACY_DEPRECATED, 79 ONE_OFF_ARCHIVE; labels are heuristic, 'SUPPORTING' with evidence
`generic_undated_tool_unreferenced` means unreferenced, not proven used), `data/ops/dark_matter_inventory_2026.json`.

Dark-matter inventory (receipt-based; 0 receipts exist, so nothing is claimed proven):
PDFs 335 unique (319 UNTESTED_QUEUED, 16 ORPHAN_UNWIRED); nflverse datasets 92 (85 queued, 7 orphan to Stage 0-4:
`hf_mikeysports_2025_depth_charts_zone1`, `hf_olivier_zone1_team_stats`, `kaggle_keonim_2010_2026_scores_zone1`,
`ngs_2023_receiving`, `ngs_receiving_2024`, `pennydata_2026_injuries`, `yacoe_real_backtest_results`); charting
tables 2,634 (932 queued, 1,702 orphan). WIRED_LOAD_BEARING_PROVEN = 0, WIRED_COSMETIC_ZERO_DELTA = 0,
TESTED_OOS_NEGATIVE = 0. "Referenced by code" is substring matching, an upper bound on wiring, not proof.

Runner status: unit/seam-tested, PROC-00 executed for real on this checkout. A live end-to-end run
(PROC-01..06) was NOT executed: it needs a live slate, paid model calls, and CAR@TB is final.

## 2. Benchmark deltas vs GSE-Omega v4.0

Baseline (given): 10-yr Brier 0.21642, unseen 2022-2025 Brier 0.21631, Total MAE 10.617, Receiving MAE 26.325.
Setup: walk-forward, 2,761 games 2016-2025 (1,139 unseen 2022-2025), boxscore causal features only, no lines or
prices (Zero-Bookmaker-Anchoring). Artifacts: `data/calibration/omega_v4_sewer_pass_benchmark_2026_12_01.json`,
`omega_v4_extended_benchmark_2026_12_01.json`.

No candidate beats Omega v4.0 on Brier. Receiving MAE was not tested.

Home-win probability:
- causal_logit: 0.22474 (+0.00832); unseen 0.22439 (+0.00808); ECE 0.02918
- causal_lgbm_shallow: 0.22552 (+0.00910); unseen 0.22662 (+0.01031)
- causal_blend_isotonic: 0.22811 (+0.01169); unseen 0.22907 (+0.01276)
- causal_blend_platt: 0.22452 (+0.00810); unseen 0.22550 (+0.00919); tail-ECE(20%) 0.00123, grouping-loss proxy 8.4e-05
  (best calibration diagnostics, still worse Brier)
- OpenFE (10 generated features, single split train<2022): 0.22415 vs 0.22425 base logit (-0.00009, noise);
  +0.00784 vs Omega unseen.
- probmetrics: Brier(2-class sum) 0.44949 = 0.22475 binary, logloss 0.64008, ECE-15 0.0316. Diagnostic only.

Game total points:
- CQR (LightGBM quantile + conformal): MAE 10.746 (+0.129 vs 10.617), 90% coverage 0.8997, width 44.32
- NGBoost Normal: MAE 10.754 (+0.137); unseen-only MAE 10.419; NLL 4.0418; CRPS 7.6581; central-90 coverage 0.8917
- UACQR-style (own re-implementation, not the rrross code): coverage 0.9004, width 44.88
- Tail calibration of the NGBoost exceedance P(Y>t): q80 gap 0.0001; q90 forecast 0.0839 vs observed 0.0982
  (gap 0.0143); q95 forecast 0.0352 vs observed 0.0493 (gap 0.0141). The Normal under-forecasts the upper tail.
- CopulaCPTS-style joint radius 3.197 std-units (home MAE 7.554, away 7.545); split-conformal, not the Rose-STL code.
- TabPFN: ERROR `OSError [WinError 10038]` (socket/weights download on this host). Not evaluated.
- ETL: pandas 1.848s vs Polars+DuckDB 0.677s (2.7x), single run, includes cold start.

Not run (queued, `UNTESTED -- QUEUED FOR EVALUATION`): tsflex, the real beyond_calibration estimator,
the 7 NFL reference models. `namanhz/prediction-market-calibration` is excluded from priors by doctrine.
Phase 2 calibration fixes (totals calibrator, props skill, period vectors, learned-weights gate) were NOT
attempted; no before/after scoreboard exists for them.

## 3. Verified status: 5 Beexly repos, CFBQuant, SkeleTrack v2 (re-verified live 2026-12-01, rev 2)

Rev 1 of this section was wrong on dates, file counts and SkeleTrack. Corrected from live HF API / git:

None of the five exist as GitHub repos visible to this account (`gh repo list Beexly` and `gh api repos/Beexly/<name>`
return nothing / 404). Rev 1's "GitHub private repo pushed 2026-11-26" for gse-watch-pipeline is not reproducible
(may be private and invisible to this token; unverified). They are Hugging Face assets:

| Asset | Type | Runtime | Created / last modified | Files | Disposition |
|---|---|---|---|---|---|
| `Beexly/gse-watch-pipeline` | Space (docker, cpu-basic) | SLEEPING (not PAUSED) | 2026-10-01 / 2026-10-01 | 6 incl. Dockerfile, app.py | Sleeping is the free-tier idle state, not an anomaly; wake only if the pipeline is wanted |
| `Beexly/mimo-brain-engine` | Space (gradio, zero-a10g) | PAUSED | 2026-10-02 / 2026-10-02 | 4 incl. app.py | Stale 2 months; archive or delete (owner) |
| `Beexly/studio-chat` | Space (gradio, zero-a10g) | PAUSED | 2026-09-09 / 2026-09-09 | 5 | Stale; archive or delete (owner) |
| `Beexly/timesfm3-benchmark` | Space (docker, cpu-basic) | PAUSED | 2026-09-24 / 2026-09-24 | 6 incl. app.py | Stale; archive or delete (owner) |
| `Beexly/timesfm-3.0-pytorch-bucket` | model repo | unknown | unknown | unknown | HF API returns "Invalid username or password" unauthenticated: private or nonexistent. Needs an authenticated check |

No commit-recency newer than 2026-10-02 on any of them. Nothing was modified or deleted.

- **CodeQL ghost workflow: premise is stale.** `.github/workflows/codeql.yml` is ON `origin/main` (restored 2026-10-06 in
  `132418972`, "was deleted, ghost entry in Actions"; last touched 2026-11-28). Actions API lists workflow `331347232`
  `active`; recent runs on `main` and on PR #1314 all `success`. Nothing to clean up. `code-scanning/default-setup`
  is `not-configured`, so the advanced workflow is the only scanner; do not disable it.
- **CFBQuant: not wired.** No reference outside docs/brain on `origin/main`. Scaffold exists only on this branch
  (`intelligence/features/cfbquant_pipeline.py`, `cfbquant_audit.py::check_cfbquant_wiring`) with `is_wired_live` =
  `bool(local cfb parquets)` = False, status `scaffolded_not_ingested_locally`. The 2.2M-play cfbfastR parquets are not
  downloaded and the AQ Production Score / 264-metric glossary was never ingested. Ordered Oct 16; no evidence of delivery in repo.
- **SkeleTrack v2: NOT a stub (rev 1 was wrong).** `intelligence/vision/skeletrack_v2.py` is 1,852 lines and is on
  `origin/main` (branch `fix/galaxy-odds-first-2026-10-08` is merged). It contains: per-keypoint 2D/3D adaptive Kalman,
  ball Kalman, `supervision` ByteTrack plus its own two-pass ByteTrack (IoU + Hungarian), jersey-OCR + roster join,
  field homography calibrator. **BoT-SORT is absent** (no match for botsort/bot-sort/reid). Latest validation
  (`artifacts/gse_brain/skeletrack_v2_validation_latest.json`, 2026-10-14): 2 proof plays only, 22 players,
  tracking input is NGS/BDB 10 Hz data rather than broadcast video; join completeness 1.0 and accuracy 1.0 on that one play
  (targets 0.95 / 0.98), Kalman RMSE 0.0753 m (raw 0.0755, a 0.26 percent variance reduction, i.e. negligible), CI90 coverage
  0.91, homography reprojection 0.024 m. Verdict: promising but proven on n=2 plays with no HOTA/IDF1 and no broadcast footage;
  promotion gates (HOTA >= 0.65, IDF1 >= 0.72, multi-game real-footage set, BoT-SORT/ReID comparison) in
  `docs/specs/PHASE4_SKELETRACK_V2_PROMOTION.md` stand, but its "37-line stub" description must be removed.
- **Keyless feed probes (this run):** Sleeper 200, Kambi/BetRivers 200, Pinnacle guest 200, ESPN 200, Open-Meteo 200;
  OpenWeatherMap 401 (no key); FreeLLM `/v1/models` 404. Rev 1 saw Pinnacle 403 and FreeLLM 200, so both are intermittent;
  do not treat either as a stable fallback. Pinnacle/Kambi stay `/ev`-lane only.

## 3b. First-pass claims that FAILED re-verification (do not rely on rev-1 text for these)

- `vendor/muse-code-sdk` ("v0.4.2") and `vendor/meta-model-cookbook`: no `vendor/` directory exists in this branch or in the primary
  checkout (`git ls-files | grep ^vendor/` = 0). The SDK was never inspected. Status: UNVERIFIED, location unknown.
- OCR of the 5 image-only PDFs ("5/5 extracted"): `Sports/book-reads-2026-11-28/extracted-2026-12-01/` exists but is EMPTY. Not done.
- `docs/specs/PHASE2_AI_ROUTING_OBSERVABILITY_SPEC.md` and `PHASE3_PRODUCT_GROWTH_SPECS.md` were written in the first pass without
  per-claim verification (model names, versions, quotas, free-tier limits). Treat every external fact in them as UNVERIFIED until
  checked against the vendor page. `src/gse_engine/ai_gateway.py`, `structured_scheduler.py`, `neon-serverless.ts`, `propline-intake.ts`,
  `crosswalk.ts` have unit tests that pass on synthetic inputs only; none was exercised against a live provider, and no
  `@neondatabase/serverless` swap was run against Neon.
- Zero-Bookmaker-Anchoring check still holds: `propline-intake.ts` is guarded `/ev`-only by design, but that guard is a code path, not a
  runtime-proven isolation from the model feature builders.

## 4. Owner-Action Checklist (Garrett) - one deduplicated list

Merge approvals
1. Merge PR #1314 (F7 constant). Then, after the next ingestion cycle, run `python scripts/ops/neon_probe.py`;
   expect 0 new v5.3.0 rows (historic rows stay).
2. Review PR #1313 (red CI, 58 commits ahead of main) and decide merge vs split. Triage the CI failures first.
3. Merge `feat/sewer-pass-2026-12-01` (scaffolds, benchmark module). CodeQL stays; do NOT disable workflow 331347232.

Stranded work (push or decide; nothing was pruned)
4. Unpushed commits: `dfs-stale-slate-2026-11-28` (7), `motif-sweep-ingestion-2026-11-14` (7), `overnight-goal-2026-11-21` (1).
5. Large dirty trees: `thanksgiving-v69-full360-2026-11-26` (93, no remote), `gameday-w12-live` (49), primary checkout (250),
   `wt-owner` (10). Decide commit vs discard. `C:/c/wt-wp22` is a dangling worktree entry (`git worktree prune`).

Billing and trials
6. Cancel the Nov 26-27 Snowflake trial on `hq@`.
7. Keep AWS OpenSearch Serverless unprovisioned (~$345-350/mo idle floor); use Neon `pg_pinecone` or S3 Vectors.
8. Skip LaunchDarkly; use the $50K PostHog flags.
9. Track Databricks/Neon $100K startup tier; fal.ai, Scaleway, SaladCloud credit applications.
10. Calendar MEGA deletion deadline Jan 9, 2027; export archives first.
11. Run the LeakRadar domain exposure check.

Credentials and partners
12. Set where live ingestion is wanted: `PROPLINE_MCP_URL`, `STATZ_API_URL`, `RESEND_API_KEY`, `CARTESIA_API_KEY`,
    `SIGNOZ_OTLP_ENDPOINT`, `MUSE_API_KEY`; `OPENWEATHERMAP_API_KEY` or standardize on keyless Open-Meteo.
13. Juice Reel: get written confirmation of zero sportsbook affiliate/rev-share routing (F-6) before unblocking in
    `partner-registry.ts`; apply the same gate to DubClub.
14. Dead `TYPESAFE_API_KEY` in `.env` / `~/.hermes/.env`: remove it (runner already drops it from child envs).
15. HF cleanup: decide archive/delete for the 3 PAUSED Spaces (mimo-brain-engine, studio-chat, timesfm3-benchmark; stale since Sep/Oct); check `timesfm-3.0-pytorch-bucket` while logged in (private or missing); leave `gse-watch-pipeline` SLEEPING or wake it deliberately.

Not done in this pass (carry forward): per-layer L01-L25 receipts and the 8% idle-weight renormalization; totals
calibrator (OOS MAE <= 10.5, |bias| <= 2.0; `TOTALS_CALIBRATION_QUARANTINE` stays on); spread/ML EPA double-count
audit; props skill and `TRAP_STALE_LINE_MOVED_PAST_EDGE` audit; empirical period vectors; learned-weights gate
(29/30 failing Holm/BH); stale `week12_*_dk_full_board_2026_11_06.json` cleanup; `docs/ops/TEST_SWEEP` code
failures; Week 12 grading; Waves A/B/C ablation receipts and mind feeds; a second-matchup live run of the runner.
