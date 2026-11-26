# Deep Research Report & Actionable Wiring Plan: SGP/Prop Pricing, Competitive Landscape, NFL 3D Tracking & Cloud Credit Arbitrage (Late 2026)

**Date:** 2026-11-26  
**Workspace / Branch Baseline:** `origin/main` @ `5a38bb8ca`  
**Methodology:** Multi-source web retrieval (10 targeted `search_web` rounds), OpenAlex & OpenReview scholarly queries, Wave 1-3 local corpora (`5,753` OpenAlex works, `908` SportRxiv preprints, `252` IEEE TechRxiv preprints, `419` OpenReview papers, authenticated Kaggle `nfl-big-data-bowl-2027`), and direct static code inspection across GSE TypeScript and Python modules. Every claim separates **Verified Fact** vs. **Engineering Inference** and carries an evidence confidence tag (**High / Medium / Low**). Untrusted external content is treated strictly as data.

---

## Mandatory Service Notice: Google Developer Knowledge Lookup Status

In compliance with the `/google-cloud-developer:retrieving-developer-knowledge` verification contract:
- Both REST attempts using active `gcloud auth print-access-token` and `gcloud auth application-default print-access-token` against `https://developerknowledge.googleapis.com/v1/documents:searchDocumentChunks` returned **HTTP `403 PERMISSION_DENIED`** (`reason: SERVICE_DISABLED`, `service: developerknowledge.googleapis.com`, quota project `projects/galaxysportsedge`).
- `DEVELOPERKNOWLEDGE_API_KEY` is unset (`False`), and the local MCP transport is blocked by a Windows `PreToolUse` hook error (`exit status 255`).
- Therefore, **zero Developer Knowledge `documents/...` URIs were retrieved in this session**. The GCP Cloud Run L4 GPU & BigQuery cost bullets in Section 4 below come strictly from `search_web` (`cloud.google.com` grounding) and are explicitly labeled as web-search references rather than Developer Knowledge responses.
- **Unblock command (user project owner):**
  ```bash
  gcloud services enable developerknowledge.googleapis.com --project=galaxysportsedge
  ```

---

## Executive Summary

1. **Pillar 1 (SGP & Prop Pricing Microstructure -- High Confidence):** State regulatory filings (NJ DGE, MD, NY, IL) confirm parlay/SGP holds structurally run `19%-24%+` (occasionally spiking toward `29%`) versus `~4.55%` on standard `-110` straights, lifting aggregate book holds to `9%-11%` as parlays hit `25%-30%+` of handle. GSE already possesses strong building blocks (`BK-589` Shin de-vig, `BK-591` Frechet-Hoeffding + Clayton SGP copula, `BK-579` Cross-Venn-Abers, `BK-583` SmoothECE, and TS `evaluateFiveRegimeRVineSgp`), yet static inspection exposes **4 high-leverage gaps**: raw un-devigged legs in `apps/web/lib/tools/sgp-frechet-hoeffding.ts` (L46-59), an artificial `0.28` ceiling in `packages/prediction-engine/src/nfl/sgp-copula.ts` (L90), dual `hi = 0.5` Shin bisection divergence in `apps/web/lib/data-sources/neon-odds-devig-loader.ts` (L65, L207), and unwired `BK-579`/`BK-583` epistemic checks in `scripts/ops/compile_official_confidence_card.py` (pinned by 45 local TDD-Red tests).
2. **Pillar 2 (Competitive & Regulatory Exchanges -- High Confidence):** Incumbent betting SaaS platforms monetize screen-scraping arbitrage (`OddsJam`, `$199-$499/mo`) or consensus modeling (`Unabated`, `$99-$799/mo`), while peer-to-peer CFTC Designated Contract Markets (`Kalshi`, `Novig`, `ProphetX`) compress pre-game vig toward `0%-2%` (`Novig` `$0` pre-game straights; `ProphetX` `2%` net winnings; `Kalshi` `Rate * Contracts * p * (1-p)`). Whop subscriptions (`$10-$50+/wk`, Discord/Telegram gating, Content Rewards clipping) validate GSE's moat: **do not fight screen-scrapers on closing arbitrage**; win on **Layer-2 situational reasoning, SGP correlation edge, and audited pass discipline (`no-bet` honesty)**.
3. **Pillar 3 (NFL 3D Tracking & Pre-Snap Motion -- High Confidence):** Big Data Bowl 2025 (pre-snap motion + defensive shell tells; transformer architectures), BDB 2026 (in-air ball-flight trajectories + defender closing physics), BDB 2027 (confirmed live via authenticated Kaggle discovery), and Hawk-Eye optical skeletal pose unlock kinematic features unavailable in box-score aggregates: hip-flip deceleration, QB arm-slot kinematics under pressure, and coverage-shell rotation velocity with field-symmetry flip augmentation.
4. **Pillar 4 (Non-Dilutive Cloud Credits & Zero-Waste Compute -- High Confidence):** GSE can stack non-dilutive startup credits across Google Cloud (`$2k` Start up to `$200k`/`$350k` funded), AWS Activate (`$1k-$5k` Founders up to `$200k+`), Microsoft Founders Hub (up to `$150k`), NVIDIA Inception (free program + partner pathways), Cloudflare for Startups (`$10k` bootstrapped to `$350k` partner-backed for R2/Workers/D1), Modal, and OpenRouter free endpoints -- directly reinforcing GSE's Uncompressed-Intelligence Zero-Waste Cost Doctrine while moving multi-MB corpus JSON blobs out of git packs onto Cloudflare R2.

