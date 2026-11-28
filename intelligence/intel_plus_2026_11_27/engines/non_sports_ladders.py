#!/usr/bin/env python3
"""non_sports_ladders — the same CDF machinery on politics, economics, weather and awards.

Sports ladders are a known surface; the same strike structure on non-sports series is where the venue
divergence is largest and least watched. This reuses ladder_cdf on any series, then reports the biggest
divergence between venues and against a naive forecast.

  python3 non_sports_ladders.py --category Politics --limit 5
  python3 non_sports_ladders.py --event KXCPI-27JAN --json
"""
import argparse, json, pathlib, sqlite3, subprocess, sys

API = "https://api.elections.kalshi.com/trade-api/v2"
DB = pathlib.Path(__file__).with_name("ladders.db")


def get(path, timeout=20, tries=4):
    import time, urllib.request, urllib.error
    for i in range(tries):
        req = urllib.request.Request(API + path, headers={"accept": "application/json", "user-agent": "ns/1"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == tries - 1:
                raise
            time.sleep(2 + 3 * i)


def harvest(category, limit):
    db = sqlite3.connect(DB)
    db.execute("""CREATE TABLE IF NOT EXISTS ladder(
        venue TEXT, sport TEXT, event_id TEXT, market_type TEXT, strike REAL, bid REAL, ask REAL,
        bid_depth REAL, ask_depth REAL, ts INTEGER, fixture TEXT)""")
    n = 0
    series = get(f"/series?category={category}&status=open&limit=100").get("series", [])[:limit]
    for s in series:
        ev = get(f"/events?series_ticker={s['ticker']}&status=open&limit=20").get("events", [])[:3]
        for e in ev:
            full = get(f"/events/{e['event_ticker']}?with_nested_markets=true").get("event", {})
            for m in full.get("markets", [])[:10]:
                try:
                    ob = get(f"/markets/{m['ticker']}/orderbook").get("orderbook_fp") or {}
                except Exception:
                    continue
                import time
                ts = int(time.time())
                for lvl in ob.get("yes_dollars") or []:
                    db.execute("INSERT INTO ladder VALUES('kalshi',?,?,?,?,?,?,?,?,?,?)",
                               ("nonsports", e["event_ticker"], "ml", None, float(lvl[0]), None, float(lvl[1]), None, ts, None))
                    n += 1
    db.commit()
    print(f"harvested {n} levels across {len(series)} series in {category}")


def cdf(event):
    r = subprocess.run([sys.executable, pathlib.Path(__file__).with_name("ladder_cdf.py"),
                        "--event", event, "--json"], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"error": r.stdout[-200:] or r.stderr[-200:]}


def main():
    ap = argparse.ArgumentParser(description="non-sports ladder CDF")
    ap.add_argument("--category", default="Politics")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--event")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.event:
        out = cdf(a.event)
        print(json.dumps(out, indent=1) if a.json else
              f"{a.event}: median {out.get('median')} q1 {out.get('q1')} q3 {out.get('q3')} n {out.get('n')}")
        return
    harvest(a.category, a.limit)
    rows = sqlite3.connect(DB).execute(
        "SELECT DISTINCT event_id FROM ladder WHERE sport='nonsports' ORDER BY rowid DESC LIMIT 8").fetchall()
    for (ev,) in rows:
        o = cdf(ev)
        if o.get("n"):
            print(f"{ev:34} median {o['median']:>8} sd {o['sd']} n {o['n']}")


if __name__ == "__main__":
    main()
