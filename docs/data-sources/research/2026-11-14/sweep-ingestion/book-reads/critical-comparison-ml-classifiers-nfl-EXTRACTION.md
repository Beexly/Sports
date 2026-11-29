# Extraction Dossier: A Critical Comparison of Machine Learning Classifiers to Predict Match Outcomes in the NFL (Beal, Norman and Ramchurn, IJCSS, 2020)

## Bibliographic identity

- Title: A Critical Comparison of Machine Learning Classifiers to Predict Match Outcomes in the NFL
- Authors: Ryan Beal, Timothy J. Norman and Sarvapali D. Ramchurn, University of Southampton (title page, p. 36)
- Venue: International Journal of Computer Science in Sport, Volume 19, Issue 2, 2020, pp. 36-50. DOI: 10.2478/ijcss-2020-0009 (p. 36). Peer-reviewed journal article, 15 pages.
- Funding and support: AXA Research Fund and EPSRC NPIF doctoral training grant EP/S515590/1 (Acknowledgements, p. 49).
- Sport and target: NFL game winner, binary classification (home win versus away win; ties excluded by design).
- Source: Garrett's upload, the ResearchGate full text of publication 348650836, identical in content to the publisher's article (PDF metadata title is the DOI stem 10.2478ijcss-2020-0009).
- Local files: links-2026-11-28/critical-comparison-ml-classifiers-nfl.pdf (569,132 bytes, 15 pages, A4); text/critical-comparison-ml-classifiers-nfl.txt (742 lines, 46,102 characters, full text layer read entire).
- Cross-reference inside tonight's corpus: Brandon's point-spreads paper (2024, dossiered the same night) cites this paper as prior work and repeats its headline numbers (naive Bayes 67.53 percent, AdaBoost 66.35 percent, Vegas closing line 65.8 percent) at face value. This dossier is the check on those numbers at the source.

## What the paper does

The stated aim (Abstract, p. 36; Introduction, p. 37) is a controlled bake-off: nine supervised classifiers, one shared feature set, one dataset, ranked on match outcome accuracy, then compared year by year and against published work and the bookmakers. The three claimed contributions (p. 37): a mathematical definition of the NFL outcome prediction problem, the nine-way classifier comparison, and a new accuracy baseline of 67.53 percent.

### Problem definition (Section 3, pp. 39-40)

- The outcome is defined through scoreline probabilities: p(outcome) is the sum of p(H = i, A = j) over all scorelines with H > A (home win) or H < A (away win) (Eq. 1, p. 40). In practice the classifiers never model scorelines; they learn a direct map y = I(X) from feature set X to class y in {homewin, awaywin} (p. 40).
- Ties are excluded: "since 2012 there have been just 8 ties" (p. 40, with footnote), so the problem is forced binary. Playoff games are not discussed separately; the 1,280 game count is exactly 5 x 256 regular season games, so the sample is regular season only, though the paper never says so explicitly.

### Data (Sections 4 and 6, pp. 40-41 and 44)

- NFL seasons 2015-2019 (the Experiment 1 text on p. 44 says "between 2015-2020"; the abstract, introduction and Experiment 2 all say 2015-2019, and 1,280 games only fits 2015-2019). All data collected from pro-football-reference.com; models run in scikit-learn (p. 44).
- Sample: 1,280 games, 5 seasons (Abstract, p. 36).

### Features (Section 4, pp. 40-41)

