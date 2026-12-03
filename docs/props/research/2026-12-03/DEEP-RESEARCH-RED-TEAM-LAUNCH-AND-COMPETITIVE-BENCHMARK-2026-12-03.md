# Galaxy Sports Edge: Deep-Research, Red-Team Audit & Launch Readiness Benchmark (2026-12-03)

**Status:** Launch Engineering Ready on PR #1319 | **Primary Mission:** Ship `https://www.galaxysportsedge.com` live with verified packs, clean checkout entitlements, Week 13 TNF (`KC @ LA`) readiness, and disciplined post-launch expansion.

---

## 1. Executive Summary

- **Firecrawl v1 Shutdown Audit (Dec 10, 2026 15:00 UTC Cutoff): SAFE.** All active production code on `origin/main` (migrated in `2bb9d1410`), PR `#1319`, PR `#1327`, Hermes web/browser providers (`plugins/web/firecrawl/provider.py`, `plugins/browser/firecrawl/provider.py`, `doctor_live.py`), Gemini MCP `settings.json`, and `firecrawl-cli@1.25.3` already target Firecrawl `v2`. Zero `/v1/` endpoints remain on active branches (only an unmerged local Nov 11 file `intelligence/keel/src/lib/hunt-fn.ts` on another branch references `/v1/scrape`). Host operators (Motif/Muse) should run a single double-check on any external host crons before Dec 10.
- **CI & Branch Unblock Posture:**
  - `PR #1326` squash-merged to `main` (`ecdb0a0ab`) and closed superseded PRs `#1315`, `#1316`, `#1317`, `#1320`.
  - `PR #1327` (`fix/epistemic-gate-106-green-2026-12-03`, `c6b3f8a4a1addebbfe416e8fccf58eaf25beb201`) re-homed our 106/106 `epistemic-gate` fixes cleanly onto `ecdb0a0ab` with 40+ CI/guardrail checks green. (Note: `Test, type-check, lint, Prisma` exited `134` at `@sports/worker-pick-generation` on both `main @ ecdb0a0ab` run `47180712683` and `#1327` run `47183104823` -- flagged for Motif/Muse.)
  - `PR #1319` (`feat/antigravity-overnight-deep-extraction-2026-12-02`) merged `origin/main` (`ecdb0a0ab`), resolved all 4 conflicts cleanly, passed `connected-workflow-dossier-guard`, and ships 16 surgical revenue/entitlement/promo/Week-13 fixes plus Week 13 TNF visual + social readiness.
- **Live Storefront Reality (`https://www.galaxysportsedge.com`, probed 2026-12-03):**
  - Core storefront and health routes (`/`, `/packages`, `/pricing`, `/picks`, `/ev`, `/record`, `/api/health`) return `HTTP 200` (`database: ok`, `ingestion: ok`, `settlement: healthy`).
  - All 6 Whop plan checkout URLs are reachable (`HTTP 307` on direct Whop routes); `$39/mo` Pro Founding (`CHECKOUT_PRO`, `plan_38ybjdK4BU88I`), `$0` Free Whop War Room (`plan_vrJX4trKVp9Qs`), and `$149` Rest-of-Season (`plan_uQBNjfb1VOsWu`) are live now.
  - `CHECKOUT_TNF` and `CHECKOUT_SUN_CB` currently return `303 -> /packages?checkout=closed` cleanly by fail-closed env design until founder release (`GO`) after `#1319` deploys.
  - TNF `KC @ LA` 5-stage evaluation (`data/engine/tnf_kc_la_w13_5stage_jev_360_2026_12_03.json`) and 14/14 Option B-Pro v3 visual cards + 98 social drafts (`reports/redline-briefings/week13-option-b-v2/`) are already built, while `receipts_held: true` / `publishAllowed: false` remains strictly held pending founder release.

---

## 2. Live Production & Codebase Red-Team Audit (2026-12-03)

