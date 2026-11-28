# Kalshi, Polymarket, Caesars & DraftKings Deep Intel and DEN @ PIT Board (2026-11-27)

- **Compiled UTC:** `2026-11-27T19:30:00Z` (ahead of Black Friday `DEN @ PIT` kickoff)
- **Bucket:** `docs/data-sources/research/2026-11-27/`
- **Execution Modules Landed:**
  - Read-only exchange/book intel suite: `scripts/ops/line_intel/` (`kalshi_engine.py`, `polymarket_engine.py`, `triangulate.py`, `spread_model.py`, `line_model.py`, `hunt.py`, `edge_engine.py`, `covers_engine.py`, `join_books.py`, `README.md`)
  - Prop & causal steam engines: `intelligence/markets/` (`props_model.py`, `move_detect.py`, `tests_props.py`, `test_markets_suite.py`)
- **Trainer Delta Feed:** `brain/feeds/2026-11-27/2026-11-27-exchange-mechanics-and-line-intel-delta.jsonl`

---

## 1. Rights, Clearance & Compliance Guardrails (`polymarket-hold` & `clearance-registry`)

Per `.gemini/config/skills/polymarket-hold/SKILL.md` and `.gemini/config/skills/clearance-registry/SKILL.md`, `apps/web/lib/data-sources/source-router.ts` remains **unmodified**:

| Router ID | Current `cleared` Flag | Status & Constraint |
|---|---|---|
| `polymarket-gamma` | `cleared: false` | **`compliance hold`** (`COMPLIANCE HOLD. Cron removed (3dfbc726). Re-enable only with counsel-approved registry entry permitting storage + commercial_display.`) |
| `kalshi-public` | `cleared: false` | **Uncleared candidate** (`Aspirational only until registry entry + terms clearance. Do not auto-select.`) |

- Zero build tickets, cron schedules, or `/api/cron/gamma` integrations are opened for Polymarket or Kalshi.
- All code placed in `scripts/ops/line_intel/` and `intelligence/markets/` is **read-only research/offline tooling** (`LEARN_AND_REASON_ONLY`).
- **Bundle Hygiene & Refusals:** All 11 out-of-scope attestation/session entries in the 9-part source bundle were refused before disk extraction; raw session cookies/tokens and APK-disassembly instructions were excluded/redacted from the repository.

---

## 2. Live 13:20 Board & `DEN @ PIT` Convergence (13:16-13:19 CT Snapshot)

### 2.1 Exchange-Ladder Spread Divergences (`hunt.py` vs Caesars Board)

`hunt.py` (executed 13:16) evaluated Caesars' posted spreads against Polymarket's empirical half-point margin CDF (`306` markets on the DEN fixture), depth-weighted against Kalshi. On two-way spreads with ~`4.5%` hold:

| Market | Fair Prob | Posted Prob | Gap / Edge | Note |
|---|---:|---:|---:|---|
| `Tampa Bay -2.5` (CAR @ TB) | `55.00%` | `51.69%` | **`+6.40%`** | Clears `4.5%` two-way hold |
| `San Francisco -2.5` (SEA @ SF) | `52.50%` | `50.50%` | **`+3.97%`** | Behind empirical ladder |
| `Minnesota -6.5` (ATL @ MIN) | `52.50%` | `50.74%` | **`+3.47%`** | Behind empirical ladder |

### 2.2 Intra-Book Moneyline-to-Spread Splits (`7 of 16` Games)

`spread_model.py` (`sigma = max(6.0, 13.4 + (total - 37.0) * 0.155)`) detected systematic intra-book divergence on `7 of 16` NFL games on Caesars' board where the moneyline implies a different handicap than the posted spread (6 explicitly named in the 13:19 status snapshot):

- `CIN`: `5.5 pts` gap
- `WAS`: `4.5 pts` gap
- `HOU`: `4.0 pts` gap
- `NYG`: `3.5 pts` gap
- `MIN`: `3.5 pts` gap
- `DEN`: `3.0 pts` gap (`ML implies -7.5, posted -4.5` in `books/INTEL.md`)

