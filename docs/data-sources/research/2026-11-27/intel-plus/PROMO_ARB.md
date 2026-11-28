# Promo portfolio - the only real risk-free rate here

One paragraph: a $2,306 locked profit on $10,169 of capital (22.7 % ROI) exists in today's sign-up offers, and
the shape matters more than the size. Only free-bet credits convert profitably: a free bet of $100 at 4.0 returns
$73.87 after a 2 % exchange commission, because the stake is never returned. A *cash* bet laid off at the same
price returns -$1.01 per $100 - a matched cash bet is always a small loss, which is why a deposit match is worth
only the credit it mints, not the deposit that qualifies it.

| leg | conversion | locked profit | capital tied |
|---|---|---|---|
| BetUS $2,000 credit (as free bet, 4.0) | 73.9 % of face | **$1,477.39** | $6,522.61 |
| FanDuel $1,000 credit (as free bet, 4.0) | 73.9 % | $738.69 | $3,261.31 |
| DraftKings $100 free bet (referral) | 73.9 % | $73.87 | $326.13 |
| Kalshi $25 referral (3.0) | 65.8 % | $16.44 | $58.56 |
| **portfolio** | | **$2,306.39** | **$10,168.61** |

## Execution, in order

1. Open the two free-bet accounts first (DraftKings, Kalshi) - smallest capital, no rollover exposure.
2. Take the BetUS and FanDuel credits only if you will clear the rollover: 10-25x at BetUS means the deposit is
   locked for weeks, so the $1,477 is real only if the rollover completes.
3. Convert each credit on a 4.0-ish selection, laying the same selection on an exchange at 2 % commission.
4. Never lay a *cash* stake as well - it only loses commission.

## Correction that mattered

The first version of `lay_math` subtracted liability in the winning branch and produced -50 % ROI at long odds.
Both branches must net to the same number by construction; the closed form is
`profit = -stake-c-(odds-1)/(odds-c)` for cash and `stake-(odds-1)(1-c)/(odds-c)` for a free bet. Checked against
a hand calculation: $100 at 2.0 with 2 % commission loses exactly $1.01.

## Caveats

Exchange liquidity and the 4.0 price are assumptions, not live quotes - Kalshi/Polymarket are the nearest
exchanges here and neither is deep at 4.0 on a given selection. Rollover terms (deep/A) can exceed the profit.
