# Identification Note: Six ZIP archives, Drive Intake E4 (second Drive dump, 2026-11-29)

All six archives were downloaded via the Drive CLI with byte sizes verified exact against the tasking values, listed with unzip -l, extracted to a scratch directory and identified from their contents. None of the six contains a paper, a book or prose documentation of a method, except archive-5, which carries a README. Five are data bundles; one is a data plus code calibration package. All member files are CSV except archive-5 (README.md, one Python script, CSVs, one JSON). Files remain at links-2026-11-28/archive.zip through archive-5.zip.

## archive.zip (25,186 bytes) - Action Network public betting splits, 2026 NFL season

One file: public_betting_splits.csv (110,780 bytes uncompressed, 364 game rows plus header). Columns cover league, game id, start time, status, teams, winner, total bets, and for spread, moneyline and total: line, odds, bets percent, money percent, and money minus bets gap, plus precomputed sharp signal fields (sharpSignals side and gap per market, hasSharpSignal flag), source and scrape timestamp. Source column reads "Action Network public betting (consensus)"; scraped 2026-11-27 22:50 UTC. First row: NE at SEA, 2026-09-10, 292,189 total bets. This is a market microstructure dataset: public bet share versus money share by game, with the sharp signal already derived. Data only, no code, no documentation.

## archive-1.zip (243,791 bytes) - ESPN roster and player scrape

One file: espn_sports_data.csv (1,254,889 bytes uncompressed, 5,111 rows plus header). Row type "player": league, team, ESPN player id, name, jersey, position, unit, age, height, weight, date of birth, birth place, college, experience years, status, injured flag, headshot URL, source ESPN, scraped 2026-11-27 22:43 UTC. A point in time NFL roster and bio snapshot with injury status flags. Data only.

## archive-2.zip (226,489 bytes) - NFL analytics table export, 49 CSVs (the GSE style board bundle)

49 CSV files, 924,614 bytes uncompressed in total, all member timestamps 2026-11-23 06:01. The naming and column structure identify this as an export of computed NFL analytics tables for the 2026 season, organised by family:

- market: market-games.csv (161 game rows with closing line, a "deserved" line, the gap between them, realCover and snapCover results), market-teams.csv.
- scheme: scheme-teams.csv (32 team rows carrying offensive and defensive tendency JSON: pass rate over expected, early down pass rate, shotgun, motion, play action, screen and RPO rates, pace; defensive blitz rate, box counts; run gap EPA by hole and pass EPA by field zone; scheme twin similarity lists), scheme-traits.csv.
- sliding: sliding-games.csv (the largest file, 421,805 bytes) and sliding-top.csv.
- refs: refs-crews.csv, refhistory-refs.csv, refhistory-eras.csv, refs-types.csv.
- weather: forecast.csv (9 upcoming game rows with venue, temperature, feels like, wind, gust, precipitation probability and a similar games lookup: similar.n, similar.pts, similar.under, similar.line), plus weather team and game splits (coldest, snowiest, windiest, domeCold, hostsCold, qbs-best, qbs-worst, temp, wind, combo, sky).
- clock: clock-moments.csv, clock-teams.csv.
- loud (stadium crowd): loud-venues.csv, loud-ghosts.csv, loud-seasons.csv, loud-buckets.csv, loud-roofs.csv.
- paid (market value): paid-teams.csv, paid-quarterbacks.csv, paid-bargains.csv, paid-injured.csv, paid-waiting.csv.
- turf: turf-stadiums.csv, turf-surfaces.csv, turf-seasons.csv, turf-regions.csv, turf-positions.csv.
- standings: standings-rows.csv and five small standings derivatives.
- validation: validation-calib.csv (probability bins with n, mean predicted p and observed won rate; first bin n 4,284, p 0.018, won 0.021), validation-clock-pts.csv, validation-clock-trend.csv, validation-luck.csv, validation-market-quartiles.csv.

This is a finished analysis output bundle (inputs already digested into team, game and validation tables), not raw data and not code. Its validation-calib table is a genuine calibration record for whatever model produced the bundle.

## archive-3.zip (33,409 bytes) - Kalshi versus Polymarket price gaps, November 2026

