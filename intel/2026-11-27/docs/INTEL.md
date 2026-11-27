# Book-by-book intel, 2026-11-27

Seven targets, all read-only. Nothing purchased, nothing logged into.

## Summary

| Book | What opened | What did not | Value |
|---|---|---|---|
| Kalshi | full order book, tape, 1-min OHLC, OI, fees — no auth | — | highest: the only public *sharp* probability |
| Covers | spread, total, public betting split per game, live-score SignalR | — | consensus sentiment at zero cost |
| Caesars | whole NFL board with triple-format prices + internal market metadata | WAF blocks curl; needs browser | a book to beat, with `hasMovingLines` flags |
| FanDuel | `getMarketPrices?priceHistory=1` confirmed | Akamai blocks curl | book-side *history*, their own movement |
| DraftKings | endpoint family known | Akamai 403 from this IP | parked |
| BetUS | `sb-client-api.betus.com.pa/api/v1/` open, RFC7807 errors, menu endpoint | odds path unresolved | worth another pass |
| Underdog | marketing shell only | app API not exposed on web | commercial, not technical |

## What the data actually says

**Denver @ Pittsburgh, 2026-11-27.** Kalshi moved DEN from 0.64 to 0.69 over two days on 3.1M contracts
while open interest on that side climbed 609k to 3.1M. PIT went 0.36 to 0.32 on 791k. The book is
ask-heavy at the touch (imbalance -0.84, 14.9M resting on the ask against 1.3M on the bid), which is what
a one-sided public game looks like from the sharp side.

**Caesars priced the same game about 2 points off it.** Caesars moneyline DEN 1.4167 (70.6% raw) against a
Kalshi mid of 0.685. Across the whole board Caesars sits 0.8% to 3.8% worse than the Kalshi mid on every
side — measured, not estimated:

```
Arizona Cardinals      fair 25.50  book 26.32   -0.82%   pub 61
Tampa Bay Buccaneers   fair 60.50  book 61.39   -0.89%   pub 33
Minnesota Vikings      fair 75.50  book 76.47   -0.97%   pub 27
...
Washington Commanders  fair 74.50  book 78.26   -3.76%   pub 39
```

The spread is the product: the books that are *closest* to Kalshi (Arizona, Tampa) are the ones where the
market is efficient, and the ones 3%+ off (Washington) are where a sharp takes the other side.

**Covers splits disagree with the sharp line often enough to matter.** 67% of the public on Pittsburgh at
-4.5 while the Kalshi price drifts the other way; 73% on Minnesota; 69% on Baltimore. Consensus at 65%+
against a line moving away is the classic fade, and it is free to read.

## How these books actually make a line

1. **A sharp origin price** (Pinnacle/Circa class) plus a margin, then the book skews the margin toward the
   side it wants. That skew is what the Kalshi book makes visible: `hasMovingLines`, ask-heavy depth, and a
   tape where nearly every print is a taker lifting the same side.
2. **Exposure management, not prediction.** The price is moved to balance liability. Covers' consensus is
   the public half of that equation; Kalshi's book is the money half.
3. **Limit and delay structures.** `spOffered` on Caesars spread markets marks the ones they will not price
   to a stake, and `cashoutAvailable` shows where they would rather buy you out than settle.
4. **Fee/margin shape.** Caesars holds roughly 4.5% on a two-way spread and 2-4% on moneyline; Kalshi
   charges `0.07*P*(1-P)` per contract, which at 0.50 is 1.75 cents, i.e. ~3.5% round trip — their books
   are not a free lunch either, which is why the fee is in the model.

## Price-quality ladder observed today

Kalshi mid  <  Caesars ML  <  Covers consensus. That means a GSE scanner should treat Kalshi as the fair
line and Covers as the crowd line, and never as the reverse.

## Customer base and partnerships (commercial surface, verified)

- `advertising@coversmedia.com` and `press@covers.com` — Covers rents audience and syndicates content; a
  de-vig/CVL feed is exactly what their product page already tries to do with Kalshi and Polymarket widgets.
- `media@underdogsports.com` — Underdog is **exiting North Carolina sportsbook markets on 2026-12-17**
  (their own banner). Every NC customer is up for grabs in three weeks; that is a dated acquisition window,
  and GSE's free `/ev` top-3 is a credible landing offer.
