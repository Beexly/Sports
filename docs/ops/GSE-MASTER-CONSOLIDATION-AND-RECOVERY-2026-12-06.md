# GSE Master Consolidation and Recovery Audit (2026-12-06)

**Audit Timestamp:** `2026-12-07T00:54Z` (`2026-12-06 18:54 CT`)
**Scope:** Read-only cross-repo audit of `Beexly/Sports` (working branch `feat/week13-gameday-all-hands-5stage-2026-12-06` at `a1c0f39bf3ebed2cac9c1fa5cb1e24156b455cf9`, `origin/main` at `b656a3b7fd5c5c0a07a44a8e723f9388de4abdf8`), `Beexly/agent-bus`, GitHub PRs/Actions, and live `https://www.galaxysportsedge.com` endpoints.

---

## Executive Summary of Critical Findings

1. **CRITICAL SECURITY BREACH (`Beexly/Sports` is `PUBLIC`):**
   `gh repo view Beexly/Sports` confirms `isPrivate: false`, `visibility: PUBLIC`. This violates `AGENTS.md` Section 1 and exposes committed pre-kickoff member cards, 13-game full-board projections, and unsalted Merkle `canonicalPayload` strings in `data/engine/` and `data/published/`. Do NOT flip private blindly before pausing/migrating the **5 active GitHub Actions cron workflows** (`125+` jobs/day would immediately exhaust the `3,000` min/mo private-repo Actions limit) and stripping member artifacts from git.
2. **PR #1382 (`feat/week13-gameday-all-hands-5stage-2026-12-06`) Has Critical Runtime Fixes BUT Must Patch Before Merge:**
   Commits `b0e0f7b47..a1c0f39bf` added Empirical Reality Gates `R1-R10`, `live_sharp_pickem_scanner.py`, `sync_sharp_dfs_projections.py`, `build_daily_public_receipt_post.py`, and storefront Door 1 fixes. However, `PR #1382` currently has:
   - `Codacy Static Code Analysis`: `action_required` (`10` minor issues), `epistemic-gate`: `pending` (systematically red across PRs due to missing `data/nflverse/pbp/w11_w12_live/{games,injuries_2026}.parquet` on GitHub runners).
   - Unrepaired runtime gaps in `scripts/ops/run_week13_gameday_all_hands_5stage.py`: (a) lines `1777-1786` override the `1Q` ban and emitted **4 banned `1Q` plays** onto `data/published/active_sniper_card.json`, (b) `prop_stat_map:1608` still admits `Pass Attempts`, (c) `_overlay_live_espn_recent_gamelogs:1194-1234` spoofs `max_overlay_wk=12` to clear Gate R1 without fetching real Week 11-12 player stats or snaps, (d) lines `2364-2365` pass `[], []` empty injury lists into `simulate_matchup_pbp`, and (e) committed `week13_sunday_*_2026_12_06.json` artifacts were generated at `16:51:09Z` before R1-R10 landed and still contain `blueprint_fallback` `54.0F / 7.0 mph` weather and uncalibrated `pure_coach_first=True` Stage 4 outputs.
3. **104 Open PRs Need Immediate Triage:**
   `3` `FIX & MERGE FIRST` (`#1382`, `#1314`, `#1259`), `6` `MERGE NEXT` (`#1379`, `#1377`, `#1359`, `#1323`, `#1322`, `#1264`), `26` `SUPERSEDED - CLOSE`, and `69` `PARK / ARCHIVE`. Notably, `#1314` (`CANONICAL_MODEL_VERSION` `v5.3.0 -> v5.3.1` in `packages/types/src/index.ts:1200`) and `#1259` (`crypto.randomUUID()` in `capability-lease.ts:134`) are still unmerged bugs on `main`.
4. **7 SiriusXM Ch87 Intel Branches & Trainer Feeds Unmerged / Un-ingested:**
   All 7 `intel/siriusxm-ch87-2026-11-29` through `2026-12-05` branches sit unmerged on remote `Beexly/Sports`, and `brain/feeds/2026-11-29`..`2026-12-05` remain `pending_windows_trainer` (`brain/mind.jsonl` single-writer Windows host).

---

## 1. Open and Recently Merged PR Audit (`Beexly/Sports`)

### 1.1 Last 12 Merged PRs on `main` (Baseline Context)

| PR | Branch | Merged At (UTC) | Merge Commit SHA | Title |
|---|---|---|---|---|
| #1383 | `fix/founding-owner-dfs-access-2026-12-06` | `2026-12-06T18:23:26Z` | `b656a3b7fd5c5c0a07a44a8e723f9388de4abdf8` | `fix(auth): grant founding owner ELITE/DFS access to jd.baxley.66@gmail.com` |
| #1381 | `feat/gameday-pay-and-play-calibration-upgrade-2026-12-06` | `2026-12-06T16:18:03Z` | `48a56f292adf90d6bf48f8a6992db3ff20d78c9d` | `feat(calibration,checkout): zero-lookahead showcase upgrade and gameday pay-and-play fixes` |
| #1380 | `feat/current-engine-calibration-replay-showcase-2026-12-05` | `2026-12-06T06:19:59Z` | `9affa85fdff8ac739f6bc339677ea90c05863801` | `feat(calibration): objective zero-lookahead pre-kickoff replay & multi-sport proof showcase` |
| #1378 | `feat/gse-free-tier-caps-3-lineups-3-props-2026-12-05` | `2026-12-06T01:59:57Z` | `5cdf19ce7d655d35a877351d210ef1526f061914` | `feat(web): enforce 3-lineup optimizer cap and 3-player-name props cap for non-members` |
| #1376 | `feat/gse-simplify-pricing-tooltips-and-live-props-2026-12-05` | `2026-12-05T20:39:50Z` | `680dcbf8a7ce0195175ef474314fe269c742464e` | `feat(web): simplify pricing/packages, hide finished TNF props, add plain-English hover tooltips` |
| #1375 | `fix/revenue-funnel-ev-publisher-and-week13-conversion` | `2026-12-05T18:52:46Z` | `dd8256f513e33d67d9ed852ba0b7bdcf5c913340` | `fix(revenue,ev): unblock EV Neon snapshot publisher, wire 1-click Pro/ROS checkout on /ev & /links, and update Week 13 matchups` |
| #1374 | `feat/gse-field-polish-and-a11y-2026-12-05` | `2026-12-05T18:00:14Z` | `5af9c75baed2150bcbbb217172852a55fbfd320d` | `feat(web): polish FIELD accessibility, tap targets, contrast, and DESIGN.md` |
| #1373 | `feat/dec2026-research-sweep-implementation` | `2026-12-05T18:07:07Z` | `0fbe644e6c0c3f9d2ed822f3d4ddb815cb06e4ce` | `December 2026 Research Implementation Wave` |
| #1372 | `feat/situational-props-and-signal-teal-dfs-upgrade-2026-12-05` | `2026-12-05T08:14:51Z` | `4013c0d5616dd2fa220ae183eb3309c2681479d3` | `feat(analytics,dfs): fix ESPN injury truncation, add situational props firewall, Signal Teal UI & members-only DFS gate` |
| #1370 | `feat/confidence-tier-breakdown-and-calibration-lock-2026-12-05` | `2026-12-05T05:20:10Z` | `d9393bbf9e1224234f0cc8db83a013a36dfdbd7b` | `feat(calibration): reconcile 1,104 CLI picks, add confidence-tier lock, and keep /record private` |
| #1369 | `feat/gse-agent-architecture-ws1-ws4-2026-12-05` | `2026-12-05T04:13:02Z` | `188152ae7f525eef743d41c4c7507ccdaf547ad7` | `feat(gse): change-hash ingestion, deterministic/judge scorers, dreaming, content studio, ZSET cache & CI kill-switches` |
| #1367 | `feat/affiliate-slots-and-w13-qb-blueprint-fixes-2026-12-04` | `2026-12-05T03:06:23Z` | `57ed9d515cf62c60b91dfcf8e3e205e5eef6c83a` | `feat(analytics,ops): wire dark AffiliateOddsButton slots, sync W13 QBs to Stage-0 truth, and harden blueprint generator` |

### 1.2 Open PR Summary Counts (104 Total Open PRs)

| Classification | Count | PR Numbers |
|---|---:|---|
| `FIX & MERGE FIRST` | 3 | `#1382`, `#1314`, `#1259` |
| `MERGE NEXT` | 6 | `#1379`, `#1377`, `#1359`, `#1323`, `#1322`, `#1264` |
| `SUPERSEDED - CLOSE` | 26 | `#1368`, `#1313`, `#1310`, `#1301`, `#1284`, `#1282`, `#1275`, `#1273`, `#1272`, `#1263`, `#1258`, `#1241`, `#1221`, `#1199`, `#1198`, `#1196`, `#1178`, `#1177`, `#1166`, `#1165`, `#1164`, `#1161`, `#1155`, `#1154`, `#1153`, `#1141` |
| `PARK / ARCHIVE` | 69 | `#1271`, `#1266`, `#1262`, `#1261`, `#1260`, `#1256`, `#1255`, `#1254`, `#1253`, `#1252`, `#1251`, `#1250`, `#1249`, `#1248`, `#1247`, `#1246`, `#1245`, `#1232`, `#1227`, `#1226`, `#1223`, `#1222`, `#1220`, `#1219`, `#1217`, `#1216`, `#1215`, `#1214`, `#1213`, `#1212`, `#1209`, `#1208`, `#1207`, `#1205`, `#1201`, `#1200`, `#1194`, `#1193`, `#1192`, `#1191`, `#1190`, `#1189`, `#1186`, `#1185`, `#1182`, `#1181`, `#1180`, `#1179`, `#1176`, `#1175`, `#1174`, `#1173`, `#1172`, `#1171`, `#1170`, `#1169`, `#1168`, `#1167`, `#1152`, `#1151`, `#1150`, `#1149`, `#1148`, `#1147`, `#1146`, `#1145`, `#1144`, `#1143`, `#1142` |
| **TOTAL** | **104** | **All 104 open PRs accounted for (`3 + 6 + 26 + 69 = 104`)** |

