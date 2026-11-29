# Extraction Dossier: Optimizing Daily Fantasy Sports Contests Through Stochastic Integer Programming (Newell Thesis)

## Bibliographic identity (fingerprinted from the PDF itself)

- Title: Optimizing daily fantasy sports contests through stochastic integer programming.
- Author: Sarah Newell (B.S.I.E., Kansas State University, 2017). Master's thesis, Department of Industrial and Manufacturing Systems Engineering, Kansas State University, Manhattan, Kansas, 2017. Major professor: Dr. Todd Easton.
- Local files: links-2026-11-28/e3/SarahNewell2017.pdf (1,083,135 bytes, 64 pages); text/e3-SarahNewell2017.txt (118,650 chars). Read entire: abstract, all five chapters, model formulations, computational results, both skill-versus-chance studies, conclusions.

## The contribution

The first published optimisation model whose objective is the expected payout of a tiered (GPP-style) DFS contest rather than expected fantasy points. Two models:

- EFPIP: a deterministic integer program that maximises expected fantasy points (the standard approach).
- MMIP: a stochastic integer program that maximises expected payout. Each player's fantasy points are modelled as an independent normal distribution (mean and standard deviation from season data to date); the team total is therefore normal; the team's standard deviation is handled inside the linear model by a piecewise linear approximation of the variance curve (61 partitions, standard deviation 0 to 60 in steps of 1, bounding the standard deviation estimation error at 0.02); the normal tail is discretised into over 100 probability intervals, with step sizes shrinking to 0.00001 in the far tail (out to mean plus 4.26489 standard deviations, a 1-in-100,000 event), because in a 100,000-entry contest the payout differences live in the extreme tail: the expected-value difference between a 0.0001 and a 0.00005 chance at $1,000,000 is $50.

## Results (all numbers as printed)

- Run on NFL weeks 6 to 17 of the 2016 season (Python 2.7, CPLEX-class solve; over 100,000 constraints and 3,500 variables; every weekly model solved in under 30 seconds).
- MMIP optimal teams averaged mean 166.51 points with team standard deviation 33.30; EFPIP teams averaged mean 173.12 with standard deviation 27.24. The payout optimiser deliberately trades about 6.6 points of mean for about 6.1 points of standard deviation.
- Despite the lower mean, MMIP's expected tiered-contest payout was almost twice EFPIP's (thesis conclusion, Chapter 5).
- The mirror result in double-up contests (win probability at the 148-point threshold, $25 entry, $50 payout): EFPIP team N(159.54, 23.78) cashes with probability 72.95 percent, expected value $36.48; MMIP team N(150.25, 31.53) cashes with probability 56.61 percent, expected value $28.31. Contest type flips which model wins: variance is the asset in tiered contests and the liability in double-ups.
- Over the season, MMIP team standard deviations fell as data accumulated (38.28 in week 6 to the low 30s), while EFPIP means declined; the thesis reads this as the models' estimates stabilising.

## The skill-versus-chance studies (Chapter 4)

- Simulation: 1,000 randomly selected FanDuel NFL teams (100 per week for the last ten weeks of 2015) versus EFPIP optimal teams in the same weeks; optimal teams outperformed random teams with 99 percent confidence.
- Live experiment: randomly selected teams were entered into 35 consecutive DraftKings MLB double-up contests; the random teams cashed in zero of 35, against a roughly 43.5 percent cash rate for the field. The thesis computes the odds of that at most 1 in 312,681,518, and concludes DFS is predominantly skill, not chance. The experiment is small and the legal argument is advocacy, but the 0-for-35 datum is a real, costly, pre-registered-style test.

## Honest scope notes

- Player independence is assumed throughout (no correlations between teammates or opponents), which is exactly the term the Bergman expected-maximum paper shows is decisive in top-heavy contests. MMIP captures own-team variance but not covariance structure.
- Player pool in the study was every athlete who played that week, a larger pool than any real contest slate; the author notes the model restricts trivially to a real slate.
- Player means and standard deviations are raw season-to-date statistics with no opponent adjustment, no projection system, and no ownership modelling; the field's score distribution enters only through fixed payout thresholds.
- Normality of player fantasy points is assumed, not tested.

## TRANSFER / IMPLEMENTATION

- IMPLEMENTATION (direct, DFS lane): the MMIP construction is the baseline payout-structure optimiser for GSE's DFS work: discretise the team's score distribution finely in the far tail (steps down to 0.00001 probability), attach the contest's incremental payout at each threshold, and maximise expected payout rather than expected points. The thesis's central quantitative lesson, that the payout optimiser accepts a lower mean for a higher standard deviation and nearly doubles expected payout in tiered contests while losing in double-ups, should be a stated test in GSE's lineup builder: report both the max-points lineup and the max-payout lineup, per contest type.
- IMPLEMENTATION: the piecewise linear standard-deviation trick (61 partitions, error bound 0.02) is the cheap way to keep a variance-aware objective inside a MIP without quadratic terms.
- TRANSFER: pair with Bergman et al. (arXiv:2112.07002): MMIP supplies the payout-threshold machinery, Bergman supplies the covariance and expected-maximum objective MMIP lacks. Together they specify GSE's two-entry and portfolio construction better than either alone.
