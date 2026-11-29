# Extraction Dossier: Models in the War Room - Translating Random Forest Predictions into Player Comps (Millington and Powers, Journal of Sports Analytics, 2026)

## Bibliographic identity

- Title: Models in the War Room: Translating random forest predictions into player comps
- Authors: Elisabeth Millington (Department of Kinesiology, Rice University) and Scott Powers (Department of Sport Management, Rice University; corresponding author, scott.powers@rice.edu)
- Venue: Journal of Sports Analytics, Vol. 12(0), pp. 1-12, 2026. Publisher SAGE. DOI 10.1177/22150218261472166. Received 31 July 2025; accepted 2 July 2026. Published under Creative Commons CC BY-NC 4.0 (non-commercial reuse license on the article text; the method is a published mathematical decomposition and the software is open source).
- Sport and level: American football; NFL Draft prospects, specifically collegiate quarterbacks projecting to professional careers.
- Software released with the paper: R package treecomp, https://github.com/elisabethmill/treecomp - extracts similarity scores from fitted random forests (ranger and randomForest objects); the paper's data and full reproduction script ship inside the package.
- Source: Garrett's upload (ResearchGate full text of the journal article).
- Local files: links-2026-11-28/models-in-the-war-room.pdf (1,936,512 bytes, 12 pages); text/models-in-the-war-room.txt (626 lines, 64,845 characters, full text layer read entire).

## What the paper does, in one paragraph

A random forest prediction is, by construction, a weighted average of the realized outcomes of historical training players, where each historical player's weight is the frequency with which he lands in the same leaf nodes as the prospect being predicted (Lin and Jeon, 2006). Millington and Powers name those weights similarity scores and read them as scouting comps: the prospect's prediction is literally the similarity-weighted average of his comps' actual career outcomes. This converts a black-box forest prediction into the vernacular of a draft room - named historical players, weights, and their realized outcomes - as an alternative to feature-based explanations such as SHAP values, which say how features contributed but not how historical player outcomes contributed. The machinery is illustrated on a two-stage random forest that predicts NFL career QBR for college quarterback prospects.

## The method, precisely

### The decomposition (Methods, pp. 2-3)

For training observations x_i with outcomes y_i, a forest of B bootstrap trees gives, for a new feature vector x_0, the tree-b prediction as a weighted sum of training outcomes, with weights w_{b,0,i} = I{T_{b,0} = T_{b,i}} . n_{b,i} / |T_{b,0}|, where T_{b,i} is the terminal node of observation i in tree b, |T_{b,0}| is the number of training observations (with repetition) in the query point's leaf, and n_{b,i} is the number of times observation i appears in bootstrap sample b. Averaging over trees gives the similarity score (their equation 2, p. 3):

w-hat_{0,i} = (1/B) . sum over b of [ n_{b,i} / |T_{b,0}| . I{T_{b,0} = T_{b,i}} ]

The similarity score ranges from zero to one and sums to one across all training observations, and the forest prediction is recovered exactly as y-hat(x_0) = sum_i w-hat_{0,i} . y_i (their equation 1, p. 3). "Player comps" mechanically means: rank the historical players by w-hat_{0,i}; the top of that list is the comp set, and the prediction is the weighted average of the comps' realized outcomes, with the weights printed next to each name. The nearness is adaptive: splits concentrate on high-signal features and interactions, so the forest's comps are similar in the way that matters for the outcome, unlike Euclidean k-NN comps, which weight all features equally (p. 2).

Properties stated in the paper (p. 3):

- Similarity is NOT symmetric: w-hat_{0,i} need not equal w-hat_{i,0}, and the authors argue the asymmetry is desirable (an outlier prospect still has weights summing to one over the reference set, while no reference player need resemble him).
- The reference set need not be the training set: similarity can be computed against a different dataset than the forest was trained on, and still reads as the forest's learned adaptive nearness.
- Dispersion is quantified by the effective sample size, ESS = (sum_i w-hat_{0,i})^2 / sum_i w-hat_{0,i}^2 (McCaffrey et al., 2004), interpreted loosely as the number of comps needed to explain the prediction. ESS is at most n (all weights equal) and falls as weight concentrates.

### Hyperparameters steer the comps (p. 3 and Sensitivity analysis, pp. 6-8)

Increasing maximum tree depth concentrates weight in fewer comps (ESS falls, the k-NN analogue of shrinking k). Increasing minimum node size raises ESS. Increasing mtry lowers ESS, subtly. So the comp list is not a fixed property of the data; it is a property of the fitted forest, and the paper reports ESS alongside predictions so a reader can see how concentrated each prediction's support is.

## The application: predicting NFL careers of college quarterbacks

### Data (pp. 4-5)

