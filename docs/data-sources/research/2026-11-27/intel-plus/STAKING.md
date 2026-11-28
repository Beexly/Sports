# Staking - three policies on the identical bet set

Same 117 NCAAF bets (single book, gate 0.05, mean edge 0.1535), three policies. The bet set does not change, only
the size, so the comparison is clean.

| policy | staked | profit | ROI | max drawdown | dd as % of turnover |
|---|---|---|---|---|---|
| flat | 1,170 | +2,975 | +254.3 % | -80 | 6.8 % |
| **tiered** | 2,670 | +8,928 | **+334.4 %** | -180 | 6.7 % |
| kelly (?, capped 4 %) | 4,037 | +12,038 | +298.2 % | -264 | 6.5 % |

## Read

Relative risk is **identical** across all three (6.5-6.8 % drawdown per unit turnover), so the discriminator is ROI and
it favours tiered. Kelly makes the most absolute money because it stakes 3.5x more, and carries the largest absolute
drawdown for a slightly worse return per unit - it is over-staking a longshot book, which is the classic quarter-Kelly
failure on prices at +400 and beyond.

**Ship tiered: 1x under 0.08 edge, 2x under 0.15, 3x at or above.** It beats flat on ROI by 31 % at the same relative
drawdown and beats Kelly on efficiency.

## Limits

- 117 bets on one sport, two months, one autumn. Drawdown estimates from a sample this size are indicative only, and
  the 6.8 % figure would be too tight to trust for sizing a real bankroll without more history.
- Kelly here uses the model's own probability, so a miscalibrated model over-bets. The ECE of 0.0091 on NCAAF keeps
  that honest; a sport with worse calibration should be staked lower than this table implies.
- No bankroll simulation/ruin test yet - that is the next instrument, not this one.
