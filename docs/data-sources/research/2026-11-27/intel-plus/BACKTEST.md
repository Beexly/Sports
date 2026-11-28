# Backtest - flat stakes, real prices, and a number that is too good

The holdout walked in date order, one flat stake per qualifying bet, settled at the captured price. Model per sport,
gate at an edge over the de-vigged fair, no compounding, no staking plan.

**659 bets, 6,590 staked, 11,920 returned, +80.9 % ROI, hit 0.420, worst drawdown -199.**

| gate | bets | profit | ROI | drawdown |
|---|---|---|---|---|
| edge >= 0.03 | 659 | +5,330 | **+80.9 %** | -199 |
| edge >= 0.08 | 309 | +5,423 | **+175.5 %** | -121 |
| edge >= 0.03, NHL + NCAAF only | 591 | +5,313 | +89.9 % | -185 |

By sport at the 0.03 gate: NHL 425 bets **+62.7 %**, NCAAF 166 bets **+159.5 %**, NBA 48 bets +2.9 %, NFL 20 bets
+1.5 %. The two college/hockey markets carry the whole result; the two sharpest leagues are effectively break-even,
exactly as the per-sport Brier table said they would be.

## Why this number should not be believed yet

1. **Hit rate 0.420 with a big profit means it is a longshot book.** The largest edges are moneyline dogs at +1262,
   +1815, +3967 - the model saying 30 % on an 8 % shot. Longshot ROI swings hard on a handful of results and the
   sample is two months.
2. **The price is Action Network's best price across twelve books.** Real bettors do not hold twelve accounts; a
   single-book backtest would be materially worse and is the honest next test.
3. **No closing-line comparison.** A bet can beat the fair price at the moment of capture and still be a bad bet if
   the market moves through it. CLV per bet is the check and it is not wired here.
4. **Two months, one autumn.** No season-to-season holdout.

## What the shape says anyway

- The edge gate is monotonic in ROI (0.03 -> 0.08 nearly doubles it), which is what a real edge looks like and what a
  lucky sample usually does not.
- NBA and NFL at ~+2 % are not worth the variance at this sample size; the capital belongs in the two markets where
  the Brier gap is widest.
- Worst drawdown of 3 % of turnover at the 0.03 gate is survivable; at 0.08 it is 2 % on half the turnover.

Next three tests, in order: single-book prices, CLV against the closing number, and a season-to-season split.

## Test 1 done - single book, and the result splits hard

One book id, one price per side, no shopping (`--book 15`, 243 bets):

**+111.0 % ROI, hit 0.428, drawdown -119.** Lower than the multi-book 80.9 %? No - higher on turnover, but the
composition changes completely:

| sport | bets | profit | ROI | multi-book ROI |
|---|---|---|---|---|
| NCAAF | 124 | +2,926 | **+236.0 %** | +159.5 % |
| NFL | 18 | +18 | +10.2 % | +1.5 % |
| NBA | 2 | -20 | -100 % | +2.9 % |
| NHL | 99 | -226 | **-22.9 %** | +62.7 % |

**The NHL edge was entirely line shopping.** Across twelve books the best price made hockey +62.7 %; at one book it
is -22.9 %. That is not a modelling result, it is an execution requirement: hockey moneylines are beatable only by
shopping, and a single-account bettor should treat NHL as a value market at best.

College football survives the same treatment (+236 %), so that edge is real at a single book rather than an artefact
of the price set. It is also the smallest market and the widest Brier gap, which is consistent.

NBA collapses to two qualifying bets at this gate on one book, so its +2.9 % multi-book figure was mostly the book
spread rather than the model.

The headline to quote now: **NCAAF at a single book, +236 % on 124 bets, and everything else is either marginal or
needs shopping.**

## Second book - the picture is consistent, and NBA is the loser

Book 69, same gate, 231 bets: **+93.3 % ROI, hit 0.494, drawdown -80.**

| sport | bets | ROI |
|---|---|---|
| NCAAF | 126 | **+170.3 %** |
| NHL | 67 | +5.0 % |
| NFL | 19 | +5.3 % |
| NBA | 19 | **-17.9 %** |

Across two independent books, at two different price sets: **NCAAF wins big both times (+236 %, +170 %) and NBA loses
both times (-100 % on 2 bets, -17.9 % on 19).** NHL flips between -22.9 % and +5.0 %, which brackets "needs shopping,
not worth a single-account stake". NFL sits ~+5 % on nineteen bets and is noise.

### The operating decision this supports

1. **Stake NCAAF.** It is the only market that survived both books and it survived by a margin no drawdown in this
   sample can explain away.
2. **Exclude NBA from the automated book.** Twenty-one bets across two books, negative on both, and the widest
   market coverage - the market is simply better there.
3. **Treat NHL as a shopping market.** Positive only where the best price is available.
4. NFL: leave on, size small, revisit when the sample is a season.

Caveat that has not moved: two months, one autumn, no CLV.
