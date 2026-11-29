# Extraction Dossier: Predicting the Outcome of NFL Games Using Machine Learning (Hamadani, Stanford CS229, 2006)

## Bibliographic identity

- Title: Predicting the outcome of NFL games using machine learning
- Author: Babak Hamadani (bhamadan at Stanford, per the title block)
- Venue and form: Stanford CS229 (Machine Learning) course project report, 2006. The PDF's creation stamp is 16 December 2006 (AFPL Ghostscript 8.14, from a Microsoft Word source), which places it at the end of the Fall 2006 term. It is a course project paper, not a peer-reviewed publication: 5 pages, single author, no institutional review, results reported in the author's own tables with no independent replication.
- Sport: American football (NFL), game-winner classification.
- Source: Garrett's upload, identical to the Stanford CS229 project archive copy at https://cs229.stanford.edu/proj2006/BabakHamadani-PredictingNFLGames.pdf
- Local files: links-2026-11-28/hamadani-predicting-nfl-games.pdf (137,705 bytes, 5 pages, letter); text/hamadani-predicting-nfl-games.txt (252 lines, 14,771 characters, full text layer read entire).

## What the paper does

The goal is stated in Section 1 (p. 1): predict the winner of an NFL game with a system "comparable or better than human prediction." The outcome is binary (visitor win encoded 1); no margin, no probability calibration, and no betting-market comparison appear anywhere in the paper.

### Data (Section 2, p. 1)

- NFL seasons 2003, 2004, and 2005: scores and team statistics, crawled from the web by the author (Java and Perl scrapers plus a Java consolidation program). No play-by-play data; the richest inputs are per-game team box-score statistics.
- No sample count is printed. Three seasons of regular-season games with the first two weeks of each season excluded from classification implies on the order of 670 classified games, but the paper never states the number - see Honest scope.

### Evaluation methodology (Section 3, p. 1)

- A leave-one-out-like scheme with a hard temporal constraint: when classifying a game, no data from games in the same week or any future week may be used. Same-day earlier games are excluded too, for implementation simplicity. This is a genuine walk-forward protocol, stated and enforced in 2006.
- The first two weeks of each season are never classified (some features need 3-week averages) but are used as training data.

### Models (Section 4, pp. 1-2)

- Logistic regression, the author's own MATLAB implementation trained by Newton-Raphson; "by far the fastest algorithm in all my experiments" (Section 4.1).
- SVM via SVM-light with linear, polynomial (degree 2), and hyperbolic-tangent kernels; a sigmoid kernel was tried in one or two experiments and dropped for poor results. Final parameters: C = 1 for all; polynomial s default, c = 1, d = 2; tanh s = 0.1, c = 1 (Table 1, p. 2).
- Backward and forward feature selection implemented in MATLAB, run only with logistic regression because the wrapper methods were too slow with non-linear SVM kernels (Section 4.4, p. 2).

### Features (Section 4.3, p. 2)

Two families, every feature computed as an average (under two averaging schemes, below):

- Win-ratio features (16 listed): week number, team numbers, both/home/away win ratios, 3-week win ratio, average points scored and allowed, for visitor (VT) and home team (HT).
- Game-statistics features: 78 per team plus week number - box-score averages (passing yards, penalty yards, third and fourth down efficiency, total net yards, plays, rushing, tackles for loss, and similar).

## The paper's three technique contributions

### 1. Averages up to the test week (Section 5.2, p. 3) - IMPLEMENTATION

The signature idea. The naive approach computes each historical training sample's features as of that game's own week. Hamadani instead recomputes every training sample's averages using all games played up to the week of the game being classified. The worked example (p. 3): classifying a week-16 game, a week-2 A-at-B training sample carries A's win ratio through week 15 (0.75) rather than through week 2 (0.0), because by week 16 that information legitimately exists. His intuition: early-season records are distorted by schedule imbalance, and a team's record through the test week is closer to its true strength.

