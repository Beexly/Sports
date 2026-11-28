# Skill Librarian Red-Team Audit & Remediation Synthesis Across All 10 Domains (2026-11-28)

## 1. Executive Summary & Governance Posture

Executed an exhaustive, deterministic 5-Stage `skill-librarian` adversarial red-team audit across 100% of deliverables spanning:
- `Beexly/agent-bus` (`feat/skill-librarian-waves`, PR `#12`, HEAD `043ddb9`)
- `Beexly/Sports` (`feat/offer-economics`, PR `#1311`, synced cleanly with `origin/main` `d4b346b69` so PR `#1311` is open and mergeable)

### Wave Gate & Lifecycle Integrity
- **Locked Run ID:** `redteam-20261128-v3` (`contract_immutable_sha256: dd5eff17ca6ae9ec2b31b04b02b68b0ae64c88d7fa00b3308677cd41a988c35c`).
- **Adversarial Progression:** Across initial red-team passes (`redteam-20261128-all-items`, `redteam-20261128-v2`) and `redteam-20261128-v3`, isolated read-only `research` Blind Adversarial Refuter subagents (`builder_narrative_excluded: true`) inspected every implementation file, test suite, compliance matrix, security diff, and raw command log across all 10 domains (`w1-s01`..`w1-s10`).
- **Wave 1 Gate Clearance:** `verify_wave_gate.py --run redteam-20261128-v3 --wave wave-1` exited `0` (`passed: true`, `10/10` steps `"survives"`, `violations: []`) with Blind Adversarial Refuters `00e32cbb95fa849be82cd03c09ac4620` (`w1-s01`..`w1-s05`) and `184bd3dd0a37413f82240003b8406d73` (`w1-s06`..`w1-s10`).

### Non-Negotiable Governance & Sacred-File Invariants (`TASK-108` & `AGENTS.md`)
1. **Zero Unauthorized Merges:** Neither `Beexly/Sports#1311` nor `Beexly/agent-bus#12` was merged to `main` (`TASK-108`: `"Do not merge #1311 or #1 to main without Motif"`).
2. **Zero Sacred-File Mutations:** `git status --porcelain` and `git diff --name-only origin/main...HEAD` confirm `0` edits to `data/nflverse/pbp_2026_w1_w10.parquet`, `data/nflverse/pbp_2026_w1_w11.parquet`, and `brain/mind.jsonl`.
3. **Zero Weakened Tests or Guardrails:** `scripts/guardrails/api-route-boundary.baseline.json:1-4` shrunk from `origin/main`'s `68` down to **`67`** (`-/api/packages/unlock`, while `/api/intel/edge` and `/api/intel/[sport]` enforce timing-safe `verifyApiKey` + `clientIp` rate limiting). `apps/web/lib/packages/__tests__/unlock-cookie.test.ts:1-70` remains untouched and green.
4. **Pure 7-Bit ASCII Docs:** All `2026-11-27` and `2026-11-28` `.md`/`.txt` research documents and `docs/strategy/HANDOFF.md` contain `0` bytes `> 127`.

---

## 2. Six-Verdict Spec-to-Code Compliance Summary (`spec-to-code-compliance`)

Full per-requirement records live in `docs/engine/research/2026-11-28/spec-compliance/REPORT.md:1-47` and `requirements/*.md`:

| Domain Slice | Per-Requirement Record | `implemented` | `partial` | `contradicted` | `stronger-than-spec` | `absent` | `undecidable` | Total |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `w1-s02` (`AGENT_BRIEF` Part 1 `#1-#8`) | `requirements/w1-s02-agent-brief.md:1-39` | 8 | 0 | 0 | 0 | 0 | 0 | 8 |
| `w1-s04` (`OFFERS.md` + `TASK-108` Offer EV) | `requirements/w1-s04-offer-economics.md:1-36` (`w1-s04-and-s06-offers-and-backlog.md:7-42`) | 7 | 0 | 0 | 1 | 0 | 0 | 8 |
| `w1-s06` (`AGENT_BRIEF` Part 3 `#1-#5`) | `requirements/w1-s06-capture-backlog.md:1-36` (`w1-s04-and-s06-offers-and-backlog.md:45-80`) | 4 | 1 | 0 | 0 | 0 | 0 | 5 |
| `w1-s07` (Unified v6 Workstream A) | `requirements/w1-s07-v6-score-fusion.md:1-31` (`w1-s07-and-s08-v6-fusion-props-epoch.md:7-37`) | 7 | 0 | 0 | 0 | 0 | 0 | 7 |
| `w1-s08` (Unified v6 Workstreams B & C) | `requirements/w1-s08-v6-props-cadence-epoch.md:1-35` (`w1-s07-and-s08-v6-fusion-props-epoch.md:40-74`) | 6 | 0 | 0 | 0 | 0 | 0 | 6 |
| **Total** | **5 domain files (+2 combined contract views)** | **32** | **1** | **0** | **1** | **0** | **0** | **34** |

