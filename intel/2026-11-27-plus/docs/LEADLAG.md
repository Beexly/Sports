# Lead-lag between venues

One paragraph: **zero pairs cleared the |r| ≥ 0.5 bar**, and the reason is mechanical rather than a negative
market result — the two venues that share fixtures (Kalshi and Polymarket) were never collected at enough
overlap inside one window, and Pinnacle, which moves fastest, lists mostly college football under the same sport
id as the NFL.

| pair type | pairs found | pairs with |r| ≥ 0.5 |
|---|---|---|
| kalshi ↔ polymarket | 0 shared fixtures at a common date | 0 |
| kalshi ↔ pinnacle | fixture codes diverge (Kalshi lacks the college set) | 0 |

## What would make it work

1. Restrict Pinnacle to `league.id` 889 (NFL) instead of sport 15, which mixes NCAAF.
2. Collect Kalshi and Polymarket on the *same* fixture list for one hour at 5 s before correlating.
3. Correlate on log-odds, not raw probability, so a 2 ¢ move at 0.05 and at 0.50 compare.

## Why it still matters

The lag is the only edge in the bundle that does not depend on being right about a game. The engine is written
and tested (`leadlag.xcorr` recovers a planted 20 s shift at r > 0.9); it is the data join that is unfinished,
and that is a 30-minute job once the venues are polled on a shared list.
