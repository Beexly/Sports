# Deep Research v4: Sportsbook Structural Vulnerabilities, Generative Score-Distribution Calibration, Multi-League Prop Softness, and Compliant Growth Architecture

**Date:** 2026-11-28  
**Bucket:** `docs/engine/research/2026-11-28/`  
**Doctrine Alignment:** WIRE-FIRST SEQUENCING, INGEST-AND-LEARN (`research / learn-only` for external commercial references), UNCOMPRESSED-INTELLIGENCE ZERO-WASTE COST DOCTRINE, and FULL-GAME SNAP-BY-SNAP JEV + 5-STAGE ENGINE GATE.

---

## Executive Summary

This synthesis consolidates five core research pillars governing Galaxy Sports Edge (GSE) v6.0 market execution, probabilistic modeling, multi-league prop calibration, ledger governance, and compliant customer acquisition:

1. **Structural Sportsbook Vulnerabilities:** Retail sportsbooks are pricing clones anchored to a small set of true market originators (Pinnacle, Circa) while concentrating hold in derivative periods, low-limit props, and same-game parlays (`15-25%+` hold).
2. **Generative Score-Distribution Calibration v2:** Raw generative score models fail Brier evaluation when overconfident tails and missing regime transitions inflate Reliability error (`Murphy 1973`). Fixing calibration requires 1-parameter temperature scaling (`Guo et al. 2017`), variance alignment to Stern spread bands (`13.45-13.86` NFL; `12.0-12.5` NBA), explicit two-stage NHL OT/ENG kernels, and injury-guarded log-odds offset fusion (`w <= 0.45`).
3. **Multi-League Prop Calibration & 55,435-Quote Softness Map:** Strict Two-Calibrator decoupling isolates asymmetric Kalshi YES contracts (`a=0.792, b=-0.461`) from symmetric two-way sportsbook Over/Under props (`b=0` until `n>=1000` box-score settlements). Empirical quote mapping (`playerprops.ai`, `research / learn-only` per INGEST-AND-LEARN doctrine) exposes reproducible book-specific softness across NHL, NBA, CFB, NFL, and CBB.
4. **Three-Ledger Versioned Epoch Architecture:** Clean separation between Archived Epoch 1 (immutable forensic post-mortem), Hypothetical Walk-Forward Backtest (GIPS / SEC / Three-Leg Promotion Gate), and Merkle-sealed Epoch 2 `v6.0` live ledger prevents record contamination and preserves institutional auditability.
5. **Zero-to-10,000 Compliant Growth Flywheel:** FTC Section 5 + `16 CFR 255.5` compliant acquisition built on free interactive edge utilities (Promo EV, Parlay MRI, Fair-vs-Hold), a `0/1/3/5/10` double-opt-in referral ladder awarding **Credit-Back Replacement Slate Pass** rewards, Stripe SaaS billing vs Whop/DubClub community rails, and NJ DGE Vendor Registration alignment.

---

## 1. Structural Sportsbook Vulnerabilities

### 1.1 Originators vs. Clone Retail Books

Modern U.S. sportsbook pricing operates as a two-tier hierarchy:

- **True Originators (Price Discovery Engines):**
  - **Pinnacle:** Benchmarks sharpest global consensus across main markets (`5.0%` moneyline hold, `4.7%` spread hold) and special player props (`4.09%` median hold across `7,189` quotes / `1,510` two-way pairs; p10 hold `3.39%`). Pinnacle prices are `99.45%` static over `327s` intervals, then jump sharply and discretely on validated injury or lineup news.
  - **Circa Sports:** High-limit U.S. originator absorbing sharp early openers (notably Sunday/Monday NFL and NCAAF openers) before retail books replicate consensus moves.
- **Clone Retail Books (DraftKings, FanDuel, BetMGM, Caesars, Hard Rock, ESPN Bet):**
  - Retail books copy originator moves with variable latency, asymmetric vig shading, and risk-management skew toward recreational public action.
  - When a retail clone lags an originator jump or shades a secondary market to balance public handle, transient positive expected value (+EV) opens without requiring GSE to out-guess the closing main line blindly.

### 1.2 League-Specific Line-Shopping Asymmetry: NCAAF vs. NHL

Empirical single-book vs. multi-book walk-forward evaluations demonstrate that edge survivability differs radically by sport:

