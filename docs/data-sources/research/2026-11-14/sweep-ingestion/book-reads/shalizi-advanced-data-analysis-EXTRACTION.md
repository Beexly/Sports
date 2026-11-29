# Extraction Dossier: Advanced Data Analysis from an Elementary Point of View (Shalizi)

## Bibliographic identity (fingerprinted from the PDF itself)

- Title: Advanced Data Analysis from an Elementary Point of View.
- Author: Cosma Rohilla Shalizi, Carnegie Mellon University (Statistics).
- Status: the author's own freely distributed draft of a book under contract to Cambridge University Press; the draft itself states that the latest version lives at stat.cmu.edu/~cshalizi/ADAfaEPoV/ and that a free next-to-final draft will remain there after publication. This copy is the full draft: 905 PDF pages, printed pagination running past p. 633 with online appendices; bibliography at p. 591, index at p. 615.
- Local files: links-2026-11-28/e3/ADAfaEPoV.pdf (17,750,177 bytes, 905 pages); text/e3-ADAfaEPoV.txt (2,386,225 chars). Read: front matter, reader's guide and organisation, complete table of contents, and the load-bearing chapters at depth (model evaluation, simulation, the bootstrap, causal inference part, time series, simulation-based inference); the remaining chapters are mapped below from the full text.

## What the book is

A complete graduate statistics course built from first principles at deliberately low mathematical overhead, with worked R examples throughout and exercises per chapter. Its organising conviction, stated in the reader's guide, is that statistics is the study of how to learn from data under uncertainty, and that every method must be justified by what it does when its assumptions fail, not only when they hold. It is the most methodologically honest general statistics text in the corpus.

## Chapter map (printed pagination)

- Part I, Regression and Its Generalizations (p. 17): 1 Regression Basics (19); 2 The Truth about Linear Regression (45), including optimal linear prediction, shifting distributions and omitted variables; 3 Model Evaluation (68); 4 Smoothing in Regression (95); 5 Simulation (125); 6 The Bootstrap (139); 7 Splines (169); 8 Additive Models (185); 9 Testing Regression Specifications (209); 10 Weighting and Variance (225); 11 Logistic Regression (256); 12 GLMs and GAMs (289); 13 Trees (296).
- Part II, Distributions and Latent Structure (p. 321): 14 Density Estimation (323); 15 Principal Components Analysis (348); 16 Factor Models (375); 17 Mixture Models (406); 18 Graphical Models (437).
- Part III, Causal Inference (p. 457): 19 Graphical Causal Models (459); 20 Identifying Causal Effects (467); 21 Estimating Causal Effects (489); 22 Discovering Causal Structure (501). The whole part is built inside the graphical (Pearl-style) framework, complementing the potential-outcomes treatment in the Hernan and Robins and Cunningham dossiers already in the corpus.
- Part IV, Dependent Data (p. 519): 23 Time Series (521); 24 Simulation-Based Inference (583). Then Bibliography (591), Index (615), Online Appendices (633).

## Load-bearing content for GSE

- Chapter 3, Model Evaluation: the book's treatment of in-sample optimism and cross-validation. K-fold cross-validation is presented with working R code, and with the warning GSE's gate needs in citable form: the cross-validation score of the selected model is still somewhat over-optimistic, because selection itself used the same data. Leave-one-out is derived as the k = n special case. This is the textbook backing for Wiring Order V2's rule that cross-validation estimates the error of the fitting algorithm, not of the fitted rule (the CASI Ch. 12.2 point), stated from the regression side.
- Chapters 5 and 24, Simulation and Simulation-Based Inference: the plug-in principle as an operating method. Fit a model, simulate from it, and read off the sampling behaviour of any statistic, including the parametric bootstrap (resampling from the fitted model rather than from the data). Chapter 24 closes the book with inference for models whose likelihoods cannot be written down but which can be simulated, which is the exact epistemic position of GSE's 10,000-world simulator: the simulator is the model, and this chapter is the doctrine for drawing calibrated conclusions from it.
- Chapter 6, The Bootstrap: the non-parametric bootstrap presented as treating the sample as a complete population, with the parametric variant distinguished carefully; pairs with the Efron and Tibshirani material still owed to the corpus (BCa and studentised intervals) as the accessible half of that shelf.
- Chapter 2's shifting-distributions material: regression coefficients move when the joint distribution moves, which is the formal version of the covariate-shift problem Walsh and Joshi screen for with KS tests; Shalizi gives the why, Walsh and Joshi give a procedure.
- Part III as a whole: a self-contained graphical-models causal inference course (identification, estimation, structure discovery) that cross-checks the Pearl Primer and Causality dossiers; where Pearl gives the calculus, Shalizi gives estimation practice and failure modes.

## Honest scope notes

- This is a draft, and it shows in places: TODO markers remain in the text (including one in the parametric bootstrap appendix material), some chapters are rougher than others, and the online appendices are uneven. Cite chapter and section, never a page-perfect claim.
- There is no sports content, no betting content, and nothing on calibration of probabilistic forecasts as such; its contribution is general method doctrine.
- The mathematical level is genuinely elementary by design; for theorem-grade statements the corpus's Casella and Berger and Wasserman dossiers govern.

## TRANSFER / IMPLEMENTATION

- IMPLEMENTATION: adopt Chapter 24's simulation-based inference framing as the stated doctrine for the pre-simulation reasoning engine's output checks: any statistic the engine reports (calibration slope, Brier decomposition, prop error) should be computable by simulating from the fitted model and comparing, which is the parametric bootstrap pattern.
- TRANSFER: Chapter 3's selection-optimism warning is the textbook citation for the Wiring Order V2 rule that no promotion decision may rest on the same cross-validation that selected the candidate.
- TRANSFER: Part III is the estimation-practice companion to the Pearl dossiers when a GSE causal claim needs an estimation route, not only an identification verdict.
