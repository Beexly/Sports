# Baseline model on the corpus - first numbers, and what they mean

Not a production model. A four-weight logistic regression on `train.jsonl`, split by date, scored against the
market's own implied probability. Its job is to prove the corpus carries signal and to name which feature carries
it.

| metric | market | model |
|---|---|---|
| Brier (test, n=1,464) | 0.2637 | **0.2492** |
| directional hit | 0.518 | **0.542** |
| weights | - | implied +0.963, **money-gap -0.409**, books +0.250 |

## The finding

The gap weight is **negative**. When money share runs ahead of ticket share, the model wants to be on the *other*
side. That is the opposite of the folk rule "follow the money", and it is consistent with the skew measured in
`LINE_MANUFACTURE.md` ?3: the book has already shaded the number toward the money, so by the time a split is
printed the money side is paying a price that the shade created.

## Honest caveats

- One split, 1,464 test rows, three features. No calibration curve, no confidence interval.
- The market baseline uses **raw implied** probabilities, which still contain the hold - so part of the model's Brier
  advantage is simply removing vig, not forecasting better. A de-vigged baseline would shrink the gap.
- `books` is a proxy for liquidity that also correlates with contest prominence; it is doing more work than it
  looks like it is.

## What to do next, in order

1. Re-baseline against de-vigged prices so the edge is measured against fair, not against the hold.
2. Add movement features (`pin_hist`) - the base rate is 41 of 7,504 series moving a point in 327 s, so a move
   feature is rare but should be loud when present.
3. Add period rows (`period_train`) as a second task; the 0.500 half-derivation means period error is inherited,
   so a period model should be scored against the period's own fair, not the full game's.

## De-vigged baseline - the edge shrinks to the truth

Scored against the two-way de-vigged fair price (`devig.py`, median hold 4.92 % across the corpus) instead of raw
implied:

| baseline | Brier | hit |
|---|---|---|
| raw implied | 0.2637 | 0.518 |
| **de-vigged fair** | **0.2448** | **0.569** |
| model | 0.2429 | 0.574 |

The model's advantage over the market collapses from **0.0145 Brier points to 0.0019**. Roughly 87 % of what looked
like skill was vig removal. It is still ahead, and the gap weights stay negative (-0.83), so the signal is real - but
this is the number to quote, not 0.0145. A model that cannot beat 0.2448 is not beating the market, it is
rediscovering it.

## Corpus 5,852 - the edge is college, and the gap sign flips

Backfill took the corpus from 3,510 to **5,852 labelled rows** (splits 607,218; balance 2,933/2,919). Re-scored
against de-vigged fair on a 2,658-row holdout:

| | market | model |
|---|---|---|
| Brier | 0.2486 | **0.2449** |
| hit | **0.563** | 0.556 |

Brier edge widened to **0.0037**, but directional hit is now *below* the market - the model is better calibrated and
no better at picking. And the money-gap weight **flipped from -0.83 to +0.15**: the "fade the money" read was an
NBA/NHL artefact, not a law. College money behaves the other way.

Per sport, same fit, same holdout:

| sport | n | model Brier | market Brier | verdict |
|---|---|---|---|---|
| NCAAF | 714 | 0.2531 | 0.2667 | model wins by **0.0136** |
| NHL | 894 | 0.2459 | 0.2486 | model wins by 0.0027 |
| NFL | 132 | 0.2463 | 0.2460 | level |
| NBA | 882 | 0.2386 | 0.2370 | model **loses** by 0.0016 |

**College football is where the whole edge lives.** NBA is the sharpest market on the board and the model does not
beat it. That inverts the deployment order: play the model on NCAAF, keep NBA on the market, and stop quoting a
single blended number as if it applied to both.

ECE 0.0186; skill still concentrates at the extremes (0.0-0.2: 0.2411 vs 0.3058; 0.8-1.0: 0.2282 vs 0.2828).

## Corpus 6,504 - expanded five-sport holdout (`n=2,386`)

Subsequent harvest expanded raw `train.jsonl` to **6,517 rows** (`0` null `side`) and two-way de-vigged `train_devig.jsonl` to **6,504 rows** (`13` unpaired rows dropped; `median hold 4.78 %`, `p10 -0.59 %`). Scored on the `--holdout-after 20261110` split (`train 4,118`, `test 2,386`):

| | market (fair) | model |
|---|---|---|
| Brier | 0.2429 | **0.2401** |
| hit | 0.567 | **0.571** |
| ECE | - | **0.0230** (`0.6-0.7` over-confident bin: `mean_p 0.635 > obs_rate 0.546`) |

Per-sport fits (`model_persport.py --data train_devig.jsonl --holdout-after 20261110`):

| sport | n | model Brier | market Brier | verdict |
|---|---|---|---|---|
| NCAAF | 486 | 0.2518 | 0.2690 | model wins by **0.0172** (`play`) |
| NHL | 708 | 0.2451 | 0.2532 | model wins by **0.0081** (`play`) |
| NFL | 102 | 0.2419 | 0.2429 | model wins by 0.0010 (`play`) |
| NBA | 660 | 0.2408 | 0.2411 | near-tie (`0.0003`; sharp market) |
| NCAAB | 430 | 0.2000 | 0.1988 | model **loses** by 0.0012 (`market`) |

Initial `3,508`-row de-vigged snapshot (`train_devig_initial_3508.jsonl`) remains preserved on disk for exact reproduction of the original `0.2448 -> 0.2429` (`0.0019` Brier, `ECE 0.0185`, `4.92 %` median hold) benchmark.
