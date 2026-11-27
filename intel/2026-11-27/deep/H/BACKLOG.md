# GSE vs the books — product-surface gap audit and ranked backlog

Audit date: 2026-11-27. Target: https://www.galaxysportsedge.com (live production).
Comparator set: FanDuel, DraftKings, Caesars, Covers, Kalshi — public, logged-out surfaces only.
Out of scope (already filed): checkout 503 on slate packs, blind `/go` redirect, og route cache, health disclosure.

Effort tiers: **S** = days, **M** = weeks, **L** = a season. "Borrow" = assemble from a source or dataset GSE already has, versus "build" = new pipeline/feed/spine.

---

## 1. What GSE already ships (audited, not assumed)

209 URLs in `sitemap.xml`. The live set is wider than the pitch: `/board` (99 documented passes), `/props` (watchlist with model prob vs market prob and trigger price), `/ev` (live PrizePicks/Underdog gap scanner, top-3 free), `/sgp-projections` (correlated cards, gated), `/parlay-mri` (free 2–3 leg correlation X-ray), `/weather` + `/api/weather/game` (NWS, 19 outdoor venues, `precipPct` included), `/record`, `/clv`, `/track`, `/trends`, `/stats` + `/stats/compare`, `/optimizer`, `/vault`, `/bookgrade`, `/tools/*` (7 calculators), `/data` (62-source licence registry), `/llms.txt`, `/.well-known/ai-plugin.json`.

So GSE is **not** short of pages. It is short of *market data surfaces that only a book or an aggregator can own*, and several of its strongest assets are gated or stubbed:

| Finding | Evidence |
|---|---|
| `LIVE` nav item is a dead end | `/live` returns 200 but client-redirects to `/board` (pregame). No clock, score or in-play price anywhere. |
| No injury/inactive surface | `/injuries`, `/injury-report`, `/depth-chart` all 404. "Inactives" appears only as prose inside `/props` rows. |
| No alternate lines | `/props` renders one line per prop; zero `alternate` markup in the page source. |
| Prop pages are not addressable | No per-player, per-market URL — everything funnels into one 10k-char `/props` table. |
| Line movement is a calculator, not a record | `/tools/line-movement` takes two odds you type; preview pages say "Line movement — Unlocks with Pro". |
| DFS is sample data | `/optimizer` states salaries/ownership "open when a licensed feed is connected"; currently labelled sample players. |
| Weather is outdoor-only | 19 venues, NWS, current hour only — no domes, no forecast, no per-game module on previews. |
| JSON exists but is not an API | Only `/api/board` and `/api/weather/game`; `/api/odds`, `/api/lines`, `/api/props`, `/api/events` 404. |
| No promo/boost surface | Only a `SHARP20` code and discounted packs. |
| No installable app | `manifest.webmanifest` 404, no app-store link in source. |

The strategic read: GSE's differentiation (pass doctrine, CLV ledger, correlation maths, licence registry) is intact and genuinely ahead of Caesars/Covers in places. The *distribution* surfaces — where a stranger lands from search, a phone tap or a partner feed — are the gap. Fixing distribution is cheap; matching books' data spines is not.

---

## 2. Gap matrix

`✓` GSE parity or ahead · `~` partial · `✗` absent. Links are the best public instance of each book's surface; full URLs and descriptions in `SURFACES.csv`.

