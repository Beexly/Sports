# DEEP DIG: the thin and empty families (2026-11-28)

Second-pass mining of Garrett's book/PDF corpus, going deeper than the
first-pass pattern classification in SIGNAL-TAXONOMY-BOOKS.md. Method: wide
strong-phrase term sets run over both masters (EQUATIONS-MASTER.jsonl,
940,102 rows; SITUATIONAL-MASTER.jsonl, 102,082 rows), every candidate read
by hand, and source-level reading of the full texts the masters point to
(arXiv e-print LaTeX sources in extraction-output/eprint-cache-r4, book
texts in full-library-2026-11-12/text, drive-books PDFs extracted direct).

Counts format below: master matches under the strong-phrase set / of those,
rows carrying a number / sports-context rows / sports-context rows carrying
a number. Strong-phrase sets are deliberately narrower than the taxonomy's
loose keywords, so totals run lower than the audit's raw counts while
precision runs far higher. Both are reported so the trail is auditable.

Headline: the audit's two hardest zeros are beaten. Rest has real equations
now (an NBA structural-fatigue model with signed coefficients), and special
teams has a complete punt and kick valuation framework (a fourth-down paper
the first pass classified elsewhere). Momentum has the canonical hot-hand
numbers, from a PDF sitting in research-library/pdfs that the taxonomy's
noise filter buried. Weather effect sizes and divisional/rivalry effects are
now PROVEN empty at source level, not just unflagged: the two most likely
modern NFL analytics books were read directly and contain none.

---

## 1. Rest / schedule density

Audit: 25 situational rows, ZERO equations. Verdict now: **FOUND** (NBA and
soccer evidence; no NFL-native estimate exists in stock).

### Quantified finds

**Stephen, Yep, Fain, Yurko, Horowitz, "Tired of Misattribution, Modeling
Player Fatigue in the NBA" (arXiv:2112.14649, Nov 2021).** Full LaTeX source
read from eprint-cache-r4. Structural Fatigue model: two-stage regression of
game net rating on strength proxy, then residuals on schedule features,
2010-2019 NBA seasons (airball travel data). Significant coefficients, all
in net rating points per 100 possessions, from the visiting team's frame:

- Rest differential: **+0.35 net rating per day of rest advantage** over the
  opponent (statistically significant).
- Third game in four days: **-1.290 net rating** (significant).
- Second leg of a back-to-back: NOT significant (a quantified negative; the
  conventional-wisdom rest effect is not where people think it is).
- First-stage intercept: visiting teams disadvantaged by **-2.81 net rating**
  on average; strength coefficient 0.968 per point of net-rating difference;
  first-stage adjusted R-squared 0.2262. Second-stage (all schedule factors
  together) adjusted R-squared under 0.001: the effects are real but explain
  under 0.1% of game variance. Provenance entries must carry that caveat.

Injury dose-response, cited inside the same paper from Lewis, "It's a
hard-knock life: game load, fatigue, and injury risk in the NBA," J. Athletic
Training 53 (2018) 503-509, over 70,000 NBA games and 1,600 injury events:

- Injury likelihood **+2.87% per 96 minutes played**.
- Injury likelihood **-15.96% per day of rest**.

Workload-window regressions (same paper, 2015 season, n = 19,751 player
games over 15 minutes): playtime-adjusted prior-distance coefficient turns
negative at the 5-day window (p = .003) and 7-day window (p = 1.1e-6);
exertion-performance regressions top out at adjusted R-squared 0.0013
(FG%, 12+ minute subset). Kawhi Leonard load-management case study:
difference-of-means test on Player Impact Estimate found NO significant
short-run benefit from extra rest. Schedule-density history: four-in-five
instances fell from 76 (2012-13) to 23 (2016-17) to extinct (2017-18) as the
season lengthened from 170 to 177 days.

