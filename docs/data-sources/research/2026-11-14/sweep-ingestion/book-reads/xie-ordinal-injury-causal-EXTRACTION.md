# Extraction Dossier: A Causal Inference Method for Athletic Injuries Based on Quantile Threshold Functions and Latent Gaussian DAG Models (Xie, Hao, Xie)

## Bibliographic identity

- Authors: Tao Xie (Kyungil University), Yaxian Hao (Shanxi Normal University), Fen Xie (City University of Hong Kong).
- Title: "A causal inference method for athletic injuries based on quantile threshold functions and latent Gaussian DAG models."
- Venue: Frontiers in Public Health, 2025 Sep 10; 13:1647200. DOI: 10.3389/fpubh.2025.1647200. PMCID PMC12457826, PMID 41000316. License CC BY.
- Received 15 June 2025; accepted 22 August 2025.
- Data: Kaggle injury-prediction dataset (Lovdal et al.), https://www.kaggle.com/datasets/shashwatwork/injury-prediction-for-competitive-runners
- Code: R, https://github.com/TaoXyjammy/OrdinalEffectsSport
- Source read: the full PMC HTML article text, including discussion, limitations, and references.

## Scope note

A methods paper aimed at a real gap in GSE's injury layer: most workload and readiness variables in sport are ordinal or are only meaningful as ordered levels (low / medium / high load), and standard causal machinery handles them badly. The paper builds a three-stage pipeline: discretize continuous variables into ordinal levels with a quantile threshold function, learn a causal DAG over the ordinal variables with a latent Gaussian model (OSEM), then compute ordinal causal effects (OCE) with do-operator interventions routed through the latent variables. The empirical content is runner injury data; the transferable content is the pipeline and one sharp substantive finding about where injury risk actually jumps.

## Method (Sections 2-3)

