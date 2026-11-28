# Growth intelligence, intel-plus migration, and workflow consolidation implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Import the sanitized `intel/2026-11-27-plus` engines, tests, CSVs, and patent docs onto `main`, encode the `DEN@PIT` weather-total law, intraday splits gate, NFL-32 lead-lag filter, and trajectory SGP pricer, expand storefront crawl links with `gse_quality.csv`, and align `.github/workflows` around the 14-invariant pre-game gate.

**Architecture:** We copy only code, tests, CSVs, and markdown docs from `origin/intel/2026-11-27-plus` (`d4e0f90d9`) onto a clean module tree so we never collide with the two 480-minute `tape.py` pollers still pushing to `PR #1310`, and we block cookies, SQLite journals, and multi-megabyte `.db` files at the pre-game gate. Engine updates plug into `unified_stack_orchestrator.py`, `nb2_prop_pricing_and_steam_detector.py`, `cross_venue_ladder_join.py`, and `hurdle_yardage_and_sgp_copula.py`, while storefront crawl distribution adds server-rendered public links without exposing paid picks or internal math terms.

**Tech Stack:** Python 3.12 (`numpy`, `scipy`, `pytest`), TypeScript / Next.js 14 App Router (`apps/web`), GitHub Actions YAML, Neon PostgreSQL 17 (`intel` schema on `sports-db` `wild-tooth-31983487`).

**Spec:** [GSE_UNIFIED_ARCHITECTURE_AND_ACCOUNTABILITY_MASTER_PLAN.md](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/docs/engine/GSE_UNIFIED_ARCHITECTURE_AND_ACCOUNTABILITY_MASTER_PLAN.md) and `origin/intel/2026-11-27-plus` (`d4e0f90d9`).

## Global constraints

- Zero equations (`21,419`) or Python modules (`1,106`) may be deleted.
- Never force-push or rewrite `origin/intel/2026-11-27-plus` while remote `tape.py` pollers (`pinnacle` 24 workers at `2.5s`, `kalshi` 6 workers at `6s`) and `push_plus.py` are active on `PR #1310`.
- Never commit `ud_cookies.txt`, `*_cookies.txt`, `*.db-journal`, `*.db-wal`, or SQLite `.db` files above `512 KB` to `main`.
- Research mirrors target only schema `intel` on `sports-db` (`wild-tooth-31983487`) and never write to `public` or `gse-postgres` (`summer-brook-99380762`).
- Never modify `packages/data/src/source-router.ts` and never bypass HTTP 403 or anti-bot gates (`fanduel`, `draftkings`, `caesars`).
- Never write directly to `brain/mind.jsonl`; emit trainer feeds only under `brain/feeds/2026-11-27/`.
- Public web surfaces (`apps/web`, `apps/mobile`) must pass `node scripts/trust-gate.mjs` and `node apps/mobile/scripts/lint-rules.js` with zero paid pick leaks, zero percentage confidence strings, and zero internal math terms (`JEV`, `Cholesky`, `Sinkhorn`, `Romano CQR`, `10,000 worlds`, `tau_hat`).
- Preserve the sealed Week 12 Sunday Merkle bundle (`0bb37e67cfdf051212b039d7ca0ca0ba32215c2586c1c4295027598a4b686741`).

## Review focus

1. NCAAF teams sharing Pinnacle's Football sport ID enter `match_cross_venue_ladder_pairs()`: reject non-NFL team codes (`ALA`, `OSU`, `UGA`) before matching; pinned in Task 3.
2. Single-date Action Network harvests pass `sample_days_verified >= 21` with `intraday_snapshots_per_event=1`: keep `gate_weight_active == False` and `epistemic_status == "RD_NEEDS_INTRADAY_MULTI_TS"`; pinned in Task 2.
3. Outdoor wind `>= 15 mph` or rain game emits both home rushing lean and `OVER`: veto `OVER` with `RULE_103_WEATHER_RUSH_SCRIPT_OVER_CONTRADICTION`; pinned in Task 2.
4. Tracked cookie file or SQLite rollback journal staged in a future branch: fail blocking in `inv_08_paywall_and_bundle_zero_leak()`; pinned in Task 1.
5. New crawl directory links point to gated routes or render banned terms on `/`: fail `build_gse_surface_quality_audit.py` and `trust-gate.mjs`; pinned in Task 4.

---

### Task 1: Sanitized `intel-plus` import and git hygiene guard

- [ ] **Step 1: Write failing hygiene test (`tests/test_sanitized_intel_plus_import.py`)**
- [ ] **Step 2: Run pytest and observe expected failure**
- [ ] **Step 3: Implement `scripts/ops/import_sanitized_intel_plus_2026_11_27.py`, `.gitignore` rules, and `scan_repo_hygiene_violations()`**
- [ ] **Step 4: Import sanitized tree and run `pytest tests/test_sanitized_intel_plus_import.py intelligence/intel_plus_2026_11_27/engines/tests -v`**
- [ ] **Step 5: Commit Task 1 changes**

### Task 2: `DEN@PIT` weather-total law (`Rule 103`), intraday splits gate (`Rule 104`), and Neon 6-table sync

- [ ] **Step 1: Write failing tests (`tests/test_weather_total_intraday_splits_and_neon_sync.py`)**
- [ ] **Step 2: Run pytest and observe expected failure**
- [ ] **Step 3: Implement Rule 103, Rule 104, Neon 6-table sync, ledger Rules 103-105, and trainer feed**
- [ ] **Step 4: Run unit and existing alignment tests**
- [ ] **Step 5: Commit Task 2 changes**

### Task 3: Cross-venue NFL-32 / 96h filter and trajectory-counted SGP pricer (`US20240202391A1`)

- [ ] **Step 1: Write failing tests (`tests/test_cross_venue_nfl32_and_trajectory_sgp.py`)**
- [ ] **Step 2: Run pytest and observe expected failure**
- [ ] **Step 3: Implement `NFL_32_TEAMS` + `max_days_to_kickoff` filter and `evaluate_sgp_from_trajectory_worlds()`**
- [ ] **Step 4: Run unit tests to verify pass**
- [ ] **Step 5: Commit Task 3 changes**

### Task 4: Growth intelligence crawl hub, sitemap expansion, and `gse_quality.csv` audit

- [ ] **Step 1: Write failing SEO link-count and `gse_quality.csv` test (`tests/test_gse_surface_quality_and_seo_hub.py`)**
- [ ] **Step 2: Run pytest and observe expected failure**
- [ ] **Step 3: Implement `MatchupAndToolDirectory.tsx`, mount in `page.tsx` and `board/page.tsx`, expand `sitemap.ts`, and generate `data/audits/gse_quality.csv`**
- [ ] **Step 4: Run Python audit test, Vitest sitemap/home tests, `trust-gate.mjs`, and mobile `lint-rules.js`**
- [ ] **Step 5: Commit Task 4 changes**

### Task 5: GitHub workflow consolidation and Harness scope audit

- [ ] **Step 1: Write failing workflow invariant test (`tests/test_workflow_consolidation_invariants.py`)**
- [ ] **Step 2: Run pytest and observe expected failure**
- [ ] **Step 3: Update workflow YAMLs, write Harness audit doc, and refresh module/alignment ledgers**
- [ ] **Step 4: Run all tests, structure audit, 14-invariant gate, `tsc`, Vitest, `trust-gate.mjs`, push `main`, and broadcast to `agent-bus`**
- [ ] **Step 5: Commit Task 5 changes**
