# All-186-Skills Alignment & W1-W13 Film-Room Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Align, deduplicate, and execute/disposition all 186 active skills (175 indexed on-disk `SKILL.md` skills in `.skill-librarian/skills-index.json` + 4 platform built-in skills + 7 connected OAuth plugins), fix the silent POSIX guardrail and early-day `free:doctor` bugs, build the full 2026 W1-W13 every-game every-snap film room & DFS/betting failure autopsy, wire the PostHog `cta_clicked` funnel event, and land verified changes on `origin/main`.

**Architecture:** Execute via a two-lock Skill Librarian DAG so Run 1 (`wave0-wave1-registry-sync`) stabilizes `skill-librarian`, `verify-skills-integrity.mjs`, and all canonical `SKILL.md` files before Run 2 locks final `SKILL.md` SHA-256 digests across Waves 2-9 (`Money/Proof`, `Engine/Sheaf + W1-W13 Snaps`, `Sci-ML/Stats`, `Web/PostHog/Perf`, `Security/Semgrep/CI`, `Cloud/Snowflake PASS`, `Plugins/External`, and `Blind Refuter + Close`). Every production code or ingest change follows TDD (test -> verify fail -> minimal fix -> verify pass) with zero sacred-file edits or public flag mutations.

**Tech Stack:** Node.js 22 (ESM/TypeScript), Next.js 14.2 (`apps/web`), Vitest, Python 3.12 (`/home/antigravity/.venvs/gse-intel`), PyArrow/DuckDB/Polars/Hypothesis/Semgrep, Skill Librarian (Python stdlib), ESPN public JSON API, PostHog JS SDK.

**Spec:** Approved session execution plan at `C6038baf/skill_by_skill_optimization_alignment_plan.md` (186 = 175 unique on-disk `SKILL.md` entries + 4 built-in skills [`env-setup`, `generative_ui`, `migrate-workflows`, `web-app-development`] + 7 connected OAuth plugin skills [`gcalendar`, `gdocs`, `gdrive`, `github`, `gmail`, `gsheets`, `gslides`]).

## Global Constraints

- Sacred files untouched (`git diff origin/main` empty): `data/nflverse/pbp_2026_w1_w10.parquet`, `data/nflverse/pbp_2026_w1_w11.parquet`, `brain/mind.jsonl`.
- Public feature flags untouched: `LIVE_BOARD`, `PUBLISH_LEDGER`, `PUBLIC_PICKS_ENABLED`, `PERFORMANCE_STATS`, `CALIBRATION_ADJUSTMENTS_ENABLED`, `MODEL_VERSION`.
- Compliance holds enforced: `polymarket-hold` (`cleared: false`, gamma cron off); zero outbound emails/writes on connected OAuth plugins; zero paid GCP/BigQuery mutations (`gcloud`/`bq` dry-run/static only); zero execution of `run_0730_cst_fresh_pull_and_email_dispatch.py`.
- Neon sleep window (`08:30-12:30 UTC`): zero Postgres queries inside sleep hours.
- Pure 7-bit ASCII (zero em-dashes, zero curly quotes, zero tout hype words) on all new or edited `.md`, `.jsonl`, and UI copy.
- Honest dispositions only for unavailable tools (`BLOCKED_MISSING_CLI`, `OUT_OF_GSE_STACK`, `MANUAL_ONLY`, `DEFERRED_NEXT14_REQUIRES_REACT19`, `ENV_NO_GPU`).

## Review Focus

