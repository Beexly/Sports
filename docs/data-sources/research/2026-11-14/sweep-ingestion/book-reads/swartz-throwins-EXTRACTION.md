# Extraction Dossier: Causal Analysis of Tactics in Soccer - The Case of Throw-ins

## Bibliographic identity

- Title: Causal Analysis of Tactics in Soccer: The Case of Throw-ins
- Authors: Nirodha Epasinghege Dona (PhD candidate) and Tim B. Swartz (Professor), Department of Statistics and Actuarial Science, Simon Fraser University, Burnaby BC, Canada
- Support: CANSSI (Canadian Statistical Sciences Institute) Collaborative Research Team in Sports Analytics; Swartz partly supported by NSERC. Data provided by Daniel Stenz, former Technical Director of Shandong Luneng Taishan FC. The manuscript thanks an editor and two anonymous reviewers, indicating journal review; the PDF supplied is the 25-page author manuscript.
- Source: PDF from Swartz's Simon Fraser University page (sfu.ca/~tswartz/papers/throwins.pdf), downloaded verbatim.
- Local files: links-2026-11-28/item03-swartz-throwins.pdf (361,031 bytes, 25 pages); text/item03-swartz-throwins.txt (1,003 lines, 55,809 characters).
- Structure: 1 Introduction; 2 Data (2.1 throw-in datasets, 2.2 data management, 2.3 exploratory analysis); 3 Propensity Scores; 4 Causal Analyses (4.1 direction, 4.2 length, 4.3 full spatial location); 5 Conclusions; 6 References.

## The question and the design

Which target location for a throw-in causes the possession to end in a shot? The treatment X is spatial: the reception location of the throw-in, expressed in polar coordinates relative to the throw-in spot, X = (r, theta), where r is throw length in metres and theta is the angle in degrees, standardized for attacking direction and side of the field (theta under 90 is forward, over 90 is backward, 90 is perpendicular to the touchline). The response Y is binary: whether the possession begun by the throw-in ends in a shot for the throw-in team. Goals were rejected as the outcome because they are too rare (under three per match on average); a shot is the proximate success event.

The analysis is causal by necessity: game situation drives both where players throw and whether the possession produces a shot, so raw comparisons confound tactic with situation. The substitute for randomization is propensity score matching on a confounder vector W built from soccer intuition, with tracking data making the key confounder (receiver openness) measurable at all.

## Data

- 237 regular season matches (three missing) from the 2019 Chinese Super League: 16 teams, balanced schedule, each pair meeting home and away.
- Tracking data from optical recognition of video: positions of every player and the ball 10 times per second, roughly 1.3 million rows per match on 7 variables. Event data (tackles, passes, throw-ins) were recorded independently by technicians viewing film; the two files were reconciled by timestamp.
- Throw-in extraction required frame-by-frame looping through the tracking data matched to events, about 15 minutes of computation for all 237 matches.
- Data cleaning: 8,467 throw-ins occurred; 8,393 were usable. Removed: 59 foul throws recorded as 0 metres; 13 impossibly long throws over 40 metres caused by an intervening event invalidating the throw; 2 throw-ins whose target receiver was not identified. Event labels precede the throw, so the reception location had to be taken from the next event, carefully skipping substitutions and cards recorded in between.
- Exploratory facts: more forward than backward throw-ins, with symmetric modes near theta = 22.5 and theta = 157.5 degrees (throws hugging the touchline); throw length is right-skewed with a mode near 10 metres and a tail approaching 40 metres; receiver openness has a median near 10 metres, and in 126 cases no opponent stood in the threat region at all.

## The confounder vector W (Section 2.1)

W = (t, d, f, o, b, r):
- t: match minute, with first-half stoppage time set to 45 and second-half stoppage time set to 90 (a mixed continuous-discrete variable).
- d(t): score differential in favour of the throw-in team.
- f(t): field location of the throw-in, standardized to (0, 100) along the pitch (50 is midfield).
- o(t): openness of the receiver, the paper's key constructed variable. Defenders behind the receiver are assumed "boxed out" and harmless; only defenders inside a wedge extending 45 degrees either side of the perpendicular from the throw line to the receiver can threaten interception. Openness is the distance from the receiver to the nearest defender inside that wedge; if the throw is intercepted, o = 0. The authors state plainly that the 45 degree angle is a bit arbitrary. Openness is a simple ancestor of pitch control (Voronoi-based field ownership).
- b: pre-match betting odds for the throw-in team from OddsPortal, converted to a vig-free team strength measure: with win, draw, loss odds bw, bd, bl, the implied win probability is p = (1/bw) / (1/bw + 1/bd + 1/bl), and b is the reciprocal of p. Stronger teams are expected to choose different throw-in tactics than weaker teams.
- r: binary manpower advantage (red cards). The three-level version (advantage, none, disadvantage) was tried; only advantage was significant, so it was reduced to binary.
Variables considered and dropped for insignificance include receiver speed (from positions two frames either side of the throw).

