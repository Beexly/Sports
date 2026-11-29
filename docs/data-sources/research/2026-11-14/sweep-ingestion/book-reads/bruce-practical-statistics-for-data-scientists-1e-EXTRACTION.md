# Extraction: Peter Bruce and Andrew Bruce, Practical Statistics for Data Scientists: 50 Essential Concepts, First Edition

## Bibliographic identity

- Authors: Peter Bruce and Andrew Bruce.
- Title: Practical Statistics for Data Scientists: 50 Essential Concepts.
- Publisher: O'Reilly Media, Inc., 1005 Gravenstein Highway North, Sebastopol, CA 95472, from the copyright page.
- Year and edition: Copyright 2017. Copyright page states "May 2017: First Edition" and "Revision History for the First Edition, 2017-05-09: First Release".
- ISBN: 978-1-491-95296-2 on the copyright page, shown in the text as 9781491952962 in the errata URL. Editor Shannon Cutt, production editor Kristen Brown.
- PDF pages: 562 pages per the intake record. The extracted text splits into 563 form-feed segments, consistent with 562 PDF pages plus a trailing segment. Text chars: 575,208 chars per the intake record; the file on disk measures 572,527 characters by direct count, the small difference reflecting extraction counting conventions. Lines: 12,353 by line count in the intake listing, 12,915 split lines by a second count.
- Code and data: Supplemental material at https://github.com/andrewgbruce/statistics-for-data-scientists, named in the front matter. Examples are in R, with Python equivalents noted.
- Completeness verdict: COMPLETE. All seven chapters are present in order from Chapter 1 through Chapter 7, followed by Bibliography and Index material at the tail of the file. The tail of the text is the contents-style listing for Chapters 6 and 7, K-Means, hierarchical and model-based clustering, scaling and Gower distance, then Bibliography and Index, so the book runs to its end. No chapter is truncated. Formula rendering is lossy in plain text extraction: several displayed equations survive only as placeholders or symbols, so formulas below are stated in words or standard notation reconstructed from the surrounding text, and every worked number cited was read directly from the text.

## Chapter map

- Chapter 1. Exploratory Data Analysis: structured data types, rectangular data, location and variability estimates, distributions, correlation, contingency tables, and visualization including hexbin and contour plots for dense data.
- Chapter 2. Data and Sampling Distributions: sampling and bias, selection bias and regression to the mean, the sampling distribution of a statistic, the central limit theorem, standard error, the bootstrap, confidence intervals, normal and long-tailed distributions, the t-distribution, binomial and Poisson families.
- Chapter 3. Statistical Experiments and Significance Testing: A/B testing and experimental design, hypothesis tests, resampling and permutation tests, statistical significance and p-values, t-tests, ANOVA, chi-square, multi-arm bandits, power and sample size, and multiple testing.
- Chapter 4. Regression and Prediction: simple and multiple linear regression, prediction versus explanation, model evaluation with RMSE, RSE and R-squared, cross-validation, stepwise selection, penalized regression with ridge and lasso, weighted regression, factor variables and interactions, multicollinearity, outliers, leverage and influential points, heteroscedasticity, partial residual plots and polynomial and spline regression.
- Chapter 5. Classification: classification workflow and cutoffs, naive Bayes, discriminant analysis, logistic regression, evaluating classifiers with the confusion matrix, accuracy, sensitivity, specificity, precision, ROC and precision-recall curves, AUC and lift, rare-class problems, oversampling and undersampling, cost-sensitive decisions and calibration.
- Chapter 6. Statistical Machine Learning: K-nearest neighbors with scaling and distance, decision trees with recursive partitioning and impurity measures, bagging and random forests with variable importance, and boosting with XGBoost, regularization and cross-validated hyperparameters.
- Chapter 7. Unsupervised Learning: principal components analysis, K-means clustering with the elbow method, hierarchical clustering with dendrograms and dissimilarity measures, model-based clustering with mixtures of normals, and scaling and categorical variables including Gower distance.

