# Extraction Dossier: Beating the Book - A Machine Learning Approach to Identifying an Edge in NBA Betting Markets (Dotan Thesis)

## Bibliographic identity (fingerprinted from the PDF itself)

- Title: Beating the Book: A Machine Learning Approach to Identifying an Edge in NBA Betting Markets.
- Author: Guy Dotan. Thesis for the Master of Applied Statistics, University of California, Los Angeles, 2020. Committee chair: Frederic R. Paik Schoenberg. (Repository handle qt115957mb, UC eScholarship.)
- Local files: links-2026-11-28/e3/qt115957mb.pdf (3,121,345 bytes, 90 pages); text/e3-qt115957mb.txt (149,893 chars). Read entire: abstract, gambling mathematics chapters, data aggregation design, all model chapters, fixed-bet and Kelly betting chapters, conclusion.

## Design

- NBA data 2007/08 to 2018/19 for training and testing; the untouched 2019/20 season as the live validation set (971 bettable games).
- Two feature aggregation schemes compared head to head across every model: year-to-date averages versus trailing eight-game spans, built from per-possession-scaled box score metrics (105 variables for the neural network).
- Models: logistic regression (with feature selection), XGBoost, and a single-hidden-layer neural network (caret; best configuration had only 3 hidden nodes; test accuracy 65.5 percent, kappa 31.0 percent). The interpretable logistic model was carried into the betting chapters because its accuracy was within noise of the neural network and XGBoost.

## Results (all numbers as printed)

- Aggregation finding: year-to-date features beat eight-game spans for every model, but only marginally; eight-game spans alone still produced 60 to 65 percent accuracy. The thesis flags the optimal span length as an open question (maybe 5 games suffices, maybe 10 beats year-to-date).
- Fixed-bet validation, 2019/20, $10 flat stakes, 971 games (Table 7.1):
  - Model Edge (bet whenever model probability exceeds the implied probability): 430 wins, 541 losses, 44.3 percent win rate, final bankroll +$464.17, ROI +4.8 percent.
  - Model Favorite (bet the model's predicted winner): 66.4 percent win rate, ROI -1.5 percent (final -$144.77). The sportsbook's own favorites won 67.6 percent and lost more (Odds Favorite ROI -5.3 percent, final -$509.81).
  - Model Combo (bet only when an edge exists and model probability is above 50 percent): bet only 23 percent of games (226 of 971), won 62.8 percent of them, ROI +3.1 percent (final +$69.23).
  - Odds Underdog (always bet the moneyline underdog): won only 32.4 percent yet finished +$168.79, ROI +1.8 percent, the second-best bankroll, in an upset-heavy season.
  - Random picker control: 48.8 percent wins, ROI -1.2 percent.
  - Bankroll standard deviations in the table come from 1,000 simulations using the odds-implied probability as the true probability.
- Kelly chapter (Chapter 8): full Kelly crashed the bankroll to zero; fractional Kelly was required, and the fifth-Kelly strategy produced the thesis's headline result of almost doubling the investment, a return of about 98 percent over the season (abstract and Chapter 8). This is the result Walsh and Joshi cite for the proposition that Kelly only works with fractional staking and calibrated probabilities.

## Honest scope notes

- One validation season, and it was the COVID-disrupted 2019/20 season; the underdog profitability is season-specific and the author says so implicitly by reporting the control strategies.
- Accuracy around 65 percent is at the published NBA ceiling and below the bookmaker benchmark of about 69 percent (see Walsh and Joshi dossier); the profit comes from price selection, not superior forecasting, which the Model Edge versus Model Favorite contrast demonstrates cleanly.
- No closing-line-value measurement, no line shopping across books, moneylines only, no spread modelling; the author names player-level modelling, tracking data, strength of schedule in short windows, and spread prediction as the missing pieces.
- The model never sees the betting odds as an input feature; the conclusion itself notes that a large model-versus-line disagreement most likely means the book knows something the model does not.

## TRANSFER / IMPLEMENTATION

- TRANSFER: the cleanest single-table demonstration in the batch that win rate and profit are different objects: 66.4 percent winners lost money, 44.3 percent winners made the most money. Usable verbatim in GSE methods material whenever accuracy is proposed as a headline metric.
- IMPLEMENTATION: the Model Combo rule (require both a model edge and model probability above 50 percent) is a candidate abstention rule for GSE's NBA lane: it bet 23 percent of games at a 62.8 percent win rate and stayed profitable; compare against GSE's pass discipline metrics.
- TRANSFER: the year-to-date versus eight-game-span comparison is a usable prior for GSE feature windows: short windows lose little; the marginal value of full-season aggregation is small, so recency-weighted windows should be tested at 5, 8, and 10 games before assuming longer is better.