Worked example given in the paper: 70th minute, score 1-0, full strength, midfield throw-in for the leading team, favourites at vig-free odds b = 1.5, nearest threatening defender 8 metres away gives W = (70, 1, 50, 8.0, 1.5, 0).

For the causal analyses, W is coarsened: t split at half time; d collapsed to -2, -1, 0, 1, 2 (the plus/minus 3 cells were too sparse and insignificant); f split at 67 (final third versus the rest); o truncated at 10 metres (beyond 10 the receiver is effectively open; a 12 metre threshold was tried and changed little).

## Analysis 1: backward versus forward (Section 4.1)

Treatment: backward throw-in (90 < theta < 180); control: forward (0 < theta < 90). Counts: n1 = 3,370 backward, n0 = 5,023 forward. Propensity score P(backward | W) fit by logistic regression. Matching: each backward throw-in matched to a forward throw-in with a near-equal propensity score, nearest neighbour with replacement, randomly selected within tolerance (R package Matching, Sekhon 2011); the whole procedure repeated 1,000 times, with the average maximum propensity score gap across repetitions 0.0048. Balance checked by two-sample t-tests on W in a sample matching: p-values 0.222 (t), 0.396 (d), 0.116 (f), 0.962 (o), 0.190 (b), 0.640 (r), no significant imbalance.

Propensity model findings (Table 1): backward throws become more likely as the match progresses (time coefficient 0.108, p = 0.030); larger leads strongly predict forward throws (d = 1 coefficient -1.185, d = 2 coefficient -1.250, both p under 2e-16); attacking-third location predicts backward throws (f at or over 67 coefficient 0.706, p under 2e-16, attributed to endline constraints); openness predicts backward throws (0.026, p = 0.018); weaker teams (higher b) throw forward more (b coefficient -0.050, p = 5e-10); a manpower advantage predicts backward throws (r coefficient 0.641, p = 3e-04).

Result: ATE = 0.018, standard error 0.006, p = 0.001. Backward throw-ins produce roughly two more shots per 100 throw-ins than forward throw-ins would have in the same situations. This corroborates Stone, Smith and Barry (2021), who found the same direction in English Premier League event data without tracking data and without a causal analysis. A smoothed outcome-versus-propensity plot adds a decision-quality finding: the backward advantage grows as the propensity to throw backward grows, meaning players already tend to throw backward in the situations where backward is most beneficial.

## Analysis 2: long versus short (Section 4.2)

Treatment: long throw-in, defined jointly as r > 15 metres AND 60 < theta < 120, so that long throws run toward the middle of the pitch rather than along the touchline. Counts: n1 = 562 long, n0 = 7,831 control. Logistic propensity model on W without r (red card variable insignificant here). Same matching protocol, 1,000 repetitions, average maximum propensity gap 0.0002.

Propensity model findings (Table 2): long throws are more likely in the second half (0.355, p = 2e-04), more likely in the attacking third (f coefficient 0.212, p = 0.017), strongly more likely when the receiver is open (o coefficient 0.111, p = 2e-06), and less likely when tied or leading (d = 1 coefficient -0.602, p = 0.002); trailing by one shows the desperation pattern (positive but insignificant).

Result: ATE = 0.042, standard error 0.016, p = 0.004. Long throw-ins produce roughly four more shots per 100 throw-ins than other throw-ins in the same situations. The paper notes long throws are rare (562 of 8,393) and that the smoothed plot suggests teams could profitably increase their frequency.

## Analysis 3: the full spatial treatment (Section 4.3)

The binary splits are replaced by the whole reception map. Propensity scores P(X | W) for the two-dimensional X come from a random forest (R randomForest package), tuned by grid search for predictive accuracy: ntrees = 300, mtry = 1, nodesize = 2, evaluated by 10-fold cross-validation. Variable importance: openness highest, then field location, betting odds, and time at roughly equal importance, goal differential slightly lower, red card variable unimportant.