- Kalshi takes the same games as every book, so a GSE page that shows Kalshi-vs-book divergence is
  syndication-ready content, not just an internal tool.

## What GSE should build, in order

1. **Kalshi as a fair-line feed.** A scheduled `kalshi_engine.py watch` around the games on the board, with
   `moves` alerting on displacement, gives you a sharp reference nobody else publishes for free.
2. **Divergence page.** `join_books.py` + `edge_engine.py scan` already produce it. Filter to `|edge| > 2%`
   and publish "line is X points off the market" per game.
3. **CLV ledger from day one.** `edge_engine.py clv` records taken price and closing price; the 200-play
   calibration law needs that data and it can only be collected forwards.
4. **Consensus panel from Covers.** Public % against your sharp number is the story readers engage with.
5. Only then widen to FanDuel history for movement charts (needs the Akamai-cookie session).

## Caveats

- Kalshi mids snap to a 1-cent grid and thin markets gap; treat a mid with under ~2k resting size as soft.
- Kalshi is a different *instrument* than a spread bet: moneyline probability is not the same as -4.5 cover
  probability. Compare like markets or convert through the spread distribution.
- Covers consensus is a sample of their users, not of handle. Directionally useful, not a liability figure.
- Caesars region here is Colorado (`/regions/us/locations/co/`); swap the segment for another state and the
  board changes.
- FanDuel's `_ak` key `FhMFpcPWXMeyZxOx` is public in their bundle and rotates rarely, but it is not an
  auth substitute — Akamai `_abck` is what actually gates requests.

---

# Engine: how the line is actually made, and where it breaks

## The four steps, reconstructed

A posted price is built from: a sharp fair value, a hold spread across both sides, a skew toward the
public liability, and a line move when the skew can no longer absorb flow. `line_model.py build` does
steps 1-3 arithmetically so the arithmetic is inspectable rather than folklore:

```
fair 50.50/49.50  hold target 4.50%  public 33%
skew -2.55 pts toward the public side
posted 1.992 (-99) / 1.842 (-84)   realised hold 4.500%
bettor EV per $100: home +0.60  away -8.84
```

That is the whole game. The public side gets the shorter price, the other side is lengthened just
enough to pull money back, and the hold guarantees the book's edge regardless of result. A book that
skews past its hold starts paying the sharp side - which is measurable.

## The fair distribution, taken from the book's competitors

Polymarket lists a half-point ladder per game (306 markets on one NFL fixture), which is nothing less
than the market's own CDF of the margin. `line_model.py derive` reads it straight:

```
-4.5  0.5050  1.980  -98     <- Broncos fair price at the line Caesars posts
-3.5  0.5450  1.835  -83
-2.5  0.6350  1.575  -57
```

No normal approximation, no sigma guessing - the distribution is empirical.

## Where Caesars breaks, measured

**One: their own moneyline disagrees with their own spread on 7 of 16 games.** `ML implies -7.5,
posted -4.5` on Denver is a 3-point gap inside a single book; the worst is Cincinnati at 5.5 points.
The pattern is systematic, not noise: the moneyline carries their honest number and the spread is
being used as a liability tool. The stale side is the trade.

**Two: two independent venues agree against them.** Kalshi 0.685 and Polymarket 0.685 (bid 0.68 /
ask 0.69, 2.28M on the bid) versus a Caesars ML of 0.7059. Two order books agreeing to the point is
as close to a true price as exists publicly, and Caesars is two points short of it.

**Three: three spreads are behind the ladder by more than the hold:**

```
Tampa Bay -2.5     fair 55.00  posted 51.69   +6.40%
San Francisco -2.5 fair 52.50  posted 50.50   +3.97%
Minnesota -6.5     fair 52.50  posted 50.74   +3.47%
```

The hold on a two-way spread here is about 4.5%, so +6.4% is past the margin, not inside it.

## Getting ahead of them, operationally

1. Poll the ladder continuously (Polymarket CLOB + Kalshi book both serve depth), not the book.
2. `hunt.py` re-scores every posted price against the ladder and ranks by distance; alerts fire on
   edge > hold, not on absolute movement.
3. Watch the internal gap: when the book's own ML implies a handicap 2+ points from its posted line,
   the shorter of the two is the one about to move.
4. Prove it with CLV, not with wins. `edge_engine.py clv` exists for exactly this and is the only
   number that survives a small sample.
