# Extraction Dossier: Tackling Causality - Estimating Frame-Level Defensive Impact with Multi-Agent Transformers (Ben Jenkins, NESSIS 2025)

## Bibliographic identity

- Author: Ben Jenkins.
- Title: "Tackling Causality: Estimating Frame-Level Defensive Impact with Multi-Agent Transformers."
- Venue: NESSIS 2025 (New England Symposium on Statistics in Sports), nessis.org/nessis25.
- Format: 35-page conference slide deck (PDF). This dossier is built from the deck text; where a slide deck cannot carry a full methods paper's detail, the dossier says so rather than inventing it.
- Source read: the complete deck PDF text (all 35 pages).

## Scope note

The most directly GSE-relevant item in the batch. The question is the defensive attribution problem: box scores credit only the tackler, but tackles are produced by coordinated defenses. Jenkins builds a causal estimator of each defender's frame-level contribution, Expected Points Saved (EPS), on NFL tracking data, with explicit modeling of interference between defenders (the SUTVA violation that makes standard causal inference invalid in football), and validates it the way causal claims should be validated: synthetic ground truth, aggregation tests, sensitivity analysis, and placebos. GSE's defensive and IDP valuation has exactly this attribution hole.

## Problem framing (slides: The Fundamental Problem; The Defensive Attribution Problem; Limitations of ML Residuals)

- Traditional metrics credit only the tackler; coordinated contributions (lane-clogging, forcing the runner toward help) are invisible.
- The common ML-residual approach (predict EPA, attribute residuals to players) is rejected on four named grounds: (1) confounding: residuals capture unexplained variance, not causal effects, and may reflect favorable situations; (2) no counterfactual framework: residuals ask "what did we fail to predict," causality asks "what would happen without this player"; (3) interference contamination: residuals mix a player's skill with teammate effects, so coordination value is misattributed (the deck's example: Aaron Donald at +0.3 EPA residual could be Donald being elite or the offense already being disrupted by teammates; residuals cannot distinguish); (4) selection bias: different situations generate different residual patterns, so comparisons are apples-to-oranges.

## Data

- NFL player tracking: all 22 players at 10 Hz (x, y, velocity, acceleration, direction, orientation).
- The 2024 NFL Big Data Bowl tackling dataset: Weeks 1-9 of the 2022 season.

## Framework

