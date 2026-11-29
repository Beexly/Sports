# Extraction Dossier: Beal, Norman and Ramchurn, Optimising Daily Fantasy Sports Teams with Artificial Intelligence (IJCSS 2020)

## Bibliographic identity

- Title: Optimising Daily Fantasy Sports Teams with Artificial Intelligence.
- Authors: Ryan Beal, Timothy J. Norman and Sarvapali D. Ramchurn, University of Southampton, UK.
- Venue: International Journal of Computer Science in Sport, Volume 19, Issue 2, 2020 (journal homepage iacss.org). The PDF in hand is the author manuscript prepared from a Word file (metadata: Microsoft Word, Beal_IJCSS.docx, created 8 December 2020); the DOI field in the manuscript header is a placeholder (DOI: xxx), so no DOI is asserted from this file. 15 pages, 425,763 bytes.
- Source: Garrett's Google Drive upload, links-2026-11-28/DFS_IJCSS.pdf. Text read: text/DFS_IJCSS.txt (46,287 characters), read entire.
- Funding stated: AXA Research Fund and EPSRC NPIF doctoral training grant EP/S515590/1.
- Setting: FanDuel NFL format, 9 players (1 QB, 2 RB, 3 WR, 1 TE, 1 K, 1 DEF), $60,000 budget, data scraped from RotoGuru for four seasons, 2014 to 2017. Note the format includes a kicker, which DraftKings Classic does not.

## Section map

Introduction and contributions. Background and related work (Matthews, Ramchurn and Chalkiadakis 2012 on Fantasy Premier League; Sugar and Swenson 2015; Landers and Duperrouzel 2018; the DFS skill versus gambling legal literature). Points Prediction: features, problem definition, and four time series methods (linear regression, radial basis functions, LSTM recurrent networks, random forest). Team Formation Optimisation: the MIP formulation. Experiments 1 to 5. Discussion, Conclusion, References.

## Full depth extraction

### Prediction: pure time series, per position model selection (Experiment 1)

The feature set is deliberately minimal: only the player's own fantasy points from the previous n weeks, nothing else (no opponent, no Vegas, no usage). The paper searches n from 2 to 6 weeks per position (1 week is too little signal; beyond 6 weeks results dropped off significantly, attributed to form and playing time changes) and four algorithms per position, scored by RMSE with 70/30 train/test and 10 fold cross validation, then assembles the final model from the best algorithm per position. RMSE by position (paper Table 1):

- QB: linear regression 6.89, LSTM 7.62, RBF 7.82, random forest 6.91.
- WR: LR 4.39, LSTM 7.45, RBF 7.38, RF 4.51.
- RB: LR 7.09, LSTM 6.58, RBF 7.34, RF 6.07.
- TE: LR 4.10, LSTM 4.51, RBF 6.49, RF 4.12.
- DEF: LR 3.85, LSTM 3.91, RBF 5.43, RF 4.00.
- K: LR 3.50, LSTM 4.04, RBF 3.62, RF 3.28.

Final model (paper Table 2): QB linear regression on 4 games; WR linear regression on 3; RB random forest on 5; TE linear regression on 5; DEF linear regression on 3; K random forest on 4. Ridge and Lasso were tested and did no better than OLS. The deep learning entry, the LSTM, won at NO position, and the authors' explanation for the position ordering is opportunity variance: kickers are capped by their offence's chances, while QB and RB scores swing hardest. Context the paper gives for scale: the highest single gameweek scores in the data were QB 37.8, WR 30.4, RB 32.1, TE 17, K 17, DEF 21, against RMSEs of roughly 3.3 to 7.1, so week to week player prediction error is large relative to typical scores at the volume positions.

### Benchmark against prior prediction work (Experiment 2)

On Sugar and Swenson's own 2015 test setup, this model beats both Sugar and Swenson's regressions and Yahoo's published projections at every position except running back (0.5 percent behind Sugar and Swenson, 5 percent behind Yahoo there). Average RMSE is 15.9 percent lower than Sugar and Swenson and 16.9 percent lower than Yahoo. The conclusion restates the prediction gain as 15.9 percent on average.

### Optimisation: MIP versus filtered brute force (Experiment 3)

