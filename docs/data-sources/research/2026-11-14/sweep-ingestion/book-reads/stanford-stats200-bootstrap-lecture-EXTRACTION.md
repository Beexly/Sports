LECTURE SLIDES - this dossier covers a university lecture slide deck on the bootstrap, not the Efron and Tibshirani book. It is a competent one-lecture treatment of bootstrap standard errors and three simple interval methods. It names the two refined interval methods (studentized, BCa) and explicitly declines to teach them. What the book still owes us is graded exactly at the end.

# Extraction Dossier: Stanford STATS 200 Lecture 19, The Bootstrap (SLIDES)

## Bibliographic identity

- Title: STATS 200: Introduction to Statistical Inference, Lecture 19: The Bootstrap (PDF metadata title).
- Institution: Stanford University (web.stanford.edu, class stats200). The course follows Rice, Mathematical Statistics and Data Analysis (the worked example is credited to "Rice Chapter 8" on the slides).
- Source: https://web.stanford.edu/class/stats200/Lecture19.pdf, downloaded 2026-11-29.
- Local files: links-2026-11-28/stanford-stats200-lecture19-bootstrap.pdf (302,434 bytes, 31 PDF pages); text/stanford-stats200-lecture19-bootstrap.txt (398 lines, 15,483 chars - sparse because the file is slides, much of it figures and displayed math).
- Relationship to the target book: the deck's one figure is credited on-slide to "Efron and Tibshirani, An Introduction to the Bootstrap, 1993" (the real-world / bootstrap-world diagram). The deck is a downstream teaching summary of that book's opening material, not the book.

## Completeness audit

Present in full: the complete 31-slide deck - bootstrap principle, parametric bootstrap, nonparametric bootstrap, the misspecified-MLE / sandwich comparison, and three confidence interval methods, with two complete R programs printed on slides.
Absent by design (a lecture, not a text): proofs, the jackknife, BCa and studentized interval construction (named only), bootstrap for regression, time series and dependent data, censored data, variance estimation for complex statistics, failure diagnostics, and any treatment of how large B must be beyond the examples using B = 100,000.

## The content, in order

- The bootstrap principle (Efron 1979): a simulation-based approach to the accuracy of estimates; "more of an idea underlying a collection of methods, rather than one single method." The plug-in principle: simulate new data from an estimate of the data distribution, exactly as one plugs an estimated Fisher information in for the true one.
- Worked example (Rice Ch. 8 data): counts of alpha particles emitted by Americium-241 in 10-second intervals, fit with a Poisson model. MLE lambda-hat = sample mean = 8.37. Asymptotic standard error sqrt(8.37/n) = 0.083.
- The parametric bootstrap, as an explicit algorithm: (1) fit the parametric model by an estimate theta-hat (say the MLE); (2) for i = 1..B, simulate n IID draws from f(x | theta-hat) and compute the statistic T-star on each; (3) return the empirical standard deviation of T-star. The printed R program (B = 100,000, rpois) returns 0.083, matching asymptotics.
- The nonparametric bootstrap: estimate the data distribution by the empirical distribution (mass 1/n at each observed value; its CDF is the empirical CDF Fn). Simulating from it is sampling with replacement. Same algorithm shape, no parametric model assumed. On the Poisson data it returns a standard error of 0.085 (printed R program using sample(X, size = n, replace = TRUE)).
- Misspecified models and the sandwich estimate (the deck's strongest section): fit Poisson to data that are not Poisson. The MLE is still the sample mean, but its true standard error is sigma / sqrt(n) with sigma the true standard deviation, while the plug-in Fisher information estimate sqrt(lambda-hat / n) = sqrt(mean / n) is wrong whenever mean and variance differ. The sandwich estimate separates the two pieces: for the Poisson score z(x, lambda) = x/lambda - 1 and z'(x, lambda) = -x/lambda^2, the sample variance of the scores is S^2 / mean^2 and the mean of z' is -1/mean, giving the sandwich standard error S / sqrt(n), which is correct. Simulated check on n = 100 draws from a Geometric(0.3): Fisher plug-in 0.14; sandwich 0.22; parametric bootstrap 0.14 (it inherits the misspecification and is wrong); nonparametric bootstrap 0.22 (correct). Stated moral: even when the statistic is motivated by a parametric model, the nonparametric bootstrap may be used to estimate its standard error to guard against model misspecification.
- Bootstrap confidence intervals, three methods: (1) the normal interval, theta-hat plus/minus z(alpha/2) times the bootstrap standard error, valid if theta-hat is approximately normal around theta; (2) the percentile interval, the alpha/2 and 1 - alpha/2 quantiles of the simulated theta-hat-star values; (3) the basic bootstrap interval, [2 theta-hat - theta-hat-star(1 - alpha/2), 2 theta-hat - theta-hat-star(alpha/2)], built by estimating the distribution of theta-hat - theta with the simulated distribution of theta-hat-star - theta-hat. Comparison results stated: if the bootstrap distribution is symmetric, basic and percentile coincide; if also normal, all three coincide; if the simulated values do not look normal, the normal interval should not be used. Rice is quoted preferring the basic interval and calling the percentile interval's rationale "somewhat obscure." The counter-arguments are given fairly: the basic interval corrects bias (the percentile interval "worsens" a biased estimate's bias), while the percentile interval is invariant under monotone reparametrization and the basic interval is not.
- Named but not taught: studentized bootstrap intervals and bias-corrected and accelerated (BCa) intervals, described only as having "theoretical and empirical support for having more accurate coverage," with the explicit slide: "We won't discuss these procedures in this class."

## GSE relevance

- TRANSFER (misspecification discipline): the Geometric(0.3) four-way comparison is the cleanest one-slide statement in the intake of a rule the engine needs: a parametric bootstrap validates the model you assumed, not the world; only the resampling version detects that the assumed family is wrong. Any GSE uncertainty figure produced by simulating from a fitted parametric family carries exactly this failure mode.
- TRANSFER (interval choice): the deck's comparison of normal, percentile and basic intervals, with the symmetry and normality conditions for their equivalence, is a usable checklist for the intervals the engine already reports; the percentile interval's transformation invariance matters for odds and ratio statistics, where the basic interval's bias correction matters more.
- Nothing here is sports content and nothing is IMPLEMENTATION-grade on its own; it is orientation material for the bootstrap shelf.

## What the Efron and Tibshirani book still owes us (the remaining gap)

The lecture covers, at slide depth, roughly the territory of the book's opening chapters on standard errors and simple intervals. Still owed by An Introduction to the Bootstrap (Efron and Tibshirani, 1993) itself:
- The BCa interval in full (bias-correction z0 and acceleration a, and how to compute them) and the bootstrap-t: the deck names both and teaches neither, and BCa is the interval the field actually uses.
- The ABC method, the jackknife and jackknife-after-bootstrap, and variance estimation for statistics that are not smooth functions of means.
- Bootstrap hypothesis testing and permutation connections, cross-validation and bootstrap estimates of prediction error (including the .632 estimator), and the iterated bootstrap.
- The hard cases the deck never touches: regression models, time series and other dependent data, censored data, finite-population and stratified sampling, and diagnostics for when the bootstrap fails (heavy tails, extremes, small samples).
- The book's worked datasets and numerical tables, which are the calibration material for judging whether a bootstrap is behaving.
Verdict: the lecture closes the "what is the bootstrap" question and gives the standard-error algorithms verbatim. It does not reduce the book's value for interval refinement and failure cases; the book stays on the needed list at undiminished priority for those chapters.