- `verify-skills-integrity.mjs` POSIX entry guard: running `node scripts/guardrails/verify-skills-integrity.mjs` on Linux must execute `validateRepoSkills()` via `pathToFileURL`, never silently exit 0 as a no-op; pinned by subprocess CLI test in `scripts/guardrails/verify-skills-integrity.test.mjs`.
- `_common.py` plain multiline YAML folding: `parse_skill_frontmatter()` must fold indented plain `description:` scalars without breaking strict `metadata:` key-value maps; pinned by `index_skills.py` returning `errors=0` across `175` indexed skills and `test_skill_librarian.py` passing `12/12`.
- `free-ingest-smoke.mjs` conflict strictness: early-day NCAAB fallback must only fall back when `conflicts === 0 && confirmed === 0 && pending > 0`, and MUST still fail non-zero whenever `conflicts > 0`; pinned by unit tests in `scripts/free-ingest-smoke.test.mjs`.
- `build_season_w1_w13_every_snap_film_room.py` completeness & isolation: must ingest all 42 completed W11-W13 games from ESPN without mutating sacred W1-W10/W1-W11 parquets and join cleanly with W1-W10 (`150` games) for all `192` completed games; pinned by `tests/unit/test_season_every_snap_film_room.py`.
- `posthog-config.ts` PII safety on `cta_clicked`: adding `cta_clicked` to `POSTHOG_FUNNEL_EVENTS` must still strip forbidden PII keys (`email`, `userId`, etc.) and reject unrecognized props; pinned by `apps/web/__tests__/posthog-config.test.ts`.

---

## File Structure

- **Skill Librarian & Registry (Waves 0-1):**
  - Modify across 4 copies: `~/.gemini/skills/skill-librarian/scripts/{_common.py,index_skills.py}` + `SKILL.md` (mirrored to `Beexly/agent-bus/skills/skill-librarian`, `Beexly/Sports/.agents/skills/skill-librarian`, `Beexly/Sports/.claude/skills/skill-librarian`)
  - Create/Sync: `~/.gemini/skills/session-librarian/SKILL.md`
  - Modify: `scripts/guardrails/verify-skills-integrity.mjs`, `scripts/guardrails/verify-skills-integrity.test.mjs`, `scripts/guardrails/run-all.mjs`
  - Modify canonical skills & deduplicate `~/.gemini/skills/`: `.agents/skills/{claims-check,gse,gse-continuous-omni-intelligence-trainer}/SKILL.md`, `~/.gemini/skills/gsi-jev-5stage-full-board/SKILL.md` -> mirror to `.agents/skills/`, normalize YAML in `~/.gemini/skills/{composition-patterns,react-native-skills}/SKILL.md`, delete 17 stale `gse-*` duplicate dirs in `~/.gemini/skills/`
  - Delete redundant active `.md` files (keep `.md.bak`): `workflows/*.md`
  - Create: `CONSTRAINTS.md`, add pointer line in `AGENTS.md` and `CLAUDE.md`
- **Money/Free-Spine & Film Room (Waves 2-4):**
  - Modify/Test: `scripts/free-ingest-smoke.mjs`, create `scripts/free-ingest-smoke.test.mjs`
  - Create: `scripts/ops/build_season_w1_w13_every_snap_film_room.py`, `tests/unit/test_season_every_snap_film_room.py`, `data/nflverse/pbp_2026_w11_w13_espn_snaps.parquet`, `data/engine/snap_film_room_2026_w1_w13_master.json`
  - Create reports (pure 7-bit ASCII): `docs/predictions/research/2026-12-07/SEASON-2026-W1-W13-EVERY-SNAP-CONTEXTUAL-FILM-ROOM.md`, `docs/predictions/research/2026-12-07/WEEK12-WEEK13-DFS-AND-BETTING-FAILURE-AUTOPSY.md`, `brain/feeds/2026-12-07/snap_film_room_w1_w13_feed_2026_12_07.jsonl`
  - Create Hypothesis property tests: `tests/unit/test_property_invariants_gse.py`, `apps/web/lib/packages/__tests__/salted-merkle.test.ts` (extended properties)
- **Web/PostHog, Security & Final Scorecard (Waves 5-9):**
  - Modify: `apps/web/lib/analytics/posthog-config.ts`, `apps/web/components/redline/redline-world.tsx`, `apps/web/app/packages/_components/two-door-checkout.tsx`, `apps/web/components/board/doctrine-board.tsx`, `apps/web/components/tools/calculator-upgrade-cta.tsx`, `apps/web/__tests__/posthog-config.test.ts`
  - Create scorecards & closeouts (pure 7-bit ASCII): `docs/engine/research/2026-12-07/ALL-186-SKILLS-ALIGNMENT-SCORECARD.{json,md}`, `docs/ops/STATE.md` (update), `brain/feeds/2026-12-07/all_skills_and_film_room_feed_2026_12_07.jsonl`, `../agent-bus/outbox/from-antigravity/ALL-186-SKILLS-AND-W1-W13-FILM-ROOM-RECEIPT-2026-12-07.md`

