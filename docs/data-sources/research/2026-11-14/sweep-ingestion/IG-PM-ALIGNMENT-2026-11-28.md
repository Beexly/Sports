# IG PM FINDING TO BOOK ALIGNMENT MAP: Instagram For You Sweep 2026-11-28 PM Grounded in Garrett's Extracted Book Library

Built 2026-11-28. Same treatment as FINDING-TO-MATH-MAP-2026-11-28.md (the X findings map), applied to the Instagram PM sweep report at ~/workspace/ig-for-you-sweep/reports/2026-11-28-PM.md: 20 SELECTED dossiers plus 28 INVENTORIED-ONLY items, 48 items total, each checked against the extracted book library.

## Sources and audit trail

- **EQUATIONS-MASTER.jsonl**: 940,102 rows searched. Fields: book, author, year, file, page, section, equation, description, domain_tags. Some lanes use variant schemas: reassembly rows carry title instead of book; dossier rows carry bracketed numbers like [0523].
- **SITUATIONAL-MASTER.jsonl**: 102,082 rows searched (statement/kind/situation fields).
- **Total rows searched: 1,042,184.**
- Method: per-term `grep -ci` counts first (full count proof below), then bounded samples deduplicated by book plus page. Only rows actually seen in grep or sample output are cited. Citations reproduce whatever the row records; where a field is absent in the row it is marked "not recorded in row."
- **Attribution caution:** the equations-genuine-consolidated lane repeats some equations under several paper titles (a crosswalk artifact). Rows from that lane are cited with the title as recorded but flagged [crosswalk lane: verify title in source before citing externally]. This matters in this map: the two "rivalry" rows and the home-field-advantage rows in that lane carry a boilerplate state-space/calibration equation blob that does not match their titles, and they are flagged wherever used.
- Tags: **TRANSFER** = the math or method carries over from a different domain (reason given in one line). **IMPLEMENTATION** = directly usable machinery, code form, or a book whose subject is the item's own system.
- Honest default: most personal, news, and weather-photo items have no book alignment. That is stated plainly per item rather than padded.

## COUNT PROOF (grep -ci, case-insensitive, per master)

FlyDrones / neural control domain:
- connectome EQ=6 / SIT=0
- neural network EQ=10,791 / SIT=1,151
- control theory EQ=47 / SIT=17
- feedback control EQ=446 / SIT=16
- dynamical system EQ=642 / SIT=33
- PID control EQ=184 / SIT=10
- Kalman filter EQ=847 / SIT=78
- spiking neural EQ=150 / SIT=2
- graph Laplacian EQ=21 / SIT=12
- recurrent neural network EQ=187 / SIT=52
- reservoir computing EQ=0 / SIT=0
- optic flow EQ=0 / SIT=0
- quadcopter EQ=0 / SIT=1
- Drosophila EQ=0 / SIT=2
- Hodgkin EQ=3 / SIT=0
- central pattern generator EQ=0 / SIT=0
- locomotion EQ=93 / SIT=12

Rosetta / protein design domain:
- protein folding EQ=0 / SIT=0
- protein design EQ=0 / SIT=0
- de novo protein EQ=0 / SIT=0
- protein EQ=140 / SIT=143
- amino acid EQ=3 / SIT=13
- molecular dynamics EQ=32 / SIT=1
- energy function EQ=70 / SIT=4
- free energy EQ=220 / SIT=18
- simulated annealing EQ=5 / SIT=6
- Boltzmann distribution EQ=11 / SIT=1
- Monte Carlo EQ=1,618 / SIT=266
- energy landscape EQ=0 / SIT=0

Clipping dashboard / workflow domain:
- observability EQ=237 / SIT=462
- dashboard EQ=8 / SIT=41
- queueing EQ=56 / SIT=21
- Little's law EQ=2 / SIT=0
- workflow EQ=221 / SIT=147
- throughput EQ=91 / SIT=226
- transcoding EQ=0 / SIT=0

Model quota roundup domain:
- rate limiting EQ=82 / SIT=8
- cache EQ=114 / SIT=243
- cache hit EQ=0 / SIT=2
- context window EQ=4 / SIT=8
- large language model EQ=3,059 / SIT=480

Player valuation / signings domain:
- replacement level EQ=14 / SIT=2
- wins above replacement EQ=0 / SIT=4
- aging curve EQ=3 / SIT=5
- player valuation EQ=293 / SIT=20
- win shares EQ=13 / SIT=4
- salary cap EQ=2 / SIT=9
- peak age EQ=0 / SIT=3

Drug testing domain:
- drug test EQ=0 / SIT=0
- doping EQ=701 / SIT=16 (majority are semiconductor doping in physics texts; the sport sense is a small minority, sampled below)
- steroid EQ=5 / SIT=25 (sampled rows are medical corticosteroid text, not sport testing)
- performance-enhancing EQ=0 / SIT=2
- Athlete Biological Passport EQ=0 / SIT=1
- false positive rate EQ=6 / SIT=77
- base rate EQ=45 / SIT=32

Rivalry game / comeback domain:
- rivalry EQ=2 / SIT=1
- home field advantage EQ=655 / SIT=14
- shutout EQ=0 / SIT=2
- comeback EQ=0 / SIT=10
- win probability EQ=2,232 / SIT=152
- in-game win probability: sampled from the win probability rows (citations below)

Earthquake domain:
- earthquake EQ=24 / SIT=11
- seismic EQ=3 / SIT=1
- Gutenberg-Richter EQ=1 / SIT=3
- Richter EQ=3 / SIT=3
- aftershock EQ=0 / SIT=0
- Omori EQ=347 / SIT=0 (all sampled hits are the logician Omori Hitoshi, not the seismology Omori law; see Honest Gaps)
- tectonic EQ=0 / SIT=0

Weather domain:
- weather forecast EQ=1,823 / SIT=58
- numerical weather prediction EQ=73 / SIT=9
- precipitation EQ=366 / SIT=42
- hurricane EQ=15 / SIT=5

