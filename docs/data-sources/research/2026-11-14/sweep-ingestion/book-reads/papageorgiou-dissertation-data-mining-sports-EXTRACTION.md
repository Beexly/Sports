# Extraction Dossier: Data Mining in Sports: Daily NBA Player Performance Prediction (Papageorgiou MSc Dissertation)

## Bibliographic identity

- Title: Data Mining in Sports: Daily NBA Player Performance Prediction
- Author: Georgios Papageorgiou, student ID (SID) 3308200022 as printed on the title pages
- Institution: International Hellenic University, School of Science and Technology, Thessaloniki, Greece
- Degree: Master of Science (MSc) in Data Science; the document is the MSc dissertation ("A thesis submitted for the degree of Master of Science (MSc) in Data Science")
- Date: January 2022 (title page: JANUARY 2022; acknowledgements signed 7-1-2022)
- Supervisor: Assoc. Prof. Christos Tjortjis (named on the second title page). The acknowledgements also thank PhD candidate Vangelis Sarlis for expert assistance; Sarlis is not listed as a formal supervisor.
- Source: Garrett's Google Drive upload, read from his supplied copy. Local files: links-2026-11-28/papageorgiou-dissertation-data-mining-sports.pdf (1,670,844 bytes, 82 PDF pages, printed page numbers running to p. 78 plus front matter); text/papageorgiou-dissertation-data-mining-sports.txt (3,259 lines, 178,682 characters, extracted in full and read end to end, tail verified complete through Appendix C at printed p. 78).
- One-line claim of the work: build one regression model per NBA player (203 players survive the filters) to predict that player's next game Fantasy Points (FP) from lagged box score history, then feed the predictions into a salary cap constrained Daily Fantasy lineup optimizer. Headline result: final blended model selection reaches Test MAPE 0.283 and Unseen MAPE 0.287, and the single test lineup built for 15 May 2021 scored 297.5 actual FP against cash lines of 243.5 and 294.5 in the two DraftKings tournaments held that day.

## Chapter and section map

Abstract (p. 3). Per player FP prediction models plus a lineup optimizer; two primary datasets (advanced statistics and basic statistics only); history from season 2010-11 to 2020-21, plus a last seasons variant (2018-19, 2019-20, 2020-21, extended backwards until a player reaches at least 100 games).

1. Introduction (p. 6). Scope: predict daily performance of any NBA player who has played at least ten matches in the past. Target metric is Fantasy Points, chosen over EFF, PIE, PER and Usage Rate because betting and fantasy operators rank players by it.

2. Literature Review (p. 8). 2.1 Historical background: baseball (2.1.1), football (2.1.2), basketball/NBA (2.1.3). 2.2 Related work: player performance prediction overview (2.2.2), Fantasy Points and daily fantasy lineups (2.2.3).

3. Main Research Topics (p. 18). 3.1 Data Mining (the six step DM process). 3.2 Machine Learning: supervised (3.2.1), unsupervised (3.2.2), reinforcement (3.2.3). 3.3 Sports Analytics: uses (3.3.1), basketball NBA fantasy rules and the FP formula (3.3.2).

4. Methodology (p. 25). 4.1 Process description. 4.1.1 Data Collection (nba.com scraping). 4.1.2 Pre-Processing (merging and cleaning). 4.1.3 Feature Engineering (lag functions, opponent features, anomaly detection, player filters).

5. Modeling (p. 38). 5.1 PyCaret (library, ensembling, the 14 regressors catalogued). 5.2 Data Modeling (per player split, feature selection). 5.3 Model Selection, with winner counts for Advanced Features models (5.3.1) and Basic Features models (5.3.2).

6. Results (p. 48). 6.1 Advanced Features datasets: ten seasons (6.1.1), last seasons (6.1.2). 6.2 Basic Features datasets: ten seasons (6.2.1), last seasons (6.2.2). 6.3 Optimizing Our Results and Results Optimization (cross dataset model selection). 6.4 Daily Lineup Optimizer: creation process (6.4.1), lineup results (6.4.2). 6.5 Evaluation of Results.