---

## Pillar 1: SGP & Player-Prop Correlation Pricing, Hold Microstructure & Conformal Edge (2025-2026)

### 1.1 Regulatory Hold Anatomy & Sportsbook Pricing Engines `[Verified Fact | High]`
- **Straight vs. Parlay Hold Divergence:** A standard balanced `-110 / -110` straight bet carries `~4.55%` theoretical hold (`2 * 0.5238 - 1 = 0.0476` overround; `0.0476 / 1.0476 = 4.55%` hold). State commission disclosures from New Jersey (NJDGE) show parlay/combination holds regularly clearing **`19%-24%+`** (with anomalous monthly spikes near `29%`), Maryland reporting **`19%-23%`**, and NY/IL aggregate win rates creeping into **`9%-11%`** as parlay/SGP handle expands to **`25%-30%+`** of market volume.
- **Commercial SGP Pricing Mechanics:** Major US books rely on dynamic simulation engines (e.g., DraftKings / Angstrom Monte Carlo game-state simulations, FanDuel SGP+ correlation engines) that price joint leg multipliers using internal marginal curves, asymmetric correlation haircuts, and compounded multi-leg vig. Because consumer demand overweights "narrative alignment" (QB Over + WR1 Over + Game Total Over), books selectively apply hidden correlation taxes (`hiddenVigTaxPct`) that often exceed `15%-30%` on popular public combos while leaving mispriced negative-correlation or 1Q/IDP niche combos relatively soft.

### 1.2 Copula Choice, Tail Dependence & "Colliding Narrative" Errors `[Verified Fact + Inference | High]`
- **Gaussian Copula Flaw:** A Gaussian copula exhibits **zero upper and lower tail dependence** (`lambda_U = lambda_L = 0`) for any correlation `|rho| < 1`. In NFL scripts, extreme game environments violate Gaussianity:
  - **Shootout / Pace Explosion (Upper Tail `lambda_U > 0`):** Two-minute offense + pass-funnel scripts pull QB Pass Yards, WR1 Receiving Yards, and Game Total Over simultaneously into the upper tail (`Gumbel` copula `lambda_U = 2 - 2^(1/theta)`).
  - **Grind / Blowout / Weather / Early Injury (Lower Tail `lambda_L > 0`):** Rain/high wind or an early QB/WR hamstring knock drags correlated volume legs jointly toward zero (`Clayton` copula `lambda_L = 2^(-1/theta)`).
