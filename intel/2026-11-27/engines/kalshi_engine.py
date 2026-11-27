#!/usr/bin/env python3
"""kalshi_engine - public order-book, tape and line-movement engine for Kalshi sports markets.

No auth: Kalshi's trade-api v2 serves market data anonymously. Everything here is read-only.

Why this matters for a sportsbook: Kalshi is a *limit order book* on the same games, so it gives
what a sportsbook hides - resting size at every price, who lifted vs who hit (taker_side), open
interest, and minute-by-minute OHLC. That is the actual mechanism behind a line move, not the
post-move number a book publishes.

Subcommands:
  markets  --series KXNFLGAME [--limit N]      list open markets with quotes
  book     --ticker T [--depth N]              one order-book snapshot, normalised
  tape     --ticker T [--limit N]              recent trades with taker side
  history  --series S --days D                 backfill candlesticks into sqlite
  watch    --series S --interval N --minutes M snapshot loop into sqlite
  report   [--db snap.db]                      microstructure report from collected data

Fee model is Kalshi's published taker formula, fees = ceil(0.07 * contracts * P * (1-P)), applied so
any edge printed here is net of fees. Maker fills are free.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("KALSHI_API", "https://api.elections.kalshi.com/trade-api/v2")
UA = "kalshi-engine/1.0"
DB_DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snapshots.db")


# ---------------------------------------------------------------- transport
def get(path: str, **params) -> dict:
    url = API + path
    if params:
        q = "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in params.items() if v is not None)
        url += ("&" if "?" in url else "?") + q
    req = urllib.request.Request(url, headers={"user-agent": UA, "accept": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(2 ** attempt)
                continue
            raise
    raise RuntimeError("rate limited")


# ---------------------------------------------------------------- maths
def fee_usd(contracts: float, price: float) -> float:
    """Kalshi taker fee, rounded up to the next cent (published schedule)."""
    return math.ceil(0.07 * contracts * price * (1 - price) * 100) / 100


def money(x) -> float | None:
    """'0.3200' -> 0.32; None stays None."""
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def normalise_book(ob: dict, depth: int) -> dict:
    """Bids/asks in probability space with cumulative size. Kalshi serves yes/no separately."""
    # Kalshi does not guarantee ordering inside the arrays: best bid is the HIGHEST price on each
    # side, so sort descending before slicing or depth silently starts mid-book.
    yes = sorted(((money(p), float(s)) for p, s in ob.get("yes_dollars", [])),
                 key=lambda x: -x[0])[:depth]
    no = sorted(((money(p), float(s)) for p, s in ob.get("no_dollars", [])),
                key=lambda x: -x[0])[:depth]
    yes_bid = yes[0][0] if yes else None
    yes_ask = (1 - no[0][0]) if no else None
    mid = (yes_bid + yes_ask) / 2 if yes_bid is not None and yes_ask is not None else None
    bid_depth = sum(s for _, s in yes)
    ask_depth = sum(s for _, s in no)
    return {
        "yes_bids": yes, "yes_asks_from_no": [(round(1 - p, 4), s) for p, s in no],
        "yes_bid": yes_bid, "yes_ask": round(yes_ask, 4) if yes_ask is not None else None, "mid": mid,
        "spread": (round(yes_ask - yes_bid, 4)
                   if yes_bid is not None and yes_ask is not None else None),
        "bid_depth": bid_depth, "ask_depth": ask_depth,
        "book_imbalance": (round((bid_depth - ask_depth) / (bid_depth + ask_depth), 4)
                           if bid_depth + ask_depth else None),
    }


# ---------------------------------------------------------------- storage
def open_db(path: str) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS markets(
      ticker TEXT PRIMARY KEY, series TEXT, event TEXT, title TEXT, subtitle TEXT,
      open_ts INTEGER, close_ts INTEGER, status TEXT, rules TEXT);
    CREATE TABLE IF NOT EXISTS quotes(
      ts INTEGER, ticker TEXT, yes_bid REAL, yes_ask REAL, mid REAL, spread REAL,
      bid_depth REAL, ask_depth REAL, imbalance REAL, volume REAL, open_interest REAL,
      last REAL, PRIMARY KEY(ts, ticker));
    CREATE TABLE IF NOT EXISTS tape(
      trade_id TEXT PRIMARY KEY, ts INTEGER, ticker TEXT, price REAL, count REAL,
      taker_side TEXT, block INTEGER);
    CREATE TABLE IF NOT EXISTS candles(
      ticker TEXT, ts INTEGER, open REAL, high REAL, low REAL, close REAL, mean REAL,
      volume REAL, open_interest REAL, PRIMARY KEY(ticker, ts));
    """)
    return db


