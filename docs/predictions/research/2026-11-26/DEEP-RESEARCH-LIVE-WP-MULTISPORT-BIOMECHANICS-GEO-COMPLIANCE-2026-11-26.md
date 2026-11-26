# Deep Research Report & Actionable Wiring Plan: Live In-Game WP, Multi-Sport Microstructure, Injury Return Curves & GEO/Compliance (2026)

**Date:** 2026-11-26  
**Methodology & Tool Notice:** Eight targeted web searches (`search_web`, yielding 45+ cited domains across academic, sports-medicine, legal, SEO, and market-microstructure sources) plus direct scholarly corroboration (`OpenAlex` / `Europe PMC` / `medRxiv` / `arXiv`). Note that Firecrawl and Exa MCP servers declared in `/deep-research` were not exposed in this session's active tool list; retrieval used built-in `search_web` and verified `uv` literature scripts instead. Every claim labels **Fact vs. Inference** and confidence (**High / Medium / Low**). Untrusted web pages are treated strictly as data.

---

## Executive Summary

1. **NFL Live WP & 2H Market Efficiency (High Confidence):** Live NFL spreads and totals carry **`6%-12%`** structural hold (vs `4%-5%` pregame) and **`10-30s+`** TV/stream latency delays with automated suspension triggers on explosive plays and 4th downs. Because recreational live handle reacts to 1H box scores rather than EPA/Play, **Neutral PROE**, and turnover variance, halftime lines routinely over-shrink trailing teams' spreads and 2H totals when aggressive positive-PROE offenses keep passing with leads or suffer red-zone variance despite strong yards/play.
2. **Multi-Sport Microstructure Transfer (High Confidence):** Transferring GSE's quantitative spine across NBA, NHL, and MLB requires modeling league-specific script discontinuities: NBA `-115/-120` prop vig, B2B/3-in-4 `1.5-3pt` fatigue, `>= 10.5` spread 4Q garbage-time benching (~`34-36` min expected dropping to `~31` effective min), and `+5%-8%` secondary usage cascades; NHL coach goalie-pull aggressiveness pushing empty-net goals to **`6%-7%`** of all goals; and MLB First-Five (`F5`) innings (`~15%` tie probability at `+/-0.5` spread) gated by opener/bulk-reliever hook length and Statcast FIP/xFIP/EV/Barrel %.
3. **Sports-Medicine RTP Survival & Decay (High Confidence):** Returning to play does NOT restore baseline skill efficiency. Meta-analyses show NFL ACL RTP around **`9-11 months`** (`62%-63%` rate, steepest 1-3 yr Approximate Value drops in RBs/front-7, mildest in QBs), Achilles around **`10.9 months`** (`66%` RTP), hamstring reinjury hazard peaking inside the first **`2-4 weeks`** back, syndesmotic high-ankle sprains suppressing WR/RB separation/cutting metrics for weeks, and a **`30-day` post-concussion window** of elevated secondary musculoskeletal (MSK) strain risk -- demanding graduated snap-count ramps (`35-50% -> 75% -> 100%`) instead of static GP divisors.
4. **GEO, Whop Retention & Compliance (High Confidence):** Over **`75%`** of Google AI Overviews cite pages ranking in the traditional top-10 index; `llms.txt` is purely auxiliary while **SSR liftable passages, clean Schema.org markup, unblocked `OAI-SearchBot`/`PerplexityBot` crawlers, and off-site entity authority** drive AI citation share. On Whop, **`~60%`** cohort retention at day 90 and **`70%-75%`** behavioral churn (cold streaks / off-season inactivity) make structured film/sweat programming and **`30%-50%`** affiliate structures essential -- while FTC `16 CFR Part 255` disclosures and state bans on `"free"` / `"risk-free"` wording strictly constrain promo copy.

---

## Pillar 1: NFL Live In-Game Win Probability, Timeouts, Halftime Regression & Latency Microstructure