- **R-Vine & Asymmetric Copulas:** Fitting multi-regime Vine copulas (C-Vine / R-Vine) across game regimes avoids both Gaussian tail blindness and single-parameter symmetry. Note `[Inference]`: Student-t copulas add symmetric tail dependence (`lambda_L = lambda_U`), which still misprices NFL asymmetry where upper-tail shootouts (QB+WR1+TE1) and lower-tail weather/injury busts differ structurally from blowout script flips (RB1 Overs paired with WR Under).
- **GSE Code Audit Finding:**
  - `packages/prediction-engine/src/nfl/sgp-copula.ts` (L253-325) implements `highamNearestCorrelation` + a 5-regime 1-factor R-Vine evaluator (`evaluateFiveRegimeRVineSgp`), **but** L293-307 mixes heuristic linear offsets (`pj + 0.18 * rotSign * load * (v0 - 0.5)`) instead of exact copula conditional CDF partial derivatives `dC/dv`, and L90 in `jointThreeLegExceedance` hard-caps output at `Math.min(0.28, upperBound, ...)` -- falsely clipping valid heavy-favorite 3-leg parlays (e.g., three `-300` legs where independence is `0.75^3 = 0.4219` and Frechet lower bound is `0.25`).
  - Meanwhile, `apps/web/lib/tools/sgp-frechet-hoeffding.ts` (L46-55) computes Frechet bounds directly from **raw vig-inflated** `americanToImpliedProb` values and linearly interpolates (`independent + lambda * (upper - independent)`), omitting de-vigging completely.

### 1.3 De-Vig Taxonomy, Favorite-Longshot Bias (FLB) & Alt-Prop Ladders `[Verified Fact | High]`
Four standard de-vig models behave starkly differently once alt-prop ladders introduce extreme `-400 / +320` skew (`Shin 1993`; OpenAlex `W7212053948` 2026, *The profit-bias identity in sports betting*; OpenAlex `W4417327474` 2025, *Domain-Driven Identification of Football Probabilities*):

| Method | Mechanism | Behavior on Balanced `-110/-110` | Behavior on Skewed Alt Props (`-450/+310`) | GSE Status |
|---|---|---|---|---|
| **Additive** | Subtracts `overround / n` equally | Good (`0.50 / 0.50`) | **Broken** -- drives longshot prob negative | Avoid |
| **Multiplicative** | Divides by `booksum` | Good (`0.50 / 0.50`) | Ignores Favorite-Longshot Bias; overstates longshots | Baseline fallback only |
| **Power (`p^k`)** | Solves `sum(q_i^(1/k)) = 1` | Good | Models asymmetric vig compression | Complementary check |
| **Shin (`z`)** | Solves insider-share `z` equilibrium (`q_i -> p_i(z)`) | Exact (`0.50 / 0.50`) | Econometrically recovers FLB shrinkage on longshots | Implemented in `BK-589` & `neon-odds-devig-loader.ts` (needs unified `hi = 1 - 1e-9`) |

- **Empirical Microstructure:** OpenAlex `W4415882651` (2025, *SoK: Market Microstructure for DePMs*) highlights order-book spread/overround impacts when converting discrete contract prices into continuous fair probabilities. In GSE, unifying TS `shinFromImplied` (`apps/web/lib/data-sources/neon-odds-devig-loader.ts` L53-77, fixing the `hi = 0.5` ceiling on L65/L207) with Python `bk589_shin_insider_devig` eliminates dual-solver drift.