One file: kalshi-polymarket-price-gaps-nov2026.csv (155,505 bytes uncompressed, 1,701 rows plus header). Columns: event, outcome, Kalshi yes price in cents, Polymarket yes price in cents, gap in cents, best venue, snapshot UTC (snapshot 2026-11-26 20:09 UTC). The events are mostly non sports (cabinet departures, awards, politics and culture markets). A cross venue prediction market arbitrage scan. Data only; tangential to GSE except as a prediction market pricing reference.

## archive-4.zip (10,039 bytes) - NFL 2026 odds and results, game level

One file: nfl_2026_odds.csv (40,945 bytes uncompressed, 162 game rows plus header). Per game: identifiers, date, week, teams, final scores, overtime flag, bookmaker count (21 in the sampled rows), open and close home win probabilities, close fair odds both sides, open and close home spread, close home cover probability, open and close totals, close over probability, moneyline winner, favourite and whether it won, ATS result and margin against close and open, total result and margin against close and open. A clean, analysis ready market truth table for the 2026 season to date: exactly the substrate needed for closing line value and calibration work. Data only.

## archive-5.zip (6,430 bytes) - VAKYR football probability calibration package (code plus data plus documentation)

Five files, member timestamps 2026-11-20:

- README.md (3,937 bytes): documentation for the VAKYR football (soccer) probability calibration dataset, also published on Hugging Face (huggingface.co/datasets/vakyr/vakyr-football-calibration), CC BY 4.0. VAKYR is a free site publishing pre match probabilities for 600 plus leagues. Every probability was frozen before kick off and settled on the 90 minute result. Period 2026-09-01 to 2026-11-18, 38,241 matches, markets 1X2, over 1.5, 2.5 and 3.5 goals, and BTTS.
- summary.json (1,067 bytes): per market Brier score, log loss, base rate and climatology Brier. Headline values: 1X2 home Brier 0.2339 against a constant base rate forecaster at 0.2466 (log loss 0.6596); draw 0.1779 vs 0.1791; away 0.2073 vs 0.2193; over 2.5 0.2436 vs 0.2457; BTTS 0.2464 vs 0.2483. VAKYR beats climatology on every market, but by small margins (0.0012 to 0.0127 of Brier).
- calibration_overall.csv (1,766 bytes) and calibration_by_month.csv (5,790 bytes): reliability tables by market and 10 point probability bin (n, mean predicted, observed rate), overall and by month for drift checking.
- build_tables.py (2,974 bytes): the exact script that produced the tables from the frozen prediction_tracking table in a SQLite database (read only connection); it bins predictions, accumulates Brier and log loss, and writes both CSVs and summary.json. The underlying database is NOT included, so the tables cannot be regenerated from this package alone.

The README is unusually honest and is the transferable part: it publishes its own weaknesses. Goals were under forecast in the period (over 2.5 observed ran 4 to 9 points above predicted in the shown bins; over 3.5 by up to 12 points; a multiplicative expected goals correction was switched on 18 November 2026), draws are slightly over forecast in the 30 to 40 percent bin (32 percent said, 28 percent happened), and August 2026 is deliberately excluded because a pipeline bug from 15 July to 1 August distorted probabilities (the README gives the example that home wins priced 80 to 90 percent landed only 54 percent of the time in early August), with bins under 150 matches suppressed from the printed tables but kept in the CSVs.

TRANSFER: GSE calibration reporting. This package is a working template for the calibration artifact GSE's Wiring Order V2 requires: frozen pre event probabilities, reliability by bin and by month, Brier and log loss against a climatology baseline that already knows the base rate, a published known weaknesses section, and exclusion of a known corrupted window with the reason stated. The margin pattern is also instructive: a real, large sample forecasting operation beats climatology by only about 0.002 to 0.013 Brier, which is the honest scale of probability edge.

## Overall verdict for the six

No DFS content and no papers in any archive. archive-2 and archive-4 are the most valuable for the engine (a full computed feature and validation bundle, and a clean market truth table). archive.zip and archive-1 are usable market and roster data snapshots. archive-3 is a prediction market curiosity. archive-5 is soccer, but its calibration packaging is a direct template for GSE's own calibration reporting.
