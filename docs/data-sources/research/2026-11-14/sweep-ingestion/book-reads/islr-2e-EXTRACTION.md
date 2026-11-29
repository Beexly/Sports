# ISLR 2nd Edition - Full Extraction Dossier

## Bibliographic identity

- Title: An Introduction to Statistical Learning, with Applications in R
- Edition: Second Edition (2021)
- Authors: Gareth James, Daniela Witten, Trevor Hastie, Robert Tibshirani
- Publisher: Springer, Springer Texts in Statistics
- DOI stem: 10.1007/978-1-0716-1418-1 (chapter DOIs seen in the file: _5, _6, _8, _10, _11)
- ISBN stem: 978-1-0716-1418-1
- Pages: 607 printed pages; the PDF file has 612 pages including front matter

## Recovery route and edition fingerprint

- Source: Garrett supplied a link on 2026-11-29 to a copy hosted on a Charles University course page (karlin.mff.cuni.cz, course NMFM334). The book is distributed free by its authors; the authors' own host blocks automated fetches with a bot challenge, so this university course mirror of the authors' free edition was used as the read copy.
- Downloaded file: islr-2e-cuni-mirror.pdf, 21,322,662 bytes, PDF 1.3, produced by macOS Quartz PDFContext, creation date August 4, 2021.
- Fingerprint evidence, read directly from the file:
  - Title page reads "An Introduction to Statistical Learning with Applications in R, Second Edition" and carries the line "First Printing: August 4, 2021."
  - Chapter footers carry the Springer copyright line "(c) Springer Science+Business Media, LLC, part of Springer Nature 2021" and the chapter DOI stem above.
  - The preface (pp. vii-viii) states the second edition delta in the authors' own words: new chapters on deep learning (Chapter 10), survival analysis (Chapter 11), and multiple testing (Chapter 13); naive Bayes and generalized linear models added to Chapter 4; Bayesian additive regression trees added to Chapter 8; matrix completion added to Chapter 12.
  - The contents list confirms those chapters exist: Chapter 10 Deep Learning (p. 403), Chapter 11 Survival Analysis and Censored Data (p. 461), Chapter 13 Multiple Testing (p. 553).
- Honest printing nuance: this copy is the second edition FIRST PRINTING (August 4, 2021), not the corrected June 2023 printing. The chapter structure and methods content are the second edition; the corrected printing fixes errata. Any number quoted below should be treated as first-printing text.
- Full text extracted with pdftotext -layout to islr-2e.txt (35,056 lines, about 1.79 million characters). Math glyphs are partially garbled in extraction, as usual for this pipeline; every number quoted below comes from clear prose or tables.

## Chapter map (printed page of chapter start)

1. Introduction - p. 1
2. Statistical Learning - p. 15
3. Linear Regression - p. 59
4. Classification - p. 129 (2e adds naive Bayes, section 4.4.4, and generalized linear models, section 4.6)
5. Resampling Methods - p. 197
6. Linear Model Selection and Regularization - p. 225
7. Moving Beyond Linearity - p. 289
8. Tree-Based Methods - p. 327 (2e adds BART, section 8.2.4)
9. Support Vector Machines - p. 367
10. Deep Learning - p. 403 (NEW in 2e)
11. Survival Analysis and Censored Data - p. 461 (NEW in 2e)
12. Unsupervised Learning - p. 497 (2e adds matrix completion, section 12.3)
13. Multiple Testing - p. 553 (NEW in 2e)

## Read scope

Full-depth read in this pass: Chapters 5, 6, 8, 9, 10, 11, 12, 13 (the weighted chapters), plus the title page, preface, and full contents. Chapters 1, 2, 3, 4, and 7 are carried over from the first edition, which the library already holds (see the Carey-resources ISLR 1e dossier); their 2e changes are the preface-stated additions to Chapter 4, recorded above.

---

## Chapter 5 - Resampling Methods (pp. 197-224)

### Validation set approach and its two defects (section 5.1.1)
- Split the data once, train on one half, test on the other. Two drawbacks the book names: the test error estimate is highly variable across different random splits, and training on half the data overestimates the test error of the full-data model.
- TRANSFER: any GSE evaluation that rests on a single split inherits both defects. A single-split number is a draw, not a measurement.

### LOOCV (section 5.1.2)
- CV(n) = (1/n) sum of MSE_i over the n leave-one-out fits (eq. 5.1).
- For least squares there is a shortcut needing only one fit: CV(n) = (1/n) sum [ (y_i - yhat_i) / (1 - h_i) ]^2 (eq. 5.2), where h_i is the leverage of observation i. High-leverage points are penalized automatically.
- IMPLEMENTATION: the leverage-corrected form is the cheapest exact LOOCV available for any linear-model layer in the engine (ratings regressions, least squares ratings r-hat = (A^T A)^-1 A^T b). No refits needed.

### k-fold CV (section 5.1.3)
- CV(k) = (1/k) sum of the fold MSEs (eq. 5.3).

