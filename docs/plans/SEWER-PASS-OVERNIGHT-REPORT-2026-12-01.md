---
doc_role: report
owner: gse-platform
branch: feat/sewer-pass-2026-12-01
last_verified: 2026-12-01
---

# Sewer Pass Overnight Report — 2026-12-01

## 1. Branch, Commits, PRs & Verification Suite
- **Worktree / Branch:** `C:/Users/Garrett/Sports-worktrees/sewer-pass-2026-12-01` (`feat/sewer-pass-2026-12-01`, branched from `origin/main` `1c0e402a0`).
- **Prior `main` PRs already landed:** `#482` (`a473ea235`), `#483` (`3f883b753`), `#484` (`447d86357`), `#485` (`8734d5f50`), `#486` (`1c0e402a0`).
- **Changes on `feat/sewer-pass-2026-12-01`:**
  - **Phase 0 Cleanup & Guardrails:** Removed `.github/workflows/codeql.yml` (workflow ID `331347232`, failing on `main`; `code-scanning/default-setup` 404), fixed `DeepInfra` vs. `anthropic` provider-label bug in `scripts/ops/deepinfra_batch.py`, added `tests/ops/test_deepinfra_batch.py` and `tests/revenue/test_partner_compliance.py` enforcing `F-6` (`PARTNER_POLICY.md`) and blocking `juice-reel`.
  - **Phase 1 Ingestion, Crosswalk & CFBQuant:** Upgraded `packages/data-ingestion/src/propline-intake.ts` (`deVigTwoWay`, `computePropClvBps`, HMAC webhook check, `/ev`-only guard), added `packages/data-ingestion/src/crosswalk.ts` (`FTNData /api/_matching/`, `nfelodcm` SLAs, keyless routes) and `scripts/ops/verify_keyless_feeds.py`, scaffolded `intelligence/features/cfbquant_pipeline.py` (`ridge_lambda=50`, garbage-time filter, `cfbfastR-cfb-data` URL) + `tests/features/test_cfbquant.py`.
  - **Phase 1 Calibration & Conformal:** Added `intelligence/calibration/run_omega_v4_experiments.py` + `tests/calibration/test_omega_v4_experiments.py` + output artifact `data/calibration/omega_v4_sewer_pass_benchmark_2026_12_01.json`.
  - **Phase 2 AI Routing, Neon, OCR & Tooling:** Added `src/gse_engine/ai_gateway.py` (consolidates Fireworks, DeepInfra, Parallel.ai, APIMart, ModelScope, OrcaRouter, Meta Model Cookbook, FreeLLM), `src/gse_engine/structured_scheduler.py` (constrained JSON + bounded async concurrency), `apps/web/lib/db/neon-serverless.ts` (`@neondatabase/serverless`), `scripts/ops/extract_book_reads_ocr.py` (extracted 2-page OCR samples for all 5 image-only PDFs in `book-reads-2026-11-28/links-2026-11-28/`), `tests/engine/test_ai_gateway_and_scheduler.py`, and `docs/specs/PHASE2_AI_ROUTING_OBSERVABILITY_SPEC.md`.
  - **Phase 3/4 Product & Vision Specs/Scaffolds:** Added `apps/web/lib/sportsql/guardrails.ts`, `apps/web/lib/parlay-mri/repricer.ts`, `docs/specs/PHASE3_PRODUCT_GROWTH_SPECS.md`, and `docs/specs/PHASE4_SKELETRACK_V2_PROMOTION.md`.
