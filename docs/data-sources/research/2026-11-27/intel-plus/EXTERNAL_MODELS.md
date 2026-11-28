# External model projections - the second opinion layer

A book price says what the market thinks. A model projection says what a *model* thinks, with a number attached, and
that distinction matters: it is an independent estimate to score our own against and a feature the market price does
not contain.

## BettingPros

Pages at `/nfl/picks/{spread,totals,moneyline}-projections/` publish, per game, the **open line**, the **best
available price**, a model projection, a cover probability and a projection EV. Server-rendered but behind Akamai for
plain curl and client-rendered in a browser context, so the text is captured there and parsed offline
(`engines/bettingpros.py`, fixture `engines/fixtures/bp_totals.txt`, 16 rows parsed from one page).

What parsed cleanly: team pairs, records, open line + price, best line + price, date. What did **not**: the
projection, cover probability and EV columns come back empty on the free view - they are premium-gated per row. The
parser keeps the columns anyway so a subscription view drops straight in.

Sample that shows the shape (NFL Week 12, totals):

```
NYG (6-3-1)  O 47.5 (-110)  O 41.5 (-109)     <- away open vs best
IND (3-8)    U 47.5 (-110)  U 41.5 (-110)
```

Disagreement between their projection and the market is the useful signal; a 6-point gap on a total (47.5 open
against a 41.5 best) is the kind of split worth a second look, and it is exactly the sort of divergence a model
should learn to read rather than an operator's gut.

## Also named, not yet wired

Pickswise, SportsLine and RotoWire all publish projections in the same family. Their value is the same: a stated
number to disagree with. Wire them the same way - capture in browser, parse offline, never scrape live in a model
loop.