- Treatment: binary indicator, did defender i make the tackle. Outcome: EPA (how much the offense benefited). Estimand: EPS = E[Y_0 | X] - E[Y_1 | X], expected points saved by the tackle, frame-level.
- Architecture: a multi-agent transformer processes all 22 players simultaneously; attention weights learn which players influence each other, capturing spatial relationships and temporal dynamics.
- Interference modeled explicitly in three types (backup slides give the forms):
  1. Coordination C_ij,t: distance decay x embedding similarity x relational features (example: LB and SS in the same zone moving in sync).
  2. Direct interference I_i,t: weighted sum of teammate actions x spatial decay (example: a defensive end forces the RB inside, making the LB's tackle easier).
  3. Substitution S_i,t: max teammate action x defender state (example: a safety compensates after a corner misses).
- Selection-bias defenses, layered: MMD balancing (match full distributions across treatment groups, RBF kernels at multiple bandwidths; deck example: tacklers average 3.2 yards from the ball carrier vs 8.7 for non-tacklers before balancing); adversarial training with gradient reversal (domain classifiers at 3 representation levels try to identify tacklers from features; the main network learns treatment-invariant features); representation equilibrium (similar situations must produce similar representations regardless of who tackled); doubly robust AIPW estimation on top (propensity model plus outcome model; consistent if either is right).

## Worked play examples

- Tackle behind the line (Saquon Barkley tackled by Jeffery Simmons, 6-yard loss): Simmons peak EPS 0.66 as primary contributor; Tart and Weaver hold consistent EPS of 0.25-0.35 for interior lane control that forced the play toward Simmons. The setup players carry roughly a third of a point of value that tackle counts give entirely to Simmons.
- Missed tackle (Russell Wilson to Javonte Williams, 9-yard gain after broken tackles): failed tacklers Jackson -0.15 EPS and Brooks -0.35 EPS; damage control from Barton +0.40 (best pursuit angle, prevented a larger gain) and Nwosu +0.05; cascading positioning costs on the extended play: Woolen -0.50, Coleman -0.60, Diggs -0.90. The framework prices failure and recovery on the same scale, frame by frame.

## Validation results

- Case study, Aaron Donald: 38 tackle opportunities with clear counterfactual distributions. Control mean EPA 0.289; treatment mean EPA 0.021; EPS 0.268 +/- 0.091, 95 percent CI [0.177, 0.360], p < 0.001, Cohen's d 0.93. Each Donald tackle prevents about 0.27 expected points.
- Team-level aggregation: mean individual EPS vs mean EPA for tacklers across all 32 teams, r = -0.64, p < 0.001, explaining 41 percent of variance in tackle-play outcomes. Individual causal estimates aggregate to real team outcomes.
- Interference evidence: 68 percent of plays show significant interference effects; mean interference magnitude 0.127 (p < 0.001); spatial decay from correlation 0.52 within 5 yards to 0.11 beyond 15 yards.
- Positional heterogeneity (p < 0.001 across positions, effect sizes 0.20-0.35): defensive backs' EPS distributions are centered below zero with wide spreads, because DB tackles occur after the offense has already gained advantage (the deck is explicit: negative EPS reflects tackle context, not performance quality, and DBs' most valuable work, coverage and prevention, is invisible to tackle metrics). Front seven: LBs centered at 0.05-0.15 EPS; nose tackles highest at about 0.20 EPS. Front-seven distributions are tighter.
- Synthetic validation (15,000 realistic plays with known ground truth): this framework RMSE 0.067, R2 0.84, ranking correlation rho 0.81; traditional ML RMSE 0.142, R2 0.52, rho 0.34. Interference recovery within 0.03 of ground truth; traditional methods overestimate individual effects by 0.089 EPS. Head-to-head: XGBoost predictive R2 0.78 vs the framework's 0.84, but XGBoost causal correlation only r = 0.34 vs 0.81. Conclusion slide: 0.084 EPS bias reduction vs independence assumptions.
- Propensity performance: AUC 0.83 training, 0.82 validation; after balancing, AUC falls to 0.62-0.64, which the deck correctly reads as success (groups become hard to distinguish). Calibration: cross-validation folds cluster tightly on the diagonal; validation shows slight overconfidence only at probability extremes.
- Sensitivity: Rosenbaum bounds Gamma = 2.1 (effects survive until an unobserved confounder more than doubles treatment odds); E-value 2.8 for the point estimate, 1.9 for the CI (a confounder would need 2.8x association with both treatment and outcome to explain the result away); placebo tests on outcomes tackles should not affect: mean 0.008 +/- 0.003, all p > 0.05.

## What transfers to GSE

- IMPLEMENTATION (defensive valuation): EPS as the target quantity for GSE's defensive/IDP layer: frame-level, counterfactual, interference-aware. The build order in the deck (tracking in, transformer over all 22, MMD plus adversarial balancing, AIPW head) is a concrete architecture GSE can adapt rather than a research direction.
- IMPLEMENTATION (validation battery): adopt the four-part causal validation as GSE's standard for any attribution model: synthetic ground-truth recovery with ranking correlation reported (rho 0.81 vs 0.34 is the headline metric), aggregation to team level (r = -0.64), Rosenbaum/E-value sensitivity, and placebo outcomes near zero. Predictive R2 alone is explicitly not validation for causal claims.
- TRANSFER (interpretation guardrail): DB EPS centered below zero is a context artifact, and the deck's own warning generalizes: any per-play attribution metric must be read against the distribution of situations the position faces, or GSE will systematically undervalue coverage players and overvalue front-seven finishers.
- TRANSFER (interference prior): 68 percent of plays with significant interference, decaying from 0.52 within 5 yards to 0.11 beyond 15, is a usable prior for how far credit-sharing should extend in any GSE defensive metric, and the three interference forms (coordination, direct, substitution) name the mechanisms.
- TRANSFER (residual ban): the four-count indictment of ML residuals is the citable basis for keeping residual-based player grades out of GSE's causal claims; residuals may rank predictions, they do not attribute value.

## Honest limits

- This is a slide deck, not a paper: architecture hyperparameters, training details, the exact play universe (which plays count as tackle opportunities), and per-position sample sizes are not in the text, and this dossier does not invent them. The full treatment GSE wants for replication requires the underlying paper or code, which the deck does not reference.
- Single season (2022, Weeks 1-9), acknowledged by the author; generalizability unproven.
- Binary treatment (tackle / no tackle) simplifies continuous defensive involvement; the author names this as a limitation. A defender who occupies two blockers without a tackle attempt is outside the treatment definition.
- Sensitivity is moderate, not strong: Gamma 2.1 and CI E-value 1.9 mean a real but not extreme unobserved confounder could still move the conclusions.
- The Aaron Donald case study is n = 38 plays; it validates the framework's behavior on a star, it is not a stable player rating.
