# Extraction Dossier: Machine Learning for Sports Betting - Should Model Selection Be Based on Accuracy or Calibration?

## Bibliographic identity (fingerprinted from the PDF itself)

- Title: Machine learning for sports betting: should model selection be based on accuracy or calibration?
- Authors: Conor Walsh and Alok Joshi, Department of Computer Science, University of Bath, UK.
- Version: arXiv:2303.06021v4 [cs.LG], 1 Feb 2024. Preprint submitted to Machine Learning with Applications. Builds on Walsh's MSc Data Science dissertation at Bath.
- Local files: links-2026-11-28/e3/arxiv-2303.06021v4.pdf (431,509 bytes, 17 pages); text/e3-arxiv-2303.06021v4.txt (97,284 chars). Read entire: all sections, all 6 tables, both figures described, full reference list.

## The claim

For the sports betting problem (as opposed to the sports outcome prediction problem), model selection should be based on calibration, not accuracy. A model whose predicted probabilities match true frequencies finds real value bets; a merely accurate model is systematically overconfident, and Kelly staking on overconfident probabilities destroys the bankroll. This is the single most on-doctrine paper in the E3 batch: it is the published, controlled-experiment version of GSE's Wiring Order V2 rule 3 (no calibration report, no ship).

## Design

- Data: NBA, basketball-reference.com. Initial training 2014/15 to 2015/16; validation 2016/17; extended training through 2016/17; test 2017/18; betting simulation on the single season 2018/19 against Westgate closing moneyline odds (via sportsbookreviewsonline).
- Two parallel pipelines, identical except for the selection metric. Accuracy branch maximises accuracy; calibration branch minimises classwise expected calibration error (classwise-ECE, 20 bins).
- Candidates: logistic regression, random forest, SVM, MLP. Feature selection and hyperparameter optimisation (Bayesian optimisation, BO-TPE) are both run separately per branch, under that branch's metric.
- Anti-gaming constraint on the calibration branch: if fewer than 80 percent of probability bins are non-empty, classwise-ECE is set to 1 (the maximum). This blocks the degenerate solution of predicting the base rate for every game, which is perfectly calibrated and useless. Any GSE calibration gate needs the same guard.
- Features: differences in opponent-relative box score performance (each team's average out-performance versus its opponents, season to date, differenced home minus away), plus previous season winning percentage difference. First 10 games of each team-season excluded from training instances. Covariate shift screening: two-sample Kolmogorov-Smirnov tests at the 1 percent level between initial training and validation distributions; shifted features dropped.

## Results (all numbers as printed)

- Test set classwise-ECE by model (calibration branch): SVM 3.23 percent, MLP 3.59 percent, LR 3.61 percent, RF 4.39 percent. SVM selected.
- Test set accuracy by model (accuracy branch): SVM 66.55 percent, LR 65.69 percent, MLP 65.69 percent, RF 65.34 percent. SVM selected on both branches, but with different feature subsets and hyperparameters, so the comparison is between selection regimes, not algorithms.
- Feature subsets diverged: calibration subset B = 3P, BLK, FT%, ORB, AST%, Previous Season Winning Percentage (6 features). Accuracy subset C = STL%, eFG%, DRB, AST, DRtg, ORtg, 3P, Previous Season Winning Percentage (8 features).
- Betting simulation, 2018/19, $10,000 starting bankroll, bet every value bet (model probability above implied probability):
  - Fixed $100 stakes: calibration system final bankroll $13,244.51, ROI +32.45 percent; accuracy system $10,556.29, ROI +5.56 percent.
  - Eighth-Kelly stakes: calibration system $13,692.86, ROI +36.93 percent; accuracy system $2,409.66, ROI -75.9 percent.
  - Average ROI across both rules: calibration +34.69 percent, accuracy -35.17 percent. Best case: +36.93 versus +5.56 percent.
- The two systems bet on nearly the same share of games (calibration 87.55 percent, accuracy 89.89 percent) and won at nearly the same rate (38.8 versus 38.46 percent of bets). On the simulation season the accuracy model was still slightly more accurate overall (64.62 versus 64.27 percent) and worse calibrated (classwise-ECE 5.03 versus 4.46 percent). The entire ROI gap comes from which bets and how big, not from picking more winners.
- Mechanism, shown in their Figure 5: the accuracy model's value bets cluster at the extremes of the probability range (overconfident predictions, prediction variance 0.036 versus 0.034), while the calibration model's are roughly uniform. Poorly calibrated models are overconfident exactly where they are wrong.

## Supporting results carried in the paper

- Kelly sizing background: full Kelly on an uncalibrated model leads to almost sure ruin (Hsieh and Barmish 2015); Dotan (2020) found a fifth-Kelly strategy earned over 98 percent ROI in one NBA season while full Kelly crashed to zero.
- Hubacek et al. (2019): training under a loss that penalises correlation with the bookmaker's odds produced greater profits than optimising for accuracy; a highly accurate model that coincides with the bookmaker's model is useless for betting.
- Bookmaker NBA winner accuracy benchmark: 69 plus or minus 2.5 percent (Hubacek et al. 2019).
- Levitt (2004): bookmakers profit mainly by out-forecasting the average bettor rather than by balancing the book, which is what leaves mispricings available.

## Limitations (the paper's own, plus ours)

- One betting season, one league, one bookmaker's closing moneylines. The authors state plainly that no guarantee transfers to other seasons.
- The 80 percent non-empty-bin constraint is admitted to be arbitrary and domain-chosen.
- Both branches selected the same algorithm family (SVM), so the study isolates the selection metric, feature set, and hyperparameters jointly, not the metric in pure isolation.
- Classwise-ECE on a single test season is itself a noisy statistic; GSE's gate should use it alongside Brier decomposition and PIT diagnostics, per Wiring Order V2.

## TRANSFER / IMPLEMENTATION

- IMPLEMENTATION (direct): adopt the paper's two-branch discipline as the promotion test for any GSE signal or model change. A candidate is promoted only if the calibration-selected configuration beats the accuracy-selected configuration out of sample on ROI-relevant metrics; accuracy alone never promotes.
- IMPLEMENTATION: port the anti-gaming bin-occupancy constraint (ECE set to maximum when fewer than 80 percent of bins are non-empty) into GSE's calibration gate, so a base-rate-parroting model cannot pass as calibrated.
- IMPLEMENTATION: the covariate shift screen (KS test at 1 percent between training and validation feature distributions, drop shifted features) is a cheap pre-simulation check for the weekly cycle's health and usage layers, where roster turnover is exactly a distribution shift.
- TRANSFER: the headline numbers (+34.69 average ROI calibration-selected versus -35.17 accuracy-selected; eighth-Kelly -75.9 percent on the accuracy model) are the citable external evidence for the calibration-first doctrine in any GSE methods write-up.