---

### Task 0 (Wave 0): Skill Librarian Unification & Contract Lock

**Files:**
- Modify: `/home/antigravity/.gemini/skills/skill-librarian/scripts/_common.py:44-60,332-358`
- Modify: `/home/antigravity/.gemini/skills/skill-librarian/scripts/index_skills.py:33-44`
- Create: `docs/superpowers/plans/2026-12-07-all-186-skills-and-film-room.md`
- Sync: 4 `skill-librarian` dirs + `~/.gemini/skills/session-librarian/SKILL.md`

**Interfaces:**
- Produces: `utc_now_floored() -> tuple[str, int]`, `parse_skill_frontmatter(markdown_text: str) -> dict[str, Any]`, `build_skills_index(...) -> dict[str, Any]` yielding `errors=[]` across `175` unique skills.

- [ ] **Step 1:** Restore `data/engine/phase106_ocr_cedar_tricorder_modelopt_openalex_audit_2026_11_24.json` via `git checkout --`.
- [ ] **Step 2:** Patch `_common.py` (NTFS 20ms guard + `timezone.utc` + multiline plain `description:` folding) and `index_skills.py` (`~/.gemini/skills` root), then mirror identically to `agent-bus`, `Sports/.agents`, `Sports/.claude`.
- [ ] **Step 3:** Run `pytest /home/antigravity/Beexly/agent-bus/tests/test_skill_librarian.py -v` -> expected `12 passed`.
- [ ] **Step 4:** Save this plan to `docs/superpowers/plans/2026-12-07-all-186-skills-and-film-room.md` (`archive` inside repo roots) and run `verify_wave_gate.py --run wave0-wave1-registry-sync --wave wave-0` after blind Refuter approval -> expected exit `0`.

### Task 1 (Wave 1): Guardrail POSIX Fix, Skill Deduplication, Workflows Cleanup & CONSTRAINTS.md

**Files:**
- Modify: `scripts/guardrails/verify-skills-integrity.mjs:1-15,90-108,187-198`
- Test: `scripts/guardrails/verify-skills-integrity.test.mjs`
- Modify: `scripts/guardrails/run-all.mjs:100-104`
- Create: `CONSTRAINTS.md`
- Modify: `AGENTS.md`, `CLAUDE.md`, `.agents/skills/{claims-check,gse,gse-continuous-omni-intelligence-trainer}/SKILL.md`, `skills/gse/SKILL.md`, `design-system/SKILL.md`, `.claude/skills/{neon,neon-postgres}/SKILL.md`
- Delete: 17 stale `gse-*` duplicate folders in `~/.gemini/skills/`, 5 active duplicate `.md` files in `workflows/`

**Interfaces:**
- Produces: `validateRepoSkills(repoRoot: string, options?: { checkParity?: boolean }) -> string[]` invoked cleanly on POSIX & Windows when run as main CLI script and registered as guard #42 in `scripts/guardrails/run-all.mjs`.

- [ ] **Step 1:** Add failing CLI subprocess test in `scripts/guardrails/verify-skills-integrity.test.mjs` asserting `execFileSync("node", ["scripts/guardrails/verify-skills-integrity.mjs"])` outputs `[verify-skills-integrity] OK` and rejects `79-46-0`.
- [ ] **Step 2:** Run `node --test scripts/guardrails/verify-skills-integrity.test.mjs` -> verify failure before fix.
- [ ] **Step 3:** Fix `verify-skills-integrity.mjs` (`pathToFileURL(resolve(process.argv[1])).href`), add stale `79-46-0` regex, add `verify-skills-integrity` to `run-all.mjs`, deduplicate `~/.gemini/skills/`, align canonical `.agents/skills/*` & `.claude/skills/*` & `skills/gse` & `design-system`, clean redundant `workflows/*.md`, create `CONSTRAINTS.md` + pointers in `AGENTS.md`/`CLAUDE.md`.
- [ ] **Step 4:** Install free local `hypothesis` into `/home/antigravity/.venvs/gse-intel` and `semgrep` via `uv tool install semgrep`.
- [ ] **Step 5:** Run `node scripts/guardrails/verify-skills-integrity.mjs && node --test scripts/guardrails/verify-skills-integrity.test.mjs && npm run dspy:gse` -> expected exit `0`.