**Congestion performance decrements, soccer (transfer evidence).**
Clemente and Sarmento (eds.), Fitness Assessment and Monitoring in Team
Sports (MDPI), Int. J. Environ. Res. Public Health 2021, 18, 4134, book
pp. 87-88, read at source: after three consecutive-day simulated matches,
measured 1 hour post: 30-m dash -5%, 30-m timed hop -11%, balance -16%,
agility t-test -5%, 6 x 10-m shuttle run -4%, Yo-Yo IR1 -19%; total distance
in matches 2-3 ran 5-9% shorter; maximal muscle strength requires at least
three days to fully recover; seven matches in seven days decreased
testosterone concentration (Moreira et al., cited there). This is the
quantified basis a short-week multiplier can cite, labeled as a soccer
transfer, not an NFL measurement.

Also in stock, as method not measurement: the GSE ACTE ledgers (brief 1563
family) specify age-conditioned short-week/travel effect estimation on
nflverse 2019-2024 with adoption gates, and state plainly that effect sizes
there are "graphical only" with unconfoundedness likely violated. No
NFL-native rest number exists in the corpus. The wiring order's provenance
pass should cite Stephen et al. for the functional form (rest differential,
3-in-4 indicator) and mark the NFL coefficient itself unsourced.

### Trail

Masters: equations 8 / 4 / 7 / 4; situational 23 / 5 / 16 / 4 under terms:
rest differential, days of rest, rest advantage/disadvantage, back-to-back,
short week, short rest, bye week, mini-bye, schedule/fixture congestion,
games in N days, Thursday night football, days between games. Sources
opened: arXiv:2112.14649 full text (39 equations rows, 1 situational row in
the masters); MDPI team-sports volumes at source; Severini full text
(searched: no rest content); Football Analytics with Python and R full text
(searched: no rest content).

---

## 2. Weather quantification

Audit: 528 rows, ZERO quantified sports adjustment. Verdict now:
**PROVEN EMPTY** for game-performance effect sizes in the book/PDF stock.

### What the dig actually found

- No points-per-mph, points-per-degree, or passing/kicking effect size for
  wind, rain, snow, or temperature exists anywhere in the masters or in the
  source books read. The equations master's 176 strong-phrase matches are
  weather-forecast post-processing papers (EMOS, Pangu-Weather, HRRR
  verification), not sports.
