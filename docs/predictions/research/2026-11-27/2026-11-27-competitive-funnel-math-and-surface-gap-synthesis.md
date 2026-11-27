# Competitive Funnel, House-Rules Asymmetry, Pricing Math & Surface-Gap Synthesis

**Date:** 2026-11-27
**Bucket:** `docs/predictions/research/2026-11-27/`
**Governance & Compliance Boundaries:**
- **Source-Router & Clearance Discipline:** Strictly sanctioned, public, or licensed feeds only (`ESPN`, `NWS`, `Open-Meteo`, `nflverse`, `The Odds API`). All unauthorized scraping, bot-wall circumvention, or cookie-replay mechanics from external recon notes are explicitly rejected and excluded from GSE.
- **Polymarket Hold:** Polymarket remains under compliance hold (`polymarket-hold`). Exchange fee and implied-CDF formulas are documented solely as academic market-microstructure math (R&D reference), with zero market enablement or feed ingestion.
- **Copy Fence:** All customer-facing copy derived from this synthesis must remain free of fake win-rate banners, banned hype words (`lock`, `guaranteed`, `risk-free`), em-dashes, and internal pipeline jargon.

---

## 1. Highest-ROI Product & Acquisition Decisions (Ranked by Speed-to-Revenue)

### Decision A — Ship Live Public `/injuries` and `/movement` SEO Acquisition Pages (Replace `307` Redirects)
**Evidence (Task 8 Surface Audit):**
- GSE already outperforms Caesars on correlation (`/sgp-projections`, `/parlay-mri`) and every surveyed book on public weather (`/api/weather/game` with precip). The primary gap is **top-of-funnel distribution surfaces**, not modeling depth.
- `/injuries` (team-sorted injury & prop-invalidation board using already-ingested live Week 12 feeds) and `/movement` (public open-to-current line movement board) are the two highest-intent organic acquisition surfaces in the category, requiring **zero new data vendors**.
- **Action:** Replace the temporary `/injuries` and `/movement` `307` redirects with live, server-rendered, paywall-clean public pages featuring:
  1. Team-sorted Week 12 live `Out` / `Doubtful` / `Questionable` / `IR` designations linked directly to affected player-prop markets (`/injuries`).
  2. Open-vs-current spread and total line-movement table with weather flags and honest book-consensus framing — never "public money" (`/movement`).
  3. Above-the-fold conversion bar into the `$0` Free Whop War Room and `$39` Credit-Back Sunday Pack (`SHARP20` -> `$31.20`), plus a FanDuel-style 1-field offer email capture.

