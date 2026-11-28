# Rest and travel

One paragraph: the market prices back-to-backs and is slower on the compound case. `travel_rest.py` builds the
feature table from ESPN schedules — rest days per team, b2b flag, opponent — so the effect can be measured
instead of asserted.

Current NBA sample, 10 days: 142 team-games, 22 with a posted total, mean 224.0. Teams on 3+ days rest show
226.1 across 12 observations; the b2b bucket is still empty in this window because the odds join only covers
22 games.

## What it feeds

A rest differential per matchup, which the totals model can take as a multiplier, and a b2b flag the pick
card can show. The tz-shift term is carried in the row and needs a wider window to earn its own coefficient.

## Confidence

Low-medium. 22 priced games is a shape, not a coefficient. Re-run with `--days 60` once odds history is deeper.
