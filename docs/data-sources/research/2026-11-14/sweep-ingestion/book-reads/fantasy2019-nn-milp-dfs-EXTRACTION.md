# Extraction Dossier: Neural Network plus MILP for NFL Daily Fantasy Lineups (2019 preprint, fantasy2019.pdf)

## Bibliographic identity

- Title: NOT PRINTED IN THIS FILE. The PDF has no title page, no title string and no author names anywhere in its 30 pages (verified by full text search and by the PDF metadata, where Title, Author, Subject and Keywords are all empty). The document is a manuscript stamped PREPRINT on every page (the watermark letters render in the text layer as PR, EP, R, IN, T fragments). Any title or author attribution would have to come from outside this file, and this dossier asserts none.
- What the file is, from its own metadata and content: PDF created 6 June 2019 with pdfTeX-1.40.18 (TeX Live 2017), 30 pages, 539,082 bytes. All computation in Matlab R2018b. The work was funded by a Multi-Campus Research Experience for Undergraduates (named in the Acknowledgments, with the individual names redacted or blank in this copy). The authors state they had no fantasy football experience before the study.
- Source: Garrett's Google Drive upload, links-2026-11-28/fantasy2019.pdf. Text read: text/fantasy2019.txt (80,187 characters), read entire, including all five sections, the acknowledgments, 35 references and Appendix A (per week player histograms for weeks 8 to 16).
- Subject: a complete, end to end NFL daily fantasy pipeline for DraftKings GPP Classic contests (Thursday to Monday slates, $50,000 cap, 1 QB, 2 RB, 3 WR, 1 TE, 1 Flex, 1 DST), run live in the 2018 NFL regular season, weeks 6 to 16, with weeks 7 and 9 excluded from analysis because a selected player was a game time decision scratch who scored zero.

## Section map

Abstract. The headline result, stated by the authors themselves: optimised lineups beat random lineups on average but landed at about the 31st percentile (median) against real DraftKings users.
1. Introduction. DFS framed as a Stochastic Knapsack Problem; survey of prior NN sports prediction and of integer programming lineup work (Newell 2017; Easton and Newell 2019; Newell and Easton 2017; Belien et al. 2013), with the explicit critique that prior IP work assumed normal, independent player FPTS, which is false (a WR's receptions are linked to his QB's completions).
2. Methods. 2.1 data collection and aggregation; 2.2 the neural network; 2.3 MILP lineup generation; 2.4 statistical methods (the 10,000 model resampling scheme).
3. Results. 3.1 weekly generated lineups (Table 3); 3.2 comparison to 35,000 random lineups per week (Table 4); 3.3 comparison to real world contests (Table 5).
4. Discussion. Why the lineups underperformed, the week 13 decline, payout structure implications, single entry limits.
5. Conclusions and future work. Appendix A: per player FPTS prediction histograms for every generated lineup.

## Full depth extraction

### The forecasting model (Secs. 2.1 and 2.2)

Features were chosen a priori and held fixed all season: 43 inputs per player (Table 2 of the paper). Position as five binary columns (not ordinal integers, explicitly to avoid implying order); the player's FPTS in games 1 to 3 of the window; point differentials, own team offensive and defensive ranks, opponent offensive and defensive ranks for games 1 to 3; home or away, point spread, over/under, game latitude and longitude for games 1 to 4. Target: FPTS in game 4. Data sources (Table 1): DraftKings (FPTS, salary), RotoGuru (names, positions, schedules), FantasyData (Vegas lines), Google Fusion Tables (lat/long), Football Outsiders (team ranks), AusSportsBetting (points scored), Fox Sports (bye weeks).

Training uses four week moving windows, fourteen per season. A player enters a window only if he played at least four of the past six weeks and is draftable, which tolerates two missed weeks for byes or minor injuries; the authors note the trade off that larger windows shrink the usable player pool. The network is a two layer feed forward net, 43 inputs, one hidden layer of 19 sigmoid neurons, one linear output, trained in Matlab nftool with Bayesian regularization backpropagation (Levenberg-Marquardt ran faster but performed worse; 19 neurons was chosen because fewer underfit and more overfit in small scale tests). Split: 80 percent training, 20 percent validation, early stopping on validation MSE. Only 150 to 300 players exist per window, which the authors flag as a small data regime.

### The lineup optimiser (Sec. 2.3)

A textbook MILP: binary vector x over the draftable pool, maximise f transpose x (predicted FPTS) subject to salary transpose x at most $50,000 and exact position counts. The Flex is handled by running the MILP three times with (nRB, nWR, nTE) set to (2,3,2), (2,4,1) and (3,3,1) and keeping the best objective. Solved with Matlab intlinprog, AbsoluteGapTolerance 0, CutMaxIterations 25, IntegerTolerance 1e-4. One documented hole: the DraftKings rule that a lineup must span at least two teams was NOT enforced, so infeasible single team lineups were possible in principle.