def remember_market(db: sqlite3.Connection, m: dict, series: str) -> None:
    db.execute(
        "INSERT OR REPLACE INTO markets VALUES(?,?,?,?,?,?,?,?,?)",
        (m["ticker"], series, m.get("event_ticker"), m.get("title"), m.get("yes_sub_title"),
         None, None, m.get("status"), (m.get("rules_primary") or "")[:2000]),
    )


# ---------------------------------------------------------------- commands
def cmd_markets(a) -> None:
    ev = get("/events", series_ticker=a.series, status="open", limit=a.limit, with_nested_markets="true")
    db = open_db(a.db) if a.db else None
    rows = []
    for e in ev.get("events", []):
        for m in e.get("markets", []):
            t = m["ticker"]
            try:
                q = get(f"/markets/{t}/orderbook", depth=a.depth)["orderbook_fp"]
            except Exception:
                q = {}
            b = normalise_book(q, a.depth)
            rows.append({
                "ticker": t, "event": e["event_ticker"], "subtitle": m.get("yes_sub_title"),
                "bid": b["yes_bid"], "ask": b["yes_ask"], "mid": b["mid"], "spread": b["spread"],
                "bid_depth": b["bid_depth"], "ask_depth": b["ask_depth"],
                "oi": money(m.get("open_interest_fp")), "vol": money(m.get("volume_fp")),
                "status": m.get("status"),
            })
            if db:
                remember_market(db, m, a.series)
            time.sleep(0.08)
    w = csv.DictWriter(sys.stdout, fieldnames=list(rows[0].keys()) if rows else ["ticker"])
    w.writeheader()
    w.writerows(rows)
    if db:
        db.commit()


def cmd_book(a) -> None:
    m = get(f"/markets/{a.ticker}")["market"]
    b = normalise_book(get(f"/markets/{a.ticker}/orderbook", depth=a.depth)["orderbook_fp"], a.depth)
    print(json.dumps({"market": {k: m.get(k) for k in
                                 ("ticker", "title", "yes_sub_title", "status", "open_interest_fp",
                                  "volume_fp", "last_price_dollars", "yes_bid_dollars", "yes_ask_dollars")},
                      "book": b}, indent=2))


def cmd_tape(a) -> None:
    d = get("/markets/trades", ticker=a.ticker, limit=a.limit)
    for t in d.get("trades", []):
        print(json.dumps({
            "ts": t["created_time"], "price": money(t.get("yes_price_dollars")),
            "count": money(t.get("count_fp")), "taker_side": t.get("taker_side"),
            "taker_book_side": t.get("taker_book_side"), "block": t.get("is_block_trade"),
        }))