### Task 2 (Wave 2): Free-Doctor Early-Slate Fix & Money/Compliance/Proof Verification

**Files:**
- Modify: `scripts/free-ingest-smoke.mjs:73-119`
- Test: `scripts/free-ingest-smoke.test.mjs`

**Interfaces:**
- Produces: `resolveNcaaConsensusWithFallback(label, espnSport, henrygdPath, deps)` exported cleanly so unit tests exercise agreement pass, conflict hard-fail, and pending-only prior-date fallback without network dependence.

- [ ] **Step 1:** Write failing unit tests in `scripts/free-ingest-smoke.test.mjs` for agreement pass, `conflicts > 0` hard fail, and `confirmed === 0 && conflicts === 0 && pending > 0` prior-date fallback.
- [ ] **Step 2:** Run `node --test scripts/free-ingest-smoke.test.mjs` -> verify fail.
- [ ] **Step 3:** Refactor `checkConsensus` in `scripts/free-ingest-smoke.mjs` with deterministic prior-date probe (`confirmed === 0 && conflicts === 0 && pending > 0` -> retry prior completed date from `henrygd`).
- [ ] **Step 4:** Run `node --test scripts/free-ingest-smoke.test.mjs && npm run free:doctor && npm run agent:eval && npm run guard:ingestion-clearance && npm run guard:commercial-copy && npm run guard:performance-claims && node scripts/guardrails/trust-gate.mjs && npm run evals:contracts && npm run orbit:unlock-smoke && npm run nova:cycle:dry` + Stripe/Autonomy/SourceRouter Vitest suites -> expected exit `0` + live HTTP `200` on `/api/proof/{ledger,receipts,openapi.json}` and `/llms.txt`.

### Task 3 (Wave 3): Engine/Calibration/Sheaf Execution & W1-W13 Every-Snap Contextual Film-Room

**Files:**
- Create: `scripts/ops/build_season_w1_w13_every_snap_film_room.py`
- Test: `tests/unit/test_season_every_snap_film_room.py`
- Create outputs: `data/nflverse/pbp_2026_w11_w13_espn_snaps.parquet`, `data/engine/snap_film_room_2026_w1_w13_master.json`, `docs/predictions/research/2026-12-07/SEASON-2026-W1-W13-EVERY-SNAP-CONTEXTUAL-FILM-ROOM.md`, `docs/predictions/research/2026-12-07/WEEK12-WEEK13-DFS-AND-BETTING-FAILURE-AUTOPSY.md`, `brain/feeds/2026-12-07/snap_film_room_w1_w13_feed_2026_12_07.jsonl`

**Interfaces:**
- Produces: `fetch_espn_week_snaps(weeks: list[int], season: int = 2026) -> pd.DataFrame`, `analyze_all_snaps_w1_w13(pbp_w1_w10: pd.DataFrame, espn_w11_w13: pd.DataFrame) -> dict[str, Any]` covering all `192` completed games (`W1..W13`).