### Decision B — Add a 1-Field Offer-Driven Email Capture (FanDuel Mechanic) + Peel Off Caesars' Unheld Audience
**Evidence (Tasks 2 & 4 Audience + House-Rules Audits):**
- **Audience Map:** DraftKings (`3.38M` owned / `998K` Discord), Kalshi (`2.38M` owned / `848K` IG / `909K` TikTok), FanDuel (`1.86M` owned / `2.72M` store ratings), Underdog (`1.42M`), Covers (`1.02M` owned + `810,221` lifetime forum accounts — the #1 live message board), **Caesars (`194K` owned, `128K` IG, `63K` X, `17`-member subreddit, ZERO Discord, friction-heavy Rewards capture)**.
- **Softest Audience to Peel Off:** **Caesars bettors** — large bought reach, zero community retention, and brutal house-rule friction (`14-day` withdrawal hold after card deposits, `$10k/day` deposit+withdrawal wall, cash-out barred during palpable errors).
- **Highest-Converting Capture Mechanic:** FanDuel's single-field email input + single checkbox promising **concrete offers + alerts** (not vague "newsletter updates").
- **Action:**
  1. Deploy a reusable `OfferEmailCaptureBar` wired to `/api/email-capture` on `/packages`, `/injuries`, `/movement`, and `/ev` promising concrete value: *"Get Week 12 pre-inactives injury alerts + instant `SHARP20` ($31.20 Sunday Pack) & live +EV drop notifications."*
  2. Add a **Sportsbook House-Rules & Payout-Friction Comparison Table** on `/promotions` (unclaimed SEO territory from Tasks 1 & 2: payout ceilings, cash-out finality, withdrawal holds, promo rollover, and public VIP thresholds across FanDuel, DraftKings, Caesars, BetUS, Underdog, and Kalshi — strictly cited from public rules).
  3. Target Covers Forum (`810K` accounts) and Caesars-heavy X/IG football circles with free sharp line-shopping & house-rules transparency threads funneling to the `$0` Free Whop War Room.

### Decision C — Port Verified Mathematical Primitives to `intelligence/markets/` (R&D + Counting-Prop Upgrade)
**Evidence (Task 5 Pricing & Steam Engine + Task 7 Exchange Mechanics):**
1. **Counting-Prop Negative Binomial (`NB2`) + Poisson Boundary LRT + Shin (1992) De-Vig:**
   - Rate -> Empirical-Bayes shrinkage (`kappa = 6` toward market league prior) -> multiplicative opponent/pace/venue/rest adjustments -> `Poisson` vs `NB2` (`Var = lam + alpha * lam^2`) selected by boundary likelihood-ratio test (falling back to `alpha = 0` when Poisson suffices).
   - Exact conditional whole-number push math: `P(Over | no push) = P(X > L) / (1 - P(X = L))`.
   - Default de-vig upgraded to **Shin (1992)** exact favorite-longshot bias removal (alongside power/multiplicative/additive references).
   - **Calibration Guardrail (HARD):** Safe to use immediately for counting markets (`receptions`, `rush_att`, `pass_td`, `fg_made`, `sacks`) once fitted on historical counts; continuous right-skewed yardage normal models remain **R&D-only** until out-of-sample holdout calibration (`>= 1,000` legs, `ECE < 0.02`, beating de-vigged book Brier).
2. **Line-Movement / Steam Detector Sigma-Floor Fix:**
   - Scoring `z` against the **prior baseline window behind the velocity window** (instead of the active moving window) and enforcing a **`0.8x` median-spread sigma floor** prevents normal tick jitter from triggering false steam alerts (synthetic precision improved from `0.23` -> `0.893–1.00`).
   - Fire criteria: `|z| >= 4`, `|vel| >= 12 bps/s`, sign & imbalance agreement, `severity >= 70`, `90s` cooldown with displacement/severity escalation. Holdout-validate thresholds on live Odds-API tick history before gating live bets.
3. **Implied-CDF Representation (Task 7 Math Takeaway):**
   - Representing alternate prop ladders as a single unified **implied distribution (CDF)** rather than disconnected single-line rows directly solves Task 8's prop-ladder gap once alternate-line odds feeds are available via licensed providers.

---

## 2. Explicit Do-Not-Build List (Preserving Capital & Velocity)

Per Task 8's backlog audit and GSE's Uncompressed-Intelligence Zero-Waste Doctrine, **skip all of the following**:
- Live video streaming, custom order books, candlestick charts, Kalshi-style RFQ engines, native app rewrites, complex loyalty tier ladders, DFS contest lobbies, building a proprietary raw odds feed, or promo content farms.
- Any third-party sportsbook bot-wall bypass, unauthorized scraping, or cookie-replay tooling (strictly rejected).
- Polymarket market integration or promotion (`polymarket-hold`).

---

## 3. Verified Public House-Rules & Affiliate Matrix Reference (Tasks 1 & 2)

| Operator | Published Payout Cap & Breach Rule | Cash-Out Finality | Withdrawal Friction | Published VIP Tiers |
|---|---|---|---|---|
| **FanDuel** | `$1M`/bet; trimmed after the fact | May reverse cash-out settled in error | `3` business days published, no fee | L2 `1,000` / L3 `8,000` / L4 `28,000` pts + invite VIP |
| **DraftKings** | `$1.65M`; net payout breach **voided**; duplicate bets voided | May reverse cash-out settled in error | Standard verification | Silver `5,000` / Gold `25,000` / Diamond `90,000` / Onyx `175,000` |
| **Caesars** | `$3M`/customer/day; must pay published amount | Barred during palpable error; reversible on error | May refuse withdrawals `14 days` after card deposit; `$10k/day` wall | Gold `0` / Platinum `5,000` / Diamond `15,000` / Seven Stars `150,000` |
| **BetUS** | `$200k` parlay cap; singles discretionary | Discretionary; `10-25x` bonus rollover (`5x` free-play cap) | `72h` hold + method fees | Volume tiers (public referral outlier) |
| **Underdog** | `5,000x` multiplier; truncates payouts instead of rounding | Reversible on settlement error | `$4/mo` dormancy fee after 18 months | No public loyalty program |
| **Kalshi** (Exchange contrast) | Position-limit capped only | Final exchange exit trade | `10-day` deposit lock; `90-day` single-bank payout pin | Fee-schedule / LIP institutional model |

*(All terms cited from public regulator-filed or published operator rules as of Nov 2026; state-specific variants apply.)*

---

## 4. Addendum: PR #1310 Clean Scientific & Commercial Takeaways (2026-11-27)

> **Governance Decision:** Keep `PR #1310` (`intel/2026-11-27-plus`) **unmerged** as an external archive because it contains WAF-bypass scripts (`waf_bypass`, `caesars_break`, `underdog_pickem`), Polymarket rebate modules (`polymarket-hold`), and 19 MB binary SQLite databases. Extract strictly the verified empirical findings below:

1. **Empirical Vindication of GSE's Reasoning Doctrine (Static Prop Formula vs Correlation):**
   - On `n = 225` crc32-split out-of-sample holdout legs (`1,200` settled props, `573` priced), standalone static prop pricing lost cleanly to the market (`Brier 0.159` vs market `0.0024`). This confirms why GSE keeps standalone normal yardage models strictly gated (`RD_ONLY_NEEDS_HOLDOUT`) and refuses to price straight single-leg props off naive mean formulas.
   - By contrast, **game-script correlation (`pass% + rush%` `phi = +0.369`)** and **market hold dispersion (`4.44%` median vs `2.02%` p10)** confirm exactly where structural edge lives: **correlated SGP/script modeling, soft-book/line-shopping discrepancy scanning (`/ev`), and pass discipline**.
2. **Settlement-Source Transparency Wedge:**
   - Across `560` audited market series, only `41.4%` of settlement sources are publicly fetchable (`28.4%` paywalled, `14.1%` dead, `44.6%` ambiguous by construction).
   - GSE's public, zero-paywall Merkle commitment (`/record` + `/api/proof/receipts` with self-verifiable `sha256("leaf:" + pickId + ":" + payload)`) is a stark trust differentiator — highlight this directly on X, Covers, and Whop.
3. **Time-Bound Audience Acquisition Window (`2026-12-17` Underdog North Carolina Exit):**
   - Displaced North Carolina pick'em players ahead of Underdog's scheduled `2026-12-17` NC exit are actively looking for alternative multi-book +EV scanning and transparent NFL boards. Target NC football forums/X with `/ev` + `/promotions` (house-rules matrix) + `$0` Free Whop War Room.
4. **Promo-Math Realism:**
   - A nominal free bet at evens clears `-0.5%` after `2%` exchange commission; market-making LIP incentives tested negative EV at `6%` adverse selection across `186` markets. Focus GSE engineering capital strictly on customer-converting surfaces, live +EV discrepancy detection, correlated SGP/game-script reasoning, and verified Merkle settlement receipts.
