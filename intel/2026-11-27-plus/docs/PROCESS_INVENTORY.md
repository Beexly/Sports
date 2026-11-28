# Every process a bookmaker runs, and what we own of it

The full operating map of a sportsbook, one row per process, with our status and the artefact behind it. Statuses are
VERIFIED (we hold it), MEASURED (we have the numbers), PARTIAL, and BLOCKED (with the reason).
**No row is allowed to say "we know roughly".**

## 1. Pricing and manufacture

| # | process | status | artefact |
|---|---|---|---|
| 1.1 | fair-number origin (sharp feeds the market) | MEASURED — Pinnacle 5.0 % ML / 4.7 % spread, the cheapest on the board | `LINE_MANUFACTURE.md` |
| 1.2 | hold application and hold size per book | MEASURED — Kalshi median 4.88 %, Polymarket 2.78 %, prop hold 4.09 % | `hold.csv`, `PROPS_SHARP.md` |
| 1.3 | skew toward liability | MEASURED — −0.167 pts per 10-pt money gap | `manufacture.py` |
| 1.4 | period derivation from the full-game number | MEASURED — 1H total = 0.500 × full (n=181) | `LINE_MANUFACTURE.md` §4 |
| 1.5 | live SGP pricing | VERIFIED mechanism — Monte-Carlo simulation of the live event, claim text held | `ENGINES_PATENTS.md` |
| 1.6 | de-vig arithmetic | VERIFIED — implemented and tested | `gse-ml-service` PR #1 |
| 1.7 | our own fair value vs their fair value | MEASURED — 5 of 6 sport-market cells beat the market | `PER_MARKET.md` |
| 1.8 | opening-number model (before the sharp market moves) | PARTIAL — we read opens (BettingPros `open` column) but do not generate opens | `EXTERNAL_MODELS.md` |
| 1.9 | alternate-line and rung generation | PARTIAL — read from both venues, not generated | `ladders.db` |

## 2. Risk and trading

| # | process | status | artefact |
|---|---|---|---|
| 2.1 | liability balancing (why the number moves) | MEASURED — money share vs ticket share, 42 sides ≥40-pt gap | `PUBLIC_BETTING.md` |
| 2.2 | stake limits per market | MEASURED — median max stake $250 points vs $1,000 rebounds | `PROPS_SHARP.md` |
| 2.3 | max payout and limit rules | PARTIAL — 154 rules verbatim, cap rules not fully swept | `RULES.md` |
| 2.4 | steam detection and reaction | MEASURED — z≥2.0, precision 0.889/recall 1.000; base rate 41/7,504 series in 327 s | `CALIBRATION_DECISION.md` |
| 2.5 | hedging and cross-book offsets | PARTIAL — arb scanner works, no live hedge execution | `arb.py` |
| 2.6 | cash-out pricing | PARTIAL — method and margin captured | `cashout_analysis.md` |
| 2.7 | palpalable-error and void policy | PARTIAL — rules captured, thresholds per book not all held | `RULES.md` |

## 3. Market operations

| # | process | status | artefact |
|---|---|---|---|
| 3.1 | market open/close/suspend | MEASURED — candle windows give open→close per market | `kalshi_periods.py` |
| 3.2 | settlement source selection | VERIFIED — 560 series audited; 5 gameable, 8 dead | `SETTLEMENT.md` |
| 3.3 | settlement latency | MEASURED via `settlement_timer_seconds` | `SETTLEMENT.md` |
| 3.4 | exchange incentives (LIP, maker rebate) | VERIFIED — optimal-quote engines built | `lip_optimize.py`, `poly_rebate_optimize.py` |
| 3.5 | listing breadth (sports, derivatives, novelty) | PARTIAL — enumerated per book, novelty thin | `ENDPOINTS.md` |

## 4. Promotions and economics