### 1.4 DFS Pick'em Break-Even Math (`p = M^(-1/N)`) & Dynamic Haircuts `[Verified Fact | High]`
For non-flex `N`-leg PrizePicks/Underdog/Sleeper entries paying multiplier `M`, required per-leg independent hit rate is **`p = M^(-1/N)`**:
- **2-Pick (`3x`):** `3^(-1/2) = 57.74%` (`-137` equivalent implied fair odds)
- **3-Pick (`5x`):** `5^(-1/3) = 58.48%` (`-141` equivalent)
- **4-Pick (`10x`):** `10^(-1/4) = 56.23%` (`-128` equivalent)
- **Trap Mechanics:** "Goblin" (soft alt lines at lower multipliers) and "Demon" (longshot milestones) shift effective per-leg thresholds sharply downward into negative EV once FLB and dynamic correlated-stack payout reductions are applied. Always test Pick'em legs against **Shin-devigged consensus Pinnacle/Circa/DK alt ladders**, never raw `0.54` heuristics.

### 1.5 Finite-Sample Conformal Intervals, Venn-Abers & Abstention `[Verified Fact | High]`
- **OpenReview Anchors:** `VeW4XHpKgY` (*Selective Conformal Risk Control*), `33XGfHLtZg` (ICLR 2024 Spotlight *Conformal Risk Control*), `bOcBrGKiLC` (*Cross-Validation Conformal Risk Control*), plus OpenAlex `W7118630743` (2026, *Uncertainty-Aware ML for NBA Forecasting*).
- **GSE Operational Rule:** Standard scalar isotonic/Platt calibration hides estimation uncertainty on thin player-prop slices (`N = 20..80`). Inductive / Cross-Venn-Abers (`BK-579`) emits a finite-sample minimax interval **`[p0, p1]`**. Gate policy:
  1. Require `p0 > devig_market_prob + min_edge` (lower bound must clear de-vigged breakeven);
  2. Veto or abstain (`PASS`) whenever epistemic width `p1 - p0 > 0.10` or SmoothECE (`BK-583`) degrades past threshold;
  3. Size Fractional Kelly on conservative **`p0`**, never `mean(p0, p1)`, and shrink top-decile outlier edges via Tweedie Empirical Bayes (`BK-590`) to neutralize Winner's Curse selection bias.

---

## Pillar 2: Competitive Landscape -- AI Betting Platforms, CFTC Exchanges & Whop (2026)

### 2.1 SaaS & Analytical Platforms `[Verified Fact | Medium-High]`

| Platform | Pricing Tier (2025-2026 Observed) | Core Wedge | Strength | Structural Weakness / GSE Advantage |
|---|---|---|---|---|
| **OddsJam** | ~$199-$499/mo (Platinum/Gold tiers) | 150+ book +EV / Arbitrage screen | Fast line-shopping & arb alerts | High small-bankroll churn; triggers fast sportsbook account limits; zero causal film context |
| **Unabated** | $99 Props+ / $199 Premium / $799 Concierge | Circa/Bookmaker consensus "Unabated Line" + sims | Respected sharp-book baseline & calculators | Tooling requires manual edge synthesis; does not ship snap-by-snap coach/injury causality |
| **Outlier** | ~$19.99-$79.99/mo | Mobile-first prop hit-rate trends UI | Fast UX, low price friction, hit-rate visuals | Box-score hit-rate anchoring without de-vigged joint copula or injury decoy filtering |
| **Pikkit** | Free / ~$29.99/mo Pro | 30+ book auto-sync & CLV tracker | Sticky post-bet ledger & CLV attribution | Analytics tracker only -- zero forward prediction engine |

### 2.2 Federally Regulated CFTC Prediction Exchanges `[Verified Fact | High]`
Operating under Commodity Exchange Act DCM rules across `45+` US states (while navigating ongoing state AG friction and CFTC self-certification pushback on narrow NFL micro-contracts and "scorigami"):