| Surface | FanDuel | DraftKings | Caesars | Covers | Kalshi | GSE |
|---|---|---|---|---|---|---|
| Odds history / line movement page | ~ in-app only, "Stats" per game | ✓ inline movement block w/ timestamps | ✗ in-app only | ✓ per-book grid + live-odds trackers | ✓ 1D/1W/1M/ALL chart | ✗ manual calculator |
| Consensus / betting splits | ~ bet counts on SGP cards | ✓ handle % + bets % + steam flags | ✗ | ✓ pick % + counts, public money board | ~ volume only | ✗ |
| Injury / inactive feed | ✓ Research injury feed | ~ weekly article | ✗ | ✓ full league board | ✗ | ✗ (404) |
| Weather | ✗ | ✗ | ✗ | ✓ per-stadium wind/precip, dome-aware | ~ parametric cover | ~ outdoor NWS only |
| DFS optimiser + ownership | ✓ projections, salary, CSV | ~ lobby + articles | ✗ | ~ projections | ✗ | ✗ sample data |
| SGP builder + live correlation | ✓ tab, repricing, curated SGP, bet counts | ✓ tab + SGP boosts | ~ in-app | ~ built off own projections | ✓ cross-game combos | ~ free calculator, gated cards |
| Prop ladders / alternate lines | ✓ ALT RUSHING YDS, alt spread/total | ✓ alt spread/total, multi-TD ladders | ~ in-app | ✓ alt rung shown per prop | ✓ laddered strikes | ✗ |
| In-play view | ✓ scores, clock, live prices | ✓ | ~ in-app | ~ live trackers | ✓ live % + chat | ✗ dead link |
| Promo / booster surface | ✓ state-filtered hub, boosts, Rewards | ✓ opt-in boosts, pools | ✓ promos, profit-boost explainer | ✓ promo-code pages | ~ incentive badges | ✗ |
| Mobile-app-only features | ✓ apps, push, app offers | ✓ apps, Pick6 | ✓ app funnel | ✓ app alerts | ✓ app push | ✗ no PWA |
| Public API a partner could consume | ~ undocumented `_ak` JSON + RSS | ~ unauthenticated JSON (Akamai-gated) | ✗ | ✗ | ✓ documented REST + WS | ~ 2 undocumented routes |

---

## 3. Ranked backlog

Impact 1–5 (revenue: search capture, conversion, retention, affiliate) × ease 1–5 (S=5, M=3, L=1). Tier 1 = do next.

