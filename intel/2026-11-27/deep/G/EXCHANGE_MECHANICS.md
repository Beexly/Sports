# Exchange Mechanics: Kalshi vs Polymarket

**Compiled:** 2026-11-27 (UTC), against live docs and live API responses.
**Scope:** taker fee formula and rounding, maker fees/rebates, liquidity-incentive parameters, tick sizes
per price band, minimum order size, how settlement sources are named per series, lifecycle/close rules,
series taxonomy and market-type frequency, and the copyable design surface.

**Rule used throughout:** formulas are quoted verbatim with the URL they came from. Anything I could not
confirm against a live endpoint or a first-party doc is marked **UNCONFIRMED**. Numbers marked
`[live]` were read from the API on the compile date, not from a doc page — they are observable state,
not published policy.

---

## 0. Method and endpoint map

Everything below is reproducible. Endpoints actually exercised:

| Purpose | Endpoint | Result |
| - | - | - |
| Exchange state | `GET /trade-api/v2/exchange/status` | 200, `exchange_active: true`, 4 exchange shards |
| Series taxonomy | `GET /trade-api/v2/series?limit=200` (paged) | 17,186 series, 20 categories |
| Series detail | `GET /trade-api/v2/series/{ticker}` | 200 — returns `settlement_sources[]`, `contract_terms_url`, `fee_type` |
| Markets | `GET /trade-api/v2/markets`, `?series_ticker=`, `?category=` | 200 — `price_ranges`, `rules_primary`, `market_type` |
| Orderbook | `GET /trade-api/v2/markets/{t}/orderbook` | 200, `orderbook_fp` yes/no dollar ladders |
| Trades | `GET /trade-api/v2/markets/trades` | 200, per-trade `taker_outcome_side`, `is_block_trade` |
| Candlesticks | `GET /trade-api/v2/series/{s}/markets/{t}/candlesticks` | documented; OHLC per 1m/1h/1d |
| Schedule | `GET /trade-api/v2/exchange/schedule` | 200, standard hours only, no maintenance windows |
| Series fee changes | `GET /trade-api/v2/series/fee_changes` | 200, `series_fee_change_arr: []` on the day |
| Incentives | `GET /trade-api/v2/incentive_programs`, `/incentive_schedules` | 200 — full LIP parameter sets |
| OpenAPI spec | `GET https://docs.kalshi.com/openapi.yaml` (505 KB) | enums, field docstrings, min/max |
| Fee schedule PDF | `https://kalshi.com/docs/kalshi-fee-schedule.pdf` | 200 via browser (curl gets 429) |
| Polymarket docs | `docs.polymarket.com/**` `.md` | 200 |
| Polymarket Gamma | `https://gamma-api.polymarket.com/markets` | 200, 300 markets sampled |

Note on `/series/fee_changes` and `/events/fee_changes`: both exist and are public. Fee *policy* is
therefore machine-readable in advance — a scheduled change appears there before it takes effect.

---

## 1. Kalshi — fees

### 1.1 The taker formula (verbatim)

> "Trading fees are charged as a variable percentage fee of the expected earnings on an individual
> contract, which is calculated by multiplying the maximum potential earnings from the contract by the
> implied probability of making those earnings, or the price of the contract divided by $1. The current
> general fee charged for a trade in dollars is given by the following formula:
>
> $$\mathrm{fee s}=\mathrm{round\,up}(\mathrm{M}\times0.07\times\mathrm{C}\times\mathrm{P}\times(1-\mathrm{P}))$$
>
> P = the price of a contract in dollars (50 cents is 0.5)
> C = the number of contracts being traded
> M = the multiplier for each contract (default is 1 unless otherwise indicated)
> round up = rounds up such that the fee + positionCost is rounded to a centicent"
>
> — https://kalshi.com/docs/kalshi-fee-schedule.pdf, "Trading Fees", effective July 7, 2026

Restated: `taker_fee = ceil_to_6dp( 0.07 · M · C · P · (1−P) )`, ceiling applied at the sixth decimal
of a dollar. At P=0.50, C=100, M=1 the schedule's own table gives $1.75, which the formula reproduces
(0.07·100·0.25). The 0.07 factor is a category-uniform ad valorem; the `P(1−P)` term makes the fee peak
at the coin flip and vanish at the tails — the same shape Polymarket uses, at a higher constant.

Fee is charged **on the notional of the fill**, not on winnings, and only on liquidity-taking fills:
"Trading fees are only charged for orders that are immediately matched with orders sitting on the
orderbook" (same URL).

### 1.2 Maker fee (verbatim) — usually zero

> "fees = round up(M x 0.0175 x C x P x (1-P))
> …
> M = the multiplier for each contract (default is **0** unless otherwise indicated)"
>
> — same PDF, "Maker Fees"