### The bias-variance trade-off in k itself (section 5.1.4)
- LOOCV is nearly unbiased for test error but has HIGH variance, because its n training sets are almost identical, so the n error estimates are highly correlated and averaging them does not reduce variance much.
- 5-fold and 10-fold CV train on less data (slightly more bias) but the fold fits differ more, so the average is stabler. The book's empirical recommendation: k = 5 or k = 10.
- TRANSFER: this is the direct answer to a recurring GSE question - more folds is not automatically better. For cycle-over-cycle comparisons (Brier deltas across simulation cycles), 5 or 10 folds with the SAME fold assignment across compared models is the book-backed protocol.

### Classification CV (section 5.1.5)
- Use the error-rate form Err_i = I(y_i not equal yhat_i) (eq. 5.4). Worked logistic example: true test errors for polynomial degrees 1 to 4 were 0.201 / 0.197 / 0.160 / 0.162 against a Bayes error of 0.133, and 10-fold CV placed its minimum near the true minimum - CV tracks the true ordering even when its level is off.

### Bootstrap (section 5.2)
- Portfolio example: alpha = (Var Y - Cov(X,Y)) / (Var X + Var Y - 2 Cov(X,Y)) (eq. 5.6). The bootstrap standard error for alpha-hat came out about 0.083, matching the true sampling standard deviation of 0.083 obtained by simulation. The book's demonstration that bootstrap SEs recover the true sampling variability when the data generating process is respected.
- IMPLEMENTATION: bootstrap SEs are the book-backed way to attach uncertainty to any engine statistic that has no closed-form SE (calibration slopes, CLV estimates, per-signal lift).

---

## Chapter 6 - Linear Model Selection and Regularization (pp. 225-288)

### Subset selection (section 6.1)
- Best subset fits all 2^p models; infeasible beyond about p = 40. Algorithm 6.1 selects among the path M_0 to M_p using CV error, Cp, BIC, or adjusted R^2 - never raw RSS or R^2, which improve monotonically with size.
- Forward stepwise fits only 1 + p(p+1)/2 models and still works when n < p (up to M_{n-1}). Backward stepwise requires n > p.
- Cp = (1/n)(RSS + 2 d sigma-hat^2) (eq. 6.2). BIC = (1/n)(RSS + log(n) d sigma-hat^2) (eq. 6.3): for n > 7 the BIC penalty exceeds Cp, so BIC selects smaller models. On the Credit data: BIC picks 4 variables, Cp and AIC pick 6, adjusted R^2 picks 7.
- Adjusted R^2 = 1 - [RSS/(n-d-1)] / [TSS/(n-1)] (eq. 6.4); the book calls it the least theoretically motivated of the four.
- The book's stated preference: validation and CV over the analytic criteria, because CV directly estimates test error and needs neither a degrees-of-freedom count nor an estimate of sigma^2.
- One-standard-error rule: when the CV curve is flat, take the smallest model within one SE of the minimum. On Credit, validation and CV point to 6-variable models; the 1-SE rule picks the 3-variable model.
- TRANSFER: the 1-SE rule is a parsimony brake for signal promotion. A signal whose CV gain sits inside the 1-SE band of a smaller model does not get promoted.

### Ridge (section 6.2.1)
- Minimize RSS + lambda sum beta_j^2 (eq. 6.5); the intercept is not penalized.
- Predictors must be standardized first, using x-tilde_ij = x_ij / sqrt( (1/n) sum (x_ij - x-bar_j)^2 ) (eq. 6.6), because ridge is NOT scale-equivariant: rescaling a predictor changes its penalty burden.
- Ridge is the fix when least squares variance explodes: p near n, or p > n where least squares has no unique solution. The whole lambda path costs about one least squares fit.

### Lasso (section 6.2.2)
- Minimize RSS + lambda sum |beta_j| (eq. 6.7). Budget forms (eqs. 6.8-6.9): the L1 ball is a diamond, the L2 ball a circle; the diamond's corners on the axes are why lasso sets coefficients to exactly zero while ridge only shrinks them.
- Best subset is the L0 budget form (eq. 6.10) and is intractable; lasso and ridge are its computable relaxations.
- Orthogonal-design closed forms: ridge shrinks proportionally, beta-hat^R_j = y_j / (1 + lambda) (eq. 6.14); lasso soft-thresholds, beta-hat^L_j = y_j - lambda/2 if y_j > lambda/2, y_j + lambda/2 if y_j < -lambda/2, and 0 if |y_j| <= lambda/2 (eq. 6.15).
- Neither dominates. In the book's simulations lasso wins when the truth is sparse (2 active of 45) and ridge wins when all 45 predictors are active.
- Bayesian view: ridge is the posterior mode under a Gaussian prior on the coefficients; lasso is the posterior mode under a double-exponential (Laplace) prior. Lasso is a posterior MODE, not a posterior mean - do not interpret lasso coefficients as Bayesian averages.
- Lambda is chosen by CV and the model is then refit on all data (section 6.2.3). Lasso with 10-fold CV on the sparse simulation (p = 45, n = 50) recovered exactly the two true signal variables.
- IMPLEMENTATION: this is the canonical protocol for signal-weight learning in lineage B, whose likelihood ratios currently sit hand-set at 1.06 to 1.16 and frozen. A lasso path over candidate signals with CV-chosen lambda, refit on all data, replaces hand-set weights with dated, learned ones - and the sparsity verdict (lasso vs ridge) is itself diagnostic: if ridge wins, the signal set is dense and small individual LRs are expected, not a defect.