- **`partial` (`1` item, `REQ-S06-05`):** `intelligence/intel_plus_2026_11_27/engines/dk_ownership.py:42-245` implements full post-lock contest standings CSV parsing (`%Drafted` + lineup reconstruction), `--contest-id` + `--cookie-file` authenticated live fetch, and `calibrate_rank_curve_exponent`, while `ownership_labels.json:1-50` is currently populated from the 6-row `cmain7-tnf-ownership-proj-vs-actual.csv` benchmark table because DraftKings' `exportfullstandingscsv` endpoint returns HTTP `401` to unauthenticated headless requests.
- **`stronger-than-spec` (`1` item, `REQ-S04-06`):** `apps/web/lib/promotions/economics.ts:32-35,53-64` and `intelligence/markets/pinnacle_prop_limits_and_offer_ev.py:84-91,259-269` strip prefix, suffix, and compound-range (`between $10 and $1,000`) qualifying deposits/wagers before reading `maxAmount`, preventing qualifying-stake inflation beyond `OFFERS.md`'s baseline regex heuristic.
- **Reverse-Direction & Completeness Accounting:**
  1. `apps/web/lib/cron/noon-window-guard.ts:110-115`: Preserves manual `?lockWindow=1` / `?forceLockWindow=true` query overrides ahead of the `02:30-06:30 CT` sleep-window block to honor `apps/web/lib/packages/__tests__/unlock-cookie.test.ts:60-67` (documented in `unified-v6-calibration-fusion-epoch-and-growth-architecture.md:53`).
  2. `intelligence/engine/canonical_unified_engine.py:378-510`: Emits `prop_calibration_mode: "SITUATIONAL_LAYER3_BOUNDED_PASSTHROUGH"` (`p_fused_v6 == p_mean`) on pure situational `"GAME_LINE"` calls, fuses un-clamped v6 probabilities directly with `p_coach_sim` when Coach-Mind simulation is supplied (preserving `CONFLICT_WIDENED_CI`), and evaluates Stage-5 + Kelly unconditionally on exact `p_fused` across all v6 caller paths (`p_mean == p_fused_v6`).
  3. Completeness lists: `notChecked: []`, `unverified: []`, `unreadableDocuments: []`.

---

## 3. Differential Security & Quantitative Blast-Radius Summary (`differential-review`)

Full security matrix, Phase 1 git blame context (`a3b95b3b9`, `b7adbce61`, `8d33cdc95`), exploit scenarios, and coverage limitations are recorded in `docs/engine/research/2026-11-28/differential-security-review-w1-s03-s05-s09.md:1-76`:

| Step | Modified Surface | Risk | Transitive Callers (`rg -l`) | Dedicated Test Suites |
|---|---|---|---|---|
| `w1-s03` (`S1`) | `apps/web/app/api/ingest/route.ts:14-103`, `apps/web/lib/ingest/index.ts:83-128`, `apps/web/lib/intel/bundle-data.ts:284-336` | **HIGH** | `3` files (`/api/ingest`, `runPack`) | `__tests__/intel-and-ingest-routes.test.ts:13-109` |
| `w1-s03` (`S2`) | `apps/web/middleware.ts:22-88,149-196` | **HIGH** | `5` files (`PROTECTED_ROUTES` `/dashboard`, `/admin`, `/cockpit`, `/account`) | `__tests__/middleware-contract.test.ts:60-209` |
| `w1-s03` (`S4`) | `apps/web/app/api/health/route.ts:21-207`, `apps/web/lib/health/health-disclosure.ts:83-116`, `scripts/prod-probe.mjs:24-43,205-208,343-360` | **HIGH** | `44` files (`/api/health`), `3` files (`redactHealthChecks`) | `__tests__/health-disclosure.test.ts:166-448`, `__tests__/prod-probe-script.test.ts:11-113` |
| `w1-s05` | `gse-ml-service/app/models/pricing.py:27-297`, `app/main.py:329-375,731-756,1369-1508`, `apps/web/app/api/intel/edge/route.ts:23-711`, `apps/web/app/api/intel/[sport]/route.ts:18-115`, `SharpHoldComparisonPanel.tsx:1-107` | **HIGH** | `3` files (`/price/quote`), `11` files (`remote-model-client`), `21` files (`/api/intel*`) | `test_pricing_api.py:12-224` (`21` tests), `__tests__/intel-edge-live-sidecar.test.ts:37-118`, `__tests__/intel-and-ingest-routes.test.ts:111-412` |
| `w1-s09` | `apps/web/lib/referrals/referral-ladder.ts:1-400`, `apps/web/app/api/referrals/route.ts:1-199`, `apps/web/app/tools/promo-ev/*`, `apps/web/app/rewards/*` | **HIGH** | `4` files (`referral-ladder`), `3` files (`/api/referrals`), `4` files (`estimateOfferEv`) | `__tests__/referral-and-promo-tools.test.ts:1-469`, `scripts/guardrails/client-ip-boundary.mjs` |

