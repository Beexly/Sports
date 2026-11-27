# sportsbook intel engines

Read-only extraction and pricing maths over seven US/offshore/event books. Built and run 2026-11-27.

## What is here

| File | Purpose | State |
|---|---|---|
| `kalshi_engine.py` | order book, trade tape with taker side, 1-minute OHLC history, movement ranking, fee model | **VERIFIED** end to end |
| `covers_engine.py` | per-game spread, total and public betting split | **VERIFIED** |
| `edge_engine.py` | four de-vig methods, Kelly, CLV ledger, cross-venue scan | **VERIFIED** (maths unit-tested by hand) |
| `join_books.py` | joins Kalshi mids + Caesars prices + Covers splits on team pair | **VERIFIED** |
| `polymarket_engine.py` | second sharp venue: Gamma market index + CLOB book, disagreement score | **VERIFIED** |
| `triangulate.py` | depth-weighted consensus from two order books, TIGHT/SOFT/SPLIT banding | **VERIFIED** |
| `spread_model.py` | handicap <-> moneyline conversion with push handling, intra-book inconsistency | **VERIFIED** |
| `line_model.py` | derives the fair ladder, rebuilds hold+skew pricing, measures the gap | **VERIFIED** |
| `hunt.py` | ranks every posted price against the ladder, flags internal ML/spread splits | **VERIFIED** |
| `caesars` adapter | tab payload with markets, selection prices and internal metadata | **VERIFIED** via browser session |
| `fanduel` adapter | `getMarketPrices?priceHistory=1` returns book-side line history | **PARTIAL** — endpoint confirmed, Akamai blocks curl |
| `draftkings` adapter | `sportscontent/v1` family | **BLOCKED** from this IP (Akamai 403) |
| `betus` adapter | `sb-client-api.betus.com.pa/api/v1/` is open from curl; odds path not yet found | **PARTIAL** |
| `underdog` adapter | play.underdogsports.com is a Webflow shell; app API not exposed | **PARTIAL** |

## Why Kalshi is the reference book

Kalshi is a real limit order book on the same games, and it publishes what a sportsbook hides:
resting size at every price, who lifted and who hit (`taker_side`), open interest, and one-minute OHLC.
That is the mechanism of a line move, not the post-move number a book chooses to show you.

```sh
python3 kalshi_engine.py markets --series KXNFLGAME          # board with depth + imbalance
python3 kalshi_engine.py book --ticker KXNFLGAME-26NOV27DENPIT-PIT
python3 kalshi_engine.py tape --ticker KXNFLGAME-26NOV27DENPIT-PIT --limit 50
python3 kalshi_engine.py --db hist.db history --series KXNFLGAME --days 2
python3 kalshi_engine.py --db hist.db moves --window 2880    # displacement ranking
python3 kalshi_engine.py --db snap.db watch --minutes 30
python3 kalshi_engine.py --db snap.db report                 # spread / depth / skew census
```

Fees are Kalshi's published taker schedule, `ceil(0.07 * contracts * P * (1-P) * 100)/100`, applied in
`fee_usd()` so every edge printed is net. Maker fills are free.

## De-vig and edge

`edge_engine.py` implements multiplicative, additive, power and Shin (1992). They disagree on purpose —
multiplicative is biased to the favourite, additive to the dog, power keeps longshot bias, and Shin is the
only one that estimates the informed share.

Fair probability in `scan` comes from the **Kalshi mid**, not from de-vigging the book you are beating.
De-vigging a book against itself always returns exactly `-vig/2` and hides every real edge; that is the
mistake to avoid.

```sh
python3 edge_engine.py devig --odds 1.877,1.952        # all four methods, side by side
python3 edge_engine.py scan --file joint.json --bankroll 1000 --kelly 0.25
python3 edge_engine.py clv --add "DEN@PIT|DEN|caesars|1.4167|0.685" --report
```

## FanDuel line history (the valuable one)

`smp.nj.sportsbook.fanduel.com/api/sports/fixedodds/readonly/v1/getMarketPrices?priceHistory=1` is a POST
taking `{"marketIds": [...]}`. Market ids come from
`sportsbook.fanduel.com/api/content-managed-page?page=CUSTOM&customPageId=nfl&_ak=FhMFpcPWXMeyZxOx`.
Both need Akamai cookies, so drive them from a warm browser tab:

```js
fetch('https://sportsbook.fanduel.com/api/content-managed-page?...&_ak=FhMFpcPWXMeyZxOx',
      {headers:{'x-sportsbook-region':'NJ'}})
  .then(r => r.json()).then(d => Object.keys(d.attachments).filter(k => k.startsWith('PRICE:')))
```

## App-side extraction (for endpoints the web hides)

`hbctool` is installed (`/opt/data/.local/bin/hbctool`) and disassembles Hermes bytecode, which is what a
React Native sportsbook ships. Pipeline:

```sh
unzip app.apk 'assets/index.android.bundle'     # Hermes bundle
hbctool disasm index.android.bundle out/       # -> out/instruction.hasm
grep -oE 'https?://[a-zA-Z0-9./_-]+' out/instruction.hasm | sort -u
```

Blocker here is only APK sourcing: the APKPure `d.apkpure.com/b/APK/<id>` path 404s from this host and
`pip install apkeep` has no wheel. Any of `apkcombo`, a warm APKPure session, or an APK pulled by hand
unblocks it.

## Notes

- Everything is read-only, no account, no login, no bet placed.
- Kalshi ids are `KX<SPORT>GAME-<YYMonDD><AWAY><HOME>-<TEAM>`; the suffix is the side you are pricing.
- Covers exposes a SignalR hub at `scoreboards-ws.covers.com/live/scores-hub` for live scores, and
  `/sports/game/<id>` per game.
- Polymarket and Kalshi widgets are already embedded on Covers, so the two venues are being compared
  publicly there already.