### Dimension reduction (section 6.3)
- Construct Z_m = sum_j phi_jm X_j (eq. 6.16); regression coefficients decompose as beta_j = sum_m theta_m phi_jm (eq. 6.18).
- PCR: PC1 is the unit-norm linear combination of maximum variance, equivalently the line minimizing squared perpendicular distances to the data. Scores and loadings as in Chapter 12 below.

### High dimensions (section 6.4, pp. 261-267)
- When p >= n, least squares fits the training data EXACTLY (residuals zero) whether or not any relationship exists; training R^2 rises to 1 and training MSE falls to 0 as unrelated features are added, while test MSE explodes (Figure 6.23, n = 20 simulation with pure-noise features).
- Cp, AIC, BIC, and adjusted R^2 all break in this regime because sigma-hat^2 cannot be estimated (the Chapter 3 formula gives sigma-hat^2 = 0). Only held-out evaluation survives.
- Regularized methods (forward stepwise, ridge, lasso, PCR) are the book's named tools for p > n.
- TRANSFER: any GSE feature block whose width approaches the number of games in a training window is in this regime by definition. In-sample fit statistics for such blocks are meaningless by construction, and the book says so with a noise-only simulation.

---

## Chapter 8 - Tree-Based Methods (pp. 327-366)

### Single trees and pruning (sections 8.1.1-8.1.2)
- Recursive binary splitting minimizes RSS over regions (eqs. 8.1-8.3).
- Cost-complexity pruning: minimize sum over leaves of within-leaf RSS + alpha |T| (eq. 8.4); alpha chosen by K-fold CV (Algorithm 8.1). On the Hitters data the CV minimum sits at a 3-node tree - the fully grown tree is far too big.

### Classification splits must use purity, not error (section 8.1.2)
- Split criteria: Gini G = sum_k p-hat_mk (1 - p-hat_mk) (eq. 8.6) or entropy D = - sum_k p-hat_mk log p-hat_mk (eq. 8.7). Raw classification error E = 1 - max_k p-hat_mk (eq. 8.5) is NOT sensitive enough: the book's RestECG example shows a split that leaves the predicted class unchanged on both sides yet genuinely improves node purity, and error rate cannot see it.
- TRANSFER: any tree or split audit inside the engine that scores splits by raw error is blind to exactly the splits that matter for probability quality. GSE consumes probabilities, so purity criteria are the correct ones.

### Bagging and the OOB free lunch (section 8.2.1)
- Bagging averages B deep unpruned trees fit to bootstrap samples: f-hat^bag(x) = (1/B) sum_b f-hat*^b(x). B is not a critical tuning parameter; error settles (B = 100 suffices in the Heart example).
- Each bootstrap sample omits about 1/3 of the observations. Those out-of-bag observations give a test error estimate that, for large B, is virtually equivalent to LOOCV - with no CV refits at all.
- Variable importance: mean decrease in RSS (regression) or Gini (classification) attributable to each predictor across the forest.
- IMPLEMENTATION: OOB error is the cheapest honest evaluation available for any bagged or forest model in the engine. If a forest ships without an OOB number, it ships unevaluated.

### Random forests (section 8.2.2)
- Decorrelate the trees by drawing a fresh random subset of m predictors at EVERY split, typically m = sqrt(p). Bagging is the special case m = p. The decorrelation, not the resampling, is what beats bagging when predictors are correlated.

### Boosting (section 8.2.3, Algorithm 8.2)
- Fit a small tree to the current residuals, then update f-hat <- f-hat + lambda f-hat^b (eq. 8.10) and r_i <- r_i - lambda f-hat^b(x_i) (eq. 8.11), repeat.
- Three tuning parameters: B (number of trees; unlike bagging, boosting CAN overfit as B grows - select by CV), lambda the shrinkage or learning rate (typically 0.01 or 0.001), and d the interaction depth (d = 1 gives stumps, an additive model; d controls the interaction order directly).

### BART (section 8.2.4, NEW in 2e)
- Bayesian additive regression trees: a sum of K trees, each updated by random perturbation against the partial residuals of the others, sampled by MCMC. The first L draws are burn-in and discarded; post-burn-in percentiles give prediction uncertainty directly - intervals come out of the method, not bolted on.
- Book's stated defaults: K = 200 trees, B = 1,000 draws, L = 100 burn-in, with "very impressive out-of-box performance with minimal tuning."
- IMPLEMENTATION: BART is the one ensemble in the book that natively emits calibrated-looking predictive intervals. For prop markets where GSE ships a point projection, a BART layer supplies the interval the board currently lacks.

### Ensemble summary (section 8.2.5)
- Bagging: similar trees, local optima. Random forests: exploration via feature subsampling. Boosting: slow sequential learning on residuals. BART: perturbation that avoids local minima.

### Lab numbers, Boston data (section 8.3)
- Test MSE: single pruned tree 35.29; bagging 23.42 (25 trees: 25.75); random forest (mtry = 6) 20.07; boosting 18.39 at lambda = 0.001 and 16.55 at lambda = 0.2 (5,000 trees, depth 4); BART 15.95 - best of the five.
- TRANSFER: on the book's own benchmark the ordering is BART < boosting < RF < bagging < single tree. Any GSE tree stack still running a single tree or plain bagging is two generations behind the book's own table.

