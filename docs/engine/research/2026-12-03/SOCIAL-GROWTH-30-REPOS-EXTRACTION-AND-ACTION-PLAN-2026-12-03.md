# 30-Repo Social Growth, Distribution & Content Engine Extraction Plan (2026-12-03)

Date: 2026-12-03
Doctrine: `INGEST-AND-LEARN` + `DIRECT-TO-MIND/ENGINE`
Mind Feed Artifact: `brain/feeds/2026-12-03/social_growth_30_repos_mind_feed_2026_12_03.jsonl`

---

## 1. Purpose & Clean-Room Classification Rules

All 30 founder-supplied GitHub repositories were live-inspected via `gh api` on
2026-12-03 (0 archived repos). Every repo is classified under GSE's clean-room
and `INGEST-AND-LEARN` rules:
- **WIRE-NOW / BUILD-CLEAN-ROOM:** MIT, Apache-2.0, or CC0-1.0 repositories whose
  architecture, skills, or packages can be integrated directly or re-implemented cleanly.
- **SELF-HOST / LEARN-FROM:** AGPL-3.0, GPL-3.0, or `NOASSERTION`/`NONE` repositories
  that cannot be pasted verbatim into proprietary bundles, so we either study their
  patterns in clean-room (`LinkStack` -> native `apps/web/app/links/page.tsx`) or
  evaluate optional standalone self-hosting.
- **LEARN-ONLY (HIGH TOS/BAN RISK):** Unofficial Instagram/DM automation or OSINT scrapers
  where direct deployment risks permanent platform bans; only rate-limit/session
  hygiene patterns are learned.
- **SKIP-LOW-FIT:** Generic tutorials unrelated to GSE's sports intelligence funnel.

---

## 2. Full 30-Repo Inventory (Live GitHub Metadata Verified 2026-12-03)

| # | Repository | Stars | License | Last Push | Lang | Verdict | Primary GSE / Muse / Motif Role |
|---|---|---|---|---|---|---|---|
| 1 | `mvanhorn/last30days-skill` | 80273 | MIT | 2026-12-03 | Python | WIRE-NOW | 30-day Reddit/X/YT/TikTok social trend skill for Motif hooks |
| 2 | `DIYgod/RSSHub` | 47517 | AGPL-3.0 | 2026-12-04 | TypeScript | SELF-HOST | Unified RSS ingestion for beat writers, injuries, and social feeds |
| 3 | `gitroomhq/postiz-app` | 43010 | AGPL-3.0 | 2026-12-03 | TypeScript | SELF-HOST | Multi-platform scheduling queue + UTM campaign tracking architecture |
| 4 | `StevenBlack/hosts` | 31549 | MIT | 2026-12-03 | Python | WIRE-NOW | Ad-blocker hosts corpus validating our first-party `/ingest` PostHog proxy |
| 5 | `enescingoz/awesome-n8n-templates` | 26676 | NOASSERTION | 2026-09-12 | N/A | LEARN-FROM | Reusable n8n webhook-to-social trigger patterns |
| 6 | `qeeqbox/social-analyzer` | 24663 | AGPL-3.0 | 2026-11-08 | JavaScript | LEARN-FROM | Handle availability + brand footprint consistency auditor |
| 7 | `nexu-io/openmotion` | 18591 | Apache-2.0 | 2026-12-04 | TypeScript | WIRE-NOW | Reference video -> editable motion graphics for stat-card Reels/TikTok |
| 8 | `InstaPy/InstaPy` | 18467 | GPL-3.0 | 2026-10-26 | Python | LEARN-ONLY | High IG ban risk; learn backoff/cooldown envelopes only |
| 9 | `Datalux/Osintgram` | 16029 | GPL-3.0 | 2026-10-30 | Python | LEARN-ONLY | High IG ban risk; learn competitor engagement audit metrics only |
| 10 | `krillinai/OpenCreator` | 14677 | Apache-2.0 | 2026-12-02 | TypeScript | WIRE-NOW | Automated short-form clip formatting, captions, and dubbing workspace |
| 11 | `ScrapeCreators/social-media-research-skills` | 8743 | MIT | 2026-08-26 | Python | WIRE-NOW | Outlier hook detection + comment pain-point mining for Muse |
| 12 | `OpenSelena/libreget` | 7667 | GPL-3.0 | 2026-12-03 | Rust | LEARN-FROM | Local archival reference media fetcher for competitive breakdowns |
| 13 | `adrianhajdin/project_mern_memories` | 5122 | NONE | 2024-10-29 | JavaScript | SKIP-LOW-FIT | Generic MERN CRUD tutorial; GSE already on Next.js/Postgres |
| 14 | `cjhutto/vaderSentiment` | 5108 | MIT | 2026-03-02 | Python | WIRE-NOW | Zero-cost public narrative sentiment scoring (team/QB public fade) |
| 15 | `ZJU-REAL/Easel` | 5096 | Apache-2.0 | 2026-11-29 | Python | WIRE-NOW | Closed-loop Discover -> Create -> Publish -> Learn feedback architecture |
| 16 | `arxhr007/Aliens_eye` | 5088 | MIT | 2026-11-26 | Python | LEARN-FROM | Cross-network username claim scanner for `@galaxysportsedge` handles |
| 17 | `charlie947/social-media-skills` | 4861 | MIT | 2026-10-18 | Python | WIRE-NOW | 17 skills covering brand voice, Reel scripting, analytics, image prompts |
| 18 | `ericciarla/trendFinder` | 4131 | MIT | 2025-02-17 | TypeScript | BUILD-CLEAN-ROOM | Continuous breakout sports topic listener before TNF/Sunday slates |
| 19 | `Greenwolf/social_mapper` | 4106 | GPL-3.0 | 2022-02-25 | Python | LEARN-ONLY | OSINT face/profile correlation; low fit for GSE conversion |
| 20 | `MariaLetta/free-gophers-pack` | 4014 | CC0-1.0 | 2024-12-22 | Go | LEARN-FROM | CC0 mascot/pack asset design structure inspiration |
| 21 | `LinkStackOrg/LinkStack` | 3978 | AGPL-3.0 | 2026-12-02 | PHP | BUILD-CLEAN-ROOM | Shipped clean-room natively as `/links` UTM bio conversion hub |
| 22 | `growchief/growchief` | 3522 | AGPL-3.0 | 2025-10-13 | TypeScript | LEARN-ONLY | Aggressive outreach sequences; keep strict anti-spam compliance |
| 23 | `langchain-ai/social-media-agent` | 3076 | MIT | 2026-12-03 | TypeScript | WIRE-NOW | Human-in-the-loop post review queue before public posting |
| 24 | `cporter202/social-media-scraping-apis` | 2918 | NONE | 2026-11-30 | JavaScript | LEARN-FROM | Benchmark catalog for legal/public creator analytics endpoints |
| 25 | `ZeroLu/awesome-seedance` | 2898 | MIT | 2026-12-04 | Shell | WIRE-NOW | Video prompt craft recipes for pregame Reels & TikTok intros |
| 26 | `nygardk/react-share` | 2821 | MIT | 2026-10-12 | TypeScript | BUILD-CLEAN-ROOM | Zero-dependency UTM share intent patterns for `/record` & `/links` |
| 27 | `brightbeanxyz/brightbean-studio` | 2704 | AGPL-3.0 | 2026-11-17 | Python | SELF-HOST | Multi-platform formatting reference for single-pass content publishing |
| 28 | `MobileFirstLLC/social-media-hacker-list` | 2408 | CC0-1.0 | 2026-12-03 | Rust | LEARN-FROM | Master directory of distribution tools, UTM builders, and creator stacks |
| 29 | `antontarasenko/smq` | 1538 | Apache-2.0 | 2019-12-05 | TSQL | LEARN-FROM | SQL engagement-rate & cohort query idioms adaptable to Postgres |
| 30 | `Katzca/AutoSocial` | 1527 | MIT | 2026-06-10 | JavaScript | BUILD-CLEAN-ROOM | Local multi-account scheduling state machine without paid SaaS fees |