## Full-depth extraction

### Chapter 1: EDA as the operating discipline

The book opens by repositioning statistics for data science: classical statistics centered on inference about populations from small samples, while Tukey in 1962 and in Exploratory Data Analysis (1977) argued for data analysis as the broader discipline. That framing matters because every later chapter treats exploration and resampling as primary, not as preliminaries.

Data types drive method choice. Continuous, discrete, categorical, binary and ordinal data are distinguished because software behavior, charts and models all depend on the declared type. Rectangular data is the default object: rows are records, columns are features, one column is often the outcome. Nonrectangular forms, time series, spatial and graph data, are acknowledged but set aside.

Location estimates are presented as a robustness ladder, not as synonyms. The mean is the sum divided by n; the worked micro-example {3, 5, 1, 2} gives (3 + 5 + 1 + 2) / 4 = 11 / 4 = 2.75. Against it stand the median (50th percentile), the weighted mean and weighted median, and the trimmed mean, which drops a fixed number of extreme values from each tail before averaging. Variability is handled the same way: standard deviation and variance, the interquartile range, percentiles, and the median absolute deviation as the robust spread. The practical rule is explicit: when data are skewed or outlier-prone, report a robust location and spread alongside the mean, because the mean alone will be dragged.

TRANSFER: For sports data this is the first audit to run on any player or team metric. Yards, EPA-style values and prop outcomes are skewed with blowout and garbage-time tails. A trimmed mean or median plus IQR is a more honest typical value than a raw mean, and it changes rankings.
IMPLEMENTATION: For every GSE feature table, store mean, median, 10 percent trimmed mean, standard deviation, IQR and n side by side. Flag any feature where mean and trimmed mean diverge materially; that divergence is itself a signal of tail dependence, not noise to hide.

Correlation is introduced through its resampling intuition: the observed sum of cross-products, 32 in the text example, is only interpretable against random shufflings, which motivates the standardized Pearson coefficient, bounded between -1 and +1, computed from deviations from the means divided by the product of the standard deviations, with n - 1 in the denominator. Scatterplots fail at scale, so the book moves to hexbin and contour displays. The King County tax example subsets to TaxAssessedValue under 750,000 and living area between 100 and 3,500 square feet, leaving nrow 432,733 records, then hex-bins square feet against assessed value to reveal the main positive cloud plus a hint of a second structure that a raw scatterplot would hide as a solid mass.

Contingency tables close the chapter. The Lending Club example cross-tabulates loan grade A (high) through G (low) against outcome paid off, current, late or charged off, with counts and row percentages: high-grade loans show a very low late and charge-off share compared with low-grade loans. The method, counts plus row and column percentages via a CrossTable or pivot, is the correct first look at any two categorical variables before any model.

TRANSFER: Grade-by-outcome is exactly the shape of a matchup or market-segment table: rows a pre-game tier, columns win, loss, cover, push or injury exit. Always read row percentages, not raw counts, because segment sizes differ.
IMPLEMENTATION: Require a contingency table with row percentages and cell counts before any segment claim is published. Small cells must be shown, not averaged away.

### Chapter 2: Sampling distributions, standard error and the bootstrap

The chapter attacks the misconception that big data ends the need for sampling. More data of varying quality increases the need for sampling to control bias and to develop and pilot models efficiently. The organizing picture is population on the left, unknown distribution, sample and its empirical distribution on the right, connected by the sampling procedure. Modern practice works from the sample side with fewer distributional assumptions.

Core quantities: the sampling distribution of a statistic is its distribution across repeated samples; the standard error is the standard deviation of that sampling distribution and shrinks roughly with the square root of sample size; the central limit theorem explains why means are approximately normal even when the underlying data are not. Bias is treated as a design failure, not a sample-size failure: a large biased sample is precisely wrong.