---

## 4. Per-Domain Defects Caught & Remediated (`w1-s01` through `w1-s10`)

### `w1-s01` - `Beexly/agent-bus` (`feat/skill-librarian-waves`, PR `#12`) & Synced `.gemini/skills/skill-librarian`
1. **Immutable Step Command & Workspace Locking (`skills/skill-librarian/scripts/_common.py:481-607`, `references/contract-schema.json:1-395`):** Included `"command"`, `"workspace_resource_id"`, and `"workspace_assertions"` inside `step_sha256` and `contract_immutable_sha256` so workers cannot substitute `"true"` or strip assertions after `run-lock.json` is written.
2. **Fail-Closed HMAC Human Waivers & Mid-Run Relock Prevention (`scripts/compile_contract.py:93-322`, `hooks/antigravity/pre_tool_guard.py:35-339`, `hooks/hermes/hermes_pre_tool_gate.py:150-377`):** Keyed `compute_waiver_signature` with HMAC-SHA256 over `SKILL_LIBRARIAN_WAIVER_SECRET` verified via `hmac.compare_digest`, rejected `--waive` without the secret, enforced integer `1 <= max_retries <= 10`, and blocked invoking `compile_contract` / `compile_wave_contract` mid-run in both Antigravity and Hermes hooks (removing any caller-supplied `non_wave_task` bypass).
3. **Passed-Wave Schema, Blindness Check & Remote-Only Workspace Timestamps (`scripts/verify_wave_gate.py:77-523`, `scripts/verify_workspace_evidence.py:34-201`, `hooks/antigravity/stop_gate.py:75-217`, `hooks/hermes/launch_kanban_waves.py:39-296`):** Added `"status": "passed"` on clean waves, enforced `builder_narrative_excluded === true` on `refuter-report-wave-<id>.json`, synced `active-run.json` to `"blocked_for_human"` on `retry_exhausted`, restricted `TIMESTAMP_KEYS` to remote Google Workspace fields (`modifiedTime`, `updated`, `revision_time`, `internalDateIso`), bound Hermes Kanban `card_to_wave[task_id]`, and verified `install.ps1:201-412`, `install.sh:93-241`, and `doctor.py:259-453`.
- **Fresh Verification (`logs/w1-s01.log`):** `pytest -v tests/test_skill_librarian.py` -> **`12 passed, 0 skipped`**; `doctor.py` -> **`=== Skill Librarian Doctor: HEALTHY ===`**.

### `w1-s02` - `AGENT_BRIEF.md` Part 1 (`#1-#8`) & Pre-Code `AUDIT_AGENT.md` (`7ddd7bebd`)
1. **Explicit `side` Label Validation & Revert-Proof Subprocess Audit (`intelligence/intel_plus_2026_11_27/engines/dataset.py:50-115`, `tests/test_brief_audit.py:40-321`, `tests/test_dataset_and_periods.py:16-32`):** Validated explicit `side` values in `dataset.label` (`ValueError` on invalid sides), asserted `changed.returncode == 0` on modified `pinnacle.py` subprocess checks, verified negative `money_gap` weights on the `3,508` corpus (`0.2448 -> 0.2429`, delta `0.0019`) and `6,504` corpus (`0.2429 -> 0.2401`, delta `0.0028` documented in `MODEL_BASELINE.md:36-102`), verified `ECE ~ 0.02` (`0.0185` / `0.0230` / `0.0290`) with over-confident `0.6-0.7` (`mean_p > obs_rate`), verified `devig.py` (`4.92%` / `4.78%` median hold), verified DFS cap `<= 50000`, verified 5 ESPN settlements against tracked `fixtures/espn_nba_20261020_20261021.json`, probed live `S7`/`S1`/`S4` JSON body/`S2`, and emitted the six-verdict compliance summary AFTER Check 8 executed.
- **Fresh Verification (`logs/w1-s02.log`):** `unittest test_brief_audit.py` -> **`4/4 tests OK`** (`[LIVE PROBE] S7=200 (image/svg+xml) | S1=404 | S4=200 (public_trimmed=True) | S2=307`).