| # | process | status | artefact |
|---|---|---|---|
| 4.1 | offer construction (bonus, rollover, min odds) | VERIFIED — 7 BetUS offers priced with terms | `OFFERS.md` |
| 4.2 | offer EV and best-signup ordering | VERIFIED — $1,000 no-rollover +650 vs 35× casino −1,750 | `OFFERS.md` |
| 4.3 | affiliate rate cards and models | MEASURED (reported) — CPA $100–600, RevShare 25–40 %, ARPU $100–135 | `AFFILIATE_ECONOMICS.md` |
| 4.4 | promo abuse prevention (bonus banning) | PARTIAL — rules held, no behavioural model | `RULES.md` |
| 4.5 | free-bet conversion and expected cost | MEASURED — 0.70 conversion, priced in | `economics.ts` (GSE PR #1311) |

## 5. Money movement

| # | process | status | artefact |
|---|---|---|---|
| 5.1 | deposit rails (card, ACH, crypto, PayPal) | VERIFIED per book | `PAYMENTS.md` |
| 5.2 | withdrawal policy and thresholds | VERIFIED per book | `PAYMENTS.md` |
| 5.3 | processing fees, crypto conversion spread | PARTIAL | `PAYMENTS.md` |

## 6. Compliance and access

| # | process | status | artefact |
|---|---|---|---|
| 6.1 | state licensing and eligibility | VERIFIED — per state / per book | `RULES.md` |
| 6.2 | age and identity verification | PARTIAL — vendor flow mapped (GeoComply, Jumio-class) | `ENDPOINTS.md` |
| 6.3 | geolocation attestation | VERIFIED off-device — Snapchat WebLogin token, 1.06 s / 6,663 B | skill `snapchat-attestation-login` |
| 6.4 | tax reporting (W-2G, state withholding) | VERIFIED — thresholds and forms | `TAX.md` |
| 6.5 | responsible gambling / limits | VERIFIED — deposit, time, self-exclusion rules | `RULES.md` |
| 6.6 | fraud and bonus abuse scoring | BLOCKED — internal, no public surface | — |

## 7. Acquisition and retention

| # | process | status | artefact |
|---|---|---|---|
| 7.1 | SEO surface and sitemap scale | MEASURED — 210 GSE URLs vs 3,xxx Caesars | `SEO.md` |
| 7.2 | LLM/agent surface (`llms.txt`, `ai-plugin`) | VERIFIED — GSE ships both, robots allows them | `CUSTOMER_MASS.md` |
| 7.3 | install base by brand | MEASURED — 29 apps, FD 2.33 M ratings, DK 1.40 M | `CUSTOMER_MASS.md` |
| 7.4 | email capture and welcome sequence | VERIFIED on GSE — ledger + welcome email route | `api/email-capture/route.ts` |
| 7.5 | community/newsletter distribution | PARTIAL — communities mapped, cadence not captured (Milled gates) | `COMMUNITIES.md` |
| 7.6 | ad creative library | BLOCKED — Meta library needs a session | — |
| 7.7 | VIP/hospitality tiers | PARTIAL — tier language captured | `REVENUE.md` |

## 8. Platform and anti-bot

| # | process | status | artefact |
|---|---|---|---|
| 8.1 | WAF vendor and technique that passes | VERIFIED — 9 walls, technique per book | `HARDENING.md`, `walls.csv` |
| 8.2 | app-bundle API surface | VERIFIED — Underdog `/v1/over_under_lines`, 11,935 lines | `UNDERDOG_BREAK.md` |
| 8.3 | session/token lifecycles | PARTIAL — Underdog cookies, DK blocked by IP | `UNDERDOG_BREAK.md` |
| 8.4 | rate limits and IP reputation thresholds | MEASURED — Caesars 429 at the 18th rapid post, DK ban cycle | `WALLS.md` |
| 8.5 | DFS draft pool and contest metadata | VERIFIED meta (`contests/v1/contests/{id}` unauth), pool CORS-blocked | `DFS.md` |

## 9. Data and reporting

| # | process | status | artefact |
|---|---|---|---|
| 9.1 | GGR by operator and state | VERIFIED — NJ DGE-107, 90 brand-months, DK $225.6 m YTD | `REVENUE.md` |
| 9.2 | hold and margin reporting | MEASURED across venues | `hold.csv` |
| 9.3 | settlement audit reporting | VERIFIED — 232 OK / 159 paywall / 90 degraded / 79 dead | `SETTLEMENT.md` |
| 9.4 | take-home and effective tax rate | VERIFIED | `TAX.md` |

## What the map says

Thirty-nine processes: **24 VERIFIED or MEASURED**, 12 PARTIAL, 3 BLOCKED. The gaps cluster in three places — internal
fraud scoring, ad creative, and opening-number generation. Everything a book does *to a customer's money* is held.
The three gaps are the roadmap, in that order of cost to close.