---

## Chapter 9 - Support Vector Machines (pp. 367-402)

### Maximal margin and support vectors (sections 9.1-9.2)
- The maximal margin classifier maximizes the margin M subject to ||beta|| = 1 and y_i (beta_0 + sum_j beta_j x_ij) >= M for all i (eqs. 9.9-9.11). Only the points ON the margin - the support vectors - determine the solution; moving any other point changes nothing.
- Support vector classifier (soft margin, eqs. 9.12-9.15): slack variables epsilon_i with budget sum epsilon_i <= C. epsilon_i = 0: correct side of the margin. 0 < epsilon_i <= 1: violates the margin but correctly classified. epsilon_i > 1: misclassified. At most C observations can be misclassified.
- C is the bias-variance dial: small C gives a narrow margin, few support vectors, low bias and high variance; large C gives a wide margin, many support vectors, high bias and low variance.
- Robustness contrast the book draws: LDA uses all points; the SVC is affected only by points on or violating the margin, so far-away points cannot drag the boundary.

### Kernels (section 9.4)
- The SVM solution needs the data only through inner products, so the fit is f(x) = beta_0 + sum over support vectors of alpha_i K(x, x_i) (eqs. 9.19, 9.23), with alpha_i nonzero only for support vectors.
- Linear kernel (eq. 9.21) recovers the SVC. Polynomial kernel K = (1 + sum_j x_ij x_i'j)^d (eq. 9.22). Radial kernel K = exp(-gamma sum_j (x_ij - x_i'j)^2) (eq. 9.24): local - distant points get near-zero weight - and its implied feature space is infinite-dimensional.
- The Heart data lesson: a radial SVM with gamma = 10^-1 achieves a near-perfect TRAINING ROC and the WORST test ROC in the comparison. gamma = 10^-2 and 10^-3 match the plain SVC on test. Flexibility selected on training error fails exactly where it looks best.
- TRANSFER: kernel and gamma selection by training fit is the same failure as the slate board's market-only posterior - a perfect in-sample story with no out-of-sample content. Gamma is a CV parameter or it is a liability.

### Multi-class (section 9.4)
- One-versus-one: fit all K-choose-2 pairwise SVMs, majority vote. One-versus-all: assign to the class whose f value is largest.

### Loss plus penalty: the SVM is logistic regression's sibling (section 9.5, pp. 386-388)
- The SVC criterion rewrites as minimize sum_i max[0, 1 - y_i f(x_i)] + lambda sum_j beta_j^2 (eq. 9.25): hinge loss plus a ridge penalty. This is the book's recurring Loss + Penalty form (eq. 9.26), the same frame as ridge and lasso.
- Hinge loss is exactly zero for observations on the correct side of the margin (y_i f(x_i) >= 1); that is WHY only support vectors matter. The logistic regression loss is never exactly zero but is very small far from the boundary - hence the two methods usually agree, SVMs behaving better when classes are well separated and logistic regression preferred in overlapping regimes.
- The book's correction of an early myth: C (equivalently lambda) was once treated as an unimportant nuisance parameter settable to a default like 1. The loss-plus-penalty form shows it is the central bias-variance control and must be tuned.

---

## Chapter 10 - Deep Learning (pp. 403-460, NEW in 2e)

### Single and multilayer networks (sections 10.1-10.2)
- One hidden layer: activations A_k = g(w_k0 + sum_j w_kj X_j) (eq. 10.2), output f(X) = beta_0 + sum_k beta_k A_k (eqs. 10.1, 10.3) - a linear model in learned basis functions, exactly the Chapter 7 picture with the basis learned instead of fixed.
- Activations: sigmoid g(z) = 1/(1 + e^-z) (eq. 10.4); the modern default is ReLU, g(z) = max(0, z) (eq. 10.5), cheaper to compute and store.
- The nonlinearity is essential: without it the network collapses to a linear model. The book's two-unit quadratic example shows a hidden layer manufacturing the interaction X_1 X_2 out of sums and differences - interactions are what hidden units are FOR.
- MNIST multilayer net: two hidden layers (256 and 128 units), 235,146 parameters against 60,000 training images - nearly four parameters per observation, so regularization is not optional. Softmax output f_m(X) = e^{Z_m} / sum_l e^{Z_l} (eq. 10.13) trained by cross-entropy (eq. 10.14). Test error: ridge-regularized net 2.3%, dropout net 1.8%, multinomial logistic regression 7.2%, LDA 12.7% (Table 10.1).

### CNNs (section 10.3)
- Convolution layers: learned local filters (templates) scanned across the image; weight sharing - the same filter weights reused at every position - plus structural zeros (each unit sees only a local patch). Pooling layers: max pooling over non-overlapping 2x2 blocks halves each dimension and buys location invariance.
- Data augmentation (section 10.3.4): replicate each training image under label-preserving distortions (shifts, shear, small rotations, flips). The book frames augmentation explicitly as a form of regularization - a cloud of examples around each original, "similar in spirit to ridge regularization."
- Pretrained networks and weight freezing (section 10.3.5): filters learned on a massive corpus (resnet50 on imagenet) can be frozen and only the last layers retrained for a new problem with much less data.
- TRANSFER: weight freezing is the transfer-learning pattern for GSE vision or sequence models - a pretrained backbone plus a small trained head is the book-endorsed route when the local dataset is small.

