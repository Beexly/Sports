# Identification Note: poster.pdf - Stanford CS221 Poster, Reinforcement Learning of Optimal Strategies in Fantasy Football

## Identity

- Title: Reinforcement Learning of Optimal Strategies in Fantasy Football.
- Authors: Young Gun You and Warren MacDonald, Stanford (emails younggun@stanford.edu, macdow@stanford.edu, printed on the poster). A CS221 (Artificial Intelligence) course project poster. The PDF metadata lists Author as Caroline Fixter, which does not appear anywhere in the poster's content and is most plausibly the person who created or uploaded the file, not an author of the work.
- Source: Garrett's Google Drive upload, links-2026-11-28/poster.pdf (729,269 bytes, exactly 1 page). Text read: text/poster.txt (10,102 characters), read entire.

## What the work is

A two layer system for DraftKings NFL Classic (9 players, $50,000 cap), trained on scraped 2014 to 2016 NFL data (game logs, player stats, team defence stats, snap counts, Vegas money lines, DraftKings salaries, and outsourced fantasy points projections):

1. Because three seasons give too little tournament data, the authors built an artificial tournament environment: thousands of synthetic tournaments assembled from individual games drawn across weeks and seasons, treating games from different weeks as independent.
2. A genetic algorithm generates 20 unique lineups per environment (binary encoding, population 1,000, 100 generations, with constraints: salary under $50,000 for 9 players, a stacking strategy, and a penalty for selecting players from the same team). Across 20,000 Q learning iterations this produced about 400,000 lineups, run with AWS parallel computing.
3. Q learning operates not on players but on strategy: at each position the agent chooses one of three player selection criteria, Salary, Prediction, or Value (predicted points divided by salary), and the Q values learn which criterion per position pays. Three reward definitions were tested: median points of the 20 lineups (general performance), ROI on a double up assuming a 135 point cut line (the poster states the median tournament score is 129 and about 135 is needed to cash a double up), and maximum points of the 20 lineups (GPP performance).

## Findings as printed on the poster

- Best double up policy: QB Value, RB Value, WR Prediction, TE Value, DST Value, returning 122 percent ROI. Worst double up policy: QB Salary, RB Salary, WR Value, TE Value, DST Prediction, at 87 percent ROI. The spread between best and worst policy is 35 percentage points.
- Best GPP policy: QB Prediction, RB Prediction, WR Salary, TE Prediction, DST Value, averaging 177 points. Worst GPP policy: QB Salary, RB Value, WR Value, TE Salary, DST Salary, averaging 162 points, a 15 point spread.
- The pattern across both: raw salary as a selection criterion appears in the worst policies and almost never in the best; value and prediction dominate the best policies, and the winning criterion mix differs by contest type, which is the poster's core argument for learning strategy per format rather than fixing one rule.
- Stated limitations, in the authors' own list: the tournament winning cut off is assumed, decisions are too simple, projections are outsourced, and only 20 lineups are generated. Their measured context for projection difficulty: average prediction error about 5 points against an average player score of about 9 points.

TRANSFER: GSE contest strategy. Even at poster scale, the result that the optimal selection criterion is position specific and contest specific (double up versus GPP learn different policies) supports per format strategy profiles in GSE's solver layer rather than one global value rule.
IMPLEMENTATION: GSE evaluation. The artificial tournament construction, resampling real games into synthetic slates to multiply training environments, is a usable backtesting device when real contest result data is scarce, with the independence assumption stated up front.

## Honest scope note

A one page course poster: headline numbers only, no error bars, no held out methodology detail, an assumed double up cut line, and outsourced projections. It identifies a direction (learn the selection strategy, per position and per contest type) rather than establishing effect sizes. Identification note only, per tasking; no full dossier warranted.