- **NCAAF (Secondary-Market Inattention & Structural Mispricing):**
  - Blind baseline models show `0.2466` Brier against `0.2631` market baseline on covered segments, while single-book walk-forward execution survives strongly (`+170-236%` ROI across individual retail books such as Book 69 at `+170.3%` and Book 15 at `+236.0%`).
  - Why: Large FBS slate breadth creates sharp-attention gaps on secondary totals, derivative windows, and Saturday/Sunday opener timing (`Sat 09:00/11:00/14:00 CT` and `Sun 18:30 CT` now unblocked in `noon-window-guard.ts`).
- **NHL (Pure Line-Shopping & Cross-Book Dispersion Effect):**
  - Single-book NHL execution loses `-22.9%` (at Book 15), whereas 12-book line shopping generates `+62.7%` ROI.
  - Why: High game-to-game parity, 2-way puckline/ML vig sensitivity, and low-scoring variance mean paying `-120` instead of `-108` wipes out true model edge. Multi-book best-price execution is mandatory for NHL.

### 1.3 Naive `0.500` Period Derivation, Limit Tiering, and SGP Tax Economics

1. **Naive `0.500` Period Derivation Error:**
   - Retail derivative pricers frequently derive `1Q`, `2Q`, `1H`, and `2H` prices by applying a naive `0.500` split to full-game projections without modeling first-script pace, two-minute drill asymmetry, third-quarter halftime adjustments, or late-game clock drain / intentional fouling / empty-net states.
   - Full-game snap-by-snap simulation naturally captures period-level scoring asymmetry instead of dividing full-game totals by `2` or `4`.
2. **Asymmetric Limit Tiering (`$1,000` vs. `$250`):**
   - Even at Pinnacle, `maxRiskStake` drops from `$1,000` on wide-limit volume props (rebounds, assists, threes, PRA) to `$250` on scoring props (points, shots on goal).
   - Retail books mirror this tiering: lower limits correlate with slower repricing and wider cross-book dispersion, requiring Kelly stake caps to scale proportionally (`limit_amount / $1,000`).
3. **SGP Hold (`15-25%+`) and State Tax Pressures:**
   - High state gross gaming revenue (GGR) taxes, including New York's `51%` GGR tax rate and Illinois's progressive/per-wager tax dynamics, structurally incentivize retail books to push Same-Game Parlays (SGPs) carrying `15-25%+` effective hold and correlation markups.
   - Standard single-leg de-vigged fair pricing cannot be extrapolated linearly into SGPs; correlation copula modeling (`sgp-copula.ts`) must enforce positive/negative joint dependence penalties and reject uncompensated correlation vig.

---

## 2. Why Raw Generative Score Models Fail Brier & How v2 Fixes It

### 2.1 Murphy (1973) Decomposition and Calibration Error

By Murphy's (1973) exact decomposition of the Brier score:

$$\text{Brier} = \text{Reliability} - \text{Resolution} + \text{Uncertainty}$$

where:
- **Uncertainty** is fixed by the base rate of the outcome (`p_bar * (1 - p_bar)`).
- **Resolution** measures how well predictions separate true winners from losers across probability bins.
- **Reliability** measures calibration mismatch: the squared distance between predicted bin probability and realized empirical win frequency.

Raw generative score simulators commonly achieve strong **Resolution** (ranking teams accurately) while suffering catastrophic **Reliability** penalties because simulated score spreads are under-dispersed, pushing predicted win probabilities too close to `0.0` or `1.0` in non-Gaussian tail regimes.

### 2.2 Temperature Scaling vs. Isotonic Overfitting (Guo et al., 2017)

- **Isotonic Regression Risk:** Non-parametric isotonic binning requires large sample sizes (`n >= 1,000+` settled picks per bucket) to avoid staircase overfitting, step discontinuities, and out-of-sample Brier degradation.
- **1-Parameter Temperature Scaling (`Guo et al., 2017`):** Dividing raw model logits `z` by a single learned scalar temperature `T > 1`:
  $$p_{\text{cal}} = \sigma\left(\frac{z}{T}\right)$$
  preserves monotonic ranking (zero loss in Resolution / AUC) while shrinking overconfident tail probabilities smoothly toward empirical win frequencies with minimal variance.

