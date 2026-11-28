# Model calibration — the accuracy instrument

A low Brier is not accuracy. Accuracy is: when the model says 60 %, it wins 60 %. This is the reliability read on the
baseline, and the number that has to move before any accuracy claim is worth printing.

Holdout n=1,464, ten bins.

| bin | n | mean p | observed | gap |
|---|---|---|---|---|
| 0.3–0.4 | 24 | 0.383 | 0.458 | +0.075 |
| 0.4–0.5 | 771 | 0.474 | 0.454 | +0.020 |
| 0.5–0.6 | 652 | 0.527 | 0.540 | +0.013 |
| 0.6–0.7 | 17 | 0.610 | 0.412 | **+0.199** |

**ECE 0.0200.** Model Brier 0.2492 / log-loss 0.6915 against market 0.2637 / 0.7370.

## Where the skill sits

| market price band | n | model Brier | market Brier |
|---|---|---|---|
| 0.0–0.2 | 43 | 0.2411 | 0.3144 |
| 0.2–0.4 | 213 | 0.2463 | 0.2634 |
| 0.4–0.6 | 896 | 0.2507 | 0.2530 |
| 0.6–0.8 | 248 | 0.2447 | 0.2590 |
| 0.8–1.0 | 64 | 0.2608 | 0.3976 |

Two things fall out. The edge is concentrated at the **extremes** (0.0–0.2 and 0.8–1.0), which is exactly where a
raw-implied baseline is most distorted by the hold — so part of this is vig, not forecast. And in the fat middle
band (0.4–0.6, 896 rows) the model is roughly level with the market, which is the honest read: it does not yet know
anything the market does not.

## The calibration bug to fix first

The 0.6–0.7 bin is 17 rows and the model says 0.610 where 0.412 landed. That is a thin-cell artefact, not a
discovery, but it caps confidence: a bucket that over-confident by 20 points is a bucket that will be staked
wrongly. Acceptance: ≥ 100 rows per bin, refit with isotonic or Platt on a training slice only, ECE reported again.

## Instruments

`calibration.py` builds the table, the ECE, the log-loss and the per-band skill. Run it with the weights from
`model_baseline.py` pinned (`--weights`) so a calibration run cannot silently refit on the holdout.

## Per-sport calibration — the model is better behaved when it is not blended

NCAAF alone, same holdout (n=714), fitted on NCAAF training rows only:

**ECE 0.0091** against **0.0186** for the blend — half the miscalibration. Skill holds in every band except the fat
middle, where it is exactly level with the market (0.2498 vs 0.2500):

| band | n | model | market |
|---|---|---|---|
| 0.0–0.2 | 38 | 0.2435 | 0.3330 |
| 0.2–0.4 | 76 | 0.2557 | 0.2923 |
| 0.4–0.6 | 464 | 0.2498 | 0.2500 |
| 0.6–0.8 | 69 | 0.2527 | 0.2838 |
| 0.8–1.0 | 67 | 0.2500 | 0.3603 |

The middle band being level is the honest read: on a coin-flip college game the model has nothing over the market
and should not be staked. The extremes are where it pays, which is also where a blended model smears.

`calibration.py --sport <sport>` produces this per sport, so miscalibration can be watched where it happens rather
than averaged into a single number that hides it.
