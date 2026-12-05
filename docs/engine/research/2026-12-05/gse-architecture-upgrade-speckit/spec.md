# GSE Production Agent Architecture & Workflow Upgrade Specification

- **Target Scope:** Galaxy Sports Edge (`Beexly/Sports`, `galaxysportsedge.com`) ONLY
- **Entity Isolation:** Zero edits to `gse-gsi`, `kv_horizon`, `latent_mmu_sweeps`, Neon bench branches, or nonprofit research code
- **Date:** 2026-12-05
- **Spec-Kit Phase:** Assess -> Lean Spec -> Implement -> Converge

---

## Non-Negotiable Guardrails
1. **Real Data & Sealed Integrity:** Never fabricate odds, projections, snap counts, starting lineups, or calibration rows. Preserve the Tuesday `04:00 CT` sealed baseline (`data/engine/week9_tuesday_0400ct_sealed_baseline_2026.json`) SHA-256 hash and provenance chain in backend telemetry, while keeping user-facing UI copy plain English with zero exposed raw 64-hex hashes.
2. **Editorial UI Bar:** Match dark-mode editorial standards (`#08090C` carbon canvas, `#12141A` panel, `#EDE8E0` ion primary, `#FF4D2E` ember CTA, `#5FD9A3` verified mint). Zero gold/casino styling, zero generic AI fluff, zero em/en-dashes, and zero double dashes (`--`) in user-facing copy.
3. **Structural & Transport Boundaries:** Preserve `affiliate-structural-separation`, `ai-transport-import-boundary`, `ai-control-plane-sealing`, `sql-identifier-case`, and `08:30-12:30 UTC` (`02:30-06:30 America/Chicago`) Neon sleep-window isolation.

---

## Functional Requirements (FR)

### Workstream 1: Change-Hash Ingestion, Lean Extraction & Decision Triage
- **FR-001 (Three-Tier Change-Hash Gate):** Every live polling pipeline evaluates `(source, entity_id)` through a three-tier gate:
  - `TIER_0_IDENTICAL`: HTTP 304 or matching `rawSha256` short-circuits immediately (`parsed: false`, `dbWriteRequired: false`, `escalateToModel: false`, zero LLM calls).
  - `TIER_1_STRUCTURED_DIFF`: Extracts canonical slice and computes field-level diff; timestamp jitter or sub-threshold price ticks run deterministic parser updates only (`escalateToModel: false`).
  - `TIER_2_MATERIAL_CHANGE`: Starter/QB1 changes, Out/Doubtful/IR injury flips, wind >= 15 mph shifts, line moves >= 0.5 pts or >= 15 cents, or unclassified beat alerts escalate lean slices forward.
- **FR-002 (Targeted Slice Extraction):** Replace unbounded full-page HTML/markdown scraping and prompt payloads with targeted JSON/DOM/table slice extractors enforcing strict token budget compliance (`utilizationRatio < 0.50` of target model context window).
- **FR-003 (Decision-Model Triage Gate):** Evaluate incoming updates via deterministic rules first, then an optional lightweight `internal-llm` / free-tier classifier on `< 50%` slices only for ambiguous `TIER_2_MATERIAL_CHANGE` text, emitting `FIRE_UPDATE`, `LOG_ONLY`, or `IGNORE` before frontier models or heavy simulation runs fire.
- **FR-004 (Measured Ingestion Cycle Benchmark):** Provide a repeatable benchmark over real GSE snapshots measuring HTTP/parse bypass, DB write reduction, payload byte/token reduction, and LLM escalation reduction.

### Workstream 2: Live & Offline Scorers + Post-Slate Dreaming Consolidation
- **FR-005 (Calibration & Record Integrity Scorer):** Deterministically verify `wins + losses + pushes === settled`, `clvBackedSettled < 200` lock (`winRate === null`, zero `%` claims), exact Murphy Brier score & ECE decomposition against settled CSV/DB rows (`drift < 1e-6`), Tuesday 04:00 CT baseline SHA-256 verification, and zero raw 64-hex hash exposure on public UI cards.
- **FR-006 (DFS, Snap, Lineup & TD Schema Scorer):** Deterministically verify `$50,000` Classic 9-slot feasibility, Stage-0 `O`/`IR`/`D` zero-projection enforcement, `confirmed_qb1` alignment, bounded freshness (`generatedUtc`), valid `snapPct` `[0, 100]`, valid lineup statuses, and TD prop American odds + red-zone/def-rank completeness.
- **FR-007 (Partner-Code & CTA Routing Scorer):** Audit all 17 configured operators (`prizepicks`, `underdog`, `drafters`, etc.), confirm default dark-launch fail-closed posture, verify active promo parameter + pre-filled partner code + `subid` URL assembly, enforce geo-blocking, check FTC + RG disclosures, and test `GET /go/[slug]` redirect status & targets.
- **FR-008 (LLM-as-a-Judge Writeup & Social Scorer):** Enforce numeric grounding against coach-mindset simulations, Stage-0 injury freshness, `XX/100` integer conviction format, banned jargon/fluff/double-dash/em-dash/hex checks, plus structured JSON LLM judge evaluation via `callInternalLlm` when configured.
- **FR-009 (Post-Slate Dreaming Consolidation Job):** Run offline/cron consolidation after slates settle (guarded by Neon sleep window) to classify outcomes via 16-class `pick-autopsy`, extract calibration misses, injury-reallocation lessons, and venue/weather anomalies into `slate_episodic_summaries` without mutating sealed pre-game baselines.

