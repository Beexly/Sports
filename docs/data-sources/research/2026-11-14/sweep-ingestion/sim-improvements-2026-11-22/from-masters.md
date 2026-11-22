# Sim improvement candidates mined from the extracted masters

Date: 2026-11-22. Sources: EQUATIONS-MASTER.jsonl (940,102 rows) and SITUATIONAL-MASTER.jsonl (102,082 rows) in the extraction-mandate-2026-11-10 output. Every candidate below was read in an actual row of one of those files. Provenance gives the source id or book and page as recorded in the row so the row can be found again with a text search.

Themes: 1 = rush yards calibration and carry share. 2 = game script and score margin coupling. 3 = touchdown conservation. 4 = late swap and injury vacancy. 5 = calibration methodology. 6 = totals and spread distribution shape.

## 1. Marcel style empirical Bayes shrinkage on rushing rates

Idea: Weight each back's observed rushing rate by his carry volume before it enters the sim, so a back with 30 carries and a hot yards per carry figure gets pulled hard toward the team and league prior while a 200 carry back mostly keeps his own number. This is a direct attack on the plus 2 yard median bias, because the backs most likely to be over projected are small sample backs whose raw rate is noise inflated.
Themes: 1, 5.
Concrete form: shrinkage weight w = n / (n + K), shrunk rate = w times observed rate plus (1 - w) times prior. The source row uses K = 180 for short yardage pass EPA and K = 380 for deep pass EPA, with the tail form P(Y > k) = 1 - sum of Poisson terms. Fit one K for carries and one for yards per carry on 2026 play by play.
Provenance: EQUATIONS-MASTER, source_id EQ-MAT-0038-EQ-EAGER-MARCEL, title "Eager Split Short/Deep Pass EPA Marcel Empirical Bayes Shrinkage", source_file agy-verify/data/equations/equation_execution_registry.jsonl.
Assessment: DIRECT.

## 2. Negative binomial rushing counts from a Poisson Gamma mixture

Idea: Carry counts and rushing touchdown counts are overdispersed relative to Poisson because the underlying rate itself varies by game script and opponent. Mixing the Poisson rate with a Gamma distribution produces the negative binomial, which widens the count distribution without moving its center in the wrong direction.
Themes: 1, 3.
Concrete form: if y given omega is Poisson(omega) and omega is Gamma(alpha, beta), the marginal distribution of y is negative binomial with parameters alpha and beta (p = beta / (1 + beta)). Use it for per player carry totals and team rushing TD totals in place of plain Poisson draws.
Provenance: EQUATIONS-MASTER, book "Bayesian Data Analysis3", Gelman et al, 2013, page 145, section "7 Continuous mixture models".
Assessment: DIRECT.

## 3. Dirichlet multinomial posterior for carry and target shares, with vacancy renormalization

Idea: Treat backfield shares as a probability vector with a Dirichlet prior built from prior carries, update with recent carries, and draw the share vector from the posterior each simulated world instead of fixing point shares. When the lead back is ruled OUT, remove his component and renormalize the posterior over the remaining backs, which reallocates his usage with honest uncertainty instead of a single deterministic bump.
Themes: 4, 1.
Concrete form: likelihood p(D given theta) = product of theta_c raised to N_c (row equation 4.150), theta on the simplex (4.151), prior Dir(theta given alpha) proportional to product of theta_k^(alpha_k - 1) (4.152). Posterior alpha equals prior alpha plus observed counts.
Provenance: EQUATIONS-MASTER, Murphy 2022 "Probabilistic Machine Learning: An Introduction", page 168, section 4.6.3 "The Dirichlet-multinomial model", source_file Murphy-2022-ProbabilisticMachineLearningIntroduction.pdf (reassembly lane).
Assessment: DIRECT.

## 4. Split the vacancy answer: shares are sticky, touchdown rate is noise

Idea: When a star goes OUT, move his share almost fully to the next men, because share is a stable player property, but move his touchdown expectation only partially and with wide variance, because TD rate is mostly noise. The row quantifies this for receiver target share with an intraclass correlation near 0.62 and states the contrast plainly: target share is sticky while TD rate is noisy.
Themes: 4, 3.
Concrete form: ICC = sigma_WR^2 / (sigma_WR^2 + sigma_game^2) approx 0.62. Apply the same variance decomposition to RB carry share and RB TD rate on 2026 data, then set the vacancy transfer coefficient for shares near the ICC and shrink the TD transfer toward the team TD rate.
Provenance: EQUATIONS-MASTER, source_id EQ-W8BOOK-048-EQ-EAGER-WR-TARGET-SHARE-ICC, title "Football Analytics with Python and R: Learning Data Science Through the Lens of Sports" (Eager), source_file lane-a-equations/genuine-candidates.jsonl.
Assessment: ADAPT (the ICC is measured for WR target share; the RB carry and TD versions must be measured, not assumed).

