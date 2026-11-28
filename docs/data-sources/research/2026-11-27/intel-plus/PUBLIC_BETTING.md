# Public betting vs money

One paragraph: Action Network's v2 scoreboard carries, per book and per side, both ticket share and money
share. Tickets-heavy with money-light is the crowd on one side and the sharps on the other; that gap is the
only free public read of positioning available anywhere in this set. `engines/actionnetwork.py` harvests 12
books per fixture and `public_betting_divergence.py` ranks the gaps.

Corpus, 42 dates, 7,370 sides: median gap **0.0 pts**, **672** sides at >=10 pts, **247** at >=20, **95** at >=30,
**42** at >=40. The signal is rare by construction - most sides carry tickets and money in the same proportion.

| event | market | side | tickets | money | price |
|---|---|---|---|---|---|
| Oilers at Maple Leafs | moneyline | - | 85.7 pt gap | - | - |
| Wild at Maple Leafs | moneyline | - | 84.0 pt gap | - | - |
| Penguins at Sabres | moneyline | - | 82.9 pt gap | - | - |

Top 60 with prices: `public_betting.csv`.

Follow-through is not computable from this corpus: Action Network keys an event to one game date, so there is no
later price to compare against within an event. It needs intraday captures, not more dates.

## Method

`bet_info.money.percent` and `bet_info.tickets.percent` are averaged per event/side/date across books; the
gap is `tickets - money`. `follow()` compares the side's implied probability a day later: a positive drift
means the fade was right, negative means the crowd won.

## Confidence

Medium. The percentages are book-reported and cover only the 12 books in the feed; ticket counts include
small stakes, which the money split partly corrects for. Treat a gap as a starting point for a price check,
not a bet.
