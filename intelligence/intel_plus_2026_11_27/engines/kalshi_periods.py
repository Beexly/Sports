#!/usr/bin/env python3
"""kalshi_periods — labelled first-half / period / prop rows from settled Kalshi sports markets.

Prediction markets are used here only as a label+price source for training sports models: each settled market is
one branch of one period or prop ladder, and its candlestick history is the price path that preceded the result.

  python3 kalshi_periods.py --series-pattern 1H --limit-series 40 --per-series 60 --out period_train.jsonl
"""
import argparse, json, sqlite3, sys, time, urllib.request
from datetime import datetime

API = "https://api.elections.kalshi.com/trade-api/v2"
UA = {"accept": "application/json", "user-agent": "kp/1"}


def get(path, tries=3):
    for i in range(tries):
        try:
            r = urllib.request.Request(API + path, headers=UA)
            with urllib.request.urlopen(r, timeout=30) as x:
                return json.load(x)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(1.2 + i)
                continue
            return {}
        except Exception:
            time.sleep(0.5)
    return {}


def series_catalog():
    out, cursor = [], ""
    while True:
        d = get(f"/series?category=Sports&limit=1000" + (f"&cursor={cursor}" if cursor else ""))
        out += [s["ticker"] for s in d.get("series", [])]
        cursor = d.get("cursor")
        if not cursor or len(out) > 6000:
            break
        time.sleep(0.4)
    return out


def settled_markets(series, limit):
    d = get(f"/markets?series_ticker={series}&status=settled&limit={limit}")
    return d.get("markets", [])


def epoch(iso):
    try:
        return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp())
    except Exception:
        return None


def ticker_close_epoch(ticker):
    """Fallback close epoch parsed from Kalshi YYMMMDD[HHMM] ticker token when close_time is absent."""
    import re

    m = re.search(
        r"-(\d{2})(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)(\d{2})(\d{4})?",
        (ticker or "").upper(),
    )
    if not m:
        return None
    yy, mon, dd, hhmm = m.groups()
    hh = hhmm[:2] if hhmm else "23"
    mm = hhmm[2:] if hhmm else "59"
    try:
        dt = datetime.strptime(f"20{yy}-{mon}-{dd}T{hh}:{mm}:00+00:00", "%Y-%b-%dT%H:%M:%S%z")
        return int(dt.timestamp())
    except Exception:
        return None


def resolve_close_ts(market, candles_list=None):
    """Extract integer UTC close timestamp from Kalshi v2 market dict or candle/ticker fallback."""
    m = market or {}
    raw = m.get("close_ts")
    if isinstance(raw, (int, float)) and raw > 0:
        return int(raw)
    for key in ("close_time", "expiration_time", "latest_expiration_time", "settlement_ts"):
        val = m.get(key)
        if isinstance(val, (int, float)) and val > 0:
            return int(val)
        if isinstance(val, str) and val:
            ep = epoch(val)
            if ep:
                return ep
    if candles_list and isinstance(candles_list[-1].get("ts"), (int, float)):
        return int(candles_list[-1]["ts"])
    return ticker_close_epoch(m.get("ticker") or "")


def candles(series, ticker, market=None):
    """Kalshi caps the requested span, so the window is derived from the market's own open/close times."""
    start = epoch((market or {}).get("open_time") or "") or 1790000000
    end = epoch((market or {}).get("close_time") or "") or start + 86400 * 3
    d = get(f"/series/{series}/markets/{ticker}/candlesticks?start_ts={start}&end_ts={end}&period_interval=60")
    out = []
    for c in d.get("candlesticks", []):
        bid = (c.get("yes_bid") or {}).get("close_dollars")
        ask = (c.get("yes_ask") or {}).get("close_dollars")
        if bid is None or ask is None:
            continue
        mid = (float(bid) + float(ask)) / 2
        if mid <= 0:
            continue
        out.append({"ts": c.get("end_period_ts"), "mid": round(mid, 4)})
    return out


DEFAULT_PERIOD_PATTERNS = ("1H", "2H", "1Q", "2Q", "3Q", "4Q", "Q1", "Q2", "Q3", "Q4", "1I", "F5")


def match_period_series(series_list, pattern_spec):
    """Filter Kalshi series tickers by comma-separated period patterns (1H, 1Q..4Q, 1I, F5, or ALL)."""
    spec = (pattern_spec or "1H").strip().upper()
    tokens = DEFAULT_PERIOD_PATTERNS if spec == "ALL" else tuple(t.strip() for t in spec.split(",") if t.strip())
    return [s for s in series_list if any(tok in s.upper() for tok in tokens)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--series-pattern", default="1H", help="Comma-separated tokens (e.g. 1H,1Q,2Q,3Q,4Q,1I,F5 or ALL)")
    ap.add_argument("--limit-series", type=int, default=40)
    ap.add_argument("--per-series", type=int, default=60)
    ap.add_argument("--out", default="period_train.jsonl")
    ap.add_argument("--append", action="store_true", help="Append to --out instead of truncating")
    ap.add_argument("--db", default="odds.db")
    a = ap.parse_args()
    catalog = match_period_series(series_catalog(), a.series_pattern)[:a.limit_series]
    print("series", len(catalog))
    db = sqlite3.connect(a.db, timeout=20.0)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA busy_timeout=20000")
    db.execute("""CREATE TABLE IF NOT EXISTS period_train (
        series TEXT, ticker TEXT, strike REAL, side TEXT, close_ts INTEGER, first_mid REAL, last_mid REAL,
        n_obs INTEGER, result REAL, PRIMARY KEY (ticker))""")
    n = 0
    mode = "a" if a.append else "w"
    with open(a.out, mode) as f:
        for s in catalog:
            for m in settled_markets(s, a.per_series):
                cs = candles(s, m["ticker"], m)
                if not cs:
                    continue
                res = m.get("result")
                if res not in ("yes", "no"):
                    continue
                y = 1.0 if res == "yes" else 0.0
                close_ts = resolve_close_ts(m, cs)
                rec = {"series": s, "ticker": m["ticker"], "strike": m.get("floor_strike"),
                       "side": m.get("yes_sub_title") or "", "close_ts": close_ts,
                       "first_mid": cs[0]["mid"], "last_mid": cs[-1]["mid"], "n_obs": len(cs), "y": y}
                f.write(json.dumps(rec) + "\n")
                db.execute("INSERT OR REPLACE INTO period_train VALUES (?,?,?,?,?,?,?,?,?)",
                           (s, rec["ticker"], rec["strike"], rec["side"], rec["close_ts"],
                            cs[0]["mid"], cs[-1]["mid"], len(cs), y))
                n += 1
            db.commit()
            time.sleep(0.35)
    print("rows", n, "table", db.execute("select count(*) from period_train").fetchone()[0])


if __name__ == "__main__":
    main()