## 5. Drive outcome multinomial as the touchdown conservation anchor

Idea: Price each drive as a multinomial over TD, FG, safety, opponent safety, opponent FG, opponent TD, the same outcome set the expected points formula prices. Team TD expectation is then the sum over drives by construction, and player anytime TD probabilities must be normalized to that team total, which makes TD conservation a structural property instead of an audit after the fact.
Themes: 3.
Concrete form: EP(s) = 7*P(TD) + 3*P(FG) + 2*P(Safety) - 2*P(Opp_Safety) - 3*P(Opp_FG) - 7*P(Opp_TD). The P(TD) term, accumulated over drives, is the team TD budget that player splits divide.
Provenance: EQUATIONS-MASTER, source_id EQ-W8BOOK-142-EQ-YURKO-MULTINOMIAL-EP, title "Ron Yurko (CMU), Intro to Sports Analytics Research (nflWAR, Expected Points, WP and Multilevel Tracking Models)", source_file lane-a-equations/genuine-candidates.jsonl.
Assessment: DIRECT.

## 6. Dixon Coles tau correction on team touchdown counts

Idea: Independent Poisson team scores understate the dependence at low counts, which distorts both totals and spreads exactly where most NFL games land. The Dixon Coles tau factor rescales the joint probability of the low scoring cells (0-0, 1-0, 0-1, 1-1 in goal sports) by a fitted rho. Adapted to football, apply tau to the joint distribution of the two teams' TD counts.
Themes: 6, 3.
Concrete form: P_DC(X=x, Y=y) = tau_{lambda_1, lambda_2, rho}(x, y) * Pois(x given lambda_1) * Pois(y given lambda_2), with tau(0,0) = 1 - lambda_1 * lambda_2 * rho as printed in the row.
Provenance: EQUATIONS-MASTER, source_id EQ-W8BOOK-050-EQ-EGIDI-DIXON-COLES-TAU, title "Predictive Modelling for Football Analytics (Chapman and Hall/CRC, footBayes and Bivariate/Copula Score Models)" (Egidi), source_file lane-a-equations/genuine-candidates.jsonl.
Assessment: ADAPT (built for soccer goals; the TD count translation and rho fit are GSE work).

## 7. Bivariate Poisson with a shared component for the two teams' scoring

Idea: The two teams in a game share pace, weather, officiating and game script, so their scoring is not independent. The bivariate Poisson builds that in with a third shared rate lambda_3: each team's count is its own Poisson plus the shared Poisson. This couples spread and total at the source instead of bolting a correlation on afterward.
Themes: 6.
Concrete form: P(X=x, Y=y) = e^{-(lambda_1 + lambda_2 + lambda_3)} * sum over k of lambda_1^(x-k) lambda_2^(y-k) lambda_3^k / ((x-k)! (y-k)! k!), as printed in the row. Fit lambda_3 on 2026 team TD and FG counts.
Provenance: EQUATIONS-MASTER, source_id OpenAlex:W2172229041, title "Analysis of sports data by using bivariate Poisson models (Karlis and Ntzoufras 2003)", source_file agy-verify/brain/feeds/2026-10-25/sunday_45_corpus_and_equations_feed.jsonl.
Assessment: ADAPT.

## 8. Report the Murphy decomposition of Brier every cycle, not just the headline

Idea: A falling Brier score can mean better calibration or just sharper guessing, and the fix differs. The Murphy decomposition splits Brier into Reliability minus Resolution plus Uncertainty, computed walk forward. Gating cycles on the Reliability term alone would tell the crew whether the rush yards work is actually calibrating or only sharpening.
Themes: 5.
Concrete form: Brier_decomp = Reliability - Resolution + Uncertainty = (1/N) sum_k n_k (p_k - o_bar_k)^2 - (1/N) sum_k n_k (o_bar_k - o_bar)^2 + o_bar(1 - o_bar), exactly as printed in the row.
Provenance: EQUATIONS-MASTER, source_id EQ-W8BOOK-124-EQ-WALK-FORWARD-BRIER, title "yestoi/sports-harness, Backtesting Harness and Walk-Forward Validation for Sports Models", source_file lane-a-equations/genuine-candidates.jsonl.
Assessment: DIRECT (reporting change only; no sim math changes).

## 9. Weekly drifting team strength, copula coupling, and a logit blend with the market

