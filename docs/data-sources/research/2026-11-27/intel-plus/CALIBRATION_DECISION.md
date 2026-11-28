# Calibration decision

One paragraph: the detector fires on real tape and the operating point is `|z| >= 2.0` with a velocity gate of
`2 bps/s` and a sigma floor of `0.8 x median spread`. At that point the grid shows **precision 0.889, recall
1.000, F1 0.941** on 9 events - but 9 events over a 40-minute tape is thin, and the second-half re-run fires
only 9 against 65 in the first half, which is the overfit warning rather than a clean pass.

## The honest read

| check | result |
|---|---|
| precision at the chosen cell | 0.889 |
| recall at the chosen cell | 1.000 |
| F1 at the chosen cell | 0.941 |
| events in the whole sweep | 9-19 per cell |
| first half vs second half fired | 65 vs 9 |

Two things are true at once: the shape works (a fired move continues in its direction by a median of ~1,900
bps at 60 s on a 5 ? market), and the sample is far too small to trust the point estimate. The second-half
collapse is a coverage artifact - the tape's second half is dominated by Pinnacle rows, whose implied price
moves in 0.001 steps and is stored without a spread, so the sigma floor swallows the move.

## Grid, best 8 cells

| z | vel | fired | tp | precision | recall | F1 | mean ft60 (bps) |
|---|---|---|---|---|---|---|---|
| 2.0 | 2 | 9 | 8 | 0.889 | 1.000 | 0.941 | 2236.5 |
| 3.0 | 4 | 18 | 11 | 0.611 | 0.846 | 0.710 | 1915.5 |
| 1.5 | 8 | 19 | 11 | 0.579 | 0.846 | 0.688 | 2003.7 |

Full 36-cell grid: `calibration_grid.csv`. Every cell above carries `fp_rate` and `mean_ft30/60` too.

## Why the velocity gate does nothing

Velocity measured in bps/s on a 4-5 ? contract is enormous (a 1 ? move in 20 s is 100 bps/s), so every cell
from 2 to 12 bps/s returns the same fired count. The gate only bites above ~30 bps/s. For thin ladders the
z-score is doing all the work; for deep markets the ordering would reverse.

## Decision

Operate at `--z 2.0 --vel 2 --sigma-floor 0.8`. Re-calibrate once the tape passes ~1 M rows and the second half
carries Kalshi and Polymarket rows rather than Pinnacle alone; treat the current F1 as a shape, not a
performance claim.

## Caveats, stated

Labels come from follow-through (`>= 25 bps` in direction within 60 s), so precision here measures "did it keep
going", not "was it tradeable after fees". No fee model is applied in the grid.