### `w1-s03` - `GSE_FIXES` `S1`, `S2`, `S4`
1. **`S1` DST-Aware Chicago Sleep Gate & SHA-256 Pack Receipt (`apps/web/app/api/ingest/route.ts:14-103`, `apps/web/lib/ingest/index.ts:83-128`, `apps/web/lib/intel/bundle-data.ts:284-336`):** Replaced static UTC window checks with `chicagoWallClock(now)` (`02:30-06:30 America/Chicago` across CST and summer CDT, zero `?force=1` bypass), enforced fixed-length SHA-256 `timingSafeEqual` bearer auth, returned `422` on missing/unknown `pack`, validated CSV/JSONL rows, persisted `manifestSha256`, and invalidated memoized `bundle-data` slices.
2. **`S2` Compound Bogus-Cookie Rejection & NextAuth v5 RFC 7516 `alg="dir"` JWE Support (`apps/web/middleware.ts:22-88,149-196`):** Rejected compound placeholder cookies (`bogus_session_token_12345`, etc.) in all modes, enforced JOSE 3-part JWS / 5-part JWE (explicitly allowing empty `parts[1]` encrypted key per RFC 7516 Section 3.1 so real NextAuth v5 `@auth/core/jwt` `alg="dir"` sessions are never locked out) or canonical UUIDv4 in `production`/`AUTH_SECRET` mode, returned `401 + WWW-Authenticate` on non-HTML probes across `/dashboard`, `/admin`, `/cockpit`, `/account`, and preserved `307` for HTML navigations.
3. **`S4` Three-Tier Health Disclosure (`apps/web/app/api/health/route.ts:21-207`, `apps/web/lib/health/health-disclosure.ts:83-116`, `scripts/prod-probe.mjs:24-43,205-208,343-360`):** Separated anonymous `detail: "public"` (booleans + status only), authorized `?detail=full` (`detail: "full"` scalar timestamps, zero free-text error strings), and internal bare `/api/health` (`detail: "operator"` for `CRON_SECRET`/`ADMIN`).
- **Fresh Verification (`logs/w1-s03.log`):** `vitest` across `4` suites -> **`31 passed`**.

### `w1-s04` - Promo Offer Economics (`OFFERS.md`, `TASK-108` Step 2 & Python Parity)
1. **Compound Deposit Ranges, Adjective-Qualified & Mixed Unquantified Rollovers, Free-Bet Cash Guard & Half-Up Parity (`apps/web/lib/promotions/economics.ts:15-135`, `apps/web/lib/promotions/public-payload.ts:61-89`, `intelligence/markets/pinnacle_prop_limits_and_offer_ev.py:20-24,83-109,257-327`):** Excluded prefix/suffix/compound-range qualifying stakes (`between $10 and $1,000`), handled bidirectional/plural/adjective-qualified rollovers (`rollover 35x`, `wager 35x`, `35x casino rollover`, `deposit 0x rollover, 20x bonus rollover` -> `20`), rejected mixed unquantified clauses (`no deposit rollover, wagering requirements apply to bonus` -> `null`) via `unquantifiedRemainder`, preserved `0.70` `take-if-cash` when `"winnings paid in cash"` co-occurs with `"free bet"`, omitted `offerEconomics` on compliance-dropped promos, and matched JS `Math.round` half-up + `note` strings in Python.
- **Fresh Verification (`logs/w1-s04.log`):** `promotion-offer-economics.test.ts` (`6 passed`) + `test_rules_113_115_pinnacle_limits_devig_and_offer_ev.py` (`4 passed`).

