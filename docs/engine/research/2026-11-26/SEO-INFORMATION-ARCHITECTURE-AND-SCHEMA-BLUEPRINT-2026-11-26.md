# SEO Information Architecture & Schema Blueprint (`apps/web`)

**Date:** 2026-11-26  
**Skill Executed:** `/antigravity-skills:seo-structure-architect`  
**Audited Source Files:** `apps/web/app/layout.tsx` (L1-160), `apps/web/app/sitemap.ts` (L1-160), `apps/web/app/robots.ts` (L1-53), `apps/web/lib/seo/ai-agent-and-search-seo.ts` (L1-180).

---

## 1. Audited Live Defects Requiring Immediate Cleanup

1. **Duplicate Routes in `apps/web/app/sitemap.ts`:**
   - `/pricing` appears twice with conflicting priorities (`0.9 daily` on L55 and `0.7 monthly` on L73).
   - `/picks` appears twice (`0.8 daily` on L58 and `0.55 daily` on L65).
   - **Fix:** Deduplicate `ROUTES` and add a Vitest assertion checking `new Set(ROUTES.map(r => r.path)).size === ROUTES.length`.
2. **Root-Scoped `BreadcrumbList` & Global `FAQPage` Collision (`apps/web/lib/seo/ai-agent-and-search-seo.ts` L112-177):**
   - Rendered in root layout across every URL: every sub-page inherits homepage breadcrumbs (including `/fantasy/dfs`, which is not even listed in `sitemap.ts`) and an identical 3-question `FAQPage` block (violating Google Search structured-data specificity guidelines).
   - **Fix:** Keep ONLY `@type: Organization`, `@type: WebSite`, `@type: SoftwareApplication`, and `@type: Dataset` in root `layout.tsx`; move `FAQPage` strictly to `/faq` (and targeted tool/method pages) and generate route-accurate `BreadcrumbList` per sub-route.
3. **Canonical Base Fallback Mismatch (`ai-agent-and-search-seo.ts` L46 vs `site-url.ts`):**
   - Default parameter `siteUrl = "https://galaxysportsedge.com"` (apex) differs from live production host `https://www.galaxysportsedge.com` when callers omit `SITE_URL`. Standardize default to `SITE_URL`.
4. **Horizontal Keyword Cannibalization Across Thin Alias Routes (`sitemap.ts` L53-140):**
   - **9 Proof/Trust routes** (`/record`, `/performance`, `/proof`, `/verify`, `/accountability`, `/integrity`, `/how-to-verify-a-record`, `/clv`, `/calibration`) compete on the same audit-transparency head terms.
   - **5 Slate/Matchup routes** (`/board`, `/slate`, `/today`, `/matchups`, `/preview/nfl/*`) and **5 Editorial routes** (`/journal`, `/blog`, `/academy`, `/codex`, `/fable`) lack crisp parent-child canonical/silo contracts.
   - **Compliance Boundary (Non-Negotiable):** Public SEO pages (`H1-H3`, comparison tables, FAQs, JSON-LD) MUST showcase *environment analytics, methodology, de-vig tools, and settled accountability* ONLY -- NEVER leak paid picks, official sides, totals, player props, or internal pipeline jargon (`JEV`, `Sinkhorn`, `Cholesky`, `10,000 worlds`) or retracted legacy batch numbers.

---

## 2. Target 5-Silo Hub-and-Spoke Information Architecture

```
H1: Galaxy Sports Edge -- De-Vigged NFL Matchup Intelligence & +EV Prop Tools (/)
|
+-- SILO 1: Free Quantitative Betting Tools (Commercial Acquisition Wedge)
|   H1 Hub: Sports Betting Edge & De-Vig Calculators (/tools)
|   +-- H2: +EV Fair-Odds Scanner (/ev)
|   +-- H2: No-Vig Fair Probability Calculator (/tools/no-vig-calculator)
|   +-- H2: Expected Value (+EV) Calculator (/tools/ev-calculator)
|   +-- H2: Closing Line Value (CLV) Calculator (/tools/clv-calculator)
|   +-- H2: Parlay & SGP Correlation Calculator (/tools/parlay-calculator & /parlay-mri)
|   +-- H2: Odds Converter (/tools/odds-converter) & Line Movement (/tools/line-movement)
|
+-- SILO 2: NFL Matchup Environment & Injury Intelligence (Daily Crawl Engine)
|   H1 Hub: NFL Weekly Matchup & Game-Environment Hub (/matchups)
|   +-- H2: Canonical Game Preview Pre-Snap Briefs (/preview/nfl/[away]-vs-[home])
|   +-- H2: NFL Weather & Stadium Wind Adjustments (/weather)
|   +-- H2: Active Depth Charts & Role-Share Trends (/players, /trends)
|   +-- [Consolidate/canonicalize /board + /slate + /today into /matchups hub]
|
+-- SILO 3: Verified Accountability & Model Proof (E-E-A-T Authority Hub)
|   H1 Hub: Verified Performance Ledger (/record)
|   +-- H2: Closing Line Value Audit (/clv)
|   +-- H2: Probability Calibration & Reliability (/calibration)
|   +-- H2: How to Independently Audit Our Receipts (/how-to-verify-a-record, /verify)
|   +-- [Noindex or canonicalize thin alias overlaps (/performance, /proof, /integrity -> /record)]
|
+-- SILO 4: Methodology, Codex & Film Education (Topical Authority)
|   H1 Hub: Sports Analytics Academy & Methodology (/methodology, /academy)
|   +-- H2: The Edge Codex Chapters 01-06 (/codex/01 .. /codex/06)
|   +-- H2: Film & Quantitative Journal (/journal, /podcast)
|   +-- [Redirect or unify /blog -> /journal to eliminate split editorial authority]
|
+-- SILO 5: Commercial Memberships & Slate Packs (Conversion Funnel)
    H1 Hub: GSE Access Plans & Weekly Slate Passes (/pricing)
    +-- H2: Active Weekly NFL Slate Packs (/packages)
    +-- H2: Why We Never Sell Tout Guarantees (/vs/tout-services, /pledge, /how-we-make-money)
```