- 21 base statistics per team, listed on pp. 40-41: points scored, yards gained, offensive plays, possession lost (fumbles plus turnovers), passing completions, passing yards, passing touchdowns, rushing completions (as printed; presumably attempts), rushing yards, rushing touchdowns, expected points scored, points conceded, yards conceded, defensive plays, possession gained, passing yards conceded, passing touchdowns conceded, rushing yards conceded, rushing touchdowns conceded, expected defensive points, extra points made.
- Each base statistic enters twice: a recent window (current season average up to that game) and a historic window (average across the most recent completed season), giving 42 features per team. One further feature, a home advantage coefficient computed by the Clarke and Norman (1995) method, brings the full feature vector X to 85 features (p. 41).
- All features are cumulative season aggregates of the box-score and expected-points family. No play-by-play, no player-level data, no injuries, no weather, no opponent adjustment beyond what the raw aggregates carry, and no market data. The authors chose the set because the stats "allow us to evaluate the team's offensive and defensive abilities for rushing and passing both in the short and long term" and are freely obtainable (Discussion, p. 49).
- No feature importance or feature selection results are reported anywhere in the paper. Feature selection (Pearson's correlation, ANOVA) is named only as further work (p. 49).

### The nine classifiers (Section 5, pp. 41-44)

Each is presented with its governing equation: SVM with RBF kernel (Eq. 2; other kernels were tested and RBF was best, footnote p. 42), k-nearest neighbours with Euclidean distance (Eq. 3), Gaussian process (Eq. 4), decision tree with Gini index (Eq. 5), random forest (Eq. 6), AdaBoost (Eq. 7), naive Bayes (Eq. 8), quadratic discriminant analysis (Eqs. 9-10), and a feed-forward neural network trained by backpropagation (Eq. 11). Hyperparameters (footnote 8, p. 45), tuned by GridSearch: KNN 3 neighbours; decision tree max depth 5; random forest max depth 5 with 10 trees; neural network a multilayer perceptron with relu activation and, as printed, "100 layers" (almost certainly 100 hidden units in the original sklearn setting, but the paper prints layers).

### Evaluation protocol, stated exactly (Experiment 1, pp. 44-45)

- "For each of the methods that we test, we randomly divide the historic dataset using a train-test split of 70% to 30% with a cross-validation approach for 10 folds." (p. 45)
- This is a RANDOM split over the pooled five seasons. It is not walk-forward, not leave-one-season-out, and not chronological in any form. Experiment 2 (p. 47) re-runs the top three methods season by season, but the text does not state that those runs are trained only on prior seasons; the per-season results appear only in Figure 3, with no numbers printed in the text.
- The per-game features are season-to-date averages "up to that game" (p. 40), so each game's own feature row is built from games before it. Whether "up to that game" includes the game itself is never disambiguated; read literally as inclusive, a game's own box score would enter its own features, which would be direct leakage. The charitable reading (averages through the previous game) is standard practice but is an assumption the reader must supply.

## Full results

### Experiment 1: pooled accuracy, Table 1 (p. 45)

Accuracy, precision, recall and F1 with standard deviations across the 10 folds, exactly as printed:

| Method | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Naive Bayes | 0.6753 (±0.05) | 0.6731 (±0.06) | 0.6732 (±0.06) | 0.6706 (±0.06) |
| AdaBoost | 0.6635 (±0.05) | 0.6588 (±0.04) | 0.6567 (±0.04) | 0.6559 (±0.04) |
| Random Forest | 0.6431 (±0.09) | 0.6439 (±0.09) | 0.6243 (±0.09) | 0.6154 (±0.10) |
| Decision Tree | 0.6352 (±0.07) | 0.6332 (±0.08) | 0.6251 (±0.07) | 0.6223 (±0.07) |
| Neural Network | 0.6071 (±0.06) | 0.6351 (±0.11) | 0.5942 (±0.10) | 0.5529 (±0.16) |
| Nearest Neighbours | 0.5748 (±0.07) | 0.5683 (±0.08) | 0.5677 (±0.08) | 0.5668 (±0.08) |
| SVM (RBF) | 0.5537 (±0.11) | 0.2769 (±0.06) | 0.5 (±0) | 0.3556 (±0.05) |
| QDA | 0.5451 (±0.05) | 0.5582 (±0.07) | 0.5540 (±0.06) | 0.5364 (±0.05) |
| Gaussian Process | 0.4464 (±0.09) | 0.2232 (±0.04) | 0.5 (±0) | 0.3080 (±0.04) |

- Ranking: naive Bayes best (67.53 percent, F1 0.6706), AdaBoost second (66.35), random forest third (64.31), then decision tree (63.52), neural network (60.71), kNN (57.48), SVM RBF (55.37), QDA (54.51), Gaussian process last at 44.64 percent, below coin-flip on a binary problem (Abstract, p. 36; Table 1, p. 45; Discussion, pp. 48-49; Conclusion, p. 49).
- ROC curves (Figure 2, p. 46): nine AUC values are printed in the figure panels: 0.671, 0.651, 0.500, 0.756, 0.593, 0.688, 0.539, 0.684, 0.500. The text asserts "again Naive Bayes is the best performing method" on ROC (p. 45), but the panel-to-method mapping is figure-only and the largest printed AUC (0.756) cannot be attributed to naive Bayes from the text; two panels sit at exactly 0.500, consistent with the collapsed SVM and Gaussian process.
- An internal inconsistency: the Experiment 1 narrative (p. 44) states "the decision tree method performs best with a test accuracy of 65.76%", a number that appears nowhere in Table 1 (decision tree 0.6352 there) and never reappears. The 65.76 percent presumably comes from a single 70/30 split run and the table from the 10-fold cross-validation, but the paper never says this. Two protocols, two different winners, no reconciliation.
- Overfitting admissions: SVM and Gaussian process "show to be fitted perfectly for the training data" with much lower test results; the Discussion (p. 49) states the SVM "saw 100% accuracy for the training set" and attributes the Gaussian process failure to overfitting. The neural network underperformance is attributed to the small dataset (p. 44).

### Experiment 2: year by year, 2015-2019 (p. 47)

- Only the top three (naive Bayes, AdaBoost, random forest) are run per season; results are in Figure 3 only, no per-season accuracies printed in the text.
- As stated in text: naive Bayes is the best method in 60 percent of the years; AdaBoost is best in 2016 and joint best in 2018 with random forest (p. 47; repeated in the Discussion, p. 48). The authors propose an ensemble of the three as the consistency fix.

### Experiment 3: published work and bookmakers (pp. 47-48)

- Bookmaker benchmark: favourites taken as the bookmakers' prediction, collected from oddschecker.com over the same five seasons (p. 47, footnote 9 noting odds mix statistical models and market demand).
- As printed (p. 48): "the Naive Bayes outperforms Landers & Duperrouzel (2018) by 9.5%, Boulier & Stekler (2003) by 6.5% and the bookmakers by 1.7%." Against the baselines given in the Background (p. 39: Landers and Duperrouzel decision tree 58 percent average, Boulier and Stekler 61 percent, bookmakers 65.8 percent), these margins are internally consistent: 67.53 is 9.5 over 58, 6.5 over 61 (approximately), and 1.7 over 65.8.
- The authors' own caveat, verbatim in substance (p. 48): naive Bayes "would not be consistently above the bookmaker's accuracy so may not turn a profit against them." No against-the-spread accuracy, no prices, no ROI and no bankroll result are computed anywhere in the paper.
- Background baselines also worth keeping (p. 39): Glickman and Stern (1998) state-space model, 58.2 percent winner accuracy on the 1993 season against a Las Vegas line accuracy of 63 percent at the time.

### Why the winners win, per the authors (Discussion, pp. 48-49)

- Naive Bayes: strong "when features are independent, and also when dependencies of features from each other are similar between features" (p. 48). At n = 1,280 with 85 highly correlated cumulative-average features, the simple generative model is the most regularised thing on the table, which is the standard small-sample explanation and the paper gestures at it without naming it.
- AdaBoost: adjusts for non-linear relationships. Random forest: robust to outliers. Gaussian process and SVM: overfitting (100 percent training accuracy for the SVM).

## The evaluation's honesty limits

1. Random cross-validation on pooled seasons is the paper's central methodological weakness, and it is the protocol behind every headline number. Random folds place games from later in a season in the training set while earlier games from the same season sit in the test set. Because team strength is persistent and the features are cumulative season aggregates, the training and test information sets overlap heavily. The 67.53 percent headline is therefore not an estimate of forward prediction accuracy in the sense GSE's harness requires; it is an in-sample-flavoured interpolation score. Experiment 2's per-season runs might have repaired this, but their training protocol is unstated and their numbers are figure-only.
2. The feature timing phrase "current season average up to that game" (p. 40) is never pinned down. If the average includes the game being predicted, every result in the paper is leakage. The paper does not say, and a reader cannot verify from the text.
3. Two of the nine classifiers are degenerate and the paper does not notice. SVM and Gaussian process report recall of exactly 0.5 (±0) with precision at roughly half their accuracy (0.2769 and 0.2232), the signature of a classifier collapsed onto one class under macro averaging. The authors read these rows as "overfitting" and move on. A collapsed classifier is a different and more basic failure than overfitting, and the F1 scores (0.3556, 0.3080) were the tell.
4. The trivial baseline is never computed. Home teams win roughly 57 percent of NFL games; a constant home-win classifier would beat four of the nine methods in Table 1 (kNN 57.48 is a near tie, SVM 55.37, QDA 54.51, Gaussian process 44.64 all at or below it). No majority-class or home-win baseline appears anywhere.
5. Accuracy is the only decision-relevant metric. Despite defining the problem in scoreline probabilities (Eq. 1, p. 40), the paper reports no predicted probabilities, no calibration, no Brier score and no log loss. Nothing in the results can distinguish a model that knows something from a model that is right for the wrong confidence reasons.
6. The bookmaker comparison mixes protocols: a pooled random-CV accuracy for naive Bayes against a per-season favourite win rate for the bookmakers, compared as if like for like. The authors concede the profit point themselves (p. 48), but the "outperforms the bookmakers by 1.7%" sentence is the one that gets quoted, including by Brandon (2024) in tonight's corpus.
7. Minor internal inconsistencies: seasons printed as 2015-2020 in Experiment 1 (p. 44) against 2015-2019 everywhere else; the orphaned 65.76 percent decision tree figure (p. 44); the neural network's "100 layers" (footnote 8, p. 45). Copyediting is loose throughout (the abstract alone prints "Guassian" and "algoriothms"; the keyword list prints "FOOTBAL"). None of these change the results; together they mark how much trust the unexamined numbers deserve.

## Strongest findings, tagged

1. IMPLEMENTATION, as a negative template for the evaluation harness: this paper is the cleanest citable example in tonight's corpus of random-split cross-validation applied to season-to-date sports features, with the headline number (67.53 percent) produced by that protocol and then quoted downstream (Brandon 2024) as a forward accuracy. GSE target: the evaluation harness's protocol rules - walk-forward or nothing, and any external accuracy claim entering GSE material must carry its protocol with it or be labelled unverified.
2. TRANSFER, small-sample model selection: at 1,280 games and 85 correlated cumulative features, the ranking inverts the usual complexity ladder - naive Bayes (67.53) and AdaBoost (66.35) on top, random forest (64.31) third, while the RBF SVM (55.37) and Gaussian process (44.64, below chance) collapse after fitting training data perfectly. GSE target: model selection for game-outcome heads - a naive Bayes and a boosted-tree baseline are mandatory comparators before any flexible model is promoted, and 100 percent training accuracy at this sample size is a kill signal, not a fit signal.
3. TRANSFER, collapsed-classifier diagnostic: recall pinned at exactly 0.5 with precision near half of accuracy is the printed signature of a one-class classifier hiding inside a nine-method table whose authors read it as overfitting. GSE target: the signal promotion gate - per-class recall and precision must be inspected, not just headline accuracy, before any classifier result is reported upward.
4. TRANSFER, market baseline discipline: the bookmaker favourite won 65.8 percent over the same five seasons (p. 39; Experiment 3, pp. 47-48), and the authors themselves state that a pooled accuracy 1.7 points above it "may not turn a profit" because the edge is not consistent season to season. GSE target: benchmark reporting - the market favourite rate is the floor any winner-picking claim must clear per season, not pooled, and clearing it is a statement about accuracy, not about profit.
5. IMPLEMENTATION, feature construction template: the dual-window design (current-season-to-date average plus prior completed season average for every base statistic, 42 per team) plus an explicit Clarke and Norman home advantage coefficient as a standalone feature (pp. 40-41) is a clean, fully specified, reproducible feature template from open data. The prior-season window is shrinkage by construction. GSE target: baseline feature set for any lightweight outcome model and for harness benchmarks; the timing ambiguity in "up to that game" must be resolved to strictly-before-the-game in any GSE implementation.
6. TRANSFER, doctrine conflict recorded: the paper twice proposes adding pre-match bookmaker odds as model features to improve accuracy (pp. 48-49). Under GSE doctrine (matchup first, books last as price check only) that move converts the model into a market echo and destroys the independence that makes a model useful as a check on price. Recorded here as the canonical published example of the move not to make.

## Honest scope note

Against tonight's other NFL prediction reads:

- Versus Hamadani (Stanford CS229, 2006): Hamadani's protocol is stricter and older - a genuine walk-forward in which no same-week or future data touches a classification, enforced in 2006 - and his best walk-forward accuracies (logistic regression 65.83 / 61.37 / 67.08 percent across 2005 / 2004 / 2003) sit in the same band as this paper's pooled random-CV headline of 67.53 percent. The two numbers are not comparable: Hamadani's estimate what forward prediction earns; Beal, Norman and Ramchurn's estimate what interpolation earns. That a 2006 course project with three seasons of scraped box scores matches a 2020 journal bake-off's headline, under a harder protocol, is the single most informative comparison in this dossier. Hamadani also reports his negative results (momentum, cross-season feature transfer) with artifact diagnoses; this paper reports no feature-level findings at all.
- Versus Brandon (2024), the point-spreads paper: Brandon works the other side of the problem (margin regression against the line, one season, no betting results computed) and cites this paper's 67.53 percent and the 65.8 percent bookmaker figure as settled facts (his pp. 4-5). Read together, the pair shows how a protocol-flavoured number hardens into a literature fact: Beal et al. print the caveat ("may not turn a profit", p. 48) and Brandon's citation drops it. GSE material should cite this dossier's protocol warning, not Brandon's summary, when these numbers are used.
- Versus GSE's evaluation doctrine: the paper violates, in one place or another, most of the harness rules GSE now runs - walk-forward evaluation, per-season rather than pooled reporting, calibration metrics alongside accuracy, trivial-baseline comparison, per-class metric inspection, and market-as-benchmark rather than market-as-feature. That is precisely its value to the corpus: it is a competent, peer-reviewed, well-cited specimen of the standard practice GSE's doctrine exists to correct, with every number needed to make the correction concrete printed in its own Table 1.

What this paper does supply: a fully specified open-data feature template (85 features, dual window, Clarke and Norman home coefficient), a nine-method ranking at a realistic sample size whose direction (simple and boosted methods up, kernel and process methods down) is believable even if its levels are inflated, the five-season bookmaker favourite rate of 65.8 percent, and a worked example of how accuracy claims propagate through a literature. What it does not supply: any forward-valid accuracy estimate, any probability worth calibrating against, any feature importance evidence, and any betting result.
