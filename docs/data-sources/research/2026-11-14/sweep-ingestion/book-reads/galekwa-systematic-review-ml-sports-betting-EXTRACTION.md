# Extraction Dossier: A Systematic Review of Machine Learning in Sports Betting - Techniques, Challenges, and Future Directions

## Bibliographic identity (fingerprinted from the PDF itself)

- Title: A Systematic Review of Machine Learning in Sports Betting: Techniques, Challenges, and Future Directions.
- Authors: Rene Manasse Galekwa, Jean Marie Tshimula, Etienne Gael Tajeuna, Kyamakya Kyandoghere (University of Klagenfurt; University of Kinshasa; Universite de Sherbrooke; Universite du Quebec en Outaouais).
- Version: arXiv:2410.21484v1 [cs.LG], 28 Oct 2024. 63 pages, the bulk of it per-sport study tables and a very long reference list.
- Local files: links-2026-11-28/e3/arxiv-2410.21484v1.pdf (2,476,266 bytes, 63 pages); text/e3-arxiv-2410.21484v1.txt (392,422 chars). Read: abstract, introduction, full PRISMA method, the per-sport synthesis sections and study tables, challenges and future-directions sections, conclusion, and the reference corpus.

## Method and corpus

- PRISMA systematic review. Databases searched include IEEE Xplore, ScienceDirect and others; 350 records screened, 91 excluded at screening, with 219 articles retained after inclusion criteria (English language, ML applied to sports betting outcomes) for the qualitative synthesis.
- Organised around three research questions: RQ1, how ML algorithms can be leveraged to predict match outcomes and maximise profitability; RQ2, the challenges and limitations; RQ3, how ML can build adaptive betting portfolios managed like financial portfolios.
- Coverage by sport, each with its own summary table of studies, features, metrics and findings: soccer (the largest block, including the Chinese Super League work), basketball, tennis, cricket, horse racing, golf, and others. Model families recurring across sports: SVM, random forest, gradient boosting, neural networks, Bayesian methods, and ensembles.

## Findings worth keeping

- The review's consistent cross-sport pattern: published studies report accuracy improvements from ML over naive baselines, but profitability is reported far less often than accuracy, and where returns are reported they are usually in-sample or single-season. The review does not pool effect sizes; there is no meta-analytic estimate anywhere in it.
- Bookmaker-side uses get equal billing with bettor-side uses: dynamic odds setting, risk management, and fraud and match-fixing detection by anomaly detection over betting patterns (classifying matches as normal, caution, danger, or abnormal).
- The named open challenges: data quality and availability, real-time decision-making, inherent unpredictability, and transparency and fairness concerns.
- The future-directions agenda (RQ3) is the paper's most distinctive part: treat bets as assets in a portfolio, apply financial portfolio machinery (diversification, dynamic rebalancing, risk budgeting) to staking, and integrate multimodal data (including social media sentiment) into adaptive models. It is a research programme statement, not a demonstrated result.
- The reference list itself is a usable census of the ML-and-betting literature through 2024, including the Hubacek line of work, Constantinou and Fenton on arbitrage and odds biases, and Wheatcroft on overreaction in soccer odds.

## Honest scope notes

- This is a narrative systematic review: no risk-of-bias scoring of included studies, no pooled numbers, and several summary claims are asserted at the level of the abstract rather than demonstrated from the tables. Treat every study-level claim as a pointer to the original paper, not as a verified result.
- The writing is uneven and some passages are generic (industry growth, ethics) with no evidentiary content.
- Nothing in it is about calibration as a selection criterion, walk-forward discipline, or market-firewalled evaluation; the accuracy-centric framing that Walsh and Joshi argue against is the framing this review inherits from its corpus.

## TRANSFER / IMPLEMENTATION

- TRANSFER: use as the field map and citation census for the ML-in-betting literature, and as the source of the RQ3 portfolio framing (bets as assets, staking as portfolio management) for GSE's bankroll and DFS portfolio documents. Do not cite it for any quantitative claim; cite the underlying studies (several of which, including Hubacek and Constantinou, are already in tonight's corpus).
- IMPLEMENTATION: none direct. Its challenge list (data quality, real-time decisions, unpredictability, transparency) matches GSE's known gaps but adds no method for closing them.
