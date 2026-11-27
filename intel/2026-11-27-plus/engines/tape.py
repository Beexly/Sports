#!/usr/bin/env python3
"""tape — fixed-interval price tape for movement work.

Polls a rotating subset of live markets every N seconds and appends (ts, venue, event, market, side, bid,
ask, bid_size, ask_size). Rotation matters: polling everything every 5 s trips rate limits, so the poller
walks the market list and comes back round.

  python3 tape.py --interval 5 --batch 40 --minutes 240
"""
import argparse, json, pathlib, sqlite3, time, urllib.request

KS = "https://api.elections.kalshi.com/trade-api/v2"
CLOB = "https://clob.polymarket.com"
GAMMA = "https://gamma-api.polymarket.com"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0 Safari/537.36"
DB = pathlib.Path(__file__).with_name("tape.db")


def get(url, timeout=12):
    req = urllib.request.Request(url, headers={"accept": "application/json", "user-agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS tape(
        ts INTEGER, venue TEXT, event TEXT, market TEXT, side TEXT,
        bid REAL, ask REAL, bid_size REAL, ask_size REAL)""")
    db.execute("CREATE INDEX IF NOT EXISTS t_mkt ON tape(market, ts)")
    db.commit()


def kalshi_markets(limit=150):
    out = []
    for series in ("KXNFLSPREAD", "KXNFLTOTAL", "KXNBASPREAD", "KXNBATOTAL", "KXNHLSPREAD", "KXNHLTOTAL"):
        try:
            ev = get(f"{KS}/events?series_ticker={series}&status=open&limit=100")
        except Exception:
            continue
        for e in ev.get("events", []):
            try:
                full = get(f"{KS}/events/{e['event_ticker']}?with_nested_markets=true")
            except Exception:
                continue
            for m in (full.get("event", {}).get("markets") or [])[:12]:
                out.append(("kalshi", e["event_ticker"], m["ticker"]))
                if len(out) >= limit:
                    return out
    return out


def poly_markets(limit=150):
    """Resolve Polymarket CLOB token ids for recent markets we already hold prices for."""
    out = []
    try:
        rows = get(f"{GAMMA}/markets?limit={limit}&closed=false&order=volume24hr&ascending=false")
    except Exception:
        return out
    for m in rows or []:
        toks = json.loads(m.get("clobTokenIds") or "[]")
        if toks:
            out.append(("polymarket", m["id"], toks[0]))
    return out


def poll_poly(db, tok, market):
    try:
        b = get(f"{CLOB}/book?token_id={tok}")
    except Exception:
        return 0
    bids, asks = b.get("bids") or [], b.get("asks") or []
    if not bids and not asks:
        return 0
    ts = int(time.time())
    bids = sorted(bids, key=lambda b: float(b["price"]))
    ask_list = sorted(asks, key=lambda a: float(a["price"]))
    bid = float(bids[-1]["price"]) if bids else None
    ask = float(ask_list[0]["price"]) if ask_list else None
    db.execute("INSERT INTO tape VALUES(?,?,?,?,?,?,?,?,?)",
               (ts, "polymarket", market, market, "yes", bid, ask,
                float(bids[-1]["size"]) if bids else None, float(ask_list[0]["size"]) if ask_list else None))
    return 1


def poll_kalshi(db, mk):
    try:
        ob = get(f"{KS}/markets/{mk}/orderbook")
    except Exception:
        return 0
    b = ob.get("orderbook_fp") or ob.get("orderbook") or {}
    ys = b.get("yes_dollars") or b.get("yes") or []
    ns = b.get("no_dollars") or b.get("no") or []
    if not ys and not ns:
        return 0
    ts = int(time.time())
    bid, bsz = (float(ys[-1][0]), float(ys[-1][1])) if ys else (None, None)
    ask, asz = (1 - float(ns[-1][0]), float(ns[-1][1])) if ns else (None, None)
    db.execute("INSERT INTO tape VALUES(?,?,?,?,?,?,?,?,?)", (ts, "kalshi", mk.rsplit("-", 1)[0], mk, "yes", bid, ask, bsz, asz))
    return 1


def main():
    ap = argparse.ArgumentParser(description="price tape poller")
    ap.add_argument("--interval", type=float, default=5.0)
    ap.add_argument("--batch", type=int, default=40)
    ap.add_argument("--minutes", type=float, default=60)
    a = ap.parse_args()
    db = sqlite3.connect(DB)
    schema(db)
    markets = kalshi_markets() + poly_markets()
    print(f"tracking {len(markets)} markets, interval {a.interval}s", flush=True)
    end = time.time() + a.minutes * 60
    i = rows = 0
    while time.time() < end and markets:
        chunk = [markets[(i + k) % len(markets)] for k in range(a.batch)]
        for venue, ev, mk in chunk:
            if venue == "kalshi":
                rows += poll_kalshi(db, mk)
            elif venue == "polymarket":
                rows += poll_poly(db, mk, ev)
        db.commit()
        i = (i + a.batch) % len(markets)
        print(f"t={int(time.time())} rows={rows}", flush=True)
        time.sleep(max(0.5, a.interval - 1.2))


if __name__ == "__main__":
    main()
