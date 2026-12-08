# GSE Systemic Failure Autopsy & Solo-Founder Autonomous Turnaround Plan

- **Date:** `2026-12-07` (`2026-12-08T04:25Z` post-MNF `DAL 10 @ SEA 36` audit)
- **Scope:** Plain-English, machine-verified diagnosis across all four pillars of Galaxy Sports Edge (`Engine & Betting`, `Backend/Frontend/CI`, `Autonomous Operating Loop`, and `Community & Revenue Funnel`), reconciling live production (`origin/main` + `www.galaxysportsedge.com`) against local workspace (`<local-repo>`, branch `feat/hermes-research-wiring-2026-11-11`).
- **Evidence Discipline:** Every URL, HTTP probe, file path, line number, CI log, cron job count, and boxscore figure below was directly verified during this session. External research references are cited inline with verified HTTP-200 or search-grounded domains.

---

## Executive Summary

Your frustration is completely backed by the data. You are carrying solo-founder pressure across a codebase that spans **260 Next.js API routes** (`apps/web/app/api/` on `origin/main`, vs `232` on local `5d846d8a0`), **19 Vercel crons** (`apps/web/vercel.json` on `origin/main`, vs `39` on local `5d846d8a0`), **21 GitHub Actions workflows** (`.github/workflows/` on `origin/main`, vs `15` on local `5d846d8a0`), and **31 local Hermes crons** (`AppData/Local/hermes/cron/jobs.json`), yet four foundational breaks caused "high intelligence" to feel indistinguishable from losing:

1. **Engine & Betting Reality:** The model pipeline allowed additive heuristic situational adjustments (`PROBABILITY_MOVEMENT_CAP = 0.12` in `master-situational-reasoning-aggregator.ts`) alongside an overly permissive Stage-5 ceiling (`max_claimed_edge: float = 0.12` in `gse-main/scripts/ops/gse_sniper_card.py` and `+0.120` devig edge bands in `active_member_360_bundle.json`) while `CALIBRATION_ADJUSTMENTS_ENABLED` defaulted to `false` (`platform-config.ts`). On Dec 7 MNF (`DAL 10 @ SEA 36` Final), `SEA Team Total Under 30.5` (`T2_SEA_TT_U30_5`, `$19.80 -> $0`) lost cleanly when Seattle rushed for `208` yards and scored `36`. Over-betting parlay combos (`3-to-5` legs) compounded small miss probabilities into a **`1-5` night** (`-$47.34`) on Dec 7, whereas simple macro scripts (`8-0` in W12-W13, and tonight's `2-leg` `SEA -2.5 + Charbonnet TD` + halftime `Darnold U`) keep winning.
2. **Backend, Frontend & CI Failure:** Nine consecutive `CI` runs on `main` failed inside Next.js `14.2.35` (`app/layout.tsx` -> `next/font/google/loader.js:112:78`, `TypeError: Cannot read properties of null (reading '1')`, stalling prod at commit `1235018c01` until commit `f336b6a7` pushed `patch-next-font-google.cjs` at `04:11Z`; subsequent **`CI` run `47984904667` completed `success`** while `Leapwork Checkout & Unlock Storefront E2E` was `skipped`). Simultaneously on live `galaxysportsedge.com` (probed `04:07Z-04:21Z`), **`/api/picks` returns `HTTP 503`** (`PUBLIC_PICKS_ENABLED=false`), **`/api/board` is stuck on `PASS_ONLY` (`zone1: []`)**, **`/api/packages/checkout?action=status` returns `checkoutEnabled: false` (`officialPlayCount: 0`)** for Single-Slate packs, **yet `/api/health` returns `200 {"ok": true, "status": "healthy"}`** because `health/route.ts` explicitly ignores gate and checkout degradation.
3. **Automation & Self-Accountability Failure:** Legacy Hermes alert jobs (`daily-sms-status`, `daily-spine-standup`, `Check CI status for open PRs`) died back on `2026-10-25` (`enabled: false`, `failure_streak: 21..350`), `gse-cost-and-reliability-guard` has failed `5` days straight (`sentinel all_ok=False`), `NBA Daily Slate Refresh` (`47967579879`) threw unhandled exceptions after tipoff, and **no single job audited `/api/picks` + checkout + live ticket grading nightly**. Meanwhile, your local Windows repo sat on a Nov 18 branch (`5d846d8a0`) while `origin/main` (`gse-main`) moved weeks ahead.
4. **Community & Sales Funnel Break:** `workers/twitter-bot/worker.mjs` is fail-closed muted (`MUTE_BOT` / `DRAFT_ONLY`) and targets **`/api/cron/bot-outbox`**, an endpoint that does **not exist** on `apps/web/app/api/cron/`. Content drafts stop at `/api/cron/generate-drafts` (`DRAFT` only), and Door-2 single-slate packs are paused until Stage-5 clears, starving new user acquisition.

---

## Pillar 1: Engine & Betting Reality (Why "More Intelligence" Lost)

### 1.1 Tonight's Empirical Verdict (`DAL 10 @ SEA 36` + NBA Finals, Dec 7, 2026)
From verified ESPN boxscores (`401873108`, `401937105`, `401937106`) and `docs/predictions/research/2026-12-07/post_mnf_dal_sea_autopsy_2026_12_07.json`:
- **Ticket Outcomes (`1-5` on 6 DK Predictions Tickets, `$67.34` staked -> `$20.00` returned, `-$47.34` net):**
  - **WON (`T4`, `$9.80 -> $20.00`):** `SEA -2.5` (`+26`) + `Zach Charbonnet Anytime TD` (`2` TDs).
  - **LOST (`T2`, `-$19.80`):** `SEA Team Total UNDER 30.5` (`actual: 36`).
  - **LOST (`T1`, `-$9.86`):** `MPJ U7.5 Reb` (`6`, HIT) + `Saddiq Bey U4.5 Reb` (`3`, HIT) + `Yaxel Lendeborg 2+ 3PM` (`0-1` 3PT, MISS).
  - **LOST (`T3`, `-$9.86`):** `Lamb O81.5` (`99`, HIT) + `Dak 23+ Comp` (`16`, MISS) + `Pickens O63.5` (`23`, MISS).
  - **LOST (`T5`, `-$13.05`):** 5-Pick Alt Combo (`U54.5` `46` HIT, `Lamb 80+` `99` HIT, `DAL +12.5` `-26` MISS, `Pickens 50+` `23` MISS, `Tory Horton O6.5` `0` targets).
  - **LOST (`T6`, `-$4.97`):** `Rudolph 1+ INT` HIT + `Darnold O6.5 Rush` (`8`, HIT) + `Dak 1+ INT` (`2`, HIT) + `Aubrey 2+ FGs` (`1/1`, MISS).
- **Halftime Bet Split (`SEA 30 - DAL 10`):**
  - User's 5-leg halftime parlay (`$10`) went **0-for-5 on legs** (`Barner 1/2 rec`, `Dak 24/31 att`, `Wilson 87/97 yds`, `Pickens 23/50 yds`, `Charbonnet 14/21 rec yds`).
  - Our engine's **halftime `Darnold UNDER` read** (`Sam Darnold` finished `10/14, 137 yds, 0 TD`) held cleanly in Seattle's clock-drain second half.

### 1.2 Why `SEA TT U30.5` Over-Penalized OL Injuries Without Respecting Pinnacle Close
- `[CODE FACT]` `packages/prediction-engine/src/nfl/master-situational-reasoning-aggregator.ts` (`line 115`: `PROBABILITY_MOVEMENT_CAP = 0.12`) and `gse-main/scripts/ops/gse_sniper_card.py` (`evaluate_sniper_candidate`, `max_claimed_edge: float = 0.12`, `min_low_ci_edge: float = 0.015`, alongside `+0.120` devig edge bands seen in `data/published/active_member_360_bundle.json`) allow wide additive divergence from Pinnacle's closing probability.
- `[QUANT FINANCE FACT]` Quantitative betting literature ([BetLumen](https://www.betlumen.com), [Pinnacle Betting Resources](https://www.pinnacle.com), Oddible AI calibration analyses) establishes two hard laws:
  1. **Closing Line Efficiency:** Pinnacle's high-limit NFL lines absorb public injury/weather news (`Lucas/Bradford OUT` per Seahawks.com) before kickoff. Claiming `> +4.0%` raw probability edge (vs the `0.12` quarantine threshold in `gse_sniper_card.py`) on a full-team total almost always signals **uncalibrated model additive stacking / overfitting** rather than missing bookmaker knowledge.
  2. **Additive Heuristic Blind Spot:** Penalizing Seattle's pass-blocking OL loss onto *total team points* under-weighted Seattle's elite ground efficiency (`208` rush yds: Charbonnet `111`, Wilson `87`, Barner `2` rush TDs) and Dallas's interior discipline collapse (`7` defensive offsides penalties). Seattle scored `36` despite Sam Darnold completing only `10/14` for `137` yards.
- `[CODE FACT]` `packages/prediction-engine/src/platform-config.ts` (`lines 103, 128`) keeps `CALIBRATION_ADJUSTMENTS_ENABLED` defaulted to `false` (identity passthrough), meaning live isotonic calibration is off unless explicitly enabled and audited.

### 1.3 Mandatory Pillar 1 Guardrails (Effective Immediately)
1. **Pinnacle `>4.0%` Sanity Cap / Auto-Quarantine:** Tighten `gse_sniper_card.py` `max_claimed_edge` from `0.12` down to **`0.04` (`+4.0%`)** so any NFL side, total, or team total claiming `> +4.0%` raw edge over Pinnacle's sharp two-sided de-vigged fair probability auto-quarantines as `[PINNACLE_DRIFT_QUARANTINE]` (`publishAllowed: false`) rather than firing `T2_SEA_TT_U30_5`.
2. **Core Bankroll `<= 2-Leg` Ceiling:** Across Nov 29 - Dec 7 (`18` DK Predictions tickets), **simple `1-2` leg macro/script bets won 9-of-10**, while **`3-5` leg multi-prop parlays went 0-for-8**. Core bankroll is capped strictly at `singles` (`1.0u`) or `2-leg` single-game correlated scripts (`0.5u`). Any 3+ leg combo is strictly capped at `<= 0.15u` entertainment sizing.
3. **No Live Multi-Leg Player-Prop Parlays Up 20+:** Halftime edges in blowouts belong exclusively on `1-2` macro script legs (`trailing QB Under` banned -> `winning QB Under`). Keep `halftime` boxscore audits aligned cleanly against ESPN (`Darnold 10/14, 137 yds`; note our initial halftime parlay check omitted running `Javonte Williams` in `w1-telemetry.json`, so only verified `Darnold 10/14` is cited here).

---

## Pillar 2: Backend, Frontend & CI Failure Triage

### 2.1 Production API & Storefront Truth (`www.galaxysportsedge.com` Probed `2026-12-08T04:07Z - 04:21Z`)

| Surface / Endpoint | Observed Response (`galaxysportsedge.com`) | Verified Root Cause in Code (`origin/main`) | Customer / Revenue Impact |
| :--- | :--- | :--- | :--- |
| **`GET /api/picks`** & `/api/picks/daily-slate` | **`HTTP 503`** (`reason: "feature_gate"`) | `PUBLIC_PICKS_ENABLED` defaults to `false` (`packages/prediction-engine/src/platform-config.ts:48`, enforced in `apps/web/app/api/picks/route.ts:75`). | Direct `/api/picks` callers receive a 503 outage payload. |
| **`GET /api/board`** | `200`, **`posture: "PASS_ONLY"`**, `zone1: []` | `LIVE_BOARD` closed (`apps/web/lib/board/state.ts:42`) + Stage-5 fails closed when zero future verified plays pass. | Public board displays zero active plays. |
| **`GET /api/packages/checkout?action=status`** | `200`, **`checkoutEnabled: false`**, **`officialPlayCount: 0`** | `apps/web/lib/packages/stage5-gate.ts` finds 0 future Stage-5 plays; `two-door-checkout.tsx:295-322` (button label `"Paused until plays clear"` at **line `316`**) disables Door-2 single-slate buy buttons. Meanwhile `MembershipPlans` (`Door 1`, `$39/mo`, `$149`) remain enabled (**lines `355-417`**, `MEMBERSHIP_PLANS.map` at `362-416`). | Single-slate pack buyers cannot check out; overall checkout status JSON announces `checkoutEnabled: false`. |
| **`GET /api/performance`** | `200` (`overall 55.5%`, NFL `71-51-0 / 58.2%`, NBA `95-96-0`) | `PERFORMANCE_STATS_ENABLED=true` on Vercel prod; however NBA is sub-50% (`49.7%`). | Surface works, but record discipline needs cleaner presentation alongside `/record`. |
| **`GET /api/health`** | **`200 {"ok": true, "status": "healthy"}`** (`sha: 1235018c01`) | `apps/web/app/api/health/route.ts:90-110` deliberately excludes `PUBLIC_PICKS_ENABLED`, `board`, and `checkout` from `ok`/`status` (`"a capability being non-healthy must not flip this route's readiness semantics"`). | **False Green Illusion:** Uptime monitors report 100% healthy while `/api/picks` throws 503 and single-slate checkout is locked! |

### 2.2 GitHub Actions & Local Branch Drift
1. **9 Consecutive `CI` Failures on `main` (`47957969134`..`47977333957`):**
   - Exact build error (`gh run view 47977333957 --log-failed`): `app/layout.tsx` (`Big_Shoulders_Display`, `IBM_Plex_Sans` via `next/font/google` on Next `14.2.35`) crashed at `node_modules/next/dist/compiled/@next/font/dist/google/loader.js:112:78` with `TypeError: Cannot read properties of null (reading '1')` when Google Fonts returned extensionless `/l/font?kit=...` URLs.
   - Commit `f336b6a7` (`2026-12-08T04:11:15Z`) pushed `apps/web/scripts/patch-next-font-google.cjs`, and **`CI` run `47984904667` completed `success`** (while `Leapwork Checkout & Unlock Storefront E2E` was `skipped`). Permanent elimination of external font-API build risk is migrating `IBM_Plex_Sans` + `Big_Shoulders_Display` to self-hosted `.woff2` via `next/font/local`.
2. **`NBA Daily Slate Refresh` (`47967579879`):** Crashed with `RuntimeError: No eligible pre-tipoff NBA games found on slate_date=2026-12-07` at `nba_connected_game_workflow.py:2179` instead of exiting `0` cleanly when all nightly tipoffs already started.
3. **`ops-seed-member-card-v2` (`47888350421`):** Failed on schema mismatch (`column "payload" does not exist` on `nba_sealed_slate_packets`), later recovered cleanly in `47889219932` / `47889924902`.
4. **Local vs `main` Divergence + Route Bloat:** Local `<local-repo>` is sitting on Nov 18 branch `feat/hermes-research-wiring-2026-11-11` (`5d846d8a0`, `232` API routes, `39` Vercel crons, `15` GH workflows) with dozens of dirty files, while live site deploys off `origin/main` (`gse-main`, `f336b6a7`, `260` API routes, `19` Vercel crons, `21` GH workflows).
   - **Immediate Freeze & Consolidation:** Freeze all new experimental `/api/*` routes. Define **8 core revenue/truth routes** as SLA-monitored tier-1 (`/api/health?strict=1`, `/api/board/state`, `/api/picks`, `/api/packages/checkout`, `/api/subscriptions/checkout`, `/api/webhooks/stripe`, `/api/waitlist`, `/api/performance`).

---

## Pillar 3: Autonomous Self-Accountability Operating System

### 3.1 Why Everything Still Required Human Intervention
- **71 Scattered Triggers Across Prod + Local With Zero Ownership:** `19` production Vercel crons (`apps/web/vercel.json` on `origin/main`, vs `39` on local `5d846d8a0`) + `21` GitHub workflows (`.github/workflows/` on `origin/main`, vs `15` on `5d846d8a0`) + `31` local Hermes jobs (`AppData/Local/hermes/cron/jobs.json`).
- **Dead / Broken Watchdogs & Blind Probes:** `daily-sms-status`, `daily-spine-standup`, and `Check CI status for open PRs` inside `hermes/cron/jobs.json` disabled themselves after consecutive HTTP 400 model errors back on `2026-10-25` (`failure_streak: 21..350`), and `gse-cost-and-reliability-guard` failed 5 straight days (`AppData/Local/hermes/cron/last_cost_reliability_sentinel.json`: `neon_compute_caps` failed with `neonctl error: TimeoutExpired`, while Cloud Run `gse-live-context-sync-job` and `gse-postgame-grader-job` sit in `EXECUTION_PENDING`). Worse, that sentinel reported `"vercel_prod": {"ok": true}` because it probed `/picks` HTML (`200`) instead of `/api/picks` (`503`) and never checked `/api/packages/checkout?action=status` (`checkoutEnabled: false`). Nobody woke you up cleanly or repaired the broken pipeline automatically.

### 3.2 Target 4-Job Closed-Loop Operating Architecture
Consolidate daily operations into **4 non-overlapping automated jobs** with exception-only founder alerting:
1. **Job 1 - Honest Storefront & CI Watchdog (Every 15 min):** Hits `/api/health?strict=1`, `/api/picks`, `/api/packages/checkout?action=status`, `/pricing`, and latest `CI` run on `main`. Alerts Garrett ONLY on real commercial/build failure (non-200 on core routes, Stripe config invalid, red `CI` on `main`). Fixes `/api/health` so it never reports `"healthy"` while `/api/picks` or checkout is down.
2. **Job 2 - Daily Calibrated Engine Run (Pre-Slate):** Runs Stage 1-5 simulation with the W9-W13 guardrails (`intelligence/gates/learning_loop_w9_w13_guardrails.py`), **Pinnacle `>4%` EV Sanity Quarantine**, and strict `<= 2-leg` core card generation, writing clean `PASS_ONLY` reasons when no play clears `+1.5%..+4.0%`.
3. **Job 3 - Automated Nightly Post-Game Autopsy (11:30 PM CT Daily):** Runs ESPN grading + CLV check + failure-mode classification (`run_post_mnf_dal_sea_autopsy.py` pattern generalized across all sports), writes structured results to Neon + `MEMORY.md`, and automatically adjusts soft prop/script weights in calibration holdout tables.
4. **Job 4 - Weekly Plain-English Founder Scorecard (Monday 8:00 AM CT):** One concise report (max 1 page): weekly P&L, CLV vs Pinnacle close, uptime %, checkout conversion count, and top 3 bottlenecks fixed or awaiting decision.

---

## Pillar 4: Automated Community & Sales Growth Funnel

### 4.1 Verified Gaps Blocking Organic Traffic & Conversion
1. **Broken X Publisher Wiring (`workers/twitter-bot/worker.mjs`):**
   - Lines 10-36 hard-lock the worker muted (`MUTE_BOT !== "false" || MUSE_X_PUBLISH_APPROVED !== "true" || DRAFT_ONLY !== "false"`).
   - **Critical Dead Endpoint (`line 40`):** When unmuted, `scheduled()` sends a POST to `${origin}/api/cron/bot-outbox`. No `/api/cron/bot-outbox` route exists in `apps/web/app/api/cron/` (`apps/web/lib/platform/world-class-readiness.ts:105` confirms auto-publish is disabled with 405). Only draft-generation (`/api/cron/generate-drafts`) and admin preview (`/api/cockpit/bot-outbox/preview`) exist.
2. **Checkout Friction on `PASS_ONLY` Days:**
   - Even when `Door 1` memberships (`$39/mo`, `$149`) stay enabled on `/pricing` (`two-door-checkout.tsx:355-417`), `/api/packages/checkout?action=status` announces `checkoutEnabled: false` at the top level and Door 2 packs display `"Paused until plays clear"` (`line 316`). Adding `/api/waitlist` lead capture (already built & rate-limited cleanly in `apps/web/app/api/waitlist/route.ts`) right inside every paused Door-2 card converts zero-play traffic into automated email/Whop war-room leads instead of dead clicks.

### 4.2 Shortest 3-Step Autonomous Funnel
1. **Free Lead Surface Always On:** Publish free daily **Matchup & Pass Environment Briefs** (zero paid picks leaked, backed by `/api/cron/generate-drafts` -> approved X/Discord/email queue) driving clicks to `/waitlist` and the Free Whop War Room (`$0`).
2. **Door-1 Always-Open Pro Access (`$39/mo` Founding / `$149` ROS):** Highlight `Door 1` tools (`Live Price Gaps /ev`, `DFS Optimizer`, `30-Day Closing-Line Audit`) clearly on `/pricing` whenever single-slate cards sit in `PASS_ONLY`.
3. **Closed-Loop Attribution:** Fix `/api/cron/bot-outbox` + PostHog CTA funnel events (`checkout_initiated` -> Whop webhook -> `/api/reconcile-entitlements`) so every tweet, waitlist signup, and checkout lands on Job 4's Monday scorecard.


---

## Addendum: Remote-Agent Live Sync, PostHog Funnel, WeatherNext & Hermes Fleet Upgrade (2026-12-08T05:15Z)

### A.1 Verified Live Production & Remote Agent Recovery (`f336b6a78`)
- `[VERIFIED FROM REMOTE LOGS & GH API]` Mainline CI `47984904667` on `f336b6a78` completed **`success`** (`35` passed, `0` failed; `Leapwork Checkout & Unlock Storefront E2E` skipped because `vars.LEAPWORK_CONTROLLER_URL` is unset). Sibling workflows (`CodeQL`, `Epistemic Calibration & Sanity Gate`, `EV Live Snapshot Publisher`, `NBA Pinnacle 487 Paper Loop`) all finished `success`.
- `[VERIFIED FROM REMOTE LOGS]` MNF Final Settlement workflow `47986260017` (`mode=nfl-postgame-settle`) confirmed ESPN `401873108` (`SEA 36 - DAL 10`) Final with `quality_tier: "TIER_A"`, `odds_api_credits_used: 0`, `14/14` W13 games / `193` season games / `34,033` plays across `32` teams, `member_committed_plays: 8`, `neon_publish.persisted: true`, and `founder_brief_publish` (`"GREEN"`, `heartbeats_ok: 6`).
- `[VERIFIED FROM REMOTE LOGS]` Live site audit (`audit_live_site_and_automations.py --base-url https://www.galaxysportsedge.com` at `2026-12-08T04:44:48Z`) passed with exit `0` across `20` core routes and `71` internal links (`0` broken links, `0` jargon leaks, unauthenticated `/api/ops/founder-command-brief` 401, `ev_summary.source: "neon_live"`, `nba_props_summary.slateDate: "2026-12-08"`), with `/api/health` confirming `deployment.sha: f336b6a78f31b3488de7b0c77aeaa0eddcf684d5`.
- `[VERIFIED FROM REMOTE SCREENSHOT & EMAILS]` Orchestrator Carbon (`22` files changed, `+804/-73`) is pushing PostHog CTA funnel instrumentation (`posthog-cta-funnel-coverage.test.tsx`), **Google DeepMind WeatherNext** BigQuery/Zarr wiring (data access accepted Dec 7, CC BY 4.0 historic + GDM Real-Time datasets), **AWS Bedrock `anthropic.claude-sonnet-4-5-20250929-v1:0` deprecation guard** (AWS account `034220092205`, `[US-EAST-1]`), and **Kiro for Startups Credits** documentation (credits approved, 1-year expiry; configure org billing in AWS IAM Identity Center and cancel individual subscriptions to avoid double billing).

### A.2 PostHog Growth Funnel Reality (`posthog-gse-growth-writeup-2026-12-07.md`)
- `[VERIFIED FROM LIVE POSTHOG DASHBOARD]` Project `516325` / Dashboard `2448161` (Nov 7-Dec 7, 2026): 30-day pageviews more than doubled to **`494`** (vs `220` Dec 2 baseline), with **`308` views in the last 7 days** (peak `108` on Dec 5 and `62` on Dec 6 triggering the `>50` daily threshold alert).
- `[VERIFIED FROM POSTHOG FUNNEL]` Top-of-funnel traffic is NOT the bottleneck (`150` unique visitors -> `4` clicked `checkout_cta_clicked` = **`2.67%`**, and **`4/4` = `100%` of clickers reached `/packages`**; median conversion `1m 12s`; `8` of `10` total CTA click events occurred Dec 1-6). Fix CTA visibility directly on Home (`87` views), `/fantasy/dfs` (`38`), `/picks` (`37`), and `/weather` (`28`, amplified by WeatherNext), plus waitlist capture on paused Door-2 cards and `/api/cron/bot-outbox` for X growth.

### A.3 Hermes & Open-Source Fleet Acceleration (`2026-12-07-hermesagent-opensourceai-90d.md`)
- `[VERIFIED FROM 90-DAY SWEEP (5,621 POSTS / 85 DOSSIERS)]` Key fleet upgrades to apply without adding human burden:
  1. **Operator Supervision (`Hermes Conduit`):** Test `kaishi00/hermes-conduit` + `hermes-conduit-notifier` + `hermes-conduit-desktop` over LAN/Tailscale for escalation-only CallKit alerts & tap-to-approve queues (keeping desktop computer control OFF by default).
  2. **Local Hermes Consolidation:** Audit local Windows Hermes (`hermes doctor` + plugin/skill inventory), keep gateway running for durable Kanban dispatch across peer builders, and trial `obra/superpowers` (`diagnosing-superpowers`) for post-run failure audits.
  3. **Security & GSI Track B:** Fast-track `otsoa-dubief/airlock` taint-tracking guardrail plugin (alongside canarytokens & credential-egress scrubbing as standing fleet hygiene); evaluate `Fintan-9B` (weight-space continual learning) and `MonMem`/`OneMemory` (rollback memory) for GSI Track B.
