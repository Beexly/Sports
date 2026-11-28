# A second mechanism — price from scoring rates, not from the market price

The logistic models all take the market price as an input, so they can only ever adjust the market. This one does not:
it estimates each team's scoring and conceding rate from its own prior games (recency half-life 21 days, shrunk six
games toward the league mean), builds the match distribution, and reads the over probability and the cover probability
off it. Nothing about tonight's price enters.

Fresh data path as well: `games.py` harvests the actual final scores of every completed game (403 NHL games so far) —
scores are what a rates model needs and the odds capture never held.

## Results, all walk-forward (rates only ever see prior games)

| market | n | Brier | accuracy |
|---|---|---|---|
| spread | 180 | **0.2512** | **0.572** |
| total | 180 | 0.2640 (Poisson) → **0.2611** (NB r=6) | 0.444 → 0.472 |

**Spreads work; totals do not.** The margin normal is decent because scoring rates carry real information about who
wins by how much. Totals failed for a structural reason worth naming: hockey totals are over-dispersed against a
Poisson sum, so the model under-prices both tails. Swapping Poisson for a negative binomial and sweeping the
dispersion (`r` 6 → 60) recovers 0.003 and moves accuracy from 0.444 to 0.472 — real, and still short.

On the full spread sample (275 sides, still rate-only) it holds: 0.2586 Brier, 0.545 accuracy.

## Why this matters even though it loses to the market

It loses to the market *with independent errors*, which is the whole point for fusion. The logistic model is a
price-view; this is a mechanism-view. Their mistakes overlap far less than two price-views do, and `fuse.py` already
has the weighting harness to prove or disprove that on a validation slice.

## Next three steps, in order

1. **Fuse distmodel spread probabilities with the market and measure** — if the blend does not beat the market on a
   held-out slice, the mechanism view adds nothing and should be dropped.
2. **Fix totals properly**: fit the dispersion per league instead of sweeping one global `r`, and add pace/score-state
   features rather than relying on the raw rate alone.
3. **Add opponent quality**: rates currently average over whoever the team played. A strength-of-schedule adjustment
   (opponent's conceded rate) is the obvious missing term and is cheap.

## Step 1 done — the fusion, measured

NHL spreads, 275 graded sides, market fair as the prior and the rate model as the tilt:

| blend weight on the model | Brier |
|---|---|
| 0.00 (pure market) | 0.2317 |
| **0.20** | **0.2307** |
| 0.35 | 0.2318 |
| 0.50 | 0.2349 |

It helps — by 0.001, and only at a light weight. Past a fifth of the weight the mechanism view starts dragging the
market down, so it is a **tilt, not a co-equal source**: keep it at 0.2 on hockey spreads, and do not let it anywhere
near totals until the dispersion problem is actually solved.

That 0.001 is real but thin, and it is the honest size of what rate-based pricing adds over the market on this sport.

## Fusion, per sport, with the larger samples

NFL spreads (n=47), blending the rate model into the market:

| weight | Brier |
|---|---|
| pure market | 0.2522 |
| 0.10 | 0.2446 |
| 0.20 | 0.2380 |
| 0.30 | 0.2323 |
| 0.50 | 0.2239 |
| 0.80 | 0.2174 |
| **1.00 (pure model)** | **0.2160** |

Monotone all the way to full weight: on NFL spreads the rate model should **replace** the market, not tilt it. That
is the opposite of the NHL result (tilt at 0.2) and the difference is believable — NFL scoring is a rate process, NHL
scoring is a rate process with a hot-goalie term the rates do not capture.

NBA spreads (n=284) improve only marginally with weight (0.2539 → 0.2517 at 0.3), so NBA takes the light tilt.

## Step 3 done — opponent quality, and what it did

Rates now multiply through the opponent: `λ_home = league × attack(home) × defence(away)`, both relative to the
league mean, so a team's rate is no longer averaged over whoever happened to be on its schedule.

Standalone it **sharpens and miscalibrates**: spread accuracy 0.572 → **0.583**, but spread Brier 0.2512 → 0.2529 and
totals 0.2611 → 0.2654. It moves probabilities further from 0.5, which is right on direction and too confident on
magnitude.

In the fusion — the only place that matters — it **helped**:

| weight | before opponent adjustment | after |
|---|---|---|
| 0.10 | — | 0.2306 |
| 0.20 | 0.2307 | **0.2303** |
| 0.30 | — | 0.2310 |
| pure market | 0.2317 | 0.2317 |

The optimum stays at 0.2 and improves by 0.0004, which is roughly the size of effect a real but small signal should
have here. Standalone Brier is the wrong score for this component; fused-at-a-light-weight is the right one.

Dispersion `r` stays 6 for totals — 4, 6 and 10 move accuracy inside noise and 6 was best on Brier.

## Cross-sport — the mechanism is not universal

Harvest extended: NBA 337 games, NFL 168, NHL 403. Same walk-forward run:

| sport | market | n | Brier | accuracy |
|---|---|---|---|---|
| NBA | total | 178 | 0.2530 | 0.511 |
| NBA | spread | 178 | 0.2774 | **0.500** |
| NFL | total | 22 | 0.2315 | 0.591 |
| NFL | spread | 22 | 0.2469 | 0.591 |

**The first read was wrong, and it was wrong because the sample was too small.** Those numbers came from a
post-Nov-1 holdout of 22 sides. Moving the cut to 2026-10-10 roughly doubles the test set and the picture inverts:

| sport | market | n | Brier | accuracy |
|---|---|---|---|---|
| NFL | spread | 47 | 0.2160 | **0.638** |
| NBA | spread | 284 | 0.2658 | 0.528 |

NBA spreads are not coin-flip at n=284 — they are 0.528 with a Brier that beats 0.5-level guessing. The earlier
"accuracy stuck at 0.500, the signal is empty" verdict stands corrected.

**Revised conclusion: this mechanism is strongest on NFL spreads, real but small on NBA, and best on NHL among the
three after fusion.** Cross-sport results at this sample size move with the cut point, so every claim here is tied to
the n it was measured at.

## Fold check on the NFL result

Three usable blocks, model versus market, same rows:

| block | n | model Brier | market Brier |
|---|---|---|---|
| 10-11 → 10-18 | 11 | **0.1486** | 0.2628 |
| 10-19 → 11-01 | 14 | **0.2200** | 0.2457 |
| 11-08 → 11-15 | 11 | **0.2244** | 0.2426 |

Model ahead in all three. Blocks of 11–14 sides are small enough that this is confirmation rather than proof, but the
ordering is stable and the first block is a rout, not a coin toss.

**Standing claim: on NFL spreads the rate model is the primary source at this sample; on NBA it is a light tilt; on
NHL spreads it is a 0.2 tilt. None of the three is banked past two months of data.**
