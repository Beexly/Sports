# Thanksgiving Day 2026 Launch Playbook: Social, SEO, Whop, Partners & Credits

- **Generated:** 2026-11-26 (Week 12 Thanksgiving Tripleheader Launch)
- **Canonical Origin:** `https://www.galaxysportsedge.com`
- **Official Public Handle:** `@GalaxySportsHQ`
- **Public Ledger Posture:** `79-46-0` (`+81.47u` stake-weighted, `+25.82u` flat 1u `-110` normalized, `53/200` CLV-backed calibration gate; win-rate percentages remain locked until 200 CLV-backed settled plays).

---

## 1. Urgent Founder Pre-Traffic Actions (Do Before Driving Volume)

### 1.1 Whop Billing & Plan ID Separation (`P0-2` Blockers Observed)
Code cleanup removed stale `"Tonight GB @ LAR"` CTAs and closed the expired Wednesday `primetime-showdown-pack` checkout door (`503` / `?checkout=closed`). However, live Whop dashboard plan bindings remain externally hosted and require **manual Founder verification in Whop** before pushing Paid Traffic to two SKUs:

1. **CRITICAL -- `$149` Rest-of-Season vs Monthly Renewal Collision (`plan_lyi84loo2aMJ0`):**
   - `apps/web/lib/packages/two-door-offers.ts` and `apps/web/app/pricing/page.tsx` advertise `rest-of-season` (`plan_lyi84loo2aMJ0`) as a **`$149` one-time** pass.
   - `infra/whop-storefront/storefront-products.json` and `apps/web/lib/integrations/whop-live-catalog.json` define `plan_lyi84loo2aMJ0` as a monthly recurring subscription (`billingInterval: "monthly"` / `billingType: "renewal"` for `global-multisport-pro`).
   - **Action:** Create a true `one_time` `$149` plan in Whop for `rest-of-season` and keep `plan_lyi84loo2aMJ0` strictly for monthly recurring `$149/mo`. Do not market the `$149` Rest-of-Season pass as one-time until its Whop plan ID points to a true `one_time` plan.
2. **Sunday Full Slate vs SGP/Main-Slate Plan Collisions (`plan_LPIZ56mbxu2sX` / `plan_IyQZXkw65pgAz`):**
   - Both `sunday-full-slate-pack` (`$29` standard / `$39` credit-back) and `sgp-correlation-basket` / `sunday-nfl-5pct-slate` map to the same two plan IDs across `two-door-offers.ts`, `storefront-products.json`, and `whop-v1-entitlements.ts`.
   - **Action:** Provision dedicated Whop plans for `sunday-full-slate-pack` (`$29` / `$39`) or standardize SKU slugs before Sunday's slate opens.
3. **Promo Code & Conversion Architecture (Verified Active):**
   - **Primary Holiday Door Today:** `$14` Thanksgiving 5-Game Slate (`thanksgiving-5game-pack`) and `$39/mo` Founding Pro (`season-membership&plan=founding-monthly`, unlocks live multi-sport `+EV` scanner + NFL cards + DraftKings Classic DFS).
   - **Pre-Kickoff Promo:** `SHARP20` (`20% off`), 72-hour single-slate upgrade credit toward Founding Pro, and `40%` member referral share.
   - **Closed Door:** `primetime-showdown-pack` (`$9` Wed `GB @ LAR`) returns HTTP `503` / `?checkout=closed` until reopened for future primetime windows.

### 1.2 Affiliate-Free Pledge vs Legacy Partner Records (`P0-3`)
Public surfaces (`/pledge`, `/partners`, `/media-kit`, `/how-we-make-money`, `docs/revenue/PARTNER_POLICY.md`) now strictly enforce GSE's hard-refusal pledge against sportsbook CPA, sportsbook rev-share, DFS operator commissions, and tout affiliates.
- **Founder Action:** `data/engine/startup_credits_partners_and_connectors_master_2026.json` still lists legacy/active affiliate entries (`CapperTek` LIVE, `OddsJam Affiliate` ACTIVE `50%` rev-share `ref=zwniodg`, `Dabble Affiliate` CREATED, `Betr Partner` SUBMITTED, `PrizePicks Partner` SUBMITTED) and `docs/ops/CLOUD_CREDIT_LAUNCH_MAP.md` lists Impact Account `#8111208`. Deactivate/remove those operator rev-share/DFS affiliate links to keep `/pledge` clean.