**Note on Systemic `epistemic-gate` CI Failures Across Open PRs:**
Inspection of `epistemic-gate` logs (e.g., Run `47597978505` on `#1379`: `130 failed, 2657 passed, 53 skipped, 10 errors` in 24m18s) shows that GitHub Actions fails because `data/nflverse/pbp/w11_w12_live/games.parquet` and `injuries_2026.parquet` are not present on the CI runner (`FileNotFoundError` / `duckdb.IOException`), not because of defects in `#1379`/`#1359`/`#1377`. Branch protection on `main` is currently disabled (`HTTP 404` on `/branches/main/protection`), so fix the missing-parquet test fixture / workflow guard in `.github/workflows/epistemic_gate.yml` as part of cleanup.

### 1.3 Detailed Rationale for `FIX & MERGE FIRST` and `MERGE NEXT`

- **`#1382` (`FIX & MERGE FIRST`):** Carries `R1-R10` reality gates (`empirical_football_reality_gate.py`, `empirical_basketball_reality_gate.py`), `live_sharp_pickem_scanner.py`, `sync_sharp_dfs_projections.py`, `build_daily_public_receipt_post.py`, Stage 4 `MONEYLINE` anchor fix, and Door 1 Plate A/C checkout visibility. Before merging: (1) remove `# Allow Team Total / Halves / 1Q` override (`run_week13_gameday_all_hands_5stage.py:1777-1786`) and block `Pass Attempts` (`prop_stat_map:1608`), (2) implement real Week 11-12 ESPN athlete gamelog + snap overlay inside `_overlay_live_espn_recent_gamelogs`, (3) pass real injury lists to `simulate_matchup_pbp`, (4) ensure DK Nash 403 fails soft on cloud VMs, (5) remove/externalize member pre-kickoff JSONs (`data/published/active_sniper_card.json`, `data/engine/week13_sunday_*`) out of public git or salt Merkle payloads, (6) fix `Codacy` 10 minor issues + Beta Defect #3 (`plan_38ybjdK4BU88I` mapping `global-multisport-pro` -> `PRO` instead of `ELITE` in `purchase-ledger.ts:76`).
- **`#1314` (`FIX & MERGE FIRST`):** `packages/types/src/index.ts:1200` on `main` (and `#1382`) STILL exports `CANONICAL_MODEL_VERSION = "v5.3.0"`, whereas `packages/prediction-engine/src/constants.ts` exports `MODEL_VERSION = "v5.3.1"`. This causes split `v5.3.0`/`v5.3.1` `gate_decisions` writes in Neon. Rebase onto `main` after `#1382` and merge.
- **`#1259` (`FIX & MERGE FIRST`):** `apps/web/lib/constellation/capability-lease.ts:134` on `main` STILL uses `Math.random().toString(36).slice(2, 10)` for lease IDs. `#1259` replaces it with `crypto.randomUUID()` + 500-iteration uniqueness test. Tiny 2-file security fix; rebase and merge.
- **`#1379` (`MERGE NEXT`):** Single-file (`apps/web/app/pricing/page.tsx`) FIELD hierarchy & 44px touch-target upgrade. Cursor `APPROVED`, `MERGEABLE`, zero overlap with `#1382`. Only failing check is the broken runner `epistemic-gate`.
- **`#1377` (`MERGE NEXT`):** `/packages` FIELD accessibility (`>=13px`, `>=44px` tap targets), `DESIGN.md`, `pickpilot-design`, and Seedream defaults (`9` files). Currently `CONFLICTING` because `#1381`/`#1382` touched `packages/page.tsx` and `two-door-checkout.tsx`; rebase on `main` post-`#1382`.
- **`#1359` (`MERGE NEXT`):** Adds `apps/web/lib/ledger/audited-baseline-pin.ts` + `applyAuditedBaselinePin` in `scripts/verify-ledger.ts` (preserving `38-13-1 +22.85u` floor additively on post-cutoff settlements; NOT yet on `main`) + Stage-0 fixes in `run_week13_sunday_5stage_jev_prep.py`. Rebase after `#1382` and merge (verify no regression vs `#1382` runner).
- **`#1322` & `#1323` (`MERGE NEXT`):** Dependabot production (`17` bumps incl. `pg`, `ioredis`, `react-native`) and dev (`6` bumps incl. `@playwright/test`, `@types/node`, `postcss`) dependency updates. Rebase `#1322` first, verify lockfile & tests, then `#1323`.
- **`#1264` (`MERGE NEXT`):** Clean `ShadowSignal` N+1 batching fix in `scripts/ops/merge-duplicate-games.ts` + test (`2` files). Prefer over `#1263` (which accidentally commits root `get_failures.py` / `parse_log.py`).

### 1.4 Complete 104-PR Classification Ledger (`#1382` down to `#1141`)