- All data public, from Sports Reference. NCAA FBS seasons 1997-2024 for college statistics; NFL seasons 2006-2024 for professional outcomes (QBR exists only from 2006).
- Sample: quarterbacks whose final FBS season fell in 2001-2022 and who attempted more than 500 college passes: 825 quarterbacks. The authors removed 22 who attempted more than zero but fewer than 10 NFL passes per season (QBR carries no signal there), leaving 803 quarterbacks, of whom 184 (23%) appeared in the NFL (p. 4).
- Features: 17 collegiate statistics (Table 1, p. 4) - career per-season games, pass attempts, completions, pass yards, yards per attempt, pass touchdowns, interceptions, rush attempts, rush yards, rush touchdowns; final-season strength of schedule, games, yards per attempt, passer rating; All-America seasons; Heisman won (0/1); final Heisman voting rank (11 codes "not in the top 10").

### The outcome: regressed QBR (p. 4-5)

The outcome is QBRreg. Quarterbacks who never played in the NFL are assigned QBRreg = 0, the floor. For those who played, average QBR is shrunk toward zero by playing time:

QBRreg = [ (Attempts/Season) . (Average QBR) + c . 0 ] / [ (Attempts/Season) + c ]

The shrinkage constant c-hat = 20.7 was estimated by minimizing squared error in predicting next-season QBR from current-season mean-regressed QBR (their equation 3, p. 4-5). Worked example as printed (p. 5): a quarterback averaging 64.7 QBR over 26 attempts per season is regressed to QBRreg = (26 . 64.7)/(26 + 20.7) = 36.0.

Censoring audit (p. 5): because NFL data start in 2006 and end in 2024, careers are left- and right-censored. From the distributions of first and last NFL starts for the 2005-2018 college classes, the authors estimate left-censoring hides the NFL careers of 31.2% of the class of 2001, 23.9% of 2002, 12.8% of 2003, and 3.7% of 2004; right-censoring hides 21.1% of the class of 2022, 11.9% of 2021, 5.5% of 2020, and 2.8% of 2019. In total they estimate censoring hides 4.8% of NFL careers for players finishing college in 2001-2022, biasing the probability of nonzero QBRreg downward.

### The two-stage model (pp. 5-6)

Because QBRreg is zero-inflated (77% of the sample never recorded NFL QBR), the model is a two-stage hurdle random forest fitted in ranger with B = 1,000 trees:

- Stage 1 (classification forest): P(QBRreg > 0 | x).
- Stage 2 (regression forest): E[QBRreg | QBRreg > 0, x].
- Combined: E[QBRreg | x_0] = P(QBR > 0 | x_0) . E[QBRreg | QBR > 0, x_0].

Split by final college year: the test set is the classes of 2004, 2008, 2012, 2016, and 2020; all other years train. Hyperparameters were tuned by 17-fold cross-validation with folds defined by year (leave-one-year-out), run separately for each stage, over 125 combinations (5 x 5 x 5) of mtry, min.node.size, and max.depth, choosing minimum residual deviance (Table 2, p. 6). Optima: classification forest mtry 4, min.node.size 5, max.depth 8; regression forest mtry 1, min.node.size 25, max.depth 16.

### Validation benchmarks (p. 5)

The two-stage forest is benchmarked out-of-sample against a two-stage GLM (logistic then linear) and a two-stage k-NN (k = 47 in stage 1, k = 39 in stage 2), both using the same 17 features and tuned by the same 17-fold procedure, all evaluated on the same held-out classes.

## Results, with page cites

### Predictive accuracy (p. 5)

- Two-stage random forest: explained 30.2% of the variance of QBRreg in the held-out test set.
- Two-stage GLM: 28.3% of test variance.
- Two-stage k-NN: 25.1% of test variance.

The forest wins, but by 1.9 points of R-squared over a plain GLM - the paper's contribution is the interpretability layer, not an accuracy breakthrough, and the authors say so in substance (Discussion, pp. 8-10: "The random forest prediction may not be better than the scouts' predictions, and this is precisely why interpretability is so important").

### What the forest learned, feature side (SHAP, pp. 5-6, Figure 1)

TreeSHAP values (via the treeshap and shapviz R packages) rank, for stage 1: final-season strength of schedule, career passing yards per season, final-season passer rating. For stage 2: career games per season, career rushing touchdowns per season, final-season passer rating. Most relationships are monotone in the expected direction; final-season passer rating is the exception, with mid-distribution values contributing positively or negatively depending on interactions.

### The 2025 draft class (Table 3, p. 7)

Predicted QBRreg for the top of the 2025 class, as printed (stage-1 probability, conditional expectation, product):