---

## 2. Thanksgiving Day Social Distribution Pack (X / IG / Threads)

**Copy & Compliance Rules (Strictly Applied Below):**
- Pure football film, trench protection, injury impact, pace, and weather breakdowns ONLY.
- Zero official sides, totals, player props, or SGP legs exposed in public posts (strict paywall protection).
- Zero internal pipeline jargon (`JEV`, `Sinkhorn`, `Cholesky`, `Venn-Abers`, `Romano CQR`, `tau_hat`, `10,000 worlds`, or retracted historical records like `62-23-1`).
- Zero URLs in X root tweets (`bodyText`); links live strictly in the sub-reply (`https://www.galaxysportsedge.com/ev`, `/packages`, `/record`).

### Slate Kickoffs Today (Thursday 2026-11-26)
| Game | Kickoff (CT / ET) | Public Market Snapshot (`espn_2026_week12_scoreboard.json`) | Primary Film Focus |
| :--- | :--- | :--- | :--- |
| `CHI @ DET` | 12:00 PM CT / 1:00 PM ET | `CHI -1.5`, Total `55.5` | Dome pace, Detroit third-down pass rush vs Chicago perimeter coverage gaps (`Kyler Gordon` Out) |
| `PHI @ DAL` | 3:30 PM CT / 4:30 PM ET | `DAL -8.5`, Total `48.5` | Philadelphia QB transition (`Joe Milton`) vs Dallas pass rush & short-field script risk |
| `KC @ BUF` | 7:20 PM CT / 8:20 PM ET | `BUF -3.0`, Total `45.5` | Cold/wind outdoor conditions (`~37 F`, `~24 mph` wind gusts + precip) suppressing deep routes & kicking range |

### 2.1 Morning Slate Opener Thread (X Root + Reply)
**X Root Post (no links):**
> Thanksgiving 2026 NFL Tripleheader Film & Market Check:
>
> Three completely different game environments today:
> 1. CHI @ DET (Noon CT): Fast indoor turf track (`55.5` total) with key secondary injury impacts on Chicago's boundary coverage.
> 2. PHI @ DAL (3:30 PM CT): Big spread swing built around QB adjustment and third-and-long protection stress.
> 3. KC @ BUF (7:20 PM CT): Brisk outdoor wind in Orchard Park shrinking deep passing windows and kicker certainty.
>
> Every market across quarters, halves, props, kicking, sacks, and TDs runs through our pre-kickoff discipline gate: if the number already moved past value, we pass in writing.

**X Sub-Reply:**
> Free top-3 live Pick'em price gaps: https://www.galaxysportsedge.com/ev
> Thanksgiving 5-Game Pack ($14) & Founding Pro ($39/mo, code SHARP20): https://www.galaxysportsedge.com/packages
> Public graded ledger (`79-46-0`, `+25.82u` normalized): https://www.galaxysportsedge.com/record

### 2.2 Per-Game Pre-Kickoff Film Threads (Post at T-60m Before Each Window)
**Game 1 (`CHI @ DET`, post ~11:00 AM CT) -- Root:**
> CHI @ DET Pre-Kickoff Check (1:00 PM ET / Noon CT):
>
> Inside Ford Field, weather noise disappears, so efficiency comes down to pocket survival and red-zone play-calling.
> - Chicago enters thin in the secondary with Kyler Gordon sidelined.
> - Both offenses face high-leverage third-down pass-rush checks where early script leads flip rush/pass splits fast.
> - Full 360 board reviewed: 1Q/1H lines, skill props, kicking FGM, defensive sacks/tackles, and correlated game-script SGP gates.