Quick commerce / Swiggy domain:
- vehicle routing EQ=0 / SIT=1
- last-mile EQ=0 / SIT=1
- quick commerce EQ=0 / SIT=0
- dark store EQ=0 / SIT=0
- gig economy EQ=0 / SIT=0

Fraud claim items domain:
- fraud detection EQ=18 / SIT=11

Booster seat law domain:
- booster seat EQ=0 / SIT=0
- seat belt EQ=0 / SIT=0
- child safety EQ=0 / SIT=0
- injury prevention EQ=4 / SIT=9 (medical trauma text, not child restraint)

Personal items sanity check:
- pony EQ=3 / SIT=2 (no usable alignment; counts are incidental word hits)

## Tally

48 items covered. 26 items have at least one genuine book alignment (most of them TRANSFER). 22 items are NO BOOK ALIGNMENT, context only. The two strongest alignments in the run are the two verified finds (FlyDrones, Rosetta Commons), followed by the Selected 12 clipping dashboard.

---

# SELECTED ITEMS 01 TO 20

## SELECTED 01: @wassimyounes_ , Gemini 4 Neon vs GPT-6.2 quota roundup (Report verdict: LEARN-ONLY)

BOOK ALIGNMENT (quota mechanics only; nothing in the library verifies the post's specific quota figures, which stay UNVERIFIED):

1. **TRANSFER: Token-bucket rate limiting, client side.** Dossier [0122] "Rethinking HTTP API Rate Limiting: A Client-Side Approach" (arXiv:2510.04516), section 4 "Equations & assumptions": token-bucket constraint stated as "the number of tokens consumed by requests up to time t cannot exceed capacity + rate x t" (verbal form; the MILP is in the paper's Section III-A). Gives: the exact accounting form a quota is enforced with, which is the machinery underneath any "tasks per quota" claim like the post's Neon numbers.
2. **TRANSFER: Adaptive rate limiting in microservices.** Dossier [0121] "Multi-Objective Adaptive Rate Limiting in Microservices Using Deep Reinforcement Learning" (arXiv:2511.03279), section 4. Gives: rate limits as a tunable control problem rather than a fixed wall, the frame for judging whether a harness update could plausibly raise effective quota throughput.
3. **TRANSFER: Context window cost accounting.** *Machine Learning Systems Vol. 1: Foundations*, Vijay Janapa Reddi (ed.) et al., 2026, p. 418, section 6.6.4.2 "Computation and data movement": works the compute and data-movement cost at sequence length S = 100,000 (context window). Gives: why per-task token cost, and therefore quota burn, is a systems quantity the harness can move.
4. Background depth: 'large language model' EQ=3,059 / SIT=480 and 'cache' EQ=114 / SIT=243 exist in the library, but sampled cache rows are CPU and distributed-systems caching (for example Brendan Burns, *Designing Distributed Systems*, 2018, Ch. 6, cache-miss handling), not LLM prompt caching. The post's cache-hit-rate claim has no direct book counterpart in the masters.

## SELECTED 02: @court_lane28 , Daughter turning 10, girl-and-pony carousel (Report verdict: CONTEXT-ONLY)

NO BOOK ALIGNMENT: context only. Personal family post; no mechanism or domain for the library to bear on.

## SELECTED 03: @mlb , Braves sign Mauricio Dubon (Report verdict: CONTEXT-ONLY)

BOOK ALIGNMENT (the signing's domain, player valuation against replacement level; the report verdict stands, this grounds the transaction class):

1. **TRANSFER: Replacement-level valuation framework.** "nflWAR: A Reproducible Method for Offensive Player Evaluation in Football (Extended Edition)" (equations-from-papers lane; author and page not recorded in row), section 4.2 "Comparing to Replacement Level." Gives: the reproducible WAR construction, value measured against a replacement-level baseline. NFL context; the WAR-versus-replacement structure is the same one an MLB signing is priced with.
2. **TRANSFER: Grid WAR for pitchers (baseball-native WAR variant).** "Introducing Grid WAR: Rethinking WAR for Starting Pitchers" (situational-from-papers lane; statement text not recorded in row). Gives: a baseball WAR rethink exists in the library for the pitching side of the same valuation family.
3. **TRANSFER: Athletic ageing envelope.** Dossier [1498] "Modelling Athletic Ageing Relative to an Estimated Performance Envelope" (arXiv:2608.06635v2), verdict section as recorded: a two-stage framework estimating a population performance envelope (age-conditional C95 via GAMLSS) and modeling each athlete as a geometric transformation (level, timing, tempo) of that envelope. Gives: the age-curve side of pricing a veteran utility player on a three-year deal.
4. **IMPLEMENTATION: Age-drift estimation tooling.** equations-from-repos lane (book not recorded in row): "Tools for applying and estimating age-related drift in latent skills using PyMC's Gaussian Process and spline components." Gives: runnable form of the aging-curve estimate.
5. Background: 'player valuation' EQ=293 / SIT=20, including "Modeling Matches as Language: A Generative Transformer Approach for Counterfactual Player Valuation in Football" (soccer context, section 3.1 "Problem Formulation"). 'wins above replacement' by name: EQ=0 / SIT=4.

## SELECTED 04: @foxweather , Refinery fire near LAX after earthquake (Report verdict: CONTEXT-ONLY)

BOOK ALIGNMENT (earthquake signal analysis; the fire itself has no library counterpart):

1. **TRANSFER: Earthquake versus explosion signal discrimination.** Shumway and Stoffer, *Time Series Analysis and Its Applications*, 4th ed., 2017, section 1.1, pp. 48-49: the earthquake and explosion waveform comparison models (x_t = s_t + w_t and companions), and section 7.7 "Discriminant and Cluster Analysis," pp. 443-447, clustering results for explosions and earthquakes. Gives: the library's one real seismology-adjacent treatment, classifying seismic events from their waveforms. It bears on verifying what kind of event occurred, not on the refinery fire reporting.

## SELECTED 05: @jilliankeeper , Uluru Day Three carousel (Report verdict: CONTEXT-ONLY)

NO BOOK ALIGNMENT: context only. Travel photography; no payload for the library to bear on.

## SELECTED 06: @yourhopecity , Black Friday up to 60 percent off reel (Report verdict: CONTEXT-ONLY)

NO BOOK ALIGNMENT: context only. A retail promo with no terms, product, or mechanism stated; nothing in the masters is a counterpart to an undated church sale post.

## SELECTED 07: @airlinevideos , 4.9 aftershock while landing (Report verdict: CONTEXT-ONLY)

BOOK ALIGNMENT (partial, with a named hole):

1. **TRANSFER: Seismic event classification.** Shumway and Stoffer, *Time Series Analysis and Its Applications*, 4th ed., 2017, pp. 48-49 and 443-447, as cited under Selected 04. Gives: waveform-level discrimination of seismic events.
2. **Named hole:** 'aftershock' returns EQ=0 / SIT=0. The library has no aftershock sequence model at all. 'Omori' EQ=347 looks like the Omori aftershock law but every sampled row is the logician Omori Hitoshi in philosophy-of-logic papers. The aftershock-decay half of this item's subject is a genuine library silence (see Honest Gaps).

## SELECTED 08: @dugoutforever , MLB drug-test totals photo (Report verdict: CONTEXT-ONLY)

BOOK ALIGNMENT (the testing program's statistical domain; the post's totals stay UNVERIFIED):

1. **TRANSFER (near-direct): Bayesian doping detection.** "A Multivariate Copula-based Bayesian Framework for Doping Detection" (equations-genuine-consolidated lane and dossier rows; author and page not recorded in row): state evolution theta_t = F theta_{t-1} + eta_t, a Gaussian-copula dependence term C(u1, u2), and a calibration probability p_cal = sigma(alpha + beta x). Gives: longitudinal Bayesian screening of athlete biomarkers, which is the statistical design a league drug-testing program runs on; the same paper is the library's single 'Athlete Biological Passport' SIT=1 hit. [crosswalk lane: verify title in source before citing externally]
2. Background counts: 'false positive rate' EQ=6 / SIT=77 and 'base rate' EQ=45 / SIT=32 give the screening-error context (a program reporting 12,035 tests is a base-rate problem), but sampled situational rows were fairness and biometrics text rather than sport testing, so no specific row is cited. 'doping' EQ=701 is dominated by semiconductor doping; 'drug test' by name is EQ=0 / SIT=0.

## SELECTED 09: @gh0st_0rchid , Waterfall reel, no caption captured (Report verdict: CONTEXT-ONLY)

NO BOOK ALIGNMENT: context only. No caption was captured and no payload is identifiable.

## SELECTED 10: @appinventiv4ai , Swiggy Instamart lays off 340 (Report verdict: CONTEXT-ONLY)

BOOK ALIGNMENT (weak; one genuine row, stated as such):

1. **TRANSFER: Multi-vehicle routing with capacity constraints.** Dimitri P. Bertsekas, *Rollout, Policy Iteration, and Distributed Reinforcement Learning*, 2020, p. 254, section 3.3: the multivehicle routing example (Example 3.2.2) with capacity constraints inside a constrained rollout / dynamic programming treatment. Gives: the optimization core of delivery-fleet operations, the cost side of the quick-commerce margin story. It does not bear on the layoff figure itself.
2. Named silence: 'quick commerce', 'dark store', and 'gig economy' all return EQ=0 / SIT=0, and 'vehicle routing' totals EQ=0 / SIT=1, 'last-mile' EQ=0 / SIT=1 (the last-mile row is a cloud-consolidation paper, not delivery). The library has essentially nothing on quick-commerce unit economics.

## SELECTED 11: @milb_central , Astros sign RHP Nestor Lorant (Report verdict: CONTEXT-ONLY)

BOOK ALIGNMENT (minor-league free-agent signing; same valuation family as Selected 03):

1. **TRANSFER: Replacement-level framework.** nflWAR (Extended Edition), section 4.2 "Comparing to Replacement Level," as cited under Selected 03. A minor-league free-agent signing is the purest replacement-level transaction in the sport: the player is valued against exactly the freely available baseline that framework formalizes.
2. **TRANSFER: Pitching WAR variant.** "Introducing Grid WAR: Rethinking WAR for Starting Pitchers" (situational-from-papers lane), as cited under Selected 03. Lorant is a right-handed pitcher; this is the library's baseball-native entry point for valuing one.

## SELECTED 12: @lasthumannode , Claude-Code clipping dashboard, repo comment-gated (Report verdict: TEST, architecture only)

BOOK ALIGNMENT (the dashboard and pipeline half of the item; the clipping content model itself is not portable per the report, and no book bears on it):

1. **IMPLEMENTATION: Observability engineering as the dashboard's design book.** *Observability Engineering*, 2nd Edition, Charity Majors, Liz Fong-Jones, George Miranda, 2026: the corpus row for the book (INDEX-BOOKS-C row C-BK-31) records its payload as "Event-first instrumentation schema rules baked into every service/agent wrapper; telemetry cost discipline." [crosswalk lane: verify in source before citing externally] The book's own extracted rows run through both masters ('observability' EQ=237 / SIT=462 across all books). Gives: event-first instrumentation and telemetry cost discipline, which is exactly the design grammar of a local dashboard that stores, watches, and routes media on a minimal-token budget.
2. **IMPLEMENTATION: Queueing model for the pipeline.** Bruce Hajek, *Random Processes for Engineers*, 2015, p. 205, section 6.8: M/M/m queue as a birth-death process with service rate mu_k = mu x min(k, m) and load rho = lambda / (m mu). Gives: the throughput and backlog math for an ingest-to-post pipeline with parallel workers.
3. **IMPLEMENTATION: Priority queue scheduling.** Peter L. Dordal, *An Introduction to Computer Networks*, 2nd Edition, 2023, p. 573, section 23.3 "Priority Queuing": worked subqueue scheduling arithmetic. Gives: ordering rules when one queue holds clips of unequal value.
4. **TRANSFER: Little's law for work in process.** Dossier [0523] "CoArena: Evaluating Computer-Use and Multi-Agent Systems in Real Time" (arXiv:2609.14239v1), section 4: "Little's law: E[in system] = lambda (E[Lq] + E[S])" (Eq. 9), alongside offered load rho = lambda E[S] / C (Eq. 8). Gives: the WIP-versus-throughput identity for sizing how many clips the dashboard should hold at once. [dossier row: cited as recorded]
5. Background: 'workflow' EQ=221 / SIT=147 and 'throughput' EQ=91 / SIT=226. 'transcoding' is EQ=0 / SIT=0: the library has no media-transcoding treatment, so the format/audio extraction step has no book counterpart.

## SELECTED 13: @gulfcoastupdates , Storms expected Wed Dec 3 (Report verdict: CONTEXT-ONLY)

BOOK ALIGNMENT (forecast post-processing; the engine's layer-5 weather inputs are this literature's output):

1. **IMPLEMENTATION: Post-processing NWP output for precipitation.** Dossier [1098] "Benchmark Dataset for Precipitation Forecasting by Post-Processing the Numerical Weather Prediction" (arXiv:2206.15241v2), section 4: objective min over w of E[loss(X_t, Y_t; w)] and the forecast form f(tau; X_t0, w, w_s) = P(y_tau | x history). Gives: how raw model output becomes a calibrated precipitation probability, the form a Dec 3 storm call should arrive in.
2. **IMPLEMENTATION: Ensemble surface forecasts with spread diagnostics.** Dossier [1584] "CNN-based Surface Temperature Forecasts with Ensemble Numerical Weather Prediction" (arXiv:2507.18937), section 4: ensemble mean (Eq. 1), spread S(t) (Eq. 3), spread-skill ratio, CRPS ensemble form (Hersbach 2000). Gives: the uncertainty accounting a two-rounds-of-storms forecast needs before it moves a game read.
3. **TRANSFER: Distribution-based forecast combination.** Dossier [0741] "Combining Distribution-Based Neural Networks to Predict Weather Forecast Probabilities" (arXiv:2103.14430), section 4: softmax binned PDF over K=100 bins and CRPS stacking of combined distributions. Gives: combining multiple forecast sources into one probability distribution.
4. Background: 'weather forecast' EQ=1,823 / SIT=58, 'numerical weather prediction' EQ=73 / SIT=9, 'precipitation' EQ=366 / SIT=42. This is one of the library's deep shelves; only the most usable rows are cited.

## SELECTED 14: @houseofhighlights , Ohio State shuts out Michigan (Report verdict: CONTEXT-ONLY)

BOOK ALIGNMENT (partial and flagged; the rivalry shelf is thinner than its counts suggest):

1. **FLAGGED: Rivalry-titled rows exist but their math does not survive inspection.** 'rivalry' EQ=2 / SIT=1. The two equations rows are titled "The effect of rivalry on performance and sabotage: evidence from the national football league" and "Can we throw out the record books? the effects of rivalry on market efficiency in college football betting markets," but the equation text recorded under both titles is the same boilerplate state-space/calibration blob recorded under unrelated titles in the same lane. [crosswalk lane artifact] Cited here so the count is honest: the library names the rivalry question but the extracted rows do not deliver rivalry math.
2. **TRANSFER: Home advantage as a causal estimate.** "How much does Home Field Advantage matter in Soccer Games? A causal inference approach for English Premier League analysis" (equations-from-papers lane, front matter; author and page not recorded in row). Gives: home advantage estimated causally rather than descriptively; soccer context, method transfers to a rivalry game played in one side's stadium. Background: 'home field advantage' EQ=655 / SIT=14.
3. Named silence: 'shutout' EQ=0 / SIT=2, and neither situational row is about scoreless games (one is a leaderboard-stability dossier using "shutout" metaphorically). No book in the masters treats shutout probability as its own object; it lives inside the scoring-distribution models cited in the earlier X map (Dixon-Coles family), not under its own name.

## SELECTED 15: @california_chisme , New CA booster-seat law Jan 1 2026 (Report verdict: CONTEXT-ONLY)

NO BOOK ALIGNMENT: context only. Verified silence, not a skipped search: 'booster seat' EQ=0 / SIT=0, 'seat belt' EQ=0 / SIT=0, 'child safety' EQ=0 / SIT=0. The library carries no child-restraint or traffic-safety-law material.

## SELECTED 16: @earthquake_answers , M5.0 Manhattan Beach 3D model (Report verdict: CONTEXT-ONLY)

BOOK ALIGNMENT (the magnitude-frequency law the 3D model visualizes, present only by analogy; stated honestly):

1. **TRANSFER (analogy only): Gutenberg-Richter as an exponential frequency law.** Dossier [0521] "Predicting Baseball Home Run Records Using Exponential Frequency Distributions" (arXiv:physics/0608228), section 4: assumption (a) as recorded, "the full population's small-event frequency predicts large-event likelihood (Gutenberg-Richter analogy)." The situational rows for the same dossier carry the library's own verdict on that paper: REJECT, an elegant analogy without calibration, its forward prediction falsified. Gives: the only Gutenberg-Richter-shaped statement in the masters, and the library itself flags the analogy as untrustworthy without calibration.
2. **TRANSFER: Power-law event sizes in self-organized criticality.** Equations-from-pdfs lane (book not recorded in row), p. 415, continuous phase transitions chapter: event size S with P(S) proportional to S to the power -tau, with earthquake models named in the exercise text. Gives: the statistical-physics form of the same size-frequency law.
3. **TRANSFER: Seismic waveform classification.** Shumway and Stoffer (2017), pp. 48-49 and 443-447, as cited under Selected 04.
4. Named silence: no seismology textbook exists in the masters. 'seismic' EQ=3 / SIT=1, 'Richter' EQ=3 / SIT=3 (sampled rows are statistical-physics analogies), 'tectonic' EQ=0 / SIT=0.

## SELECTED 17: @bleacherreport , Hawks' NBA Cup comeback (Report verdict: CONTEXT-ONLY)

BOOK ALIGNMENT (comeback probability is win-probability mass; basketball rows exist):

1. **TRANSFER (same sport family): Dynamic-prior in-game win probability for basketball.** Dossier [1542] "Bayesian estimation of in-game home team win probability for college basketball" (arXiv:2204.11777), verdict section as recorded: "a dynamic beta prior whose strength shrinks with elapsed time (preserving early-game comeback probability) plus a time-weighted pre-game win-probability anchor is a clean, portable template." Gives: comeback probability handled explicitly as a modeling choice, the exact quantity a "wildest comeback" post is implicitly quoting. College basketball context; the construction is the NBA one with different inputs.
2. **TRANSFER: Closed-form in-game win probability.** "iWinRNFL: A Simple, Interpretable & Well-Calibrated In-Game Win Probability Model for NFL" (equations-genuine-consolidated lane): logit WP(t) = beta_0 + beta_1 (score diff / sqrt(t_rem + 1)) + beta_2 EP(down, dist, yard line) + beta_3 timeout diff. [crosswalk lane: verify title in source before citing externally] NFL context; the score-diff-over-root-time-remaining term is the comeback-decay shape in any sport.
3. **TRANSFER: Runs and momentum in the NBA.** "The causal effect of a timeout at stopping an opposing run in the NBA" (situational-from-papers lane; statement text not recorded in row). Gives: the library's NBA-native entry on the run dynamics that produce comebacks.
4. Background: 'comeback' EQ=0 / SIT=10 (sampled rows are the items above plus a 1925 Rockne coaching text using "comeback play" in the football sense); 'win probability' EQ=2,232 / SIT=152.

## SELECTED 18: @kicks , College football cameramen reel (Report verdict: CONTEXT-ONLY)

NO BOOK ALIGNMENT: context only. Broadcast-craft appreciation; no technique is stated in the post and no library domain bears on it.

## SELECTED 19: @brigitteortizofficial , "Somewhere in another era" Houston carousel (Report verdict: CONTEXT-ONLY)

NO BOOK ALIGNMENT: context only. Photo set; no payload.

## SELECTED 20: @tomasi99 , Great-nephew Banks' birthday carousel (Report verdict: CONTEXT-ONLY)

NO BOOK ALIGNMENT: context only. Personal family post.

---

# INVENTORIED-ONLY ITEMS 21 TO 48 (feed positions 26 to 59)

Verdict note: the report assigns explicit verdicts only to Inventoried A (LEARN-ONLY), Inventoried B (TEST), and the @aitechorigin item (DUPLICATE). All other inventoried items are marked INVENTORIED (no verdict in report).

## INVENTORIED 21: @7r4nc35 , Vail Pass I-70 east closed at mile 212 (INVENTORIED)

BOOK ALIGNMENT (light): the closure is a mountain snow event; the weather post-processing cluster cited under Selected 13 (dossiers [1098], [1584], [0741]; 'precipitation' EQ=366 / SIT=42) is the library's treatment of the snowfall forecasting behind such closures. TRANSFER. Nothing in the masters treats road closure itself.

## INVENTORIED 22: @bleacherreport , Bo Jackson vs Michigan (INVENTORIED)

NO BOOK ALIGNMENT: context only. A historical highlight pairing; no mechanism stated and no library domain bears on it.

## INVENTORIED 23: @ryanhallyall , 60+ earthquakes off LA (INVENTORIED)

BOOK ALIGNMENT: the earthquake cluster cited under Selected 04 and 16 (Shumway and Stoffer 2017, pp. 48-49, 443-447; power-law event sizes, equations-from-pdfs p. 415). TRANSFER. The swarm-count claim itself (60+) has no library counterpart and stays as posted.

## INVENTORIED 24: @natgeotravel , John Muir Trail protection note (INVENTORIED)

NO BOOK ALIGNMENT: context only.

## INVENTORIED 25: @gamingzar , "Good guy Gabe" meme (INVENTORIED)

NO BOOK ALIGNMENT: context only.

## INVENTORIED 26: @hunterjoness , In the water during the M5.2 to 5.0 Manhattan Beach quake (INVENTORIED)

BOOK ALIGNMENT: the earthquake cluster cited under Selected 04 and 16. TRANSFER. Personal-experience footage; the alignment covers the event class, not the post.

## INVENTORIED 27: @bleacherreport , Ausar Thompson / Myles Turner tensions, Pistons vs Bucks (INVENTORIED)

NO BOOK ALIGNMENT: context only. On-court tension color; nothing in the masters bears on it.

## INVENTORIED 28: @cbsnews , College Board registration and financial-aid tools (INVENTORIED)

NO BOOK ALIGNMENT: context only. Caption was truncated in the run and no library domain (education finance, aid policy) was found in the masters.

## INVENTORIED 29: @secrethouston , Marvel universe taking over Houston in December (INVENTORIED)

NO BOOK ALIGNMENT: context only. Entertainment event promotion.

## INVENTORIED 30: @richardpodjr , "Updated list" of things stopped doing because of the quake swarm (INVENTORIED)

BOOK ALIGNMENT (light): the earthquake cluster cited under Selected 04 and 16 covers the event class behind the list. TRANSFER. The list itself is personal behavior color with no library counterpart.

## INVENTORIED 31: @wred01 , Vail snow "What is this Stuff!?!" (INVENTORIED)

BOOK ALIGNMENT (light): the precipitation and ensemble forecast cluster cited under Selected 13. TRANSFER. A snow-reaction photo; the alignment covers the snowfall forecasting domain only.

## INVENTORIED 32: @rosettacommons , AI-guided de novo protein design review (Report verdict: LEARN-ONLY) : VERIFIED FIND A

The underlying paper: Huettemann and Kortemme, "Programming biological behavior with AI-guided de novo protein design," *Molecular Cell* 2026, DOI 10.1016/j.molcel.2026.08.027 (verified at primary by the sweep). The design loop the review describes is: propose a sequence, score it with a physics energy function, search sequence space stochastically, and compose designed proteins into reaction networks with amplification, switching, and error correction.

BOOK ALIGNMENT:

1. **IMPLEMENTATION: The molecular energy function in closed form.** Steven LaValle, *Planning Algorithms*, 2006, p. 184, section 1.14 (protein-ligand docking): the energy function e(q) built as a sum over bonds of Kb (R - R0) squared terms plus a sum over angles of Ka (alpha - alpha0) squared terms, with torsional and nonbonded terms in the same construction. Gives: the bond/angle energy decomposition that structure-scoring functions, Rosetta's included, are built from. This is the single most on-mechanism equation in the library for this item.
2. **TRANSFER: Protein reaction networks as designed dynamical systems.** Karl Astrom and Richard Murray, *Feedback Systems*, 2008 (title recorded in rows as "Feedback Systems1"): equations rows at p. 72 work a genetic circuit example with protein concentration traces (parameters n = 2, alpha = 0.5, and rate constants as recorded); situational rows at p. 71 ("If the dynamics of the circuit are designed properly, the resulting protein concentrations will oscillate") and p. 129 (equilibrium of competing protein concentrations at approximately (1/(mu n) - 1, mu)). Gives: designed protein circuits analyzed as feedback systems with oscillation and equilibrium conditions, which is the review's destination (programmable networks, switch-like responses) stated in control-theory form.
3. **IMPLEMENTATION: Simulated annealing, the search half of the design loop.** Textbook treatment in the reassembly lane (book not recorded in row), section 12.9.1 "Simulated annealing," pp. 574-576: proposal x' = x_t + epsilon, Metropolis-style acceptance of the new state, and the cooling schedule T_{t+1} = gamma T_t. A second treatment: *Algorithms for Optimization* (author not recorded in row), p. 163, adaptive simulated annealing step sizes. Gives: the stochastic search Rosetta-style design runs over sequence space.
4. **TRANSFER: Boltzmann weighting of states.** Equations-from-pdfs lane (book not recorded in row), p. 82: the Boltzmann distribution with kB = 1.3807 x 10^-23 J/K; further rows at pp. 274 and 416. Gives: the probability-over-energy-states form that turns an energy function into a design distribution. Background: 'Boltzmann distribution' EQ=11 / SIT=1, 'free energy' EQ=220 / SIT=18, 'Monte Carlo' EQ=1,618 / SIT=266 (the sampling engine paired with the annealing above).
5. **Background and named silence:** 'protein' EQ=140 / SIT=143 exists, but sampled rows are gene-circuit dynamics (item 2), anatomy text (OpenStax *Anatomy and Physiology*, 2013, pp. 76-77, amino acids and denaturation), and network-science protein-interaction counts (2,018 proteins, 2,930 binding interactions, equations-from-pdfs p. 84). By name, 'protein folding' EQ=0 / SIT=0, 'protein design' EQ=0 / SIT=0, 'de novo protein' EQ=0 / SIT=0, 'energy landscape' EQ=0 / SIT=0. The library supports the design loop's machinery (energy scoring, stochastic search, network dynamics) but contains no protein-folding or protein-design text as such. See Honest Gaps.

## INVENTORIED 33: @aitechorigin , 12-slide news carousel (Cloud One breach, Nvidia shipment pause, WhatsApp eSIM) (Report verdict: DUPLICATE of the 2026-11-28 AM run)

NO BOOK ALIGNMENT: context only. Duplicate item, and its three topics are as-posted news claims with no library counterpart searched out for a duplicate.

## INVENTORIED 34: @memezar , KFC night-shift meme (INVENTORIED)

NO BOOK ALIGNMENT: context only.

## INVENTORIED 35: @lushhvisuals , "Lavender hush" arctic twilight (INVENTORIED)

NO BOOK ALIGNMENT: context only. Scenery photography.

## INVENTORIED 36: @kings_slowpitch_softball , Adriam Guedez "#430footer" (INVENTORIED)

NO BOOK ALIGNMENT: context only. A slowpitch highlight claim; the masters contain no softball or batted-ball-distance treatment to align it with, and none is manufactured here.

## INVENTORIED 37: @codyconk , Lower Yosemite Falls rainbow and snow (INVENTORIED)

NO BOOK ALIGNMENT: context only. Scenery photography.

## INVENTORIED 38: @bleacherreport , LeBron "still cooking" Year 24 (INVENTORIED)

BOOK ALIGNMENT:

1. **TRANSFER: Athletic ageing envelope.** Dossier [1498] "Modelling Athletic Ageing Relative to an Estimated Performance Envelope" (arXiv:2608.06635v2), as cited under Selected 03: age-conditional performance envelope via GAMLSS, each athlete a geometric transformation of it. Gives: the formal version of the Year-24 question, where a 24th season sits relative to the age-conditional envelope. [dossier row: cited as recorded]
2. **IMPLEMENTATION: Age-drift in latent skill.** equations-from-repos lane (book not recorded in row): PyMC Gaussian Process and spline tools for age-related drift in latent skills. Gives: the estimable form of the same curve.
3. Background: 'aging curve' EQ=3 / SIT=5, 'peak age' EQ=0 / SIT=3. The shelf is thin but real, and it is the same shelf the signing items (Selected 03, 11) draw on.

## INVENTORIED 39: @davidjharrisjr , Kash Patel / 29 scam compounds / $17B seized, as posted (INVENTORIED)

BOOK ALIGNMENT (the fraud-detection domain; the post's figures stay as posted and UNVERIFIED):

1. **TRANSFER: Fraud detection as a cost-weighted classification problem.** Shalev-Shwartz and Ben-David, *Understanding Machine Learning*, 2014, p. 245, section "Multiclass, Ranking, and Complex Prediction Problems": the F-beta loss form (delta(y', y) = 1 - F_beta) introduced, per the row's description, "in the application of a fraud detection system." Gives: detection quality scored under asymmetric error costs, the frame for any scam-compound screening claim.
2. **IMPLEMENTATION: Production fraud detection and drift.** *Machine Learning Systems Vol. 2: At Scale*, Vijay Janapa Reddi (ed.) et al., 2026, pp. 1240-1241, section 14.4.2.4 "Production fraud detection drift analysis": chi-square drift statistic over transaction samples with a baseline distribution (mu_base = 4.2, sigma_base = 1.1 log-dollars as recorded). Gives: how a deployed fraud system notices its input distribution moving, the operational half of fraud enforcement at scale.
3. Background: 'fraud detection' EQ=18 / SIT=11.

## INVENTORIED 40: @gamingzar , "That's impressive af" carousel (INVENTORIED)

NO BOOK ALIGNMENT: context only. No payload stated beyond a reaction caption.

## INVENTORIED 41: @footballforever , Valdes-Scantling re-signed / Rodgers (INVENTORIED)

BOOK ALIGNMENT (light): the replacement-level framework cited under Selected 03 (nflWAR, section 4.2). A mid-season wide receiver re-signing is a replacement-level transaction, and this one is football-native, so the nflWAR row is DIRECT here rather than TRANSFER: value of a street free agent measured against the replacement baseline his signing replaces.

## INVENTORIED 42: @heartofsteeljewelry , Los Angeles accessories (INVENTORIED)

NO BOOK ALIGNMENT: context only. Product photography.

## INVENTORIED 43: @northtexasweathercenter , Mega windstorm Southern Plains (INVENTORIED)

BOOK ALIGNMENT: the forecast post-processing and ensemble cluster cited under Selected 13 (dossiers [1098], [1584], [0741]). TRANSFER. A windstorm outlook is an ensemble surface-forecast product; the alignment covers the forecasting domain, not the post's specific call.

## INVENTORIED 44: @appinventiv4ai , Cricket "Guess who's back" (INVENTORIED)

BOOK ALIGNMENT (light):

1. **TRANSFER: Ability estimation for cricket batsmen.** "Finding your feet: A Gaussian process model for estimating the abilities of batsmen in Test cricket" (situational-from-papers lane; statement text not recorded in row). Gives: the library's cricket-native ability model, the rating machinery behind any comeback or return claim about a batsman.
2. Background: "Individual and team performance in cricket" also appears in the situational master. The post itself is a headline-only return teaser, so the alignment is domain-level only.

## INVENTORIED 45: @davidjharrisjr , Nick Shirley charity-fraud claim, as posted (INVENTORIED)

BOOK ALIGNMENT: the fraud-detection cluster cited under Inventoried 39 (Shalev-Shwartz and Ben-David 2014, p. 245; *Machine Learning Systems Vol. 2*, 2026, pp. 1240-1241). TRANSFER. The claim itself stays as posted and UNVERIFIED; the alignment covers the detection domain only.

## INVENTORIED 46: @bleacherreport , "Bron getting comfortable in Philly" (INVENTORIED)

BOOK ALIGNMENT (light): the ageing-envelope cluster cited under Inventoried 38 (dossier [1498] and the PyMC age-drift tooling). TRANSFER. A second Year-24 LeBron item in the same run; the alignment is the aging-curve shelf, nothing more.

## INVENTORIED 47: @evolving.ai , AI labs breakthrough claim, computer scientist says (INVENTORIED)

NO BOOK ALIGNMENT: context only. Headline only, slides unread in the run, no claim specific enough for the library to bear on. The generic LLM shelf ('large language model' EQ=3,059 / SIT=480) is not an alignment for an unspecified breakthrough claim.

## INVENTORIED 48: @gittrend.io , FlyDrones: a fruit-fly connectome flies a drone (Report verdict: TEST) : VERIFIED FIND B, strongest find of the run

The item: the published male fruit-fly central nervous system connectome (MaleCNS v1.0, roughly 166,000 neurons, roughly 25M connections) simulated live in the browser; camera input drives the fly's visual system, neural activity is read out through 4 descending neurons as stick commands, optic-flow reflexes respond to hand gestures, and the sibling-implementation critique sets the acceptance test: ablate the network and show behavior degrades.

BOOK ALIGNMENT (the library's control and neural-network spine carries this item; the connectome-specific shelf is thin and is named as such):

1. **IMPLEMENTATION: PID control, the stick-command layer.** Karl Astrom and Richard Murray, *Feedback Systems*, 2008 (title recorded in rows as "Feedback Systems1"), Ch. 10 "PID Control," section 10.1, p. 305: the ideal PID input/output relation u = kp e + ki integral of e + kd derivative of e, with worked gain sets at p. 307 (kp = 2.5 with ki and kd variations as recorded) and the time-delay form at p. 248, section 8.2. Gives: the classical controller that sits between any neural readout and a drone's motors; if the connectome's 4 descending-neuron outputs are stick commands, this is the math that turns them into stable flight.
2. **IMPLEMENTATION: Kalman filtering, the state-estimation layer.** Same book, section 7.4 "Kalman Filtering," pp. 227-229: discrete system x[k+1] = A x[k] + B u[k] + F v[k], y[k] = C x[k] + w[k], with the error covariance P[k] recursion. Gives: sensor fusion and state estimation for the drone half of the loop. Background: 'Kalman filter' EQ=847 / SIT=78.
3. **IMPLEMENTATION: Observability, whether the readout can see the state.** Same book, Ch. 7: Definition 7.1 (observability) at p. 214 and Theorem 7.1 (observability rank condition, observability matrix full rank) at p. 215, both in the situational master. Gives: the formal test for the item's central design bet, that 4 descending neurons suffice to read out controllable state. If the readout fails an observability-style test, the pilot claim fails with it.
4. **TRANSFER: The connectome as a weighted graph.** Sebastien Bubeck, *Convex Optimization: Algorithms and Complexity* (title recorded as "Convex Optimization Algorithms And Complexity"), p. 117: the graph Laplacian L = D - A, with the same definition in the equations-from-pdfs lane at pp. 729 and 787 (L = D - W for a weighted adjacency W). Gives: the spectral machinery for analyzing a fixed wiring diagram as a graph, which is what a connectome is once the biology is abstracted. Background: 'graph Laplacian' EQ=21 / SIT=12.
5. **TRANSFER: Neural network function form.** Francis Bach, *Learning Theory from First Principles*, 2024, p. 265, section 9.2 "Single Hidden-Layer Neural Network": f(x) = sum over j of eta_j sigma(w_j transpose x + b_j). Gives: the standard analytic form against which a biological network's input-output map is compared. Background: 'neural network' EQ=10,791 / SIT=1,151, the library's deepest shelf.
6. **TRANSFER: Spiking network treatments.** 'spiking neural' EQ=150 / SIT=2, sampled as papers rather than books (for example "EEvAct: Early Event-Based Action Recognition with High-Rate Two-Stream Spiking Neural Networks," section III). Gives: event-based spiking formulations, the closest formal cousins of the fly simulation's neuron model in the masters.
7. **Background and named silence:** 'connectome' EQ=6 / SIT=0, and the sampled rows are a human neuroimaging pipeline (C-PAC, Configurable Pipeline for the Analysis of Connectomes, crosswalk lane) and a correlation-matrix code fragment, not insect neuroscience. 'Drosophila' EQ=0 / SIT=2 (sampled rows are genomics and miRNA text). 'reservoir computing' EQ=0 / SIT=0, 'optic flow' EQ=0 / SIT=0, 'central pattern generator' EQ=0 / SIT=0, 'integrate-and-fire' EQ=0 / SIT=0, 'quadcopter' EQ=0 / SIT=1. The library grounds the control theory and the network analysis around FlyDrones completely, and contains nothing on the fly brain itself. See Honest Gaps.

---

# HONEST GAPS: where the books are silent

1. **Protein folding and design by name: total silence.** 'protein folding', 'protein design', 'de novo protein', and 'energy landscape' all return EQ=0 / SIT=0. The Rosetta alignment above is built from the design loop's machinery (energy functions, simulated annealing, Boltzmann weighting, gene-circuit dynamics), not from any protein-design text. No Rosetta software documentation exists in the masters.
2. **The fly brain itself: silence.** No connectomics textbook, no Drosophila neuroscience, no optic flow, no reservoir computing, no central pattern generators, no integrate-and-fire neuron models (all EQ=0). FlyDrones is grounded through control theory (Astrom and Murray) and graph/network analysis only.
3. **Aftershock sequences: silence.** 'aftershock' EQ=0 / SIT=0. The 347 'Omori' rows are a false positive: they cite the logician Omori Hitoshi. There is no Omori law, no ETAS model, and no seismology textbook in the library; the earthquake items are carried by one time-series book's discrimination chapters and statistical-physics analogies.
4. **Magnitude scales: analogy only.** Gutenberg-Richter appears once as an analogy inside a baseball records paper whose own library verdict is REJECT, and once as a statistical-physics power law. No row states the law as seismology.
5. **Child restraint and traffic safety law: total silence.** 'booster seat', 'seat belt', and 'child safety' all EQ=0 / SIT=0.
6. **Quick-commerce economics: silence.** 'quick commerce', 'dark store', 'gig economy' all EQ=0 / SIT=0; 'vehicle routing' has exactly one situational row. The Swiggy item's actual subject, discount-driven margin collapse, has no book counterpart.
7. **Drug testing by name: silence, one paper deep.** 'drug test' EQ=0 / SIT=0. The domain is carried by a single doping-detection paper (copula-based Bayesian framework, crosswalk lane). 'doping' EQ=701 is mostly semiconductor physics; 'steroid' rows are clinical corticosteroid text.
8. **Rivalry math: titles without content.** The two rivalry-titled equations rows carry a boilerplate equation blob shared with unrelated titles in the crosswalk lane. The library cannot currently ground a rivalry effect, a shutout probability, or a comeback probability under those names; comebacks are grounded only through the win-probability literature.
9. **Baseball WAR by name: nearly silent.** 'wins above replacement' EQ=0 / SIT=4. The valuation shelf is real but lives under other names (nflWAR replacement level, Grid WAR, athletic ageing, counterfactual player valuation).
10. **Media pipeline specifics: silence.** 'transcoding' EQ=0 / SIT=0. The clipping dashboard is grounded through observability and queueing, not through any media-processing text.
11. **LLM prompt caching: silence.** Cache rows are CPU and distributed-systems caching. Selected 01's cache-hit-rate quota claim has no book counterpart, and no row in either master can confirm or kill the post's quota figures.

## Method note on the 22 NO ALIGNMENT items

Each NO BOOK ALIGNMENT verdict above follows the same rule as the X map: the item's domain terms were counted (see Count Proof), samples were checked where counts were nonzero, and where the counts were zero or the sampled rows did not bear on the item, the entry says so plainly. Personal and family posts (Selected 02, 05, 19, 20 and their inventoried counterparts) were not force-matched to incidental word hits.
