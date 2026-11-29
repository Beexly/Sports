# Extraction Dossier: Transferring TMLE for Causal Inference into Sports Science (Dijkhuis and Blaauw)

## Bibliographic identity

- Authors: Dijkhuis and Blaauw (as printed; author given names in the journal version).
- Title: "Transfering Targeted Maximum Likelihood Estimation for Causal Inference into Sports Science" (the misspelling "Transfering" is in the published title).
- Venue: Entropy 2022, 24, 1060. DOI: 10.3390/e24081060. License CC BY 4.0.
- Length: 18 pages.
- Code and data: https://github.com/dijkhuist/Entropy-TMLE-Substitutions
- Source read: the full publisher PDF (Hanze research repository copy).

## Scope note

A methods-transfer paper: it walks the seven-step Causal Roadmap (Petersen and van der Laan) into a sports question and benchmarks TMLE against a plain GLM plug-in, first on simulated data with a known truth, then on real tracking data. The simulation result is the single most quotable number in this link batch for why estimator choice matters: under the paper's simulation, the GLM plug-in carries over 120 percent bias while TMLE is effectively unbiased, and the gap survives deliberate model misspecification.

## The case study

Question: does making a substitution in the previous 5-minute period (A) change the team's total distance covered in the next 5-minute period (Y)?

Confounders: W1 period index, W2 substitutes currently present, W3 substitution made in the current period. Outcome min-max normalized to [0, 1].

Data: SportsVU tracking, 302 Eredivisie matches 2018-2019 (18 teams; 2 matches excluded), second half only, N = 5,226 five-minute periods.

Estimators:
- GLM plug-in (parametric g-computation).
- TMLE with a continuous Super Learner ensemble (R packages tmle 1.5.0-1, SuperLearner 2.0-26).
- TMLEH: TMLE with a handpicked learner library (glm, glm.interaction, step, step.interaction, gam, randomForest, rpart).

## Results

Simulation (true ATE = 0.0646):
- Correct specification: GLM ATE 0.1442, bias 0.0797 = 123.50 percent of the true effect. TMLE 0.0647, bias 0.22 percent. TMLEH 0.0647, bias 0.17 percent.
- Misspecified (W3 dropped): GLM 0.1491, bias 131.00 percent. TMLE 0.0647, bias 0.22 percent. TMLEH 0.0646, bias 0.00 percent.

Observed data:
- Correct specification ATEs: GLM 0.0105 (95 percent CI -0.0007 to 0.0216); TMLE 0.0149 (0.0007 to 0.0290); TMLEH 0.0142 (-0.0021 to 0.0303).
- Misspecified: GLM 0.0193; TMLE 0.0245; TMLEH 0.0247.
- Correct-vs-misspecified swing: 84.7 percent for GLM, 65.0 percent for TMLE, 66.3 percent for TMLEH. On real data the omitted-confounder swing is large for every method, including TMLE. The paper makes this honesty point itself, and it matters: TMLE's simulation robustness does not make real-data estimates insensitive to which confounders are measured.
- Substantive conclusion: substitutes raise the team's total distance in the following period under every method and specification.

## What transfers to GSE

- IMPLEMENTATION (estimator standard): for GSE's causal evaluation of engine changes and in-game decisions, TMLE with a Super Learner library (including a handpicked library variant, TMLEH-style) is a defensible default, and this paper supplies the sports-domain precedent plus open code. The GLM plug-in's 123.50 percent simulation bias is the citation for retiring naive plug-in estimates.
- IMPLEMENTATION (validation protocol): benchmark any new estimator on a simulation with a known true effect before trusting it on real data, and report bias as a percentage of the true effect. The paper's two-stage structure (simulation truth first, observed data second) is the template.
- TRANSFER (confounder honesty): report the correct-vs-misspecified swing alongside every real-data estimate. A 65 percent swing under an omitted confounder is information, not embarrassment; hiding it is how causal claims rot.
- TRANSFER (roadmap discipline): the seven-step Causal Roadmap (question, model, estimand, estimation, inference, sensitivity, interpretation) as the required skeleton for GSE causal write-ups.

## Honest limits

- The no-unmeasured-confounding assumption is admittedly NOT satisfied in the observed data: home/away, score state, and opponent rank are unmeasured. The observed-data ATEs are therefore illustrative, not settled.
- Time dependence across periods is deliberately simplified away; periods within a match are treated as exchangeable units, which real match flow violates.
- One league, one tracking provider, one outcome (total distance). Distance is a workload proxy, not a performance outcome; nothing here says substitutions improve results, only subsequent running volume.
- The simulation's data-generating process is the authors' own; the GLM's catastrophic bias is partly a consequence of that chosen process. The direction of the lesson (flexible targeted estimation beats rigid plug-in) is standard, but the exact 123.50 percent figure is simulation-specific and should be cited as such.