**Game 2 (`PHI @ DAL`, post ~2:30 PM CT) -- Root:**
> PHI @ DAL Pre-Kickoff Check (4:30 PM ET / 3:30 PM CT):
>
> When an offense changes quarterbacks inside a `DAL -8.5` division line, early-down script elasticity and quick-game timing dictate both team totals and defensive sack equity.
> - Check our inactive-audited quarterback and skill volume baselines before touching any yardage milestone.
> - No forced picks when retail numbers already tax the move.

**Game 3 (`KC @ BUF`, post ~6:20 PM CT) -- Root:**
> KC @ BUF Nightcap Weather & Trench Check (8:20 PM ET / 7:20 PM CT):
>
> Cold air + strong wind gusts (`~24 mph` in live weather feeds) force offenses away from vertical sideline shots and compress long field goal tries.
> - Watch intermediate YAC lanes, short-area RB checkdowns, and fourth-down go-for-it rates inside opposing `40-yard` territory.

*(Attach the standard Sub-Reply with `/ev`, `/packages`, `/record` URLs to each thread.)*

### 2.3 Instagram / Threads Carousel Caption
> 3 Thanksgiving Games. 1,800+ Markets Audited. Zero Forced Action.
>
> From Noon CT in Detroit (`CHI @ DET`) to late-night wind in Buffalo (`KC @ BUF`), every side, total, 1Q/1H derivative, kicking prop, sack market, and DraftKings Classic stack must clear strict pre-kickoff injury and two-sided price verification.
>
> Check 3 free daily market discrepancies at galaxysportsedge.com/ev or unlock the Thanksgiving Slate ($14) / Pro Founding ($39/mo) with code `SHARP20` for 20% off + 72h upgrade credit. Every release stays stamped on /record before kickoff.

---

## 3. SEO & AI Discovery Readiness (Implemented Today)

1. **Canonical Host Consolidation:** `https://www.galaxysportsedge.com` enforced across `apps/web/app/.well-known/ai-plugin.json/route.ts` (importing `SITE_URL`) and `apps/web/lib/governance/gse_seo_wcag22_and_posthog_516325_pack.ts` (`GSE_LEGAL_ENTITY`).
2. **Pricing Schema Truth Alignment:** Updated `AggregateOffer` in `gse_seo_wcag22_and_posthog_516325_pack.ts` from `$19.00-$199.00` to `$9.00-$149.00`.
3. **LLM / Search Manifest Cleanup:**
   - Updated `apps/web/public/llms.txt` to remove retracted `Galaxy Sports Institute (GSI)` and `FanDuel` claims, surface `/ev` (live `+EV` scanner) and `/record` (timestamped ledger), and match `content-os-and-resources-revenue.test.tsx`.
   - Removed `FanDuel DFS` references and apex domain fallbacks in `apps/web/app/.well-known/ai-plugin.json/route.ts`.
   - Updated `apps/web/app/research/page.tsx` and `apps/web/app/data-policy/page.tsx` to `Galaxy Sports Edge` / `Galaxy Sports Network LLC` (`2026 NFL Season Live Walk-Forward`).
4. **OG & Social Metadata:** Updated `apps/web/app/page.tsx`, `apps/web/app/packages/page.tsx`, `apps/web/app/pricing/page.tsx`, and `apps/web/app/api/og/route.tsx` to feature active Week 12 Thanksgiving Tripleheader (`CHI @ DET`, `PHI @ DAL`, `KC @ BUF`).
5. **Social Worker Hygiene:** Updated `workers/twitter-bot/content-lanes/sniper-replies.js` (removed `JEV` jargon) and `workers/twitter-bot/receipts.js` + `upgraded.test.js` (`galaxyedge.ai` -> `www.galaxysportsedge.com`).

---

## 4. Capper Verification & Non-Gambling Partner Growth Channels

Consistent with GSE's affiliate-free pledge (`/pledge`):
- **Independent Record & Leaderboard Directories (Zero Sportsbook Rev-Share):** Submit/sync timestamped pre-kickoff picks onto transparent third-party verification trackers (e.g., Betstamp / Pikkit / Action Network public tracking profiles) linking back to `https://www.galaxysportsedge.com/record` rather than tout aggregators paying CPA kickbacks.
- **Approved Partner Outreach:** Focus exclusively on `PARTNER_POLICY.md` non-gambling verticals (`fantasy_tool`, `sports_data`, `sports_cards`, `creator_tool`, `ai_tool`, `cloud_tool`, newsletter/podcast sponsorships) with `/media-kit` and `/partners` sponsor firewall (`SPONSOR_CANNOT_CONTROL`).

