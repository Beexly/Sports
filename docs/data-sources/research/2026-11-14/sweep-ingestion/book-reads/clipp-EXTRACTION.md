# Extraction Dossier: CLIPP - CausaL Impact of Offensive Linemen on Pass Plays

## Bibliographic identity

- Title: CLIPP: CausaL Impact of Offensive Linemen on Pass Plays
- Author: Ben Jenkins (per the Sloan SSAC 2025 page for Paper ID 20251476, which lists "Authors: Jenkins, Ben"; the paper's title page carries no author block. CORRECTION 2026-11-28, red-team verified: an earlier version of this dossier said "Benjamin Bohr" from the PDF's metadata Author field - that metadata is an Acrobat PDFMaker artifact and is NOT the author. Do not cite "Benjamin Bohr" for this paper.)
- Venue: Football Track, Paper ID 20251476 (an NFL Big Data Bowl paper-track submission format; the data used are the NFL player tracking data provided for the 2023 NFL Big Data Bowl, per Section 2)
- Source: PDF supplied by Garrett from a website-files CDN link, downloaded verbatim.
- Local files: links-2026-11-28/item02-clipp.pdf (1,249,275 bytes, 14 pages); text/item02-clipp.txt (425 lines, 23,605 characters).
- Structure: 1 Introduction; 2 Methods (causal framework, doubly robust estimation, features and feature engineering, play-level causal estimation, robustness and validation); 3 Play Examples; 4 Results; 5 Model Validation; 6 Limitations; 7 Conclusion; References (5 items).

## What the paper builds

A per-lineman, per-play causal metric. Treatment T is binary: whether an offensive lineman allowed a quarterback pressure, hit, or sack on the play. Outcome Y is binary: pass completion. The estimand is a conditional average treatment effect, CATE = E[Y | X = x, T = 1] minus E[Y | X = x, T = 0], over features X built from tracking data. The paper asserts the CATE is always negative, since allowing pressure, a hit, or a sack decreases completion probability.

Estimation is by a doubly robust (DR) estimator combining an outcome regression E[Y | X, T] with a propensity model P(T = 1 | X): the estimate stays consistent if either component model is correctly specified. The DR estimator's displayed formula did not survive text extraction (it is an image in the PDF), so the exact pseudo-outcome form used cannot be verified from the text layer.

Features are in three families: spatial metrics (lineman-defender distances, space available for the quarterback, proximity to other players), dynamic metrics (maximum acceleration of linemen, variance in their positions, relative movement directions of the offensive and defensive lines), and contextual metrics (down, distance, game situation).

The effect is computed for each lineman every tenth of a second from snap to pass and averaged to a play-level score. As printed, the play-level formula flips the sign convention of the CATE definition: CLIPP_play = E[Y | X = x, T = 0] minus E[Y | X = x, T = 1], computed when P(T = 1 | X) > 0.5, so a positive CLIPP means the lineman raised completion probability.

## Validation battery (Section 2, Robustness and Validation; Section 5)

- Covariate balance: after propensity weighting, standardized mean differences for all covariates fell below the 0.1 threshold, which the paper takes as well-balanced, comparable to a randomized experiment.
- Placebo tests: replacing T with a randomly generated treatment made the estimated causal effects statistically insignificant.
- Subsample validation: CATE estimates across temporal (week by week) and contextual (home versus away) subsamples deviated less than 5 percent from the overall mean effect.
- Sensitivity analysis: simulated omitted or partially observed confounders and altered treatment-definition thresholds moved CATE values by less than 3 percent.
- Calibration and ROC: calibration curves track the diagonal; the weighted ROC curve is used as a balance and positivity diagnostic (after weighting it sits near the diagonal, which the paper reads as the treated and untreated groups being alike).
- External validation: team offensive line rankings correlate with Pro Football Focus rankings at Spearman rank correlation 0.68. Largest discrepancies: CLIPP ranks Minnesota and Seattle higher than PFF and the New York Jets lower; the paper notes PFF grades all plays over the whole season.