### 2A. Fixed on PR #1319

| Severity | Finding | Exact Fix Applied | File(s) |
|---|---|---|---|
| Critical | `$9/$19` TNF `primetime-showdown-pack` buyers could not unlock `/picks` despite paying | Added `primetime-showdown-pack` ledger check on `/picks` while preserving S1-S7 anti-escalation guard | `apps/web/app/picks/page.tsx`, `apps/web/lib/packages/purchase-ledger.ts` |
| Critical | `$29` Props/SGP (`plan_LPIZ56mbxu2sX` / `prod_kmm8wSrtDyoaZ`) mis-mapped to `sunday-full-slate-pack` | Mapped to `sgp-correlation-basket` matching canonical `whop-live-catalog.json` | `apps/web/lib/integrations/whop-v1-entitlements.ts` |
| Critical | `/board` and `/api/board` dropped `session.user.email` in `getUserEntitlements`, breaking Whop guest email matching | Passed `session.user.email` as second argument | `apps/web/app/board/page.tsx`, `apps/web/app/api/board/route.ts` |
| Critical | `verifyWhopMembership()` used invalid `?account_id=` param and lacked `pay_...` receipt lookup | Fixed `?company_id=biz_jzvuDvevsatKWi` and added `/api/v1/payments/{id}` verification | `apps/web/lib/integrations/whop.ts` |
| High | Entitlement reconcile cron ignored `whopSummary.errors` in top-level `ok` boolean | Updated `ok: summary.errors === 0 && (whopSummary?.errors ?? 0) === 0` | `apps/web/app/api/cron/reconcile-entitlements/route.ts` |
| High | `lineup-doctor` omitted valid Sunday/Season/Pro pack slugs from `DFS_PACK_SLUGS` | Added `sunday-full-slate-pack`, `season-membership`, `global-multisport-pro` | `apps/web/app/api/dfs/lineup-doctor/route.ts` |
| High | Homepage storefront (`redline-world.tsx`) falsely claimed `SHARP20` discount on `$39` Credit-Back Sunday Slate (`excludeCreditBackSkus: true`) | Removed false `(SHARP20 -> $31.20)` claim and replaced hardcoded Week 12 / CAR @ TB deck copy with `ACTIVE_SLATE_META` | `apps/web/components/redline/redline-world.tsx` |
| High | `/api/ev` loaded only `stage0_truth_s2026_w12.json`, missing Week 13 IR exclusions (`Puka Nacua`, `Davante Adams`) | Prepended `stage0_truth_s2026_w13.json` ahead of `w12` and traced `w13` in Vercel bundle config | `apps/web/app/api/ev/route.ts`, `apps/web/next.config.mjs` |
| High | Stale Week 12 copy across API/OG tags (`Week 12 Injury & Snap Watch`, `MNF CAR @ TB`, `?v=20261125-w12`) | Updated to Week 13 / live dynamic copy (`${slate.tnfMatchup}`, `?v=20261203-w13`) | `apps/web/app/api/email-capture/route.ts`, `apps/web/app/api/storefront/thursday-conversion-pack/route.ts`, `apps/web/app/ev/page.tsx`, `apps/web/lib/conversion/page-social-metadata.ts` |
| Medium | `/pricing` urgent bar used raw `<a>` tags without PostHog checkout telemetry | Upgraded default urgent bar CTAs to `TrackedCheckoutLink` (`surface="pricing_urgent_bar"`) | `apps/web/app/pricing/page.tsx` |
| Medium | `/promotions` passed `surface="pricing"` to `TonightPrimetimeFastDoors` (misattributed funnel events) | Extended union type and switched to `surface="promotions"` | `apps/web/components/conversion/TonightPrimetimeFastDoors.tsx`, `apps/web/app/promotions/page.tsx` |
| Medium | Customer unlock viewer had two copy typos (`ourplayable`, `correlationvig`) and hardcoded `Week 12` header | Fixed spacing typos and changed heading to `Active Slate Coach Writeups` | `apps/web/components/packages/package-success-unlock-viewer.tsx` |
| Medium | `week13-option-b-v2/social_manifest.json` per-game `publish_gate` disagreed with top-level gate | Aligned all 14 game gates to top-level while strictly keeping `receipts_held: true` | `reports/redline-briefings/week13-option-b-v2/social_manifest.json` |
| Test Fix | `sitemap-and-seo-coverage.test.ts` pinned old Week 12 Thanksgiving preview routes after `sitemap.ts` moved to Week 13 | Updated 5 required preview routes to canonical Week 13 matchups | `apps/web/__tests__/sitemap-and-seo-coverage.test.ts` |