Idea: One dense row bundles three pieces the sim can use together: team strength as a state that drifts week to week (theta_t = F theta_{t-1} + eta_t), a copula joining the two teams' strength distributions, and a disciplined calibration blend p_cal = sigma(alpha + beta * logit(p_mkt) + Delta_L2) that anchors the sim probability to the market probability with two fitted parameters instead of an ad hoc average.
Themes: 5, 6.
Concrete form: the three equations above, quoted from the row. The state drift replaces fixed weekly ratings; the logit blend is a post sim calibration layer fitted walk forward.
Provenance: EQUATIONS-MASTER, source_id ARXIV:2504.08747, title "arXiv:2504.08747v1, GridMind: A Multi-Agent NLP Framework for Unified, Cross-Modal NFL Data Insights", source_file agy-verify/brain/feeds/2026-10-28-quad-engine-crosswalk.jsonl.
Assessment: ADAPT.

## 10. Condition play calling on an explicit win probability state vector

Idea: Game script coupling needs a state, and the row names it: win probability as a function of quarter, clock, score difference, down, yards to go, yard line and timeouts. Inside each simulated world, compute this state per drive and let the run pass mix, pace and aggression be functions of it, so a team up 17 in the fourth quarter and a team down 17 actually call different games.
Themes: 2.
Concrete form: WP(s_t) = P(Home_Win given qtr, clock, score_diff, down, ydstogo, yardline_100, timeouts), quoted from the row. Fit run probability as a function of WP and score_diff on 2026 play by play, in neutral and non neutral script bands.
Provenance: EQUATIONS-MASTER, source_id EQ-W8BOOK-132-EQ-IMCLAB-WP-STATE, title "imclab/SportsDataAnalytics, Play-by-Play Event Sequence Mining and Win Probability Curves", source_file lane-a-equations/genuine-candidates.jsonl.
Assessment: DIRECT.

## 11. Coach decision value layer for fourth downs inside sim worlds

Idea: Coaches differ in fourth down aggression, and that changes drive outcomes, totals and late game scripts. The row prices a coach decision as the gap between the optimal action value and the realized action, using conversion probability and the win probability of the success and failure branches. In the sim this becomes a per coach aggression parameter; in the reasoning layer it is a coach versus coach situational read.
Themes: 2.
Concrete form: V*(s_t) = max over a in {Go, FG, Punt} of p_conv(s_t, a) * WP(s_{t+1} conv) + (1 - p_conv(s_t, a)) * WP(s_{t+1} fail), and Delta WP_coach = V*(s_t) - WP(s_t, a_realized), quoted from the row.
Provenance: EQUATIONS-MASTER, crosswalk row filed under title "arXiv:1807.09236, Empirical Bayes shrinkage of Bradley-Terry-Luce MLEs", source_file agy-verify/brain/feeds/2026-10-28-quad-engine-crosswalk.jsonl.
Assessment: CONTEXT for tonight (reasoning layer and coach tendencies), ADAPT later for in sim fourth down logic.

## 12. Conformal residual layer on margins and totals, gated before adoption

Idea: A situational master row proposes, with unusual specificity, a residual quantile forest layer on trailing margin and total residuals at lags of 4, 8 and 16 games, team specific and league pooled, adopted only if the trailing 50 game residual autocorrelation is significant and a 2024 to 2025 backtest keeps coverage within 2 points of nominal while cutting interval width at least 15 percent against the EnbPI baseline. That is a ready made acceptance test for distribution width on totals and spreads.
Themes: 5, 6.
Concrete form: the proposal and its gates as quoted in the summary above; the underlying paper is sequential predictive conformal inference (SPCI).
Provenance: SITUATIONAL-MASTER, lane situational-from-mind, doc arxiv-program/research/2026-09-21/arxiv-deep/1642-sequential-predictive-conformal-inference-spci.md, corpus_file knowledge_u/mind_u_00.jsonl, row_index 1039.
Assessment: ADAPT.

## Gaps and exclusions, stated plainly

Recency weighting (theme 5): EWMA rows exist in the masters (for example Shumway and Stoffer, Time Series Analysis and Its Applications, page 146, in EQUATIONS-MASTER), but the sim already adopted EWMA recency weighting in Cycle 12, so it is not listed as an improvement.
Already in the engine: rows sourced from the Beexly/Sports repo itself (temperature scaling, equal mass ECE, zero inflated Skellam in packages/prediction-engine) were read and excluded, since re proposing shipped code helps no one.
Thin extractions: the James Stein positive part shrinkage row (EQUATIONS-MASTER, source_id EQ-THM_20261106_00621, "GSE + GSI + OpenAI.docx, Theorem 6") was captured as a title only, with no usable formula text, so it was not built into a candidate. Candidate 1 covers the same ground with a fully captured formula.
Situational master yield: most football rows there are pre 1950 coaching texts with no quantitative content for the sim. The quantitative situational yield was the conformal proposal in candidate 12; the rest of the situational value for themes 2 and 4 came from equation rows with sports provenance, as cited.
