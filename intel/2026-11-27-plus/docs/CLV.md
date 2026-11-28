# CLV — the tracker, and why today's numbers are a mechanism proof

Closing-line value is the only evidence that survives a small sample: a bet that beats the close was right even when
it loses. `clv.py` snapshots the taken price, re-probes the same market later, and scores the drift in probability
points.

Two modes so one file drives both halves:

```
python3 clv.py --record --after 20261127     # snapshot bets
python3 clv.py --settle                      # re-probe, write clv.csv
```

## What it produced immediately

192 bets recorded, 192 re-priced, **164 beat the close, mean CLV +0.0364 probability points**, none left unscored.

## Why not to quote that yet

The settle ran **seconds** after the record. Beating a close by 3.6 probability points in the same minute is mostly
best-price selection, not market movement: the recorder stores the average across books and the settler takes the best
single price, so the two are not measuring the same thing. Book the number as "the mechanism runs end to end", not as
a CLV result.

The real read needs the settle hours later, once the line has actually moved — and the honest design for that is a
scheduled settle, not an operator remembering to run one.

## What is already correct in it

- Events that have started cannot be re-priced and are marked `closed` rather than guessed.
- The drift is stored in probability points, not in raw American prices, so a favourite and a longshot are comparable.
- `fair_at_take` is carried, so once the sample is real the CLV can be regressed against the edge that produced the
  bet — which is how you find out whether the biggest edges are also the biggest CLV, or just the biggest variance.
