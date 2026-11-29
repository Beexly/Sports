# Extraction Dossier: Seeking Order in Football Match Complexity (Liu et al.)

## Bibliographic identity

- Authors: Liu, Wang, Huang, Gomez-Ruano, Martin Buldu, Zhou (full given names as printed in the article; affiliations in the source PDF).
- Title: "Seeking order in football match complexity: from causal identification to strategic optimization."
- Venue: Complex and Intelligent Systems (Springer), Article in Press.
- DOI: 10.1007/s40747-026-02511-0.
- Received 26 May 2026; accepted 31 August 2026. License CC BY 4.0.
- Source read: the complete uploaded PDF supplied by Garrett (22 pages, complete through references and affiliations). This is the same work as the ResearchGate copy in the link batch (publication 416500655); the dossier uses the uploaded file as its source and the ResearchGate copy was not needed.
- Code: https://github.com/MeloLiuxy/Seeking-Order-in-Football-Match-Complexity (an anonymized review repository is also cited in the paper).

## Scope note

Soccer (association football), not American football. The transfer value to GSE is methodological: this is the most complete published pipeline in the batch for moving from observational event data to defensible causal claims about spatial team-shape variables, and then to constrained counterfactual strategy optimization. Every stage has an explicit identification argument and a stability gate, which is exactly the discipline GSE's signal evaluation needs.

## What the work does

Data: StatsBomb event data, all 380 matches of LaLiga 2023/2024. Three event scenarios are analyzed separately: passing-and-receiving sequences, carrying, and shots. 37,249 eligible observations total (16,579 passing-and-receiving, 11,970 carrying, 8,700 shots).

Spatial structure: within each scenario, events are clustered with K-means at K=3 spatial clusters. Cluster quality: silhouette 0.308 (pass/receive), 0.353 (carry), 0.376 (shot); ARI 0.977, 0.975, 0.741 respectively.

Team-shape KPIs (computed on the defensive team shape at event time): Adv_5 and Adv_10 (attackers minus defenders within 5 m and 10 m), Avg_1_Def / Avg_3_Def / Avg_5_Def (mean distance to the nearest 1, 3, and 5 defenders), DistToDefCentroid, Area_Def (convex hull area of the defensive shape), Spr_Def (defensive dispersion). Area_Def and Spr_Def are near-duplicates: Spearman rho = 0.95.

Causal design (the core of the paper):
- A DAG defines the adjustment set: context covariates (match period, match time, pre-event score state, home status, position of the player in possession) plus only temporally eligible attacking KPIs; mirrored counterparts of the treatment KPI D are excluded so the estimand is not contaminated by mechanical reflections of D itself.
- Single-KPI double machine learning: partially linear model, random forest nuisance models with 240 trees, 5-fold cross-fitting grouped by match (no match appears in two folds), nested 3-fold Platt calibration of the outcome probabilities inside the folds, HC3 standard errors, 2 percent two-sided trimming as the primary specification.
- Joint and interaction DML: 3 treatments plus their 3 pairwise interactions residualized jointly, so the paper can separate "this KPI matters" from "this KPI matters only together with that one."
- Benjamini-Hochberg FDR control within each scenario-stage-cluster family.
- Retention gate for a representative estimate: 95 percent CI excludes zero, qBH < 0.05, no severe overlap failure (severe defined as R2 of D on X at least 0.90 AND residual share Rres at most 0.25), at least 80 percent fold-direction consistency, at least 90 percent leave-one-team-out consistency (the retained representatives achieved 100 percent), and stability across trimming choices, undersampling, alternative learners, and placebos (selected placebo p-values 0.005 to 0.040).
- All 30 representative single-KPI estimates passed with CI excluding zero and qBH < 0.01.

Strategy optimization: for unsuccessful defensive events only, a constrained genetic algorithm (population 48, 60 generations, 2 elites, tournament size 3, seed 42) searches joint KPI adjustments under an L1 budget of at most 3 SD units, candidate values restricted to the training-fold 20th to 80th percentile range, and a 95 percent Mahalanobis support region so proposed shapes stay inside observed data. The strategy learner is HistGradientBoosting, evaluated out-of-sample with match-grouped splits. Total runtime about 7.06 hours on a laptop.