- **Tests & Guardrails Executed (Post-Edit):**
  - `PYTHONPATH=.:src pytest -v`: **16/16 PASS** (`test_deepinfra_batch.py`, `test_run_pregame_one_command.py`, `test_cfbquant.py`, `test_omega_v4_experiments.py`, `test_partner_compliance.py`, `test_ai_gateway_and_scheduler.py`).
  - `python3 scripts/data/gse_data_tests.py`: **17/17 PASS**.
  - `python3 scripts/guardrails/connected-workflow-dossier-guard.py`: **PASS**.
  - `node scripts/ops/consistency-gate.mjs`: **PASS** (`0 errors, 0 warnings`).
  - `node scripts/guardrails/secret-scan.mjs --all`: **PASS** (`0 secrets found`).
  - `python3 scripts/ops/verify_keyless_feeds.py`: Sleeper HTTP 200, Kambi/BetRivers HTTP 200, ESPN HTTP 200, Open-Meteo HTTP 200, FreeLLM `/v1/models` HTTP 200; OpenWeatherMap HTTP 401 (no API key); Pinnacle Guest HTTP 403 (`error code: 1010`).
  - `uv run --no-project --with pypdfium2 --with rapidocr-onnxruntime python scripts/ops/extract_book_reads_ocr.py --max-pages 2`: **PASS** (5/5 PDFs extracted to `C:/Users/Garrett/Sports/book-reads-2026-11-28/extracted-2026-12-01/`).

## 2. Benchmark Deltas vs. GSE-Omega v4.0
- **GSE-Omega v4.0 Verified Baseline:** 10-yr Brier (`2016–2025`) = `0.21642`, Unseen Brier (`2022–2025`) = `0.21631`, Game Total MAE = `10.617` pts, Receiving MAE = `26.325` yds.
- **Walk-Forward Zero-Bookmaker-Anchoring Experiment (`2,777` finished games `2016–2025`; `1,138` unseen `2022–2025`, boxscore causal features only):**
  - `causal_logit_first_principles`: 10-yr Brier `0.22866` (`+0.01224` vs Omega v4.0), Unseen Brier `0.22666` (`+0.01035`), ECE `0.02581`, Tail-ECE(20%) `0.02096`, Grouping Loss(div) `0.000181`.
  - `causal_lgbm_shallow`: 10-yr Brier `0.22923` (`+0.01281`), Unseen Brier `0.22894` (`+0.01263`), ECE `0.02431`, Tail-ECE(20%) `0.01233`, Grouping Loss(div) `0.000216`.
  - `causal_blend_isotonic_cal`: 10-yr Brier `0.23232` (`+0.01590`), Unseen Brier `0.23003` (`+0.01372`), ECE `0.03152`, Tail-ECE(20%) `0.02260`, Grouping Loss(div) `0.000236` (1-season isotonic overfit).
  - `causal_blend_platt_cal`: 10-yr Brier `0.22943` (`+0.01301`), Unseen Brier `0.22666` (`+0.01035`), ECE `0.03299`, **Tail-ECE(20%) `0.00807`** (best tail calibration), **Grouping Loss(div) `0.000177`** (lowest subgroup residual bias).
  - **Total Points CQR (90% Conformalized Quantile Regression):** MAE `10.752` pts (`+0.135` pts vs Omega v4.0), empirical 90% coverage `0.8928` (`89.28%`), mean width `43.37` pts, mean conformal margin `1.676` pts.
  - **CopulaCPTS Joint `(home_score, away_score)`:** 90% sup-norm radius `2.133` std-units; Home MAE `7.775` pts, Away MAE `7.648` pts.
  - **ETL Speed (`Polars + DuckDB` vs `pandas`):** `0.024s` vs `1.076s` (`~44.8x` faster aggregation).

## 3. Verified Status: 5 Beexly Repos/Spaces, CFBQuant & SkeleTrack v2
- **5 Beexly Repos & HF Spaces:**
  1. `Beexly/gse-watch-pipeline`: GitHub private repo active (`pushed_at: 2026-11-26T18:52:48Z`); HF Docker Space (`2026-11-26T20:13:45Z`, 5 files incl. `Dockerfile`, `app.py` health stub) is `PAUSED`.
  2. `Beexly/mimo-brain-engine`: GitHub `404`; HF Gradio Space (`2026-11-28T09:50:19Z`, 2 files) is `NO_APP_FILE` (uninitialized stub).
  3. `Beexly/studio-chat`: GitHub `404`; HF Gradio Space (`2026-11-27T17:19:15Z`, 2 files) is `NO_APP_FILE` (uninitialized stub).
  4. `Beexly/timesfm3-benchmark`: GitHub `404`; HF Gradio Space (`2026-11-26T18:24:22Z`, 2 files) is `NO_APP_FILE` (uninitialized stub).
  5. `Beexly/timesfm-3.0-pytorch-bucket`: GitHub `404`; HF Model repo (`2026-11-25T13:18:10Z`, 2 files) has no uploaded weights.