1. Quantile threshold function (QTF, Definition 1): fit a kernel density estimate (Gaussian kernel; bandwidth by Ripley's MASS criterion) for each continuous variable, then cut at quantiles into ordered levels. In the paper's implementation the cuts give three levels with probabilities 0.5 / 0.25 / 0.25 (low / medium / high). Definition 2 generalizes to n+1 levels. The authors validate the discretization with one-way ANOVA across the three groups (H0: equal means; alpha 0.05) and compare against equal-width, equal-frequency, and k-means binning in the supplement: equal-width gives lower F values and fails on outlier-heavy variables; equal-frequency can produce zero-variance groups on concentrated data; k-means gives large F but its boundaries are data-driven and randomly initialized, so level meanings drift between datasets. QTF's claim is fixed, distribution-defined boundaries with interpretable levels.
2. Latent Gaussian DAG (Section 3.2): each ordinal variable is a thresholded version of an unobserved Gaussian variable; the Gaussians follow a DAG. Structure is learned with the OSEM algorithm (Luo et al. 2021, JMLR): ordinal structural EM combining a multinomial probit link with structural EM search. The paper estimates the graph from 500 bootstrap samples (Monte Carlo K = 5, penalty lambda = 6) and reports the CPDAG, with edge frequencies from the bootstrap as a stability heatmap.
3. Ordinal causal effects (Section 3.3): a direct do-intervention on an ordinal variable is degenerate in this construction (there is no causal path between the ordinal nodes themselves), so interventions are defined on the latent Gaussian parent: shift Y_i into the band corresponding to ordinal level l-prime, and measure the change in probability that Y_o falls in the band for outcome level k. OCE_io(k, l to l-prime) = P[Y_o in band k | do(Y_i in band l-prime)] - P[Y_o in band k | do(Y_i in band l)], computed via Scauda et al.'s Proposition 5. OCE is anti-symmetric in the intervention levels.

## Data and results (Section 4)

Data: training logs of a Dutch middle- and long-distance running team (800 m to marathon), 2012-2019, 74 athletes (27 female, 47 male), 42,766 day-level samples. The analysis uses the single-day structure. Eleven variables: Sessions, Totalkm, Kmmiddle (km in zones 3-4), Kmhigh (zone 5 km), Kmsprinting, Strengthtraining (binary), PerceivedtrainingSuccess, Hoursalternative (cross-training hours), Perceivedexertion, Perceivedrecovery, Injury (outcome). Variables 1, 6, 11 are natively ordinal; the rest are QTF-discretized.

ANOVA validation: all eight discretized variables show significant three-group separation (p < 0.001), with F statistics from 19,913 (Kmsprinting) to 156,092 (Perceivedexertion). The abstract's "F > 52,000" claim holds for most but not all variables; Kmsprinting (19,913) and Kmhigh (77,658) bracket it. Means increase monotonically across levels 0, 1, 2 for every variable, as the construction intends.

Learned DAG (CPDAG): three variables point directly into Injury: Kmsprinting, Perceivedrecovery, Perceivedtrainingsuccess. Two indirect paths: Totalkm -> Sessions -> Perceivedrecovery -> Injury (volume raises frequency, frequency erodes perceived recovery, poor recovery raises injury risk), and Strengthtraining -> Perceivedtrainingsuccess -> Injury.

Ordinal causal effects:
- Kmsprinting -> Injury is the strongest direct effect examined. For uninjured athletes (Injury level "no injury"), raising sprint level 1 -> 2 gives OCE < 0 on the no-injury probability (injury probability rises); 1 -> 3 is worse still, with the largest absolute OCE of the three shifts. For already-injured athletes, 1 -> 2 and 1 -> 3 also raise injury probability, but the 2 -> 3 shift has OCE concentrated near a mean of about 0. The paper's substantive headline: the low-to-medium intensity jump is the dangerous transition; medium-to-high, after adaptation, adds little. Direct low-to-high jumps are the worst case.
- Kmsprinting -> Kmmiddle and Kmhigh: raising sprint level 1 -> 2 helps low-level athletes (positive OCE on their middle/high distance capacity) and hurts medium/high-level athletes (negative OCE); 2 -> 3 is approximately 0 for both. Sprint work is a developmental tool for weaker runners and a fatigue tax on stronger ones, at the first step only.
- Kmmiddle and Hoursalternative -> Injury: OCE approximately 0 at all level shifts. Moderate-intensity volume and cross-training hours are causally inert on injury in this graph, making them the safe load carriers.
- Strengthtraining shows the largest OCE fluctuation on Injury of any variable in Figure 7, operating mainly through the indirect path via Perceivedtrainingsuccess; the authors read it as high-variance: performance-enhancing but injury-relevant if intensity or progression is mismanaged.

## What transfers to GSE

- TRANSFER (injury layer structure): the learned graph is a usable prior shape for GSE's health layer: sprint/high-intensity load and the two perception variables (recovery, training success) as direct injury parents; total volume acting only indirectly through session frequency and perceived recovery; moderate volume and cross-training as safe load. GSE's injury signals are currently associative; this gives a causal ordering to test against NFL/NBA workload data.
- IMPLEMENTATION (ordinal pipeline): QTF discretization (fixed quantile cuts, 0.5/0.25/0.25) plus OSEM latent Gaussian DAG plus latent-routed OCE is a complete, code-available recipe for causal analysis over the ordinal features GSE already has (practice participation levels, snap-share bands, Hooper-index style readiness scores). The ANOVA check on the discretization is a cheap validity gate to copy.
- TRANSFER (load-progression rule): the low-to-medium transition carrying the risk, and direct low-to-high jumps being worst, is a concrete prior for return-to-play ramp evaluation: grade ramp plans by their largest single-step jump, not their endpoint.
- TRANSFER (perception variables): perceived recovery and perceived training success as direct causal parents of injury, not just correlates, supports treating athlete-reported readiness as a first-class input rather than a soft overlay, consistent with the Hooper-index material already in GSE's book stock.

## Honest limits

- Single-day subset only; the authors state this limits generalizability and name weekly time-series extension as future work. All dynamics (accumulation, lagged fatigue) are outside the design.
- Endurance runners only (74 athletes, one Dutch team). Sprinting in this dataset is distance-runner sprint work, not NFL/NBA sprint exposure; effect directions are hypotheses for GSE, not findings.
- The DAG is learned from data (CPDAG from 500 bootstraps), not specified from theory; edge direction within the Markov equivalence class is not fully identified, and the paper's causal language runs ahead of that in places.
- Single interventions only; joint interventions are named as future work. Latent Gaussian assumptions (thresholded Gaussians) are strong for skewed workload data.
- The ANOVA validation is partly circular: groups constructed to differ in distribution will differ in means; the F statistics validate separation, not causal content. The abstract's F > 52,000 summary also does not hold for every variable (Kmsprinting F = 19,913).