| PR | Classification | Head Branch | Base | Updated (UTC) | Merge / Draft | CI / Review Status | Title & Exact Rationale |
|---|---|---|---|---|---|---|---|
| #1382 | FIX & MERGE FIRST | `feat/week13-gameday-all-hands-5stage-2026-12-06` | `main` | 2026-12-07T00:45:23Z | MERGEABLE / false | rev=NONE / Build+Tests PASS, Codacy action_required (10 minor), epistemic-gate pending | All-hands W13 5-stage + R1-R10 gates + sharp scanners. Fix 1Q/PassAtt leak, real ESPN gamelog overlay, injuries arg, DK 403 fallback, public pick cleanup & Codacy before merge. |
| #1379 | MERGE NEXT | `feat/pricing-field-refinement-2026-12-05` | `main` | 2026-12-06T02:32:37Z | MERGEABLE / false | rev=APPROVED / FAILURE (P:38/F:1/Q:0, epistemic-gate only) | /pricing FIELD refinement (1 file, zero conflict with #1382). Merge immediately after #1382. |
| #1377 | MERGE NEXT | `feat/packages-field-refinement-2026-12-05` | `main` | 2026-12-06T00:18:19Z | CONFLICTING / false | rev=NONE / FAILURE (P:38/F:1/Q:0, epistemic-gate only) | /packages FIELD accessibility + DESIGN.md + Seedream docs (9 files). Rebase onto main after #1382 to preserve checkout fixes. |
| #1368 | SUPERSEDED - CLOSE | `feat/confidence-tier-lock-and-epistemic-fixes-2026-12-05` | `main` | 2026-12-05T05:55:00Z | CONFLICTING / false | rev=NONE / FAILURE (P:38/F:1/Q:0, epistemic-gate) | Superseded by merged #1370 (confidence-tier lock), #1380, #1381, #1382. Archive W13 TNF settlement JSON if needed, then close. |
| #1359 | MERGE NEXT | `fix/w13-jev-stage0-and-ledger-pin-2026-12-04` | `main` | 2026-12-05T01:08:18Z | MERGEABLE / false | rev=NONE / FAILURE (P:38/F:1/Q:0, epistemic-gate) | Adds unlanded `audited-baseline-pin.ts` + `verify-ledger.ts` 38-13-1 additive pin + W13 prep Stage-0 fix (5 files). Rebase & merge after #1382. |
| #1323 | MERGE NEXT | `dependabot/npm_and_yarn/dev-deps-12188bb609` | `main` | 2026-12-03T06:46:55Z | MERGEABLE / false | rev=NONE / FAILURE (P:31/F:8/Q:0) | Dependabot 6 dev-deps bumps. Rebase and merge after #1322. |
| #1322 | MERGE NEXT | `dependabot/npm_and_yarn/production-deps-a4fd3e4a31` | `main` | 2026-12-04T00:13:58Z | MERGEABLE / false | rev=NONE / FAILURE (P:35/F:2/Q:0) | Dependabot 17 prod-deps bumps (`pg`, `ioredis`, `react-native`). Rebase after #1382 and run full JS test suite before merge. |
| #1314 | FIX & MERGE FIRST | `fix/f7-canonical-model-version-2026-12-01` | `main` | 2026-12-01T17:26:47Z | MERGEABLE / false | rev=NONE / FAILURE (P:9/F:29/Q:0, stale Dec 1 base) | Critical unlanded fix: `CANONICAL_MODEL_VERSION` on main is still `v5.3.0` vs `v5.3.1` in prediction-engine. Rebase onto main and merge to stop split gate_decisions writes. |
| #1313 | SUPERSEDED - CLOSE | `feat/mnf-w12-gate-remediation-2026-11-30` | `feat/w12-sunday-full-pregame-live-2026-11-29` | 2026-12-01T17:46:30Z | MERGEABLE / false | rev=NONE / FAILURE (P:6/F:32/Q:0) | Stale Week 12 MNF (`CAR@TB`) branch (126 files); superseded by Week 13 merges (#1372-#1382). Close. |
| #1310 | SUPERSEDED - CLOSE | `intel/2026-11-27-plus` | `main` | 2026-12-01T05:58:36Z | MERGEABLE / false | rev=NONE / FAILURE (P:0/F:38/Q:0) | Stale Nov 27 intel-plus 210-file dump; Underdog v2 & Pinnacle Arcadia connectors already implemented cleanly in #1382. Close. |
| #1301 | SUPERSEDED - CLOSE | `feat/pregame-engine-dfs-harmony-2026-11-15` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / FAILURE (P:36/F:3/Q:0) | Stale Wave 50 Week 11 pre-TNF branch (174 files); superseded by V59/Week 13 code on main. Close. |
| #1284 | SUPERSEDED - CLOSE | `fix/real-defects-eq-trends-2026-11-15` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / FAILURE (P:38/F:1/Q:0) | Stale Nov 15 equation/trends branch (24 files), conflicting on main. Close. |
| #1282 | SUPERSEDED - CLOSE | `gemini/ultra-simple-mobile-buy-flow-2026-11-15` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / FAILURE (P:34/F:2/Q:0) | Stale Nov 15 buy flow (6 files); superseded by #1376/#1381/#1382 two-door Whop storefront. Close. |
| #1275 | SUPERSEDED - CLOSE | `gemini/phase2b-stage0-presim-week10-2026-11-14` | `feat/autonomous-workflows-and-corpus-wiring-2026-11-13` | 2026-11-15T04:42:44Z | MERGEABLE / false | rev=NONE / FAILURE (P:6/F:30/Q:0) | Stale Week 10 Stage-0 presim targeting stale base branch. Close. |
| #1273 | SUPERSEDED - CLOSE | `claude/keen-goodall-o6kuy1` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / FAILURE (P:37/F:3/Q:0) | Stale Week 10 JEV dump (41 files); conflicting and superseded. Close. |
| #1272 | SUPERSEDED - CLOSE | `opus/plan-v4-full-corpus-and-slate-seal-2026-11-12` | `claude/keen-goodall-o6kuy1` | 2026-11-13T00:18:30Z | MERGEABLE / false | rev=NONE / FAILURE (P:33/F:4/Q:1) | Stale Week 10 branch targeting closed/stale #1273 base. Close. |
| #1271 | PARK / ARCHIVE | `motif/equation-retrieval-2026-11-10` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / FAILURE (P:32/F:5/Q:1) | MathIR retrieval R&D over 940k equations (7 files; fails GitGuardian + CI). Park during 30-day revenue freeze. |
| #1266 | PARK / ARCHIVE | `jules-q53-qb-opponent-tier-efficiency-split-6441804516979526590` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / FAILURE (P:36/F:2/Q:0) | Jules Q53 SHADOW metric; park/close during 30-day R&D freeze. |
| #1264 | MERGE NEXT | `batch-shadow-signal-queries-15309623288539759390` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / FAILURE (P:36/F:2/Q:0) | Cleanly batches `ShadowSignal` N+1 queries in `merge-duplicate-games.ts` + test (2 files). Rebase & merge after #1382/#1314. |
| #1263 | SUPERSEDED - CLOSE | `merge-duplicate-games-gamesignal-batching-12958345373094444498` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / FAILURE (P:35/F:2/Q:0) | Polluted with root scratch files `get_failures.py` and `parse_log.py`; use #1264 instead and close. |
| #1262 | PARK / ARCHIVE | `jules-q52-defensive-field-zone-11559036333323233321` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / FAILURE (P:35/F:2/Q:0) | Jules Q52 SHADOW metric; conflicting, park during R&D freeze. |
| #1261 | PARK / ARCHIVE | `refactor-skeletrackv2-init-config-18388521864195250895` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / FAILURE (P:34/F:3/Q:0) | SkeleTrackV2 config refactor (contains stray `commit_message.txt`). Park post-Week 14. |
| #1260 | PARK / ARCHIVE | `agy/total-wiring-2026-11-07-4705968656748845715` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / FAILURE (P:35/F:1/Q:0) | Nov 7 equation wiring catalog census (31 files, conflicting). Archive. |
| #1259 | FIX & MERGE FIRST | `fix/secure-lease-id-gen-11915237979388610912` | `main` | 2026-11-28T13:08:20Z | MERGEABLE / false | rev=NONE / FAILURE (P:34/F:3/Q:0) | Security fix: replaces `Math.random()` in `capability-lease.ts:134` with `crypto.randomUUID()` (still unfixed on main). Rebase & merge. |
| #1258 | SUPERSEDED - CLOSE | `copilot/agytotal-wiring-2026-11-07` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / true | rev=NONE / SUCCESS (P:4/F:0/Q:0) | Empty WIP draft (0 changed files). Close. |
| #1256 | PARK / ARCHIVE | `refactor-maml-config-4511539696284134057` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / FAILURE (P:9/F:29/Q:0) | Automated Jules refactor (MamlConfig dataclass, 29 CI failures). Park/close. |
| #1255 | PARK / ARCHIVE | `jules-12389557625966122524-5c020437` | `main` | 2026-11-28T13:08:20Z | MERGEABLE / false | rev=NONE / FAILURE (P:7/F:29/Q:0) | Duplicate automated MamlConfig refactor (29 CI failures). Park/close. |
| #1254 | PARK / ARCHIVE | `jules-9608983819775313453-d8ff4297` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / FAILURE (P:8/F:29/Q:0) | Automated refactor of legacy `build_week6_props_board` (29 CI failures). Park/close. |
| #1253 | PARK / ARCHIVE | `jules-2599401209911059201-3592897f` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / FAILURE (P:7/F:29/Q:0) | Automated unit tests for `LogNormalLeg` (29 CI failures). Park/close. |
| #1252 | PARK / ARCHIVE | `jules-7784453522384082774-f7a78ab2` | `main` | 2026-11-28T13:08:20Z | MERGEABLE / false | rev=NONE / FAILURE (P:7/F:29/Q:0) | Automated Laplace GP refactor (29 CI failures). Park/close. |
| #1251 | PARK / ARCHIVE | `jules-1037142425487484431-815b33cc` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / FAILURE (P:7/F:29/Q:0) | Duplicate LaplaceGPConfig dataclass refactor (29 CI failures). Park/close. |
| #1250 | PARK / ARCHIVE | `jules-7276531698820095573-0d15848c` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / FAILURE (P:7/F:29/Q:0) | Automated `emit_matchup_md` refactor (29 CI failures). Park/close. |
| #1249 | PARK / ARCHIVE | `refactor/maml-config-parameter-object-14503195590630997920` | `main` | 2026-11-28T13:08:20Z | MERGEABLE / false | rev=NONE / FAILURE (P:7/F:29/Q:0) | Duplicate MamlConfig refactor (29 CI failures). Park/close. |
| #1248 | PARK / ARCHIVE | `jules-10068316051597899563-7f10690f` | `main` | 2026-11-28T13:08:20Z | MERGEABLE / false | rev=NONE / FAILURE (P:7/F:29/Q:0) | Duplicate MamlConfig refactor (29 CI failures). Park/close. |
| #1247 | PARK / ARCHIVE | `jules-18339608173351030347-d9faf898` | `main` | 2026-11-28T13:08:20Z | MERGEABLE / false | rev=NONE / FAILURE (P:7/F:29/Q:0) | Automated vision `associate` refactor (29 CI failures). Park/close. |
| #1246 | PARK / ARCHIVE | `refactor-cylindrical-solver-evolve-13453552123452819640` | `main` | 2026-11-28T13:08:20Z | MERGEABLE / false | rev=NONE / FAILURE (P:7/F:29/Q:0) | Automated GSI/physics CylindricalSpectralSolver refactor (29 CI failures). Park/close. |
| #1245 | PARK / ARCHIVE | `jules-5273253120851922924-85a82288` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / FAILURE (P:8/F:29/Q:0) | Duplicate CylindricalSpectralSolver refactor (29 CI failures). Park/close. |
| #1241 | SUPERSEDED - CLOSE | `claude/adsense-setup-2026-11-06` | `main` | 2026-11-28T13:08:20Z | CONFLICTING / false | rev=NONE / FAILURE (P:19/F:21/Q:0) | `apps/web/app/ads.txt/route.ts` and AdSense CSP are already live on main. Close. |
| #1232 | PARK / ARCHIVE | `jules/target-success-metric-5216559442798478116` | `main` | 2026-11-28T13:08:20Z | CONFLICTING / false | rev=NONE / FAILURE (P:35/F:1/Q:0) | Jules SHADOW expected metric (`Target Success`), conflicting. Park. |
| #1227 | PARK / ARCHIVE | `jules/q50-wr-depth-after-leader-904103888136460125` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / SUCCESS (P:8/F:0/Q:0) | Jules Q50 SHADOW metric, conflicting. Park. |
| #1226 | PARK / ARCHIVE | `add-q49-toxic-differential-5872034317380208455` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / SUCCESS (P:9/F:0/Q:0) | Jules Q49 SHADOW metric, conflicting. Park. |
| #1223 | PARK / ARCHIVE | `tau-live-path-wire-13629789085048522456` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / FAILURE (P:7/F:1/Q:0) | Stale Oct/Nov `tau_hat` decision consumer (4 files, conflicting). Park post-Week 14. |
| #1222 | PARK / ARCHIVE | `wire-signal-pack-17403040807661088408` | `main` | 2026-11-28T13:08:20Z | CONFLICTING / false | rev=NONE / FAILURE (P:8/F:1/Q:0) | Stale Oct/Nov `signal_pack_wire` (2 files, conflicting). Park. |
| #1221 | SUPERSEDED - CLOSE | `wire-gate-decisions-6899663143623939373` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / SUCCESS (P:8/F:0/Q:0) | Empty 0-file PR (already landed on main). Close. |
| #1220 | PARK / ARCHIVE | `tau/walkforward-swap-2026-10-30` | `main` | 2026-11-28T13:08:19Z | MERGEABLE / false | rev=NONE / SUCCESS (P:8/F:0/Q:0) | Oct 30 `tau_hat.csv` calibration swap (4 files); re-evaluate post-Week 14. |
| #1219 | PARK / ARCHIVE | `fix/gate-decisions-audit-trail-11904283101908807629` | `main` | 2026-11-28T13:08:20Z | CONFLICTING / false | rev=NONE / SUCCESS (P:6/F:0/Q:0) | Oct/Nov `gate-decision-sink.ts` audit trail patch (conflicting with main). Park. |
| #1217 | PARK / ARCHIVE | `manageable-third-down-q45-13035707810263475192` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / SUCCESS (P:6/F:0/Q:0) | Jules Q45 SHADOW metric, conflicting. Park. |
| #1216 | PARK / ARCHIVE | `jules-adjusted-scramble-epa-9568250769583585082` | `main` | 2026-11-28T13:08:20Z | CONFLICTING / false | rev=NONE / FAILURE (P:17/F:3/Q:0) | Jules Q46 SHADOW metric, conflicting. Park. |
| #1215 | PARK / ARCHIVE | `feat/neutral-script-epa-259583615782894709` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / FAILURE (P:16/F:3/Q:0) | Jules SHADOW metric (Neutral-Script EPA), conflicting. Park. |
| #1214 | PARK / ARCHIVE | `feat/q43-qb-penalty-epa-14686579843731856939` | `main` | 2026-11-28T13:08:19Z | CONFLICTING / false | rev=NONE / FAILURE (P:15/F:3/Q:0) | Jules Q43 SHADOW metric, conflicting. Park. |
| #1213 | PARK / ARCHIVE | `jules-11195678228370421711-e1bb9f28` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:15/F:3/Q:0) | Jules SHADOW metric (`scripted-epa-split`). Park. |
| #1212 | PARK / ARCHIVE | `jules-17287601466184935320-71ca0e9b` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules SHADOW metric (`play-action EPA split`). Park. |
| #1209 | PARK / ARCHIVE | `q39-remaining-schedule-16065363268881724076` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:15/F:3/Q:0) | Jules Q39 SHADOW metric (`remaining-schedule`). Park. |
| #1208 | PARK / ARCHIVE | `feat/defensive-success-allowed-841111086145433686` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:15/F:3/Q:0) | Jules SHADOW metric (`defensive-success-allowed`). Park. |
| #1207 | PARK / ARCHIVE | `feature/q37-directional-qb-epa-1317395786965183098` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:15/F:3/Q:0) | Jules Q37 SHADOW metric (`directional QB EPA`). Park. |
| #1205 | PARK / ARCHIVE | `jules-7798643867541802785-f6ab2938` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:15/F:3/Q:0) | Jules SHADOW metric (`EPA per Target`). Park. |
| #1201 | PARK / ARCHIVE | `feature/q36-team-special-teams-epa-2902083220633510312` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:11/F:8/Q:0) | Jules Q36 SHADOW metric (`special teams EPA`). Park. |
| #1200 | PARK / ARCHIVE | `feat/q34-qb-aggressiveness-1331132673994557504` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:17/F:1/Q:0) | Jules Q34 SHADOW metric (`QB aggressiveness`). Park. |
| #1199 | SUPERSEDED - CLOSE | `copilot/restore-scoring-ts-file` | `hermes/ship-night-findings` | 2026-10-24T08:00:22Z | MERGEABLE / true | rev=NONE / SUCCESS (P:5/F:0/Q:0) | Stale Oct 24 Copilot draft against dead `hermes/ship-night-findings` base. Close. |
| #1198 | SUPERSEDED - CLOSE | `copilot/add-factor-narrative-integration` | `hermes/ship-night-findings` | 2026-10-24T08:00:22Z | MERGEABLE / true | rev=NONE / SUCCESS (P:5/F:0/Q:0) | Stale Oct 24 Copilot draft against dead `hermes/ship-night-findings` base. Close. |
| #1196 | SUPERSEDED - CLOSE | `copilot/full-wire-factor-narrative` | `hermes/ship-night-findings` | 2026-10-24T08:00:22Z | MERGEABLE / true | rev=NONE / SUCCESS (P:5/F:0/Q:0) | Stale Oct 24 Copilot draft against dead `hermes/ship-night-findings` base. Close. |
| #1194 | PARK / ARCHIVE | `feat/qb-red-zone-carry-share-6931766350868163943` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:17/F:3/Q:0) | Jules SHADOW metric (`qb red-zone carry share`). Park. |
| #1193 | PARK / ARCHIVE | `negative-play-rate-module-4969462412557850294` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules SHADOW metric (`negative-play-rate`). Park. |
| #1192 | PARK / ARCHIVE | `jules-pass-defense-fragility-5746557491905508938` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:17/F:1/Q:0) | Jules SHADOW metric (`Pass Defense Fragility`). Park. |
| #1191 | PARK / ARCHIVE | `jules/q31-avg-separation-metric-14061453502077652843` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:17/F:1/Q:0) | Jules Q31 SHADOW metric (`avg-separation`). Park. |
| #1190 | PARK / ARCHIVE | `fix/gse-snap-differential-metric-8088972812145999428` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:17/F:1/Q:0) | Jules SHADOW metric (`snap-differential`). Park. |
| #1189 | PARK / ARCHIVE | `jules-q29-pressure-elusiveness-12522062108261318373` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:17/F:1/Q:0) | Jules Q29 SHADOW metric (`pressure-elusiveness`). Park. |
| #1186 | PARK / ARCHIVE | `q27-any-a-shadow-metric-69881346232991329` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:17/F:1/Q:0) | Jules Q27 SHADOW metric (`ANY/A`). Park. |
| #1185 | PARK / ARCHIVE | `q25-rz-carry-share-3824999774593055166` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules Q25 SHADOW metric (`RZ Carry Share`). Park. |
| #1182 | PARK / ARCHIVE | `play-size-distribution-2787336922123982156` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules SHADOW metric (`play-size-distribution`). Park. |
| #1181 | PARK / ARCHIVE | `third-down-target-share-shadow-15343968667793775320` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules SHADOW metric (`third-down target share`). Park. |
| #1180 | PARK / ARCHIVE | `q22-third-down-sacks-1485337038336199452` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules Q22 SHADOW metric (`third-down sacks`). Park. |
| #1179 | PARK / ARCHIVE | `jules-defensive-fantasy-points-allowed-2016837674616181487` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules SHADOW metric (`defensive FPTS allowed`). Park. |
| #1178 | SUPERSEDED - CLOSE | `claude/customer-copy-pass` | `main` | 2026-11-28T13:08:21Z | UNKNOWN / false | rev=NONE / FAILURE (P:9/F:8/Q:0) | Massive 399-file Oct/Nov copy pass; superseded by #1374/#1376/#1381/#1382 FIELD passes. Close. |
| #1177 | SUPERSEDED - CLOSE | `copilot/wire-dynamic-context-enrichment` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / true | rev=NONE / SUCCESS (P:5/F:0/Q:0) | Empty 0-file WIP draft. Close. |
| #1176 | PARK / ARCHIVE | `jules/q20-sequencing-volatility-9736179778997706824` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules Q20 SHADOW metric (`sequencing volatility`). Park. |
| #1175 | PARK / ARCHIVE | `jules/q21-yoy-epa-persistence-13858057666844180468` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules Q21 SHADOW metric (`YoY EPA Persistence`). Park. |
| #1174 | PARK / ARCHIVE | `feat/q19-shotgun-split-17416743485152094887` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules Q19 SHADOW metric (`shotgun split`). Park. |
| #1173 | PARK / ARCHIVE | `jules-q18-scramble-epa-4607930202658910638` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules Q18 SHADOW metric (`QB Scramble EPA`). Park. |
| #1172 | PARK / ARCHIVE | `defensive-fpts-allowed-7923758185729734035` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:16/F:4/Q:0) | Duplicate Jules SHADOW metric (`def FPTS allowed`). Park. |
| #1171 | PARK / ARCHIVE | `jules-q11-drive-outcome-distribution-11120183514591501470` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:14/F:4/Q:0) | Jules Q11 SHADOW metric (`drive-outcome-distribution`). Park. |
| #1170 | PARK / ARCHIVE | `feat/qb-conditioned-receiver-efficiency-16593971800138574069` | `main` | 2026-11-28T13:08:19Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules SHADOW metric (`QB-conditioned receiver efficiency`). Park. |
| #1169 | PARK / ARCHIVE | `jules-12245019682532049952-00e6d2a8` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules SHADOW metric (`QB pressure-behavior change`). Park. |
| #1168 | PARK / ARCHIVE | `feat/play-caller-fingerprint-3913975639817058150` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:15/F:3/Q:0) | Jules SHADOW metric (`play-caller fingerprint`). Park. |
| #1167 | PARK / ARCHIVE | `feat/down-conversion-metric-7059305218013240295` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules SHADOW metric (`down-conversion`). Park. |
| #1166 | SUPERSEDED - CLOSE | `dependabot/npm_and_yarn/react-native-safe-area-context-5.10.1` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:16/F:4/Q:0) | Superseded by #1322 grouped npm production-deps PR. Close. |
| #1165 | SUPERSEDED - CLOSE | `dependabot/npm_and_yarn/react-native-screens-4.28.0` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:16/F:4/Q:0) | Superseded by #1322 grouped npm production-deps PR. Close. |
| #1164 | SUPERSEDED - CLOSE | `dependabot/npm_and_yarn/react-native-gesture-handler-2.33.0` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:16/F:4/Q:0) | Superseded by #1322 grouped npm production-deps PR. Close. |
| #1161 | SUPERSEDED - CLOSE | `motif/main-ci-repair-2026-10-12` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:16/F:3/Q:0) | Stale Oct 12 CI repair (22 files); superseded. Close. |
| #1155 | SUPERSEDED - CLOSE | `dependabot/github_actions/actions/setup-node-7` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:32/F:3/Q:0) | Stale Dependabot GHA bump (fails Trust gate / guardrails). Close. |
| #1154 | SUPERSEDED - CLOSE | `dependabot/github_actions/actions/checkout-7` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:33/F:3/Q:0) | Stale Dependabot GHA bump (fails Trust gate / guardrails). Close. |
| #1153 | SUPERSEDED - CLOSE | `dependabot/github_actions/tj-actions/branch-names-9` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:12/F:8/Q:0) | Stale Dependabot GHA bump (note `tj-actions/changed-files` style supply-chain caution). Close. |
| #1152 | PARK / ARCHIVE | `jules-cushion-separation-matchup-3297424309322245571` | `main` | 2026-11-28T13:08:21Z | UNKNOWN / false | rev=NONE / FAILURE (P:16/F:3/Q:0) | Jules SHADOW metric (`cushion-separation`). Park. |
| #1151 | PARK / ARCHIVE | `opponent-kick-miss-luck-12813801086033587166` | `main` | 2026-11-28T13:08:21Z | UNKNOWN / false | rev=NONE / FAILURE (P:11/F:7/Q:0) | Jules SHADOW metric (`opponent kick miss luck`). Park. |
| #1150 | PARK / ARCHIVE | `jules-te-target-rate-1062652565299687163` | `main` | 2026-11-28T13:08:21Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules SHADOW metric (`TE Target Rate`). Park. |
| #1149 | PARK / ARCHIVE | `dfs-correlation-sims-update-5195000199208396829` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:11/F:7/Q:0) | Legacy Oct/Nov DFS correlation sims (superseded in prod by #1372/#1378/#1382). Archive/close after sanity diff. |
| #1148 | PARK / ARCHIVE | `jules-rb-aging-curve-17368943279504269673` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:14/F:5/Q:0) | Jules RB aging curve table. Park. |
| #1147 | PARK / ARCHIVE | `grok/engine-math-2026-10-10` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / true | rev=NONE / FAILURE (P:12/F:8/Q:0) | Oct 10 draft `engine_math.py` (3 files, failing checks). Park/close. |
| #1146 | PARK / ARCHIVE | `jules-6664343012938793130-1873f070` | `main` | 2026-11-28T13:08:21Z | UNKNOWN / false | rev=NONE / FAILURE (P:11/F:7/Q:0) | Jules SHADOW metric (`defensive target share`). Park. |
| #1145 | PARK / ARCHIVE | `feat/receiver-usage-dominance-13027671600938142770` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:11/F:7/Q:0) | Jules SHADOW metric (`receiver usage target dominance`). Park. |
| #1144 | PARK / ARCHIVE | `jules/game-script-splits-shadow-20261007-2829890701410284052` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:11/F:7/Q:0) | Jules Oct 7 SHADOW metric (`game script splits`). Park. |
| #1143 | PARK / ARCHIVE | `jules/drive-failure-rate-shadow-20261007-7817249937090190923` | `main` | 2026-11-28T13:08:20Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Jules Oct 7 SHADOW metric (`drive-failure-rate`). Park. |
| #1142 | PARK / ARCHIVE | `jules-kats-var-v4-693977951429029135` | `main` | 2026-11-28T13:08:21Z | UNKNOWN / false | rev=NONE / FAILURE (P:4/F:2/Q:0) | Legacy Kats VAR/Outlier vendor (18 files, touches `AGENTS.md` + `page.tsx`). Park/close. |
| #1141 | SUPERSEDED - CLOSE | `jules-remove-methodology-5139576478554101242` | `main` | 2026-11-28T13:08:21Z | UNKNOWN / false | rev=NONE / FAILURE (P:5/F:1/Q:0) | Stale 39-file PR touching `AGENTS.md` and old `/methodology` references; superseded. Close. |