### Documents and sequences (sections 10.4-10.5)
- Bag of words baseline: binary presence vectors over a dictionary capped at the 10,000 most frequent words (IMDb example, 25,000 reviews).
- RNNs: hidden state updated as A_lk = g(w_k0 + sum_j w_kj X_lj + sum_s u_ks A_{l-1,s}) (eq. 10.16) with the SAME weights W, U, B at every step (weight sharing again); only the final output O_L enters the loss (eq. 10.18).
- Embeddings: replace 10,000-dimensional one-hot word vectors with learned m-dimensional vectors (m in the low hundreds or less; the IMDb model used m = 32); pretrained word2vec and GloVe embeddings can be frozen in. The book notes both are built by a variant of PCA (Chapter 12) - embeddings are principal components of word co-occurrence.
- Worked result: plain RNN on IMDb reached 76% test accuracy; the LSTM version (two tracks of hidden activations so early signals are not washed out) reached 87%, comparable to the bag-of-words model's 88%; leading configurations exceed 95%.
- Time series forecasting (section 10.5.2): NYSE data, 6,051 trading days; mini-series of lag L = 5 days of (log volume, DJ return, log volatility) predict next-day log volume. RNN test R^2 = 0.42; linear AR(5) = 0.41; feedforward net on flattened lags = 0.42; the straw-man baseline (predict today = yesterday) = 0.18. Adding day-of-week raised all three: AR 0.46, RNN 0.46, nonlinear AR 0.47.
- TRANSFER, and it is the chapter's most important number for GSE: on a real forecasting problem the RNN's entire advantage over a linear autoregression was 0.01 of R^2, and a calendar feature (day of week) was worth more than the architecture. Sequence models do not manufacture signal; features do.

### When NOT to use deep learning (section 10.6)
- Hitters data (263 players, 19 variables): linear regression test R^2 0.56, lasso 0.51, a 1,409-parameter neural net 0.54 - statistically indistinguishable, and the book spent "a fair bit of time fiddling" to get the net there. A relaxed lasso with four variables beat all three (test MAE 224.8 vs about 252-257).
- The book's rule, verbatim in substance: follow Occam's razor; deep learning is attractive when the training sample is extremely large and interpretability is not a priority. On small tabular data the simpler model is easier to fit, easier to explain, and less fragile.
- IMPLEMENTATION: this is a standing gate for engine work. Any proposed neural component for game or prop modeling (n in the hundreds of games, not millions of images) must first beat the lasso and the relaxed lasso on the same split, per the book's own benchmark protocol.

### Fitting: SGD, dropout, early stopping (section 10.7)
- The objective is nonconvex with multiple local minima; fitting is slow gradient descent (backpropagation = the chain rule assigning fractions of each residual to each parameter, eqs. 10.29-10.30) plus regularization.
- Stochastic gradient descent: minibatches (128 in the MNIST run, about 375 updates per epoch); SGD itself exerts an approximately quadratic regularizing effect. Ridge on the weights via the penalized objective (eq. 10.31); layer-specific penalties allowed (the MNIST net penalized W_1 and W_2 but not the output weights).
- Early stopping: 20% of training data held out as validation; the validation objective began rising by 30 epochs - stop there. Early stopping is named as a form of regularization in its own right.
- Dropout (section 10.7.3): randomly remove a fraction phi of a layer's units for each training pass, scaling survivors by 1/(1 - phi); inspired by random forests; prevents over-specialization of individual units.

### Double descent (section 10.8, pp. 439-442)
- Past the interpolation threshold (parameters = n, zero training error), test error can descend AGAIN if the fitting procedure selects the minimum-norm interpolating solution (smallest sum of squared coefficients among all exact fits). Demonstrated with natural splines at n = 20: the d = 20 interpolating fit is wild, the minimum-norm d = 42 and d = 80 fits are comparatively smooth.
- The book's cautions, all three: double descent does NOT contradict the bias-variance trade-off (the x-axis mismeasures flexibility); regularized methods typically do not interpolate and "can give great results without interpolating the data" - ridge on the same spline example beat the double-descent curve; and whether fitting to zero error is advisable depends on the signal-to-noise ratio (the example's SNR was 5.9, quite high).
- TRANSFER: double descent is not a license to interpolate GSE's small samples. The book itself recommends the regularized route for exactly our regime.

---

## Chapter 11 - Survival Analysis and Censored Data (pp. 461-496, NEW in 2e)

### The setup (sections 11.1-11.2)
- Each subject has a true event time T and a censoring time C; we observe Y = min(T, C) (eq. 11.1) and the indicator delta = 1 if T <= C, else 0. Censored observations are information ("survived at least this long"), not missing data, and discarding them biases everything.
- The chapter assumes independent censoring: conditional on the features, T is independent of C. The book is explicit that this cannot be verified from the data - it must be argued from how the data were collected. (Patients dropping out BECAUSE they are sicker violates it and inflates estimated survival.)
- Scope: right censoring is treated; left and interval censoring are named as accommodable variants.

