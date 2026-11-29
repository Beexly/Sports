# Extraction Dossier: Framing Causal Questions in Sports Analytics - Crossing in Soccer (Alam, Moodie, Wu, Swartz)

## Bibliographic identity

- Authors: Alam, Moodie, Wu, Swartz (as printed on the arXiv page).
- Title: "Framing Causal Questions in Sports Analytics: A Case Study of Crossing in Soccer."
- Venue: arXiv:2505.11841v1 [stat.AP], 17 May 2025. License CC BY-NC-SA 4.0.
- Type: tutorial / case study. It re-analyzes Wu et al. 2021 with an explicit estimand-first framing.
- Source read: the full arXiv HTML text (v1).

## Scope note

A short paper whose entire value is one discipline: name the estimand before touching the estimator. It demonstrates, on one soccer question, that the ATE and the ATT are different questions with different matched samples and materially different answers, and that published sports work has mislabeled ATT-type estimates as ATE. For GSE, which constantly asks both "what does this signal do everywhere" and "what does it do where it actually fires," this is the cleanest citable statement of why those must be estimated separately.

## Data and design

- Team: Shandong Taishan Luneng, 2017 Chinese Super League, 30 matches.
- 2,225 crossing opportunities: 692 crosses attempted, 1,533 no cross.
- Outcome: whether a shot resulted from the play.
- Estimands: ATE (crossing applied to all plays), ATT (plays where crossing was actually attempted), ATNT (plays where it was not).
- Propensity score: logistic regression. The authors cite Alam et al. 2019 for the finding that a simple logistic propensity model often beats complex models on covariate balance.
- Matching: R Matching package (Sekhon), 1:1 nearest neighbor WITH replacement, ties retained, no caliper. The matched design differs by estimand: ATE uses symmetric two-direction matching; ATT matches treated units to controls only.
- Standard errors: Abadie-Imbens and bootstrap (1,000 resamples) both reported.

## Balance evidence

Pre-matching standardized mean differences (percent): endline distance 102.33, box off-def ratio 90.87, space controlled 75.51, nearest defender 70.06, nearest teammate 66.98, ten-minute warning 13.90, score differential 8.13. Crossing situations are radically different from non-crossing situations before adjustment; any raw comparison is meaningless.

Post-matching, all SMDs fall under 10 percent for both estimands. Matched sample sizes (with replacement): ATE 3,589 per group; ATT 1,486 per group.

## Results

- ATE = 0.016. Crossing adds 1.6 percentage points to shot probability averaged over all plays. Abadie-Imbens SE 0.045; bootstrap SE 0.026. Under the Abadie-Imbens SE this is not statistically significant, and the dossier states that plainly: the ATE is a small point estimate with uncertainty that includes zero under the more conservative variance.
- ATT = 0.050. On plays where crossing was actually chosen, crossing adds 5.0 percentage points. Abadie-Imbens SE 0.034; bootstrap SE 0.034.
- Interpretation the paper defends: players select into crossing in favorable situations, so the effect where the tactic is chosen (ATT) exceeds the effect of imposing it everywhere (ATE). Tactic questions ("should we cross when we cross") are usually ATT questions; deployable-to-everyone interventions ("should everyone cross more") are ATE questions. The paper flags that Dona and Swartz and Wu et al. labeled ATT-type estimates as "ATE."

## What transfers to GSE

- IMPLEMENTATION (estimand registry): every GSE causal question gets a named estimand before estimation: ATE for rule/policy changes applied league-wide, ATT for evaluating decisions where they are actually taken (fourth-down attempts, blitz calls, timeout usage), ATNT for expansion questions ("what if teams that never do X started doing X"). The crossing paper is the worked proof that the three numbers differ and that the matched samples must be built differently for each.
- TRANSFER (method defaults): simple logistic propensity scores as the default (complexity must beat it on balance, not on fit), matching with replacement and ties retained, balance reported as SMDs with a 10 percent threshold, and dual variance reporting (Abadie-Imbens plus bootstrap) with the conservative one governing the claim.
- TRANSFER (labeling audit): published effect numbers GSE ingests from the literature should be re-checked for the ATE/ATT mislabeling this paper documents; an ingested "ATE" that is actually an ATT will overstate any league-wide projection built on it.

## Honest limits

- Single team, single league, single season; the effect sizes are not portable to other competitions.
- No-interference is assumed even though crossing decisions are tactically interdependent across plays; the authors flag this.
- Residual confounding remains possible: one covariate sits near the 10 percent SMD line after matching.
- The bootstrap is known to be invalid for nearest-neighbor matching with replacement (Abadie-Imbens 2008); the paper reports it anyway alongside the AI variance, which is why this dossier treats the AI SE as governing.
- The ATE is not significant under the Abadie-Imbens SE. Anyone citing "crossing adds 1.6 points" without that caveat is overstating the paper.