### Workstream 3: Brand-Locked Content Studio & Sorted-Set Leaderboard Caching
- **FR-010 (Brand-Locked Content Studio Pipeline):** Convert structured game-card JSON (`CoachGameWriteup` / `MatchupHubItem`) into plain-English narrative, dark-mode FIELD visual specification (`#08090C` / `#12141A` / `#EDE8E0` / `#FF4D2E` / `#5FD9A3`), draft-only social copy (`autoPostEnabled: false`), and private backend provenance telemetry, gated fail-closed by Workstream 2 scorers.
- **FR-011 (Sorted-Set Ranking Cache Layer):** Serve hot real-time DFS, prop edge, `+EV`, and trend leaderboards using Valkey/Redis `ZSET` (`gse:z:<board>:<sport>:<scope>` + compact hash metadata with tight TTLs) via `ioredis` when `VALKEY_URL`/`REDIS_URL` is configured, automatically falling back to indexed Postgres (`leaderboard_sorted_entries`) and sleep-window-safe L1 memory when Valkey/Redis is absent.
- **FR-012 (Leaderboard & Hot Route Wiring):** Wire sorted-set caching into `/api/ev`, `/api/props/nba`, and a dedicated `GET /api/leaderboards/[board]` endpoint.

### Workstream 4: Runtime Kill-Switches & CI Governance Gate
- **FR-013 (Runtime Kill-Switches & Spend/Turn Caps):** Enforce explicit `GSE_GLOBAL_KILL_SWITCH`, workflow kill flags, max USD spend caps, max loop/turn caps, and Neon sleep-window checks across unattended TypeScript cron routes, Python ops scripts, and all cron routes (`export const maxDuration`).
- **FR-014 (GitHub Actions Hardening):** Guarantee every `.github/workflows/*.yml` job specifies `timeout-minutes`, concurrency groups where missing, spend/loop/kill-switch gates on unattended workflows, `--dry-run` propagation in `gse-nightly-self-learning.yml`, and Neon sleep guards on DB-touching schedules.
- **FR-015 (CI Governance Gate):** Wire Workstream 2 deterministic scorers and workflow/cron kill-switch governance checks into `scripts/guardrails/run-all.mjs` (`npm run guardrails`) and `.github/workflows/ci.yml`.
- **FR-016 (Schema & Migration Parity):** Maintain 100% zero-drift Prisma schema and SQL migration parity (`prisma migrate deploy` + `prisma migrate diff --exit-code` == `0` + `sql-identifier-case.mjs` clean).

---

## Success Criteria (SC)
- **SC-001:** Prisma schema generates cleanly and passes `migrate deploy` + `migrate diff --exit-code` against live Docker `postgres:15-alpine`.
- **SC-002:** Three-tier change-hash benchmark measures >= 65% parse/write skip rate on repeated unchanged/minor-tick GSE polls and < 50% context utilization on targeted injury slices.
- **SC-003:** All 4 WS2 deterministic/judge scorers execute cleanly against real repo artifacts and live Postgres with exit code 0 when valid and non-zero on injected drift/double-dash/bad-partner regressions.
- **SC-004:** Post-slate dreaming consolidation persists `slate_episodic_summaries` to live Postgres while preserving byte-identical SHA-256 on `week9_tuesday_0400ct_sealed_baseline_2026.json`.
- **SC-005:** Sorted-set leaderboard cache passes integration tests against BOTH live Valkey/Redis Docker container (`VALKEY_URL`) AND indexed Postgres fallback.
- **SC-006:** `npm run guardrails` (including the 2 new governance guards), `npm run ai:call-sites:check`, `npm run typecheck`, `npm run lint`, and Vitest/Pytest suites pass cleanly.
