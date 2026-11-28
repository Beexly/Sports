# Steam events

One paragraph: 83 coordinated moves of three or more markets inside 30 seconds, of which **44 (53 %) continued
in the same direction at 120 s**. That hit rate is the difference between steam and noise, and at coin-flip it
says most of what looks like coordination here is a shared headline rather than information.

| metric | value |
|---|---|
| events logged | 83 |
| followed through at 120 s | 44 (53.0 %) |
| median markets per event | 7 |
| window | first ~40 min of tape |

Schema: `steam.db(ts, direction, markets, total_delta, follow_through_120s, created)`.

## Method

A move is any mid change >= 0.3 ? between consecutive samples. Events cluster those moves inside 30 s in one
direction across >= 3 distinct markets, deduplicated so one burst logs once. Follow-through is the mean mid drift
over the next 120 s, signed by direction.

## Reading

53 % is barely better than the 50 % a coin gives, so on this tape steam is a *watch* signal, not an entry. Two
caveats sit under it: the tape mixes venues whose prices move in different increments (Pinnacle in 0.001 steps
against Kalshi in 0.01), and the 30-minute sample is early-season Friday, not a Sunday board.