### 2.3 Variance Alignment to Empirical Spread SD (Hal Stern)

Hal Stern's canonical sports scoring benchmarks establish true game margin standard deviations of:
- **NFL:** `13.45-13.86` points
- **NBA:** `12.0-12.5` points

When a generative play-by-play or drive engine produces margins with SD materially below `13.45` (NFL) or `12.0` (NBA) because possession-level correlation or late-game variance is understated, implied moneyline and spread probabilities become systematically overconfident. Calibration v2 explicitly verifies empirical margin SD against Stern bands before applying logit temperature scaling.

### 2.4 2025-26 NHL Overtime & Empty-Net Goal (ENG) Two-Stage Transition Kernel

Naive Poisson goal models understate both regulation ties and 2-goal empty-net margins in NHL hockey. Incorporating observed 2025-26 NHL empirical parameters (`326` games):

- **Overtime (OT) Rate:** `25.7-28.1%` of NHL games reach OT/shootout (well above naive continuous-time Skellam assumptions when trailing-team pulling and point-protecting 3rd-period behavior occur).
- **Empty-Net Goal (ENG) Regime:** `0.40-0.42` ENGs per game, driven by:
  - ~`15%` probability of a 1-goal / tied late-game pull scenario triggering 6v5 play,
  - `70%/30%` 6v5 conversion/concession transition split (where empty-net concessions distort `-1.5` puckline and `O/U 5.5/6.5` total tails).

**v2 Fix:** Replace single-stage Poisson goal sampling with a **two-stage transition kernel** (regulation 5v5/special-teams intensity -> explicit 6v5 empty-net state -> 3v3 OT/shootout coin-flip/skill adjustment) so regulation ML, 3-way ML, puckline `-1.5`, and totals align simultaneously.

### 2.5 Log-Odds Offset Fusion vs. Raw Model Replacement

Evaluating raw NFL replacement (`w = 1.0` overriding market prior) on `n=47` games yielded `p=0.079` (statistically indistinguishable from noise and vulnerable to severe over-betting on small samples).

Following **Ranjan & Gneiting (2010)** and **Satopaa et al. (2014)** on optimal log-odds probability aggregation:

$$\text{logit}(p_{\text{fused}}) = \text{logit}(p_{\text{market}}) + w \cdot \left(\text{logit}(p_{\text{model}}) - \text{logit}(p_{\text{market}})\right), \quad w \le 0.45$$

with an explicit **Injury Shock Guard**:
- When a late quarterback, starting goalie, or high-leverage injury shifts market consensus beyond threshold after model lock, `w` shrinks dynamically toward `0` (deferring to live market discovery unless confirmed active roster state was ingested in Stage 1).
- Keeping `w <= 0.45` respects Layer 1 market efficiency while letting Layer 2 situational/generative reasoning move lines selectively where edge is structurally justified.

---

## 3. Multi-League Prop Calibration & 55,435-Quote Softness Map

> **Compliance & Provenance Notice (`AGENTS.md` INGEST-AND-LEARN):** Market microstructure benchmarks referencing `playerprops.ai` are strictly **`research / learn-only`**. No commercial redistribution, automated credential/session replay, or access-control/WAF bypass is permitted or used. GSE ingests aggregate statistical structure to understand cross-book pricing dispersion and generates independent analysis from verified internal simulations and licensed/public feeds.

### 3.1 Strict Two-Calibrator Decoupling Law

Never pool prediction-market binary event contracts and sportsbook player props into a single calibration curve:

1. **Calibrator A (Prediction Market Binary YES Contracts, e.g., Kalshi):**
   - Fitted parameters: slope `a = 0.792`, intercept `b = -0.461` in log-odds space:
     $$\text{logit}(p_{\text{true}}) = 0.792 \cdot \text{logit}(p_{\text{YES}}) - 0.461$$
   - Negative intercept (`b = -0.461`) reflects persistent favorite-longshot / retail YES over-bidding bias on binary YES contracts.
2. **Calibrator B (Symmetric Two-Way Sportsbook Over/Under Props):**
   - Enforce **zero intercept (`b = 0`)** by symmetry until `n >= 1,000` verified box-score settlements accumulate per league/stat family.
   - Reason: Allowing an unconstrained non-zero intercept `b` on small sportsbook samples (`n < 1,000`) falsely encodes Over/Under directional bias from sample noise or Kalshi YES contamination.

