# Extraction Dossier: Quantifying the Causal Effects of Conservative Fourth Down Decision Making in the National Football League (Yam and Lopez, NESSIS 2017)

## Bibliographic identity

- Title: Quantifying the causal effects of conservative fourth down decision making in the National Football League
- Authors: Derrick R. Yam (Brown University, derrick_yam@brown.edu) and Michael J. Lopez, Ph.D (Skidmore College, mlopez1@skidmore.edu)
- Venue and form: Conference poster, NESSIS 2017 (New England Symposium on Statistics in Sports). The document is a single-page poster, not a paper: one page, 3312 x 2448 pts, produced in Microsoft PowerPoint 2016. Everything below comes from the poster's text, tables, formulas, and figures; where the poster format leaves a method unspecified, that is flagged as a limit rather than filled in.
- Sport: American football (NFL)
- Source: https://www.nessis.org/nessis17/Yam_adj.pdf
- Local files: links-2026-11-28/Yam_adj.pdf (826,615 bytes, 1 page, PDF metadata Title as above, Author field "dyam@skidmore.edu", created 3 October 2017); text/Yam_adj.txt (49 lines, 5,809 characters, layout extraction cross-checked against a full-page render so figure text and small print are included).

## Question

Objective (poster banner, verbatim): "To estimate the potential number of games lost for each NFL team due to conservative fourth down behavior, while controlling for confounding variables."

The motivating tension is the Bill Cowher quote printed on the poster: a head coach who follows the percentages and fails "could cost your team a football game, and that's the thing a head coach has to live with, not the professor." The poster's research question, stated in its Treatment section: "What would outcomes look like if teams went for it when they should have?"

## Data

- Fourth down plays in the New York Times 4th down bot "go for it" range: roughly 13,000 plays. Within that range, teams actually went for it only about 35% of the time (Treatment section).
- Results window: the results figure is titled "Estimated Numbers of Wins Added from 2004 - 2016," so the play sample spans the 2004 through 2016 seasons (13 seasons).
- The treatment contrast is binary: going for it (W = 1) versus kicking (W = 0), where kicking covers both punts and field goal attempts. The poster's field chart (the NYT bot chart) partitions fourth downs into Go for it / Punt / Field goal zones by yard line and yards to go, for 4th and 1 through 4th and 10.
- The poster does not print a play-by-play source name beyond the two win probability models below, and does not state inclusion rules beyond the bot's "go for it" range. See Honest limits.

## Method

### Framing: a missing data problem (poster section "4th down outcomes are a missing data problem")

Each fourth down play i has covariates X_i, a realized treatment W_i, and two potential outcomes, Y_i(W_i = 0) and Y_i(W_i = 1), of which exactly one is observed and the other is missing (the poster's table marks the missing cells with red question marks). The counterfactual outcome of a kick, had the team gone for it, is never observed, so the effect of the decision must be estimated, not read off the data.

### The confounding problem (poster section "Before Matching")

"Teams that went for it differ inherently from those that did not." The before-matching density plot of point differential before fourth down plays shows the two groups barely overlap: teams that went for it are concentrated at negative point differentials (trailing teams gamble), while teams that did not go for it peak near a tied game. A naive comparison of outcomes would credit or blame the decision for the game state that caused it. This is the selection problem the matching step exists to remove.

### Matching (poster section "How matching works")

Teams that did not go for it are matched to teams that did, based on four matching variables:

- win probability,
- game time,
- yards to go,
- propensity score, defined on the poster as the probability of going for it.

The worked matched pair printed on the poster:

- Control play: 4th and 2 on the opposing 35 yard line, 5 minutes into the game, game tied. Play call: ATL punts. Outcome: change in win probability -2.41%.
- Matched treated play: 4th and 2 on the opposing 32 yard line, 10 minutes into the game, game tied. Play call: NE goes for it. Outcome: change in win probability +8.45%.
- The pair is summarized in potential-outcomes notation: e(x) = 54%, wp = 54%, W_1 = 0, Y_1^obs(0) = -2.4%, Y_1^mis(1) = 8.5%. The implied effect for that one kicking play is about 10.9 percentage points of win probability forgone (derived by subtraction from the printed pair, 8.5 - (-2.4); the poster does not print this difference).

The after-matching density plot shows the point differential distributions of the two groups nearly coincident, which the poster reports as "Increased similarity between teams that went for it and those that did not."

The poster does not state the matching algorithm (nearest neighbor, caliper, replacement, ratio) or a balance statistic beyond the density plots. See Honest limits.

### Outcome construction (poster section "Outcome")

- The outcome is change in win probability on the play.
- Win probability is calculated using the average of two models: Lock and Nettleton's Random Forest model, and NFLscrapR's Generalized Additive model. The outcome is therefore an ensemble (two-model average) win probability change, not either model's output alone.
- Distributions of wins added are estimated using a non-parametric bootstrap.
- Number of wins is the aggregated pairwise difference in the change in win probability between "going for it" and "kicking": each kicking play is assigned the win probability change of its matched going-for-it counterpart, the pairwise differences are summed, and the sum is expressed in wins.

### Estimand (poster section "Causal estimand of interest: wins added")

The poster prints the estimand as a formula:

ATC_f = sum over i with W_i = 0 of ( Y_f^mis(1) - Y_f^obs(0) ), for each NFL franchise f, where f = 1, 2, ..., 32.

That is an average treatment effect on the controls (the ATC), computed per franchise: for every play where a team kicked, take the difference between the missing counterfactual outcome had it gone for it and the observed outcome of kicking, and aggregate those differences, converted to wins, franchise by franchise. The estimand deliberately targets the conservative plays only. It does not ask what going for it is worth on average across all fourth downs; it asks what the kicks cost the teams that chose them.

## Results

All numbers below are printed in the poster's Summary section or its results figure ("Estimated Numbers of Wins Added from 2004 - 2016," per-team bootstrap densities with dashed median markers, x-axis 0 to about 10 wins).

- Median number of wins added: about 4.2. Read against the figure window, that is the median franchise's total estimated wins forgone to conservative fourth down decisions across the 2004-2016 span, not per season. (Dividing by the 13 seasons in the window gives roughly 0.3 wins per team per season; that division is my arithmetic on the poster's numbers, not a figure the poster prints.)
- Significant evidence that about 80% of teams would have won more games: for roughly four fifths of the 32 franchises, the bootstrap distribution of wins added supports a positive effect.
- Maximum: Kansas City, 6.4 additional wins, the most conservative-costly franchise in the window.
- Minimum: New Orleans, 1.8 additional wins, the least costly, but still positive.
- Every franchise's distribution sits above zero in the figure: the estimated cost of kicking in go-for-it situations is positive for all 32 teams, differing in size (about 1.8 to 6.4 wins over the window), not in sign.
- Input fact behind the estimand: of roughly 13,000 plays in the NYT bot's go-for-it range, teams went for it only about 35% of the time, so about 65% of the plays in the sample are kicking plays carrying a missing counterfactual.

