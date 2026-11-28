# Baseline model on the corpus — first numbers, and what they mean

Not a production model. A four-weight logistic regression on `train.jsonl`, split by date, scored against the
market's own implied probability. Its job is to prove the corpus carries signal and to name which feature carries
it.

| metric | market | model |
|---|---|---|
| Brier (test, n=1,464) | 0.2637 | **0.2492** |
| directional hit | 0.518 | **0.542** |
| weights | — | implied +0.963, **money-gap −0.409**, books +0.250 |

## The finding

The gap weight is **negative**. When money share runs ahead of ticket share, the model wants to be on the *other*
side. That is the opposite of the folk rule "follow the money", and it is consistent with the skew measured in
`LINE_MANUFACTURE.md` §3: the book has already shaded the number toward the money, so by the time a split is
printed the money side is paying a price that the shade created.

## Honest caveats

- One split, 1,464 test rows, three features. No calibration curve, no confidence interval.
- The market baseline uses **raw implied** probabilities, which still contain the hold — so part of the model's Brier
  advantage is simply removing vig, not forecasting better. A de-vigged baseline would shrink the gap.
- `books` is a proxy for liquidity that also correlates with contest prominence; it is doing more work than it
  looks like it is.

## What to do next, in order

1. Re-baseline against de-vigged prices so the edge is measured against fair, not against the hold.
2. Add movement features (`pin_hist`) — the base rate is 41 of 7,504 series moving a point in 327 s, so a move
   feature is rare but should be loud when present.
3. Add period rows (`period_train`) as a second task; the 0.500 half-derivation means period error is inherited,
   so a period model should be scored against the period's own fair, not the full game's.

## De-vigged baseline — the edge shrinks to the truth

Scored against the two-way de-vigged fair price (`devig.py`, median hold 4.92 % across the corpus) instead of raw
implied:

| baseline | Brier | hit |
|---|---|---|
| raw implied | 0.2637 | 0.518 |
| **de-vigged fair** | **0.2448** | **0.569** |
| model | 0.2429 | 0.574 |

The model's advantage over the market collapses from **0.0145 Brier points to 0.0019**. Roughly 87 % of what looked
like skill was vig removal. It is still ahead, and the gap weights stay negative (−0.83), so the signal is real — but
this is the number to quote, not 0.0145. A model that cannot beat 0.2448 is not beating the market, it is
rediscovering it.