0.0175 = 0.07 × 0.25, i.e. the maker rate is a quarter of taker. Because M defaults to 0, **the default
is that makers pay nothing**; a series opts in by carrying a maker multiplier. The API encodes exactly
this as the series `fee_type` enum:

> `fee_type`: `[quadratic, quadratic_with_maker_fees, quadratic_with_combo_maker_fees, flat]`
> "'quadratic' is described by the General Trading Fees Table, 'quadratic_with_maker_fees' is described by
> the General Trading Fees Table with maker fees described in the Maker Fees section,
> 'quadratic_with_combo_maker_fees' is the same maker-fee structure with a **0.5 maker multiplier**
> instead of 0.25, 'flat' is described by the Specific Trading Fees Table."
>
> — https://docs.kalshi.com/openapi.yaml, schema `FeeType` / `Series.fee_type`

Live distribution across all 17,186 series: `quadratic` 17,023 · `quadratic_with_maker_fees` 160 ·
`quadratic_with_combo_maker_fees` 3 · `flat` 0 on the day. So **99.07% of series charge makers nothing**,
and maker fees exist only where the exchange is buying depth on thin markets.

`fee_multiplier` is per-series and default 1. The published non-standard table sets some series to
taker 2 / maker 1 (`KXMVE` uncorrelated NFL combos) and a long list to **0/0 — fee-free**
(`KXBTCY`, `KXETHY`, `KXINXY`, `KXCPI`-adjacent range products, `KXLAYOFFSYINFO`, `KXELECTIRAN`,
`KXGREENLAND`). Fee-free is a demand-elasticity lever here, not a subsidy: it is applied to products
Kalshi is trying to seed.

### 1.3 Rounding (verbatim algorithm)

> "User balances have a target precision before and after every fill:
> * Direct member balances are aligned to `$0.0001` (`0.01c`)
> * Non-direct member balances are aligned to `$0.01` (`1c`)
> …
> **Net fee** = trade fee + rounding fee − rebate (always >= $0.00)
> …
> 1. Compute `trade_fee = ceil_6dp(model_fee)`
> 2. Compute `aligned_change = floor_precision(revenue - trade_fee)`
> 3. Compute `rounding_fee = (revenue - trade_fee) - aligned_change`
> 4. Add the rounding fee to the order's accumulator
> 5. Rebate accumulated rounding in increments of the user's target balance precision, capped so the
>    fill's net fee cannot be negative"
>
> — https://docs.kalshi.com/getting_started/fee_rounding

Key consequence: rounding is **not** a flat per-fill ceiling. It is an accumulator per order that carries
overpayment forward and refunds it in target-precision increments, so a 40-fill order converges to the
same cost as one 40-lot fill. The accumulator persists across taker→maker transitions of the same order
(same URL). Rounding therefore never becomes a de-facto fixed fee on small clips — the usual attack on
quadratic schedules.

### 1.4 Other fee facts

- Settlement fee: "There is no settlement fee." Membership: "There is no membership fee." (PDF)
- Settlement doc: "Settlement fees are zero for simple yes/no determinations but may apply for sub-cent
  scalar settlement." — https://docs.kalshi.com/getting_started/market_settlement
- Card deposits: "maximum fee of 2%", reducible "based upon standards applied fairly and uniformly" (PDF).
- FCM-routed users pay the FCM's own schedule on top (PDF).
- Perps is a separate, conventional bps ladder (12.0 bps taker at tier 0 down to 2.6 bps at tier 10) —
  out of scope here but in the same PDF.

---

## 2. Kalshi — ticks, minimum size, order types

Ticks are declared per market, not per product, in two machine-readable fields:

> `price_level_structure`: "Price level structure for this market, defining price ranges and tick sizes"
> `price_ranges`: "Valid price ranges for orders on this market" — array of `{start, end, step}` in dollars
>
> — https://docs.kalshi.com/openapi.yaml, schema `Market`

Four structures observed live, with a real market each:

| `price_level_structure` | Band | Tick | Example market |
| - | - | - | - |
| `linear_cent` | 0.00–1.00 flat | **1¢** | `KXHIGHNY-26NOV28-T59` |
| `deci_cent` | 0.00–1.00 flat | **0.1¢** | `KXRATECUTCOUNT-26DEC31-T9` |
| `tapered_deci_cent` | 0.00–0.10 and 0.90–1.00 | **0.1¢** | `KXPRESNOMD-28-DLEM` |
| " | 0.10–0.90 | 1¢ | " |
| `center_deci_edge_centi_cent` | 0.00–0.01 and 0.99–1.00 | **0.01¢** | `KXMVECROSSCATEGORY-…-UX2H57J64` |
| " | 0.01–0.99 | 0.1¢ | " |