7. Conclusion and Future Work (p. 59). 7.1 Conclusion. 7.2 Future Work (Twitter sentiment features, association rules on lineups, betting odds features).

Bibliography (pp. 61 to 64, references [1] to [63]). Appendices (p. 65): Appendix A, Post Data Cleaning Workflow (p. 66); Appendix B, Advanced Features Dataset Glossary (pp. 67 to 75); Appendix C, Basic Features Dataset Glossary (pp. 76 to 78).

## The target: Fantasy Points and the fantasy contest rules (Ch. 3.3.2, pp. 23 to 24)

The dissertation takes the FP scoring formula from nba.com (reference [55] in its bibliography); in the extracted text the formula itself renders as an image, but its glossary is printed: Point = each point scored, REB = rebound, AST = assist, STL = steal, BLK = block, TOV = turnover. The contest structure the optimizer is built for: an eight player roster made of one each of the five positions (Point Guard, Shooting Guard, Small Forward, Power Forward, Center) plus one additional guard, one additional forward, and one utility player from any position; players must come from at least two NBA teams playing that day; a fixed fictional salary cap applies. Game types: "50-50" contests pay the top half of the field; tournaments pay roughly the top 20 percent. Ranking is by the sum of the eight selected players' actual FP. TRANSFER: GSE DFS product definition. This is a complete, operator standard statement of the product GSE's DFS lane sells: per player FP projection first, constrained roster construction second, cash line as the success threshold third. The dissertation's optimizer section (below) prices that threshold empirically for one slate.

## Literature benchmarks the dissertation itself reports (Ch. 2.2, pp. 13 to 17)

These are the prior art numbers Papageorgiou cites, and they are the comparison set any GSE NBA FP model should be measured against:

- Hamdad et al. (2018): NBA data 2005-06 to 2013-14; K-means clustering of players by historical performance, Naive Bayes classification onto those clusters, plus multiple regression versus exponential smoothing for performance prediction. Exponential smoothing performed better than the regression.
- Ahmadalinezhad and Makrehchi (2020): all NBA lineups and matchups 2007 to 2019 modeled as an edge centric multi view network (16 perspectives) with an Inverse Square Metric. Edge centric multi view method: 80 percent average accuracy; ISM alone: 68 percent; about 10 percent better than the baseline methods.
- Casals and Martinez (2013): mixed models with random effects on a dataset of 2,187 examples covering 27 NBA players in the 2007 regular season. Crucial variables for predicting points scored: the player, his position, the difference in team quality, whether he started, minutes played, and usage rate. For predicting winning score: player, age, position, team quality difference, the age by position interaction, minutes, and usage percentage. One single model for all players, not daily per player models.
- Sarlis and Tjortjis (2020): two composite formulas, the Aggregated Performance Indicator (API) for MVP and the Defensive Performance Indicator (DPI) for Defensive Player of the Year. Each season's 82 games split into four quarters of about 20 games; 20 NBA players selected per season, each with at least 30 games played and at least 15 minutes average participation. The method correctly predicted the NBA MVP for 2017-18, 2018-19 and 2019-20 and the Best Defender for the same three seasons; the dissertation notes it was the only method requiring current season data to make the MVP call.
- South, Elmore, Clarage, Sickorez and Cao (2019; cited as 2017 in the text): Bayesian random effects model for daily FP trained on 2013-14 and applied to 2015-16, plus a K nearest neighbors model over the Bayesian output to identify successful lineups. Both methods generated profit in the hypothetical 2015-16 experiment; the KNN approach generated more profit than the Bayesian model alone.
- Young, Koo and Gandhi (2020): Random Forest versus regularized gradient boosted trees (XGBoost) on NBA player and team data 2014 to 2020, over 70 engineered features, salary cap 50,000 dollars. XGBoost won and beat DraftKings' published projections by 8.58 percent.
- Hermann and Ntoso (2015): box score and team data from 2014-15 and 2015-16; linear regression for FP prediction achieved an error 7.5 percent less than DraftKings; lineup construction for an eight player, 50,000 dollar cap roster used a multinomial Naive Bayes classifier plus Beam Search.
- Earl (2019): FanDuel 50/50 contests, 2017-18 season data, R with the Caret package. Target reframed as classification: player value = predicted FP divided by adjusted FanDuel salary, high if above 0.5, low if 0.0 to 0.5. SVM was the most accurate classifier at 60 percent accuracy, but because operator salaries move with the operator's own predictions the SVM results were judged untrustworthy; linear discriminant analysis at 59 percent accuracy was preferred as the most useful.

