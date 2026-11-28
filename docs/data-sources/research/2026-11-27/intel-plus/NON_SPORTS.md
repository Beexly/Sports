# Non-sports ladders

One paragraph: the same CDF machinery runs on politics, economics and weather, and that is where venue
divergence is largest because almost nobody watches it. `non_sports_ladders.py` harvests the category and calls
`ladder_cdf.py` per event; today's harvest returned only 5 levels across 3 Politics series because the running
tape pollers were saturating Kalshi's rate limit at the same time.

## What exists

- Engine works end to end: category -> series -> markets -> orderbook -> CDF via the same code path as sports.
- Strike ladders on non-sports are structurally identical, so `ladder_cdf`, `arb` and `implied_distribution` all
  apply unchanged.
- Politeness matters: Kalshi 429s at roughly 15 rapid orderbook calls, and three concurrent consumers is enough
  to starve it.

## Biggest divergence, measured elsewhere in this run

The settlement audit found the non-sports end of the book is where sources are worst: of 560 series probed,
`KXUSVIGOV` (5 sources, all dead) is the least verifiable contract on the exchange - a politics-adjacent series
scored 8.5 on the gameability index, the top of 560.

## What to do next

Run the harvest alone (no tape pollers) with `--category Politics --limit 25`, then again for Economics and
Weather, and compare each CDF against the published polling or forecast number. That comparison is the useful
one and it is one scheduling decision away.