- [ ] **Step 1:** Execute all Wave 3A checks (`omni_trainer_cli.py` 5 actions, `calibration:offline`, `guard:model-freeze`, `falsify.test.ts`, `@sports/prediction-engine` tests, `test_gse_connected_workflow_v2_full_repo.py`, `test_institutional_dfs_v2_portfolio.py`, `verify_and_wire_all_layers_before_sim.py`, `run_frozen_ablation_ladder.py`, `verify_armed_workflows.py --check-armed`, `Beexly/Project-Tree/sheaf_integrity` demo + pytest `12/12`).
- [ ] **Step 2:** Write failing tests in `tests/unit/test_season_every_snap_film_room.py` asserting play-classification edge flags (DPI hidden yards, holding-wiped explosives, short-field turnover, Q4 garbage time, kneel deductions) and schema completeness (`192` games, 32 teams, pure 7-bit ASCII reports).
- [ ] **Step 3:** Implement `scripts/ops/build_season_w1_w13_every_snap_film_room.py` ingesting all 42 completed W11-W13 games from ESPN `summary?event=<id>`, joining with `data/nflverse/pbp_2026_w1_w10.parquet` (`150` games, read-only!), cross-auditing saved W12 connected dossiers + W12 DFS optimal lineups + W13 SNF & Sunday slates, and emitting `DAL`/`SEA` MNF full-season film context.
- [ ] **Step 4:** Run `python3 scripts/ops/build_season_w1_w13_every_snap_film_room.py` and `pytest tests/unit/test_season_every_snap_film_room.py -v` -> expected `192` games processed, all assertions PASS, zero changes to sacred parquets.

### Task 4 (Wave 4): Scientific Libraries, Units & Property-Based Invariants

**Files:**
- Create: `tests/unit/test_property_invariants_gse.py`
- Modify: `apps/web/lib/packages/__tests__/salted-merkle.test.ts`

- [ ] **Step 1:** Verify all 10 installed scientific libs (`torch`, `torch_geometric`, `polars`, `pymoo`, `sympy`, `shap`, `sklearn`, `sksurv`, `networkx`, `statsmodels`) + Wave 4A GNN tests + Wave 4B BigQuery `TimesFM` SQL path + weather unit conversion audit.
- [ ] **Step 2:** Write & run Hypothesis property tests (`test_property_invariants_gse.py`) proving `salted_merkle.py` determinism, single-leaf tamper detection, and `_wilson_ci_95` interval monotonicity `[0, 1]` bounds, plus randomized Vitest checks in `salted-merkle.test.ts`.
- [ ] **Step 3:** Log honest dispositions for uninstalled optional packages (`pymc`, `simpy`, `timesfm`), `NO_GPU` (`optimize-for-gpu`), and Rust feasibility (`migrate-to-rust`).

### Task 5 (Wave 5): PostHog `cta_clicked` Funnel Fix, Brand/Mobile Lint & Bundle Perf Audit

**Files:**
- Modify: `apps/web/lib/analytics/posthog-config.ts`, `apps/web/components/redline/redline-world.tsx`, `apps/web/app/packages/_components/two-door-checkout.tsx`, `apps/web/components/board/doctrine-board.tsx`, `apps/web/components/tools/calculator-upgrade-cta.tsx`, `apps/web/__tests__/posthog-config.test.ts`

- [ ] **Step 1:** Read `apps/web/lib/analytics/posthog-config.ts:121-261` and `apps/web/__tests__/posthog-config.test.ts`, add failing test expecting `cta_clicked` in canonical funnel events + PII stripping.
- [ ] **Step 2:** Add `"cta_clicked"` + allowlisted non-PII properties (`surface`, `cta_id`, `destination`, `variant`) in `posthog-config.ts` and emit on primary CTAs in the 4 UI components without breaking existing events.
- [ ] **Step 3:** Run `npx vitest run --root apps/web __tests__/posthog-config.test.ts`, `npm run lint:brand`, `node apps/mobile/scripts/lint-rules.js`, and inspect `apps/web` bundle sizes & route perf (`npm --workspace=apps/web run build`); log honest dispositions for `vercel-optimize` & `vercel-react-view-transitions`.

### Task 6 (Wave 6): Supply Chain, Semgrep, Sharp Edges, Security & CI Governance

- [ ] **Step 1:** Run `uv run ~/.gemini/skills/supply-chain-risk-auditor/scripts/collect.py /home/antigravity/Beexly/Sports --json <scratch>/supply-chain/findings.json` + `render.py` + `npm run guard:dependency-audit` + `osv-polyglot-audit`.
- [ ] **Step 2:** Run live `semgrep` across `apps/web/app/api/packages/unlock/route.ts`, `apps/web/app/api/webhooks/stripe/route.ts`, `apps/web/lib/packages/`, `apps/web/middleware.ts`, `scripts/ops/publish_member_card_to_neon.py`; triage and fix any high/critical issue with regression test.
- [ ] **Step 3:** Audit Sentry `tracesSampleRate: 0.1`, Google OAuth security config, sharp-edge defaults/comparisons, all `21` `.github/workflows/*.yml` for sleep-window/concurrency safety, `AGENTS.md` compliance, and `open-code-review-delegate` (ensuring clean working tree).