The bootstrap is the chapter engine. Resample rows with replacement at the original sample size, recompute the statistic, repeat many times, and read bias and standard error off the bootstrap distribution. The text worked example for a median income-type estimate reports: original estimate of the median $62,000, bootstrap bias about -$70, standard error $209. That triple, estimate, bias, standard error, is the complete report; a point estimate alone is incomplete. For multivariate data, rows are resampled as units, models are refit on each resample, and the spread of coefficients or predictions measures stability. Bagging in Chapter 6 is this same idea applied to trees.

Confidence intervals are presented as percentile intervals from the bootstrap or as estimate plus or minus a multiple of the standard error under normality, with the t-distribution correcting for small samples and estimated spread. Long-tailed, binomial, Poisson and exponential families are covered because counts and waiting times do not behave like normal data.

TRANSFER: This is the evaluation grammar for any forecast claim. A prop projection, a win probability edge or a closing-line-value average without a standard error and an effective sample size is not yet a finding.
IMPLEMENTATION: Attach a bootstrap standard error and a percentile interval to every headline GSE metric. Resample at the game or week level, not the play level, when plays within a game are correlated, otherwise intervals will be far too narrow. Report bias alongside the interval; the $62,000 example shows bias can be small while the standard error still governs decisions.

### Chapter 3: Experiments, permutation tests, power and multiple testing

Design comes before testing: define the hypothesis, the treatment and control, the randomization and the metric before seeing results. A/B testing is the data-science form. The book warns explicitly against folk rules such as wait for about 1,000 total visitors and run for a week; such rules are called not statistically meaningful, and power and sample-size calculation is the replacement.

The running worked example compares web session times for Page A and Page B: 36 sessions in total, 21 for Page A and 15 for Page B. The observed difference in means is mean_b - mean_a = 21.4 seconds, Page B longer. The permutation test then pools all session times, repeatedly shuffles the page labels, splits into groups of the original sizes, and recomputes the difference. The observed 21.4 is located in that shuffle distribution to judge whether random relabeling alone could produce it. That is the whole logic: the null is exchangeability of labels, the reference distribution is built from the data, no normal assumption is needed.

P-values are defined narrowly as the probability, under the null, of a result at least as extreme as observed, and the book repeatedly separates statistical significance from practical importance. T-tests, ANOVA and chi-square are given as the classical parametric counterparts, useful when their assumptions hold and sample sizes justify them.

Power and sample size are treated as pre-commitments: power depends on effect size, variability, sample size and the significance level, so a test designed without a target effect size cannot distinguish no effect from no sensitivity. The multi-arm bandit is introduced as the adaptive alternative when the goal shifts from pure inference to minimizing regret during the experiment itself.

Multiple testing gets its own warning, in the text phrase: torture the data long enough, and it will confess. Key terms are Type 1 error, false discovery rate across multiple tests, adjustment of p-values for doing multiple tests on the same data, and overfitting as fitting the noise. Looking at the same data through enough perspectives will almost invariably produce a significant-looking effect.

TRANSFER: This chapter is the direct antidote to prop and trend mining. Scanning hundreds of splits, matchups and situational angles and reporting the significant few is exactly the torture-the-data failure, and the false discovery rate is the correct accounting unit.
IMPLEMENTATION: Pre-register the primary metric, the minimum effect worth acting on, and the sample size before any A/B or split test. Use permutation tests for two-group comparisons with skewed sports outcomes. Keep a count of every test run in a sweep and report it next to any significant result, with a p-value adjustment or a false-discovery statement. Prefer bandit-style allocation only when the cost of continuing a losing variant during learning is the thing being optimized.

### Chapter 4: Regression, evaluation and honest model selection

Regression is framed as prediction: is X associated with Y, what is the relationship, and can it predict new Y. Fitting is by least squares, minimizing the sum of squared residuals. Evaluation vocabulary is fixed precisely: RMSE is the square root of the average squared error and is called the most widely used metric to compare regression models; residual standard error, RSE, is the same quantity adjusted for degrees of freedom; R-squared is the proportion of variance explained by the model, from 0 to 1; the t-statistic for a predictor is its coefficient divided by the standard error of the coefficient and is used as a guide to retaining or dropping predictors.

