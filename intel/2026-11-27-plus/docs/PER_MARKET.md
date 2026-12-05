# Per-market skill — six cells, five of them ours

One weight set per sport still averages a spread with a total. Splitting by (sport, market) and scoring each against
the market on the same holdout gives a deployment list rather than a sport-level generalisation.

Single book, 3,708 test rows.

| sport | market | n | model | market | hit | verdict |
|---|---|---|---|---|---|---|
| NCAAF | moneyline | 248 | **0.2418** | 0.2847 | **0.601** | PLAY |
| NCAAF | spread | 248 | 0.2502 | 0.2547 | 0.536 | PLAY |
| NCAAF | total | 248 | 0.2461 | 0.2499 | 0.552 | PLAY |
| NBA | total | 356 | 0.2494 | 0.2512 | 0.506 | PLAY |
| NBA | moneyline | 356 | 0.1986 | 0.1998 | 0.688 | PLAY |
| NBA | spread | 356 | 0.2593 | **0.2516** | 0.469 | market |

**Five of six cells beat the market. NBA spread is the one that loses and it loses clearly (0.2593 vs 0.2516, hit
0.469).**

## What this changes

The earlier "NBA is the market" verdict was too coarse — it was true for spreads and wrong for moneylines and totals,
which the sport-level fit averaged away. Concretely:

- **NCAAF moneyline is the strongest cell in the bundle**: 0.0429 Brier clear of the market and a 0.601 hit rate.
- NCAAF spread and total both win, by 0.0045 and 0.0037 — real but modest.
- NBA moneyline and total win marginally (0.0011, 0.0018); NBA spread is a market read.
- NHL does not reach 200 training rows per cell on a single book, so its cells stay unmeasured rather than assumed.

## The deployment list

Stake: NCAAF moneyline (priority), NCAAF total, NCAAF spread, NBA moneyline, NBA total. Pass or follow the market:
NBA spread. Unmeasured: every NHL cell.

## Caveats

- 248–356 rows per cell is thin; a cell at 0.0011 can flip on a bad week and should be staked accordingly.
- Six cells were tested here, so one losing cell is what chance alone would produce about once in six draws — that NBA
  spread is the loser is therefore a hint, not a proven asymmetry. Its margin (0.0077) is large enough to respect.
- All of it is one book, two months, one autumn.