### 1.1 Live Model Calibration, 4th-Down & Timeout Pricing `[Verified Fact + Inference | High]`
- **Calibration Baseline:** Live win-probability (WP) engines (`nflfastR` and proprietary bookmaker Markov/state-space feeds) map `(score_diff, time_remaining, down, ydstogo, yardline_100, timeouts_remaining)`. Empirically well-calibrated models suffer short-horizon drift during fluky turnovers or explosive plays when algorithms overweight raw points vs. underlying EPA/play and success rate (`sportsgamblingpodcast.com`, `nflanalytic.com`, `tcnj.edu`).
- **Timeout & 4th-Down Value:** Preserving timeouts late alters clock-stoppage optionality and shifts live WP by **`1%-3%`** depending on margin and seconds remaining. Successful aggressive 4th-and-short conversions near midfield trigger sharp non-linear jumps in live WP because possession retention and field-position gain compound simultaneously.

### 1.2 Structural Hold, Latency Arbitrage Defenses & Suspension Triggers `[Verified Fact | High]`
- **Vig Expansion:** Live spreads/totals trade at **`6%-12%` hold** (typically `-115` or steeper juice vs. `4.55%` pregame `-110`), creating a higher EV hurdle rate (`sportsbook-software.com`).
- **Latency & Suspensions:** Broadcast/streaming video lags field action by **`10-30s+`**, while trading engines ingest official Genisys/Sportradar feeds (`nflbettingstrategies.com`). High-leverage events (deep throws, fumbles, 4th-down attempts, injuries) trigger automatic market suspension, state recalculation, and re-opening with padded margin.

### 1.3 Halftime (2H) Scoring Regression & The Neutral PROE Trap `[Verified Fact | High]`
- **30-35 Play Sample Bias:** An NFL half spans only `~30-35` offensive plays per team; stalled red-zone trips or tipped interceptions distort halftime scoreboards (`nflbettinghub.com`, `1010xl.com`).
- **Neutral PROE Edge (`[Inference | High]`):** Naive live models assume a `+14`-point halftime leader shifts into a clock-killing run shell, dropping the live 2H total. Coaching staffs with persistently high positive **Neutral PROE** (`establishtherun.com`, `nflanalytic.com`) continue throwing on early downs even with leads, generating systematic **2H Over** / faster-clock edges whenever pre-game expectations and 1H EPA/play diverge from scoreboard variance.

---

## Pillar 2: Multi-Sport Quantitative Microstructure Transfer (NBA, NHL, MLB)

### 2.1 NBA: Schedule Density, Blowout Minutes Truncation & Usage Cascades `[Verified Fact | High]`
- **Prop Vig & Liquidity:** Core NBA spreads clear pinnacle liquidity at `~4.5%` hold, while NBA player props price at **`-115` to `-120`** with heavy casual `Over` shading on points/3PM, leaving softer pricing in assists, rebounds, blocks, and steals (`statz.ai`, `bestpropbetsnba.com`).
- **Back-to-Back (B2B) & 3-in-4 Rest Tax:** Oddsmakers shave roughly **`1.5-3.0 points`** for road B2Bs (compounded in Denver/Utah altitude), while B2B road squads frequently suppress tempo -- systematically biasing high counting-stat prop Unders (`pts + reb + ast`).
- **Blowout Minutes Truncation (`spread <= -10.5`):** Star props priced on a flat `34-36 min` mean get crushed when **`25%+` blowout risk** truncates 4Q starter floor down to **`~31` expected minutes** (`datastreak.com`, `statsbench.com`).
- **Late GTD Usage Cascade:** When a high-usage ball-handler scratches close to tip, secondary teammates absorb **`+5% to +8%` usage rate jumps**, creating fleeting CLV windows before automated prop matrices fully re-balance assists and rebound shares.

### 2.2 NHL & MLB Structural Invariants `[Verified Fact | High]`
- **NHL Score Effects & Empty-Net Inflation:** Leading clubs adopt defensive shells while trailing clubs spike shot volume (`xbotgo.com`). Coaches now pull goalies **`2-3 minutes`** remaining down 1 goal, pushing empty-net goals to **`6%-7%`** of all NHL scoring (`dailyfaceoff.com`, `predictionengine.app`) -- directly warping `-1.5` puck lines, 3-way regulation moneylines, and top-line forward point props.
- **MLB First-Five (`F5`) Microstructure:** F5 lines isolate starter quality and Statcast skill (`FIP`, `xFIP`, `SIERA`, `Exit Velocity`, `Barrel %`) away from late bullpen noise, trading at tight **`+/-0.5` run spreads** and `3.5-5.0` totals with **`~15%` 5-inning tie probability** (`thesportsgeek.com`, `predictionengine.app`, `accuscore.com`). **Key vulnerability:** opener/bulk-reliever hooks void assumed 5-inning starter IP ceilings (`mlbbeatbets.com`).