### 2B. Intentionally Preserved & Founder-Gated Actions (No Autonomous Shortcuts)

1. **S1-S7 Single-Game Non-Escalation Guard Preserved:** `apps/web/lib/packages/purchase-ledger.ts` intentionally keeps `$9/$14` single-game/holiday slugs (`primetime-showdown-pack`, `thanksgiving-5game-pack`) mapped to site-wide tier `FREE` so buying a `$9` single-game pass unlocks `/picks` (via the ledger check fixed above) without unlocking site-wide `$39/mo` multi-sport Pro (`/ev`, NBA, NHL, Sunday DFS).
2. **Held TNF `KC @ LA` Official Plays (`receipts_held: true`):** The 3 Stage-5 plays in `data/engine/tnf_kc_la_w13_5stage_jev_360_2026_12_03.json` remain unreleased until Garrett explicitly gives the release order (`GO`) and enables Vercel `CHECKOUT_TNF=1`.
3. **Whop Dashboard SKU Titles (Founder Action in Whop UI):** `plan_0hpAyNY6P0kCg` (`$9`) and `plan_YSP45q7ambsFX` (`$19`) still display `Week 12 Wed Primetime GB @ LAR` in Whop checkout copy (`whop-live-catalog.json` / Whop dashboard) and must be renamed to `Week 13 TNF KC @ LA` before promoting single-game checkout links.
4. **Week 13 Sunday (12 Games) + MNF (`DAL @ SEA`) 5-Stage & DFS Generation:** Scheduled after `#1319` merges and before opening `CHECKOUT_SUN_CB=1` (`12` Sunday games + `1` MNF game + `1` TNF game = `14` total Week 13 games per `data/nflverse/schedules_2026.csv`).
5. **Automated X Worker Route & PR #1319 `GitGuardian` False Positive:** `workers/twitter-bot` references `/api/cron/bot-outbox` (post-merge follow-up, manual X posting is ready tonight using the Copy Pack); `PR #1319`'s `GitGuardian` alert flagged a synthetic redacted example string in `docs/security/NEON-HISTORY-SCRUB-AND-ROTATION-RUNBOOK-2026-12-01.md:44` (`0` real credentials exposed).

---

## 3. Cited Competitive Pricing & Funnel Benchmarks

Publicly documented pricing across leading sports betting + DFS analytics competitors positions GSE strongly when paired with disciplined CLV proof and a low-friction free-to-paid Whop funnel:

| Platform | Public Pricing Benchmark | Core Value Hook | How GSE Competes Cleanly |
|---|---|---|---|
| OddsJam | `$199 - $499/mo` (`https://oddsjam.com/pricing`) | Real-time +EV arbitrage & multi-book line screen | Undercuts by 80%+ at `$39/mo` Pro Founding (`$31.20/mo` with `SHARP20`), focused on curated passes rather than firehose volume |
| Unabated | `$99 - $199/mo`, Concierge `$799+/mo` (`https://unabated.com/pricing`) | Pro pricing calculators, alt-line derivatives, simulator tools | Matches disciplined market-first framing while packaging ready-to-read NFL cards & visual matchup breakdowns |
| BettingPros | `$29.99/mo` Plus / `$49.99/mo` Elite (`https://www.bettingpros.com/pricing/`) | Prop Cheat Sheet, book consensus, player hit rates | Matches consumer price band while adding strict pre-kickoff pass discipline and public CLV ledger accountability |
| PropFinder | `$14.99/mo` or `$149.99/yr` (`https://propfinder.app`) | Visual prop dashboards, hit-rate streaks, matchup splits | Competes with broadcast-grade Week 13 visual cards + single-slate impulse entry (`$9/$19`) + `$39/mo` full Pro suite |
| LineStar | `$39.99/mo` (`https://www.linestarapp.com`) | DFS optimizer, ownership projections, prop tools | Parity on `$39/mo` price tier with full game + prop + SGP + DFS alignment under one roof |
| The Solver | `$37.99/mo` single / `$77.99/mo` all-sports (`https://thesolver.com`) | Contest simulation & DFS lineup solver | Parity on `$39/mo` Pro & `$79/mo` Elite tiers while bundling NFL weekly cards and public audit ledger |
| **Galaxy Sports Edge** | `$0` Free War Room / `$9-$19` Primetime / `$29-$39` Sun Credit-Back / `$39/mo` Pro (`SHARP20` eligible) / `$149` ROS | Honest `PASS` discipline, public verified record at `/record`, free top-3 `/ev` gap scanner, visual matchup cards | Clear upgrade ladder: `$0` X/War Room -> `$9/$19` impulse or `$39` Credit-Back -> `$39/mo` Pro or `$149` Rest-of-Season |

### Whop & X Conversion Playbook Benchmarks

- **Whop Marketplace Economics:** Whop standard direct card processing runs `2.7% + $0.30` per transaction (`https://whop.com/pricing/`), making a two-tier funnel (`$0` Free Whop War Room lead magnet -> `$39` Credit-Back / `$39/mo` Pro / `$149` Rest-of-Season upsell) ideal for keeping customer acquisition cost low while preserving gross margin on low-ticket (`$9-$19`) primetime packs.
- **X/Twitter Trust-First Funnel (TOFU -> MOFU -> BOFU):**
  - **TOFU (Top of Funnel):** Native `16:9` broadcast visual cards (`KC @ LA` Surprise Risk, weather, healthy cap, soft run lane, turnover luck) with zero hyped guarantees or percentage win-rate claims.
  - **MOFU (Middle of Funnel):** Direct link to live public evidence (`/record` immutable ledger and `/ev` top-3 free gap preview), inspired by transparent third-party tracking standards like Pikkit / Betstamp.
  - **BOFU (Bottom of Funnel):** Reply CTA routing only to active open checkout doors (`$0` Free Whop War Room, `$39/mo` Pro Founding with `SHARP20`, `/pricing`) -- never dead `/packages?checkout=closed` traps or invalid coupon claims.

---

## 4. GSE Calibration Moat & Clean-Room $0 Quant Stack

1. **Verified Local Quantitative Stack ($0 Infrastructure):**
   - Installed & verified in local Python 3.13 environment: `pyvinecopulib 1.0.1` (MIT D-vine copula regression for conditional prop quantiles & non-linear tail dependencies), `POT 0.9.7` (optimal transport), `duckdb`, `lightgbm`, `xgboost`, `nflreadpy`, `polars`, and `scikit-learn`.
   - Verified free data feeds: `nflverse` parquet (`CC-BY`), ESPN public API, NFL Next Gen Stats public tracking endpoints, Sleeper public API, `open-meteo` (no-key stadium weather), and vaulted `CFBD`/`CBBD` keys in `.env.local`.