TRANSFER: GSE NBA benchmark table. The published bar for beating the operator's own projection is single digits: XGBoost 8.58 percent better than DraftKings projections (Young et al.), linear regression error 7.5 percent below DraftKings (Hermann and Ntoso). Any GSE claim of an FP projection edge should be stated in exactly this form, percent improvement over the operator projection on the same slate, and Earl's warning is the standing caution: when the salary already encodes the operator's prediction, raw accuracy on value classification is contaminated by the operator's own model.

## Data collection: what was scraped and how much (Ch. 4.1.1, pp. 26 to 27)

Source: the official NBA website, nba.com, via Python and the Requests library, parameterized by endpoint (playergamelogs / teamgamelogs), season year, season type (RegularSeason / Playoffs) and measure type. The methodology chapter states the research focuses on seasons 2011-12 to 2020-21 (the abstract and conclusion say 2010-11 to 2020-21; see the scope note).

Player measure types scraped, with feature counts as printed: Base (68 features), Advanced (82), Misc (46), Scoring (56), Usage (56). Team measure types: Base (57), Advanced (49), Misc (31), Scoring (45), Four Factors (31), Opponent (57).

Volume: 100 player datasets (ten per type, one per season; 50 regular season and 50 playoffs) and 120 team datasets (ten per type; 60 regular season and 60 playoffs), each stored as an Excel file.

Compute environment, stated in Ch. 4.1 and repeated in Ch. 5.2: Google Colaboratory (Colab) with 51 GB RAM, Python, and for modeling a Python 3 Google Compute Engine backend with GPU.

## Pre-processing and dataset shapes (Ch. 4.1.2, pp. 28 to 30)

Pipeline: merge each measure type across seasons separately for regular season and playoffs; drop the end of season rank columns throughout (they carry no per game information); drop identifier and label columns (SEASON_YEAR, PLAYER_NAME, NICKNAME, TEAM_NAME, TEAM_ID, TEAM_ABBREVIATION, GAME_DATE, MATCHUP, WL) from all but one table per group, keeping PLAYER_ID and GAME_ID (players) or TEAM_ID and GAME_ID (teams) as merge keys. A PLAYOFFS flag column is created (0 regular season, 1 playoffs) before the regular season and playoff tables are merged. The five player tables are then merged on PLAYER_ID and GAME_ID; the six team tables on TEAM_ID and GAME_ID.

Inactive player removal: the active player list is taken from season 2020-21 and every player not on it is excluded from all history (the cleaning code is printed as Figure 3).

Shapes before feature engineering (Table 3): Player Data (145,415 rows, 106 columns); Team Data (25,148 rows, 100 columns).


## Feature engineering: the lag machinery (Ch. 4.1.3, pp. 30 to 37)

Five printed helper functions do all the temporal work (Figure 4):

- get_previous_momentums: for each column, the difference of row n minus row n minus 1 (game to game momentum).
- get_previous_day: the value of row n minus 1 (last match value), written into LAST_MATCH_ prefixed columns.
- get_previous_xdays_avg: rolling mean over the previous x days (games), shifted by one so no current game leaks in.
- get_previous_xdays_sum: rolling sum over the previous x games, shifted by one.
- rest_days: difference in GAME_DATE between consecutive rows, converted to an integer day count, with every value of 5 or more capped at 5.

Windows used: averages and sums over the last 3, 5 and 7 games in the generic lag function; for Fantasy Points specifically, averages over the last 3, 5, 7 and 10 matches (LAST_MATCHES_3_DAYS_NBA_FANTASY_PTS_AVG and the 5, 7 and 10 day equivalents, all listed in both appendix glossaries).