| Exchange | Fee Formula (Straight Markets) | Maker Rebates / Incentives | NFL Liquidity Profile | GSE Strategic Implication |
|---|---|---|---|---|
| **Kalshi** | Non-linear `Rate * Contracts * p * (1 - p)`: ~`7%` taker (~`$1.75/100` peak at `50c`), ~`1.75%` maker on core NFL/NBA series | Maker spreads incentivize two-sided resting quotes | Highest cross-vertical depth (politics/macro + sports) | Route GSE fair probs as limit maker quotes rather than paying peak `50c` taker vig |
| **Novig** | `$0` pre-game straight maker/taker; live in-game taker ~`0.06 * p * (1 - p)` (`$0` maker) | Fee-free pre-game order entry | Sports-native sharp/maker flow peaking Thu/Sun/Mon | Ideal zero-friction benchmark & execution venue for straight NFL sides/totals |
| **ProphetX** | Flat **`2%` of net winnings** at settlement (`$0` on losing trades) | `50%-80%` rolling volume-tier fee rebates | Sports-native exchange; strong recreational/sharp blend | Compare effective `2%` net-win breakeven (~`50.5%` at even money) vs `-110` (`52.38%`) books |

### 2.3 Whop Monetization & GSE Defensible Positioning `[Verified Fact + Inference | Medium-High]`
- **Whop Market Mechanics:** Creators monetize `$10-$50+/wk` passes via Whop Marketplace discovery, gated Discord/Telegram communities, tiered affiliates, and Content Rewards UGC clipping.
- **GSE Strategic Positioning (`[Inference | High]`):** Commoditized `+EV` screen-scraping faces rapid margin compression from `$0`-fee Novig and `$20/mo` Outlier. GSE's defensible moat in `apps/web` and `infra/whop-storefront` is **verifiable causal process + structural mispricing**:
  1. Never leak paid picks/SGP legs publicly (publish only game-environment stats: pace, PROE, trench pressure, coverage shell);
  2. Sell **correlation-adjusted SGP/prop packages & Stage-5 `PASS`-disciplined dossiers** backed by transparent CLV & SmoothECE tracking -- solving the exact limit/trust failure of arb tools.

---

## Pillar 3: Frontier NFL Player Tracking, Pre-Snap Motion & 3D Pose Biomechanics (2025-2027)

### 3.1 Big Data Bowl Trajectory & Key Architectural Benchmarks `[Verified Fact | High]`
- **BDB 2025 (Pre-Snap Motion & Coverage Shell Prediction):** Finalists including NYU (Smit Bajaj & Vishakh Sandwar) adapted transformer permutation-invariant attention architectures (building on SumerSports open-source player-tracking transformers) to decode pre-snap shift/motion timing against defensive alignment reactions, exposing pre-snap Man/Zone tells and pass-rush blitz disguise.
- **BDB 2026 (In-Air Ball-Flight & Defender Closing Physics):** Finalists including Rice University (Lucca Ferraz, SLIME "Ghostbusters" framework) and BYU closing-speed models quantified spatial pursuit efficiency, counterfactual receiver "ghost" trajectories, and pass-arrival separation windows while the football is airborne.
- **BDB 2027 Readiness:** Wave 3 authenticated Kaggle discovery confirmed **`nfl-big-data-bowl-2027`** live in the competition registry alongside `10` other NFL tracking/fantasy competitions and `21` datasets.

### 3.2 Hawk-Eye Optical 3D Pose vs. 10 Hz RFID Coordinates `[Verified Fact + Inference | Medium-High]`
- **Sensor Gap:** Standard Next Gen Stats 10 Hz RFID shoulder-pad chips provide `(x, y, s, a, dir, o)` centroid kinematics -- sufficient for spacing and gross velocity, but **blind to body torque and limb kinetics**.
- **Optical Pose Uplift:** Multi-camera optical skeletal pose systems (Hawk-Eye limb keypoints) capture **hip-flip initiation latency**, **ankle/knee braking deceleration angle**, **torso lean prior to stem break**, and **QB release slot / shoulder tilt under interior pressure** (`A-gap`/`B-gap` collapse).
- **Neural Architecture & GSE Integration (`[Inference | High]`):**
  - Model play frames using **permutation-invariant set/graph encoders (`S_11 x S_10` offensive/defensive symmetry)** or **spatial-temporal transformers** with **left/right field-width symmetry flip augmentation** (halving effective sample complexity across hashes/sidelines).
  - Map pre-snap motion + defensive alignment entropy into GSE **Stage 1/2 `coveragePersonnel` & `pressure` priors** (`packages/mcp-equations-server/src/mcp-cognitive-router.ts`) rather than training heavy cloud video networks prematurely -- keeping runtime sub-second via pre-computed team-tendency embeddings.