The formation problem is a 0-1 knapsack MIP (maximise summed predicted points subject to budget, exactly 9 players, exact position counts, and a check that the lineup spans more than one NFL team), solved with IBM ILOG CPLEX 12.3, over a weekly pool of 400 to 450 players (an estimated 3.5 x 10^17 possible lineups). Against the filtered brute force approach of Landers and Duperrouzel, run on actual points and salaries for 100 teams per week across four seasons: mean runtime 18.5 ms for MIP against 396.0 ms for brute force (the conclusion quantifies the saving as 377.5 ms; a t-test on runtimes is reported as significant). Points were equal in most weeks, but MIP scored more whenever the filtered pool excluded the true optimum, because MIP considers all players rather than a pre-filtered subset.

### End to end profit test (Experiment 4)

Predictions from the final model (trained on 2015 data) fed to the MIP for the 2016 FanDuel season. The cash line is 111.21 points, taken from Landers and Duperrouzel (the authors are explicit that exact FanDuel league data was unavailable, so this is an average threshold, not observed contest cut lines). The model's lineups averaged 124.94 points per week across weeks 1 to 16 and finished above the cash line in 81.3 percent of gameweeks. On the weeks 3 to 9 window used by the earlier papers, it was above the line 100 percent of weeks, against 82.0 percent for Landers and Duperrouzel and 71.4 percent for Sugar and Swenson.

### The ablation that is the paper's real finding (Experiment 5)

Four combinations are run over all four seasons (2014 to 2017), where the human prediction proxy is FanDuel's own Fantasy Points per Game average and the human optimisation proxy is random selection from the top 10 predicted players per position, repeated 1,000 times per week:

- All AI (ML predictions plus MIP): profit in 81.3 percent of weeks on the 2016 cash line.
- AI optimisation only (human FPPG predictions plus MIP): 47.1 percent.
- AI predictions only (ML predictions plus human style selection): 23.5 percent.
- No AI (human predictions plus human selection): 11.8 percent.

Restated in the conclusion as average score improvements: adding ML predictions alone improves on the human baseline by 2.8 percent; adding MIP optimisation alone improves it by 7.5 percent; both together improve it by 19.7 percent. The paper's stated conclusion, in its own words, is that the ability to model uncertainty and predict outcomes has less impact on cash wins than the quality of the optimisation model, and that optimisation is the main skill in DFS team selection. Its forward look names the open problem GSE also faces: multi entry portfolio optimisation across risk levels once per lineup uncertainty is modelled.

TRANSFER: GSE resource allocation. This is the strongest published evidence in tonight's DFS haul for where the edge sits: solver quality over projection quality. A 7.5 percent gain from optimisation alone against 2.8 percent from predictions alone, and a profit rate that more than doubles when the solver is added to weak predictions (11.8 to 47.1 percent) but less than doubles when predictions are added to weak selection (11.8 to 23.5 percent), argues for spending engineering effort on exact, constraint complete solving before marginal projection gains.
IMPLEMENTATION: GSE solver standard. Exact MIP over the full player pool, never a filtered subset: the brute force comparison shows filtering both slows nothing down usefully (18.5 ms versus 396.0 ms) and silently drops optimal lineups in some weeks. Any GSE pre-filter (top N per position) inherits that defect.
TRANSFER: GSE projection design. Per position algorithm and lookback selection, with simple models winning: linear regression took four of six positions and the LSTM none, on nothing but the player's own recent points. Complexity is not the bottleneck in weekly NFL player projection; position specific form windows (3 to 5 games) are the published optimum range in this data.
IMPLEMENTATION: GSE evaluation honesty. The 81.3 percent profit figure rests on a borrowed average cash line (111.21), not on entered contests or observed cut lines, and the human baseline is a simulation of human behaviour, not human data (the authors flag both). Treat the ablation ratios as the durable result and the absolute profit rate as an upper bound style estimate.

## Honest scope note

Peer reviewed and carefully ablated, but backtested only: no lineups were entered in real contests, the cash line is an imported average, the human opponent is modelled rather than measured, and the prediction features are a single player's own scoring history with no opponent, game script or injury information. The format is FanDuel with a kicker slot. Within those bounds, the optimisation over prediction result is the best supported claim in the DFS literature collected tonight.