Opponent features: team tables are renamed so player and team columns do not collide, split into per team dictionaries keyed by TEAM_NAME, sorted by GAME_DATE, and lagged with get_previous_day to produce the opponent's last match TEAM_OFF_RATING, TEAM_DEF_RATING, TEAM_NET_RATING and TEAM_NBA_FANTASY_PTS, which are merged back as LAST_MATCH_OPP_ features. A home/away column H/A is built from MATCHUP (the appendix glossaries disagree on the coding direction; see the scope note). The NBA's own opponent box score columns (TEAM_OPP_ FGM, FGA, FG_PCT, FG3M, FG3A, FG3_PCT, FTM, FTA, FT_PCT, OREB, DREB, REB, AST, TOV, STL, BLK, BLKA, PF, PFD, PTS, plus TEAM_OPP_EFG_PCT, FTA_RATE, TOV_PCT and OREB_PCT) are explicitly dropped as incorrect for this purpose and replaced by the hand built lagged opponent ratings (Figure 5).

Anomaly handling: PyCaret anomaly detection is run on Fantasy Points per player, flagging a game as an anomaly when FP falls beyond the player's standard deviation boundary (printed as "standard deviation - 2", applied over four month windows). Two derived features result: Smoothed FP (the FP value with anomalies smoothed) and Anomaly (1 if an anomaly was detected, 0 otherwise), and both are themselves lagged and momentum differenced like every other feature.

Player and game filters applied before modeling:

- Exclude players with fewer than 100 appearances across seasons 2017-18 to 2019-20 (the dissertation's wording), players with fewer than 30 appearances in 2020-21, and players averaging under 18 minutes in 2020-21.
- Exclude players whose 2020-21 FP mean is less than half of the overall FP mean of all players.
- Drop individual game rows where the player scored FP of 10 or less, or played MIN of 12 or less (blowout, injury exit and garbage time games removed from both training and target history).
- Drop all present game columns after lagging, keeping only historical columns, to prevent data leakage. Momentum columns computed on raw current columns were themselves dropped for the same leakage reason and replaced by last match values, last 3 match sums and last match sums.

Net effect: 203 of 540 players survive into the final datasets.

Final shapes after feature engineering (Table 4): Advanced Features Dataset (79,036 rows, 269 features); Basic Features Dataset (79,036 rows, 67 features). The two datasets share identical rows; only the feature width differs. The Basic dataset contains only the basic box score statistics that construct FP itself, plus team and opponent context; the Advanced dataset adds the full Advanced, Misc, Scoring and Usage measure families. Both glossaries are printed in full as Appendices B and C: the Advanced feature set is dominated by LAST_MATCH_ versions of every player and team statistic (shooting splits, PCT_ share of team statistics while on court, pace, PIE, offensive and defensive ratings, points by source: 2PT, 3PT, fast break, free throw, off turnover, paint), a MOMENTUM twin for nearly every one of them, the four opponent rating lags, REST_DAYS, H/A, PLAYOFFS, OPPONENT, and the FP rolling averages at 3, 5, 7 and 10 games plus the smoothed FP and anomaly flags.

IMPLEMENTATION: GSE NBA feature store. This is a complete, reproducible lag specification for a per player game log model: last game value, game to game momentum, rolling sums at 3 games, rolling FP means at 3/5/7/10 games, rest days capped at 5, opponent's last game offensive/defensive/net rating and team FP, home/away, playoff flag, and an anomaly flag with a smoothed target twin. Two of its choices are directly portable discipline: (1) every feature is shifted so the current game can never enter its own prediction, with the leakage failure of the naive momentum columns found and fixed in the text; (2) low information games (12 minutes or fewer, FP of 10 or fewer) are removed rather than modeled, which is the honest treatment of injury exit and garbage time contamination in a per player target.

## Modeling setup: PyCaret, per player models, split discipline (Ch. 5, pp. 38 to 47)

Framework: PyCaret (open source AutoML library; the bibliography cites PyCaret version 1.0.0), chosen because the design needs hundreds of separately trained per player models. PyCaret supplies automated preprocessing (scaling, transformation, feature engineering, feature selection), trains the available regressors, tunes the selected ones, finalizes on train plus test, and offers Bagging, Boosting, Stacking and Blender ensembling. Analysis used PyCaret's plot_model reporting.

The 14 regressors compared for every player (Ch. 5.1 catalogue): Huber Regression, Ridge Regression, Linear Regression, Least Angle Regression, Bayesian Ridge, Orthogonal Matching Pursuit, Passive Aggressive Regressor, AdaBoost Regressor, Random Forest Regressor, Gradient Boosting Regressor, Extra Trees Regressor, Lasso Regression, Light Gradient Boosting Machine (LightGBM), Decision Tree Regressor.

Data modeling (Ch. 5.2): categorical features SEASON_YEAR and TEAM_ABBREVIATION are encoded; each dataset is split into per player datasets via dictionaries keyed by player name; one model is trained and selected per player, scored on MAPE. Split: 70 percent training, 20 percent testing, and the last 10 percent by date held out as Unseen data, the unseen predictions being the ones fed to the lineup optimizer. Sorting by date before taking the tail means the unseen set is the player's most recent games, a forward in time evaluation.

Feature selection stack applied per player before training:

- Target transform: the target NBA_FANTASY_PTS is transformed with the Yeo-Johnson method because its distribution is usually non symmetric.
- Multicollinearity removal: features inter correlated above a threshold of 0.50 are dropped when they are the one less correlated with the target.
- Feature importance selection: a mix of permutation importance approaches (Random Forest, AdaBoost, and linear correlation with the target), with the selection threshold set to 0.90, keeping features that explain at least 90 percent of the dataset's variance.
- Ignore low variance for categorical features (PLAYOFFS, OPPONENT, SEASON_YEAR, TEAM_ABBREVIATION): a categorical feature is dropped when both (unique value count / sample size) is under 10 percent and (count of most common value / count of second most common value) exceeds 20 times.

Model selection procedure (Ch. 5.3): all 14 algorithms are trained with ten fold cross validation per player and compared on MAPE; the best three are tuned; PyCaret's blender combines the top three into a Voting Regressor, which is compared against the singles; the best model on test MAPE is retrained on training plus test data (finalized) and then predicts the unseen tail. Four experiment cells result: Advanced x Ten Seasons, Advanced x Last Seasons, Basic x Ten Seasons, Basic x Last Seasons. The Last Seasons variant keeps the newest records only, reaching back three, four or five seasons (2018-19 forward, adding 2017-18, then 2016-17 if needed) until the player has at least 100 records, on the stated reasoning that a model needs at least 100 records to perform.

Which algorithm won, by cell (winner counts out of 203 players):

- Advanced Features, Ten Seasons: Random Forest Regressor best for 50 players, Bayesian Ridge for 42, Voting Regressor for 39. Linear, Extra Trees, Huber, Lasso and Least Angle each won a few.
- Advanced Features, Last Seasons: Voting Regressor 45, Bayesian Ridge 40, Random Forest 33.
- Basic Features, Ten Seasons: Voting Regressor 61, AdaBoost Regressor 43, Bayesian Ridge 32.
- Basic Features, Last Seasons: Voting Regressor 42, AdaBoost 36, Random Forest 30.

No single algorithm dominates: the winning model is player specific in every cell, and the three recurring winners are the Voting (blended top 3) Regressor, Bayesian Ridge and Random Forest, with AdaBoost joining them on the Basic feature sets. IMPLEMENTATION: GSE per player model zoo. The dissertation is an existence proof for the per entity model selection pattern at 203 entities x 14 algorithms x 4 dataset cells: model class is an empirical per player property, not a global choice, and a blended top 3 ensemble is the single most frequent winner (45, 61 and 42 player wins in three of the four cells). The GSE equivalent: never ship one global regressor for player props; run the tournament per player, keep the blender in the candidate set, and let test MAPE arbitrate.

## Results: the four cells and the optimized finals (Ch. 6.1 to 6.3, pp. 48 to 54)

All figures are averages across all 203 per player models. MAPE is the headline metric; MAE is in Fantasy Points.

Advanced Features, Ten Seasons (Table 5): Test MAE 7.503, Test MAPE 0.306; Unseen MAE 8.032, Unseen MAPE 0.307. Test and unseen MAPE are effectively equal, which the author reads as stability and no overfitting; MAE rises on unseen because target variance is larger there.

Advanced Features, Last Seasons (Table 6): Test MAE 7.977, Test MAPE 0.316; Unseen MAE 8.150, Unseen MAPE 0.311. Worse than the ten seasons variant on every number.

Basic Features, Ten Seasons (Table 7): Test MAE 7.060, Test MAPE 0.289; Unseen MAE 7.544, Unseen MAPE 0.286 (printed as 0.2866 in the text). The best single cell in the dissertation.

Basic Features, Last Seasons (Table 8): Test MAE 7.466, Test MAPE 0.297; Unseen MAE 8.017, Unseen MAPE 0.309. Again worse than its ten seasons counterpart.

Result optimization (Ch. 6.3): because the Advanced and Basic ten seasons datasets contain exactly the same records per player, a final per player model selection is run across both datasets, choosing each player's model by test performance. Final Ten Seasons (Table 10): Test MAE 6.981, Test MAPE 0.283; Unseen MAE 7.544, Unseen MAPE 0.287. Final Last Seasons (Table 12): Test MAE 7.330, Test MAPE 0.289; Unseen MAE 7.736, Unseen MAPE 0.295. The author notes the last seasons final is only 0.8 percent worse in unseen MAPE and frames the two finals as the long term model (ten seasons, for predictions over half a season and more) and the short term model (last seasons, tuned to roughly the last 10 to 15 matches, where recency captures current form). A Stephen Curry forecast plot from the last seasons dataset is shown as Figure 14. Tables 9 and 11 (top 5 most accurately predicted players on unseen data, for ten seasons and last seasons) are printed as images; their player rows do not survive text extraction and are not reproduced here (see the scope note).

Three findings carry the weight:

1. More features hurt. The 67 feature Basic dataset beat the 269 feature Advanced dataset in both time windows (ten seasons unseen MAPE 0.286 against 0.307; last seasons test MAPE 0.297 against 0.316). The FP components themselves, lagged, carry nearly all the signal; the advanced, misc, scoring and usage families added variance, not accuracy, even after multicollinearity pruning at 0.50 and 90 percent variance feature selection.
2. More history helped, against the recency intuition. Ten seasons of training data beat last seasons data in both feature sets, despite player aging and role change; the last seasons models only justify themselves as short horizon form models, and even there they lose on headline MAPE.
3. The honest accuracy level for daily per player FP is a MAPE of about 0.28 to 0.31 (MAE about 7 to 8 FP). Test and unseen scores track each other closely in every cell (largest gap: Basic Last Seasons, 0.297 test against 0.309 unseen), so these numbers are not in sample artifacts; they are what a careful lagged box score model actually delivers on the next games out.

TRANSFER: GSE NBA expectations setting. Any GSE NBA player projection quoted without an error band is dishonest by this benchmark: the demonstrated state of the practice on clean official data is roughly plus or minus 29 percent on a player's FP on a given night, MAE near 7 FP. That band is what separates a projection from a pick, and it sizes the optimizer problem correctly: at MAPE 0.29 per player, lineup edge comes from portfolio construction across eight slots and salary mispricing, not from any single projection being right. The Basic beats Advanced result is also a direct warning to GSE's wire everything instinct for this target: for FP specifically, the components of the target lagged are the model, and feature count is a cost, not a virtue. (The dissertation's own feature selection could not rescue the Advanced set, which is the stronger form of the lesson.)


## The Daily Lineup Optimizer (Ch. 6.4, pp. 54 to 57)

Formulation: a linear optimization problem solved with the PuLP library (linear programming toolkit for Python, reference [57]). Constraints as printed:

- Buy a player at most once.
- Include players from at least 2 different NBA games.
- Eight roster positions: one PG, one SG, one SF, one PF, one C, one G (PG or SG), one F (SF or PF), one Util (any position).
- Spend no more than 60,000 dollars of salary. (Note: the generic contest description in Ch. 3.3.2 and the cited prior work use a 50,000 dollar cap; the optimizer experiment itself is run at 60,000, and the built lineup spends 59,900.)

Inputs: the dissertation's own datasets contain no salary or position data, so both were pulled from DraftKings for the target game day (the DraftKings dataset is Table 13). Predictions used are the Last Seasons models, deliberately, even though their scores are lower than the ten seasons models, because the author argues the smaller date gap between train and prediction better captures a player's current form trend.

Test slate: 15 May 2021, one of the final regular season game days. 26 teams played 13 games that day. After filtering to players the pipeline had predictions for (established, likely to play, good performance history, per the filters above), the available pool was only 53 players.

Result (Table 14): the optimizer's lineup was Andre Iguodala (SF, salary 2,400), Bruce Brown (SF, 4,300), Caris LeVert (SG, 8,600), Devin Booker (SG, 8,500), James Harden (PG, 10,800), Karl-Anthony Towns (C, 10,100), LeBron James (PG, 9,600) and Thaddeus Young (PF, 5,600). Total spend 59,900 dollars. Predicted total 358.7 FP (rounded to 359 in the text); actual total 297.5 FP (the evaluation section also prints 298 and 298.5 in different places; see the scope note). Position counts in the built lineup: PG 2, SG 2, SF 2, PF 1, C 1.

Cash line context, from the two DraftKings tournaments actually held on 15 May 2021: the average cash line (the lowest score that won money) was 243.5 FP in the first tournament and 294.5 FP in the second. The built lineup's 297.5 actual FP clears both, the second by 3.0 points. The author's verdict: any lineup scoring around 300 in this kind of tournament is a good result.

The predicted to actual gap is itself a finding: the optimizer maximized predicted FP to 358.7 and realized 297.5, a shortfall of 61.2 FP (about 17 percent), exactly the optimizer's curse pattern expected when eight per player predictions each carrying MAPE near 0.29 are selected at their optimistic extreme. The dissertation does not name or adjust for this selection effect.

IMPLEMENTATION: GSE DFS optimizer. The build is the minimum viable GSE optimizer spec: PuLP linear programming, binary buy variables, position eligibility sets including the flex G, F and Util slots, a two game minimum diversity constraint, and a hard salary cap, fed by per player projections and an operator salary file joined on game day. Two upgrades are dictated by the dissertation's own numbers: (1) optimize on shrunk projections, not raw predictions, because the realized shortfall of 61.2 FP on a 358.7 prediction is the measured cost of selecting on noisy maxima; (2) report the cash line, not the raw score, as the evaluation unit, as the author does with the 243.5 and 294.5 lines. The 53 player pool is the caution: the projection pipeline's player filters, not the optimizer, decided most of the slate, so pool coverage is a first class GSE metric for any DFS release.

## Evaluation, conclusion and future work as the author states them (Ch. 6.5 to 7.2, pp. 58 to 60)

Problems the author names: choosing the amount and type of data; end of season rank attributes removed as useless; wearable device data and betting odds would likely improve the models but historical versions are not accessible online; financial data on players and teams could help; the one model per player design fails for rookies and long term injured players who lack the 100 matches needed to split train, test and unseen sets, which is why the research focuses on players with at least 100 matches and at least one period played per match.

Author's conclusion numbers: performance prediction achieved with MAPE 28.9 percent and MAE 6.98 on the test set and 7.54 on unseen data (the cross dataset optimized finals); the optimizer produced an eight player lineup scoring 298 FP on 15 May 2021, judged successful against that day's tournament cash lines.

Future work proposed by the author: (1) Twitter and social sentiment analysis per player and team as forecast features, with the caveat that it must be done precisely so it reflects future performance rather than evaluating past performance; (2) association rule mining on basketball tactics and lineups, so that knowing the starting lineup and substitutes for an upcoming match can enter the forecast as features, including performance improvement and deterioration effects depending on the starting five; (3) betting odds features: match result and team total odds, and player performance odds (points, assists, blocks, turnovers, double double, triple double probabilities), with the caveat that historical player odds are hard to find and are usually offered only for star players.

TRANSFER: GSE roadmap confirmation and one correction. The author's three future work items map onto live GSE lanes (social signal ingestion, lineup interaction effects, market as a feature), but the dissertation's own design keeps the market out of the projection model entirely, and its literature chapter shows why that discipline matters: Earl (2019) found operator salaries already encode operator predictions, so odds and salary features leak the operator's model into yours. GSE's matchup first, books last ordering is consistent with this work; odds belong in the price check and value layer, as the author's framing of odds as probability offers implies, not inside the FP projection.

## Honest scope note: what this dissertation does not contain

- One slate of optimizer evidence. The lineup optimizer is evaluated on exactly one game day (15 May 2021), one lineup, from a pool of 53 pre filtered players. There is no multi slate backtest, no entry fee or payout accounting, and no profit figure for the author's own system (the profit results in the text belong to the cited South et al. study).
- No uncertainty quantification. Predictions are point values; there are no prediction intervals, no variance or ceiling/floor estimates, and no ownership or correlation modeling for tournament play. The FP distribution work stops at the Yeo-Johnson target transform and the anomaly flag.
- No injury, availability or starting lineup inputs. Game rows with MIN of 12 or fewer and FP of 10 or fewer are deleted rather than predicted, and the model has no feature for whether a player will start, be rested, or be limited; the author names association rules on starting lineups only as future work. Minutes, the single largest driver of FP, are used only as lagged history, never projected as their own target.
- No market data anywhere in the models. No odds, no operator projections, no salary history; salary and position enter only on the single optimizer test day, from DraftKings. Salary prediction and salary movement are untouched.
- Internal inconsistencies a reader must know about. (a) Season coverage: the abstract and conclusion say data run from season 2010-11, the data collection section says the research focuses on 2011-12 to 2020-21. (b) The realized lineup score is printed as 297.5 (Table 14), 298 (Ch. 6.4.2 and Ch. 7.1) and 298.5 (Ch. 6.5). (c) The H/A coding is printed as 0 home and 1 away in Ch. 4.1.3 but as 1 home and 0 away in both appendix glossaries. (d) The evaluation section's phrase "MAE lower than 29 percent" conflates MAE with the MAPE figure. (e) Tables 9 and 11, the top 5 most predictable players on unseen data for the two finals, are images in the PDF; their rows are not present in the extracted text, so no per player best case MAPE can be quoted from this read.
- Vintage limits. Data end with the 2020-21 season; the modeling stack is PyCaret 1.0.0 era AutoML on Google Colab; no gradient boosting tuning beyond PyCaret defaults is reported, no neural sequence models are tried, and no post 2021 work (including the play in tournament era player availability patterns) is reflected. The 14 algorithm tournament is broad but shallow: tuning is limited to PyCaret's tuning of each player's top three.
- The literature and background chapters (Ch. 2.1, Ch. 3) are textbook level surveys: the baseball and football histories, the generic data mining and machine learning taxonomy, and the formula glossary carry no original results, and several citations are to tutorials and general web sources. The dissertation's evidentiary weight sits entirely in Chapters 4 to 6.
- Reproducibility is partial. Key code fragments are printed as figures (cleaning, lag functions, opponent features, season cropping, prediction table matching) and the full feature glossaries are given, but no repository, random seed, or per player model list is published; the 203 individual model choices are reported only as winner counts by algorithm.
- Population limits. Findings cover 203 established NBA rotation players with at least 100 qualifying games, after deleting their worst and shortest outings. Nothing here transfers directly to rookies, two way players, or injury return games, and the FP target is the NBA/DraftKings style scoring summarized in Ch. 3.3.2, not any other operator's variant.