---

## 2. `Beexly/agent-bus` and `intel/siriusxm-ch87-*` Drops (Nov 29 - Dec 6, 2026)

### 2.1 Unmerged Remote `intel/siriusxm-ch87-*` Branches on `Beexly/Sports`

All 7 branches below were pushed to `origin` on `2026-12-06` and remain **unmerged into `main` and `feat/week13-gameday-all-hands-5stage-2026-12-06`**:

| Date | Remote Branch | Commit SHA | Pushed UTC | Status | Files Added on Branch |
|---|---|---|---|---|---|
| 2026-11-29 | `intel/siriusxm-ch87-2026-11-29` | `d2f1005a54f8d040f063194f041756a4ba2dabd4` | 2026-12-06T04:40:21Z | NOT COMPLETED (0 shows extracted) | `docs/data-sources/research/2026-11-29/siriusxm-ch87/siriusxm-ch87-2026-11-29.md`, `data/engine/siriusxm_ch87_situational_2026-11-29.json` |
| 2026-11-30 | `intel/siriusxm-ch87-2026-11-30` | `b7aabb603d21fbe04be557caafa1258b588ec759` | 2026-12-06T04:40:25Z | PARTIAL (2 shows extracted: Football Diehards, Fantasy Alarm) | `docs/data-sources/research/2026-11-30/siriusxm-ch87/siriusxm-ch87-2026-11-30.md`, `data/engine/siriusxm_ch87_situational_2026-11-30.json` |
| 2026-12-01 | `intel/siriusxm-ch87-2026-12-01` | `799c3441d6c05defccba948ec3e2d702a1aeef22` | 2026-12-06T04:40:31Z | PARTIAL (2 extracted, 3 pending: Elite Sports, Fantasy Life, Ratcliffe) | `docs/data-sources/research/2026-12-01/siriusxm-ch87/siriusxm-ch87-2026-12-01.md`, `data/engine/siriusxm_ch87_situational_2026-12-01.json` |
| 2026-12-02 | `intel/siriusxm-ch87-2026-12-02` | `00ffc3621d1e1dc1c1d0419735c8398c36541bdf` | 2026-12-06T02:55:04Z | COMPLETE (6 shows extracted, 1 clip deduped) | `docs/data-sources/research/2026-12-02/siriusxm-ch87/siriusxm-ch87-2026-12-02.md`, `data/engine/siriusxm_ch87_situational_2026-12-02.json` |
| 2026-12-03 | `intel/siriusxm-ch87-2026-12-03` | `fc5950ddcdbd2a35e971672d621dd9b1ba48cc93` | 2026-12-06T04:40:34Z | PARTIAL (4 of 9 extracted: High Stakes, Diehards, Fantasy Alarm, Ratcliffe) | `docs/data-sources/research/2026-12-03/siriusxm-ch87/siriusxm-ch87-2026-12-03.md`, `data/engine/siriusxm_ch87_situational_2026-12-03.json` |
| 2026-12-04 | `intel/siriusxm-ch87-2026-12-04` | `8b067dcba92efd4c21c2b071ad2bac039019935d` | 2026-12-06T04:40:32Z | NOT EXTRACTED (0 of 9; truncated browser pass) | `docs/data-sources/research/2026-12-04/siriusxm-ch87/siriusxm-ch87-2026-12-04.md`, `data/engine/siriusxm_ch87_situational_2026-12-04.json` |
| 2026-12-05 | `intel/siriusxm-ch87-2026-12-05` | `dcd8ab37b633d8e2705c4483849bc76513274840` | 2026-12-06T05:16:02Z | COMPLETE (6/6 shows, 71 signals; schema `siriusxm_ch87_situational_intel_v1`) | `docs/data-sources/research/2026-12-05/siriusxm-ch87/siriusxm-ch87-2026-12-05.md` (16,895 B), `data/engine/siriusxm_ch87_situational_2026-12-05.json` (51,400 B) |