2. **Open-Source Quantitative References (`clean-room study`):**
   - `zillow/quantile-forest` (`https://github.com/zillow/quantile-forest`) for non-parametric empirical CDFs and prediction intervals.
   - `tnagler/vinereg` (`https://github.com/tnagler/vinereg`) and `pyvinecopulib` for D-vine conditional quantiles across correlated NFL player markets.
   - `nflverse/nflfastR-data` (`https://github.com/nflverse/nflfastR-data/blob/master/models/model_data.R`) for canonical EPA/WP feature engineering.
   - Additional `LEARN-ONLY / BENCHMARK-ONLY` public GitHub baselines: `LeSingh1/edge-nfl`, `DevanshDaxini/Sports-EV-Bot`, `gmalbert/nfl-predictions`.
3. **Model & Feed Discipline:**
   - **LLM Inference Watchlist (`BENCHMARK-ONLY`, non-blocking for launch):** `z-ai/glm-5.4` (`$0.70` input / `$2.20` output per 1M tokens, 1.0M context, released Dec 2, 2026) and `amazon/ergo-1.0` (`$0.85` / `$2.65` per 1M tokens, 1.0M context, 1.1T total / 55B active MoE open-weight released Dec 1, 2026). Evaluated post-launch against current cheap-coding routes strictly on verified tasks.
   - **Deferred Paid Odds/Projection Feeds:** Commercial feeds (`OpticOdds`, `BettingPros Plus`) stay strictly queued until platform revenue funds them cleanly without raising burn.

---

## 5. Post-Launch Roadmap: Clean-Room Kickoff Mapped onto `Beexly/Sports`

Once PR `#1327` and PR `#1319` merge and Week 13 launches cleanly, the clean-room architecture outlined in `C:\Users\Garrett\GSE_HANDOFF\AGENT_KICKOFF_PACKAGE.md` maps directly onto existing `Beexly/Sports` workspaces (zero duplicate greenfield repo):

1. **Prop Board Surface** -> extends `apps/web/app/props/`, `apps/web/app/ev/`, and `intelligence/markets/props_model.py` backed by DuckDB + parquet staging and `pyvinecopulib` conditional quantiles.
2. **DFS Optimizer Surface** -> extends `apps/web/app/fantasy/dfs/`, `apps/web/app/api/dfs/lineup-doctor/`, and `scripts/ops/solve_showdown_dfs_milp.py`.
3. **Draft Lab Surface** -> schedules post-NFL-season under `apps/web/app/fantasy/` and `intelligence/` using clean-room continuous Sinkhorn need-curves and WAR valuation tables.
4. **Audit Ledger Surface** -> extends `apps/web/app/record/`, `packages/db`, and signed pre-kickoff receipts, keeping one source of truth across Neon Postgres and public `/record`.

---

## 6. Sources & Verification Methodology

- **Live Storefront & Whop Endpoint Probes (2026-12-03):** Verified HTTP status, redirect targets, `/api/health` payload, and HTML/checkout responses against `https://www.galaxysportsedge.com` and `whop.com/checkout/*`.
- **Competitor & Marketplace Sources:**
  - OddsJam Pricing: `https://oddsjam.com/pricing`
  - Unabated Pricing: `https://unabated.com/pricing`
  - BettingPros Pricing: `https://www.bettingpros.com/pricing/`
  - PropFinder: `https://propfinder.app`
  - LineStar: `https://www.linestarapp.com`
  - The Solver: `https://thesolver.com`
  - Whop Pricing: `https://whop.com/pricing/`
  - Zillow Quantile Regression Forests: `https://github.com/zillow/quantile-forest`
  - Vine Copula Quantile Regression (`vinereg`): `https://github.com/tnagler/vinereg`
  - nflfastR Feature Model Data: `https://github.com/nflverse/nflfastR-data/blob/master/models/model_data.R`
- **Engineering Verification:** Verified via TypeScript (`tsc --noEmit`), Vitest suites across modified storefront/entitlement/API/SEO routes, `trust-gate.mjs`, `lint:brand`, `apps/mobile/scripts/lint-rules.js`, `connected-workflow-dossier-guard.py`, and `secret-scan.mjs --all`.
