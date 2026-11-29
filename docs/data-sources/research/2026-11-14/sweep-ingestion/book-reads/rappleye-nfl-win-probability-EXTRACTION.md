# Extraction Dossier: Modeling Win Probability in NFL Games (Rappleye, Duke BS Thesis 2019)

## Bibliographic identity

- Title: Modeling Win Probability in NFL Games
- Author: Robert Rappleye
- Edition read: Bachelor of Science thesis, Department of Statistical Science, Duke University, May 2019. Committee: Sayan Mukherjee, Alan Gelfand, Amy Herring. Produced with the reed thesis class and R bookdown (the Preface is the template's stock text and carries no content).
- Source: Garrett-supplied copy from his Google Drive upload of 2026-11-29 (Drive filename Rappleye_Robert.pdf, byte size verified against the Drive listing).
- Local files: links-2026-11-28/Rappleye_Robert.pdf (492,272 bytes, 55 PDF pages); text/Rappleye_Robert.txt (85,394 characters, extracted in full and read end to end).
- Structure: Introduction, Literature Review, Ch. 1 Data, Ch. 2 Methodology, Ch. 3 Results, Ch. 4 Applications, Ch. 5 Discussion and Conclusion, Appendix A (component model specifications), References.

## Chapter map

- Literature Review (p. 3). Positions the work against Lock and Nettleton (2014), who model win probability directly, and Horowitz, Ventura and Yurko (2018), the nflscrapR model, which fits a GAM to expected points and derives win probability from a normal margin distribution.
- Ch. 1 Data (p. 7). Play-by-play from the NFL JSON API via nflscrapR, every play of the 2010 through 2017 NFL seasons, with the package's derived fields.
- Ch. 2 Methodology (p. 13). The simulation architecture, split by game situation: 2.1 kickoffs and point after attempts, 2.2 first and ten, 2.3 other scenarios, 2.4 reasoning.
- Ch. 3 Results (p. 23). Head-to-head scoring against the nflscrapR model and the Lock and Nettleton model on held-out data: Brier score and log loss overall, by quarter, and by down, plus a calibration check.
- Ch. 4 Applications (p. 29). Decision use of the win probability surface.
- Ch. 5 Discussion (p. 31) and Conclusion (p. 32).
- Appendix A (pp. 33-36). A.1 QB model, A.2 two point chart, A.3 clock stoppage GBM, A.4 downs outcome formulas, A.5 penalty/replay GBM, A.6 score GBMs, A.7 linear models for field position change given play outcome.

## Equations and methods

### The architecture: simulate the rest of the game, do not regress the final result (Ch. 2, pp. 13-22)

The thesis's central design decision is to refuse the standard approach. Lock and Nettleton regress game outcome on current state; Horowitz, Ventura and Yurko regress expected points and convert to a win probability through an assumed normal distribution for the final margin. Rappleye instead builds a generative model of the next play and Monte Carlo simulates the remainder of the game from the current state; win probability is the fraction of simulated futures the team wins. The component models are gradient boosting machines (Friedman's GBM, fitted with Ridgeway's R package gbm), one per sub-problem: the probability distribution over the outcome of the next play (score type, turnover, punt, field goal attempt, turnover on downs, safety, end of half), the probability the clock stops, the probability of a penalty or replay, the probability of each score type, and linear models for the change in field position given the play outcome. Separate component fits are maintained for distinct situations (kickoffs and PATs; first and ten; other downs), because the outcome distribution differs structurally by situation, and fourth down plays are fitted separately from other downs for the same reason. A quarterback adjustment model (Appendix A.1) shifts component probabilities by QB quality. Validation during development used leave-one-season-out style cross-validation (the text's LMRSO CV), and the GBM was chosen over a random forest because it performed better under that scheme. TRANSFER: GSE win probability. This is the same architectural family as the engine's stochastic-process line (the Michels dissertation's process models): a WP number that comes from simulated futures inherits the full state (score, clock, timeouts, field position) instead of compressing it into a regression, and every component is separately auditable and separately calibratable. It is also a standing cross-check on regression WP: where a simulated WP and a regression WP disagree, the disagreement localizes to a component model, which is a diagnosable object, whereas a regression coefficient is not.

