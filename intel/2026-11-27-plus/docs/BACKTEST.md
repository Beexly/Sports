# Backtest — flat stakes, real prices, and a number that is too good

The holdout walked in date order, one flat stake per qualifying bet, settled at the captured price. Model per sport,
gate at an edge over the de-vigged fair, no compounding, no staking plan.

**659 bets, 6,590 staked, 11,920 returned, +80.9 % ROI, hit 0.420, worst drawdown −199.**

| gate | bets | profit | ROI | drawdown |
|---|---|---|---|---|
| edge ≥ 0.03 | 659 | +5,330 | **+80.9 %** | −199 |
| edge ≥ 0.08 | 309 | +5,423 | **+175.5 %** | −121 |
| edge ≥ 0.03, NHL + NCAAF only | 591 | +5,313 | +89.9 % | −185 |

By sport at the 0.03 gate: NHL 425 bets **+62.7 %**, NCAAF 166 bets **+159.5 %**, NBA 48 bets +2.9 %, NFL 20 bets
+1.5 %. The two college/hockey markets carry the whole result; the two sharpest leagues are effectively break-even,
exactly as the per-sport Brier table said they would be.

## Why this number should not be believed yet

1. **Hit rate 0.420 with a big profit means it is a longshot book.** The largest edges are moneyline dogs at +1262,
   +1815, +3967 — the model saying 30 % on an 8 % shot. Longshot ROI swings hard on a handful of results and the
   sample is two months.
2. **The price is Action Network's best price across twelve books.** Real bettors do not hold twelve accounts; a
   single-book backtest would be materially worse and is the honest next test.
3. **No closing-line comparison.** A bet can beat the fair price at the moment of capture and still be a bad bet if
   the market moves through it. CLV per bet is the check and it is not wired here.
4. **Two months, one autumn.** No season-to-season holdout.

## What the shape says anyway

- The edge gate is monotonic in ROI (0.03 → 0.08 nearly doubles it), which is what a real edge looks like and what a
  lucky sample usually does not.
- NBA and NFL at ~+2 % are not worth the variance at this sample size; the capital belongs in the two markets where
  the Brier gap is widest.
- Worst drawdown of 3 % of turnover at the 0.03 gate is survivable; at 0.08 it is 2 % on half the turnover.

Next three tests, in order: single-book prices, CLV against the closing number, and a season-to-season split.
