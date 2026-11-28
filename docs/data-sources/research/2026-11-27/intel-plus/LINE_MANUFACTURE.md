# How a line is actually made

Lines are not intuitions and they are not magic. They are manufactured, in a fixed order, out of four ingredients:
a fair number, a hold, a skew, and a limit. Every book in this bundle runs that sequence; the differences between
them are the *source* of the fair number, the size of the hold, how hard they skew, and how much they will take.

Everything below is measured on this capture, not asserted.

## 1. The fair number comes first, from someone else

Pinnacle opens the market and the rest of the industry follows it. Measured hold at the source: **5.0 % on
moneyline, 4.7 % on spread** - the two cheapest numbers on the board, which is exactly why it is the source.
No soft book invents a number; it takes the fair number and adds margin.

Anything that de-vigs the book it is trying to beat is measuring the margin, not the truth. This is why every fair
value in this bundle is taken from the order book or from Pinnacle, never from the book being beaten.

## 2. The hold is applied

Posted price = fair probability + hold, two-way, symmetric in the naive case:

| fair | hold | posted | American |
|---|---|---|---|
| 0.500 | 2.4 % | 0.524 / 0.476 | -110 / -110 |
| 0.500 | 4.8 % | 0.548 / 0.452 | -121 / +121 |
| 0.650 | 4.8 % | 0.698 / 0.602 | -231 / +166 |

Measured hold on the venues we can read directly: Kalshi median **4.88 %** (p10 1.98, p90 40.0 across 17,604
quotes), Polymarket median **2.78 %**. A 40 % p90 hold on Kalshi is not fat margin - it is thin markets quoting
wide because nobody is standing behind the number.

## 3. The skew goes toward the liability

This is the step the public never sees and the one that makes the line move. A book does not need equal *bets*, it
needs equal *money*, so it shades toward the side that money is on. Ticket share and money share diverge, and the
divergence is the skew instruction: 42 sides in the capture carry a >=40-point money-over-ticket gap.

Fitted on the joinable sample, a 10-point money-over-ticket gap moves the posted line **~1.6 points away from
fair** (`manufacture.py --fit`, slope -0.167; n=8, thin - the join needs more same-day overlap to tighten it).

Skew is bounded. It runs until the liability the book is willing to carry is full, then the number is pulled or the
limits are cut - which is why the biggest gaps sit on the least liquid markets.

## 4. Period lines are derived, not modelled

A half or a quarter is not a separate model. It is the full-game number times a constant. Measured across **181 NBA
games**, the first-half total is the full-game total x **0.500** (p10 0.481, p90 0.508). That tightness is
arithmetic, not forecasting.

Consequence, and it is the largest soft spot in the industry: the half and quarter markets inherit every error in
the full-game number, then get held and skewed again. A better full-game fair value is worth more than a period
model, and a period model built on the inherited number is worth less than it looks.

## 5. Live markets are simulated, not re-derived

DraftKings' granted filing (US20240202391A1) prices live same-game parlays by simulating the live event many times
and counting how often both outcomes land together - the odds come from the count, not from a correlation table.
The correlation surface is implicit in the simulator. See `ENGINES_PATENTS.md`.

## What this gives us

1. Reproduce the whole stack in code instead of guessing: `manufacture.py` computes fair -> hold -> skew and reports
   its error against the real posted line.
2. Attack where the constant is thinnest: periods inherit a 0.500 scaling error.
3. Read the skew as intent, not as information: a 40-point money gap is liability, and fading it is fading a book
   balancing a book, not a book that knows something.

## 6. How often the sharp number actually moves

Two snapshots of the Pinnacle board **327 s apart**: 7,504 series with >=2 observations, **41** moved >=1 probability
point, **8** moved >=3, median absolute move **0.00**. Sharp prices are event-driven, not clock-driven - a static
number is the normal state, and a 3-point move inside six minutes is the tail worth reacting to. That is the base
rate any steam model has to beat before its alarms mean anything.
