# Growth, PostHog Telemetry, Whop Revenue & UTM Attribution Optimization (2026-12-03)

Date: 2026-12-03
Branch: `feat/posthog-growth-and-30repo-intelligence-2026-12-03`
Scope: Closing the 5 PostHog, Whop, Error Tracking, A/B Flag, and UTM Attribution gaps reported by Muse and Motif.

---

## 1. Executive Summary of Root Causes Fixed

Muse and Motif's 2026-12-03 PostHog check surfaced five measurement blind spots:
zero recorded sessions historically, zero captured errors, zero purchase events
in PostHog (Whop sales invisible), 92% "direct" traffic (`5/234` UTMs), and a
112 -> 3 -> 1 top-of-funnel drop where the 50/50 headline flag status was unclear.

Code inspection and live production chunk probing identified the exact technical
causes and resolved every code-side gap cleanly on this branch:

1. **Error Tracking (`0` exceptions):**
   - `buildPostHogZeroWasteInitOptions` sets `disable_external_dependency_loading: true`
     for Safari/ITP safety, so `posthog-js` never auto-fetched `exception-autocapture.js`,
     and `apps/web/lib/telemetry/posthog-client.ts` only imported `posthog-recorder`.
   - `apps/web/app/error.tsx` and `apps/web/app/global-error.tsx` did not forward
     boundary exceptions to PostHog.
   - `posthog-client.ts` and `tracked-checkout-link.tsx` used bracket-notation
     `process.env["NEXT_PUBLIC_..."]` instead of Next.js DefinePlugin dot notation
     `process.env.NEXT_PUBLIC_...`, preventing Vercel client env overrides from
     inlining cleanly into static browser chunks.
   - **Fix shipped:** Imported `"posthog-js/dist/exception-autocapture"` directly
     in `posthog-client.ts`, enabled `capture_exceptions` by default in
     `posthog-config.ts` (opt-out via `NEXT_PUBLIC_POSTHOG_ERROR_TRACKING_ENABLED=false`),
     added `capturePostHogException`, wired `app/error.tsx` and `app/global-error.tsx`,
     and switched all `NEXT_PUBLIC_*` reads to dot notation.

2. **Session Replay (`0` recordings before today):**
   - Commit `54ff66948` bundled `posthog-recorder` locally just before 6 PM CT;
     live probing confirmed `initSR=True`, `/ingest/array/phc_.../config` returns
     `200 OK`, `/ingest/s/` routes to PostHog, and CSP allows `worker-src 'self' blob:`.
     Only 2 pageviews occurred after that deploy.

3. **Whop & Stripe Sales Missing in PostHog:**
   - `apps/web/app/api/webhooks/whop/route.ts` and
     `apps/web/app/api/webhooks/stripe/route.ts` called `void capturePostHogServerEvent(...)`
     without `await`, allowing Vercel Serverless (`iad1`) to suspend execution before
     the outbound HTTP request finished.
   - `apps/web/app/api/v2/webhooks/whop/route.ts` did not emit `checkout_completed`
     to PostHog at all.
   - **Fix shipped:** Awaited `capturePostHogServerEvent` across Whop v1, Whop v2,
     and Stripe webhooks with an explicit `AbortSignal.timeout(2000)` so PostHog
     latency never blocks webhook `200` responses, strict zero-PII `distinct_id`
     (never email), `amount_cents`, `amount_usd`, `currency`, `package_slug`, and
     `membership_revoked` tracking.

4. **92% Direct Traffic & Drop Between Landing -> `/packages` -> Checkout:**
   - Created `apps/web/lib/analytics/utm-attribution.ts` to capture `utm_*`,
     `ref`, `src`, and off-domain social/search referrers (`t.co` -> `x`,
     `l.instagram.com` -> `instagram`, `vm.tiktok.com` -> `tiktok`,
     `l.facebook.com` -> `facebook`, `google.*` -> `google`), ignore self-referrals,
     persist first-touch attribution in `sessionStorage`, register super properties
     via `PostHogClientInit.tsx`, and attach attribution props to `TrackedCheckoutLink`
     `navigator.sendBeacon` payloads.
   - Swapped raw `<a>` homepage checkout links in `apps/web/components/redline/redline-world.tsx`
     to `<TrackedCheckoutLink>` so direct homepage -> Whop clicks are never lost.
   - Added explicit `experiment_headline_exposed` + `headline_variant` telemetry in
     `apps/web/app/packages/_components/packages-headline.tsx` for flag `packages-headline-test`.

5. **Native Bio Conversion Hub (`/links`):**
   - Built `apps/web/app/links/page.tsx` and added `/links` to
     `PUBLIC_STOREFRONT_AND_OG_PATHS` so middleware never blocks crawlers or visitors.
   - Gives every social bio one mobile-first conversion hub that automatically tags
     outbound links into Free Whop War Room, `/packages`, `$39` Sunday Credit-Back,
     `/ev`, and `/record`.

---

## 2. Canonical UTM Bio & Post URLs for Motif and Muse

All social bios should point to `/links` with explicit UTM tags, and post CTAs
should link directly to their destination with UTMs preserved:

- **X (`@galaxysportsedge`) Bio:**
  `https://www.galaxysportsedge.com/links?utm_source=x&utm_medium=bio&utm_campaign=week13`
- **Instagram Bio:**
  `https://www.galaxysportsedge.com/links?utm_source=instagram&utm_medium=bio&utm_campaign=week13`
- **TikTok Bio:**
  `https://www.galaxysportsedge.com/links?utm_source=tiktok&utm_medium=bio&utm_campaign=week13`
- **Facebook Page:**
  `https://www.galaxysportsedge.com/links?utm_source=facebook&utm_medium=bio&utm_campaign=week13`
- **Whop Storefront / War Room Cross-Link:**
  `https://www.galaxysportsedge.com/links?utm_source=whop&utm_medium=referral&utm_campaign=war_room`

---

## 3. Non-Code Dashboard Checklist (Project 516325 & Whop)

Once this branch merges and deploys to production:
1. **PostHog Console (`project 516325`):** Confirm Error Tracking ingestion toggle is enabled and verify `checkout_completed` + `experiment_headline_exposed` arrive cleanly on live webhook / browser triggers.
2. **PostHog Flag Description:** Update flag `packages-headline-test` (`ID 1173370`) description in PostHog Console from "awaiting site wiring" to "Live on /packages via PackagesHeadline (`experiment_headline_exposed`)" so team reports stay synchronized.
3. **Whop Webhook Endpoint Check:** Confirm Whop webhook delivery is pointing to `https://www.galaxysportsedge.com/api/webhooks/whop` (or `/api/v2/webhooks/whop`) with matching `WHOP_WEBHOOK_SECRET` in Vercel production env.
