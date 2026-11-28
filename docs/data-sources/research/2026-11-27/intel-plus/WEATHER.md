# Weather against the total

One paragraph: wind and rain move totals and the market is not always fast about it. `weather_impact.py` pulls
the NWS hourly forecast per outdoor stadium, pairs it with the posted total, and applies a stated adjustment
(wind above 10 mph -0.35 per mph, precipitation -1.5 per 100 %, cold +0.12 per degree below 45).

Current board, 2026-11-29:

| game | stadium | forecast | adj | total |
|---|---|---|---|---|
| Chiefs at Bills | Highmark | 40 ?F, 17 mph, 91 % | -3.21 | 46.8 |
| Bears at Lions | Ford Field | indoor | - | 55.9 |
| Broncos at Steelers | Acrisure | 38 ?F, 6 mph, 81 % | -0.38 | 39.6 |

Kansas City at Buffalo is the one to watch: 17 mph with 91 % rain on a 46.8 total is the biggest weather case
on the board.

## Confidence

Low-medium. The coefficients are literature-shaped, not fitted here; the forecasts are real and timestamped.
Indoor venues are excluded by name, not assumption.
