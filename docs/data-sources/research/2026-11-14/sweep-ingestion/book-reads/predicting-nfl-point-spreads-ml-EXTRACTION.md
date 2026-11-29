# Extraction Dossier: Predicting NFL Point Spreads via Machine Learning (Brandon, International Journal of Data Analytics, 2024)

## Bibliographic identity

- Title: Predicting NFL Point Spreads via Machine Learning
- Author: Daniel Brandon, Christian Brothers University, USA (sole author; ORCID 0000-0002-7502-7975 printed on the title page, p. 1)
- Venue: International Journal of Data Analytics, Volume 5, Issue 1, pp. 1-18. DOI: 10.4018/IJDA.342851 (p. 1). Published open access under Creative Commons Attribution (CC BY 4.0), stated on p. 1. The PDF creation stamp is 1 May 2024, matching the 2024 publication.
- Form: a single-author journal case study built around one season of data, plus a literature survey. The underlying data gathering and numerical work were done in 2018 and 2019 on the 2017 NFL season; the author states COVID delayed completion and writeup (p. 7).
- Sport and target: NFL game margin (actual point spread), framed throughout as a betting problem.
- Source: Garrett's upload, the ResearchGate full text of publication 380303073, identical in content to the publisher's open access article.
- Local files: links-2026-11-28/predicting-nfl-point-spreads-ml.pdf (1,246,045 bytes, 18 pages); text/predicting-nfl-point-spreads-ml.txt (772 lines, 49,250 characters, full text layer read entire).

## The research questions (p. 2)

The paper poses four, and its conclusion answers all four (p. 15):

1. Do traditional tools such as multiple regression provide the accuracy needed to beat the official NFL odds?
2. Are some modern machine learning methods better than others for point spread prediction?
3. Can modern machine learning methods beat the official odds with the standard 10 percent vigorish included?
4. Can the best modern methods produce competitive results with the vigorish included when the early line is used?

## What the paper does

### Data (Case Study, p. 7)

- One season only: the 2017 NFL regular season, chosen as a typical pre-COVID season. Team statistics downloaded from NFL.com into Microsoft Excel. NFL.com offered 19 offensive and 17 defensive team variables that year; 12 were used.
- No Vegas line is used as a predictor, neither opening nor closing. No player statistics, no power ratings, no coaching or stadium variables. The design premise is that only team statistics available early in the week (Tuesday, before injury news and consensus betting move the line) go in (p. 7).
- Market context for that season, as printed (p. 7, citing Sports Odds History 2018): in 2017 the favorite won the game 179 times against 74 losses, and the favorite covered the spread 132 times (53.9 percent) with 113 spread losses and 8 ties.

### Target definition (p. 7)

- Dependent variable: the actual game point spread, defined as home team points scored minus visiting team points scored. This is a margin regression, not a cover classification. The models predict a number; no bet is ever constructed from a prediction anywhere in the paper.

### Features: the 12 independent variables (p. 7)

- Offensive (8): points per game, yards per game, third down conversion percentage, yards penalized, fumbles, fumbles lost, net turnovers, time of possession.
- Defensive (4): points allowed per game, yards allowed per game, third downs allowed percentage, fumbles caused.
- Every feature is a team season aggregate of the box-score family. There are no opponent adjustments, no per-play efficiency measures, no situational splits, and no player-level inputs.

### Evaluation protocol (pp. 12-14)

- A single random split per method: training data was 80 percent of the total dataset, test data the remaining 20 percent, one run (stated p. 13 for the forests and regression, repeated p. 14 for all methods: "For all the learning methods used herein, the training data was 80 percent of the total dataset and a single run was used").
- Metric: RMSE of predicted margin against actual margin. No cross validation was used for the headline results; the author notes k-fold cross validation "may have also improved comparison" (p. 14).
- One season of 256 regular season games means the test set behind every headline RMSE is roughly 51 games. No confidence intervals are reported for any result.

## Exploratory analysis (pp. 7-11)

- Pearson correlations (pp. 7-8): the strongest correlations with the actual spread were points per game, points allowed per game, yards per game, and net turnovers. Strong inter-feature correlations also printed (yards per game with points per game; fumbles with fumbles lost).
- KNN on two features (points scored, points allowed), classifying win or loss (p. 10): correct 69 percent of the time, 14 of 22 losses and 22 of 30 wins correct. Adding more features made it less accurate. SVM on the same win/loss setup also scored 69 percent (p. 10). These are small-sample exploratory numbers on a 52-game classification set, not the paper's predictive results.
- Hierarchical clustering on six team stats produced a dendrogram whose top clusters roughly recover the 2017 playoff field (pp. 10-11). Descriptive only; no accuracy is claimed.

## Predictive results, exactly as printed

### Multiple linear regression (p. 12)

- Full model, all 12 predictors, R lm function: adjusted r-squared 0.2963; RMSE 17.09. Most significant predictors by p-value: points scored per game and points allowed per game.
- Stepwise regression (stepAIC): the best AIC model uses just two variables, points per game and points allowed per game (p. 12).

