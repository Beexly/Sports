---
doc_role: spec
owner: gse-product
last_verified: 2026-12-01
---

# Phase 3: Product UX, Attribution, Media Fallback & Storefront Specs

All product surfaces strictly obey **F-6 (`PARTNER_POLICY.md`)**: zero sportsbook/DFS affiliate links, promo redirects, or rev-share.

## 1. SportSQL (`coral-lab-asu/SportSQL` pattern)
- Natural-language-to-SQL interface restricted to **certified read-only GSE views** (`hermes_ro` / `certified_stats_*`).
- Execution guardrails: AST/regex allowlist (`SELECT` only, reject DDL/DML/system catalogs), `LIMIT <= 200`, parameterized team/week filters, and cited provenance (`game_id`, `season`, `week`).

## 2. `/parlay-mri` Bet-Slip Parser + 16-Book Re-Pricer (`TailMe` pattern)
- User uploads bet-slip screenshot -> vision/OCR extracts `(player, market, line, leg_odds)` -> normalizes each leg via `deVigTwoWay()` (`packages/data-ingestion/src/propline-intake.ts`) and checks 16-book `/ev` fair-line snapshot.
- Outputs implied correlation-adjusted fair price, hold %, and per-leg CLV sensitivity — **strictly analytical**, zero bet-placement deep links or affiliate redirects.

## 3. Transactional & Attribution Stack
- **Transactional Email:** **Resend** (3,000 free/mo tier) + **React Email** templates for weekly slate briefings and settlement receipts.
- **Attribution Links:** Self-hosted/cloud `dubinc/dub` (24,136 stars, active) for internal content/social UTM attribution (never sportsbook affiliate redirects).
- **Social & SEO:** `gitroomhq/postiz-app` (29,400 stars) for scheduling slate recaps + Google Search Console Generative AI tracking (`open-seo` pattern; note `every-app/open-seo` returned GitHub 404 — build lightweight GSC API + AI Overview tracker internally).

## 4. Voice / Video Fallback (Post Fish Audio Nov 30 Window)
- **Primary Cloud TTS:** **Cartesia** (existing account, low-latency streaming).
- **Local/Open TTS Fallbacks:** `k2-fsa/OmniVoice` (2,214 stars, active) and `mrfakename/E2-F5-TTS` (5,271 stars, zero-shot voice cloning).
- **Video / Screen:** `siddharthvaddem/openscreen` (32,227 stars, TypeScript, active) for walkthrough recordings; programmatic video rendering (`revideo`, note `angelarose210/revideo` 404 — use `redotvideo/revideo` or Remotion if needed). Exclude `Wava.ai` (Real-Footage Doctrine).

## 5. 4th Storefront Candidate: DubClub
- Evaluate **DubClub** alongside `galaxysportsedge.com` (Stripe), **CapperTek**, and **Whop**.
- **F-6 Gate:** DubClub onboarding must disable all sportsbook affiliate/promo banners and pass `apps/web/lib/revenue/partner-registry.ts` review before activation.
