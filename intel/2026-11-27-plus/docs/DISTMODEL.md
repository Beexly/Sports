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