---

## Pillar 4: Non-Dilutive Startup Cloud Credits, Free-Tier Inference & GPU Arbitrage (Late 2026)

### 4.1 Verified Non-Dilutive Credit & Free-Tier Matrix `[Verified Fact | Medium-High]`

| Program / Provider | Bootstrapped / Unfunded Tier | Funded / Partner-Backed Tier | Equity Dilution | Best GSE Workload Match |
|---|---|---|---|---|
| **Google Cloud for Startups** | **`$2,000`** self-serve Start tier | Up to **`$200k`** (standard) / **`$350k`** (AI-first with verifiable institutional funding) | **0%** | Cloud Run scale-to-zero L4 GPU inference + BigQuery archive/SQL |
| **AWS Activate** | **`$1,000-$5,000`** Founders tier | Up to **`$200k+`** via Activate Provider Org ID | **0%** | Backup S3/EC2 spot batch backtesting if GCP quota capped |
| **Microsoft for Startups Founders Hub** | Tiered entry credits | Up to **`$150k`** milestone-based | **0%** | OpenAI/Azure inference failover if needed |
| **Cloudflare for Startups** | **`$10,000`** self-serve bootstrapped | Up to **`$350,000`** partner-backed | **0%** | **R2 zero-egress storage** (`OPENALEX` / corpus blobs), Workers (`twitter-bot`), D1/Turnstile |
| **NVIDIA Inception** | Free membership (hardware/DLI perks) | Partner cloud credit unlocks + NIM/TAO guidance | **0%** | TAO/TensorRT optimization for future pose-feature pipelines |
| **Modal** | Monthly recurring free compute allowance | Startup credit top-ups | **0%** | Burst Python conformal/copula parameter sweeps without idle cluster billing |
| **OpenRouter (`:free` + Omni)** | `$0` on verified `:free` coding/extraction lanes | Low-cost per-token routing for Stage-3/5 frontier | **0%** | Enforces GSE Uncompressed-Intelligence Zero-Waste Cost Doctrine |

### 4.2 Web-Sourced GCP Cost & GPU Architecture Reference (Not Developer Knowledge) `[Verified Fact via cloud.google.com | High]`
*Reminder: `developerknowledge.googleapis.com` is disabled (`403`) on `projects/galaxysportsedge`; the Cloud Run L4 and BigQuery numbers below come from `search_web` targeting `cloud.google.com`.*
- **Cloud Run NVIDIA L4 GPU (`24 GB VRAM`):** Pay-per-second billing, scales to zero instances (`--min-instances=0`) when idle, `~5s` cold startup with pre-installed drivers, requires minimum **`4 vCPUs` and `16 GiB` RAM**. Ideal for bursty post-game recalibration or optical-pose batch scoring without paying `24/7` A100/L4 VM rent.
- **BigQuery Permanent Free Tier:** First **`1 TiB/month`** query data processed free (on-demand) + **`10 GB/month`** active logical storage free (unused monthly allowance does not roll over). Use partitioned tables (`PARTITION BY DATE(...)`) + `CLUSTER BY` + `maximum_bytes_billed` to prevent accidental full-table scans from blowing past `1 TiB`.