def cmd_history(a) -> None:
    db = open_db(a.db)
    end = int(time.time())
    start = end - a.days * 86400
    n = 0
    for e in get("/events", series_ticker=a.series, status="open", limit=a.limit,
                 with_nested_markets="true").get("events", []):
        for m in e.get("markets", []):
            remember_market(db, m, a.series)
            try:
                c = get(f"/series/{a.series}/markets/{m['ticker']}/candlesticks",
                        start_ts=start, end_ts=end, period_interval=a.interval)
            except Exception as exc:
                print(f"skip {m['ticker']}: {exc}", file=sys.stderr)
                continue
            for k in c.get("candlesticks", []):
                p = k.get("price", {})
                db.execute("INSERT OR REPLACE INTO candles VALUES(?,?,?,?,?,?,?,?,?)", (
                    m["ticker"], k["end_period_ts"], money(p.get("open_dollars")),
                    money(p.get("high_dollars")), money(p.get("low_dollars")),
                    money(p.get("close_dollars")), money(p.get("mean_dollars")),
                    money(k.get("volume_fp")), money(k.get("open_interest_fp"))))
                n += 1
            db.commit()
            time.sleep(0.1)
    print(f"candles: {n}")


def cmd_watch(a) -> None:
    db = open_db(a.db)
    deadline = time.time() + a.minutes * 60
    ticks = 0
    while time.time() < deadline:
        ev = get("/events", series_ticker=a.series, status="open", limit=a.limit,
                 with_nested_markets="true")
        ts = int(time.time())
        for e in ev.get("events", []):
            for m in e.get("markets", []):
                remember_market(db, m, a.series)
                t = m["ticker"]
                try:
                    ob = get(f"/markets/{t}/orderbook", depth=a.depth)["orderbook_fp"]
                except Exception:
                    continue
                b = normalise_book(ob, a.depth)
                db.execute("INSERT OR REPLACE INTO quotes VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (
                    ts, t, b["yes_bid"], b["yes_ask"], b["mid"], b["spread"],
                    b["bid_depth"], b["ask_depth"], b["book_imbalance"],
                    money(m.get("volume_fp")), money(m.get("open_interest_fp")),
                    money(m.get("last_price_dollars"))))
                try:
                    for tr in get("/markets/trades", ticker=t, limit=20).get("trades", []):
                        db.execute("INSERT OR IGNORE INTO tape VALUES(?,?,?,?,?,?,?)", (
                            tr["trade_id"], int(time.mktime(time.strptime(
                                tr["created_time"][:19], "%Y-%m-%dT%H:%M:%S"))),
                            t, money(tr.get("yes_price_dollars")), money(tr.get("count_fp")),
                            tr.get("taker_side"), int(bool(tr.get("is_block_trade")))))
                except Exception:
                    pass
                time.sleep(a.pace)
        db.commit()
        ticks += 1
        print(f"tick {ticks} ts={ts}", file=sys.stderr)
        time.sleep(max(0, a.interval - a.pace * 0))


# ---------------------------------------------------------------- report
def cmd_report(a) -> None:
    db = open_db(a.db)
    q = db.execute("""
      SELECT m.ticker, m.title, m.subtitle,
             count(x.mid) n,
             min(x.mid) lo, max(x.mid) hi,
             avg(x.spread) spread, avg(x.bid_depth) bd, avg(x.ask_depth) ad,
             sum(x.volume) vol, max(x.open_interest) oi
      FROM markets m LEFT JOIN quotes x ON x.ticker=m.ticker
      GROUP BY m.ticker HAVING n > 0""").fetchall()
    print(f"{'ticker':44} {'n':>3} {'lo':>5} {'hi':>5} {'move':>6} {'spread':>6} {'bidD':>8} {'askD':>8} {'fee@mid':>7} {'flag'}")
    for tk, title, sub, n, lo, hi, sp, bd, ad, vol, oi in sorted(q, key=lambda r: -(r[5] or 0)):
        move = (hi - lo) if lo is not None and hi is not None else 0
        mid = (lo + hi) / 2 if lo is not None else 0
        fee = fee_usd(1, mid)
        flag = []
        if move and mid and move / mid > 0.15:
            flag.append("STEAM")
        if sp and sp > 0.06:
            flag.append("WIDE")
        if bd and ad and min(bd, ad) < 500:
            flag.append("THIN")
        print(f"{tk:44} {n:3d} {lo if lo is not None else 0:5.2f} {hi if hi is not None else 0:5.2f} "
              f"{move:6.3f} {(sp or 0):6.3f} {(bd or 0):8.0f} {(ad or 0):8.0f} {fee:7.3f} {','.join(flag)}")
    print("\ntaker-side skew (who is lifting):")
    for tk, side, c in db.execute(
            "SELECT ticker, taker_side, sum(count) FROM tape GROUP BY ticker, taker_side "
            "ORDER BY 3 DESC LIMIT 15"):
        print(f"  {tk:44} {side:3} {c:10.1f}")
    print("\ncrossed / negative-spread ticks (arb vs the book's own quote):")
    for tk, n in db.execute("SELECT ticker, count(*) FROM quotes WHERE spread < 0.01 GROUP BY ticker"):
        print(f"  {tk:44} {n}")


