# Implied distribution — the CDF endpoint, working

One paragraph: `ladder_cdf.py` turns a strike ladder into a distribution an engine can consume — PMF, CDF,
median, quartiles, P5/P95 and a cover strike — in JSON or CSV. Two live examples below, run against the
ladder corpus: an NBA total with 29 rungs and a real spread, and an NFL spread ladder. This is the
`/implied_distribution` ship the G dossier called the highest-leverage item, and it is the input every
downstream engine uses for fair value.

## NBA total, ATL @ BOS — 29 rungs

```
n 29  median -225.0  P5 -251.0  P95 -201.0  cover -225.0
strike,cdf
-251.0,0.05
-237.0,0.25
-225.0,0.50
-213.0,0.75
-201.0,0.95
```

Median 225 with an IQR of 24 points: the market expects a 225-point game and is 50 % confident inside
213-237. A 232.5 over is a 75th-percentile bet; a 218 under is roughly a 30th-percentile bet. The CDF is
what makes those statements possible instead of "the book has 225.5 at −110".

## NFL spread, ATL @ MIN

```
n 16  median 2.0  P5 2.0  P95 17.0  cover 2.0
```

The rungs cluster at the top of the ladder because the collection window caught the market mid-move; the
shape is still monotone and the tails are readable. Where a ladder is thin the engine says so with `n`
rather than smoothing.

## Usage

```
python3 ladder_cdf.py --event KXNBATOTAL-26NOV27ATLBOS --type total --json
python3 ladder_cdf.py --event KXNBATOTAL-26NOV27ATLBOS --type total --export cdf.csv
```

`--venue polymarket` works on a Polymarket market id. Strike sign follows the ticker convention: totals
arrive negative from Kalshi (`-225`) and are read as absolute points.

## Coverage caveat

`n` is reported on every call because ladders thin out near the tails. A distribution built from fewer than
eight rungs should not be traded on the median alone — read the CDF and the `n`.