The reception region is truncated to 18 metres out from the touchline and 20 metres either way along it (720 square metres), divided into 4 metre by 2 metre rectangles, 90 cells. Of 7,704 throw-ins inside the region, the average cell holds about 85; cells with under 30 observations were amalgamated with neighbours (19 cells affected), leaving 71 rectangles. Matching is generalized: draw a throw-in, take its propensity score, and from each of the other 70 rectangles select the throw-in whose propensity score is closest; repeat with M = 30 anchor throw-ins per rectangle and repeat the entire procedure 100 times, averaging the shot rate per rectangle. The average maximum propensity gap across the 2,485 rectangle pairs (printed as (71 choose 2)) was 0.003, and the matching-induced standard deviation of a rectangle's shot rate, averaged over rectangles, was 0.064, small against the heat map's colour scale.

Result: the smoothed heat map (loess smoothing via interp.loess in the R package tgp) shows the highest shot rates for backward receptions that are not too long (under 5 metres out from the throw) and for a band of longish receptions roughly 10 to 17 metres out. The spatial analysis corroborates both binary analyses without imposing their cut points.

## Conclusions and the open problem (Section 5)

Backward throw-ins beat forward ones despite leaving the receiver in a less threatening position; the long throw-in's benefit is quantified for the first time here. The authors frame the paper as a template for causal assessment of tactics from tracking data, with the standing caveat that causal methods live or die on whether the important confounders have been identified, which in sport is plausible because objectives are clear, matches are short, rules are defined, and tracking data measures the situation richly.

The practical question they leave open: given a specific situation W*, which X maximizes Y? Direct comparison fails because the number of observations at any exact (W*, X) combination is 0 or 1; progress needs coarser classes of situations and tactics, or more data.

## Transfers to GSE

- IMPLEMENTATION: GSE soccer set-piece and restart evaluation. The design ports directly: define the restart decision as a spatial treatment, the ensuing possession's shot as the outcome, and match on situation before comparing tactics. The headline numbers (backward plus 2 shots per 100, long plus 4 per 100) are CSL 2019 estimates and should be treated as priors to re-estimate, not as constants.
- IMPLEMENTATION: openness as a confounder template. The boxed-out wedge construction (only defenders who can actually reach the reception point count, distance to the nearest of them, zero on interception) is the pattern for building situation variables from tracking data in any sport GSE covers: define the threat set geometrically, state the arbitrary constants (here 45 degrees, truncation at 10 metres), and test sensitivity to them.
- TRANSFER: vig-free betting odds as a team-strength confounder. The paper removes the vigorish and uses the market purely as a pre-match strength covariate inside a causal design. That is the doctrine-compliant use of market information in GSE terms: the market as one measured input to the reasoning, never as the answer.
- TRANSFER: decision-quality diagnostics. The smoothed outcome-versus-propensity curves do double duty: where the treatment benefit rises with the propensity to choose it, practitioners are already deciding well; where benefit is high but propensity is low (long throw-ins), there is unexploited edge. The same plot applied to GSE domains (fourth-down decisions, blitz rates, shot selection) separates "the tactic works" from "the tactic is underused".
- TRANSFER: matching hygiene at scale. Repeated randomized matching (1,000 repetitions) with the average maximum propensity gap reported (0.0048 and 0.0002), t-test balance checks, and a matching-variability budget for the spatial map (mean SD 0.064 against the effect scale) is the reporting standard to copy for any propensity-based GSE estimate.

## Honest scope note

Single league, single season (2019 Chinese Super League), and the authors say the inferences are specific to the CSL even though the methods travel. The outcome is a shot, not a goal or a win; the value chain from plus 2 to 4 shots per 100 throw-ins to points is not estimated. The openness wedge's 45 degree constant is admittedly arbitrary, and while the 10 versus 12 metre truncation was sensitivity-checked, the wedge angle was not. Matching discards data (the spatial analysis uses 7,704 of 8,393 throw-ins) and assumes no unmeasured confounding given W; variables like thrower identity and receiver identity are not in W, so player quality differences load onto the tactic estimates to the extent they correlate with situation. The propensity model for direction finds strong situation effects (score, field position), which is exactly why the causal step was necessary, but it also means the matched comparisons lean on a modest number of genuinely comparable situations in the tails.