Result: "This technique increased the accuracy for all models." Table 4 (p. 4) quantifies the paired comparisons: game-week averaging versus test-week averaging improves by roughly 3-5 percent (set 7 to set 6), 1-8 percent (set 8 to set 1), and 2-6 percent (set 9 to set 4). No leakage is involved relative to the prediction moment: every input is known before the classified game kicks off.

GSE target: feature construction for any model that trains on in-season historical games - recompute training features as of the prediction date rather than as of each sample's own date, and A/B the two conventions in the evaluation harness before adopting.

### 2. Week number is a harmful feature (Sections 4.4 and 6.2.4, pp. 2 and 4) - IMPLEMENTATION

Backward selection eliminated week number first for every season, and forward selection never chose it. Removing it "immediately improved" logistic regression and nearly all linear-kernel results on every experiment, including feature sets derived from game statistics. Table 5 (p. 4) shows the paired with/without comparisons; the best model in each pair is always the one without week number. His explanation is implicit: week number is a pure index with no causal content that lets the model fit season-phase noise.

GSE target: the signal promotion gate - any calendar-index or identifier-like feature (week number, team number) must prove itself under ablation before it ships, and the default presumption is removal. Note the related open item in Section 5.3: his best cross-season SVM run included team numbers as features, and he explicitly flags that he never tested removing them.

### 3. Momentum features that were not (Section 5.1, pp. 2-3) - TRANSFER

He added 3-week win-ratio features for visitor and home as a momentum proxy, reasoning that recent form captures strategy and personnel changes the averages miss. They looked positive in almost every model - until week number was removed, after which the best feature set contained no 3-week averages at all. His own diagnosis: the momentum features had only been masking week number's negative effect. He does not rule momentum out with other feature sets, but as tested, the apparent momentum effect was an artifact of a bad covariate.

