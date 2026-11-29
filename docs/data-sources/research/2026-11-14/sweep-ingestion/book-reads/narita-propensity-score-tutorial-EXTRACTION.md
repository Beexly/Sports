# Extraction Dossier: Causal Inference with Observational Data - A Tutorial on Propensity Score Analysis (Narita, Tena, Detotto)

## Bibliographic identity

- Authors: K. Narita, J. D. Tena, C. Detotto (as printed; Tena and Detotto are the Serie A succession literature's authors, building on Detotto, Paolini and Tena 2018).
- Title: "Causal inference with observational data: A tutorial on propensity score analysis."
- Venue: The Leadership Quarterly (2023), article 101678. DOI: 10.1016/j.leaqua.2023.101678. License CC BY 4.0.
- Length: 16 printed pages.
- Data: Mendeley Data, https://data.mendeley.com/datasets/xgkp4rkyf6
- Source read: the full publisher PDF (University of Liverpool repository copy; the PDF's journal ID string S1048984323000048 matches the supplied URL).

## Scope note

A tutorial with a deliberate methodological stance: propensity score WEIGHTING (PSW) over matching, with the doubly robust variant as the recommended default, taught through a complete sports case (Serie A managerial succession). It is the batch's best single teaching document for propensity methods, and its case study doubles as evidence on a question GSE cares about: whether mid-season head coach changes actually help, and whether the replacement's profile matters more than the change itself.

## The tutorial's positions

- PSW (Imbens 2000): weight by the inverse probability of the treatment actually received, inside a weighted regression. Advantage over matching: all observations are retained; matching discards non-matched units and changes the estimand silently.
- Doubly robust PSW: include the confounders in the outcome regression as well as in the weights (Funk et al. 2011). This is the paper's recommended specification because weighting alone is sensitive to propensity model misspecification (Freedman and Berk 2008 is the cited warning).
- Identification: strong ignorability, i.e. unconfoundedness plus overlap (their eqs. 2-3).
- The four PSA steps: (1) specify the propensity model, (2) match or weight, (3) balance checks via standardized bias (SMD) and t-tests, (4) estimate ATE or ATT.
- Validity threats reviewed: history, maturation, operationalization, generalizability.
- Non-binary treatments: multinomial propensity scores; generalized propensity score for continuous treatments (Hirano and Imbens 2004); covariate balancing propensity score (Fong, Hazlett, Imai).
- Literature census: of 4,330 abstracts in top management journals 2015-2022, only 11 papers (0.25 percent) referred to PSA; full-text search found 25 more. Only about 6 PSW examples exist in that literature; the tutorial reviews them (Shi et al. CEO-CFO language-style matching; Schmidt and Pohler HPWS with continuous-treatment CBPS; Luo et al. internet activism and donation speed; Devarakonda and Reuer partner controls; Love et al. CEO reputation with multinomial GPS; Zheng et al. political ties and sell-offs).

## The tutorial case: Serie A managerial succession

Data: Serie A 2004/2005 to 2017/2018. 10,640 observations (5,320 matches). Treatment: involuntary within-season head coach change before the match (New coach). Voluntary departures (15 cases) are excluded. Treated cases: 157 managerial successions, out of 10,344 match observations in the dismissal analysis sample (about 1.5 percent). Outcomes: average points over the next 5 matches, next 10 matches, and the rest of the season.

Dismissal propensity (stepwise logistic, Table 2): probability of a managerial change rises with a lost last match (coefficient 1.424, p < 0.01), cumulative negative surprise (-0.253 per unit of surprise measure, p < 0.01, signed so worse-than-expected results raise dismissal risk), more days between matches (0.062, p < 0.01), relegation-zone status (0.393, p < 0.05), and Europa League elimination (1.309, p < 0.1); it falls with points over the last four matches (-0.800, p < 0.01). Clubs fire coaches after bad runs and bad surprises, on longer breaks, and near the drop zone: textbook selection into treatment, which is why naive before/after comparisons of coaching changes are worthless.

Balance: mean absolute SMD across covariates 0.796 raw, 0.312 after weighting, 0.127 after weighting within common support (6,218 of 10,187 controls retained in common support; treated 157 throughout).

Results:
- OLS on the same data suggests weak evidence of DETRIMENTAL effects of managerial change. The doubly robust PSW estimates (Table 4) reverse the sign: replacement of a head coach has, on average, a positive impact on subsequent performance, with the positive effect statistically significant at the 5 percent level once a longer run of post-treatment matches is considered (the 5-match window is the weakest). The OLS-vs-PSW sign flip is the tutorial's central demonstration of why the method matters.
- Attribute decomposition (model 5): what changes between the dismissed and the new manager matters separately. New manager finished his playing career at the club (Last club as a player): +0.523 (p < 0.05), +0.665 (p < 0.01), +0.529 (p < 0.01) across the 5-match, 10-match, and rest-of-season windows. Former defender/goalkeeper: +0.164 (p < 0.1), +0.242 (p < 0.01), +0.186 (p < 0.05). Former vice coach (internal promotion): -0.454 (p < 0.01) in the 5-match window, fading to -0.170 and -0.210 (not significant) later. Former player in Serie A: -0.365 (p < 0.01), -0.204 (p < 0.1), -0.193 (p < 0.05). Experience measures, experience abroad, Italian nationality, and active-in-Serie-A-last-season: not significant.
- Multi-treatment extension (Section 4.3): managers clustered by Partitioning Around Medoids on the characteristic variables; a replacement is "dissimilar" if the new manager falls in a different cluster. Of 157 changes, 112 are dissimilar and 45 similar. A nested logit produces the three treatment probabilities (no change, similar change, dissimilar change). Balance between similar and dissimilar changes: mean absolute SMD 0.217 raw, 0.026 weighted.
- Three-treatment results (Table 5): New coach alone: -0.084, +0.004, +0.060 (all not significant). Dissimilar new coach: +0.247 (p < 0.1) over 5 matches, +0.195 (p < 0.05) over 10 matches, +0.117 (not significant) over the rest of the season. Read together: a similar-profile replacement does nothing measurable; a dissimilar-profile replacement is where the short-run gain lives.

## What transfers to GSE

- IMPLEMENTATION (house method): doubly robust PSW as GSE's default for observational treatment questions with binary treatments (coach changes, scheme changes, lineup changes): inverse-probability weights plus confounders in the outcome model, balance reported as mean absolute SMD before/after (targets: under 0.13 weighted within common support, per this paper's achieved values), common-support restriction stated with the retained counts.
- TRANSFER (coaching-change prior): for GSE's coaching/situation layer, the defensible prior from this study is: mid-season change per se is worth little; a change to a dissimilar profile carries a short-run positive effect (about +0.20 to +0.25 points per match over the next 5-10 matches in Serie A terms), and internal promotion (the vice-coach route) carries a short-run negative. Transfer the structure, not the Serie A point values.
- TRANSFER (treatment decomposition): when a treatment is a bundle (a new coach is a bundle of attribute changes), decompose it into attribute deltas and estimate those; the bundle's average effect concealed every significant effect in this paper.
- TRANSFER (multi-valued treatments): the nested-logit plus PAM-clustering recipe is a working template for GSE treatments with more than two levels (for example no change / internal change / external change, or punt / field goal / go).

## Honest limits

- All causal readings require no unmeasured confounders; the authors state this first among their limitations. Panel structure is not fully used (no fixed effects), and they flag the fixed-effects PSA literature (Arkhangelsky and Imbens 2018; Imai and Kim 2019) as the open extension.
- The empirical example is explicitly didactic; 157 treated cases is thin, and several headline attribute effects rest on few successions.
- Serie A soccer, 2004-2018. The dismissal process and the replacement pool are league-specific; the structural lessons transfer, the coefficients do not.
- The exact Table 4 ATE point estimates for the binary New coach effect are reported in the paper's Table 4; this dossier relies on the paper's own Discussion characterization (positive on average, significant at 5 percent over longer windows) rather than transcribing the two-column table layout, which does not survive text extraction cleanly. The Table 5 three-treatment coefficients above are transcribed from the extracted table and are exact as printed.
