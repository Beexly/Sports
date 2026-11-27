# Public betting vs money

One paragraph: Action Network's v2 scoreboard carries, per book and per side, both ticket share and money
share. Tickets-heavy with money-light is the crowd on one side and the sharps on the other; that gap is the
only free public read of positioning available anywhere in this set. `engines/actionnetwork.py` harvests 12
books per fixture and `public_betting_divergence.py` ranks the gaps.

Current board, 2026-11-29, gap ≥ 15 points of tickets over money:

| event | market | side | tickets | money | price |
|---|---|---|---|---|---|
| Raiders at Browns | moneyline | home | 78.0 % | 58.0 % | −233 |
| Warriors at Trail Blazers | spread | home | 77.0 % | 59.0 % | −109 |
| Patriots at Chargers | moneyline | away | 70.0 % | 55.0 % | −133 |

Three of 1,050 rows clear the 15-point bar, so the signal is rare rather than constant — which is what a real
positioning gap looks like. Follow-through needs a second day of prices and fills in as the harvest grows.

## Method

`bet_info.money.percent` and `bet_info.tickets.percent` are averaged per event/side/date across books; the
gap is `tickets − money`. `follow()` compares the side's implied probability a day later: a positive drift
means the fade was right, negative means the crowd won.

## Confidence

Medium. The percentages are book-reported and cover only the 12 books in the feed; ticket counts include
small stakes, which the money split partly corrects for. Treat a gap as a starting point for a price check,
not a bet.