### 4.3 Operational GCP Starter Commands (Standard Placeholders, Zero Attribution Tags)
```bash
# 1. Enable Developer Knowledge API on GSE project (owner action to unblock live doc lookups)
gcloud services enable developerknowledge.googleapis.com --project=galaxysportsedge

# 2. Deploy bursty GPU worker on Cloud Run with NVIDIA L4 + scale-to-zero + 4 vCPU / 16 GiB floor
gcloud run deploy SERVICE_NAME \
  --project=PROJECT_ID \
  --region=REGION \
  --image=IMAGE_URI \
  --gpu=1 \
  --gpu-type=nvidia-l4 \
  --cpu=4 \
  --memory=16Gi \
  --min-instances=0 \
  --max-instances=2 \
  --no-gpu-zonal-redundancy

# 3. Create Cloud Storage R2-mirror / archive bucket with 30-day Nearline -> 90-day Coldline lifecycle
gcloud storage buckets create gs://BUCKET_NAME --project=PROJECT_ID --location=US --uniform-bucket-level-access
```

---

## Actionable GSE Wiring Plan (`Research -> Wire -> Weight -> Calibrate -> Test -> Polish`)

Ordered strictly to respect **Wire-First Sequencing** and fix verified gaps discovered during static review:

| Work Package | Priority | Exact Target File & Lines | Concrete Engineering Action | Acceptance / Verification Test |
|---|---|---|---|---|
| **WP-A: De-Vig Public SGP Calculator** | **P1** | `apps/web/lib/tools/sgp-frechet-hoeffding.ts` (L46-59) | Replace raw `americanToImpliedProb` feed into `independentJointProb` & Frechet bounds with pair-wise `shinDevig([sideOdds, oppOdds])` when two-way prices are supplied (falling back with explicit `isRawUnadjusted` flag if one-way), and compute `hiddenVigTaxPct` cleanly against de-vigged baseline + copula model rather than raw linear interpolation. | `npm --prefix apps/web test -- sgp-frechet-hoeffding` + verify balanced `-110/-110` 2-leg inputs yield `0.25` independence rather than `0.2744`. |
| **WP-B: Uncap TS R-Vine Heavy Favorites & Fix Exact Conditional Copulas** | **P1** | `packages/prediction-engine/src/nfl/sgp-copula.ts` (L90, L293-307) | (1) Remove the hardcoded `0.28` ceiling on L90 in `jointThreeLegExceedance` so heavy-favorite 3-leg parlays respect `[frechetLower, upperBound]`; (2) Replace L293-307 linear quadrature offsets with true Gumbel/Clayton conditional partial derivatives `h(u\|v) = dC(u,v)/dv` in `evaluateFiveRegimeRVineSgp`. | New unit test verifying `jointThreeLegExceedance(0.75, 0.75, 0.75) >= 0.4219` (never clipped at `0.28`) and monotonic `[frechetLower, frechetUpper]`. |
| **WP-C: Wire V66 Venn-Abers + SmoothECE into Stage-5 Card Compiler (Green Phase)** | **P1** | `scripts/ops/compile_official_confidence_card.py` (L190-267) | Wire `BK-579` (`p0_lower`, `p1_upper`, epistemic width `<= 0.10`), `BK-583` SmoothECE penalty/veto (`> 0.080`), and fix falsy `or` bugs on `line` (`0.0` pick'em), `devig_market_prob`, and `edge_vs_devig` (L207, L221-222) using explicit `is not None` checks. Note: coordinate when promoting the 45 local TDD-Red tests in `tests/test_stage5_v66_venn_abers_and_smoothece_card_compiler_red.py`. | All `45` tests in `test_stage5_v66_venn_abers_and_smoothece_card_compiler_red.py` + `6` existing compiler tests pass (`51 passed`), plus `connected-workflow-dossier-guard.py` PASS. |
| **WP-D: Harden Shin Devig Loader & V67 Kernels** | **P1/P2** | `apps/web/lib/data-sources/neon-odds-devig-loader.ts` (L65, L146-150, L180-184, L207) & `intelligence/kernels/sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet.py` (L97-100, L343-358) | (1) Change TS Shin bisection upper bracket `hi = 0.5` -> `1 - 1e-9` matching Python `BK-589`, merge `shinFromImplied` + `estimateZ` into one pass returning `{fairProbs, z}`, and expand `PRICE_COLUMNS` for props/quarters/halves; (2) In `BK-587` aggregate repeat edges `(i, j)` by weight-average rather than dict overwrite; (3) In `BK-591` project non-PSD `corr_matrix` via Higham PSD eigenvalue flooring before `np.linalg.cholesky` and replace `np.vectorize(math.erf)` with pure-NumPy vectorized rational `erf` (`~20x` speedup). | Golden parity test across TS and Python solvers (`|p_TS - p_Py| < 1e-7`), high-overround (`booksum = 1.65`) 10-way prop test, and non-PSD matrix survival test in `BK-591`. |
| **WP-E: Cloudflare R2 Corpus Offload & DuckDB Parquet Compaction** | **P2** | `docs/arxiv-program/research/2026-11-26/OPENALEX_LIVING_SLR_CORPUS_2026_11_26.json` (`172,044` lines) + harvester CLI | Stop committing >5 MB pretty-printed JSON archives directly to git; keep compact ASCII SHA-256 index + JSONL manifest in git and sync heavy payloads to Cloudflare R2 (`$10k` startup tier zero egress). | CI pre-commit / guardrail check failing on unexempted JSON blobs `> 5 MB`. |

---

## Source Index

1. OpenAlex Live API (`https://api.openalex.org`): `W7212053948` (2026, *The profit-bias identity in sports betting*), `W4417327474` (2025, *Domain-Driven Identification of Football Probabilities*), `W7118630743` (2026, *Uncertainty-Aware ML for NBA Forecasting*), `W4415882651` (2025, *SoK: Market Microstructure for DePMs*).
2. OpenReview API v2 (`https://api2.openreview.net`): `VeW4XHpKgY` (*Selective Conformal Risk Control*), `33XGfHLtZg` (ICLR 2024 Spotlight *Conformal Risk Control*), `bOcBrGKiLC` (*Cross-Validation Conformal Risk Control*).
3. State Regulatory & SGP Pricing Web Grounding (via `search_web`): NJ DGE / MD / NY / IL parlay vs. straight hold analyses (`ysnlive.com`, `gamblingcore.com`, `sportshandle.com`, `legalsportsreport.com`, `actionnetwork.com`, `gamingtoday.com`, `sharpfootballanalysis.com`, `oddsindex.com`).
4. Competitor & CFTC DCM Exchange Web Grounding (via `search_web`): `kalshi.com`, `novig.com`, `prophetx.co` / `marketmath.io` / `sportsindex.io`, `frontofficesports.com`, `oddsjam.com`, `unabated.com`, `outlier.bet`, `pikkit.com`, `prizepicks.com`, `whop.com`.
5. NFL Big Data Bowl & Tracking Web Grounding + Kaggle API: Kaggle `nfl-big-data-bowl-2027`, NYU / Rice SLIME / BYU BDB 2025-2026 finalists, Hawk-Eye optical pose vs RFID summaries.
6. Cloud Startup Credits & Infrastructure Web Grounding: `cloud.google.com` (Google Cloud for Startups, Cloud Run L4 GPU scale-to-zero, BigQuery 1 TiB / 10 GB permanent free tier), AWS Activate, Microsoft Founders Hub, NVIDIA Inception, Cloudflare for Startups, Modal, OpenRouter.
7. Local Repository Code Directly Audited: `apps/web/lib/tools/sgp-frechet-hoeffding.ts`, `packages/prediction-engine/src/nfl/sgp-copula.ts`, `apps/web/lib/data-sources/neon-odds-devig-loader.ts`, `scripts/ops/compile_official_confidence_card.py`, `intelligence/kernels/sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet.py`, `intelligence/mcp/gse_intelligence_mcp_server.py`.