GSE target: the momentum/streak family in the signal taxonomy - this is a 2006 miniature of the Michels Chapter 8 lesson (same night's recovery dossier): a form effect that appears only in the presence of a flawed feature is not a form effect. Any momentum signal must survive ablation of index features and a null test before promotion.

## Full results (Section 6, pp. 3-4)

Nine feature sets (Table 2, p. 3): sets vary by feature family, averaging method (t = up to test week, g = up to game week), and week number in or out. Table 3 (pp. 3-4) reports accuracy by season for SVM-linear (sl), SVM-poly (sp), logistic regression (lr), and SVM-tanh (st). Headline numbers, exactly as printed:

- Best configuration: set 6 (win-ratio features, test-week averages, no week number) with logistic regression: 2005: 65.83 percent, 2004: 61.37 percent, 2003: 67.08 percent (Section 6.2.1, p. 4; repeated in the Conclusion, p. 5).
- The same set with SVM-linear: 63.66 / 60.09 / 66.27; SVM-poly: 54.8 / 52.71 / 58.54; SVM-tanh: 57.34 / 57 / 58.36.
- Logistic regression on set 5 (win-ratio, test-week, no week number, the only model run): 65 / 61.73 / 66.61.
- Rich features never won: the 78-per-team game-statistics sets (sets 3, 4, 9) peak at 62.76 (set 4, SVM-tanh, 2005) and the game-week-averaged set 9 falls to 54.73 / 53.9 / 52.23 - barely above chance. Simple win-ratio features beat the full box score in every season.
- Logistic regression is the best algorithm overall, with linear SVM close behind; non-linear kernels are consistently worse (poly and tanh columns are the weakest in most rows).
- A transferable meta-finding (Section 6.2.2, p. 4): if one method does better on feature set A than B, the other methods almost always rank A above B too - so feature sets can be screened with the fastest model (his logistic regression) and only the winner carried to slower algorithms.

### Cross-season experiments (Sections 4.4 and 5.3, pp. 2-3)

- Feature selection does not transfer across seasons: each season's selection produced a different feature set, and applying one season's set to another "was not consistently better." His assumption that a feature important in one season should matter in another failed in practice.
- Training on all 17 weeks of a prior season and classifying a new season with a linear SVM "gave very good results" - but no accuracy is printed for this experiment, and the run included team numbers as features, which he flags as an unexplored confound. This is a claim, not a result.

### Expert comparison (Section 6.3, pp. 4-5)

No expert data was available for 2003-2005, so he benchmarks against ESPN expert picks for the 2006 season through week 14 (Table 6, p. 4), computing accuracy over weeks 2-14 and noting the experts could decline to pick close games. As printed: Accuscore 0.6193 (133 right, 75 wrong), Allen 0.6136, Golic 0.6136, Schlereth 0.608, Theismann 0.5976, Jaworski 0.5909, Salisbury 0.5852, Hoge 0.5568, Mortensen 0.5284. His model's 61-67 percent band sits at or above this expert range, but the comparison crosses seasons (his 2003-2005 versus their 2006) and the experts' abstention option inflates their number relative to a forced pick - he acknowledges the first problem and the second cuts in his favor. Treat the comparison as suggestive, not controlled.

### Conclusion and proposed future work (Section 7, p. 5)

He concludes machine learning is "a reasonable solution specially compared to humans" while doubting any method reaches very high accuracy. Two proposals he did not implement: BCS-like formulas to correct for unbalanced schedules (strength-of-schedule adjustment), and a confidence score so the system can decline to predict close games - the abstention idea, stated in 2006, unimplemented.

## Honest scope note

What this is: a competent 2006 undergraduate-level course project with an unusually honest write-up - negative results (momentum, cross-season feature transfer) are reported with the author's own artifact diagnoses, which is more than many later papers manage.

What is dated, judged against what GSE runs now:

- Accuracy is the only metric. There is no probability calibration, no Brier score or log loss, no confidence intervals, and no per-season sample sizes, so none of the differences between models (often 1-4 points on roughly 220 games a season) can be shown significant from anything printed.
- No market baseline. The paper never compares against the closing spread or moneyline, the one comparison that decides whether a winner-picking model knows anything the world does not. Beating ESPN television experts is not beating the market.
- Data scale and era: three seasons of web-scraped box scores, pre-play-by-play era. Nothing here touches EPA, tracking, injuries, or situational splits, and the parity and passing environment of 2003-2005 is not the current league.
- Tooling (MATLAB, SVM-light, hand-rolled scrapers) and the kernel-SVM focus are period artifacts; the durable content is methodological, not algorithmic.

What still holds, and what GSE takes:

1. The walk-forward discipline (no same-week or future data) is stated and enforced correctly - the same protocol the engine's evaluation harness must keep. IMPLEMENTATION: cite as an early clean statement of the rule.
2. Test-week feature recomputation (Section 5.2) is a real, quantified technique (plus 1-8 points across paired sets) that modern pipelines still get wrong by freezing features at sample time. IMPLEMENTATION: A/B it in the harness.
3. Index features (week number, and by extension team number) are presumed harmful until ablation proves otherwise. IMPLEMENTATION: promotion-gate rule.
4. Apparent momentum that vanishes when a bad covariate is removed. TRANSFER: a cautionary precedent for the momentum/streak signal family, alongside the Michels null-pipeline rule.
5. Simple strength features beat rich box-score features, and feature-set rankings transfer across model classes, so screen features with the cheapest model. TRANSFER: supports the ratings-first architecture and fast screening in the evaluation harness.
6. The unimplemented abstention proposal (confidence score, decline close games) is the paper's most forward-looking line: it is GSE's pass discipline, proposed by a student in 2006 and still the correct shape. TRANSFER: doctrine precedent, not a method.

Nothing in this paper supplies an equation, a fitted model, or an effect size that GSE should wire directly. Its value is three protocol rules and two cautionary tales, all verified in its own tables.
