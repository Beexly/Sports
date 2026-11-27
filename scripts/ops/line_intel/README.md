# Sportsbook & Exchange Intel Engines (`scripts/ops/line_intel`)

Read-only extraction and pricing math utilities over public order books and sportsbook boards. Built and verified 2026-11-27.

> **Compliance & Clearance Notice (`polymarket-hold` & `clearance-registry`):**
> In `apps/web/lib/data-sources/source-router.ts`, `kalshi-public` (`cleared: false`) and `polymarket-gamma` (`cleared: false`, `COMPLIANCE HOLD`) remain **uncleared** for production auto-selection, cron scheduling, or commercial display/storage without counsel-approved registry grants. These scripts are strictly **read-only offline/research analysis utilities** — never production ingestion cron adapters.

## Module Inventory

| File | Purpose | State |
|---|---|---|
| `kalshi_engine.py` | Order book, trade tape with taker side, 1-minute OHLC history, movement ranking, published fee model | **VERIFIED** |
| `polymarket_engine.py` | Gamma market index + CLOB order book + Kalshi disagreement score (`TIGHT`/`SOFT`/`SPLIT`) | **VERIFIED** (research-only; `polymarket-gamma` on compliance hold) |
| `triangulate.py` | Depth-weighted consensus from two independent order books joined with Covers codes | **VERIFIED** (research-only) |
| `spread_model.py` | Handicap <-> moneyline conversion with push handling and intra-book inconsistency detection | **VERIFIED** |
| `line_model.py` | Empirical half-point margin ladder CDF, hold + skew reconstruction, posted-vs-fair gap | **VERIFIED** (research-only) |
| `hunt.py` | Ranks posted book prices against exchange half-point ladders and flags internal ML/spread splits | **VERIFIED** (research-only) |
| `covers_engine.py` | Per-game spread, total, and public betting split from Covers matchups | **VERIFIED** |
| `edge_engine.py` | Four de-vig methods (multiplicative, additive, power, Shin 1992), Kelly, CLV ledger, cross-venue scan | **VERIFIED** |
| `join_books.py` | Joins Kalshi mids, Caesars prices, and Covers splits on normalized `(away, home)` team pairs | **VERIFIED** |

## Reference Book Usage (Read-Only CLI)

```sh
python3 kalshi_engine.py markets --series KXNFLGAME
python3 kalshi_engine.py book --ticker KXNFLGAME-26NOV27DENPIT-PIT
python3 kalshi_engine.py tape --ticker KXNFLGAME-26NOV27DENPIT-PIT --limit 50
python3 kalshi_engine.py --db hist.db history --series KXNFLGAME --days 2
python3 kalshi_engine.py --db hist.db moves --window 2880
python3 kalshi_engine.py --db snap.db watch --minutes 30
python3 kalshi_engine.py --db snap.db report
```

Kalshi published taker fee schedule: `ceil(0.07 * contracts * P * (1 - P) * 100) / 100` (applied in `fee_usd()`). Maker fills default to free (`M = 0`).

## De-vig, Conversion & Divergence CLI

```sh
python3 edge_engine.py devig --odds 1.877,1.952
python3 edge_engine.py scan --file joint.json --bankroll 1000 --kelly 0.25
python3 edge_engine.py clv --add "DEN@PIT|DEN|caesars|1.4167|0.685" --report
python3 spread_model.py from-book --home -4.5 --total 37 --ml-home 1.4167 --ml-away 2.98
python3 line_model.py build --fair-home 0.685 --hold 0.045 --public-home 0.67
```

## Notes

- Everything in this directory is read-only: no account credentials, no cookies, no login, no bet execution.
- Kalshi event codes follow `KX<SPORT>GAME-<YYMonDD><AWAY><HOME>-<TEAM>`.
- Covers exposes live score updates via `scoreboards-ws.covers.com/live/scores-hub`.