### `w1-s05` - `gse-ml-service` Pricing Desk + `/api/intel/edge` + `/api/intel/[sport]`
1. **Sidecar `422` Conflict Validation & Stateless Pricing (`gse-ml-service/app/models/pricing.py:27-297`, `app/main.py:329-375,731-756,1369-1508`):** Enforced Shin (1992) + Power (2017) de-vigging, Baker-McHale (2013) Kelly shrinkage, `limit_usd` stake cap, `0.500` `[0.481, 0.508]` period-line derivation, `desks.pricing` health metadata (`returns_probability=false`), and `422` rejection on conflicting `fair`/`two_way_prices`, conflicting `book_price`/`posted_odds`, single-sided splits, or conflicting `(money_pct - ticket_pct)` vs `money_gap`.
2. **CDN Cache-Key Safety (`Vary`), Empty-Slate `503` Probe & Dual-Alias Conflict `400`s (`apps/web/app/api/intel/edge/route.ts:23-711`, `apps/web/app/api/intel/[sport]/route.ts:18-115`, `SharpHoldComparisonPanel.tsx:1-107`):** Added `resolveNonConflictingAlias` returning `400` on any conflicting camelCase/snake_case alias pair, enforced `50`-row cap + `hold in [0, 0.3]` + `|odds| <= 100000`, added `probeSidecarAliveOrFailClosed` so empty slates still return `503` when the sidecar is down, and emitted `Vary: Authorization, x-api-key` with `Cache-Control: private, no-store` on authenticated/key-gated `GET`s vs `public, s-maxage=60` on anonymous public `GET`s.
- **Fresh Verification (`logs/w1-s05.log`):** `test_pricing_api.py` (`21 passed`) + live `uvicorn` wire test & route suite (`24 passed`).

### `w1-s06` - `AGENT_BRIEF.md` Part 3 `#1-#5` Capture Backlog
1. **Team-Total Separation, Sharp-Book Exclusion, Revert-Proof Unit Tests & Honest `REQ-S06-05` `partial` Classification (`pinnacle_periods.py:31-93`, `pinnacle_snapshot_loop.py:50-170`, `pinnacle.py:48-68`, `manufacture.py:66-147`, `kalshi_periods.py:56-165`, `dk_draftables.py:54-151`, `dfs.py:73-127`, `dk_ownership.py:42-245`, `test_dk_and_snapshot.py:1-396`):** Separated `teamtotal_home` vs `teamtotal_away` (`3,534` rows / `574` series `>= 6` snapshots), aligned `by_align` `home`/`away` participants and excluded sharp `book_id != '15'` (`n = 238..244` OLS `95%` CIs), captured `6,491` settled Kalshi period rows, reserved DST salary across `399` W12 players (`8/8` slots `<= $50,000`), wired `dk_ownership.py` CSV/`--cookie-file` calibration, and classified `REQ-S06-05` as `partial` pending authenticated operator contest export.
- **Fresh Verification (`logs/w1-s06.log`):** All `10/10` offline engine `test_*.py` suites passed under `HTTP_PROXY=http://127.0.0.1:1`.

### `w1-s07` - Unified Engine v6 Workstream A (`score_dist_v2.py` & `market_fusion_v2.py`)
1. **Strict Causal GLM, Coherent NHL 3-Way/2-Way Kernel, NBA `+14.5` OT Grid & `math.isfinite` Guards (`intelligence/markets/score_dist_v2.py:1-828`, `market_fusion_v2.py:1-392`, `oof_logit_temp_calibration.py:109-137`):** Enforced `date_iso < as_of_date` zero-sum Ridge GLM, coherent post-6v5 NHL `p_reg_home + p_reg_draw + p_reg_away == 1.0` with zero final ties, NFL/NCAAF Stern key numbers, NBA `+14.5` OT tail on `100..340` grid, Murphy (1973) Brier identity, `math.isfinite` validation on `LogitTempCalibrator` / `nhl_regulation_ot_eng_matrix` / `mlb_nb2_dist` / `offset_logit_fuse` (`w_eff <= 0.45`), and unconfirmed-starter Injury Shock Guard (`w_eff == 0.0`).
- **Fresh Verification (`logs/w1-s07.log`):** `test_score_dist_fusion_and_prop_cal_v2.py` -> **`8 passed`**.

