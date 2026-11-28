# Offers and promotions — priced, not paraphrased

A welcome offer is arithmetic: bonus size, conversion rate, rollover count, and the hold of the book paying it. The
industry markets the headline number and hides the rollover. This prices both.

`engines/offers.py` extracts the terms with the sentence as evidence and evaluates `bonus × 0.7 − bonus × rollover ×
hold`, with sports hold 5.0 % and casino hold 4.5 %. Free play is not cash, hence the 0.7 conversion.

## BetUS, priced

| offer | rollover | EV per $100 | read |
|---|---|---|---|
| 100 % welcome up to $1,000 | none stated | **+650** | the headline offer, no rollover in the copy — the best thing on the board |
| cash re-up $750 | 3× | +424 | re-up only, existing customers |
| crypto 20 % up to $500 | none stated | +325 | crypto deposit, cash bonus |
| sign-up 20 % up to $500 | 6× | +200 | worse than the headline for the same customer |
| re-up 100 % up to $250 | 8× | +75 | thin |
| crypto re-up 100 % up to $1,500 | 14× | **0** | rollover eats the bonus exactly |
| casino re-up 100 % up to $2,000 | 35× | **−1,750** | advertised as $2,000, worth less than nothing |

The lesson in one line: **the bigger the advertised number, the worse the terms**. A $2,000 casino offer with 35×
rollover is the worst thing on the page; a $1,000 welcome with no stated rollover is the best.

## Where the rest are

Caesars renders client-side with no server HTML (`66` visible characters after tag stripping), BetMGM returns 1,363,
Bovada 2,311 with real card text but no sentence boundaries. BetUS is the only book whose terms come out clean over
plain HTTP, and its 403 needs the `sec-ch-ua` trio (documented in `ENDPOINTS.md`; second confirmed use).

Caesars, BetMGM and Bovada need browser-context capture before they can be priced. That is the next step, not a
conclusion.

## Why this is revenue, not trivia

1. **Signup order matters.** Taking the $1,000 with no rollover before the 20 % with 6× is worth roughly $450 in
   expected value per customer, for the same deposit.
2. **Casino offers are loss leaders.** Anyone rolling a 35× casino bonus is paying for the privilege; the sportsbook
   offer is the one to bank first.
3. **Promo EV is the cheapest customer acquisition in the market** — it is the only money that arrives with the
   customer, and it is why the affiliate arms race exists.
