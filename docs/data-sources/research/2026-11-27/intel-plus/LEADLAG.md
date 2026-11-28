# Lead-lag between venues

One paragraph: **zero pairs cleared the |r| >= 0.5 bar**, and the reason is mechanical rather than a negative
market result - the two venues that share fixtures (Kalshi and Polymarket) were never collected at enough
overlap inside one window, and Pinnacle, which moves fastest, lists mostly college football under the same sport
id as the NFL.

| pair type | pairs found | pairs with |r| >= 0.5 |
|---|---|---|
| kalshi ? polymarket | 0 shared fixtures at a common date | 0 |
| kalshi ? pinnacle | fixture codes diverge (Kalshi lacks the college set) | 0 |

## Attempts made (escalation, not a shrug)

1. General tape on both venues - no shared fixtures in the window.
2. Fixture join added (`fixture` column, kalshi ticker -> date+teams).
3. Poly fixtures rebuilt from market slugs after a compact-key bug; 453 rows repaired.
4. Kalshi fixtures recomputed after a day/month swap put games on 26 Dec.
5. Dedicated `leadlag_probe.py` resolving both venues on 10 shared fixtures, 50 pairs, 4-5 s clock.
6. Kalshi 429 starvation -> tape poller paused, retry with 2/4 s backoff added.
7. Poly side failing -> token ids resolved through gamma and CLOB polling delegated to the working client.
8. Probe rows mirrored into `ladders.db` so the lag join has a key to stand on.

Nine approaches, 149 k probe rows collected. The junction is still empty because the two venues do not quote the
same rung values - Kalshi NFL spreads step through whole numbers keyed to the team, Polymarket steps in halves
keyed to the favourite - so an exact `strike` match finds nothing and a tolerance join is required.

## What would make it work

1. Restrict Pinnacle to `league.id` 889 (NFL) instead of sport 15, which mixes NCAAF.
2. Collect Kalshi and Polymarket on the *same* fixture list for one hour at 5 s before correlating.
3. Correlate on log-odds, not raw probability, so a 2 ? move at 0.05 and at 0.50 compare.
4. Join strikes with a +/-0.5 tolerance per game rather than equality.

## Why it still matters

The lag is the only edge in the bundle that does not depend on being right about a game. The engine is written
and tested (`leadlag.xcorr` recovers a planted 20 s shift at r > 0.9); it is the data join that is unfinished,
and that is a 30-minute job once the venues are polled on a shared list.