## Transfers to GSE

- TRANSFER: GSE fourth down and in-game decision content. The estimand choice is the lesson. The decision-relevant quantity for coaching behavior is the effect on the plays where the conservative choice was actually made (the ATC over kicking plays), not a league-average effect of going for it. Any GSE fourth down analysis that averages over all fourth downs answers the wrong question; restrict to the bot-range plays where the aggressive option was live, and price only the kicks.
- TRANSFER: GSE calibration priors for coach aggressiveness. Median cost about 4.2 wins per franchise over 13 seasons (roughly 0.3 wins per season), range 1.8 (New Orleans) to 6.4 (Kansas City), positive for all 32 teams, with about 80% of teams showing significant evidence. These are usable magnitudes for how much fourth down conservatism is worth in expectation, and the team ordering (Kansas City most costly, New Orleans least) is a 2004-2016 historical fact about that window, not a claim about current coaching staffs.
- IMPLEMENTATION: GSE engine, counterfactual play evaluation. The pipeline is directly portable to nflverse play-by-play: (1) define the decision set (plays where a model recommends the aggressive option), (2) estimate a propensity score for the aggressive choice, (3) match conservative plays to aggressive plays on win probability, game time, yards to go, and the propensity score, (4) score outcomes with an ensemble win probability model, (5) aggregate pairwise differences into wins and bootstrap the distribution. The same template evaluates any binary in-game decision with a missing counterfactual, for example blitz versus no blitz or play action versus straight dropback, wherever a defensible matching set exists.
- IMPLEMENTATION: GSE win probability modeling. The outcome here is the average of two independent win probability models (a random forest and a GAM). Averaging two structurally different WP models before differencing is a variance-reduction step GSE can copy: play-level delta WP is noisy, and the wins-added aggregate inherits that noise, so the ensemble outcome plus a non-parametric bootstrap over the aggregate is the honest way to carry uncertainty from play level to season level.
- TRANSFER: GSE reasoning hygiene. The before-matching density plot is the whole causal argument in one picture: teams that went for it were trailing, teams that kicked were tied or ahead, so raw outcome comparisons confound the decision with the game state. The same selection structure sits inside most football folk statistics (fourth down conversion rates, blitz success rates, onside kick outcomes). GSE copy should never cite a raw rate for a chosen action without the matching or adjustment step.

## Honest limits

- Poster format. This is a one-page poster, not the full paper. The matching algorithm (distance metric, caliper, replacement, matching ratio), the propensity score model's specification, the exact play inclusion rules, and per-team standard errors are not printed. The method can be replicated in outline from the poster but not audited line by line.
- Ignorability is assumed, not defended on the poster. Matching adjusts for win probability, game time, yards to go, and the propensity score. Anything a coach knew that the matching variables do not capture (quarterback injury status, weather, kicker health, matchup-specific information) remains a potential unobserved confounder, and the poster reports no sensitivity analysis for it.
- The outcome is model-based. Change in win probability comes from the average of two estimated WP models, so every pairwise difference inherits both models' errors; the bootstrap quantifies sampling variation of the aggregate, not WP model misspecification.
- The estimand covers only plays inside the NYT 4th down bot's go-for-it range. It says nothing about fourth downs outside that range, and nothing about whether going for it more often would change opponent behavior or conversion rates if it became predictable (the counterfactual holds the matched plays' outcomes fixed).
- Aggregation window. Headline numbers are totals over 2004-2016. They are not per-season effects, not current-team effects, and the franchise rankings describe that window's coaching regimes, several of which no longer exist.
- The worked example is illustrative. The ATL punt (-2.41%) versus NE go-for-it (+8.45%) pair shows the mechanics on one matched pair; the 10.9 point gap for that pair is far larger than the average pairwise difference implied by the totals and should not be quoted as a typical effect.