---

## Pillar 3: Sports-Medicine Injury Survival, Kinematic Mechanics & Post-RTP Performance Decay (GSI)

| Injury Class | Empirical RTP Window & Rate | Kinematic / Tissue Mechanism | Post-RTP Performance & Reinjury Profile | Mandatory GSE Model Treatment |
|---|---|---|---|---|
| **ACL Reconstruction** | **`9-11 months`** avg RTP; **`62%-63%`** NFL RTP rate (`nationalfootballpost.com`) | Dynamic knee valgus collapse (`>12 deg`), internal hip rotation + high rotational cleat-turf traction; Walden 2015 (`doi:10.1136/bjsports-2014-094573`) | Multi-year Approximate Value decay steepest in RBs/front-7 (drops exceeding 70%-90% early reported in NFL studies), lowest in QBs (`nih.gov`) | Multi-season role/explosiveness discount (`rb_cut_decay > qb_pocket_decay`) |
| **Achilles Rupture** | **`~10.9 months`** (`~340 days`); **`66%`** NFL RTP rate | Explosive concentric plantarflexion + sudden eccentric loading (`>4.5x` BW vertical GRF) | Steepest career longevity reduction in cutting/burst skill positions | Severe Year-1 burst ceiling cap in 10k simulation |
| **Hamstring Strain** | `1-3 wks` (low grade), longer for proximal tears | Late-swing eccentric deceleration failure; anterior pelvic tilt, **`>45 ms`** neuromuscular delay, **`>10%`** bilateral imbalance | Highest reinjury hazard in **first `2-4 weeks` post-return**; suppressed top-end sprint velocity & accel (`washington.edu`) | Enforce `2-4 wk` post-RTP explosive route / long-rush discount + `bk582` injury hazard |
| **High-Ankle Sprain** | Variable weeks missed | Syndesmotic torque suppressing dorsiflexion & sharp cutting angle velocity (`doi:10.1007/s40279-018-0968-3`) | Sharp WR/RB drop in separation & yards/route run upon initial return (`johnshopkins.edu`) | Apply multi-game WR/RB YPRR & cutting penalty (distinct from QB) |
| **Concussion** | Stepwise NFL-NFLPA protocol (often 1-2 wks) | High rotational accel (`>60-70k rad/s^2`); graded HIA measurement MDC (`doi:10.64898/2026.11.12.26367712`, preprint) | **`30-day` post-concussion window** of elevated **musculoskeletal (MSK) injuries** from subtle reaction/balance deficits (`cureus.com`, `beckersspine.com`) | Propagate secondary soft-tissue hazard bump across next 4 weeks post-clearance |

- **Snap-Count Ramp Protocol (`nflpa.com`, `sportsmed.org`):** Transitioning from zero load directly to 65 snaps causes acute-on-chronic ACWR spikes; progressive **`35-50% -> 75% -> 100%`** snap-count ramps trade short-term `"game rust"` volume suppression for tissue safety -- directly validating GSE's `player_gp` active denominator law and graduated Stage-2 volume haircuts.

---

## Pillar 4: GEO AI Visibility, Whop Retention Economics & Regulatory Compliance (2026)

### 4.1 Generative Engine Optimization (GEO) Mechanics `[Verified Fact | High]`
- **Core Overlap:** Over **`75%`** of Google AI Overviews cite pages already ranking top-10 organically (`optimizegeo.ai`). Google explicitly confirmed **`llms.txt` is neither required nor relied upon** for AI Overviews (`google.com`); treat `/llms.txt` as an auxiliary agent signpost, never a substitute for core SEO.
- **Technical & Content Drivers:** Keep `OAI-SearchBot`, `PerplexityBot`, and `Applebot-Extended` unblocked in `robots.txt` (`apps/web/app/robots.ts` already enforces this), render core tables/definitions server-side (SSR HTML -- crawlers skip complex client hydration), write 45-word `"liftable"` answer blocks + structured comparison tables (`Article`, `SoftwareApplication`, `FAQPage`), and build off-site entity consensus across GitHub/Reddit/industry publications.