The taper is the interesting one: long-shot tails get 10× finer granularity than the body, so the
sub-cent probability band where price discovery is hardest (0.5–5¢) is quoted at 0.1¢ while the
informative middle stays at 1¢. `center_deci_edge_centi_cent` extends that to 0.01¢ inside 1¢ of the
bounds — used for MVE combos, where a 0.1¢ move is a large relative probability change.

Order price fields are integer cents (`yes_price` min 1, max 99) or `*_dollars` fixed-point with 4 dp.

**Minimum order size: 1 contract.** `count` has `minimum: 1`, "Order quantity in contracts (whole
contracts only)"; `count_fp` allows fractional size down to a 0.01-contract granularity
(https://docs.kalshi.com/openapi.yaml, `CreateOrderRequest`, `FixedPointCount`). There is no
dollar-notional floor.

Time in force: `fill_or_kill`, `good_till_canceled`, `immediate_or_cancel`; `buy_max_cost` forces
fill-or-kill; `post_only` and `reduce_only` exist, so maker-only quoting is expressible. Self-trade
prevention on `reduce_only` is documented at the order level, and RFQ/block trading is a parallel venue.

---

## 3. Kalshi — how settlement sources are specified

Three layers, all public and all attached to the **series**, not the market:

1. **`settlement_sources[]` — structured `{name, url}`.** Schema docstring: "SettlementSources specifies
   the official sources used for the determination of markets within the series. Methodology is defined
   in the rulebook." (openapi.yaml, `Series.settlement_sources`). 17,173 of 17,186 series carry at least
   one entry — the 13 without are the multivariate/combo shells that inherit from their legs.
2. **`contract_url` / `contract_terms_url`** — a direct link to the CFTC product certification and the
   current contract terms PDF. Nothing about the contract is prose-only.
3. **`rules_primary` / `rules_secondary` on each market** — "A plain language description of the most
   important market terms" and "…of secondary market terms" (openapi.yaml, `Market`).

Three real texts, verbatim, showing the naming pattern:

**(a) Weather — single named vendor with a Kalshi-specific landing path**

> `rules_primary`: "If the maximum temperature recorded at New York City (CLINYC) for Nov 28, 2026, is
> greater than 59° fahrenheit according to The Weather Company, then the market resolves to Yes."
>
> `rules_secondary`: "Not all weather data is the same. While checking a source like AccuWeather or
> Google Weather may help guide your decision, the official and final value used to determine this
> market is the maximum/minimum temperature as reported by the Weather Company.
>
> Reading weather data
> Preliminary Weather Company data may be subject to rounding and conversion differences from the final
> reported value. …
> If it is determined in the sole discretion of the Exchange that there is a material error in the
> initial non-preliminary publication, Expiration may be held until the publication of a
> non-materially-erroneous data revision or until the Expiration Date, whichever comes first. If no data
> is available at the end of this period, all markets will resolve to the last fair price determined by
> Kalshi. Please note, a status of "Final" on weather.com/kalshi is provided for convenience only, and
> does not guarantee data to be error-free and thus exempt from the above."
>
> — `GET /markets/KXHIGHNY-26NOV28-T59`; `settlement_sources` = `[{"name": "The Weather Company",
> "url": "https://weather.com/kalshi"}]`

**(b) Crypto — named index plus a stated sampling method**

> `rules_primary`: "If the simple average of the sixty seconds of CF Benchmarks' Bitcoin Real-Time Index
> (BRTI) before 12 AM EST is above 70799.99 at 12 AM EST on Nov 29, 2026, then the market resolves to Yes."
>
> `rules_secondary`: "Not all cryptocurrency price data is the same. While checking a source like Google
> or Coinbase may help guide your decision, the price used to determine this market is based on CF
> Benchmarks' corresponding Real Time Index (RTI). At the last minute before expiration, 60 RTI prices are
> collected. The official and final value is the average of these prices."
>
> — `GET /markets/KXBTCD-26NOV2900-T70799.99`; `settlement_sources` = `[{"name": "CF Benchmarks",
> "url": "https://www.cfbenchmarks.com/data/indices/BRTI?ref=blog.cfbenchmarks.com"}]`

**(c) Party nominations — two institutional sources, one per side**

> `rules_primary`: "If Don Lemon wins and accepts the nomination for the Presidency for the Democratic
> party in 2028, then the market resolves to Yes."
>
> — `GET /markets/KXPRESNOMD-28-DLEM`; `settlement_sources` = `[{"name": "Republican Party",
> "url": "https://gop.com/"}, {"name": "Democratic Party", "url": "https://democrats.org/"}]`

The pattern to note: `If <measurable condition> according to <named source>, then Yes.` The source is a
**substantive element of the sentence**, not a footnote, and the URL is machine-readable next to it. The
secondary text names the *decoys* ("AccuWeather or Google Weather", "Google or Coinbase") and rules them
out, then handles error, revision and total-failure cases including a last-fair-price fallback. Series
also carry `additional_prohibitions[]` naming who may not trade — e.g. `KXUTHOMEPRICE`: "Persons who are
employed by any of the Source Agencies are not permitted to trade on the Contract."

Third-party-sourced price series additionally run through **live-data** endpoints with an explicit
staleness flag (`live_data_delayed`, "a missing flag does not by itself mean the data is current" —
openapi.yaml) and a published city temperature index "rounded to 0.01" whose minutes are voided when
"the index quorum failed".

---

## 4. Kalshi — lifecycle and close rules

Statuses, verbatim (https://docs.kalshi.com/getting_started/market_lifecycle):

| Status | Meaning |
| - | - |
| `initialized` | "Created but not yet open for trading. Transitions to `active` when `open_time` passes." |
| `active` | "Open for trading." |
| `inactive` | "Temporarily deactivated by the exchange. Trading is paused but the market has not closed." |
| `closed` | "Past `close_time`. No new orders accepted. Awaiting determination." |
| `determined` | "Result is known. Settlement timer is running." |
| `disputed` | "Result has been challenged. May be re-determined." |
| `amended` | "Re-determined after a dispute. Settlement timer restarts." |
| `finalized` | "Settlement complete. Positions have been paid out. Terminal state." |

- `initialized→active` and `active/inactive→closed` are implicit, time-driven, **no WebSocket event**.
- Reactivation cancels **all resting orders**; `close_time` can be pulled earlier `if can_close_early`.
- After `close_time`, "all order operations, including cancellations, are rejected with `MARKET_INACTIVE`".
- Determination sets `result` ∈ {yes, no, scalar}; a `settlement_timer_seconds` window then runs, during
  which the result is disputable. Live values: 5 s on a liquid NBA market, 500 s on a Fed-cut-count market.
- Settlement pays $1/contract; "Only net positions are settled (after netting)."
- Scalar **settlement floors** exist but are not live: "Settlement floors are not live yet. The launch
  timeline is TBA." Floor markets publish `settlement_floor_dollars`, free collateral as the floor rises,
  and cancel resting orders at/below the new floor — https://docs.kalshi.com/getting_started/settlement_bounds
- Exchange hours are 24/7 (`/exchange/schedule`: every weekday `close 00:00 / open 00:00`).

---

## 5. Kalshi — the liquidity incentive programme (LIP)

Fully published, CFTC-filed, and mirrored in the API. Program window: "effective upon Exchange notice,
and continue until the earlier of January 1, 2027, or the date that Kalshi amends or terminates"
(https://www.cftc.gov/filings/orgrules/rules07152610358.pdf, Appendix A — the July 15, 2026 tracked
amendment). CFTC filing is the auditable artefact; `kalshi.com/regulatory/notices` is the public board.

**Hard parameter caps (verbatim, same filing):**
1. "Time Period" ≤ 31 days; periods may overlap; must start/end on a non-fractional second
2. "Target Size" > 100 and < 20,000 contracts
3. "Discount Factor" ≤ 1.00
4. "Time Period Reward" ≥ $1 and ≤ $1,000 per calendar day

**Scoring (verbatim formulas):**

```
Score(bid) = Discount Factor^(Max(Reference Precision − Precision(bid), 0)) × Size(bid)
Normalized Qualifying Score(bid) = Score(bid) ÷ Σ_{b∈bids} Score(b)
Snapshot Liquidity Provider Score(user) = Σ Normalized Qualifying Yes Score + Σ Normalized Qualifying No Score
Payout(user) ≈ Time Period Liquidity Provider Score(user) × Time Period Reward
              × Non-excluded Snapshots / Total Snapshots
```

Mechanics: one snapshot per second at a **random moment within each second**. The `Reference Price` is
the level where cumulative size walking down from the best bid first reaches **one fifth of Target Size** —
so a lone top-of-book quote does not anchor it. Snapshots are **excluded** if the market is shut or if
either side lacks Target Size, and exclusions scale the payout down pro rata. Payout is floored at $1.00
per market-program and rounded down to the cent.

**Live parameter values** (`[live]`, `GET /incentive_programs`): `incentive_type: "liquidity"`,
`period_reward: 600000` (centi-cents = $60.00/window), `target_size_fp: "1000.00"`,
`discount_factor_bps: 5000` (= 0.5, so an order one tick off the reference keeps half credit, two ticks a
quarter), `window_days: 7`. Across schedules the reward is commonly 1,000,000 cc = $100/window. Reward is
`int64` in **centi-cents**; `incentive_type` is `liquidity` or `volume`.

**Eligibility (help centre, https://help.kalshi.com/en/articles/13823851-liquidity-incentive-program):**
excluded are "Kalshi affiliates and employees", "Introducing Brokers, FCMs, and their customers", and
"International, non-U.S. users"; the CFTC filing's redline shows market-maker-agreement holders were
removed from the exclusion list in July 2026. Entitlement is scored on *displayed* liquidity, paid even
when unfilled — "This program pays you for maintaining orders on the books that help other traders get
better prices, even if your orders don't get filled" — and paid via a daily credit run from ~06:00 ET.

Design notes worth extracting: the programme pays for **depth share, not volume**, so it cannot be farmed
by wash-trading through the spread; normalisation makes it share-of-book rather than absolute size, so a
small quoter is not crowded out; the two-sided gate means a market with one-sided depth pays nothing; and
the pro-rata exclusion multiplier makes an abandoned market self-taper. `all_markets` is the promise flag
— "When false the schedule is anticipated, not promised."

There is also a separate **market bug bounty** (help.kalshi.com/en/articles/13823852).

---

## 6. Kalshi — series taxonomy and market-type frequency

Full machine-readable dump: `taxonomy.csv`, 17,186 series, one row each
(`series, category, market_type, frequency, fee_type, fee_multiplier, settlement_source_1`).

Category counts: Sports 4,331 · Entertainment 2,660 · Elections 2,652 · Politics 2,646 · Financials 1,592 ·
Economics 931 · Climate and Weather 547 · Mentions 502 · Science and Technology 405 · Crypto 306 ·
Companies 161 · World 137 · Commodities 120 · Health 96 · Social 48 · Transportation 34 · Exotics 14 ·
Culture 2 · Business 1 · Education 1.

Frequency enum (`Series.frequency`, "no fixed value set here, but will be something human-readable"):
`one_off` 7,072 · `custom` 6,630 · `annual` 1,708 · `monthly` 551 · `daily` 449 · `weekly` 385 ·
`quarterly` 240 · `hourly` 97 · `fifteen_min` 54.

Market type: **`binary` only** — 17,186/17,186 series and 8,300+ sampled markets all binary. The enum also
carries `scalar` (openapi.yaml, `Market.market_type`), and scalar payout exists as a concept (settlement
bounds, `result: "scalar"`), but I could not retrieve a live scalar market to demonstrate: **UNCONFIRMED
as an in-production market type.** Multi-outcome events are built as ladders of binary strikes
(`KXHIGHNY-26NOV28-T59`, `KXBTCMAXY-26DEC31-109999.99`) rather than as one scalar market.

Structure notes: `KX`-prefixed tickers are the newer generation; 6,630 `custom`-frequency series and 2,660
Entertainment series are mostly auto-generated per-entity stubs (per city, per album, per product), which
is why the tail is so long. `frequency` and `category` are discovery metadata — the taxonomy that matters
for settlement is `settlement_sources`.

---

## 7. Polymarket — fees

### 7.1 Formula (verbatim) and rounding

> "Fees are calculated using the following formula:
> ```
> fee = C × feeRate × p × (1 - p)
> ```
> Where **C** = number of shares traded and **p** = price of the shares."
>
> "**Makers are never charged fees.** Only takers pay fees."
>
> "Fees are rounded to 5 decimal places. The smallest fee charged is **0.00001 USDC**. Anything smaller
> rounds to zero, so very small trades near the extremes may incur no fee at all."
>
> — https://docs.polymarket.com/trading/fees

Same `p(1−p)` shape as Kalshi, no ceiling (round-half to 5 dp), no per-order accumulator, and a
degenerate-case floor that lets dust trades through free. Fee is applied at match time by the protocol;
the caller does not put fee data in the order.

### 7.2 Rates by category (verbatim table)

| Category | Taker | Maker |
| - | - | - |
| Crypto — BTC 5-min & 15-min up/down | 0.05 | 0 |
| Crypto — all other | 0.01 | 0 |
| Sports, incl. NFL and CFB | 0.05 | 0 |
| Finance | 0.05 | 0 |
| Tech | 0.05 | 0 |
| Politics — elections | 0.05 | 0 |
| Politics — excl. elections and geopolitics | 0.01 | 0 |
| Economics · Culture · Weather · Mentions | 0.01 | 0 |
| **Geopolitics** | **0** | 0 |
| Combos | 0.05 | 0 |
| Other / General | 0.05 | 0 |

"Geopolitics markets are fee-free. Polymarket does not charge fees or profit from trading activity on
these markets." Combos always take the Combos rate regardless of leg categories — no blending.

Per-market truth lives in Gamma as `feeSchedule` `{exponent, rate, takerOnly, rebateRate}`. Observed
`[live]` across 300 markets: `rate 0.05` ×139, `rate 0.01` ×114, `rate 0.01 rebateRate 0.2` ×23, `null`
(fee-free) ×24. `takerOnly: true` on every non-null schedule; `exponent: 1` throughout — the exponent
field is unexercised, so a future super-linear schedule is possible without a schema change.

### 7.3 Rebates — makers

> "**Performance-based:** Your maker tier determines the percentage of taker fees generated by your
> eligible fills that you earn."
>
> "Standard rebates start at $200,000 in 30-day maker weighted volume."
>
> — https://docs.polymarket.com/programs/maker-rebates

| Tier | 30-day maker weighted volume | Rebate on taker fees your fills generated |
| - | - | - |
| None | < $200k | 0% |
| 1 | $200k–$1M | 3% |
| 2 | $1M–$4M | 7% |
| 3 | $4M–$10M | 10% |
| 4 | ≥ $10M | 15% |

Weighted volume `wV = C × p × (1 − p)`; "Only filled quantities count; there are no category
multipliers. Maker fills and taker fills count toward separate tiers." Paid daily in pUSD, $1 minimum
accrual, readable per-day per-market at `GET https://clob.polymarket.com/rebates/current`. Fee-free fills
earn no wV and no rebate. `rebateRate` (0.25 / 0.2 on live markets) is the schema-level column that
corresponds; it is set per market, so rebate generosity is tunable market-by-market.

### 7.4 Rebates — takers

A taker-side ladder on the taker's **own** fees, likewise 30-day wV, likewise paid daily in pUSD with a
$1 floor (https://docs.polymarket.com/programs/taker-rebates):

| Tier | 30-day wV | Rebate |
| - | - | - |
| None | < $200k | 0% |
| Gold | $200k–$1M | 10% |
| Platinum | $1M–$4M | 25% |
| Diamond | $4M–$10M | 40% |
| Obsidian | $10M–$75M | 50% |
| Onyx | ≥ $75M | 60% |

Rates apply prospectively only ("earlier trades are not recalculated"), notifications carry `rebateBps`.
A high-tier taker pays as little as 40% of headline — the effective taker schedule is a function of the
trader, not the market.

### 7.5 Liquidity rewards (separate from rebates)

Gamma `clobRewards[]` per market: `{rewardsDailyRate, startDate, endDate}`, plus market-level
`rewardsMinSize` (200 shares) and `rewardsMaxSpread` (1.5¢) `[live]`; 79/300 live markets carried an
active allocation, typically $6/day. So the LP subsidy here is a **max-spread + min-size filter with a
flat daily pot**, split by proximity — narrower than Kalshi's tick-decayed, share-normalised scoring, and
paid on resting size inside a spread band rather than on a tick-graded score.

---

## 8. Polymarket — ticks, minimum size, resolution, lifecycle

**Ticks** (https://docs.polymarket.com/market-data/market-details): `0.1`, `0.01`, `0.005`, `0.0025`,
`0.001`, `0.0001`; per market as `orderPriceMinTickSize` / `trading.minimumTickSize`; "an order price must
be a multiple of the active value." 0.0025 is restricted to World Cup advance/moneyline/spreads/totals.
Observed `[live]`: 0.001 ×286, 0.01 ×14 — i.e. a 0.1¢ default here too, but flat rather than tapered,
with a finer grid at the tails only where a market asks for it. No banding by price.

**Minimum order size:** 5 shares on all 300 sampled markets (`orderMinSize`); the SDK documents the same
field as "minimum USDC notional" (`minimumOrderSize`) with example `"5"` — units are ambiguous between
notional and shares: **UNCONFIRMED.** Orders below it are rejected.

**Resolution** (https://docs.polymarket.com/concepts/resolution): two mechanisms. Prediction markets go to
the **UMA Optimistic Oracle** — anyone proposes with a bond "typically $750 pUSD", 2-hour challenge
window, escalating to a DVM token-holder vote after a second dispute (24–48 h debate, ~48 h vote,
4–6 days total if contested). Up/down crypto markets resolve deterministically from a **Chainlink TWAP**
with no oracle vote. Required rule fields: resolution source, end date, edge cases. Clarifications are
posted onchain to a bulletin board contract and cannot change intent. Dispute incentive is bond-split:
winner takes their bond back plus half of the loser's.

**Rule-text pattern — the contrast is the finding.** Polymarket's `resolutionSource` is a *single
free-text URL* and is empty on 228/300 live markets; the sentence lives in `description` prose:

> "The primary resolution source for this market will be a consensus of credible reporting."
> — market `xi-jinping-out-before-2027`, no URL

versus a named one, where the source *is* the rule:

> "This market will resolve to 'Yes' if the price of Ethereum (ETH) reaches $5000.00 as per Coingecko
> (https://www.coingecko.com/en/coins/ethereum) within the market time frame, and 'No' otherwise."
> — archived market, `resolutionSource: https://www.coingecko.com/en/coins/ethereum`

Residual price fields: `umaBond: 500`, `umaReward: 5`, `resolutionMechanism: "oracle"`,
`resolvedBy: 0x157C…6a49`, `fallbackResolutionType: "none"`.

**Lifecycle:** `active`, `closed`, `acceptingOrders`, `endDate`, `closedTime`, `archived`, `deployed`.
"Trading stops — You can no longer buy or sell tokens for this market" at resolution; `closed` means
"Market has resolved or been closed, so no further trading is possible." Winning tokens redeem $1,
losers $0, 50/50 on an Unknown verdict. No settlement timer field equivalent to Kalshi's
`settlement_timer_seconds` — the dispute clock is protocol-level (2 h) rather than per-market.

---

## 9. Side-by-side

| | Kalshi | Polymarket |
| - | - | - |
| Taker fee | `ceil_6dp(0.07·M·C·P·(1−P))` | `C·feeRate·p·(1−p)`, 5 dp |
| Makers pay | No by default; 160 series opt in at 0.25×, 3 at 0.5× | Never |
| Free markets | ~50 named series at 0/0; geopolitics-equivalent n/a | Whole Geopolitics category |
| Rounding | Per-order accumulator, net never < 0 | Flat 5 dp, min charge 0.00001 |
| Tick | 1¢ default; 0.1¢ and 0.01¢ in declared bands | 0.1¢ default; coarser and finer on request |
| Min order | 1 contract (0.01 contract with `count_fp`) | 5 shares |
| Maker incentive | LIP: depth share, DF^ticks, ≤$1,000/day/market | Rebate % of own fees, 3–15%, ≥$200k wV |
| Taker incentive | none | Tier ladder 10–60% of own fees |
| Source spec | `settlement_sources[]{name,url}` per series + contract PDF | one free-text URL, often blank |
| Dispute | per-market timer, `disputed`/`amended` states | UMA bond 2 h, escalates to DVM vote |
| Settlement failure | last fair price | 50/50 Unknown |

---

## 10. What a competing venue or publisher can copy

### 10.1 The incentive design

Copy the **structure**, not the budget. Four properties make the Kalshi LIP resistant to gaming and worth
lifting wholesale:

1. **Pay for displayed depth, not fills.** Unfilled resting orders earn. This prices the thing you
   actually want (a tight book) instead of the thing that is easy to fake (volume).
2. **Normalise to share-of-book.** `Score ÷ Σ Score` per side means a $5k quoter competes with a $500k
   quoter inside its own tick band, so depth does not simply buy the pot.
3. **Grade by distance with a published decay.** `Discount Factor^ticks` with DF published per window
   makes "how tight" a price, and lets the venue dial tightness by moving one number (0.5 live) instead
   of rewriting eligibility rules.
4. **Gate on two-sidedness and scale by uptime.** No Target Size on both sides → snapshot void; payout
   × non-excluded/total, so a market that is only quoted when it suits the maker self-tapers.

Add the auditability layer: hard caps in the rule text (≤31 days, 100–20,000 contracts, DF ≤ 1.00,
≤$1,000/day), a per-market published schedule, and a regulatory filing per revision. Cap the programme
date (Jan 1, 2027) so it must be re-justified.

Polymarket's contribution is the other lever: **rebate the fee, not the book.** A `rebateRate` column on
the market, plus tier ladders on both sides, lets a venue run a fee holiday on one product without
touching others. Combining a Kalshi-style depth score with a Polymarket-style per-market rebate rate is
strictly better than either: depth score for price discovery, rebate rate for elasticity.

### 10.2 The rule-writing pattern that makes settlement auditable

Kalshi's three-part template is the most copyable artefact on either site:

1. **`settlement_sources[]` as data, on the parent object.** `{name, url}` next to the series, so the
   source is retrievable and diffable without parsing prose. A source change is a schema event.
2. **`rules_primary` as one falsifiable sentence** of the form `If <measurable condition> according to
   <named source>, then Yes.` No hedging, no "may", one comparison operator and one threshold.
3. **`rules_secondary` naming the decoys and the failure modes** — "not AccuWeather", "not Coinbase",
   plus rounding/preliminary cautions, a material-error clause with a revision hold, and an explicit
   last-resort fallback ("resolve to the last fair price determined by Kalshi"). Plus a
   `contract_terms_url` PDF for the legal layer and `additional_prohibitions[]` for who cannot trade.

The auditability comes from the source being an **operand** of the rule: a settlement can be checked by
re-reading one URL at one timestamp, and a wrong threshold is falsifiable before the event, not after.
Polymarket's `resolutionSource` field has the right slot but leaves it empty a quarter of the time and
falls back to "a consensus of credible reporting", which is unfalsifiable by construction. Copy the slot;
also enforce that it is populated, and pin a retrieval timestamp and a fallback tier for each source.

### 10.3 Where Kalshi's own structure leaks probability for free

The exchange publishes its own prior, and none of it is paywalled:

1. **The strike ladder is a published quantile grid.** A weather series lists `T59`, `T60`, …, a BTC
   series lists `T70799.99`, `T99999.99`. Enumerating a series' open markets gives the venue's implied
   CDF at the resolution boundary, for free, at quote precision — before anyone trades.
2. **`price_ranges` / `price_level_structure` announce where the venue thinks probability lives.** A
   series that gets `tapered_deci_cent` (0.1¢ tails) is declared a long-shot; one that gets `deci_cent`
   across the whole book (`KXRATECUTCOUNT`) is declared near-certain; MVE combos get 0.01¢ inside a cent
   of the bounds. Tick choice is a probability-density assertion.
3. **`settlement_timer_seconds` grades determination confidence** — 5 s on a liquid NBA game, 500 s on a
   Fed-cut-count market. A long timer on an ostensibly mechanical product is the venue admitting the
   source is contestable.
4. **The LIP schedule is a demand map.** `target_size_fp` says how much depth the venue wants and
   `discount_factor_bps` says how tight, per market, per window. Markets with a big target and a tight
   discount factor are the ones the venue expects to be thin — a free shortlist of mispriced books.
5. **`is_provisional`, `can_close_early`, `frequency`, and the 13 series with no source at all** signal
   how firm each listing is.
6. **The live indices themselves.** `/live-data/weather_index` returns the canonical minute series
   "rounded to 0.01" with quorum-failed minutes voided — the exact settlement input, in real time.

A competing venue can publish the same six surfaces deliberately and beat Kalshi on ordering: an
`/implied_distribution/{series}` endpoint that returns the strike ladder with de-vigged probabilities,
the tick band, the timer, and the source URL in one payload. Kalshi makes a publisher assemble that from
four calls; nobody ships it as one.

For a publisher, the counter-play is the mirror image: a page per series that renders the ladder as a
CDF, shows the source URL and its last-fetch time, and diffs the venue's own tick band against realized
volatility. That is a settlement-audit product built entirely from public data, and it is only possible
because the structure leaks.

---

## 11. UNCONFIRMED

- **`market_type: scalar` in production.** In the OpenAPI enum and in the settlement doc (`result` can be
  `scalar`); not observed in 8,300+ sampled markets across 520 series. Scalar settlement may be
  certification-only pending the TBA settlement-floor launch.
- **`flat` fee_type.** In the enum and referenced to a "Specific Trading Fees Table"; zero series carried
  it on 2026-11-27. The Specific table is in the fee-schedule PDF as the Non-Standard Fees list with
  0/0, 1/1 and 2/1 multipliers, but no series resolved to `flat`.
- **Polymarket minimum order units.** `orderMinSize: 5` on every sampled market reads as 5 shares; the
  SDK docstring calls the same field "minimum USDC notional". Not resolvable from public docs alone.
- **Polymarket `exponent` semantics.** Field exists on every `feeSchedule`, always 1; no doc states what
  a non-1 value does.
- **Kalshi taker fee on `flat` products** and how M composes with `fee_multiplier` when both are set:
  the PDF says M defaults to 1 "unless otherwise indicated" and the API field is per-series, but the two
  are not explicitly reconciled in any doc.
- **Whether `settlement_sources[]` is binding on a determination.** Described as "official sources used
  for the determination", but the material-error clause routes final authority to "the sole discretion of
  the Exchange". No doc states precedence.
- **Kalshi maker-fee revenue split / whether LIP is funded from fees.** The PDF does not say LIP is
  fee-funded; Polymarket states its rebates are explicitly fee-funded ("Maker rebates are funded by taker
  fees").
- **Polymarket rebate campaign overrides.** "An applicable maker rebate campaign can replace the standard
  rate" — the campaign parameters are not published on the page sampled.

## 12. Sources

Docs and filings: https://kalshi.com/docs/kalshi-fee-schedule.pdf ·
https://docs.kalshi.com/getting_started/fee_rounding · /market_lifecycle · /market_settlement ·
/settlement_bounds · /terms · https://docs.kalshi.com/openapi.yaml ·
https://help.kalshi.com/en/articles/13823851-liquidity-incentive-program ·
https://www.cftc.gov/filings/orgrules/rules07152610358.pdf ·
https://www.cftc.gov/filings/orgrules/rules10142633813.pdf ·
https://docs.polymarket.com/trading/fees · /concepts/resolution · /programs/maker-rebates ·
/programs/taker-rebates · /market-data/market-details

Live reads (2026-11-27): `api.elections.kalshi.com/trade-api/v2` — `/exchange/status`, `/series`,
`/series/{t}`, `/markets`, `/markets/{t}`, `/markets/{t}/orderbook`, `/markets/trades`,
`/exchange/schedule`, `/series/fee_changes`, `/incentive_programs`, `/incentive_schedules`;
`gamma-api.polymarket.com/markets`.