The King County housing data is the multiple regression workhorse: price modeled from multiple housing features, with fitted values extending the simple-regression definitions. Diagnostics are not optional extras: residual plots, outliers, leverage and influential points, heteroscedasticity and nonlinearity each get treatment, and regression diagnostics are explicitly repurposed for anomaly detection.

Model selection is where the chapter earns its keep. Stepwise, forward and backward selection search a discrete set of models; penalized regression instead adds a constraint that penalizes too many parameters, shrinking coefficients, in some cases to near zero, with ridge regression and lasso regression named as the common forms. The book states the limitation plainly: stepwise and all-subset selection are in-sample methods, subject to overfitting, and may not perform as well on new data. Cross-validation is the corrective: classic in-sample metrics R2, F-statistics and p-values are all in-sample, so out-of-sample validation governs model choice. Weighted regression, factor variables, interactions, multicollinearity, polynomial terms and splines complete the toolkit.

TRANSFER: In-sample R-squared is the regression form of backtest overfitting. A sports model selected on the same games it is graded on will look better than it is, by construction.
IMPLEMENTATION: Grade every GSE regression or projection model on held-out games with RMSE first and R-squared second, and report both. Use cross-validation by week or season block, not random rows, to respect time order. Prefer ridge or lasso shrinkage over stepwise selection when predictors are many and correlated, as matchup features usually are.

### Chapter 5: Classification, cutoffs and evaluation under imbalance

Classification predicts a 0 or 1, or one of several categories, and most algorithms return a probability score or propensity first; a cutoff converts the score into a decision. The default cutoff of 0.50, and the alternative default of the prevalent probability of 1s, are both presented as choices with consequences, not as truths. Logistic regression output in R is on the log-odds scale by default and must be transformed to a propensity before a cutoff is applied.

Evaluation is built from the confusion matrix, the 2 by 2 table of predicted against actual status in the binary case. From it: accuracy is the proportion classified correctly; sensitivity, synonym recall, is the proportion of 1s correctly classified; specificity is the proportion of 0s correctly classified; precision is the proportion of predicted 1s that are actually 1s. The ROC curve plots sensitivity against specificity across cutoffs; the precision-recall curve is computed similarly and is called especially useful with highly unbalanced outcomes.

AUC is the area under the ROC curve: 1 is a perfect classifier, 0.5 is the diagonal, a completely ineffective classifier. The loan model worked number is AUC 0.5924072, computed by numerical integration as sum(roc_df$recall[-1] * diff(1 - roc_df$specificity)), and the book calls about 0.59 a relatively weak classifier. That calibration of expectations is the lesson: a real model at 0.59 is weak, not strong, and lift, how effectively the model concentrates rare 1s at different cutoffs, is the business-facing companion metric. Naive Bayes and discriminant analysis are covered as generative alternatives, and the rare-class section covers oversampling, undersampling, weighting and cost-sensitive cutoffs.

TRANSFER: Win, cover and prop-hit classifiers live in the unbalanced, cost-asymmetric world this chapter describes. Accuracy alone will reward a model that always predicts the common class.
IMPLEMENTATION: Never report accuracy alone for a GSE classifier. Report the confusion matrix, sensitivity, specificity, precision, ROC AUC and a precision-recall view, plus the cutoff and why it was chosen. Treat 0.59-level AUC as weak in internal reviews, matching the book own grading, and set cutoffs from the payoff asymmetry, cost of a false positive versus a false negative, not from 0.50 by habit.

### Chapter 6: KNN, trees, random forests and boosting

Statistical machine learning is defined against classical modeling: data-driven methods that do not impose overall linear structure. K-nearest neighbors classifies a record by how similar records are classified; it therefore lives or dies on scaling and distance, hence standardization to z-scores and explicit choice of K, plus the use of KNN as a feature engine.

