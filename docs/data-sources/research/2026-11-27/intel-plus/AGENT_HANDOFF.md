# Handoff - for the CLI coding agent

Read this first, then `INDEX.md`, then `WORKFLOW.md`. Everything is on branch `intel/2026-11-27-plus` under the PR;
nothing here is a sketch that needs re-deriving.

## The one paragraph

A sportsbook intelligence and modelling bundle. It measures how prices are manufactured (fair number -> hold -> skew
-> limit), captures the prices themselves, labels a training corpus from results, and scores models against the
market. Prediction markets are a price and label source only - the target is sports, not markets.

## Laws - break these and the work is wrong

1. **Fair value never comes from the book being beaten.** Use the order book or the sharp book. De-vigging the
   target measures margin, not truth.
2. **A password is a lead until it survives MFA.** Success is a cookie, token or grant.
3. **A session is not access until it is replayed and proven.**
4. **Labels come from the result, never a later price.**
5. **Push is its own class** on spreads and totals - never map it to a loss.
6. **Report the shortfall with the rate.** Never redefine the target quietly.
7. **Additive only.** No removing or regressing an existing engine, doc or test.
8. **Statuses are VERIFIED / WORKED-ONCE / BLOCKED / THEORY.** Nothing aspirational unlabelled.
9. No API keys in artefacts; `[REDACTED]`.

## Environment

- Plain x86-64 Linux, 4 cores, ~19 GB free. Python 3.14 at `python3`. Scratch under `/opt/data/cache/scratch`.
- `odds.db`, `ladders.db`, `tape.db` live beside the engines; run engines from `engines/`.
- GitHub token in `/tmp/tok`; org `beexly`, repo `sports`. Push with `/opt/data/work/push_plus.py --root
  plus/intel/2026-11-27-plus --prefix intel/2026-11-27-plus --branch intel/2026-11-27-plus --msg "..." -- <paths>`
  (paths relative to this directory's parent of `plus/`; it skips `-journal`/`-wal`/`-shm`).
- Postgres mirror: `DATABASE_URL` from `/opt/data/.env` (`NEON_DATABASE_URL`), loader `/opt/data/pgvenv/bin/python
  pg_load.py --db odds.db --tables ... --schema intel --replace`.

## Run order that works

```
cd engines
python3 tests/test_books.py && python3 tests/test_ladders.py && python3 tests/test_props.py   # gate
python3 pinnacle_periods.py --sports nba nfl nhl          # sharp fair + periods
python3 dataset.py --out train.jsonl --min-books 3         # labels
python3 model_baseline.py --data train.jsonl --holdout-after 20261110
python3 kalshi_periods.py --series-pattern 1H --limit-series 40 --out period_train.jsonl
python3 parlay_corr.py --min-events 5
python3 manufacture.py --fit --reproduce
```

## Traps already paid for - do not rediscover

- **Kalshi candlesticks reject a wide window.** Derive `start_ts`/`end_ts` from the market's own `open_time` and
  `close_time`; anything outside returns zero candles. Bid/ask fields are `yes_bid.close_dollars` /
  `yes_ask.close_dollars`, already floats - not `bid.close`.
- **Kalshi settlement payload is `{"series": {...}}`**, not the top-level object; prop text is in `product_metadata`.
- **`api.draftkings.com` 403s every curl, including `curl_cffi` impersonating Chrome.** Block is IP reputation.
  Browser context or nothing. `contests/v1/contests/{id}?format=json` answers unauthenticated; `draftgroups` calls
  are CORS-blocked to a bare page fetch.
- **Action Network's `period` parameter is inert** - `1h` and `1q` return the full-game lines. Period prices come
  from Pinnacle (`period` 1 = first half).
- **BetUS needs the `sec-ch-ua` trio plus `sec-fetch-*`**; UA alone is a 403.
- **`at-least-once` joins:** team nicknames collide across leagues (`Rangers` NHL and MLB) - the sport is part of
  every join key.
- `statistics.mean(generator_of_ones)` returns 1.0 - use `sum(...)/len(...)` for hit rates.

## What to build next, in priority order

1. **De-vigged baseline.** `model_baseline.py` currently scores against raw implied, so part of its win is vig
   removal. Acceptance: a de-vigged market baseline exists and the model's edge is reported against it.
2. **Skew fit on a real sample.** `manufacture.py --fit` has n=8 because the join needs same-day overlap; current
   slope -0.167. Acceptance: n >= 200 per market, slope re-reported with a confidence interval.
3. **Pinnacle snapshot loop** writing `pin_hist` every 60 s for a full slate, so movement features have history
   across an entire pre-game window. Acceptance: >= 6 snapshots per market, base rate recomputed.
4. **Period labels at scale** - quarters and MLB `1i`/`f5` patterns through `kalshi_periods.py`. Acceptance: >= 5 k
   period rows, balance reported.
5. **DK draftables via page state** - read `window.mvcVars.draftables` on `/draft/entry/*` and persist. Acceptance:
   a real player pool file with salary and position, and `dfs.py` runs on it.
6. **Ownership corpus** - post-lock contest standings pulled and parsed so ownership is a label, not a proxy.
7. **GSE**: apply the three patches in `GSE_FIXES.md` (ingest route, health trim, 401 over blind 307) and re-run
   the audit script, recording before/after.

## Definition of done for any task

Runs here, writes a real artefact, has a test or a reproduced number, updates `INDEX.md`, and states its own
shortfall in the doc it touches.
