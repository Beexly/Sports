#!/usr/bin/env python3
"""ladders — collect every strike, price and depth level from Kalshi and Polymarket.

Schema: venue, sport, event_id, market_type, strike, bid, ask, bid_depth, ask_depth, ts.
One row per price level. Re-runnable; rows are appended with a ts so a later run measures drift.

  python3 ladders.py --sport nfl --venue kalshi --max-markets 40
  python3 ladders.py --sport all --venue both
"""
import argparse, gzip, json, pathlib, re, sqlite3, sys, time, urllib.request
import pinnacle as PN

KS = "https://api.elections.kalshi.com/trade-api/v2"
GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
DB = pathlib.Path(__file__).with_name("ladders.db")
SERIES = {
    "nfl": {"KXNFLGAME": "ml", "KXNFLSPREAD": "spread", "KXNFLTOTAL": "total"},
    "nba": {"KXNBAGAME": "ml", "KXNBASPREAD": "spread", "KXNBATOTAL": "total"},
    "nhl": {"KXNHLGAME": "ml", "KXNHLSPREAD": "spread", "KXNHLTOTAL": "total"},
    "mlb": {"KXMLBGAME": "ml", "KXMLBSPREAD": "spread", "KXMLBTOTAL": "total"},
}
POLY_TAG = {"nfl": 450, "nba": 745, "nhl": 899, "mlb": 100381}


def get(url, tries=3, timeout=25):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"accept": "application/json",
                "accept-encoding": "gzip",
                "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0 Safari/537.36"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if (r.headers.get("content-encoding") or "").lower() == "gzip":
                    raw = gzip.decompress(raw)
                return json.loads(raw)
        except Exception:
            if i == tries - 1:
                return None
            time.sleep(1.5 * (i + 1))


