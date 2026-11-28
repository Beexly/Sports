# Bankroll ruin - 2,000 bootstrapped paths

A drawdown column is one path. This resamples the observed bets with replacement, applies the tiered policy against a
1,000 bankroll, and reports ruin, upside and the terminal spread. Same bets, so the question is variance, not theory.

| gate | ruin (<20 % of bankroll) | ended ahead | terminal median | p10 | p90 |
|---|---|---|---|---|---|
| edge >= 0.05 | **0.0 %** | 100 % | 9,756 | 6,332 | 13,719 |
| edge >= 0.12 | 0.0 % | 100 % | 14,896 | 10,690 | 19,823 |

1,000 becomes a median ~9,756 over 117 bets at a 10-unit base and 3x tiering.

## Why the numbers look too good

**Zero ruin and 100 % ahead in both runs** is a property of the sample, not a guarantee. Two reasons:

1. The observed edge on this subset is enormous (+254 % flat, +334 % tiered), and resampling preserves it exactly - it
   cannot decay between paths the way a live edge does.
2. The price mix is longshot-heavy, so a handful of winners per path carries it. The 0.05 p10 (6,332) is still a
   6x profit, which should be read as "the sample says this is easy", not "this is easy".

## What to take from it

- Peak stakes stay under control: the per-bet cap of 5 % of bankroll binds before the tier multiplier can run away,
  and even so no path in 2,000 lost a fifth of the bank.
- The gate is worth tightening on risk grounds as well as ROI ones: 0.12 both raises the median and lifts the p10
  (10,690 against 6,332) at the same zero ruin.
- Ruin risk is genuinely low *at this edge*. The live question is how fast the edge decays, and only the CLV tracker
  answers that.

## Limits

- 117 bets per path is the observed sample size, not a season. Longer horizons change the tail.
- Resampling assumes bets are exchangeable; they are not - early and late season differ, and hot streaks cluster.
- No correlation between simultaneous bets (two bets on the same game can both lose), so real drawdown is worse than
  modelled.