### The headline result: simulation beats both regression baselines on held-out 2017 (Ch. 3, pp. 23-28)

Training used the 2010-2016 seasons (tuning on 2010-2015), and the reported scores are on the held-out 2017 season. Brier score: Rappleye 0.133, nflscrapR model 0.155, Lock and Nettleton 0.195. Log loss (the thesis defines it as the mean of ln(1 - distance) between prediction and outcome, so higher, that is less negative, is better): Rappleye -0.41, nflscrapR -0.465, Lock and Nettleton -0.563. The ordering is consistent across both proper scoring rules and is not close: the simulation model cuts the nflscrapR Brier score by about 14 percent and the Lock and Nettleton score by about 32 percent. IMPLEMENTATION: GSE evaluation protocol. Any GSE win probability claim should be required to beat the nflscrapR/nflfastR lineage baseline on a fully held-out season under both Brier and log loss before it is described as an improvement; this thesis fixes the historical reference numbers for the 2017 test season (0.155 Brier for the GAM lineage) that such a comparison needs.

### Performance by quarter and by down: where WP models earn and where they die (Ch. 3, Tables 3.3 and 3.4)

Brier score by quarter for the simulation model: 1st 0.183, 2nd 0.156, 3rd 0.112, 4th 0.081, overtime 0.255. The nflscrapR model by quarter: 0.220, 0.180, 0.133, 0.089, 0.305. Lock and Nettleton: 0.303, 0.229, 0.163, 0.097, 0.480. Two facts matter. First, the simulation advantage is largest early (1st quarter 0.183 vs 0.220), exactly where regression WP has the least state information and a generative model can still price the remaining game. Second, every model, including the winner, scores above 0.25 in overtime on 2017, worse than calling every overtime game a coin flip; the author flags this himself and notes the ceiling imposed by overtime games being near coin flips by construction. By down, the simulation model is flat (1st 0.133, 2nd 0.134, 3rd 0.133, 4th 0.129, kickoff 0.130), which the author reads as consistency of the situation-specific component fits. TRANSFER: GSE calibration reporting. Report WP accuracy by quarter as a standing diagnostic, and treat overtime as its own regime with an explicit coin-flip floor comparison; a single pooled Brier score hides both the early-game edge and the overtime failure.

### Calibration is checked, not assumed (Ch. 3, p. 25)

Predictions are grouped into twenty bins of five percentage points each; the mean realized outcome is plotted against the mean prediction per bin, and a perfectly calibrated model falls on the diagonal. The thesis treats this reliability check as part of the results, alongside the scoring rules. TRANSFER: GSE calibration discipline. This is the same binning audit the engine's calibration layer runs (and that CASI's PIT machinery formalizes); the thesis is a compact worked example of scoring rules plus reliability bins plus regime splits (quarter, down) as a three-part WP evaluation, suitable as a template for GSE model cards.

### Decision applications (Ch. 4, pp. 29-30; Appendix A.2)

Because the model simulates futures, decision questions are answered by simulating both branches: the win probability under going for it versus punting or kicking is a direct model output rather than a separate expected-points calculation, and Appendix A.2 derives a two point conversion chart from the same machinery. TRANSFER: GSE decision products. A simulation WP engine prices fourth down and two point decisions in win probability units natively; an EP regression engine must convert. If GSE ships decision content, the simulation route gives the number in the unit the decision is actually made in.

## Honest scope note

This is an undergraduate honors thesis, not a peer-reviewed paper, and it should be weighted accordingly. The evaluation rests on a single held-out season (2017) and data from 2010-2017, before the nflfastR era; the component GBMs are not individually calibrated, and the author is candid about the overtime failure. Its value to GSE is architectural and benchmark-setting: it demonstrates, with held-out numbers, that a play-level generative simulation beats the regression WP lineage the field defaulted to, and it fixes the comparison numbers and the evaluation template. It does not provide a production model, and none of its fitted components should be reused directly.