| # | Item | Impact | Ease | Score | Tier | Borrows | Effort |
|---|---|---|---|---|---|---|---|
| 1 | Public **line-movement page** (`/movement`, per game: open → current, delta, age, "which book moved") | 4 | 5 | 20 | 1 | open prices already stored — previews print "Opening spread", the Pro link is already wired | S |
| 2 | **Injury / inactive board** (`/injuries`, team-sorted, status-tagged, links to official NFL report + the affected prop) | 5 | 5 | 25 | 1 | the same public feeds already cleared in `/data`; official NFL report as source of truth | S |
| 3 | **Book consensus panel** on each preview: % of ingested books on each side, de-vigged, labelled "book consensus" not "public money" | 4 | 4 | 16 | 1 | `/bookgrade` + the odds ingestion that already powers `/stats` "Live Feeds 99" | S–M |
| 4 | **Promo / boost tracker** (`/boosts`, weekly, per book, affiliate-linked, expiry-aware) | 3 | 5 | 15 | 1 | hand-curation + existing `/partners` affiliate rails | S |
| 5 | **Per-player prop pages** with alternate rungs (`/props/[player]`), each rung a real URL | 4 | 3 | 12 | 2 | alternate markets from the existing odds vendor; templating from `/preview` | M |
| 6 | **Fix `/live` into a real in-play view** — clock, score, current price, EV flag | 4 | 3 | 12 | 2 | the odds+score ingestion already running for `/ev` | M |
| 7 | **Public API v1** (`/api/v1/board`, `/props`, `/movement`, keyed, documented, `llms.txt`-linked) | 3 | 3 | 9 | 2 | `/api/board` and `/api/weather/game` already return JSON | M |
| 8 | **Weather module on previews** (dome flag, hourly wind/precip, kicking note) — elevates the existing NWS feed | 3 | 3 | 9 | 2 | existing `/api/weather/game`; add indoor venue rows | M |
| 9 | **Prop hit-rate splits** (over/under by rest, home/away, favourite/dog) | 3 | 2 | 6 | 3 | `StatKing` stat tables already loaded | M–L |
| 10 | **PWA manifest + share targets** (installable, offline shell) | 2 | 4 | 8 | 3 | nothing external | S |
| 11 | **Ownership projections** on `/optimizer` (replace sample data) | 3 | 2 | 6 | 3 | licensed salary+ownership feed, or a public projection export | L |
| 12 | **SGP boost-style value framing** on `/sgp-projections` (show book payout vs joint fair, the PASS line) | 3 | 3 | 9 | 3 | already computed server-side; it is a render, not a model | S–M |
| 13 | **Liquidity/volume context** on `/ev` (how much is actually available at the gap) | 2 | 2 | 4 | 4 | vendor field, if present | M |
| 14 | **Free-to-play weekly contest** (pick'em vs the board, season leaderboard) | 2 | 2 | 4 | 4 | new spine: accounts + scoring | L |
| 15 | **Native apps** | 2 | 1 | 2 | 4 | new spine | L |

### The three cheapest wins (1, 2, 3 — all borrow structure)

1. **`/movement`** — the open prices are already in the preview payload; the page is a table sorting stored open against current, with a timestamp and a book column. Days, and it is the page type that ranks for "line movement" queries that GSE currently cedes entirely.
2. **`/injuries`** — a team-sorted board over feeds already whitelisted in `/data`, with each row linking to the prop it invalidates. Doubles as the missing context under `/props` and `/board`, and it is the single highest-intent page in the category.
3. **Book-consensus panel** — de-vig the prices already ingested, show the split across books, label it precisely ("share of tracked books on DEN -4.5") so it never gets confused with handle %. No new vendor, days not weeks.

All three slot under existing nav and reuse `/preview` rendering. None needs a new data contract.

---

## 4. Do not build

| Skip | Why |
|---|---|
| **Sub-second live odds streaming** | Needs a paid push feed plus a websocket spine; a solo site cannot keep latency parity, and GSE's edge is pre-kickoff selection, not reaction speed. Poll on a 30–60s cycle and say so. |
| **Real handle % / public money** | Books only publish their own book's splits; nobody sells a clean cross-book handle number. Ship *book* consensus and be explicit about the difference rather than implying public money. |
| **Native iOS/Android apps** | Two store cycles, review risk, release coupling for a one-person team. A PWA manifest gets install + offline + share in a day; revisit only if push alerts become the retention mechanism. |
| **Order book / depth ladder** | Only Kalshi has one because it is an exchange. Irrelevant to a picks desk; a depth chart of prices is noise next to a trigger price. |
| **Kalshi-style candlestick charting per market** | One chart library, four range buttons, per-market state — a season of polish for a surface the audience reads once. A single open→current sparkline covers 90% of it. |
| **Parametric weather "Cover"-style RFQ** | Kalshi's RFQ needs market makers. GSE has no quoting obligation to honour, so an RFQ screen would be theatre. |
| **Rewards / loyalty tiers** | Caesars and FanDuel run theirs on casino economics. GSE's equivalent is the season membership; a points system adds account surface without changing what anyone buys. |
| **Live chat / community / user leaderboards** | Moderation is a second job. Covers' consensus board is a decade of accumulated accounts; GSE cannot bootstrap it this season. Substitutes: the pass ledger and `/record`. |
| **A DFS contest lobby** | Salaries, contest sync, scoring and payouts are a product, not a page. Keep `/optimizer` as a lineup *builder* on someone else's salaries and never claim to be a contest site. |
| **Own odds ingestion / in-house feed** | The vendor already delivers; rebuilding ingestion to save a line item costs the season. |
| **Promo-code content farm** (Covers' 30-state promo matrix) | Real affiliate revenue, but it is a content operation. Ship one `/boosts` page first and only expand if commission justifies the writing. |

---

## 5. Sequencing note

Tier 1 (items 1–4) is roughly two weeks of solo work and converts four absent surfaces into four indexable, linkable pages that reuse data already in the building. Do those before anything in Tier 2 — items 5–8 each need a schema or feed decision, and item 11 is the only genuine L on the board.

Two guardrails while shipping: keep the "book consensus ≠ public money" distinction literal in the UI copy, and keep `/live` honest — if the in-play view slips past Tier 1, rename the nav item to "Board" rather than leave a link that lands on the pregame page.
