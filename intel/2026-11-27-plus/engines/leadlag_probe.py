#!/usr/bin/env python3
"""leadlag_probe — poll one fixture on two venues at the same instant, so lag can actually be measured.

`leadlag.py` needs simultaneous series on a shared fixture. Nothing in the general tape provides that, so this
resolves the same game on both venues and writes both sides into tape.db on one 5 s clock.

  python3 leadlag_probe.py --fixtures 2026-11-29-ATLMIN --minutes 12
"""
import argparse, json, pathlib, sqlite3, time, urllib.request

KS = "https://api.elections.kalshi.com/trade-api/v2"
GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0 Safari/537.36"
DB = pathlib.Path(__file__).with_name("tape.db")


def get(url, timeout=15):
    req = urllib.request.Request(url, headers={"accept": "application/json", "user-agent": UA,
                                               "accept-encoding": "gzip"})
    import gzip
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        if (r.headers.get("content-encoding") or "").lower() == "gzip":
            raw = gzip.decompress(raw)
        return json.loads(raw)


def kalshi_side(fixture):
    """fixture 2026-11-29-ATLMIN -> the KXNFLSPREAD event ticker."""
    d, rest = fixture.rsplit("-", 1)
    mm, dd = d[5:7], d[8:10]
    mon = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"][int(mm) - 1]
    ev = f"KXNFLSPREAD-{d[2:4]}{mon}{dd}{rest}"
    out = []
    try:
        mk = get(f"{KS}/events/{ev}?with_nested_markets=true").get("event", {}).get("markets", [])
    except Exception:
        return []
    for m in mk:
        out.append(("kalshi", m["ticker"]))
    return out


def poly_side(fixture):
    d, rest = fixture.rsplit("-", 1)
    slug = f"nfl-{rest[:3].lower()}-{rest[3:].lower()}-{d}"
    try:
        ev = get(f"{GAMMA}/events?slug={slug}")
    except Exception:
        return []
    if not ev:
        return []
    out = []
    for m in ev[0].get("markets", [])[:60]:
        toks = json.loads(m.get("clobTokenIds") or "[]")
        if toks:
            out.append(("polymarket", toks[0]))
    return out


def poll(db, venue, key):
    ts = int(time.time())
    if venue == "kalshi":
        try:
            b = (get(f"{KS}/markets/{key}/orderbook").get("orderbook_fp") or {})
        except Exception:
            return 0
        ys, ns = b.get("yes_dollars") or [], b.get("no_dollars") or []
        if not ys and not ns:
            return 0
        bid = float(ys[-1][0]) if ys else None
        ask = 1 - float(ns[-1][0]) if ns else None
    else:
        try:
            import tape
            return tape.poll_poly(db, key, key)
        except Exception:
            return 0
        bid = ask = None
    db.execute("INSERT INTO tape VALUES(?,?,?,?,?,?,?,?,?)", (ts, venue, key, key, "yes", bid, ask, None, None))
    return 1


def register(rows):
    """Mirror the probed markets into ladders.db so leadlag can join on fixture+strike."""
    import re
    lad = sqlite3.connect(pathlib.Path(__file__).with_name("ladders.db"))
    lad.execute("""CREATE TABLE IF NOT EXISTS ladder(venue TEXT, sport TEXT, event_id TEXT, market_type TEXT,
                    strike REAL, bid REAL, ask REAL, bid_depth REAL, ask_depth REAL, ts INTEGER, fixture TEXT)""")
    n = 0
    for venue, key, fixture, mtype in rows:
        mt = re.search(r"-(?:[A-Z]{2,4})(\d+(?:\.\d+)?)$", key)
        strike = float(mt.group(1)) if mt else None
        if venue == "polymarket":
            try:
                q = get(f"{GAMMA}/markets/{key}").get("question", "")
                m2 = re.search(r"\(([-+]?\d+(?:\.\d+)?)\)", q)
                strike = abs(float(m2.group(1))) if m2 else None
                mtype = "spread" if "Spread" in q else "total" if "O/U" in q else "ml"
            except Exception:
                strike = None
        lad.execute("INSERT INTO ladder VALUES(?,?,?,?,?,NULL,NULL,NULL,NULL,strftime('%s','now'),?)",
                    (venue, "nfl", key, mtype, strike, fixture))
        n += 1
    lad.commit()
    print(f"  registered {n} ladder rows")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixtures", nargs="*")
    ap.add_argument("--minutes", type=float, default=10)
    a = ap.parse_args()
    db = sqlite3.connect(DB, timeout=60)
    pairs, triples = [], []
    if not a.fixtures:
        lad = sqlite3.connect(pathlib.Path(__file__).with_name("ladders.db"))
        shared = [r[0] for r in lad.execute(
            "SELECT fixture FROM ladder WHERE fixture IS NOT NULL GROUP BY fixture "
            "HAVING COUNT(DISTINCT venue)=2 LIMIT 12")]
        print(f"  shared fixtures: {len(shared)}")
        for f in shared:
            for venue, eid, mk in lad.execute(
                    "SELECT DISTINCT venue, event_id, event_id FROM ladder WHERE fixture=? AND venue='kalshi'", (f,)):
                for (t,) in lad.execute("SELECT DISTINCT event_id FROM ladder WHERE fixture=? AND venue='polymarket' LIMIT 8", (f,)):
                    try:
                        toks = json.loads(get(f"{GAMMA}/markets/{t}").get("clobTokenIds") or "[]")
                    except Exception:
                        toks = []
                    if toks:
                        pairs.append(("polymarket", toks[0]))
                        triples.append((f, "polymarket", t))
            for (ev,) in lad.execute("SELECT DISTINCT event_id FROM ladder WHERE fixture=? AND venue='kalshi'", (f,)):
                for series_prefix in ("KXNFLSPREAD", "KXNFLTOTAL"):
                    ev2 = ev.replace(ev.split("-")[0], series_prefix)
                    try:
                        mk = get(f"{KS}/events/{ev2}?with_nested_markets=true").get("event", {}).get("markets", [])[:8]
                    except Exception:
                        mk = []
                    for m in mk:
                        pairs.append(("kalshi", m["ticker"]))
                        triples.append((f, "kalshi", m["ticker"]))
        print(f"  resolved pairs: {len(pairs)}")
    for f in (a.fixtures or []):
        k = kalshi_side(f)
        p = poly_side(f)
        print(f"  {f}: kalshi {len(k)} poly {len(p)}")
        pairs += k + p
    pairs = pairs[:50]
    if not pairs:
        raise SystemExit("no markets resolved")
    if triples:
        register([(v, k, f, "spread") for f, v, k in triples])
    end = time.time() + a.minutes * 60
    n = 0
    while time.time() < end:
        for venue, key in pairs:
            n += poll(db, venue, key)
        db.commit()
        print(f"t={int(time.time())} rows={n}", flush=True)
        time.sleep(4)


if __name__ == "__main__":
    main()