Operational thesis: the moneyline carries the sharper origin price while the spread absorbs retail liability skew; the shorter/stale side of the internal split is the candidate about to move.

### 2.3 `DEN @ PIT` Black Friday Board & Cross-Market Calibration

| Venue / Surface | Metric | Value | Microstructure / Consensus Context |
|---|---|---|---|
| **Kalshi** (`KXNFLGAME-26NOV27DENPIT`) | DEN mid | **`0.685`** | Moved `0.64 -> 0.69` over 2 days on `3.1M` contracts; DEN OI `609k -> 3.1M`; PIT `0.36 -> 0.32` on `791k`; touch imbalance `-0.84` (`14.9M` resting ask vs `1.3M` bid) |
| **Polymarket** (`nfl-den-pit-2026-11-27`) | DEN mid | **`0.685`** | Bid `0.68` / Ask `0.69`, **`2.28M`** resting on the bid; `306` half-point ladder markets |
| **Caesars** (`czr_tab.json` / `joint.json`) | DEN ML | **`0.7059`** (`1.4167`) | PIT ML `2.98` (`0.3356`); Caesars prices Denver ~2.1 probability points rich vs dual-exchange `0.685` consensus |
| **Covers** (`covers.json` #380078) | Spread / Total / Split | `DEN -4.5` / `37.0` | **`67%`** public consensus on `PIT +4.5`, `33%` on `DEN -4.5` |

Cross-board Caesars ML vs Kalshi mid divergences measured in `joint.json` / `books/INTEL.md` (`book_implied` vs `kalshi_mid`):
- `Arizona Cardinals`: Kalshi `25.50%` vs Caesars `26.32%` (`-0.82%`, pub `61%`)
- `Tampa Bay Buccaneers`: Kalshi `60.50%` vs Caesars `61.39%` (`-0.89%`, pub `33%`)
- `Minnesota Vikings`: Kalshi `75.50%` vs Caesars `76.47%` (`-0.97%`, pub `27%`)
- `Washington Commanders`: Kalshi `74.50%` vs Caesars `78.26%` (`-3.76%`, pub `39%`)

Lopsided Covers consensus splits (`>= 65%` on one side): `ATL +6.5` (`73%`), `IND +5.5` (`73%`), `BAL +6.5` (`69%`), `PIT +4.5` (`67%`), `SEA +2.5` (`67%`), `CAR +2.5` (`67%`), `NO +10.5` (`65%`).

---

## 3. Workstream A-H Synthesis

### Workstream G - Kalshi vs Polymarket Exchange Mechanics (Finished, Delivered)

Full reference in extracted `EXCHANGE_MECHANICS.md` (37 KB) and `taxonomy.csv` (`17,186` series across `20` categories).

| Dimension | Kalshi (`trade-api/v2`) | Polymarket (CLOB + Gamma) |
|---|---|---|
| **Taker Fee Formula** | `round_up(M * 0.07 * C * P * (1 - P))` to 6 dp (`ceil_6dp`; e.g., `$1.75` on `C=100, P=0.50, M=1`) | `C * feeRate * p * (1 - p)` rounded to 5 dp (min `0.00001 USDC`; Sports/NFL/CFB `0.05`, non-election/Weather/Econ `0.01`, Geopolitics `0`) |
| **Maker Fee** | `round_up(M * 0.0175 * C * P * (1 - P))` (`0.25x` taker), **`M` defaults to `0`** -> **99.07%** (`17,023 / 17,186`) maker-free; `160` `quadratic_with_maker_fees`; `3` combo (`0.5x`) | **Never charged** (`takerOnly: true` across sampled markets) |
| **Rounding** | Per-order rounding accumulator (`aligned_change = floor_precision`), rebates excess in target balance increments (`$0.0001` direct / `$0.01` non-direct) | Flat 5 dp per fill, dust `< 0.00001` rounds to zero |
| **Ticks** | 4 structures (`linear_cent` 1c, `deci_cent` 0.1c, `tapered_deci_cent` 0.1c tails / 1c mid, `center_deci_edge_centi_cent` 0.01c edge / 0.1c body) | Flat per market (`0.001` on `286/300` live sampled, `0.01` on `14/300`; `0.0025` for World Cup) |
| **Min Size** | `1` contract (`0.01` via `count_fp`), no USD floor | `5` shares (`orderMinSize`) |
| **Liquidity Incentives** | **LIP** (CFTC filed): pays for **displayed depth share** (`DF^ticks * Size`, normalized per side, two-sided Target Size gate `100 < T < 20,000`, `DF <= 1.00`, `<= $1,000/day`, random 1s snapshots; live sample `$60/7d`, `target_size_fp=1000.00`, `DF=0.5`) | Dual wV rebates (`wV = C * p * (1 - p)`): Maker `3%-15%` (`>=$200k` 30d wV), Taker `10%-60%` (`>=$200k` 30d wV), plus flat daily `clobRewards[]` (`rewardsMinSize=200`, `rewardsMaxSpread=1.5c`) |
| **Settlement & Disputes** | Structured `settlement_sources[]{name, url}` (`17,173/17,186` series) + falsifiable `rules_primary` + decoy-ruling `rules_secondary` + `contract_terms_url`; per-market `settlement_timer_seconds` (`5s` NBA vs `500s` Fed) + `disputed`/`amended` states | UMA Optimistic Oracle (`$750 pUSD` typical bond, 2h challenge -> DVM token vote) or Chainlink TWAP; `resolutionSource` URL empty on `228/300` live sampled markets |
| **Taxonomy & Leaked Priors** | `17,186` series (`Sports 4,331`, `Entertainment 2,660`, `Elections 2,652`, `Politics 2,646`, `Financials 1,592`); `100%` binary observed (`scalar` enum unconfirmed live). Public `/series/fee_changes`, `/incentive_programs`, `price_level_structure`, and strike ladders expose CDF & demand maps without auth | Gamma `feeSchedule {exponent, rate, takerOnly, rebateRate}` (`exponent=1` unexercised); `clob.polymarket.com/rebates/current` |

### Workstreams F & H - DraftKings Public JSON Schema & Product Gaps

- **F (Public Market Endpoint Observed in Browser Context):**
  - DraftKings live market JSON endpoint captured from page context:
    `https://sportsbook-nash.draftkings.com/sites/US-NJ-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets?isBatchable=false&templateVars=42648&eventsQuery=...`
  - Unauthenticated server-side `curl` requests to `sportsbook.draftkings.com` hit Akamai `403 Access Denied` (`edgesuite.net`).
  - `play.underdogfantasy.com` resolves to `custom.bnc.lt` and returns `404` across `/`, `/api`, `/api/v1`, `/graphql`, and `/.well-known/apollo/server-health`.
  - `sb-client-api.betus.com.pa/api/v1/` responds directly from curl with RFC9110 JSON validation schemas (`bannerCount must be at least 3`), while web edge enforces Cloudflare challenge.
- **H (Product Surface & GSE Gap Matrix):**
  - DraftKings DEN@PIT event page includes `Alternate Spread` (text index `8538`), `SGP` (`2065`), `Popular` (`2117`), and a multi-TD scorer ladder (`Nate Adkins 2 TD +14000`, `3 TD +4500`, `4 TD +16000`).
  - Scraped GSE's live sitemap route inventory (`206+` URLs in `H/routes.txt`) and probed 32 target surface paths (`grab.py`: `/props`, `/track`, `/trends`, `/parlay-mri`, `/sgp-projections`, `/optimizer`, `/weather`, `/clv`, `/calibration`, `/bookgrade`, `/vault`, `/stats/compare`, etc.) for competitive feature gap mapping.

### Workstream A - Affiliates & Acquisition Windows

- `caesars.com/myrewards/tiers` and `/program/` return HTTP `200` with reachable loyalty tier structure.
- `underdogsports.com/partner`, `/affiliate`, and `underdogfantasy.com/partners` all return `404` - Underdog manages affiliate acquisition off-platform.
- **Dated NC Acquisition Window:** Underdog's own site banner announces **exit from North Carolina sportsbook markets on `2026-12-17`** (`media@underdogsports.com`; Covers commercial desk `advertising@coversmedia.com`, `press@covers.com`).

### Workstream B - House Rules & Cash-Out Disclaimers

- Captured 80 KB of **DraftKings Massachusetts House Rules** (last updated `2026-11-18`) containing verbatim cash-out disclaimer:
  > *"...does not acknowledge or accept any liability whatsoever if the Cash Out functionality is not available"*
- FanDuel withdrawal/verification and Caesars T&C pulls were in flight at the 13:19 snapshot.

### Workstream C - Certificate Transparency, DNS & HTTP/WAF Map

- Collected CT logs (`crt.sh`, 4.7 MB across 7 apexes: `betus.com.pa`, `covers.com`, `draftkings.com`, `kalshi.com`, `underdogsports.com`, `caesars.com`, `fanduel.com`), DoH DNS (`cloudflare-dns.com`), and response headers:
  - **Caesars (`hz.txt`):** `AmazonS3` + `CloudFront`, HSTS (`max-age=31536000; includeSubDomains; preload`), CSP referencing `*.americanwagering.com`, `*.czrs.io`, `*.awswaf.com`, `*.geocomply.com`, `*.sportradar.com`, `*.betgenius.com`, `*.geniussports.com`.
  - **Covers (`covers_hdrs.txt`):** `Kestrel` + `CloudFront`, CSP explicitly permitting `widgets.kalshi.com/js/kalshi-embed-event.js` and `widgets.polymarket.com/` embeds alongside Sportradar widgets.
  - **BetUS:** Main web sits behind Cloudflare interactive/client-hint challenge (`HTTP/2 403` with `accept-ch:`), confirming intentional WAF enforcement rather than origin misconfiguration.

### Workstream D - Instagram Audience Benchmarks

- Captured IG meta descriptions: **DraftKings `420K` followers**, **FanDuel `268K` followers**; Covers and BetUS handles resolved.
- Brand-hygiene gap: `caesarssportsbook` on IG is an inactive `0`-follower shell; Caesars routes active brand presence through `caesarsentertainment`.

### Workstream E - Prop Pricing & Causal Steam Engines (`intelligence/markets/`)

- **`props_model.py`** (stdlib-only):
  - Three nested/matched families: `Poisson` (counts), `NegBin` (`Var = lam + alpha * lam^2`, nested Poisson via boundary LRT `fit()`), `NormalDist` (yardage with hard `sd_floor = 8.0`).
  - Empirical Bayes shrinkage toward games-weighted market prior (`load_season_csv`, `prior_strength = 6.0`).
  - Conditional no-push probabilities (`p_over`, `p_under`, `p_push`), four de-vig methods (`shin_devig` default, `multiplicative_devig`, `additive_devig`, `power_devig`), Brier / LogLoss / 10-bin ECE calibration (`calibrate`), and fractional Kelly capped staking (`kelly_stake`).
- **`move_detect.py`** (stdlib-only + SQLite `quotes`):
  - Causal rolling window (`window_s = 120s`, `vel_window_s = 20s` strictly excluded from baseline so moves do not dilute their own baseline).
  - Spread-coupled noise floor (`sigma = max(sd, 0.8 * median_spread)`), OLS velocity in bps/sec, order-book imbalance, bounded `0-100` `severity_of` composition, sign + book-side agreement, and per-`(market, direction)` cooldown with `severity_override` for genuine multi-leg steam.
- **Provenance & Verification Note:** `https://x0.at/tplk.zip` was refused on local DNS (`192.168.4.1`), so extraction fell back to the 9-part `sourceb.in` bundle, which trimmed `props_model.py` (`22,457` chars), `move_detect.py` (`5,355` chars), and `tests_props.py` (`253` chars in `main()`, while preserving all 47 closed-form `test_*` functions intact). The trimmed tails were reconstructed cleanly in `intelligence/markets/` and verified with `pytest -v intelligence/markets/` (**52 passed**: all 47 intact `tests_props.py` assertions + 5 `move_detect.py` tests) plus `move_detect.py selftest` (`precision=1.0`, `recall=0.8`, `f1=0.8889`). Upstream live full-archive pytest reported `68 passed, 0 failed`.

---

## 4. Late-Landing A-H Synthesis (`103`-File Benchmark Archive, `13:34 CT`)

1. **Caesars vs DraftKings & Covers Acquisition Funnel (`A`, `D`):**
   - **Caesars:** `128K` Instagram, `63K` X, `17`-member subreddit, no Discord, and an email-capture gate requiring a Caesars Rewards account first - contrasted with **DraftKings' `998K` Discord** and **Covers' `810,221` forum accounts (`123,451,020` posts)** (`r/fanduel`, `r/sportsbook`, `r/draftkingsbets`).
   - **Affiliate Portal Hygiene & Promos:** `BetUS` offers `100%` up to `\$2,000` on each of three deposits (`\$6,000` total, `15`-day cookie); `FanDuel` caps rev-share at `730` days (`partners.fanduel.com` failing TLS, `affiliates.fanduel.com` NXDOMAIN); `Caesars` holds commission `90` days (`unrecognized_name` on portal); `DraftKings` (`25-40%` rev-share) serves affiliate T&Cs via Google Form. Zero canonical live promo-code directory exists across operators (`COVERS350`, `CBSSPORTS2`, `FOXDYW`, `MAX60`, `UDPROMO` remain fragmented per affiliate).
2. **Payout Ceilings, Cash-Out & Vendor Single Point of Failure (`B`, `C`, `F`):**
   - **Payout Limits (`deep/B/TERMS.md`, customer-safe):** Caesars `\$3M`/day mandatory published payout (`"must pay the published amount regardless of the stated maximum"`), FanDuel `\$1M` (pays then trims overage), DraftKings `\$1.65M` (voids bet at ceiling), BetUS `\$200k` parlay ceiling with no cash-out mechanism. Cash-out is reversible at 4 of 5 sportsbooks; only Kalshi's exit is an irrevocable exchange trade.
   - **Vendor Dependency:** `GeoComply` is the shared single point of failure blocking wagering outright across DraftKings, Caesars, and FanDuel (with Caesars also running `Incode` alongside it).
   - **Book Access Profile (`F`):** `FanDuel` (`getMarketPrices?priceHistory=1` -> `previousWinRunnerOdds` live history) and `DraftKings` (`templateVars=88808` in page context) yield live prices; `BetUS` renders HTML odds server-side; `Underdog` exposes `api.underdogfantasy.com/v1/lobby` (`109 KB` slates) with pick'em pricing behind session `302` redirect to login.
3. **Model & Exchange Product Constraints (`E`, `G`, `DEN @ PIT` Prop Check):**
   - **Publish Safety (`E`):** NB2 counting model (fitted `alpha`, Poisson nested via boundary LRT) + Shin de-vig is publish-safe; Normal yardage (`sd_floor = 8.0`, prior weight heuristics) and `1 Hz` synthetic detector thresholds require strict empirical holdout validation before live deployment.
   - **Exchange Product (`G`):** `17,023` Kalshi series carry zero maker fee (`M = 0`), Polymarket makers are never charged, and Kalshi's strike ladders form a published CDF suited for a unified `/implied_distribution` research view (strictly offline until rights clearance).
   - **Black Friday `DEN @ PIT` Kalshi TD Board & DK SGP Check:** Kalshi anytime-TD mids (`Coleman 1+ 0.565`, `1.8%` hold on `724k` vol; `Warren 1+ 0.335`, `3.0%` hold on `354k`; `Waddle 1+ 0.225`, `4.4%` hold) multiply under independence to `0.565 * 0.335 * 0.225 = 4.26%` (**`+2248`** fair odds). DraftKings' `"Anytime TD Superstars"` SGP at **`+2000`** (`4.76%` implied) offers **`-10.6%` EV** relative to `+2248` even before any positive correlation - pass cleanly.