### `w1-s08` - Unified Engine v6 Workstreams B & C (Props, Spine Equality, Sleep Guard & Per-Sport Epoch Audit)
1. **Exact `p_mean == p_fused_v6` Spine Equality, Un-Clamped Pre-Coach v6 Fusion & `prop_limit_usd <= 0` Guard (`intelligence/markets/prop_calibration_v2.py:1-542`, `canonical_unified_engine.py:256-511`, `unified_stack_orchestrator.py:196-695`):** Decoupled `KalshiBinaryCalibrator` from zero-intercept `SportsbookTwoWayPropCalibrator` (`p_over + p_under == 1.0`, `RESEARCH_LEARN_ONLY_NO_COMMERCIAL_REDISTRIBUTION`), enforced signed Rule 113 `< 0.0409` veto and `prop_limit_usd <= 0 -> 0.0` Kelly cap, fused un-clamped v6 probabilities directly with `p_coach_sim` (preserving `CONFLICT_WIDENED_CI`), and guaranteed exact float equality `play["p_mean"] == play["p_fused_v6"]` across all spine paths (`test_score_dist_fusion_and_prop_cal_v2.py:574-725`, `test_rules_113_115_pinnacle_limits_devig_and_offer_ev.py:19-45,118-148`).
2. **DST-Aware Sleep Block & Per-Sport Rule 114 Epoch Audit (`apps/web/lib/cron/noon-window-guard.ts:1-149`, `scripts/ops/audit_epoch1_counterfactual_vs_v6.py:1-570`, `data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json:1-344`):** Blocked automated off-cadence/seal/force/eventAlert overrides during `02:30-06:30 America/Chicago` while preserving manual `?lockWindow=1` (`unlock-cookie.test.ts:42-69`), fitted `LogitTempCalibrator` strictly per sport (`non_prop_by_sport`, zero cross-sport pooling), evaluated `1,255` deduplicated OOS game-markets (`95.13%` / `0.951289` avoided-loss rate, `0.2430 -> 0.2425` Brier), and disclosed `0.2595 -> 0.2534` on unpaired sides.
- **Fresh Verification (`logs/w1-s08.log`):** `noon-window-guard.test.ts` + `unlock-cookie.test.ts` (`10 passed`) and `17/17` `pytest` passed.

### `w1-s09` - Sprint 3 `/tools/promo-ev`, `/rewards` & Referral Anti-Fraud Hardening
1. **Pre-Auth Sleep/Rate Gates, Pair-Bound LRU/TTL/Per-IP Pending Cap, Hex Canonicalization & Monotonic Backdate-Proof Velocity Clock (`apps/web/lib/referrals/referral-ladder.ts:1-400`, `apps/web/app/api/referrals/route.ts:1-199`, `apps/web/app/tools/promo-ev/*`, `apps/web/app/rewards/*`):** Enforced `isNeonSleepWindowUtc()` (`503`) and `consumeRateLimit(..., clientIp(req), ...)` BEFORE `await auth()` on both `GET` and `POST /api/referrals` (zero Neon DB wakeups during sleep hours), keyed `pendingInvites` by `(referrer, referee)` with `7d` TTL + true LRU recency promotion + `maxPendingPerIp` flood isolation, validated lowercase `/^[0-9a-f]{24}$/` on `refereeIpHash` (`422 invalid_referee_ip_hash`) and `422 missing_referee_ip_attribution` on unattributed callbacks, stamped monotonic per-IP `effectiveTs = Math.max(attempt.occurredAtMs, frontierMs)` (`referral-ladder.ts:302-313`) blocking multi-day (`-2d`) backdated velocity evasion (`referral-and-promo-tools.test.ts:148-176`), placed FTC `16 CFR 255.5` disclosure BEFORE the referral URL, and wired Tier-5 settlement to `store-credit-ledger.ts`.
- **Fresh Verification (`logs/w1-s09.log`):** `tsc --noEmit` (`0` errors) + `referral-and-promo-tools.test.ts` (`7/7 passed`).

### `w1-s10` - Sacred Files, Pure 7-Bit ASCII, Pregame Consistency Gate & `39/39` Repo Guardrails
1. **End-to-End Repository Gate (`logs/w1-s10.log`):**
   - `SACRED_FILES_CLEAN: 0 working-tree or branch mutations`
   - `ASCII_7BIT_DOCS_CLEAN: 0 non-ASCII files`
   - `API_ROUTE_BOUNDARY_COUNT: 67` (`< 68` on `origin/main`)
   - `MODULE_ACCOUNTABILITY: 1126 unclassified= 0`
   - `run_pregame_consistency_gate.py --season 2026 --week 12 --phase pre_slate --offline --strict` -> **`passed=17/17 failed=0`**
   - `trust-gate.mjs` -> **`0 violation(s)`**
   - `apps/mobile/scripts/lint-rules.js` -> **`PASSED`**
   - `connected-workflow-dossier-guard.py` -> **`PASSED`**
   - `npm run guardrails` -> **`39 passed, 0 failed`**.
