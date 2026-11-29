# Extraction Dossier: Optimizing the Expected Maximum of Two Linear Functions Defined on a Multivariate Gaussian Distribution

## Bibliographic identity (fingerprinted from the PDF itself)

- Title: Optimizing the expected maximum of two linear functions defined on a multivariate Gaussian distribution.
- Authors: David Bergman and Carlos Cardonha (University of Connecticut), Jason Imbrogno (University of North Alabama), Leonardo Lozano (University of Cincinnati).
- Version: arXiv:2112.07002v1 [math.OC], 13 Dec 2021. 29 pages.
- Local files: links-2026-11-28/e3/arxiv-2112.07002v1.pdf (580,599 bytes, 29 pages); text/e3-arxiv-2112.07002v1.txt (135,056 chars). Read entire: abstract, problem definition, both featured applications, the DFS section and results in full, the makespan theorems, conclusion, and the appendix result tables.

## The problem and the closed form

Choose two subsets (two lineups, two machine schedules) over items whose values are jointly Gaussian with arbitrary correlation, to maximise (or minimise) the expected value of the better of the two subset sums. Because each subset sum is Gaussian, the objective has the Nadarajah and Kotz / Clark closed form: with delta the difference of the two means and theta the standard deviation of the difference of the two sums, E[max] = E[Z1] Phi(delta/theta) + E[Z2] Phi(-delta/theta) + theta phi(delta/theta). The objective is therefore an explicit function of the two means, the two variances, and the covariance between the entries, and correlation is a decision variable through subset choice: negatively correlated entries raise theta and raise the expected maximum even at equal means.

## Results

- Complexity: the problem is NP-hard even with an unconstrained feasible set (reduction from minimum weighted cut). Exact solution needs the paper's cutting-plane algorithm, an extension of the integer L-shaped method with linearisation and discretisation of the normal cdf/pdf terms.
- Synthetic instances: the enhanced algorithm improved on the base approach on 96 of 100 knapsack-style instances, by 9.3 percent on average and up to 18.3 percent.
- Makespan application (two parallel machines, uncorrelated Gaussian processing times): the stochastic problem is proved equivalent to its deterministic counterpart (means as processing times), and one iteration of the algorithm delivers a 2.005-approximation. On 180 synthetic instances the algorithm reached an average optimality gap of about 0.12 percent within a 10-minute limit, solving 98 of 180 to optimality.
- DFS application (the GSE-relevant part): DraftKings single-game Showdown contests, two entries per participant, 6 players per entry with one captain at 1.5x salary and 1.5x points, at least one player from each team. Player score means taken from FantasyData projections; variances and pairwise correlations estimated by a nearest-neighbour method on 2014 to 2017 data (for each player, the 50 same-position players with closest projected scores; for each pair, the 50 closest same-configuration pairs), with a PSD correction to the covariance matrix. Normality check: Shapiro-Wilk fails to reject normality for 76 percent of QBs (2016 to 2018) and for roughly half of all players projected at 10 or more points.
- DFS outcome: over 16 Showdown contests in the 2018 NFL season, the exact expected-maximum algorithm's two entries would have netted over $5,000 profit, while a benchmark heuristic (best expected-value entry, then a second entry differing by at least one player, again maximising expected value; the FantasyCruncher style) lost over $4,000 on the same contests and inputs.
- Worked example (Washington vs New Orleans, 8 Oct 2018): the algorithm's entries had expectations 104.74 and 102.74 and scored 65.55 and 140.80, the second winning the contest; the heuristic's entries had higher expectations (109.51 and 108.88) and scored 78.95 and 114.20. The two optimised entries deliberately land on opposite sides of their expectations: correlation is spent on making one entry boom, not on making both entries good.

## Honest scope notes

- The DFS test is 16 contests, one season, one contest format (two-entry Showdown), with projections bought from a vendor rather than produced by the method. It demonstrates the optimisation, not a projection edge.
- The Gaussian assumption is load-bearing and is weakest exactly where Showdown value concentrates (low-projection players with skewed, touchdown-driven distributions); the authors' own normality tests reject normality for about half of all players.
- Only two entries are handled. Extension to large entry counts (up to 150) is future work, and the objective for a portfolio of entries is not simply pairwise.

## TRANSFER / IMPLEMENTATION

- IMPLEMENTATION (direct, DFS lane): this is the formal statement of the rule GSE's DFS portfolio work needs: when the payout is top-heavy, optimise the expected maximum of the entry set under the full covariance matrix, never the sum of individual entry expectations. The heuristic that maximises each entry's expected score lost money on identical inputs; the joint optimiser made money. Any GSE multi-entry Showdown or GPP construction should use the closed-form expected-maximum objective for the two-entry case and treat it as the benchmark heuristic-beater for larger portfolios.
- IMPLEMENTATION: the nearest-neighbour variance/correlation estimator (50 closest same-position players by projected score; 50 closest pairs for correlations; PSD fix) is a complete, implementable recipe for building the player covariance matrix the objective needs, from historical data GSE already holds.
- TRANSFER: the makespan equivalence theorem is a useful negative result to keep in the library: for uncorrelated Gaussian components, the stochastic expected-maximum problem collapses to the deterministic one, so correlation is the entire game. Where GSE components are modelled as independent, expected-maximum optimisation adds nothing over mean optimisation.
