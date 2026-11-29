# Extraction Dossier: Beating the Bookies with Their Own Numbers - and How the Online Sports Betting Market Is Rigged

## Bibliographic identity (fingerprinted from the PDF itself)

- Title: Beating the bookies with their own numbers - and how the online sports betting market is rigged.
- Authors: Lisandro Kaunitz (University of Tokyo / Progress Technologies), Shenjun Zhong (Monash University), Javier Kreiner (CargoX, Sao Paulo). Kaunitz and Kreiner are corresponding authors.
- Version: arXiv:1710.02824v2 (written August 2017). Code, data and models public at github.com/Lisandro79/BeatTheBookie.
- Local files: links-2026-11-28/e3/arxiv-1710.02824v2.pdf (982,154 bytes, 30 pages); text/e3-arxiv-1710.02824v2.txt (63,876 chars). Read entire: abstract, methods, all results, discussion, Table 1, all figure captions; the tail is the reference list.

## The strategy (no forecasting model at all)

The paper never tries to out-predict bookmakers. It uses the bookmakers' own aggregate odds as the probability estimate and bets only where one bookmaker's price deviates above fair value.

- Consensus probability: pcons = 1 / mean(odds across bookmakers) for each outcome (home, draw, away), computed when at least 3 bookmakers quote the outcome (up to 32 bookmakers).
- Calibration of the consensus: on 479,440 football games from 818 leagues (closing odds, January 2005 to June 2015, 32 named bookmakers), regressing realised outcome frequency on consensus probability gives R squared of 0.999 (home), 0.995 (draw), 0.998 (away), with slopes 1.003, 1.081, 1.012 and intercepts -0.034, -0.057, -0.037. So the true probability is approximately pcons minus alpha, where alpha (0.034 home, 0.057 draw, 0.037 away) is the average bookmaker margin embedded in the consensus.
- Bet rule: bet a fixed stake whenever max odds offered across bookmakers exceed 1 / (pcons - 0.05). The single alpha of 0.05 was chosen by sweeping alpha from 0.01 to 0.1; 0.06 was equally profitable but 0.05 gave twice as many bets.

## Results (all numbers as printed)

- Closing-odds simulation, 2005 to 2015: 56,435 bets, accuracy 44.4 percent, return +3.5 percent, profit $98,865 at a flat $50 stake. Bootstrap against a random-bet strategy (2,000 resamples, same bet count and outcome mix): random strategy averaged -3.32 percent return (mean loss $93,563, SD $17,778). The strategy's return sits 10.82 standard deviations above the random mean; probability of matching it by chance is below 1 in a billion.
- Minute-to-minute odds simulation (odds captured 5 hours to 1 hour before kickoff), 31,074 games, September 2015 to February 2016: 6,994 bets, accuracy 47.6 percent, return +9.9 percent, profit $34,932 at $50 stakes; 4.80 SD above the random strategy (which returned +0.2 percent); chance probability below 1 in a million.
- Paper trading (dashboard-checked real availability), March to April 2016: 407 bets, accuracy 44.4 percent (44.5 in Table 1), return +5.5 percent, profit $1,128.50. About 30 percent of dashboard-flagged odds had already moved at the bookmaker by the time of checking; randomly discarding 30 percent of bets in simulation left the strategy profitable.
- Real-money betting, April to September 2016: 265 bets, accuracy 47.2 percent, return +8.5 percent, profit $957.50. Paper plus real combined: 672 bets, +6.2 percent, $2,086 profit; only 1.34 SD above the random benchmark (p = 0.089), which the authors attribute to the small bet count (a human operator missed most flagged opportunities).
- Expected versus realised accuracy check: predicted accuracy from the consensus formula was 45.9 percent against 44.4 realised (closing odds) and 46.5 against 47.6 (live odds); the random strategy matched at 38.9 and 37.7 expected versus 38.9 and 38.4 realised. The consensus is a calibrated probability, not just a ranking.

## The rigging finding

Within a few months of real-money betting, bookmakers began restricting the authors' accounts: stake limits (documented examples: William Hill limiting a 5,000 yen bet to 2,428.33 yen; Interwetten maximum $11.11; Sportingbet $1.25; Betway $10.45), manual inspection of wagers, and outright refusals. One bookmaker (DOXXbet) closed with 90 euros of the authors' money unwithdrawable. The paper's conclusion: the market inefficiency is real but is compensated by discriminatory restriction of winning clients, a practice the authors argue would be illegal bait advertising in other industries.

## Honest scope notes

- The edge lives entirely in cross-bookmaker price dispersion against a consensus; it requires many accounts, fast execution, and fixed small stakes. It is a market-microstructure result about soccer 1X2 markets, not a forecasting result, and it does not transfer to a single-book or closing-line-only setting.
- The real-money sample is small (265 bets) and its statistical separation from chance is weak (p = 0.089); the strong evidence is the two large simulations.
- The alpha intercepts are estimated on the same historical window used for the closing-odds simulation; the live-odds and real-money runs are the genuinely out-of-sample parts.

## TRANSFER / IMPLEMENTATION

- TRANSFER (doctrine check): this is the cleanest published demonstration that the cross-book consensus is calibrated to within a small, estimable intercept. It supports GSE's market-as-one-small-input doctrine from the other side: the consensus already contains nearly all publicly available probability information, so a GSE model only earns its place where it demonstrably deviates from consensus and is right (the Hubacek decorrelation point, also in Walsh and Joshi).
- IMPLEMENTATION: the alpha-intercept regression (realised frequency on consensus probability, per outcome type) is a ready-made calibration audit for any market GSE consumes: fit slope and intercept per market, and treat a slope materially different from 1 or a large intercept as a named bias to correct, not noise.
- TRANSFER: the account-restriction record is the operational warning for any future GSE market-execution lane: published edges at retail books get stake-limited within months; capacity assumptions must price that in.