### The robustness scheme (Sec. 2.4) - the most reusable idea in the paper

To guard against one lucky or unlucky train/validation split, the authors trained 10,000 networks, each on a fresh random 80/20 split, producing 10,000 FPTS predictions per player, ran the MILP on each prediction set to get 10,000 candidate lineups, and entered the MODAL lineup, the one generated most often, as a plurality vote over optimisers. Convergence testing showed the modal lineup was stable by 100 lineups. Percentile confidence intervals in the results come from a bootstrap with resample size 10,000. Group comparisons use the Kolmogorov-Smirnov normality test and heteroscedastic two sided t-tests at alpha 0.05 with Cohen's d effect sizes.

### Results against random lineups (Sec. 3.2, Table 4)

Random comparison lineups: 35,000 feasible lineups per week spending at least $45,000 (90 percent of cap, following Newell's method), built after the games from players who actually scored, so the random pool is itself flattered. Generated lineup percentile within the random distribution, by week: week 6, 62.7; week 8, 72.6; week 10, 51.4; week 11, 57.8; week 12, 73.4; week 13, 27.3; week 14, 13.6; week 15, 52.9; week 16, 19.3. Above median in six of nine weeks, badly below in weeks 13, 14 and 16.

### Results against real users (Sec. 3.3, Table 5)

Lineups were actually entered in free and $0.25 DraftKings GPP Classic contests. Percentile against real user fields (field sizes 2,300 to 37,300): week 6, 32.2; week 8, 31.6; week 10, 34.2; week 11, 33.1; week 12, 50.5; week 13, 9.34; week 14, 6.10; week 15, 25.2; week 16, 4.52. Median about the 31st percentile, as the abstract concedes. Every week the real user mean FPTS exceeded the random lineup mean with p much less than 0.001 and effect sizes d from 0.49 to 1.08, medium to large: human fields are far stronger than random, and this pipeline beat only about a third of them.

### The calibration failure (Sec. 3.1, Table 3, and Discussion)

Predicted versus actual lineup totals: week 6, 165.6 predicted (95 percent CI 145.8 to 185.5) against 129.52 actual; week 12, 185.7 against 136.96; week 13, 187.0 against 95.88; week 15, 193.8 against 100.12; week 16, 135.7 against 94.54. The authors state plainly that in EVERY week the actual total fell below the 2.5th percentile of the model's own predictive interval, and individual player actuals usually fell far outside their 95 percent intervals. Their diagnosis is the optimiser's curse in plain language: the MILP is incentivised to select exactly the players the NN overpredicted, so lineup level error compounds player level error rather than averaging out. The late season decline from week 13 is attributed to cumulative injuries, playoff clinching and tanking incentives, none of which are features, and the three week lookback cannot adapt to abrupt regime changes; the authors float restricting entries to mid season weeks as a remedy.

### Payout structure discussion (Sec. 4)

The paper carries the Newell and Easton result that contest type changes the optimal lineup shape: in tiered GPP structures a lower mean, higher variance lineup has the higher expected payout, while a higher mean, lower variance lineup wins double ups. It also notes the high stakes finding that nearly all participants entering fewer than 100 lineups in a big DraftKings contest lost money, and that this method produces only one lineup. The authors' own caveat on external validity: validation used free and $0.25 contests, and user calibre in higher fee contests may differ.

TRANSFER: GSE lineup solving. The modal lineup over resampled projection models is a cheap, implementable variance reduction layer on top of any projection plus optimiser stack: retrain or resample the projection model many times, solve each time, and take the plurality lineup instead of trusting one solve of one projection set. It directly attacks single split luck.
TRANSFER: GSE calibration doctrine. This paper is a clean published demonstration that point projection intervals do not survive optimisation: an optimiser selects on the error, so projected lineup totals are biased high by construction (here, actuals below the 2.5th percentile in nine of nine weeks). Any GSE projection fed to a solver needs a selection bias correction or an honest post solve discount, and projected totals should never be published as expectations.
IMPLEMENTATION: GSE contest selection. The week 13 onward collapse, with named mechanisms (injury accumulation, clinched playoff rest, tanking), is a concrete late season regime warning for NFL DFS entries, and the paper's suggested countermeasure is slate selection, not model tuning.
IMPLEMENTATION: GSE optimiser completeness. The unenforced at least two teams rule is a reminder to audit every platform constraint in the solver, not just cap and positions; the three run Flex enumeration is a simple correct pattern for flex handling.

## Honest scope note

A baseline study by its own description, by authors new to fantasy football, on one season of NFL data, validated in free and quarter dollar contests only. The neural network's player level predictions were poor and its intervals badly miscalibrated; the paper's value is the complete pipeline, the resample and vote robustness scheme, the honest percentile accounting against both random and real fields, and the quantified demonstration that beating random lineups (which sit near the bottom of real fields) is a far weaker claim than beating users.