- Cameron Ward: P = 88%, E[QBR | >0] = 39.5, predicted QBRreg 34.9
- Dillon Gabriel: 87%, 40.0, 34.9
- Shedeur Sanders: 82%, 36.0, 29.7
- Jaxson Dart: 64%, 37.6, 24.0
- Quinn Ewers: 63%, 33.8, 21.3
- Kurtis Rourke: 69%, 29.1, 20.1
- Will Howard: 57%, 33.9, 19.3
- Max Brosmer: 48%, 33.6, 16.0
- Ollie Gordon: 41%, 38.6, 15.8
- Davis Sherwood: 44%, 33.2, 14.6
- Tyler Shough (included for comparison, not top ten): 12%, 25.1, 3.1

Draft reality for contrast (pp. 6-8): Ward went first overall and Dart in the first round (model ranks 1 and 4). Shough was the third quarterback drafted (40th overall, second round, New Orleans Saints) despite the model's 12% play-probability. Gabriel, the model's co-top prediction, went in the third round.

### The comps themselves (Table 4, p. 8; Figures 2 and 5)

The Shough-Gabriel contrast is the paper's showcase. Top stage-2 (regression) comps as printed:

- Shough: Nathan Peterman 4.6%, Mike Kafka 4.2%, Greg McElroy 3.6%, Jim Sorgi 3.4%, Skylar Thompson 3.2%, Malik Willis 2.8%, Dennis Dixon 2.7%, Brooks Bollinger 2.6%, Josh Allen 2.2%, Brock Berlin 2.1%.
- Gabriel: Kenny Pickett 2.3%, Andrew Luck 2.2%, Trevor Lawrence 2.1%, Dwayne Haskins 2.1%, Case Keenum 2.1%, Justin Herbert 2.0%, Mason Rudolph 2.0%, Desmond Ridder 1.8%, Aaron Rodgers 1.6%, Philip Rivers 1.6%.

Stage-1 comps tell the same story: among Shough's top ten stage-1 comps, only Jim Sorgi ever played in the NFL (156 career pass attempts, zero starts), while all ten of Gabriel's top stage-1 comps (Rudolph, Haskins, Luck, Lawrence, Keenum, Bryce Young, Pickett, Mayfield, Grier, Zach Wilson) played and started NFL games (p. 6). Six of Gabriel's top ten stage-2 comps were career Pro Bowlers; none of Shough's were (p. 6). Media comps for Shough were Jared Goff and Nick Foles (p. 8); the model's comps, Peterman and Kafka, combined for 176 career NFL passing attempts (p. 10).

How diffuse the support is (pp. 6-8): no single comp carries more than 5% of the weight in either player's prediction; the top ten comps together account for at most 32% of the prediction weight; 22-37 comps are required to explain 50% of the weight. Effective sample sizes from the stage-2 forest (Figure 5 caption, p. 10): Ward 67.4, Dart 101.1, Shough 60.7, Gabriel 94.3. The paper's own warning (pp. 8-10): relying on a single player comp is unwise if the goal is prediction accuracy; the comp is a weighted portfolio, not a name.

Feature-side case explanations, for contrast (p. 6, Figure 3): Shough's largest negative contributor in both stages was averaging fewer than 100 pass completions per season, with low career attempts (158 per season) and yards (1,303 per season) also negative, partly offset by final-season strength of schedule (4.36) and career yards per attempt (8.22). Gabriel's positives: third place in final-season Heisman voting, final-season passer rating 165, career passing yards per season 3,120, career rushing touchdowns per season 5.5, 14 final-season games.

## Strongest findings, tagged

### 1. Every forest prediction ships with its own audit trail of named historical players and weights - IMPLEMENTATION

The similarity extraction is exact, not an approximation: the weighted average of comp outcomes with the printed weights reproduces the prediction to the digit (equations 1-2, pp. 2-3), and the open-source treecomp package computes it from any ranger or randomForest fit. GSE target: any tree-ensemble player model GSE runs (player prop projections, prospect and draft models, DFS projection forests) can publish, alongside each number, the top comps with weights and their realized outcomes. That is the reasoning trail in its most concrete form: not "the model likes this player" but "this projection is 4.6% Nathan Peterman's career, 4.2% Mike Kafka's career, ..." with the realized outcomes attached. It also gives a disagreement protocol: when a human read conflicts with the model, the two sides compare comp lists rather than arguing about a scalar.

### 2. The weighted comp histogram is a full outcome distribution, not a point estimate - IMPLEMENTATION

Figure 2 (p. 8) plots each prospect's prediction as a histogram of historical outcomes weighted by similarity; the prediction is the mean of that weighted distribution. GSE target: DFS projection and prop work. A similarity-weighted outcome distribution gives ranges, ceilings, and floors from realized historical outcomes of comparable players, in place of a point projection plus an assumed error band. For GPP lineup construction, the shape of that distribution (mass at zero, right tail) is exactly the input portfolio construction needs, and it comes free from the same extraction.