*(Note: Also unmerged `intel/2026-11-27` [`4503fec3`], `intel/2026-11-27-fixtures` [`67218890`], and `intel/2026-11-27-plus` [`a82d5d5f` / PR `#1310`].)*

### 2.2 Key `Beexly/agent-bus/outbox/from-motif/` Handoffs (Dec 1 - Dec 6, 2026)

1. **`GAMEDAY-ADDENDUM-2026-12-06.md` (Dec 6, 10:26 CT):**
   - **Purdy resolved STARTS:** Missed Friday charter for birth of 2nd child, flew Saturday, questionable tag removed Saturday night, ankle cleared (`SF` moved to `-7.5` at DK). Mac Jones Q (ankle), Kurtis Rourke QB3.
   - **Dec 5 Ch87 verified signals (`dcd8ab3`):** Jadarian Price (`SEA`) torn ACL out for season -> Zach Charbonnet ~20 touches/game (note: verify `DAL @ SEA` RB room cleanly on Monday); severe weather (`JAX@CHI` 47.5->43.5 rain/25-35 mph gusts, `CIN@CLE` 40.5 w/ 30-40+ mph gusts, `WAS@TEN` severe storms/lightning, Denver snow minor); Saquon Barkley 5/9 healthy games compromised by early exits; Perine design carry share 18%->45% vs Chase Brown 76%->46%; Judkins 61%->44% since Sampson return; Hampton consolidates (Vidal out); Dobbins waived in DEN.
   - **Bookkeeping:** Notes `PR #1381` merged at 10:18 CT (`48a56f292`, head `177174fcd`), deploy verification pending.