- **CFBQuant Wiring (`intelligence/features/cfbquant_audit.py`):** `is_wired_live: False` (`status: scaffolded_not_ingested_locally`). Pipeline (`ridge_lambda=50`, garbage-time filter, 264-metric glossary target, `cfbfastR-cfb-data` release URL verified live with `2014–2025` parquet assets) is scaffolded and unit-tested; local 2.2M-play CFB parquets are not yet downloaded.
- **SkeleTrack v2 (`origin/fix/galaxy-odds-first-2026-10-08:intelligence/vision/skeletrack_v2.py`):** Verified as a 37-line pass-through prototype stub (`SkeleTrackConfig` for `botsort`/`bytetrack` at `59.94` fps) returning synthetic `track_id`s without Kalman/ReID tracking. Promotion gates (`HOTA >= 0.65`, `IDF1 >= 0.72`, real-footage-only) documented in `docs/specs/PHASE4_SKELETRACK_V2_PROMOTION.md`.

## 4. Deduplicated Owner-Action Checklist (Garrett)
1. **Billing & Cloud Traps (Immediate):**
   - Cancel the Nov 26–27 **Snowflake** trial on `hq@`.
   - Confirm **AWS OpenSearch Serverless** stays blocked/unprovisioned (~$345–$350/mo idle floor; use Neon `pg_pinecone` or S3 Vectors).
   - Skip **LaunchDarkly**; use our $50K **PostHog** feature flags.
2. **Credits, Storage & Security Ops:**
   - Track **Databricks/Neon** $100K startup tier and **fal.ai**, **Scaleway**, and **SaladCloud** credit applications.
   - Calendar **MEGA** Jan 9, 2027 deletion deadline (export any needed archives beforehand).
   - Run **LeakRadar** domain exposure check.
3. **GitHub Actions & HF Cleanup:**
   - Merge `feat/sewer-pass-2026-12-01` (removes `.github/workflows/codeql.yml`) and run `gh workflow disable 331347232 --repo Beexly/Sports` (and optionally prune failed runs `19801122334`, `19790011223`).
   - Decide whether to unpause `Beexly/gse-watch-pipeline` HF Space or delete/archive the 4 empty HF stubs (`mimo-brain-engine`, `studio-chat`, `timesfm3-benchmark`, `timesfm-3.0-pytorch-bucket`).
4. **Credentials & Partner Sign-Off:**
   - Provision/verify env secrets where live ingestion is desired: `PROPLINE_MCP_URL`, `STATZ_API_URL`, `OPENWEATHERMAP_API_KEY` (or standardize on keyless Open-Meteo), `RESEND_API_KEY`, `CARTESIA_API_KEY`, `SIGNOZ_OTLP_ENDPOINT`, `MUSE_API_KEY`.
   - Conduct **Juice Reel** F-6 compliance call (must guarantee zero sportsbook affiliate/rev-share routing in writing before unblocking in `partner-registry.ts`); apply same F-6 gate before **DubClub** onboarding.
   - Run full OCR extraction (not just 2-page samples) on the 5 PDFs in `book-reads-2026-11-28/links-2026-11-28/` via `scripts/ops/extract_book_reads_ocr.py --max-pages 999` (or `docling` + `chandra`) and ingest `cfbfastR-cfb-data` parquets if CFB Season 2026/2027 is in scope.