## Strongest results (all effects are average marginal effects per 1 SD of the KPI)

1. Nearest-defender distance is the most stable pass-stage effect. Single-KPI AMEs for Avg_1_Def: -0.137, -0.127, -0.106 across the three pass-stage clusters; joint-DML estimates -0.140, -0.163, -0.138. More space to the nearest defender at the pass lowers the modeled success probability of the attacking action in this defensive-perspective framing; the sign and stability across every gate is the point.
2. Receive stage has the largest joint effects: Adv_10 -0.235, Avg_5_Def +0.204, Area_Def +0.097 (Cluster 0, joint model). The receive moment is where defensive shape is most causally loaded.
3. Carry stage, Cluster 0: Adv_10 -0.134 single / -0.095 joint; Avg_3_Def -0.167 / -0.124; Area_Def +0.119 / +0.111. Joint estimation shrinks single-KPI effects materially, which is the paper's own demonstration that single-variable causal claims overstate.
4. Shot stage supports only one KPI per cluster: Spr_Def -0.039 / -0.034; Adv_5 -0.032 / -0.036; Avg_3_Def -0.057 / -0.072 (single / joint). Shot-stage effects are an order of magnitude smaller than pass/receive effects.
5. Model-estimated strategy gains (Joint delta P, the modeled probability improvement from the optimized joint adjustment): pass 0.246 / 0.139 / 0.136; receive 0.387 / 0.268 / 0.253 (largest); carry 0.229 / 0.279 / 0.155; shot 0.006 / 0.003 / 0.019 (near chance discrimination, exploratory only by the authors' own label).
6. Joint plans beat the best single-KPI adjustment for 82.61 percent / 82.62 percent / 76.80 percent of failed carry events and 72.30 to 77.50 percent of receive events. Coordinated multi-variable adjustment dominates one-lever adjustment in the model.

## What transfers to GSE

- IMPLEMENTATION (signal evaluation): the retention gate is a ready-made promotion standard for GSE signals: CI excludes zero, FDR q < 0.05 within family, an explicit overlap-failure definition, fold-direction consistency at least 80 percent, leave-one-team-out consistency at least 90 percent, and placebo survival. GSE's current signal promotion has no published gate of this completeness.
- IMPLEMENTATION (estimation): match-grouped cross-fitting (group = game, never split a game across folds) plus nested Platt calibration inside the DML folds is directly portable to NFL/NBA play-level effect estimation, where leakage across plays of the same game is the standard failure.
- TRANSFER (estimand hygiene): excluding mirrored counterparts of the treatment from the adjustment set is a general rule for spatial/shape features in any sport; mechanical reflections of the treatment variable silently destroy identification.
- TRANSFER (strategy layer): the constrained-optimization discipline (L1 budget in SD units, percentile-bounded candidates, Mahalanobis support region) is the correct shape for any GSE "what should change" output: recommendations that leave the support of observed data are not recommendations, they are extrapolations.
- TRANSFER (honesty standard): joint estimation shrinking single-KPI effects (carry Adv_10 from -0.134 to -0.095) is the quantitative argument for never shipping single-signal causal claims without a joint model.

## Honest limits (authors' own, plus dossier notes)

- The strategy quantities are model-based simulations, NOT validated policies. No team ran these adjustments; delta P is what the fitted model believes, nothing more.
- Event-time snapshots only; no continuous trajectories, so anything that develops between events is invisible.
- LaLiga only, one season. Unmeasured confounding (player ability, fatigue, intent) cannot be excluded, and the authors say so.
- Shot-stage strategy results are near chance and labeled exploratory by the authors; do not cite the shot-stage delta P values as findings.
- The KPI set is defensive-shape only; nothing here prices finishing skill, goalkeeper position, or set pieces.