---

## 3. Immediate Implementation Roadmap Across GSE, Muse, and Motif

### Phase A (Already Landed on This Branch)
- **Bio-to-Checkout Hub (`/links`):** Inspired clean-room by `LinkStackOrg/LinkStack` and `nygardk/react-share`, `apps/web/app/links/page.tsx` consolidates every platform bio onto one UTM-tagging landing surface funneling directly into Free Whop War Room, `/packages`, `$39` Sunday Credit-Back, `/ev`, and `/record`.
- **Ad-Blocker & First-Party Attribution Resilience:** Guided by `StevenBlack/hosts`, verified first-party `/ingest` PostHog transport works cleanly and paired it with client dot-notation env resolution plus zero-PII first-touch referrer inference.

### Phase B (Muse + Motif Next Wave - MIT/Apache Skills)
1. **30-Day Viral Hook & Pain-Point Research:** Wire `mvanhorn/last30days-skill`, `ScrapeCreators/social-media-research-skills`, and `charlie947/social-media-skills` patterns into Motif's pre-slate X/TikTok/IG research loop so every stat card leads with validated NFL betting-crowd questions rather than generic copy.
2. **Closed-Loop Creative Feedback (`ZJU-REAL/Easel` + `langchain-ai/social-media-agent`):** Pair UTM-attributed PostHog funnel events (`landing_viewed -> checkout_started -> checkout_completed` broken down by `utm_source` & `utm_content`) with each social post so Muse promotes top-converting creative archetypes and drops zero-click formats.
3. **Zero-Cost Sentiment & Beat-Writer Stream (`cjhutto/vaderSentiment` + `DIYgod/RSSHub` + `ericciarla/trendFinder`):** Add clean public sentiment scoring and RSS beat-writer monitoring as non-commercial situational narrative inputs alongside the engine's Stage 2 review (strictly gated by existing conformal & conjunction discipline).
4. **Short-Form Motion Graphics (`nexu-io/openmotion` + `krillinai/OpenCreator` + `ZeroLu/awesome-seedance`):** Standardize 9:16 vertical pregame stat cards and quick-cut TikTok/Reels overlays with explicit `Free Whop War Room in bio` CTAs pointing to `/links`.