### 3.2 Five-League Cross-Book Softness Map (`55,435` Quotes)

Aggregating `55,435` prop quotes across five leagues reveals stable, book-specific pricing softness relative to market consensus fair:

| League | Total Quotes | Softest / +Residual Books | Tightest / -Residual Books | Structural Notes |
|---|---:|---|---|---|
| **NHL** | `23,448` | Hard Rock (`+0.22%`), ESPN Bet (`+0.20%`) | FanDuel (`-0.32%`) | Largest quote pool; `54 bps` Hard Rock vs FanDuel gap rewards multi-book shopping |
| **NBA** | `11,439` | BetMGM (`+0.18%`) | FanDuel (`-0.25%`) | `43 bps` BetMGM vs FanDuel separation on points/rebounds/assists |
| **CFB** | `9,560` (`2,635` weekday pairs) | ESPN Bet (`+0.08%`) | FanDuel (`-0.06%`) | `14 bps` spread across `2,635` weekday paired quotes |
| **NFL** | `4,641` | Hard Rock (`+0.09%`) | FanDuel (`-0.02%`) | Tightest major pro market; Hard Rock remains softest retail outlier |
| **CBB** | `6,347` | Directional low-n (`6..110`) | Directional low-n (`6..110`) | Sample size per book (`n = 6..110`) supports directional priors only, not hard weight overrides |

**Operational Takeaway:** Route prop execution verification against FanDuel / Pinnacle sharp benchmarks while prioritizing Hard Rock, ESPN Bet, and BetMGM for soft-line discovery when GSE's Stage 3-5 gate clears positive EV.

---

## 4. Three-Ledger Versioned Epoch Architecture

Mixing pre-fix legacy heuristic picks, walk-forward backtests, and live post-calibration picks into a single headline win-loss counter violates institutional audit standards and corrupts customer trust. GSE enforces a strict **Three-Ledger Versioned Epoch Architecture**:

### Ledger 1: Archived Immutable Epoch 1 + Forensic Post-Mortem
- Contains all historical pre-v6.0 / legacy picks frozen read-only with cryptographic hashes and explicit forensic annotations documenting root causes (e.g., heuristic confidence inversion, stale injury ingestion, uncalibrated solo-source picks, and the voided Nov 5 batch).
- Never edited, deleted, or blended into Epoch 2 live performance reporting.

### Ledger 2: Hypothetical Walk-Forward Backtest Ledger
- Governed by **GIPS (Global Investment Performance Standards)**, **SEC Marketing Rule `206(4)-1`** hypothetical performance disclosure principles, and GSE's **Three-Leg Model Promotion Gate**.
- Every backtest metric explicitly discloses:
  - Out-of-sample walk-forward window dates (zero future leakage),
  - De-vigged closing or timestamped execution benchmark,
  - Explicit `"HYPOTHETICAL BACKTEST -- NOT LIVE REALIZED PERFORMANCE"` labeling.

### Ledger 3: Clean Merkle-Sealed Epoch 2 (`v6.0`) Live Ledger
- Begins at a clean versioned epoch boundary (`v6.0`) where every published pick passes the full 5-Stage Engine Gate + Snap-by-Snap JEV Simulation.
- Each published slate generates a deterministic SHA-256 leaf hash rolled into an epoch Merkle tree (`sealedAt`, `modelVersion`, `marketLineTimestamp`, `fairProb`, `publishAllowed`) so every win, loss, push, and `PASS` is independently verifiable without retroactive editing.

---

## 5. Zero-to-10,000 Compliant Growth Flywheel

### 5.1 Legal, Regulatory, and Billing Guardrails

1. **FTC Section 5 & Endorsement Guides (`16 CFR 255.5`):**
   - Zero certainty-based outcome promises or zero-risk pick claims anywhere on web, mobile, social, email, or referral copy (strictly enforce trust-gate compliance).
   - All referral incentives and affiliate links must display clear, conspicuous material-connection disclosures (`16 CFR 255.5`) prior to click/signup.
   - All performance statistics must tie transparently to Ledger 1/2/3 boundaries without cherry-picking.