2. **`RECORD-BOOST-PACK-2026-12-06.md` (Dec 6, 2026) & Ledger Cross-Check:**
   Verified directly against `apps/web/lib/ledger/verified-ledger.json` (`generatedAt: 2026-12-03T06:11:06.933Z`) and `apps/web/lib/ledger/public-record.ts`:
   - **SEALED Official Member Record:** **`38-13-1, +22.85u`** (`52` settled plays; flat-1u `-110` equivalent `+21.55u`, `1.06x` weighted multiplier). Calibration gate is **`52/200` CLV-backed settled plays (`unlocked: false`, `winRate: null`)** -- **NO win-rate `%` may appear on public surfaces**. Pre-kickoff commitments: **`3,300` fully verified** (`3,781` receipts, `3,766` hash-verified, `3,315` pre-kickoff verified).
   - **AUDITED ALL-IN Record:** **`47-19-1, +24.92u`** (`71.2%` internal Nov 2 / Nov 25 ruling snapshot including route-gated props). Allowed only with explicit `"all-in"` framing alongside sealed `38-13-1`, NEVER merged into one number and NEVER displaying public `%`.
   - **NON-LIVE PRE-KICKOFF REPLAY (post-PR #1381 math, labeled `"pre-kickoff replay / non-live"`):** `221-163-2, +37.29u flat` (`386` approved plays); core game lines `42-16-1, 72.4%, +22.40u`; game/1H/team totals `55-23-1, 70.5%, +27.14u`; spreads `21-6-1, 77.8%, +13.27u`; NFL 10-season top-5% conviction `84.2%`.
   - **VOID FOREVER (BANNED):** **`62-23-1`** (voided Nov 5 batch) and **`79-46-0`** (`+81.47u`, retired snapshot). Never cite anywhere.
3. **`SIRIUSXM-CH87-2026-12-05.md` & `SIRIUSXM-CH87-CATCHUP-2026-11-29_to_2026-12-04.md`:**
   - Documents all 7 branches (`d2f1005`..`dcd8ab3`), show coverage, and standing **`hermes-agy-bridge` unreachable** gap from Motif VM (notes pushed via `Beexly/agent-bus` only).
   - Key catch-up signals (`Nov 29-Dec 4`): Tyler Shough out (AC joint) -> Spencer Rattler; Jaguars depleted (Parker Washington, Bhayshul Tuten, Brenton Strange out -> Josh Cameron / Jakobi Meyers); Deshaun Watson ACL + tibial plateau out for season -> Shedeur Sanders audition; Blake Corum > Kyren Williams (turf toe); Kenneth Walker cleared; Broncos Dobbins waived / RJ Harvey designated for return; **Dallas defense to attack (`Sam Darnold` QB10/top-12 vs DAL -- directly relevant to MNF `DAL @ SEA`)**; Malik Washington torn ACL -> Greg Dulcich.
   - Catch-up extraction gaps still owed: Nov 29 full inventory; Nov 30 remaining shows; Dec 1 three episodes; Dec 3 five episodes; Dec 4 all nine episodes.
4. **`HERMES-MEMORY-UMA-FIX-2026-12-04.md` (Dec 4, 18:50 CT):**
   - Action for Hermes on Windows (`C:\tools\kv_horizon\engine\memory_uma.py`) BEFORE running `v4_noise_floor.py`:
     1. Fix `KV_DTYPE_BYTES["q8_0"]` from `1` to `34 / 32 = 1.0625` (32 int8 values + 2-byte fp16 scale).
     2. Pass `n_ubatch` into `swa_allocation_tokens(n_swa_tokens, n_ubatch)` instead of `0`.
   - Neon `kv-horizon-bench` had all 4 experiment manifests (`4ae1f4ab...`, `2a83f8d9...`, `b9be36f3...`, `35f8b743...`) with `fold_audit_events` at 0 rows pending 30-fold flush / 1,000-fold gate.
5. **Other Dec 2-4 `agent-bus` Context:**
   - `AGY-HANDOFF-W13-JEV-PREP-2026-12-04.md` (implemented in open PR `#1359`), `EPISTEMIC-GATE-RULING-2026-12-03.md`, `API-KEYS-AND-W14-PROTOTYPE-2026-12-03.md`, `PUKA-AND-WEEK14-NOTES-2026-12-03.md`, plus Antigravity Dec 3-4 outbox receipts (`2026-12-04-pr1361-main-ci-ev-nba-cup-and-cli-support.md`).

### 2.3 Pending Windows Single-Writer Trainer (`brain/mind.jsonl`) Steps

- `brain/mind.jsonl` is **not** present on the Linux devbox (owned exclusively by the single-writer Windows trainer per `AGENTS.md` Section 1).
- Currently on `origin/main` and `HEAD`: `brain/feeds/` contains dated folders `2026-11-29`, `2026-12-02` (18 JSONL feeds), `2026-12-03` (6 JSONL feeds), and `2026-12-04` (4 JSONL feeds).
- **`brain/feeds/2026-12-05/` is NOT on `main` or `PR #1382`** (only exists in superseded PR `#1368`: `confidence_tier_empirical_calibration_2026_12_05.jsonl`), and NONE of the 7 `intel/siriusxm-ch87-*` digests (`2026-11-29`..`2026-12-05`) have been merged to `main` or passed through `python brain/feeds/append_day_feed.py --date <YYYY-MM-DD> --dirs docs/data-sources/research/<YYYY-MM-DD>/siriusxm-ch87`.
- **Catchup requirement:** Merge/cherry-pick all 7 `intel/siriusxm-ch87-*` branches (docs + engine JSONs, moving/protecting pre-kickoff proprietary files if needed), run `append_day_feed.py` for `2026-11-29`..`2026-12-06` (`docs/engine/research/2026-12-06` too), and ingest all `2026-11-29`..`2026-12-06` feeds into `brain/mind.jsonl` on the Windows trainer host.

---

## 3. GitHub Workflows, Security, and Live Production State

### 3.1 Complete `.github/workflows/` Audit (21 Workflows)

#### Active Scheduled Cron Workflows (`5` Workflows -- ~125+ Ubuntu Jobs/Day)

| Workflow File | Active Cron Schedule (UTC) | Est. Runs/Day | Neon Sleep Window (`08:30-12:30 UTC`) Safe? |
|---|---|---|---|
| `.github/workflows/ev-live-snapshot-publisher.yml` | `*/12 16-23,0-5 * * *` and `0 13-15,6-7 * * *` | ~75/day | YES (`08:00-12:59 UTC` excluded) |
| `.github/workflows/nba-pinnacle-487-paper-loop.yml` | `*/10 22-23,0-4 * * *` and `25 7 * * *` | ~43/day | YES (`08:00-12:59 UTC` excluded) |
| `.github/workflows/nfl-nba-hands-off-automation.yml` | `0 13 * * *`, `0 14 * * *`, `0 16 * * *`, `0 20 * * 5`, `0 22 * * 1,4`, `30 22 * * *` | 4-5/day | YES (`08:30-12:30 UTC` excluded) |
| `.github/workflows/nba-daily-slate-refresh.yml` | `0 14,18,22,2 * * *` | 4/day | YES |
| `.github/workflows/self-site-security-audit.yml` | `0 14 * * 1` | 1/week | YES |

#### Paused / Commented-Out Scheduled Workflows (`9` Workflows)

| Workflow File | Commented Schedule | Notes |
|---|---|---|
| `.github/workflows/gse-connected-5stage-gameday-orchestrator.yml` | `# schedule:` with 9 commented crons (`15 * * 2`, `21 * * 3,4,5`, `35 16 * * 0`, `40 19 * * 0`, `50 23 * * 0,1,4`, `30 19 * * 0`, `35 22 * * 0`, `15 2 * * 1,2,5`, `0 4 * * *`) | `workflow_dispatch` active; hardcoded week `'12'` bug fixed to dynamic week in `554316919` (`PR #1382`). |
| `.github/workflows/external-cron.yml` | `# schedule:` with 6 commented hourly/multi-hour crons | `workflow_dispatch` only. |
| `.github/workflows/daily-smoke.yml` | `# schedule:` (`30 13 * * *`, `30 8 * * *`) | `workflow_dispatch` only (note `30 8 * * *` would sit on the 08:30 UTC sleep boundary if uncommented). |
| `.github/workflows/gse-nightly-self-learning.yml` | `# schedule:` (`0 6 * * *`) | `workflow_dispatch` only. |
| `.github/workflows/gse-site-wide-autonomous-fabric.yml` | `# schedule:` (`12 0,4,13,17,21 * * *`) | `workflow_dispatch` only. |
| `.github/workflows/gse-security-and-dns-guard.yml` | `# schedule:` (`0 9 * * 1`) | **WARNING:** `09:00 UTC` falls inside `08:30-12:30 UTC` Neon sleep window; shift to `13:00+ UTC` if re-enabled. |
| `.github/workflows/external-watchdog.yml` | `# schedule:` (`*/30 * * * *`) | `workflow_dispatch` only. |
| `.github/workflows/weekly-comparison.yml` | `# schedule:` (`0 13 * * 1`) | `workflow_dispatch` only. |
| `.github/workflows/codeql.yml` | `# schedule:` (`0 6 * * 1`) | Runs on `push` / `pull_request` only. |

#### Event / Manual Workflows Without Schedules (`7` Workflows)
`ci.yml`, `epistemic_gate.yml`, `fable-evidence.yml`, `neon-migrate-deploy.yml`, `neon_workflow.yml`, `nova-convergence-inventory.yml`, `python-tests.yml`.

*(Additionally, `vercel.json` configures `19` Vercel crons, all scheduled across `0-7, 13-23 UTC` and explicitly excluding `08:00-12:59 UTC` to protect the Neon sleep window.)*

### 3.2 CRITICAL SECURITY FINDING: Public Repo & Member Artifact Exposure

- **Finding:** `gh repo view Beexly/Sports --json nameWithOwner,isPrivate,visibility` returns:
  `{"defaultBranchRef":{"name":"main"},"isPrivate":false,"nameWithOwner":"Beexly/Sports","visibility":"PUBLIC"}`.
- **Policy Violation:** Directly violates `AGENTS.md` Section 1 (`Beexly/Sports stays strictly PRIVATE`).
- **Member Pick Leak:** Pre-kickoff proprietary pick outputs, unsalted Merkle `canonicalPayload` strings (`GAME|MARKET|SELECTION|LINE|ODDS|GRADE|KICKOFF`), and member 360 bundles are currently committed to public git in:
  - `data/published/`: `active_member_360_bundle.json`, `active_sniper_card.json`, `active_member_delivery_manifest.json`, `stage0_truth_active.json`
  - `data/engine/`: `sniper_merkle_commitment_latest.json`, `week13_sunday_calibrated_sniper_card_2026_12_06.json`, `week13_sunday_merkle_commitment_2026_12_06.json`, `week13_sunday_snf_mnf_5stage_jev_2026_12_06.json`, `week13_tnf_calibrated_sniper_card_2026_12_03.json`, plus Week 8-12 dossiers/cards.
- **Required Pre-Flip Sequence (Do NOT Flip Visibility Blindly):**
  1. **Move Member Pick JSONs to Private Storage + Salt Merkle Payloads:** Stop committing `data/published/*` and `data/engine/week*` member card/bundle JSONs into git; write/read them via private Neon DB or private Cloudflare R2 bucket, and salt `canonicalPayload` inside Merkle commitments (`SHA-256(salt || canonicalPayload)`) so plaintext picks never hit git history.
  2. **Pause or Migrate the 5 Active GitHub Actions Cron Workflows:** At `125+` jobs/day (`3,800+/mo`), flipping private with these 5 crons active will burn through GitHub's `3,000` Linux minutes/mo free private-repo cap in days. Migrate them to Cloudflare Workers/Workflows (`$5/mo` Workers Paid plan) + Google Cloud Run Jobs (`$0` free/credit tiers) first.
  3. **Verify Vercel Private Repo Access:** Confirm Vercel Git integration builds `Beexly/Sports` cleanly once private under team/author `Beexly`.
  4. **1-Command Remediation (Awaiting Garrett's Approval):**
     ```bash
     gh repo edit Beexly/Sports --visibility private --accept-visibility-change-consequences
     ```

### 3.3 Live Production State (`https://www.galaxysportsedge.com` at `2026-12-07T00:53-00:56Z`)

| Endpoint | HTTP | Live Status & Exact Payload Fields |
|---|---|---|
| `/api/health` | `200` | `ok: true`, `status: "healthy"`, `strict: false`, `detail: "public"`, `deployment.sha: "b656a3b7fd5c5c0a07a44a8e723f9388de4abdf8"` (PR `#1383`), all 6 capabilities healthy (`database`, `ingestion`, `settlement`, `nflverse-reports`, `checkout`, `revenue-checkout`). |
| `/api/picks` | `503` | `{"error":"Public picks is disabled by feature gate.","bootstrapMode":false,"reason":"feature_gate"}` (fail-closed as required). |
| `/api/ev` | `200` | `unlocked: false`, `source: "neon_live"`, `generatedAt: "2026-12-07T00:42:14.358205+00:00"`, `counts: {by_sport: {NFL: 0, NBA: 1, NHL: 1, CFB: 0}, total_edges: 2, sharp_vs_soft: 2, cross_book_gaps: 0, correlated_slips: 0}`. |
| `/api/ops/public-surface-truth` | `200` | `deployment.sha: "b656a3b7fd5c5c0a07a44a8e723f9388de4abdf8"`; gates: `statsPublic: true`, `contestsPublic: false`, `canExposePublicPicks: false`, `isBootstrapMode: false`, `canExposePerformanceStats: false`, `envPerformanceStatsEnabled: true`, `forceNoBetIfStale: true`, `minSettledPicksForLearning: 100`, `calibrationPublished: false`; `oddsInserting`: `ageMinutes: 8` (`2026-12-07T00:48:04.092Z`, `withinRefreshSla: true`, `THE_ODDS_API_KEY` credits `remaining: 20 / used: 480`, `paceOk: false`, `rundownKeyPresent: true`, `espnPublicTertiary: true`); `confidenceTail`: `floor: 80, n: 229, wins: 125, winRate: 0.5459, claimedRate: 0.8648, brier: 0.3433, verdict: "overconfident"`; `oddsLineArchiveFreshness.verdict: "healthy"` (`8m` old, `514` recent rows). |
| `/api/proof/ledger` | `200` | `ledger.published: true`, `seasons: []`, `calibration: null` (honest empty state until 200 CLV-backed chain threshold; `/api/proof/receipts` returns verified settled receipts). |

---

## 4. SNF `HOU @ PIT` Forensic Lessons and Monday Morning 10-Minute Operator Runbook

### 4.1 Why the CLI Agent and Antigravity Diverged on SNF `HOU @ PIT`

1. **DraftKings WAF `HTTP 403` on Cloud vs Home IP:**
   - Live probe from this Linux VM confirms `https://sportsbook-nash.draftkings.com/api/sportscontent/dkusnj/v1/leagues/88808` returns **`HTTP/2 403` (`server: AkamaiGHost`)**, whereas Garrett's residential/Windows IP receives `HTTP 200`.
   - Meanwhile, **`https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/matchups` (`server: cloudflare`)** and **`api.underdogfantasy.com/v2/over_under_lines`** return **`HTTP 200`** from both cloud and home IPs.
   - Cloud/CLI runs either failed DK 360 calls or fell back to Pinnacle/Underdog (`live_sharp_pickem_scanner.py:689`), while Antigravity/home-IP runs scraped DK Nash directly without comparing Pinnacle Arcadia sharp lines.

2. **Stale Week 10 Parquet Bypass in `_overlay_live_espn_recent_gamelogs` (`Montgomery U 9.5` & `MHJ` Stale Snaps):**
   - Verified in DuckDB: `data/nflverse/stats_player_week_2026.parquet` (`10,446` rows) and `data/nflverse/snap_counts_2026.parquet` (`14,004` rows) both cap at **`max_week = 10`**.
   - In `scripts/ops/run_week13_gameday_all_hands_5stage.py:1194-1234`, `_overlay_live_espn_recent_gamelogs` only queries ESPN's Week 12 scoreboard to check whether events exist, then returns **`overlay_max_wk = 12`**, satisfying Gate R1 (`check_data_freshness`) **without actually fetching any Week 11-12 player stats or snap counts**! Its only log mutation (`lines 1228-1233`) zeros out `RB` rows with `formL4 == 0.0 and snapPct <= 10.0`.
   - **`David Montgomery` (`HOU` RB -> `Montgomery rec_yds U 9.5` divergence):** In `stats_player_week_2026.parquet`, Montgomery played only Weeks 1-5 (`w1: 20 car / 60 rush / 3 rec / 19 rec_yds`, `w2: 6 / 10 / 2 / 14`, `w3: 11 / 33 / 2 / 15`, `w4: 10 / 24 / 0 / 19`, `w5: 5 / 11 / 0 / 0`) and missed Weeks 6-10 (`l4_floor = 7` had 0 rows). With Weeks 11-12 un-overlaid, pool/model projections collapsed (`proj: 7.0, median: 5.9, floor: 2.8` in `active-dk-nfl-pool.json`) against Pinnacle's live `David Montgomery rec_yds 9.5 (-110/-110)` (and `rush_yds 40.5`), generating an artificial `UNDER 9.5` divergence.
   - **`Marvin Harrison Jr.` (`MHJ`, `HOU` WR -> stale snaps mismatch):** Traded from `ARI` (W1-4: `79%, 74%, 77%, 65%` snaps) to `HOU` (W6: `19%` / `34 yds`, W7: `21%` / `6 yds`, W9: `46%` / `20 yds` in Week 10 parquet), while `active-dk-nfl-pool.json` carried `snapPct: 68.0`, `status: Q`, `formL4: 16.3`, `proj: 4.5`. Because `_overlay_live_espn_recent_gamelogs` never refreshed Week 11-12 gamelogs or snaps, the CLI and Antigravity evaluated mismatched snap denominators (`46%` W9 parquet vs `68%` pool vs real W11-12 role) across Gate R4 (`42%` WR floor) and Stage 4 target shares.

3. **Naive `Median(Pass) + Median(Rush)` Combo Math on `C.J. Stroud` `235.5`:**
   - Live Pinnacle SNF props price `C.J. Stroud` at `pass_yds 220.5 (-115/-105)` and `rush_yds 12.5 (-103/-117)` (naive sum of medians = `233.0` vs DK/Underdog combo line `235.5`).
   - Adding marginal medians violates quantile non-additivity (`Q_0.5(X + Y) != Q_0.5(X) + Q_0.5(Y)`): QB rushing yards (`qb_rush_v`) are heavily right-skewed (`mean > median` from scramble tails) and correlated with pass volume/script. `run_week13_gameday_all_hands_5stage.py:1369` properly evaluates the joint Monte Carlo vector `pass_rush_yds = tm_pass_yds + qb_rush_v`, whereas external/CLI marginal addition (`Median(Pass) + Median(Rush)`) mispriced Stroud `235.5`.

4. **Banned `1Q` and `Pass Att` Market Leakage:**
   - `AGENTS.md` Section 3 Stage 5 bans `1Q` periods and `Pass Att` until multi-week OOS proof.
   - Yet `run_week13_gameday_all_hands_5stage.py:1777-1786` contains `# Allow Team Total / Halves / 1Q under stricter bounds`, overriding line 1768 (`fam not in period_fams`) and admitting **4 banned `1Q` plays** onto `week13_sunday_calibrated_sniper_card_2026_12_06.json` and `active_sniper_card.json` (`CIN@CLE 1Q_TOTAL`, `WAS@TEN 1Q_TOTAL`, `JAX@CHI 1Q_TOTAL`, `PHI@ARI 1Q_TEAM_TOTAL`).
   - Meanwhile `prop_stat_map:1608` and `personal_360_board["qb_props"]:2899` kept `Pass Attempts` active (`Purdy UNDER 30.5`, `Goff UNDER 31.5`).

5. **`DAL 1H +3.5` vs Pinnacle `+4.0` Miss:**
   - Verified live on Pinnacle Arcadia (`matchupId: 1640935540`, `DAL @ SEA`): `period=1` (`1H Spread`) prices **`DAL +4.0 (-104) / SEA -4.0 (-108)`** while `DAL +3.5` pays **`+109`** (`SEA -3.5 -124`).
   - Anchoring solely to DK's `+3.5` misses a half-point across the key number `4` (and `>= 13` cents of value) compared to Pinnacle's `period=1` market.

6. **`<= 1 Play Per Game` Enforcement Mismatch Across Output Surfaces:**
   - `run_week13_gameday_all_hands_5stage.py:2784` enforces `used_games` (`<= 1` play per game) ONLY on `sniper_items` (`max 7`).
   - `stage5_dk_360.qualifying_top` (`lines 2753-2755`) and `personal_360_board` (`lines 2853-2923`) still printed up to 3 `PLAY` labels per game (`HOU@PIT`: `Total OVER 36.5`, `PIT +2.5`, `Roman Wilson OVER 1.5`; `DAL@SEA`: `DAL +7.0`, `Emanuel Wilson OVER 19.5`, `Tory Horton OVER 2.5`) plus 4 `SGP` constructions -- even though `Roman Wilson` has `snapPct: 10.0` and `Emanuel Wilson` has `snapPct: 0.0` in `active-dk-nfl-pool.json`!

*(Additional `PR #1382` audit defects to close before any Week 14 run: `week13_sunday_snf_mnf_5stage_jev_2026_12_06.json` still has `wx.source="blueprint_fallback"` (`54.0F / 7.0 mph`) on `HOU@PIT`, `DAL@SEA`, and `PHI@ARI`; `simulate_matchup_pbp` receives `[], []` empty injury lists at lines `2364-2365`; and `stage4_conformal_and_conservation` logs `active_calibrator: pure_coach_first_zero_market_blend` with `skill: -0.0301, brier: 0.2296`.)*

---

### 4.2 Monday Morning 10-Minute Operator Runbook (`DAL @ SEA` + Repo Cleanup + Trainer Catchup)

**Minute 0 - 3: MNF `DAL @ SEA` Clean Execution (Zero WAF Failure, Real Sharp Anchors)**
1. Run `python scripts/ops/live_sharp_pickem_scanner.py --sport NFL` (uses unblocked Pinnacle Arcadia `889` + Underdog v2 `HTTP 200`; immune to DK WAF `403`).
2. Verify MNF `DAL @ SEA` Pinnacle lines (`matchupId: 1640935540`): full-game `DAL +7.0 (-111) / Total 51.5`, 1H `DAL +4.0 (-104)` (never settle for `+3.5` when Pinnacle offers `+4.0`).
3. Verify T-90m ESPN inactives (`Cooper Kupp`, `Jadarian Price`, `Jake Ferguson`), SEA outdoor Open-Meteo weather (never `blueprint_fallback`), Gate R4 snap floor (blocks `Emanuel Wilson` `snapPct=0.0`), `1Q`/`Pass Att` ban, and `<= 1` play/game across ALL surfaces.
4. Run `python scripts/ops/sync_sharp_dfs_projections.py` to refresh `active-dk-nfl-pool.json` from live Pinnacle + Underdog + ESPN inactives.

**Minute 3 - 6: Fix & Merge `PR #1382`, Critical Fixes `#1314` / `#1259`, and Queue Cleanup**
1. On `feat/week13-gameday-all-hands-5stage-2026-12-06` (`#1382`):
   - Remove the `1Q` override (`run_week13_gameday_all_hands_5stage.py:1777-1786`) and remove `Pass Attempts` from `prop_stat_map` (`line 1608`).
   - Implement real ESPN Week 11-12 player gamelog/snap overlay in `_overlay_live_espn_recent_gamelogs`, pass real injury lists into `simulate_matchup_pbp`, add DK Nash 403 fail-soft fallback, clear Codacy's 10 issues, and patch Beta Defect #3 (`plan_38ybjdK4BU88I` -> `PRO`, not `ELITE`).
   - Strip pre-kickoff member pick JSONs (`data/published/active_sniper_card.json`, `data/engine/week13_sunday_*`) from git or move to private Neon/R2 before merge.
   - Run pre-push gates (`node scripts/trust-gate.mjs`, `node apps/mobile/scripts/lint-rules.js`, `python scripts/guardrails/connected-workflow-dossier-guard.py`, `npm run guardrails`, unit tests) and **merge `#1382`**.
2. Rebase and **merge `#1314`** (`CANONICAL_MODEL_VERSION` `v5.3.0 -> v5.3.1`) and **`#1259`** (`crypto.randomUUID()` lease IDs).
3. Merge **`#1379`** (`/pricing` FIELD polish), rebase & merge **`#1377`** (`/packages` FIELD + `DESIGN.md`), merge **`#1359`** (`verify-ledger.ts` `38-13-1` pin), then rebase & merge **`#1322`**, **`#1323`**, **`#1264`**.
4. Close the `26` `SUPERSEDED - CLOSE` PRs and park/close the `69` `PARK / ARCHIVE` PRs (clearing the `104 -> 0` queue).

**Minute 6 - 8: Cron Migration + Private Repo Switch (Security Remediation)**
1. Confirm zero un-salted member pick payloads or `data/published/*` secrets remain tracked on `main` (salt Merkle leaves: `SHA-256(salt || canonicalPayload)`).
2. Pause/disable the `schedule:` triggers on the **5 active GitHub Actions cron workflows** (`ev-live-snapshot-publisher.yml`, `nba-pinnacle-487-paper-loop.yml`, `nba-daily-slate-refresh.yml`, `nfl-nba-hands-off-automation.yml`, `self-site-security-audit.yml`) and move them to Cloudflare Workers/Workflows (`$5/mo` plan) + Cloud Run Jobs so private Actions quota (`3,000` min/mo) is protected.
3. Verify Vercel private Git integration, then execute with Garrett's sign-off:
   ```bash
   gh repo edit Beexly/Sports --visibility private --accept-visibility-change-consequences
   ```
4. Verify live deploy on `https://www.galaxysportsedge.com/api/health`, `/api/ops/public-surface-truth`, and `/api/ev`.

**Minute 8 - 10: Windows Single-Writer Trainer Catchup, Hermes UMA Fix & Worktree Hygiene**
1. On Windows (`C:\Users\Garrett\Sports`), confirm any local changes on `feat/hermes-research-wiring-2026-11-11` (`5d846d8a0`) are clean/pushed, then `git checkout main && git pull --ff-only origin main`.
2. Pull/cherry-pick the 7 `intel/siriusxm-ch87-2026-11-29`..`2026-12-05` branches (`d2f1005`..`dcd8ab3`), run `python brain/feeds/append_day_feed.py --date <YYYY-MM-DD> --dirs ...` for `2026-11-29` through `2026-12-06`, and run the single-writer Windows trainer to ingest all pending feeds into `brain/mind.jsonl`.
3. Apply `HERMES-MEMORY-UMA-FIX-2026-12-04.md` in `C:\tools\kv_horizon\engine\memory_uma.py` (`KV_DTYPE_BYTES["q8_0"] = 1.0625`, pass `n_ubatch` into `swa_allocation_tokens`) before the UMA sizing sweep (`v4_noise_floor.py`).
4. Repoint the 3 stale Windows Scheduled Tasks (`GSE-Foundry-ShardA-4to7-Worker`, `GSE-Master-Connector-Control-Plane`, `GSE-SiteWide-Autonomous-Fabric`) off `overnight-goal-2026-11-21` (`b2b7b4c04`) onto clean `main`, and prune unlocked obsolete git worktrees (`26 -> 3`).