### Task 7 (Wave 7): Cloud Infrastructure, GCP 5-Cron Dry-Run, BigQuery & Snowflake Decision

- [ ] **Step 1:** Validate `infra/gcp/cron-migration/jobs-manifest.json`, `bash infra/gcp/cron-migration/deploy-5-cron-jobs.sh --dry-run`, `apps/web/lib/cron/neon-sleep-window.ts`, and `infrastructure/gcp_gke_assured_workloads/` via `validate_infrastructure_artifacts()`.
- [ ] **Step 2:** Audit Wave 4B BigQuery DDL/SQL/BigFrames scripts (static only) and formalize the **Snowflake Inbound PASS/DECLINE** ruling (already consolidated on credited GCP BigQuery `galaxysportsedge` + Neon + local Parquet/DuckDB + R2).
- [ ] **Step 3:** Record honest `NOT_IN_ACTIVE_GSE_STACK` / `DEPLOY_VIA_GITHUB_VERCEL_HOOK` dispositions for all 15 deferred enterprise GCP/Vercel CLI skills.

### Task 8 (Wave 8): OAuth Plugins, Gradio-GSN, Superpowers/SpecKit & External CLIs (72 Skills)

- [ ] **Step 1:** Run strictly read-only status checks on the 7 connected OAuth CLIs (`gh`, `gdrive`, `gdocs`, `gsheets`, `gslides`, `gcalendar`, `gmail` version/auth only, zero writes/emails).
- [ ] **Step 2:** Inspect `Beexly/gradio-GSN/.agents/skills/` (`4` skills) and clean git status without unrequested PRs.
- [ ] **Step 3:** Audit all `11` SpecKit skills against `AGENTS.md`/`CONSTRAINTS.md`/`STATE.md` and document all `12` lifecycle skills plus honest dispositions for all `38` missing/external/manual skills (`firecrawl*`, `higgsfield*`, external Stripe/Metronome, `exa`/`parallel`/`paper-lookup`/`literature-*`, `claude-delegate`/`grok-delegate`/`autoskill`/`browser-testing-with-devtools`).

### Task 9 (Wave 9): Master Scorecard, Blind Adversarial Refuter, Push & Live Verification

- [ ] **Step 1:** Re-run ALL guardrails (`42/42`), `index_skills.py` (`errors=0`), `verify-skills-integrity.mjs`, `agent:eval`, `dspy:gse`, `calibration:offline`, `evals:contracts`, `guard:model-freeze`, `lint:brand`, `free:doctor`, `orbit:unlock-smoke`, `nova:cycle:dry`, `check:ledger`, Python & Vitest suites, `apps/web` build, `npm run typecheck`, and verify `git diff origin/main` on sacred files is empty.
- [ ] **Step 2:** Write `docs/engine/research/2026-12-07/ALL-186-SKILLS-ALIGNMENT-SCORECARD.{json,md}`, update `docs/ops/STATE.md`, write `brain/feeds/2026-12-07/all_skills_and_film_room_feed_2026_12_07.jsonl`, `Beexly/agent-bus/outbox/from-antigravity/ALL-186-SKILLS-AND-W1-W13-FILM-ROOM-RECEIPT-2026-12-07.md`, interactive `<Artifact Dir>/all_186_skills_alignment_dashboard.html`, and `<Artifact Dir>/walkthrough.md`.
- [ ] **Step 3:** Run Blind Adversarial Refuter across Run 2 waves + `verify_wave_gate.py` -> require exit `0`.
- [ ] **Step 4:** Commit & push clean `Beexly/Sports` and `Beexly/agent-bus` `main`, confirm Vercel production SHA & `HTTP 200` on `/api/health`, `/api/proof/ledger`, `/ev`, `/weather`, `/packages`.