- The two most likely modern sources were read at full text and contain
  none: Severini, Analytic Methods in Sports, 3rd ed. (no weather analysis),
  and Eager and Erickson, Football Analytics with Python and R, where
  weather appears only as an unanswered exercise ("Does pregame weather
  affect either total?", ch. 6) and as a qualitative market-adjustment remark
  (pp. 549, 6065 in extraction order). Congelio, Introduction to NFL
  Analytics with R, carries temperature and wind only as nflverse data
  columns, no estimated effect.
- The corpus does contain GSE's own unbuilt proposal (brief 0272): a causal
  mediation design for a totals-model weather adjustment, gated on "PIIE at
  delta = 10 mph significant at 5% with the expected sign" on 2015-2022
  data. That is a method to produce the number, not a number. Provenance
  must not cite it as one.
- Adjacent quantified weather physics (ball flight, not player performance)
  lives under family 3: temperature-driven air-density changes moved a
  soccer ball's landing point 16.6 cm (Brazuca, 12 vs 27 C) and 24.5 cm
  (Jabulani, 3 vs 18 C) in arXiv:1710.02784. A GSE ledger row prices air
  density for sprinting: temperature alone worth 0.02 s over the 15-35 C
  range, combined hot-humid extremes 0.1+ s (brief 1711 family). Neither is
  an NFL scoring adjustment.
- Heat-stress protocol numbers exist in a military source: Davis (ed.),
  Combat Medic Specialist Fieldcraft II (Borden, 2023), ch. 30: MOPP/body
  armor raises WBGT by about 10 F; maximum recommended daily water intake
  12 quarts (11.4 L); work-rest cycles per TRADOC Regulation 350-29 (the
  table itself is referenced, not reproduced). Usable for a heat index
  definition, not for a totals adjustment.

### Trail

Masters: equations 176 / 15 / 19 / 7; situational 37 / 12 / 7 / 1 under
terms: wind speed/chill/effect, mph wind, rainfall, precipitation, snowfall,
temperature effect/impact, weather effect/impact/condition, cold/hot
weather, humidity. Sources opened at full text: Severini 3rd ed., Football
Analytics with Python and R, Congelio, Fujii Machine Learning in Sports
(environmental factors mentioned once, no numbers), all four MDPI sports
volumes (session conditions reported, e.g. 31.1 +/- 2.6 C, but no performance
effect), Combat Medic Fieldcraft II.

---

## 3. Altitude / surface / dome

Audit: probes returned zero. Verdict now: **THIN**. Ball-flight altitude is
quantified with real physics; playing-surface and dome performance effects
are **PROVEN EMPTY**.

### Quantified finds

**Air density at altitude (the parameter everything else hangs on).**
GSE brief 1699 (humidor/baseball aerodynamics ledger): Denver atmosphere
rho = 0.91809 kg/m3 vs 1.0793 kg/m3 at sea level at 70 F (about 15% lower);
kinematic viscosity nu = 2.095e-5 m2/s vs 1.8263e-5 at sea level. Drag and
lift forces scale directly with rho, so this pair parameterizes any
kicking/punting distance premium at altitude.

**Soccer ball flight at altitude.** "An Aerodynamic Analysis of Recent FIFA
World Cup Balls" (arXiv:1710.02784), full LaTeX source read: air-density
variation over the altitude and temperature ranges encountered reaches up
to 23%; identical kicks launched at sea level vs Brasilia (about 1,200 m)
differ at the out-of-play point by 49.0 cm (Brazuca) and 82.0 cm (Jabulani);
Johannesburg sits at about 1,750 m, La Paz 3,600 m as reference points;
density follows the barometric formula with temperature lapse rate, given
in the paper's Section on altitude. Transferable to NFL kicking as a
density-correction method; it is not a measured NFL effect.

**Surface and dome:** nothing. Full-text greps across all 218 library book
texts return turf only as field-preparation prose in vintage football books
and as a study-condition line in MDPI work (one 5-a-side study on clay vs
artificial turf, citation only, no effect extracted). No turf-vs-grass
injury or performance effect size, and no dome split, exists in the stock.

### Trail

Masters: equations 114 / 9 / 17 / 5; situational 39 / 9 / 19 / 8 under
terms: altitude, elevation, Denver, mile high, artificial turf, playing
surface, turf vs/versus, natural grass, domed stadium, dome, retractable
roof, indoor stadium. Sources opened: arXiv:1710.02784 full text (198
equations rows, 4 situational rows in the masters); all books-a-sports,
books-b-medical, books-c-systems, books-d-models texts grepped for
altitude/hypoxia/turf/WBGT.

---

## 4. Divisional / rivalry

Audit: 11 situational rows, 1 equation. Verdict now: **PROVEN EMPTY** for
any quantified familiarity, division-game, or rivalry performance effect.

### What the dig actually found

- The wider pass (79 situational matches under divisional/division
  game/rivalry/familiarity terms) adds nothing with an effect size: the
  Cavanaugh scouting passage (Inside Football, p. 224) remains the family's
  entire qualitative stock, and the rest is scheduling structure and GSE
  ledger caveats about non-uniform schedules breaking Bradley-Terry
  assumptions (6 divisional games named as the misspecification signature).
- The one quantified divisional artifact is structural, from "Fairness,
  Travel, and Market Potential: An Optimization Framework for NBA
  Expansion" (arXiv:2512.16968, 203 equations rows in the master): over a
  five-season rotation each team plays 20 games against every in-division
  opponent and 18 against each out-of-division conference opponent, and
  travel burden under current structures runs 15.8% (Minnesota), 13.9%
  (Memphis), and 11.9% (New Orleans) above each team's ideal. Scheduling
  arithmetic, not a familiarity effect.
- No home-edge-in-division estimate, no rivalry-intensity measure, and no
  second-meeting adjustment exists anywhere in the masters or the source
  texts read. If the engine wants a rivalry feature, the corpus offers no
  provenance for its coefficient; it must be fit on data and labeled
  unsourced, exactly as the wiring order prescribes.

### Trail

Masters: equations 22 / 9 / 16 / 9; situational 79 / 3 / 22 / 1 under terms:
divisional, division game/opponent/matchup/rival, rivalry, rival team,
intra-division, within division, familiarity. Sources opened: Cavanaugh at
source (taxonomy citation re-verified), arXiv:2512.16968 rows, NFL Record
and Fact Book listings (divisional playoff results only).

---

## 5. Travel

Audit: 6 situational rows. Verdict now: **FOUND** (NBA), including a
quantified negative for distance itself.

### Quantified finds

All from Stephen et al., arXiv:2112.14649, Structural Fatigue model
(2010-2019 NBA, airball data), full text read:

- **Flight distance: NOT significant.** Team flight distance, flight
  distance difference, and windowed versions of both were all insignificant
  in the second-stage regression. Distance alone is a proven null in this
  corpus, which is itself a provenance-grade result: it tells the
  provenance pass not to source a miles coefficient from this library.
- **Three-hours-back travel: -1.740 net rating** (significant). Traveling
  from the east coast to the west (three time zones back) is the one
  timezone variable that survived; the other timezone-shift metrics did
  not. (The paper also cites an earlier t-test/ANOVA study finding a
  significant west-to-east mean difference attributed to circadian rhythm:
  direction findings conflict across studies, and the provenance entry
  should say so.)
- Travel-burden extremes, 2014-15 season: Portland flew over 62,000 miles;
  Cleveland 35,000 miles.
- Structural travel burdens (arXiv:2512.16968): Minnesota, Memphis, and New
  Orleans sit 15.8%, 13.9%, and 11.9% above their ideal travel under the
  current NBA structure.
- The causal hangover study (arXiv:2412.21181v1, brief 0281) models jetlag
  as a control and finds the market already prices it: its ledger states
  spreads incorporate fatigue/jetlag/rest, which is why its controls come
  out null. A useful honesty anchor for any travel feature's expected size.

### Trail

Masters: equations 137 / 10 / 36 / 5 (bulk is routing and optimization
senses of travel, as the audit warned); situational 5 / 3 / 4 / 3 under
terms: travel distance/fatigue/schedule/load, miles traveled, time zones
crossed, eastward, westward, road trip, cross-country flight, circadian
travel, jet lag. Sources opened: arXiv:2112.14649 and arXiv:2512.16968 at
full text/row level; brief 0281 ledger rows.

---

## 6. Sleep / circadian

Audit: 207 rows, Hooper index quantified. Verdict now: **THIN**. One
body-clock performance number exists beyond Hooper; there is no jet-lag
performance curve and no sleep-duration effect size in the stock.

### Quantified finds

- The -1.740 net rating for three-hours-back travel (family 5) is the
  corpus's only quantified circadian-disruption performance effect. It is a
  timezone variable, not a sleep variable, and provenance should label it
  as such.
- Hooper index remains the sleep quantification: fatigue, stress, DOMS, and
  sleep quality each scored 1-7 and summed (Clemente-Sarmento MDPI, p. 27;
  Oliveira-Brito MDPI, p. 25, weekly sums used as monitoring variables).
  Oliveira-Brito p. 29 reports NULL correlations between sleep and the other
  monitored variables, attributed by the authors to insensitive self-report
  metrics: the stock's own evidence says the instrument is weak.
- A clinical sleep protocol with numbers, from the Guideline for
  Concussion/Mild Traumatic Brain Injury (ONF), pp. 140-144: if sleep
  efficiency exceeds 85% and daytime sleepiness persists, increase the
  sleep window by 15-20 minutes weekly; worked example average sleep time
  = 42 / 7 = 6 hours. Sleep-restriction therapy arithmetic, not an
  athlete performance effect.
- Tooling without data: the MegaSweep manifest in the equations master
  catalogs GGIR (per-night sleep plus circadian IS/IV and L5/M10 indices)
  and pyActigraphy (circadian indices, sleep/wake scores), both marked
  "No dataset in-repo." The measurement stack exists; no measured athlete
  sleep dataset does.

### Trail

Masters: equations 28 / 3 / 3 / 1; situational 12 / 2 / 4 / 0 under terms:
sleep quality/duration/deprivation/loss/debt/efficiency, circadian, jet
lag, Hooper, body clock, chronotype, melatonin, hours of sleep, sleep
extension. Sources opened: all MDPI sports volumes grepped for sleep,
circadian, jet lag at full text (circadian appears only as an HRV
measurement nuisance to be controlled); concussion guidelines; Stephen et
al. full text.

---

## 7. Nutrition / recovery

Audit: 171 rows, 13 quantified. Verdict now: **THIN**. A handful of exact
physiological constants exist; no athlete fueling protocol with effect
sizes (no g/kg carbohydrate prescription, no hydration performance curve)
exists in the stock.

### Quantified finds

- **Glycogen-water binding: each gram of glycogen is stored in human
  muscle with at least 3 g of water.** Oliveira-Brito (eds.), Wellness,
  Fitness and Performance Monitoring in Athletes (MDPI), phase-angle/body
  composition chapter, read at source. This is the constant a glycogen
  fatigue model needs for the mass/hydration side.
- **Diet composition guideline used in an athlete study: carbohydrates
  60-65%, protein 15-20%, fat 15-20%** of daily energy (same volume,
  p. 81 of the extracted text; adopted from a triathlete study). A
  prescription, not an effect size.
- Fluid-distribution marker: ECW/ICW ratio 0.7 +/- 0.1 reported for women
  athletes, with the study's soccer athletes at 0.60 / 0.59 / 0.59 across
  the season (same chapter); lower ratios associated with improved
  performance in the cited literature.
- Heat/hydration protocol numbers (military, Davis Fieldcraft II, ch. 30):
  maximum recommended daily water intake 12 quarts (11.4 L); MOPP/body
  armor adds about 10 F to WBGT. See family 2.
- The masters' apparent nutrition quantification is a mirage: the
  equations master's 32 strong-phrase matches with 14 number-bearing rows
  are ALL traumatic-brain-injury pharmacology (rapamycin, ketamine, MF6
  dosing in mg/kg in rodent models), zero sports-context rows. Any
  g/kg figure pulled naively from the masters for this family would be a
  drug dose. Flagged here so the provenance pass does not make that error.

### Trail

Masters: equations 32 / 14 / 0 / 0; situational 26 / 3 / 3 / 0 under terms:
glycogen, carbohydrate intake/loading/ingestion, hydration, dehydration,
fluid intake, protein intake, caffeine, creatine, sodium bicarbonate,
beetroot, energy availability, g per kg, g/kg, nutrient timing, fueling.
Sources opened: all four MDPI sports volumes grepped at full text;
OpenStax Anatomy and Physiology (glycogen treated qualitatively);
Combat Medic Fieldcraft II.

---

## 8. Special teams / drive start / fair catch

Audit: thin, Severini section 3.5 EP the only known math. Verdict now:
**FOUND**. A complete valuation framework exists in a paper the first pass
filed under fourth-down decisions.

### Quantified finds

**"Analytics, have some humility: a statistical view of fourth-down
decision making" (arXiv:2311.03490; 170 equations rows, 4 situational rows
in the masters).** Section 2.3 and 2.5 and Appendix B give, in win
probability terms:

- Punt value: WP(punt) = E_punt[ 1 - WP1(yardline y' after the punt) ],
  the expectation taken over the punt's resulting field-position
  distribution. This is drive-start value stated as an expectation, the
  exact object the wiring order asks to compute.
- Expected next yardline after a punt, as a fitted model:
  E_punt[next yardline] = alpha . B-spline(yardline, df = 4) + beta1 . pq +
  beta2 . pq . yardline, where pq is punter quality.
- PYOE (punt yards over expected): actual yardline after the nth punt
  minus the model-expected yardline, a punter metric built exactly like
  RYOE (Appendix B), alongside FGPA (field goals above expectation) with
  the FG make model logit P(make FG) = alpha . B-spline(yardline, df = 5)
  + beta . kq (kicker quality).
- Made field goal: WP(make FG) = 1 - E_kickoff[ WP1(yardline y',
  s' = -s - 3) ], with the working approximation WP1 at yardline 75 (the
  touchback spot in their convention), which prices the ensuing kickoff
  into the kick decision.
- Missed field goal: WP(miss FG) = 1 - WP1(yardline min{80, 100 - (y + 7)}).
- Fair catch specifically: no fair-catch EP delta is computed in this
  paper or anywhere else found. The framework above prices the punt's
  outcome distribution, inside which fair catch is one outcome; a
  fair-catch EP delta remains a compute-it-ourselves item (EP difference
  method, as the wiring order already states), now with the punt-outcome
  model to hang it on.

**Measured 2025 special teams values (GSE corpus ledger row, situational
master):** 20.5% touchback rate under the dynamic kickoff (35-yard spot);
opponent average start at their own 29.8; kickoff EPA -0.257 per kick;
punt EPA -0.127 per punt; 23 FG / 9 punt / 12 XP blocks; with the ledger's
own caveat that nflverse has no per-return EPA (return EPA is
return-inclusive play EPA). These are GSE-computed season values, not book
values, and should be cited as such.

**Rugby transfer, formal EP for a kick decision.** "Kicking for Goal or
Touch? An Expected Points Framework for Penalty Decisions in Rugby Union"
(arXiv:2512.00312): EP_kick(d, theta) = P_make(d, theta) . 3 + (1 -
P_make(d, theta)) . EP_miss(d, theta), with make probability modeled on
distance d and angle theta. Same decision algebra as the NFL field-goal
case, parameterized by angle as well as distance.

**Decision-cost magnitude.** Congelio, Introduction to NFL Analytics with
R, p. 6 (read at source): conservative fourth-down decisions (kicking or
punting in go-for-it situations) cost teams a cumulative 170 percentage
points of win probability (Bushnell 2021, cited there); Pittsburgh lost
the most in 2020, Baltimore and Cleveland the least (Baldwin's nfl4th
tracking).

### Trail

Masters: equations 26 / 4 / 8 / 3; situational 81 / 19 / 67 / 18 under
terms: punt value/yards/average, kickoff, kick return, punt return, fair
catch, onside kick, field position, starting field position, drive start,
touchback, hang time, net punting. Sources opened: arXiv:2311.03490 at row
level across all 170 master rows; arXiv:2512.00312 rows; Congelio full
text; Severini full text (confirms nothing beyond section 3.5: its only
punt passage is DFS scoring prose); brief 0247 (Footballonomics,
arXiv:1601.04302) ledger rows.

---

## 9. Aging curves

Audit: 103 rows, partial. Verdict now: **FOUND** for NFL positional peak
ages (from the corpus's own research ledgers), plus portable curve
machinery; no book-stock curve table exists.

### Quantified finds

- **NFL peak ages from a natural-cubic-spline fit on NFL play-by-play
  (2013-2025 / 2016-2025): RB 24.53, WR 25.33, QB 26.67.** Preserved in the
  GSE corpus ledgers (Matt Barlow analysis, X post of Sep 20, 2026, read
  into briefs c08/reader-47 and deep/c08/laneE-features). The ledger itself
  carries the discipline: these are derivative zeros of one spline fit with
  94% pointwise intervals, and the author explicitly cautions against a
  causal interpretation ("not a total EPA difference or a causal aging
  effect," stated of the companion pressure-to-sack analysis). Cite the
  peaks with the intervals caveat, never bare.
- **Curve machinery, STAR/RACE:** "Modelling Athletic Ageing Relative to
  an Estimated Performance Envelope" (arXiv:2608.06635v2, brief 1498): a
  two-stage framework estimating a population age-conditional performance
  envelope (C95 via GAMLSS) and modeling each athlete as a geometric
  transformation of it (level alpha, timing gamma, tempo delta) inside a
  nonlinear mixed-effects hierarchy. The ledger's proposed port is NFL
  player-season efficiency by position (yards per route run for WRs,
  EPA/play for QBs), ages 21-38, with BLUP (alpha, delta) as features.
- **Within/between-season decomposition:** "Modelling between- and
  within-season trajectories in elite athletic performance data"
  (arXiv:2405.17214, brief 0567, swimming): piecewise-linear career
  trajectory between season starts plus a constrained Bernstein-polynomial
  within-season component, with shrinkage for small-season-count athletes.
  The ledger's acceptance gate doubles as a form test (family 10):
  adopt only if the within-season component cuts second-half prediction
  MSE by 5%+ against a flat season average.
- Basketball: "Aging Decline in Basketball Career Trend Prediction"
  (arXiv:2509.25858, brief 0039) clusters career trajectories by BPM via
  autoencoder plus K-means (authors concede a silhouette score of 0.16:
  weak clusters, method note only).

### Trail

Masters: equations 113 / 4 / 5 / 4; situational 38 / 6 / 18 / 5 under
terms: aging/age curve, peak age, age-related decline, decline with age,
performance at age, years of experience/service, veteran effect, career
trajectory. Sources opened: briefs 1498, 0567, 0039 ledger rows in full;
corpus-intelligence aging briefs; Fujii and MDPI volumes grepped for age
curves at full text (nothing).

---

## 10. Momentum / form

Audit: 1,490 rows, 152 quantified claimed. Verdict now: **FOUND**. The
canonical hot-hand effect sizes were in the corpus all along, inside a PDF
the taxonomy's sample inspection missed, and there is a clean quantified
form-weighting scheme in an Elo paper.

### Quantified finds

**Miller and Sanjurjo, "Surprised by the Hot Hand Fallacy? A Truth in the
Law of Small Numbers," Econometrica 2018** (PDF at
research-library/pdfs/MillerSanjurjo-2018-SurprisedByTheHotHand.pdf; 466
equations rows and 46 situational rows in the masters under its md5).
Read at source, section 3.3 and results:

- The bias in Gilovich-Vallone-Tversky's estimator is -8 percentage
  points: the +4 pp difference GVT observed is +12 pp relative to the
  correct (biased-null) benchmark.
- Bias-corrected hot-hand estimates across their specifications run from
  +3 to +13 percentage points (p < .01, S.E. = 4.7 pp). Calibration: the
  gap between the median and the best three-point shooter in the 2015-16
  NBA season was 12 pp, so the top of that range is a full
  median-to-best skill gap.
- Philadelphia 76ers game data: raw difference in proportions 10 pp
  (p = .07, S.E. = 6.9); bias-adjusted average difference **+5.4 pp**
  (p < .05, S.E. = 3), with four players individually significant (itself
  significant at p < .01 by binomial test).
- Further reanalyses in the same paper: bias-corrected average differences
  of +8 pp (p < .01) in one controlled-shooting dataset, +7 pp in GVT's
  betting data, +7 and +4 pp in two further studies, and +13.9 pp
  (p < .01, S.E. = 5.8) in one additional dataset.
- Scope honesty: these are within-game basketball shooting streaks. They
  quantify the hot hand as a phenomenon and give the engine a defensible
  prior magnitude for streak features; they are not team-level NFL form
  effects, and no team-level form effect size exists in the stock.

**Form as a weighting scheme.** "Predicting the 2026 FIFA World Cup with
Sufficient Dimension Reduction of Elo Rating Histories" (arXiv:2606.24171):
margin-scaled Elo update factor Gamma = 1 for a draw or one-goal win,
3/2 for a two-goal win, and (11 + delta_g) / 8 for delta_g >= 3. A
complete, citable recency/form weighting: results count more when they are
decisive. (This is the same margin-scaling family the FINDING-TO-MATH-MAP
already grounded for Elo; the exact constants are new.)

**Form as a testable component.** The brief 0567 ledger (family 9) frames
within-season form as a Bernstein-polynomial trajectory with a hard
acceptance gate (5% second-half MSE improvement or reject), which is the
right shape for adopting any last-N weighting in the engine: adopt the
definition only with its gate.

### Trail

Masters: equations 58 / 10 / 16 / 8; situational 45 / 3 / 11 / 1 under
terms: hot hand, winning/losing streak, streak effect, recent form, team
form, psychological momentum, last N games, confidence effect. Sources
opened: Miller and Sanjurjo 2018 at full text; arXiv:2606.24171 rows;
briefs 0567 and 1498 ledgers; all vintage football texts grepped for
streak (narrative only, e.g. NCAA 1922 guide's "winning streak" race
recaps).

---

## Scoreboard against the audit

| Family | Audit said | Deep dig verdict |
|---|---|---|
| Rest / schedule density | 25 rows, 0 equations | FOUND: +0.35 NR per rest day, -1.290 for 3-in-4, injury -15.96% per rest day (NBA); congestion decrements -5% to -19% (soccer) |
| Weather quantification | 0 quantified | PROVEN EMPTY at source level; only ball-flight and heat-protocol numbers exist |
| Altitude / surface / dome | probes zero | THIN: air-density physics quantified (Denver rho 0.91809 vs 1.0793); surface and dome PROVEN EMPTY |
| Divisional / rivalry | 11 rows, 1 equation | PROVEN EMPTY for performance effects; scheduling arithmetic only |
| Travel | 6 rows | FOUND: distance itself a proven null; 3-hours-back -1.740 NR (NBA) |
| Sleep / circadian | Hooper only | THIN: Hooper plus one timezone coefficient; no sleep effect size |
| Nutrition / recovery | 13 quantified | THIN: glycogen-water 3 g/g, diet split 60-65/15-20/15-20; masters' g/kg hits are all drug doses |
| Special teams | Severini 3.5 only | FOUND: full punt/FG/kickoff WP framework (arXiv:2311.03490) plus measured 2025 EPA values |
| Aging curves | partial | FOUND: NFL peak ages RB 24.53 / WR 25.33 / QB 26.67 (spline fit, caveated) plus STAR machinery |
| Momentum / form | 152 quant claimed, noisy | FOUND: hot hand +5.4 pp bias-adjusted (76ers), +3 to +13 pp range; Elo form weighting Gamma constants |

## What this changes for the wiring order

1. Provenance pass can now cite, with pages or sections: Stephen et al.
   2021 for rest differential and 3-in-4 (NBA, tiny R-squared disclosed);
   Lewis 2018 via Stephen et al. for the rest-injury dose response;
   arXiv:2311.03490 sections 2.3, 2.5, Appendix B for punt, drive-start,
   and kick valuation; Miller and Sanjurjo 2018 section 3.3 for streak
   magnitudes; the corpus ledger spline fit for NFL peak ages, with its
   intervals caveat attached.
2. Proven negatives are provenance too: flight distance (Stephen et al.),
   back-to-back second leg (Stephen et al.), and market-priced jetlag
   (arXiv:2412.21181v1) should be recorded so nobody re-derives a miles
   coefficient or a B2B penalty from this library later.
3. Still genuinely unsourced after two passes, and to be labeled as such
   rather than filled from this stock: any NFL weather adjustment, any
   turf/dome effect, any divisional/rivalry effect, any NFL rest
   coefficient, any sleep-duration effect, any fueling protocol effect.
   Those get fit on data or left honest-empty, per the wiring order.