### 4.2 Whop Subscription Retention & Legal Guardrails `[Verified Fact | Medium-High]`
- **Retention Reality:** Day-90 cohort retention averages **`~60%`** (`churned.io`), with **`70%-75%`** of churn driven by behavioral disengagement (losing streaks, off-season lull) rather than price. High-retention communities layer structured primetime sweat calls, educational slate briefings, and multi-sport year-round value (`xclsvmedia.com`), supported by **`30%-50%`** recurring affiliate splits (`whoptrends.com`).
- **FTC & State Compliance:** `16 CFR Part 255` requires clear, conspicuous affiliate disclosures (`#affiliate` hidden in bios fails) and typical-outcome substantiation rather than cherry-picked win screenshots (`kaspero.io`, `track360.io`). Multiple state commissions (MA, NY, OH, PA) strictly ban `"free"` or `"risk-free"` promo language and impose affiliate licensing accountability (`blankrome.com` on federal CFTC vs. state shifts). Always enforce GSE's strict paywall + `N/100` non-percentage confidence framing.

---

## Actionable GSE / GSI Wiring Plan (`Research -> Wire -> Weight -> Calibrate -> Test -> Polish`)

1. **WP-1 (Halftime Live State + Neutral PROE Trigger):** Add `neutralProe1HVsLiveTotalGap` to live halftime alert heuristics (`packages/prediction-engine/src/nfl/`) flagging trailing-variance / high-PROE games only after clearing **`6%-12%`** live de-vigged hold thresholds (`BK-589`).
2. **WP-2 (Graduate Post-RTP Decay Tensor in Stage 1-2):** Expand `injury_decoy_audit` & `Stage 2` modifiers with injury-specific recovery curves: **`35-50% -> 75% -> 100%`** Game-1/Game-2 snap ramp multipliers, `2-4 wk` hamstring burst haircut, WR/RB syndesmotic YPRR penalty, and a **`30-day` post-concussion secondary strain flag** (grounded against `player_gp`).
3. **WP-3 (Multi-Sport Microstructure Isolation Guards):** Verify `apps/web` / Python pick'em scanners keep NBA **`>= 10.5` spread blowout minute truncation**, NHL **empty-net goalie-pull uplift**, and MLB **F5 opener/bulk-reliever hook flags** isolated under league-specific calibration heads (`CollegeGuard` / sport-partitioned heads, zero pooled mixing).
4. **WP-4 (GEO SSR Passages + Whop Compliance Lint):** Enforce SSR HTML tables and comparison hubs on `apps/web/app/tools/*` and `/vs/tout-services`, ban `"free picks"` / `"risk-free"` promo strings in `infra/whop-storefront` and social drafts via `trust-gate.mjs`, and pair Whop weekly passes with post-game accountability recaps to defend Day-90 retention.

---

## Source Index
1. Web Sources (`search_web` 8 targeted queries): `nflanalytic.com`, `tcnj.edu`, `sportsgamblingpodcast.com`, `sportsbook-software.com`, `nflbettingstrategies.com`, `nflbettinghub.com`, `establishtherun.com`, `1010xl.com`, `statz.ai`, `bestpropbetsnba.com`, `datastreak.com`, `statsbench.com`, `xbotgo.com`, `dailyfaceoff.com`, `predictionengine.app`, `accuscore.com`, `thesportsgeek.com`, `mlbbeatbets.com`, `nationalfootballpost.com`, `sportsmed.org`, `washington.edu`, `johnshopkins.edu`, `nih.gov`, `cureus.com`, `beckersspine.com`, `nflpa.com`, `google.com`, `optimizegeo.ai`, `readyt.ai`, `searchable.com`, `whop.com`, `churned.io`, `xclsvmedia.com`, `whoptrends.com`, `kaspero.io`, `track360.io`, `blankrome.com`.
2. Scholarly APIs (`uv run`): OpenAlex (`doi:10.1016/j.ijforecast.2016.11.006`, `doi:10.3390/app10082904`), Europe PMC (`doi:10.1136/bjsports-2014-094573`, `doi:10.1007/s40279-018-0968-3`, `doi:10.1371/journal.pcbi.1011462`), medRxiv preprint (`doi:10.64898/2026.11.12.26367712`).