### Boosted forests versus regression (Table 3, p. 13)

- AdaBoost (R gbm): RMSE 13.39
- Gradient Boosting (R XGBoost): RMSE 13.29
- MLR (R lm): RMSE 17.09

### Neural networks (pp. 13-14)

- Setup: R neuralnet, 12 input nodes, one output node, logistic activation, normalized inputs.
- Simple model, one hidden layer with one node: training SSE 2.37, test correlation 0.5678, RMSE 97.89 (p. 13). The RMSE is catastrophically worse than every other method, an artifact of the tiny dataset and the package's scaling behavior, reported by the author without correction.
- Four hidden nodes: training SSE improves to 1.467 but test correlation falls to 0.272 (p. 13). More capacity, worse generalization: textbook overfitting, and the author says so (p. 14).
- Stability check the author did run: 10 runs of the four-node ANN with a different 80 percent training set each time gave RMSE from 96.71 to 156.59, mean 127.14 (p. 14). No equivalent rerun variance is reported for the forest or regression models.

### Summary table (Table 4, p. 16)

- Neural Network (R neuralnet): RMSE 97.89
- Random Forests (R XGBoost): RMSE 13.29
- MLR (R lm): RMSE 17.09

### The paper's four answers (p. 15)

1. Traditional multiple regression does not provide the accuracy needed, "being about 4 points weaker" (the 17.09 versus roughly 13 gap).
2. Some modern methods are better than others, "notably random forests."
3. Even modern methods cannot beat the official odds when the 10 percent vigorish is applied and the closing odds are used.
4. The best modern methods "can produce competitive results" with the vigorish included if the early line is used. The supporting sentence (p. 15): the random forest's accuracy "using only team statistics available at the start of each week is comparable to the closing Vegas line historical accuracy of about 13 to 14 points, so betting opportunities are available against the early-week lines."

## The market yardsticks the paper itself assembles

- Break-even against the spread at the standard vig: 52.381 percent of bets (p. 3).
- Closing line margin error: RotoDoc (2016), seasons 2005 to 2015, closing spread versus actual spread close to normal, median difference near zero, standard deviation 13.7 points (p. 6). NFL Pickles (2007), 1992 to 2006: closing spread accuracy (standard deviation) ranging 12.284 to 14.412, mean ranging -1.29 to +1.96 (p. 6).
- Winner accuracy, Greer (2021), 2007 to 2020 (p. 6): closing spreads picked the correct winner 65.9 percent of the time, opening spreads 63.5 percent. Most line movement happens late in the week.
- Home field advantage trend (p. 6): about 3 points in the 1960s, about 2.5 in the 1980s, about 2 in recent seasons. The average actual season point spread (margin) has stayed between 10 and 12 for 50 years.
- Prior-work numbers worth keeping, all as cited by Brandon: Beal et al. (2020), 1,280 games over five seasons, 42 team-stat variables, winner prediction: naive Bayes 67.53 percent, AdaBoost 66.35 percent, with the Vegas closing line at 65.8 percent for the same period (pp. 4-5, Table 2 p. 5). Bosch (2018), 2009 to 2016: LSTM 63.1 percent winner accuracy, logistic regression 63.33 percent, SVM 63.25 percent, random forests 62.26 percent (p. 4). Gimpel (2018), training 1992 to 1999: SVM 52.04 percent against the spread in 2000, logistic regression 56.97 percent in 2001 (p. 5). Wadsworth (2016): AdaBoosted forests beat Vegas lines for spread bets 55 to 60 percent of the time (p. 5, Fig. 2). Warner (2010): Gaussian process model, 50.90 percent against the spread, below the 52.4 percent breakeven, closing with the quoted verdict that "the Vegas line-makers are very good at what they do" (p. 5). Lineups.com's tracked 2017 models won 52 percent of point spread bets (p. 5). Anyama and Igiri (2015) claimed 90.32 percent winner accuracy on 31 games of the 2003 season using the Vegas spread as an input (p. 4), a number the dossier records only as an example of a small-sample claim that should never be repeated as evidence.

## Honesty limits of the evaluation

These are the limits a reader must hold against every number above:

1. The paper never bets. No against-the-spread accuracy, no win rate, no ROI, and no bankroll result is computed for any of its own models. The headline claim about the early line is an inference from RMSE parity with the closing line's historical error (13.29 versus about 13 to 14), not a measured betting result. Margin RMSE and cover rate are different objects: a model can match the market's RMSE and still lose at any rate depending on where its errors fall relative to the number.
2. Neither line is ever scored against. The models are not evaluated against the opening line or the closing line game by game. The early-line conclusion (answer 4, p. 15) therefore rests on the early line being softer than the closing line, which the paper supports only with the winner-accuracy gap from Greer (63.5 versus 65.9 percent, p. 6), not with its own bets.
3. Sample: one season, 256 games, a single 80/20 split, so roughly 51 test games behind each RMSE, one run per method, no cross validation, no intervals. The forest-versus-regression gap (13.29 versus 17.09) is large enough to be believable in direction; nothing finer than that ordering can be supported.
4. Feature timing is asserted, not documented. The paper says the statistics are those available at the start of each week (pp. 7, 15), but it never states whether each game's features are season-to-date snapshots as of that week or full-season aggregates. If full-season aggregates were used for in-season games, the evaluation leaks future information and every RMSE is optimistic. The writeup does not give enough detail to rule this out.
5. Transaction costs enter only as the generic 10 percent vigorish in the research questions. No reduced-juice or full-juice variation, no line shopping across books, no taxes (mentioned as a real-world factor on p. 4, absent from results), and no staking model.
6. The ANN result (RMSE 97.89) is a broken-pipeline number, not evidence about neural networks on this problem class; the author reports it as-is and attributes the failure to overfitting and data scale (p. 14), which is only part of the story given the magnitude.

## Strongest findings, tagged

1. IMPLEMENTATION, evaluation harness: the closing line's margin error is a stable, citable yardstick: standard deviation about 13.7 points over 2005 to 2015 (RotoDoc via p. 6), 12.3 to 14.4 across 1992 to 2006 (NFL Pickles via p. 6). Any GSE margin model should be reported against this band, and any claimed edge must be stated in cover rate or CLV, never in RMSE parity. This paper is the standing example of why: it reaches RMSE parity and still cannot claim a single won bet.
2. IMPLEMENTATION, model selection on small tabular data: on one season of team aggregates, gradient boosting (13.29) and AdaBoost (13.39) beat multiple regression (17.09) by about 4 RMSE points, and a stepwise search collapses the 12-variable model to two variables (points per game, points allowed per game, p. 12) with the regression's adjusted r-squared at only 0.2963. Supports the engine's prior that simple scoring-rate differentials carry most of the signal in box-score aggregates, and that boosting is the right default learner at this data scale.
3. TRANSFER, market efficiency evidence: the paper's own answer set (p. 15) concedes the closing line cannot be beaten by team-stat models with the vig applied, and the literature it assembles agrees in direction (Warner 50.90 percent ATS, p. 5; Lineups.com 52 percent in the same 2017 season, p. 5; Spinosa's aggregate efficiency finding for 1992 to 2012 closing lines, p. 6). Consistent with GSE doctrine: the market is a strong prior and a price check, not a soft target.
4. TRANSFER, opening versus closing gap: Greer's numbers as cited (p. 6), closing 65.9 percent winner accuracy versus opening 63.5 percent over 2007 to 2020, with most movement late in the week, quantify how much information the week adds. For GSE this is a timing fact about price quality, usable in the price-check step, not a reason to bet openers blindly.
5. IMPLEMENTATION, protocol hygiene by negative example: single split, single run, no cross validation, undocumented feature snapshot timing (pp. 13-14 and the gap noted above). The evaluation harness should treat each as a named failure mode with a check: multiple seeds or folds, documented as-of timestamps on every feature, and rerun variance reported for every model class, the way the author himself did only for the ANN (RMSE range 96.71 to 156.59 across 10 runs, p. 14).

## Honest scope note, against GSE doctrine

This paper is market-facing to its core: the spread is both its target and its definition of success, and its research questions ask whether a model can beat the book's number. GSE doctrine runs the other way: matchup first, built from usage, health, matchup, situation, venue and weather layers, with books consulted last as a price check only. Read in that frame:

- What conflicts: the goal itself. Training a model to reproduce or out-guess the market number makes the market the teacher. GSE does not adopt the paper's objective, its early-line betting conclusion, or its framing of the closing line as the opponent. Its answer 4 (bet the early line because your RMSE matches the closer's error) is exactly the inference doctrine forbids: no cover rate, no CLV, no bets.
- What transfers as method: the yardsticks and the failure modes. The 13 to 14 point closing-line error band, the two-variable stepwise collapse, the boosting-over-regression ordering at small n, the opening-closing information gap, and the protocol defects are all usable inside GSE's own evaluation harness and price-check step, where the market is one small input weighed last.
- What is dated: the feature set is pure box-score aggregates with no play-by-play efficiency, no opponent adjustment, no injuries, no pace or situational splits, on a single 2017 season, fit in R with per-method scripts and hand-set hyperparameters. The engine already operates far past this paper's data layer. Its literature survey (pp. 4-5) is a fair map of the pre-2020 winner-prediction literature and is the part of the paper with the longest shelf life.
- What the paper never attempts: probabilities. There is no win probability, no calibration, no distribution over margins, so nothing here speaks to the engine's probability layer at all.

Net: a useful, honest-in-its-limitations survey and a clean small case study whose betting conclusion outruns its evidence. GSE takes the yardsticks and the protocol lessons; the market-first objective stays on the page.
