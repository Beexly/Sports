# Web Interface Guidelines, CWV/Speculation Rules & SEO Crawler Audit (2026-11-28)

Source guidelines applied: `https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md` and `GoogleChrome/modern-web-guidance-src` (`Apache-2.0`).

## Findings & Remediations (`file:line` Format)

## apps/web/app/robots.ts

apps/web/app/robots.ts:29 - added RFC 9309 `/account$` and `/account/` to `disallowed` so `/account` and `/account/*` stay blocked alongside `/admin`, `/dashboard`, and `/cockpit` without prefix-blocking `/accountability` -> remediated
apps/web/app/robots.ts:43 - added `/api/proof/` to `allow` alongside `/api/og/` so machine-verifiable proof JSON endpoints (`/api/proof/epochs`, `/api/proof/ledger`, `/api/proof/receipts`) remain crawler-accessible while `/api/` stays disallowed -> remediated

## apps/web/app/sitemap.ts

apps/web/app/sitemap.ts:143 - `/rewards` missing from static sitemap `ROUTES` -> added `{ path: "/rewards", priority: 0.68, changeFrequency: "weekly" }`
apps/web/app/sitemap.ts:149 - `/tools/promo-ev` missing from static sitemap `ROUTES` -> added `{ path: "/tools/promo-ev", priority: 0.72, changeFrequency: "monthly" }`

## apps/web/public/llms.txt

apps/web/public/llms.txt:10 - added `/calibration`, `/tools`, `/tools/promo-ev`, `/rewards`, and `/api/proof/epochs` to synchronize static discovery guide with dynamic `apps/web/app/llms.txt/route.ts` -> remediated

## apps/web/app/llms.txt/route.ts

apps/web/app/llms.txt/route.ts:41 - added `/tools/promo-ev`, `/rewards`, and `/api/proof/epochs` while preserving `@/lib/ledger/public-record` imports -> remediated

## apps/web/lib/conversion/week12-primetime-config.ts

apps/web/lib/conversion/week12-primetime-config.ts:118 - added `/calibration`, `/tools`, `/rewards`, `/llms-full.txt`, and `/api/proof` to `PUBLIC_STOREFRONT_AND_OG_PATHS` and added `NEVER_PUBLIC_OPERATOR_PREFIXES` guard -> remediated

## apps/web/components/navigation/speculation-rules.tsx

apps/web/components/navigation/speculation-rules.tsx:22 - replaced `/account*` wildcard with exact `/account` and `/account/*` so public `/accountability` remains eligible for document prefetch, and excluded stateful/redirect prefixes `/checkout*`, `/logout*`, and `/go/*` -> remediated

## apps/web/app/layout.tsx

apps/web/app/layout.tsx:230 - mounted progressive `<SpeculationRules />` (`eagerness: "moderate"`) inside `<head>` for instant MPA/App-Router navigation across public surfaces without prefetching `/api/*` or protected/stateful routes -> remediated
apps/web/app/layout.tsx:251 - replaced corrupted UTF-8 replacement character (`U+FFFD`) in JSX comment with standard ASCII `-` -> remediated

## apps/web/components/proof/three-ledger-epoch-panel.tsx

PASS - hierarchical headings (`h2` -> `h3`), `tabular-nums` on counters, `min-w-0` + `truncate`/`break-all` on SHA-256 and `.ots` hex strings, `translate="no"` on hash/status tokens, `<Link>` navigation with `focus-visible:ring-2`, zero `<div onClick>`, zero `transition: all`, zero internal math jargon.

## apps/web/lib/analytics/posthog-config.ts & Live SPA + Interaction Funnel Wiring

apps/web/lib/analytics/posthog-config.ts:219 - added `createRouteFunnelTracker` deduplicating `(pathname, search)` transitions -> remediated
apps/web/components/observability/PostHogClientInit.tsx:40 - subscribed `PostHogClientInit` to Next.js App Router `usePathname()` + `popstate` so client-side `<Link>` / `router.push()` transitions emit `landing_viewed`, `ev_scanner_opened`, `record_ledger_inspected`, `calibration_proof_viewed`, and `checkout_completed` -> remediated
apps/web/app/tools/promo-ev/promo-ev-client.tsx:76 - wired user-triggered `promo_ev_calculated` across both `PromoEvCalculatorClient` (mode tab switch and debounced input updates, zero passive mount fire) and `PromoEvClient` (preset click, textarea blur after edit, and calculator load) -> remediated
apps/web/app/packages/_components/two-door-checkout.tsx:34 - wired `package_selected` and `checkout_initiated` -> remediated
apps/web/app/rewards/rewards-client.tsx:120 - wired zero-PII `referral_reward_shared` -> remediated
