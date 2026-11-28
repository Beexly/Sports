# CLV - the tracker, and why today's numbers are a mechanism proof

Closing-line value is the only evidence that survives a small sample: a bet that beats the close was right even when
it loses. `clv.py` snapshots the taken price, re-probes the same market later, and scores the drift in probability
points.

Two modes so one file drives both halves:

```
python3 clv.py --record --after 20261127     # snapshot bets
python3 clv.py --settle                      # re-probe, write clv.csv
```

## Calibrating the instrument itself

First run recorded the *average* price and settled against the *best* price, so 164 of 192 "beat the close" and the
mean was +0.0364 - almost all of it basis error. Recording the best available price at take time fixes it: re-run
immediately and the mean CLV is **+0.0000 on 192 bets**.

That zero is the useful result. Take and close now share one basis, so **any nonzero CLV from here is real movement**,
not a measurement artefact.

## What is still needed

The settle must run hours later, once the line has actually moved, on a schedule rather than by hand. Until then the
tracker is correct and empty of signal - which is the right state for an instrument that has just been zeroed.

## What is already correct in it

- Events that have started cannot be re-priced and are marked `closed` rather than guessed.
- The drift is stored in probability points, not in raw American prices, so a favourite and a longshot are comparable.
- `fair_at_take` is carried, so once the sample is real the CLV can be regressed against the edge that produced the
  bet - which is how you find out whether the biggest edges are also the biggest CLV, or just the biggest variance.