2. **Billing & Distribution Rails:**
   - **Stripe Analytics SaaS:** Primary billing rail for recurring research subscriptions, metered tools, and transparent receipt/refund compliance.
   - **Whop / DubClub Community Rail:** Complementary distribution channels for community-native buyers, synced via webhook entitlements without leaking paid tickets onto public surfaces.
3. **New Jersey DGE Affiliate Alignment:**
   - **Vendor Registration (`$0` filing fee):** Available for pure fixed-CPA / flat-fee marketing placements without revenue-share participation.
   - **Ancillary Casino Service Industry Enterprise (CSIE, `$2,000+`):** Required for percentage revenue-share (`RevShare`) sportsbook affiliate deals in NJ. Starting with fixed-CPA Vendor Registration avoids premature `$2,000+` licensing overhead while scaling initial traffic.
4. **Free-to-Play (F2P) Sweepstakes Cap:**
   - Any promotional F2P contest or sweepstakes must remain strictly under the **`< $5,000` prize pool cap** (with No Purchase Necessary / AMOE rules) to stay below state bonding/registration triggers (e.g., NY/FL `$5,000` thresholds).

### 5.2 Viral Free Utility Wedge & Referral Ladder

Instead of leaking paid picks for free, acquire top-of-funnel bettors with high-utility free calculators that demonstrate why sharp pricing matters:

1. **Free Viral Utilities:**
   - **Promo EV Calculator:** Quantifies true expected value of sportsbook bonus bets, profit boosts, and rollover traps (`(conversion - effective_rollover * hold) * 100`).
   - **Parlay MRI:** Decomposes multi-leg SGPs and parlays to expose true cumulative hold (`15-25%+`) and correlation drag.
   - **Fair-vs-Hold Visualizer:** Shows users the exact vig gap between retail books (Hard Rock, ESPN Bet, BetMGM) and originator fair lines.
2. **Double-Opt-In Referral Ladder (`0 / 1 / 3 / 5 / 10` Tiers):**
   - Verified double-opt-in referrals (email + confirmed account activation) unlock escalating non-cash platform credits culminating in the **Credit-Back Replacement Slate Pass** (never framed as an assured win or zero-risk outcome).
   - If a user's unlocked slate underperforms defined transparency thresholds, the **Credit-Back Replacement Slate Pass** issues a credit toward a subsequent slate rather than cash-back gambling promises.

### 5.3 High-Intent Community Seeding Plan

Target established, high-intent sports betting and DFS communities with data-backed educational posts (environment analytics, Parlay MRI teardowns, book hold audits) while keeping official picks paywalled:

- **`r/sportsbook` (`634k` members):** Weekly Parlay MRI and line-shopping dispersion breakdowns showing exact bps savings across NHL/NCAAF/NBA markets.
- **`Covers` (`810k` community):** Matchup environment dossiers (tempo, PROE, trench pressure rates, red-zone conversion) paired with free Fair-vs-Hold links.
- **`Underdog` (`338k` audience, zero platform loyalty):** High-churn pick'em players sensitive to payout multipliers and correlation rules; ideal target for Promo EV + Two-Calibrator prop education.

---

## 6. Immediate Implementation Checklist

1. **Cron Window Unblock (`apps/web/lib/cron/noon-window-guard.ts`):**
   - Enable Saturday NCAAF windows (`09:00`, `11:00`, `14:00 CT`), Sunday NCAAF opener (`18:30 CT`), Monday NFL opener (`08:30 CT`), and event-driven alert overrides (`GSE_ENABLE_EVENT_DRIVEN_ALERTS="true"` and `?eventAlert=1`) while keeping off-cadence Tuesday hours blocked.
2. **Calibration Pipeline Wiring:**
   - Keep Kalshi YES (`a=0.792, b=-0.461`) strictly decoupled from Two-Way Sportsbook Over/Under props (`b=0` until `n>=1,000`).
   - Enforce `w <= 0.45` log-odds offset fusion with injury shock guard and 1-parameter temperature scaling across NFL/NBA/NCAAF/NHL heads.
3. **Epoch & Marketing Gate:**
   - Seal Epoch 2 (`v6.0`) Merkle ledger cleanly and ensure all public/referral copy uses **Credit-Back Replacement Slate Pass** with `16 CFR 255.5` disclosures.
