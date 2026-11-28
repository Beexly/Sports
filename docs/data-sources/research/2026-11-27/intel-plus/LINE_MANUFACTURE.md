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

Fitted across **238-244 distinct same-window game-sides** (`manufacture.py --fit --reproduce`, `book_id != '15'` so
fair value never comes from the book being beaten, after fixing an inverted `participants[0]`/`participants[1]`
`home`/`away` alignment in `pinnacle.py` that previously restricted the join to `n=8` rematch collisions):

| market | joinable game-sides (`n`) | OLS slope per gap pt | 95% CI on slope | intercept | median repro AE | read for a +10 pt money-over-ticket gap |
|---|---|---|---|---|---|---|
| `moneyline` | `238` | `-0.1043` prob pts | `[-0.2088, +0.0002]` | `+2.614` prob pts | `3.332` prob pts | `~1.04` prob pts vs fair (`+2.61` intercept = soft-book half-hold) |
| `spread` | `244` | `-0.0538` pts | `[-0.1096, +0.0020]` | `-0.002` pts | `0.748` pts | `~0.54` pts shade on the spread (`~1/3` of the noisy `n=8` `-0.167` fit) |
| `total` | `244` | `-0.0003` pts | `[-0.0473, +0.0467]` | `-0.693` pts | `0.893` pts | `~0.00` pts (totals move on sharp steam, not public ticket/money splits) |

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
   its error against the real posted line (`engines/skew_fit_summary.json`).
2. Attack where the constant is thinnest: periods inherit a 0.500 scaling error.
3. Read the skew as intent, not as information: a 40-point money gap is liability, and fading it is fading a book
   balancing a book, not a book that knows something.

## 6. How often the sharp number actually moves

- **Original 2-snapshot baseline (`327 s` apart):** `7,504` series with `>= 2` observations, **41** moved `>= 1`
  probability point (`0.546 %`), **8** moved `>= 3` (`0.107 %`), median absolute move **0.00**.
- **Extended 6-snapshot 60 s loop (`pinnacle_snapshot_loop.py --snapshots 6 --interval 60`, `engines/pin_movement_summary.json`):**
  `3,534` main-line rows across `6` timestamps (`300 s` median span, `592` series total) and **574** series with all
  `>= 6` distinct snapshots across `nba`, `nfl`, and `nhl` (after excluding `isAlternate` rungs and separating
  `teamtotal_home` / `teamtotal_away`): **0** moved `>= 1` probability point (**0.0 %**), **0** moved `>= 3` (**0.0 %**),
  median and p90 net absolute move **0.0000** prob pts during the overnight off-slate window (confirming the pre-filter
  `19,456`-row / `0.493 %` count was an alternate-line overwrite artifact).

Sharp prices are event-driven, not clock-driven - a static number is the normal state across six 1-minute polls (~`0.0 %`
overnight to `~0.55 %` active-window move rate), and a 3-point move inside six minutes (`~0.11 %` of active series) is
the tail worth reacting to. That is the base rate any steam model has to beat before its alarms mean anything.