def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS ladder(
        venue TEXT, sport TEXT, event_id TEXT, market_type TEXT, strike REAL,
        bid REAL, ask REAL, bid_depth REAL, ask_depth REAL, ts INTEGER, fixture TEXT)""")
    db.execute("CREATE INDEX IF NOT EXISTS l_key ON ladder(event_id, market_type, strike)")
    db.commit()


MON = {m: i + 1 for i, m in enumerate(["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"])}


def fixture_of(event_ticker):
    m = re.match(r"^KX[A-Z0-9]+-(\d{2})([A-Z]{3})(\d{2})([A-Z]{2,6})$", event_ticker.upper())
    if not m:
        return None
    return f"2026-{MON.get(m.group(2), 0):02d}-{m.group(1)}-{m.group(4)}"


def fixture_poly(slug):
    m = re.match(r"^([a-z0-9]+)-([a-z]{2,5})-([a-z]{2,5})-(\d{4})-(\d{2})-(\d{2})$", slug)
    if not m:
        return None
    return f"{m.group(4)}-{m.group(5)}-{m.group(6)}-{m.group(2).upper()}{m.group(3).upper()}"


def classify(ticker, sub):
    t = ticker.upper()
    if "-T" in t and "SPREAD" in t:
        return "spread"
    if "SPREAD" in t:
        return "spread"
    if "TOTAL" in t or "O/U" in (sub or "").upper():
        return "total"
    if any(k in t for k in ("TD", "REC", "YARD", "PASS", "RUSH", "PTS", "REB", "AST", "SO", "HR")):
        return "prop"
    return "ml"


def strike_of(ticker, sub):
    m = re.search(r"(-?\d+(?:\.\d+)?)$", ticker)
    if m:
        return float(m.group(1))
    m = re.search(r"(-?\d+(?:\.\d+)?)", sub or "")
    return float(m.group(1)) if m else None


def kalshi(db, sport, max_markets):
  n = 0
  for s, forced in SERIES[sport].items():
    ev = get(f"{KS}/events?series_ticker={s}&status=open&limit=200") or {}
    for e in ev.get("events", []):
        cur = db.execute("SELECT 1 FROM ladder WHERE venue='kalshi' AND event_id=? AND market_type=? AND ts>?",
                         (e["event_ticker"], forced, int(time.time()) - 900)).fetchone()
        if cur:
            continue
        full = get(f"{KS}/events/{e['event_ticker']}?with_nested_markets=true") or {}
        mk = full.get("event", {}).get("markets", [])[:max_markets]
        eidfx = fixture_of(e["event_ticker"])
        for m in mk:
            ob = get(f"{KS}/markets/{m['ticker']}/orderbook", timeout=15) or {}
            book = ob.get("orderbook_fp") or ob.get("orderbook") or {}
            yes = book.get("yes_dollars") or book.get("yes") or []
            no = book.get("no_dollars") or book.get("no") or []
            if not yes and not no:
                continue
            bid = float(yes[-1][0]) if yes else None
            ask = 1 - float(no[-1][0]) if no else None
            eidfx = fixture_of(e["event_ticker"]) or eidfx
            mt = forced or classify(m["ticker"], m.get("yes_sub_title"))
            st = strike_of(m["ticker"], m.get("yes_sub_title"))
            ts = int(time.time())
            for lvl in yes:
                db.execute("INSERT INTO ladder VALUES('kalshi',?,?,?,?,?,?,?,?,?,?)",
                           (sport, e["event_ticker"], mt, st, float(lvl[0]), ask, float(lvl[1]), None, ts, eidfx))
                n += 1
            for lvl in no:
                db.execute("INSERT INTO ladder VALUES('kalshi',?,?,?,?,?,?,?,?,?,?)",
                           (sport, e["event_ticker"], mt, st, bid, 1 - float(lvl[0]), None, float(lvl[1]), ts, eidfx))
                n += 1
        db.commit()
        print(f"  {e['event_ticker']} markets={len(mk)} rows={n}", flush=True)
  return n


def poly(db, sport, max_markets):
    ev = []
    for off in range(0, 600, 200):
        page = get(f"{GAMMA}/events?tag_id={POLY_TAG[sport]}&limit=100&closed=false&offset={off}"
                   f"&start_date_min=2026-11-20T00:00:00Z&start_date_max=2026-12-10T00:00:00Z") or []
        ev += [e for e in page if e.get("slug","").startswith(sport + "-") and fixture_poly(e["slug"])]
        if len(ev) >= 60 or not page:
            break
    print(f"  poly events {len(ev)}", flush=True)
    n = 0
    for e in ev:
        markets = e.get("markets", [])
        fx = fixture_poly(e.get("slug", ""))
        if not fx:
            continue
        for m in markets[:max_markets]:
            toks = json.loads(m.get("clobTokenIds") or "[]")
            if not toks:
                continue
            book = get(f"{CLOB}/book?token_id={toks[0]}", timeout=15) or {}
            bids, asks = book.get("bids") or [], book.get("asks") or []
            if not bids and not asks:
                continue
            mt = "spread" if "Spread" in m.get("question", "") else "total" if "O/U" in m.get("question", "") else "ml"
            st = strike_of("", m.get("question"))
            ts = int(time.time())
            ask = min((float(a["price"]) for a in asks), default=None)
            for b in bids:
                db.execute("INSERT INTO ladder VALUES('polymarket',?,?,?,?,?,?,?,?,?,?)",
                           (sport, m["id"], mt, st, float(b["price"]), ask, float(b["size"]), None, ts, fx))
                n += 1
            for a in asks:
                db.execute("INSERT INTO ladder VALUES('polymarket',?,?,?,?,?,?,?,?,?,?)",
                           (sport, m["id"], mt, st, None, float(a["price"]), None, float(a["size"]), ts, fx))
                n += 1
        db.commit()
        print(f"  {e.get('slug')} rows={n}", flush=True)
    return n


def pinnacle(db, sport, max_markets):
    """Pinnacle publishes one price per side, no depth, so each side is a single level."""
    n = 0
    for m in PN.matchups(sport):
        fx = None
        try:
            rows = PN.book(m["id"])
        except Exception:
            continue
        ts = int(time.time())
        eid = f"PIN-{m['id']}"
        for i, r in enumerate(rows):
            if i >= max_markets * 2:
                break
            if not (0 < r["implied"] < 1):
                continue
            db.execute("INSERT INTO ladder VALUES('pinnacle',?,?,?,?,?,?,?,?,?,?)",
                       (sport, eid, r["market"], r["line"], round(r["implied"], 4), round(r["implied"], 4), None, None, ts, fx))
            n += 1
        db.commit()
        print(f"  {eid} {m['away'][:12]} at {m['home'][:12]} rows={n}", flush=True)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", default="nfl", choices=list(SERIES) + ["all", "ncaaf"])
    ap.add_argument("--venue", default="both", choices=["kalshi", "polymarket", "pinnacle", "both", "pin"])
    ap.add_argument("--max-markets", type=int, default=40)
    a = ap.parse_args()
    db = sqlite3.connect(DB)
    schema(db)
    sports = list(SERIES) if a.sport == "all" else [a.sport]
    total = 0
    for sp in sports:
        if a.venue in ("kalshi", "both"):
            total += kalshi(db, sp, a.max_markets)
        if a.venue in ("polymarket", "both"):
            total += poly(db, sp, a.max_markets)
        if a.venue in ("pinnacle", "both"):
            total += pinnacle(db, sp, a.max_markets)
    print(f"rows={total} db={DB}")


if __name__ == "__main__":
    main()