### Kaplan-Meier (section 11.3)
- Survival function S(t) = Pr(T > t) (eq. 11.2). The KM estimator multiplies conditional survival fractions over the observed event times: S-hat(d_k) = product over j <= k of (r_j - q_j)/r_j (eq. 11.3), where r_j is the risk set size just before d_j and q_j the deaths at d_j.
- BrainCancer data (88 patients): the naive proportion surviving past 20 months is 55%; excluding the early-censored gives 68%; Kaplan-Meier gives 71%. Both naive numbers are wrong in opposite directions, which is the chapter's point in one line.
- TRANSFER: GSE has direct censored-data problems it currently handles naively or not at all - time until a streak ends, time until a player returns from injury (players still out are censored), time until a coach is fired, subscription churn (the book's own non-medical example). KM is the correct baseline estimator for all of them, and the naive proportion is a known-wrong number.

### Log-rank test (section 11.4)
- Compares two survival curves by accumulating, at each event time, observed minus expected deaths in group 1 under the null (eqs. 11.5-11.7), standardized into W (eq. 11.8), approximately standard normal in large samples; a permutation null is also available. BrainCancer sex comparison: W = 1.2, p = 0.2 (permutation p = 0.25) - no significant difference.
- Key identity: the log-rank test IS the score test of beta = 0 in a Cox model with a single binary covariate. The two approaches are the same test.

### Hazard and Cox proportional hazards (section 11.5)
- Hazard h(t) = f(t)/S(t) (eq. 11.10): the instantaneous event rate among survivors. Likelihood for censored data: L = product f(y_i)^{delta_i} S(y_i)^{1 - delta_i} = product h(y_i)^{delta_i} S(y_i) (eqs. 11.12-11.13).
- Proportional hazards: h(t|x_i) = h_0(t) exp(sum_j x_ij beta_j) (eq. 11.14). The baseline hazard h_0(t) is left completely unspecified; exp(sum x_ij beta_j) is the relative risk; a one-unit increase in x_j multiplies the hazard by exp(beta_j) at every time.
- Cox's partial likelihood (eq. 11.16): at each event time, the probability that the subject who actually failed is the one who failed, given the risk set - the baseline hazard cancels out of numerator and denominator. Beta is estimable without ever specifying h_0(t). Ties and baseline-hazard estimation are handled by standard software (the survival package).
- Worked examples: BrainCancer Cox fit - HG glioma coefficient 2.15 (p = 0.00), Karnofsky index -0.05 per unit (hazard multiplier 0.95, p = 0.0027), sex 0.18 (multiplier 1.2, p = 0.61, not significant). Publication data (244 trials, 88 censored): the unadjusted log-rank test for positive vs negative results gives p = 0.36, but the covariate-adjusted Cox model gives posres coefficient 0.55 (publication hazard 1.74x, p = 0.00) - adjustment reverses the conclusion, the chapter's warning against unadjusted comparisons.

### Penalized Cox and evaluation (sections 11.6-11.7)
- Ridge or lasso penalties apply directly to the negative log partial likelihood (eq. 11.17), tuned by CV on the partial likelihood deviance. On Publication, the CV minimum keeps just two predictors (budget and impact).
- There is no simple test-set MSE for survival models (censored truths are unobserved and the model predicts a whole curve). The book's evaluation: compute each test subject's risk score, stratify into risk tertiles, and check that the KM curves separate in the right order.
- Harrell's concordance index (C-index, section 11.7.1): the proportion of comparable pairs whose risk ordering matches their event ordering, counting only pairs where the earlier time is uncensored. Publication test C = 0.733.
- Time-dependent covariates (section 11.7.3) slot into the partial likelihood naturally because it is built sequentially in time. The Stanford heart transplant example is the canonical trap: coding "ever received a transplant" as a fixed covariate credits the transplant with the survival time the patient needed to live long enough to receive it. The time-dependent coding fixes it.
- TRANSFER: that transplant trap is the same logical error as any GSE feature coded with future information (a player's full-season availability used in a Week 3 model). The book gives the name and the fix.
- Checking the PH assumption (section 11.7.4): plot log hazards by group; under PH they differ by a constant and survival curves never cross. Survival trees and random survival forests (section 11.7.5) generalize Chapter 8 by splitting on maximal survival-curve separation.

---

## Chapter 12 - Unsupervised Learning (pp. 497-552)

### PCA in full (section 12.2)
- First principal component: the normalized linear combination Z_1 = sum_j phi_j1 X_j (eq. 12.1) of maximum variance, loadings constrained to sum of squares 1 (eq. 12.3); subsequent components maximize variance subject to orthogonality with all previous ones. Loading vectors are the eigenvectors of X^T X; at most min(n-1, p) components exist.
- Dual interpretation (section 12.2.2): the first M components are also the best M-dimensional approximation to the data in squared distance - x_ij approx sum_m z_im phi_jm (eq. 12.5), the solution of the rank-M least squares problem (eq. 12.6). Variance maximization and reconstruction-error minimization are the same procedure (eq. 11 in the chapter, 12.11).
- PVE (eq. 12.10) equals 1 - RSS/TSS of that approximation: the R^2 of the reconstruction. USArrests: PC1 explains 62.0%, PC2 24.7%, together about 87%.
- Scaling is a modeling decision (section 12.2.4): unscaled, the first PC of USArrests is almost entirely Assault (variance 6,945 vs 19 for Murder) purely because of units. Default: scale each variable to standard deviation 1, unless variables share a meaningful common unit.
- Loadings and scores are unique only up to sign flip. Choosing the number of components by scree-plot elbow is admitted by the book to be ad hoc with no objective rule - EXCEPT in supervised use (PCR), where the count is a tuning parameter chosen by CV.
- IMPLEMENTATION: GSE feature blocks measured in mixed units (yards, EPA, seconds, percentages) must be standardized before any PCA or PCR layer, per the book's Assault example - otherwise the largest-unit feature silently becomes the model.

### Matrix completion (section 12.3, NEW in 2e)
- Missing entries are imputed by the rank-M factorization fit ONLY to observed entries: minimize sum over observed (i,j) of (x_ij - sum_m a_im b_jm)^2 (eq. 12.12). Solved by Algorithm 12.1 (Hard-Impute): initialize missing entries at column means, alternate between computing PCs of the completed matrix and refilling the missing entries from the factorization, until the observed-entry objective (eq. 12.14) stops decreasing. Each iteration decreases the objective; a global optimum is not guaranteed.
- Honest performance check: USArrests with 10% of entries deleted - imputed values correlate 0.63 (SD 0.11) with the truth, vs 0.79 for the unattainable complete-data gold standard. The method works and the book quantifies exactly how much it loses.
- Choosing M: hold out a few extra known entries and pick the M that recovers them best - the validation-set approach of Chapter 5 applied to imputation.
- The recommender reading: the Netflix matrix (480,189 customers x 17,770 movies, 99% missing) factors into user-clique strengths a_im and movie-genre strengths b_jm. The same factorization is a player-game matrix completion: sparse player-vs-opponent or player-vs-situation performance matrices are exactly this object.
- Caveat the book states: the method assumes missingness is random. Informative missingness (the scale that cannot weigh the heaviest patients) invalidates it.

### Clustering (section 12.4)
- K-means minimizes total within-cluster variation (eq. 12.15) with squared Euclidean W(C_k) (eq. 12.16), giving the objective (eq. 12.17). Algorithm 12.2 (random assignment, recompute centroids, reassign) decreases the objective at every step but finds only a LOCAL optimum - the book's six-restart example lands on three different optima with objectives 235.8 (best, found 4 of 6 times), 310.9, and 320.9. Multiple restarts and keeping the best objective is mandatory, not optional.
- Hierarchical clustering needs no pre-chosen K and returns a dendrogram. Reading rule the book stresses: similarity is read off the HEIGHT at which two observations' branches first fuse, never off horizontal proximity - a dendrogram has 2^{n-1} equivalent reorderings, so horizontal neighbors can be unrelated.
- TRANSFER: K-means restarts and dendrogram height-reading are the two most commonly botched basics in clustering work; both failure modes are named in the book with numbers.

---

## Chapter 13 - Multiple Testing (pp. 553-607, NEW in 2e)

### The problem (sections 13.1-13.2)
- Testing m hypotheses at per-test level alpha falsely rejects about alpha x m true nulls in expectation. At alpha = 0.01 and m = 10,000, that is about 100 false discoveries by construction. The book's stockbroker parable: emailing all 2^10 = 1,024 possible 10-day prediction sequences guarantees one client sees a perfect record from a forecaster with zero skill.
- TRANSFER: this is the formal statement of the sweep problem. Screening thousands of candidate signals, trends, and splits at face value manufactures discoveries at a known rate. A "found" trend with p = 0.002 drawn from a thousand tested splits is the coin that came up all tails.

### FWER and its controllers (section 13.3)
- FWER = Pr(V >= 1) (eq. 13.3), the probability of at least one false rejection. Under independence, FWER(alpha) = 1 - (1 - alpha)^m (eq. 13.5): at alpha = 0.05 and m = 100, FWER = 0.994 - at least one false positive is virtually guaranteed.
- Bonferroni: reject at alpha/m; valid under ANY dependence structure (union bound, eq. 13.6), but conservative - the true FWER is usually well below nominal, paid for in Type II errors.
- Holm's step-down procedure (Algorithm 13.1): order the p-values; L = min{ j : p_(j) > alpha/(m+1-j) } (eq. 13.7); reject everything below p_(L). Holm makes no independence assumptions and is uniformly more powerful than Bonferroni - it always rejects at least as many - "and so it should always be preferred." Fund example (5 managers): Bonferroni rejects 1, Holm rejects 2.
- Specialized controllers beat both where they apply: Tukey for all pairwise comparisons of means, Scheffe for arbitrary contrasts chosen after looking at the data (the Fund contrast example: an eye-catching p = 0.004 still fails Scheffe's threshold of 0.002 - data-suggested hypotheses pay full multiplicity price).
- The power collapse (section 13.3.3, Figure 13.5): with 90% of nulls true, FWER control at 0.05 yields power about 60% at m = 10 but below 20% at m = 500. FWER is the right standard only when m is small.

### FDR and Benjamini-Hochberg (section 13.4)
- When m is large, control the false discovery rate instead: FDR = E(V/R) (eq. 13.9), the expected proportion of rejections that are false. The FDP on any one dataset cannot be controlled; its expectation can.
- Benjamini-Hochberg (Algorithm 13.2): order the p-values; L = max{ j : p_(j) < q j / m } (eq. 13.10); reject all p_j <= p_(L). Guarantees FDR <= q under independence or mild dependence, regardless of how many nulls are true. Unlike Bonferroni's fixed alpha/m, the BH threshold is data-dependent - it cannot be known before seeing all m p-values.
- Fund data, all 2,000 managers: Bonferroni at FWER 0.3 rejects exactly 1 manager; BH at FDR 0.3 rejects 279 (expect at most about 84 of them to be luck); BH at FDR 0.1 rejects 146. Thirteen managers have raw p < 0.001 - raw thresholds would have declared far more, with no error accounting at all.
- q-values: the smallest FDR level at which a given hypothesis would be rejected; the FDR analogue of a p-value. There is no universal q threshold - the book makes it context-dependent (10% when follow-up is expensive, 30% when cheap).
- IMPLEMENTATION: BH at a stated q is the adoptable gate for GSE signal screening. It matches the operation exactly - thousands of candidate signals, exploratory intent, cheap follow-up (a signal can be re-tested next cycle), and a tolerable fraction of false leads. FWER control would strangle the screen (power under 20% at m = 500); raw p-value thresholds manufacture false signals at the rate alpha x m.

### Resampling p-values and FDR (section 13.5)
- When no theoretical null distribution exists, or its assumptions fail (small n, skewed data), permute: under H0 the labels are exchangeable, so B random permutations of the pooled data give the null distribution directly; p-value = fraction of permuted statistics at least as extreme as the observed (eq. 13.12, Algorithm 13.3; B = 10,000 in the examples).
- Khan data check: gene 11, theoretical p = 0.041 vs resampling p = 0.042 (agreement); gene 877, theoretical p = 0.571 vs resampling p = 0.673 - a single outlying observation skews the data and the theoretical null is simply wrong. The book's guidance: when the two disagree, trust the resampling result.
- Plug-in resampling FDR (Algorithm 13.4): FDR approx E(V)/R (eq. 13.13); E(V) is estimated by counting, across permutations where all nulls hold by construction, how many statistics exceed the rejection threshold. Pooled resampling p-values (eq. 13.14) fed into BH are exactly equivalent to the plug-in procedure. On the Khan genes the two FDR curves are nearly identical (rejecting the 500 smallest p-values corresponds to FDR about 17.7%).
- TRANSFER: GSE's test statistics (custom signal lifts, Brier deltas, deserve-to-win splits) are precisely the "unusual test statistic, no theoretical null" case the book names first. Permutation nulls are the book-backed default, not an improvisation.

---

## Honest scope note: what 2e adds over the 1st edition already in the library

The first edition (2013) is already ingested. Per the preface (p. viii), the second edition's delta is:

1. Chapter 10, Deep Learning - entirely new. For GSE its value is mostly disciplinary: the NYSE result (RNN beats linear AR by 0.01 R^2) and the Hitters result (a tuned neural net ties the lasso on small tabular data) are citable brakes on architecture-first proposals.
2. Chapter 11, Survival Analysis - entirely new, and the largest genuine capability gap it closes. GSE has censored outcomes everywhere (injury returns, streak survival, churn) and, before this read, no KM / log-rank / Cox machinery in the book stock with page cites. The partial likelihood and the time-dependent-covariate trap are directly implementable.
3. Chapter 13, Multiple Testing - entirely new. It converts the sweep-screening problem from folklore into procedure: Bonferroni and Holm for small confirmatory sets, Benjamini-Hochberg at a stated q for the large exploratory screen, permutation nulls for custom statistics.
4. Chapter 4 additions: naive Bayes (section 4.4.4) and generalized linear models including Poisson regression (section 4.6).
5. Chapter 8 addition: BART (section 8.2.4), which also posts the best test MSE in the book's own Boston benchmark (15.95).
6. Chapter 12 addition: matrix completion (section 12.3), with an honestly quantified imputation accuracy (0.63 correlation vs the 0.79 unattainable ceiling).

Everything else is the first edition's substance, in some chapters re-typeset with updated R labs (the book now uses the ISLR2 R package). The delta chapters are the reason this edition was worth acquiring; the carried-over chapters are the reference the rest of the library already cites.

## Three findings flagged as most GSE-relevant

1. Chapter 13 (Multiple Testing): the engine screens signals at a scale where raw p-values guarantee false discoveries at rate alpha x m. Benjamini-Hochberg at a stated q is a complete, book-cited promotion gate that did not exist in the library before this read.
2. Chapter 11 (Survival Analysis): Kaplan-Meier, the log-rank test, and the Cox partial likelihood give GSE its first book-backed machinery for censored outcomes, and the time-dependent covariate section names the exact future-information error the engine must audit for.
3. Chapter 5 with Chapter 6 (Resampling and Regularization): the k-fold bias-variance result (k = 5 or 10, shared folds) plus the lasso protocol (CV-chosen lambda, refit on all data, 1-SE parsimony rule) together specify how signal weights should be learned and compared - replacing hand-set, frozen likelihood ratios with a dated, reproducible procedure.