def cmd_moves(a) -> None:
    """Rank every market by probability displacement over a window, with the volume behind it."""
    db = open_db(a.db)
    since = int(time.time()) - a.window * 60
    rows = db.execute("""
      SELECT ticker, min(ts), max(ts), count(*) FROM candles
      WHERE ts >= ? GROUP BY ticker HAVING count(*) > 2""", (since,)).fetchall()
    out = []
    for tk, t0, t1, n in rows:
        cs = [r[0] for r in db.execute(
            "SELECT close FROM candles WHERE ticker=? AND ts>=? AND close IS NOT NULL ORDER BY ts",
            (tk, since))]
        if len(cs) < 3:
            continue
        move = cs[-1] - cs[0]
        vol = db.execute("SELECT coalesce(sum(volume),0) FROM candles WHERE ticker=? AND ts>=?",
                         (tk, since)).fetchone()[0] or 0
        out.append((abs(move), move, tk, cs[0], cs[-1], vol, n))
    print(f"{'ticker':44} {'from':>5} {'to':>5} {'move':>6} {'vol':>12} {'candles':>7}")
    for _, move, tk, f, t, vol, n in sorted(out, reverse=True)[:a.top]:
        print(f"{tk:44} {f:5.2f} {t:5.2f} {move:+6.3f} {vol:12.0f} {n:7d}")
    if out and out[0][0] >= a.threshold:
        print(f"\nSTEAM: {out[0][2]} moved {out[0][1]:+.3f} in {a.window} min")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--db", default=DB_DEFAULT)
    sub = p.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("markets"); m.add_argument("--series", default="KXNFLGAME")
    m.add_argument("--limit", type=int, default=40); m.add_argument("--depth", type=int, default=5)
    m.set_defaults(fn=cmd_markets)

    b = sub.add_parser("book"); b.add_argument("--ticker", required=True)
    b.add_argument("--depth", type=int, default=10); b.set_defaults(fn=cmd_book)

    t = sub.add_parser("tape"); t.add_argument("--ticker", required=True)
    t.add_argument("--limit", type=int, default=50); t.set_defaults(fn=cmd_tape)

    h = sub.add_parser("history"); h.add_argument("--series", default="KXNFLGAME")
    h.add_argument("--days", type=int, default=2); h.add_argument("--interval", type=int, default=60)
    h.add_argument("--limit", type=int, default=40); h.set_defaults(fn=cmd_history)

    w = sub.add_parser("watch"); w.add_argument("--series", default="KXNFLGAME")
    w.add_argument("--interval", type=float, default=15.0); w.add_argument("--minutes", type=float, default=5)
    w.add_argument("--pace", type=float, default=0.15); w.add_argument("--depth", type=int, default=10)
    w.add_argument("--limit", type=int, default=40); w.set_defaults(fn=cmd_watch)

    r = sub.add_parser("report"); r.set_defaults(fn=cmd_report)

    v = sub.add_parser("moves"); v.add_argument("--window", type=int, default=720)
    v.add_argument("--top", type=int, default=15); v.add_argument("--threshold", type=float, default=0.03)
    v.set_defaults(fn=cmd_moves)

    a = p.parse_args()
    a.fn(a)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:      # `| head` closes stdout early
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(0)
