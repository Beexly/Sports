# Kickoff snapshot — DEN@PIT, 13:38 UTC

Captured with `books/prekick.py` into `prekick.db` **134 Polymarket rows across 67 distinct markets**
plus both venues' moneylines. It is not just the game line: per-quarter and per-half totals ladders,
per-quarter moneylines, both-teams-to-score-by-quarter. That is a full period-level distribution of the
game frozen before kickoff — the raw material for period pricing, not only the full-game number.

## State at freeze

| venue | Denver | Pittsburgh |
|---|---|---|
| Kalshi | bid 0.68 / ask 0.69, mid 0.685 | 0.315 |
| Polymarket | bid 0.68 / ask 0.69, 2.28M bid depth, mid 0.685 | 0.315 |

Two books, same number, both sides deep. No drift in the last 20 minutes — so the Caesars moneyline at
0.7059 is not a stale-quote artefact, it is their price against a tight public consensus.

## Picks frozen for grading

```
Pittsburgh Steelers +4.5   fair 49.50  posted 51.22   -3.36%   (pass, recorded anyway)
Over 37.0                  fair 49.75  posted 51.92   -4.18%   (pass, recorded anyway)
```

Both negative, so the honest call on this specific game is **pass** — Caesars is on top of it. The
value tonight is on the three Sunday spreads (TB -2.5 +6.4%, SF -2.5 +4.0%, MIN -6.5 +3.5%), not here.

## Scoring harness ready

`books/settle.py` grades the frozen picks two ways: result, and CLV against the close. Known limitation
to fix: the close lookup matches on the side name, so a spread price can be compared against a
moneyline mid — correct for the moneyline, approximate for spreads. Fix is to store a market key in
`picks` at freeze time.

```
$ python3 settle.py --event "Denver Broncos at Pittsburgh Steelers" --home 22 --away 20
final 20-22  margin +2 (home)
record 1-1  (sample of 2 - not an edge until 200)
```