Trees use recursive partitioning: split the predictor space to make child nodes more homogeneous. Impurity is measured, for classification, by Gini impurity or by entropy or information; the text notes the Gini impurity and entropy curves are similar, with entropy giving higher impurity scores at moderate and high accuracy rates, and warns that Gini impurity is not the Gini coefficient. Accuracy itself, ranging from 0 perfect to 0.5 purely random guessing in the rescaled discussion, is called not a good impurity measure. Stopping rules, pruning and minimum leaf sizes control tree size; a regression tree predicts the mean outcome in each leaf.

Bagging, bootstrap aggregating, fits many trees on bootstrap samples and averages predictions or takes a majority vote, generally beating a single tree. Random forest adds random predictor subsets at each split; variable importance and hyperparameters, including the number of variables tried at each split, are first-class outputs. Boosting fits trees sequentially to residuals, with XGBoost as the production form, and regularization to avoid overfitting, tuned by cross-validation over hyperparameters.

TRANSFER: Tree ensembles are the natural model class for matchup interactions that linear models miss, but variable importance from a forest is not a causal effect and must not be published as one.
IMPLEMENTATION: Standardize before any distance-based method. For forests and boosting, tune with blocked cross-validation, report out-of-sample error as the headline, and keep a single interpretable tree or a logistic baseline alongside the ensemble so degradation is visible when the ensemble starts fitting noise.

### Chapter 7: Unsupervised learning, PCA and clustering

Unsupervised learning builds structure without a labeled outcome: clustering to find meaningful groups, or dimension reduction to create a smaller variable set that then feeds a supervised model. Principal components analysis rotates the data to uncorrelated components ordered by variance explained; computing and interpreting components, including loadings and the share of variance, is covered with a worked example.

K-means assigns points to the nearest centroid and iterates; interpreting clusters and selecting the number of clusters are the hard parts. The elbow method plots cumulative percent of variance explained against the number of clusters, here examined from 2 to 15 clusters on the default data, and the text is honest that there is no obvious elbow candidate because the increase drops gradually, which it calls fairly typical in data without well-defined clusters. Hierarchical clustering builds a dendrogram by agglomerative merging under a chosen dissimilarity measure; model-based clustering assumes mixtures of multivariate normals and selects the number of clusters by fit criteria. Scaling dominates results: dominant variables swamp distance, categorical data need Gower distance, and mixed-data clustering has specific failure modes the chapter names.

TRANSFER: Clustering teams, players or game scripts is useful for archetypes, but the book own elbow example warns that many sports datasets have no clean cluster count. Forcing a tidy number of archetypes onto gradual structure invents categories.
IMPLEMENTATION: Scale variables before clustering, state the distance used, use Gower distance when categorical and numeric features mix, and report cluster stability under resampling. Treat PCA components as compression for modeling, not as named football truths, unless loadings are shown.

## Honest scope

- What this book is: a concept map and practitioner handbook for the statistics that data science actually uses, with R code, key-term sidebars and further-reading pointers. Its strength is judgment: which classical concepts matter, which are over-weighted in traditional courses, and how resampling changes practice.
- What it is not: it is not a mathematical theory text. Derivations are sketched, not proved; several formulas survive poorly in plain-text extraction and the printed book or PDF should be consulted for exact notation. It is not a deep-learning book, not a Bayesian book, and not a causal-inference book. Time series, spatial and graph methods are acknowledged and largely set aside in favor of rectangular data.
- Datedness: First Edition, May 2017. XGBoost is present but modern gradient-boosting libraries, current Python tooling and post-2017 methods are necessarily absent or dated. The statistical concepts, resampling logic, evaluation metrics and overfitting warnings do not date the same way the software does.
- Best use in this library: the standing reference for evaluation discipline, permutation and bootstrap practice, multiple-testing hygiene and classifier metrics, to be read alongside a more mathematical text for derivations.