---

## 5. Startup Credits & Telemetry Grant Preservation Matrix

### 5.1 Imminent Startup Credit Deadlines (From `startup_credits_partners_and_connectors_master_2026.json` & `CLOUD_CREDIT_LAUNCH_MAP.md`)
| Program / Credit | Value | Status / Deadline | Action Required |
| :--- | :--- | :--- | :--- |
| **Scaleway Startup Program** | EUR 1,000 - 36,000 (`EUR 100` pool noted in launch map) | **TODAY 2026-11-26** (`SUBMITTED`, 21-day review window) | Check Scaleway startup inbox/portal today for onboarding KYC or provisioning step before expiration. |
| **Pinecone Standard Trial / Startups** | `$300` trial + Startup application | **TOMORROW 2026-11-27** trial expires (`SUBMITTED`) | Confirm `Pinecone for Startups` approval or snapshot/backfill index metadata before trial cutoff on `2026-11-27`. |
| **Coach K Legacy Grant** | `$1,000` | **2026-11-28** | Confirm submission completeness / follow-up by `11-28`. |
| **EDDIE Awards 2027 / Fish Audio / Shophand / Freed** | `$10,000` / free tier / `$5,000` / `$3,000` | **2026-11-30** (`Freed` has `$19` fee trap check) | Review before `11-30`; decline Freed if `$19` verification fee conflicts with zero-waste spend rules. |
| **Sentry Startup Grant** | `$5,000` credit buffer | Active | Preserve spans via `ignoreTransactions` (updated today for 5 noisy `/api/cron/*` routes) + set `SENTRY_TRACES_SAMPLE_RATE=0.1` & `SENTRY_REPLAY_SAMPLE_RATE=0` in Vercel Production. |
| **PostHog Startup Grant** | `$50,000` (Project `516325`) | Active | Guarded `PostHogClientInit.tsx` today to skip unauthenticated `/api/auth/session` fetches; verify encrypted `NEXT_PUBLIC_POSTHOG_KEY` in Vercel Prod. |

### 5.2 Code & Vercel Env Security/Telemetry Fixes
- **Shipped in Code Today:**
  - `apps/web/lib/observability/sentry.ts`: added `"/api/cron/refresh-odds"`, `"/api/cron/board-fill"`, `"/api/cron/generate-signal-slate"`, `"/api/cron/health-alert"`, and `"/api/cron/autonomy-cycle"` to `ignoreTransactions` so repetitive cron pings do not burn `$5,000` Sentry credits.
  - `apps/web/components/observability/PostHogClientInit.tsx`: skips anonymous `/api/auth/session` fetches unless a `next-auth`/`authjs` session cookie or stored `identityStorageKey` exists, preventing lambda/auth cold-start burn on public traffic spikes.
- **Founder Vercel Production Env Action Checklist:**
  1. Set `SENTRY_TRACES_SAMPLE_RATE="0.1"` and `SENTRY_REPLAY_SAMPLE_RATE="0"` in Vercel Production (preserving `0.15` test expectation in `sample-rate.ts` while enforcing the `0.1` `AGENTS.md` ceiling in prod).
  2. Provision encrypted `NEXT_PUBLIC_POSTHOG_KEY` in Vercel Production (`516325`).
  3. Re-save `TOGETHER_API_KEY` as Encrypted/Sensitive in Vercel Preview & Production (`HIGH_SECURITY` flag in master inventory).
  4. Either provision `ELEVENLABS_API_KEY` or set `NEXT_PUBLIC_ELEVENLABS_GRANT_BADGE_ENABLED="false"` so `"Voice by ElevenLabs"` footer attribution matches live credentials.
  5. Re-check `gcp_ml_service` (`master_connector_control_plane_latest.json` reported status `0` offline in earlier probe) and verify live `/api/health`.