## Results (Section 4 and play examples, Section 3)

- Player rankings: most of CLIPP's top ten guards, tackles, and centers were All-Pro or Pro Bowl selections; the paper reports that a same-features XGBoost model trained to predict pressure allowed ranks the All-Pros and Pro Bowlers much lower than CLIPP does. The actual ranked name lists are in figures and did not survive text extraction.
- Best offensive lines: Tampa Bay Buccaneers, San Francisco 49ers, Dallas Cowboys, Los Angeles Rams, Kansas City Chiefs. The paper says these lines contributed an average of 20 to 22 percent to the success of pass plays.
- Worst offensive lines: Carolina Panthers, Miami Dolphins, New York Jets, Jacksonville Jaguars, Houston Texans.
- Worked play 1 (Miami, failed blocks, pressure allowed): the line as a whole still had a positive CLIPP, with credit distributed to linemen who blocked their assignments and penalties to those who allowed pressure.
- Worked play 2 (Atlanta versus Philadelphia, heavy pressure and a sack): the Atlanta line collectively reduced the probability of a successful pass by 40 percent, a CLIPP of -0.4.
- Worked play 3 (great protection): Jimmy Garoppolo to Deebo Samuel for a 19-yard completion; the line produced a CLIPP of 0.8, read by the paper as contributing 80 percent to the successful pass.

## Limitations the paper states (Section 6)

- Ignorability: unobserved confounders such as player fatigue and defensive play-calling nuances may bias the estimates.
- Positivity: rare extreme situations (a lineman consistently performing under extreme conditions) can violate overlap.
- Feature engineering quality bounds precision.
- Play-by-play evaluation only: no temporal dynamics across a game or season.

## Transfers to GSE

- IMPLEMENTATION: GSE offensive line and pass-protection evaluation. CLIPP is a worked template for turning tracking data into a causal per-player pass-protection metric: binary treatment (pressure, hit, or sack allowed), completion outcome, doubly robust estimation, tenth-of-a-second resolution averaged to the play. It slots directly into the engine's OL-first reasoning track as a player-level input rather than a unit-level aggregate.
- IMPLEMENTATION: validation discipline for any causal player metric in the engine. The battery is the transferable part: post-weighting standardized mean differences below 0.1, placebo treatments that must come back null, subsample stability bounds (here under 5 percent), and a sensitivity budget (here under 3 percent). A GSE causal metric that cannot pass the same four checks should not ship.
- TRANSFER: the causal-versus-predictive ranking contrast. The paper's central empirical claim is that a strong predictive model (XGBoost on identical features) systematically undervalues the players that honors and the causal metric rank at the top, because predicting who allows pressure is not the same question as what allowing pressure does to the play. Any GSE player grade built from a predictive model inherits this gap.
- TRANSFER: sign and estimand hygiene. The paper defines CATE one way (treated minus untreated) and prints the play-level score the other way (untreated minus treated, gated on P(T = 1 | X) > 0.5). The lesson for engine work is to fix one sign convention and one conditioning rule per metric and state both wherever the number is published.

## Honest scope note

The paper is a competition-track paper and is thin where a journal paper would be thick: no sample sizes (plays, linemen, games) are reported anywhere in the text; no confidence intervals or standard errors are given for any CATE, ranking, or the 20 to 22 percent team contribution figure; the machine learning models used for the outcome and propensity components are never named; and the headline ranked lists of players exist only inside figures, so they cannot be checked from the text. The claim that the CATE "is always negative" is asserted as a matter of definition rather than estimated. The doubly robust formula and the play-level gating condition (P(T = 1 | X) > 0.5) are stated without justification of the gate. None of this undermines the design, which is sound and directly reusable, but every number in the paper should be treated as an un-replicated point estimate.
