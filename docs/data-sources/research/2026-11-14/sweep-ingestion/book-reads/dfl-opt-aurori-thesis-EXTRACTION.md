# Extraction Dossier: Aurori, DFL-Opt: A Daily Fantasy Lineup Optimizer (Montclair State MS Project, 2020)

## Bibliographic identity

- Title: DFL-Opt: A Daily Fantasy Lineup Optimizer.
- Author: Francis Aurori. A Master's Project submitted to the Department of Computer Science, Montclair State University, in partial fulfilment of the MS in Computer Science, May 2020 (approved 8 May 2020; advisor Dr. Vaibhav K. Anu; committee Dr. Aparna S. Varde and Dr. Dawei Li). Montclair State University Digital Commons, Theses, Dissertations and Culminating Projects 677, https://digitalcommons.montclair.edu/etd/677. Open access.
- Source: Garrett's Google Drive upload, links-2026-11-28/DFL-Opt-daily-fantasy-lineup-optimizer.pdf (996,346 bytes; PDF produced February 2022 from the repository copy). Text read: text/DFL-Opt-daily-fantasy-lineup-optimizer.txt (45,173 characters), read entire: abstract, Sections 1 to 7, user guide, evaluation tables 2 to 7, references.

## Section map

1. Introduction. The skill gap problem (in the first half of the 2015 MLB season, 91 percent of DFS payouts went to 1.3 percent of participants, citing McKinsey via Miller and Singer 2015) and the goal: a free, open source optimiser for casual players. Prior art named: Hunter, Vielma and Zaman's integer programming for NHL GPPs, and Pantuso's stochastic programming for European football team composition; the claimed gap is that no tool supported DraftKings Showdown Captain Mode.
2. Background. DraftKings NBA Showdown Captain Mode rules and scoring; contest types (50/50 double ups versus GPPs).
3. Implementation. Architecture, UML, and the lineup generation algorithm.
4. User Guide. CSV import from DraftKings, lineup count selection, export in DraftKings upload format.
5. Evaluation. Five live NBA Showdown contests, 24 February to 2 March 2020.
6. Future Work. Per player max exposure via integer programming, player news feed, Classic mode, player database.
7. Conclusion.

## Full depth extraction

### The format and the model (Secs. 2 and 3)

Showdown Captain Mode: 6 roster spots, 1 Captain plus 5 Utility, $50,000 cap, players drawn from a single game. The Captain costs 1.5 times his utility salary and scores 1.5 times his fantasy points. NBA scoring as tabulated in the thesis: 1 per point, 1.25 per assist (the prose in Sec. 2a says 1.25 per assist and 0.5 per rebound while Table 1 prints Rebound 1.25 and Assist 1.5; the table matches DraftKings' actual NBA scoring, the prose transposes them; flagged here, not harmonised), 2 per steal, 2 per block, 0.5 per made three, minus 0.5 per turnover, 1.5 per double double, 3 per triple double.

The optimisation trick is player duplication: with m players in the pool, build a set of 2m entries where entry i is player i as Captain and entry i+m is the same player as Utility, with salary and value scaled by 1.5 in the Captain copy. The linear program then maximises total value subject to five printed constraints: (1) total salary at most 50,000; (2) and (3) exactly six players selected, exactly one of them a Captain; (4) no player selected as both Captain and Utility; (5) players from at least two teams (implemented as no more than five players from one team). The solver generates up to 200 lineups (the user guide and architecture describe producing the best n lineups, with a max exposure percentage accepted as an input to the solver call, though per player exposure control is listed as future work in Sec. 6, an internal tension in the document). Inputs are the standard DraftKings contest CSV export, which the user can edit in the GUI; outputs are lineups ranked best first and exportable in DraftKings multi lineup upload format. Implementation classes: Player, DraftKingsSolver, CsvHelper, Constants, Main.

Critical scope fact: DFL-Opt contains NO projection model of its own. The "value" it maximises is the fantasy point figure carried in the DraftKings CSV (the platform's own projection or points field). The tool is purely an optimiser over supplied values; all predictive content is outsourced to the input file.

### Live evaluation (Sec. 5)

Ten DFL-Opt lineups were entered in each of five real DraftKings NBA Showdown contests (Quarter Jukebox, $1.5K to $2K prize pools) between 24 February and 2 March 2020; the sample stops there because COVID-19 suspended the NBA season on 11 March 2020. Best placed DFL-Opt lineup per contest (thesis Table 2):

- Timberwolves vs Mavericks, 24 Feb: projected 295.7, actual 228.38, winner 231.88; placed 274 of 8,225 (97th percentile).
- 76ers vs Cavaliers, 26 Feb: projected 226.3, actual 159.75, winner 228.63; placed 3,079 of 7,134 (57th percentile). The Captain was injured in the first quarter.
- Knicks vs 76ers, 27 Feb: projected 241.48, actual 276.38, winner 290.38; placed 138 of 7,134 (98th percentile). Actual beat projection because a player ruled out had in fact played.
- Bulls vs Knicks, 29 Feb: projected 242.55, actual 236.00, winner 250.38; placed 430 of 9,512 (95th percentile).
- Bucks vs Heat, 2 Mar: projected 273.25, actual 196.38, winner 222.25; placed 989 of 7,134 (86th percentile). A selected player was a late scratch.

The abstract's claim of top 95th percentile finishes in three of five contests matches the table (97th, 98th, 95th). Lineup overlap analysis (Tables 3 to 7): in four of five contests the DFL-Opt best lineup shared three utility players with the winning lineup, and in three of five it shared the Captain as well.

Two quantitative lessons fall out of Table 2. First, projection overshoot: in four of five contests the tool's projected total exceeded the actual by 6.55 to 76.88 points, the same optimiser selects on the error pattern seen in the NFL work dossiered tonight (fantasy2019), here with platform supplied values rather than a home built model. Second, availability risk dominates: the two bad finishes (57th and 86th percentile) were both caused by player availability events (a first quarter Captain injury and a late scratch), not by optimisation failure, and the thesis itself names injury and news handling as out of scope and first in future work.

TRANSFER: GSE Showdown construction. The player duplication encoding (2m entries, scaled Captain copies, a mutual exclusion constraint) is the clean standard formulation for Captain Mode solving and is directly reusable for any GSE single game slate solver.
IMPLEMENTATION: GSE availability gating. In this five contest live sample, availability events, not solver quality, decided the failures: a pre lock news and injury feed with hard exclusion of late scratches is worth more than any projection refinement in single game formats, where one zero in six slots is fatal and the Captain slot multiplies the damage by 1.5.
TRANSFER: GSE product design. The tool's premise is documented in its own introduction: optimisation software is the mechanism by which the 1.3 percent capture 91 percent of payouts, and a free optimiser is a levelling product. For GSE's paywall, the solver is the product, not an accessory to projections, which matches the Beal et al. ablation result dossiered tonight.

## Honest scope note

A master's project, not a peer reviewed paper: five contests, ten lineups each, best lineup reporting (the other nine lineups' finishes are not reported, so the per entry expectation is unknown and certainly worse than the best of ten figures suggest). No projection model is built or evaluated; the optimiser maximises whatever value column the input CSV carries. The evaluation is genuinely live, which the larger NFL studies tonight mostly are not, but the sample is too small to support the abstract's general effectiveness claim on its own.