---

## 3. Header Hierarchy Blueprint & Featured Snippet Template

Every public hub/article page enforces strict single-`H1` -> contextual `H2` -> entity `H3` structure without skipping heading levels:

```markdown
# H1: [Primary Topic Match] -- e.g., Same-Game Parlay Correlation & True Vig Calculator
  (Jump-Link Table of Contents directly below 45-word answer box)
  ## H2: What Is Hidden SGP Hold? (40-55 word Definition Box for Featured Snippet)
  ## H2: Straight Bet Vig vs. SGP Hold Comparison Table (HTML <table> for Table Snippet)
    ### H3: Why Asymmetric Tail Dependence Changes Shootout vs. Weather Scripts
  ## H2: How to Audit a 2-Leg or 3-Leg SGP Step-by-Step (Ordered <ol> List Snippet)
    ### H3: Step 1 -- Remove Single-Leg Sportsbook Vig (Shin Method)
    ### H3: Step 2 -- Compare De-Vigged Joint Range Against Quoted Payout
  ## H2: Frequently Asked Questions (Matches page-specific FAQPage JSON-LD)
```

---

## 4. Internal Linking Matrix

| Source Silo | Links UP to Parent | Links ACROSS to Companion Spokes | Links DOWN / to Money Page (Anchor Rules) |
|---|---|---|---|
| **Silo 2 (`/preview/nfl/*`)** | `/matchups` (`"All Week N NFL Matchup Briefs"`) | `/weather`, `/tools/line-movement` | `/packages` (`"Unlock the full Week N Slate Pack"` -- zero leaked picks) |
| **Silo 1 (`/tools/*`)** | `/tools` (`"All Quantitative Betting Calculators"`) | `/ev`, `/tools/no-vig-calculator`, `/parlay-mri` | `/record` (`"See live CLV & calibration audit"`) + `/pricing` |
| **Silo 4 (`/codex/*`, `/journal/*`)** | `/methodology` or `/academy` | Adjacent `/codex/0X` chapters + `/tools/*` | `/pricing` (`"Explore verified matchup intelligence"`) |
| **Silo 3 (`/record`, `/clv`, `/calibration`)** | `/record` | `/how-to-verify-a-record`, `/verify`, `/kill-ledger` | `/vs/tout-services`, `/pricing` |

*Strict Silo Guardrail:* Cross-link between Silos **only** on high-intent bridges (e.g., Matchup Preview -> Weather/Line Movement Tool -> Packages CTA; Codex chapter -> Interactive Calculator -> Record Proof). Do NOT site-wide footer-stuff all 80+ routes.

---

## 5. Scoped Schema Markup Priority (`JSON-LD`)

| Route Pattern | Required `@type` Stack | Critical Compliance Rules |
|---|---|---|
| Root `layout.tsx` | `Organization`, `WebSite`, `SoftwareApplication`, `Dataset` | Use canonical `SITE_URL`; remove `BreadcrumbList` & `FAQPage` from global head |
| `/tools/*`, `/ev` | `SoftwareApplication` + `WebPage` + 2-node `BreadcrumbList` | Include `applicationCategory: "SportsApplication"`, `operatingSystem: "Web"`, free `Offer` (`price: "0"`) |
| `/preview/nfl/*`, `/journal/*`, `/codex/*` | `Article` / `BlogPosting` + `SportsEvent` (preview only) + 3-node `BreadcrumbList` | Include `datePublished`, `dateModified`, `author`, non-pick environment summary only |
| `/faq`, `/methodology` | `FAQPage` + `BreadcrumbList` | Every JSON-LD `Question`/`Answer` MUST appear visibly in page DOM |
| `/packages`, `/pricing` | `Product` / `Offer` (`AggregateRating` only if backed by verified first-party reviews) | Keep official tickets paywalled; describe transparent access scope & pass discipline |

---

## 6. Technical Implementation & Crawl Budget Action Items

1. **Deduplicate `sitemap.ts` + Enforce Route Uniqueness Test:** Remove duplicate `/pricing` and `/picks` entries; keep bounded `SITEMAP_PREVIEW_CAP = 120` on active/upcoming `/preview/nfl/*` pages and exclude archived `FINAL` games from `sitemap.xml` (reach via `/record` pagination).
2. **Robots & AI Crawler Alignment (`apps/web/app/robots.ts`):** Already locks `/stats` to `isStatsPublic()` identically across `robots.ts` and `sitemap.ts` and explicitly allows `/llms.txt` and `/llms-full.txt` for `AI_CRAWLER_USER_AGENTS`. Preserve exact flag parity on any future dark routes.
3. **Canonical Consolidation for Cannibalized Aliases:** Set `alternates.canonical` or `308` permanent redirects from thin overlapping aliases (`/blog` -> `/journal`, `/performance` -> `/record`, `/board` & `/slate` & `/today` -> `/matchups` or explicit canonical tags) so link equity concentrates into one authoritative pillar per search intent.