### 3. ESS as a standing fragility diagnostic on every player prediction - IMPLEMENTATION

ESS converts the weight distribution into one number: how many comps the prediction effectively rests on (pp. 3, 6-8). In the paper's application the four showcased prospects sit at ESS 60.7-101.1 out of 184 NFL-appearing training quarterbacks; the metric moves predictably with depth, node size, and mtry, so it can be reported and compared across model versions. GSE target: attach ESS to player-model outputs as a concentration flag. A projection with low ESS is a bet on a handful of historical analogues and should be sized, priced, and messaged differently from one with broad support; a prediction whose ESS collapses after a hyperparameter change has silently become a different, more fragile claim.

### 4. The hurdle structure for zero-inflated player outcomes - TRANSFER

With 77% of the sample at exactly zero, a single regression forest would average the mass at zero into every prediction; the two-stage form (probability of any NFL outcome, times expectation given one) separates the two questions and tunes each stage independently (pp. 5-6). GSE target: any player outcome with a point mass at zero - anytime touchdown, first NFL start, games played, counting stats gated by playing time. The stage-wise tuning protocol (separate leave-one-year-out CV per stage, 125-combination grid, minimum deviance) is a template, and the benchmark discipline matters too: the hurdle forest beat the hurdle GLM by only 1.9 R-squared points, which is the honest size of the ensemble premium in this problem class.

### 5. Estimate the shrinkage constant by next-period prediction, not by convention - TRANSFER

The QBR shrinkage constant c-hat = 20.7 was chosen to minimize squared error predicting next-season QBR (equation 3, pp. 4-5), turning "regress small samples toward zero" from a rule of thumb into an estimated quantity with a worked example (64.7 QBR on 26 attempts per season becomes 36.0). GSE target: small-sample player rate stats everywhere in the pipeline (per-game EPA, QBR, target share on limited snaps). The recipe ports directly: pick the shrinkage target (zero, league mean), estimate the constant on next-period outcomes, print it.

### 6. Censoring audit by edge-class accounting - TRANSFER

The paper quantifies how much of its outcome data its observation window hides, class by class, from first- and last-start distributions: 31.2% of the 2001 class's careers hidden on the left edge falling to 3.7% by 2004, 21.1% of the 2022 class hidden on the right edge, 4.8% overall (p. 5). GSE target: any career-outcome or multi-season dataset in the engine. Before trusting outcome labels near a data window's edges, run this audit; the downward bias it creates lands directly in the stage-1 probability.

## Honest scope note

- Peer-reviewed journal article (Journal of Sports Analytics, 2026), but the application is deliberately narrow: one position (quarterback), one transition (college to NFL), 803 prospects, public college statistics only. The authors are explicit that the paper's contribution is the translation machinery, not quarterback forecasting power.
- The accuracy ceiling is low and the paper does not hide it: 30.2% of test variance explained, with a GLM at 28.3%. Public college stats carry weak signal about NFL careers; the authors note the prediction may not beat scouts, and that this is the argument for interpretability rather than against the model.
- The outcome, QBR, is an ESPN proprietary metric, zero-inflated by construction here (non-players coded 0) and censored at both window edges; the authors themselves name nflWAR or Approximate Value as preferable outcomes they could not obtain for a sufficient sample. Any GSE adoption should treat QBRreg as the paper's placeholder, not as a recommended target variable.
- Comps are diffuse by construction in this fit: top comp at most 4.6%, top ten at most 32% of weight, 22-37 comps to reach half the weight. Anyone presenting "the model's comp for X is Y" as a single name is misreporting this method; the honest unit is the weighted list plus its ESS.
- Two small internal inconsistencies in the published text, flagged for the record: the prose on p. 6 says Shough "was predicted by the model for only 2.6 QBRreg," while Table 3 (p. 7) prints 3.1 (12% x 25.1); and the Figure 1 caption (p. 7) labels the panels "first-stage regression" and "second-stage classification," the reverse of the model definition on pp. 5-6 (stage 1 classification, stage 2 regression). Neither affects the method or the headline numbers.
- Similarity is asymmetric and forest-dependent: change the hyperparameters and the comp list changes (Figure 4). Comps extracted from one model version are not comparable to comps from another without re-extraction.
- No market, draft-position, or betting content anywhere in the paper; draft slot is used only as narrative contrast. The license on the article text is CC BY-NC (non-commercial); the decomposition itself is a published identity from Lin and Jeon (2006) and the treecomp software is openly released, but GSE should not reproduce the article's text or figures commercially.
