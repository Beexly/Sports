# Prop sources — five checked, one open

The offer was five targets. Four are walls, one is a door, and the door is the best prop feed we have had.

| target | access | verdict |
|---|---|---|
| propfinder.app | 200 but 300 KB of marketing shell, data behind login | BLOCKED — needs an account |
| scores24.live | 200, server-rendered | scores and fixtures only, no props |
| playerprops.ai/predictor | 200 shell, **API open behind it** | **WORKS** — see below |
| sportsbook.fanduel.com player props | 403 to curl | known Akamai wall, in-page only |
| sportsbook.draftkings.com player props | 403 to curl | known IP wall |

## The open endpoint

```
GET https://playerprops.ai/api/betprops/v2/predictor/event-predictions
    ?dateFrom=…&dateTo=…&league=NBA
```

1.1 MB for one NBA slate: every event, every player, and for each stat **every book's line with both sides** —
FanDuel, DraftKings, BetMGM, BetRivers, ESPN Bet, Hard Rock, Fanatics, Underdog, PrizePicks — plus `riMinutes`,
`isB2B`, `injuryStatus` and two defensive-rank fields.

That matters because DraftKings and FanDuel are the two books whose prop prices we could not reach directly, and this
carries both. 11,439 quotes over 2,325 player-stats in the first pull.

## Who is soft, measured properly

Naive comparison against a consensus makes the hold look like edge. De-vigging inside each book first, then measuring
the deviation from the cross-book fair, removes it:

| book | props | mean deviation from consensus | sd |
|---|---|---|---|
| BetMGM | 879 | **+0.18 %** | 1.46 |
| Hard Rock | 1,376 | +0.07 % | **0.55** |
| DraftKings | 1,191 | +0.05 % | 1.04 |
| ESPN Bet | 1,129 | +0.01 % | 0.63 |
| BetRivers | 653 | −0.12 % | 1.63 |
| FanDuel | 1,042 | **−0.25 %** | 0.93 |
| Fanatics | 75 | −0.33 % | 0.99 |

BetMGM prices overs highest against consensus and is the first place to look for a bet; FanDuel is the toughest on
overs and the last. Hard Rock has the tightest dispersion (0.55 sd) — it agrees with the market most, so it is the best
fair-value reference of the nine rather than the best place to bet.

## What this changes in our prop model

Fair value for props no longer depends on Kalshi alone. Cross-book de-vig over nine books is a stronger fair than any
single venue, and it is now captured per player, per stat, per line. The Kalshi corpus stays as the **settled label**
source; this becomes the **price** source.

## Next, in order

1. Mirror the feed on a schedule so line movement on props has history.
2. Grade our own prop model against cross-book fair, not against a single book.
3. Re-run the limit study (`PROPS_SHARP.md`) against these prices: the sharp-limit signal was points vs rebounds, and
   nine books give a per-book version of the same question.
