#!/usr/bin/env python3
"""steam — coordinated movement across venues and markets inside 30 seconds.

One market moving is noise. Several moving the same way inside a window is steam. Each candidate event is
then scored on what happened next: real steam keeps going, noise reverts. Only the first is tradeable.

  python3 steam.py --window 30 --min-markets 3
  python3 steam.py --json
"""
import argparse, json, pathlib, sqlite3, statistics

DB = pathlib.Path(__file__).with_name("tape.db")


def moves(db, window=30, min_delta=0.005):
    rows = db.execute("""SELECT market, ts, bid, ask FROM tape
                         WHERE bid IS NOT NULL AND ask IS NOT NULL ORDER BY market, ts""").fetchall()
    per = {}
    for m, t, b, a in rows:
        per.setdefault(m, []).append((t, (b + a) / 2))
    out = []
    for m, s in per.items():
        for i in range(1, len(s)):
            d = s[i][1] - s[i - 1][1]
            if abs(d) >= min_delta:
                out.append({"market": m, "ts": s[i][0], "delta": round(d, 4), "dir": 1 if d > 0 else -1})
    return sorted(out, key=lambda x: x["ts"])


def cluster(mv, window=30, min_markets=3):
    evs = []
    for m in mv:
        group = [x for x in mv if abs(x["ts"] - m["ts"]) <= window and x["dir"] == m["dir"]
                 and x["market"] != m["market"]]
        mkts = {m["market"]} | {g["market"] for g in group}
        if len(mkts) >= min_markets:
            evs.append({"ts": m["ts"], "dir": m["dir"], "markets": len(mkts), "total": round(sum(g["delta"] for g in group) + m["delta"], 4)})
    # collapse duplicates inside the same window
    ded, last = [], -1e9
    for e in sorted(evs, key=lambda x: (x["ts"])):
        if e["ts"] - last > window:
            ded.append(e)
            last = e["ts"]
    return ded


def outcome(db, ev, horizon=120):
    after = db.execute("SELECT AVG((bid+ask)/2) FROM tape WHERE ts>? AND ts<=? ",
                       (ev["ts"] + 5, ev["ts"] + horizon)).fetchone()[0]
    before = db.execute("SELECT AVG((bid+ask)/2) FROM tape WHERE ts<=? AND ts>?", (ev["ts"], ev["ts"] - horizon)).fetchone()[0]
    if after is None or before is None:
        return None
    return round((after - before) * ev["dir"] / before * 10000, 1)


def main():
    ap = argparse.ArgumentParser(description="coordinated steam detection")
    ap.add_argument("--window", type=int, default=30)
    ap.add_argument("--min-markets", type=int, default=3)
    ap.add_argument("--min-delta", type=float, default=0.005)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--db", default="steam.db", help="persist events here")
    a = ap.parse_args()
    db = sqlite3.connect(DB)
    evs = cluster(moves(db, a.window, a.min_delta), a.window, a.min_markets)
    for e in evs:
        e["ft120"] = outcome(db, e)
    if a.db:
        import sqlite3 as sq
        sdb = sq.connect(a.db)
        sdb.execute("""CREATE TABLE IF NOT EXISTS steam(ts INTEGER, direction INTEGER, markets INTEGER,
                        total_delta REAL, follow_through_120s REAL, created INTEGER)""")
        for e in evs:
            sdb.execute("INSERT INTO steam VALUES(?,?,?,?,?,strftime('%s','now'))",
                        (e["ts"], e["dir"], e["markets"], e["total"], e["ft120"]))
        sdb.commit()
    real = [e for e in evs if (e["ft120"] or 0) > 0]
    if a.json:
        print(json.dumps(evs, indent=1))
        return
    print(f"persisted {len(evs)} -> {a.db}")
    print(f"{len(evs)} steam events, {len(real)} with same-direction follow-through at 120 s")
    for e in evs[:12]:
        print(f"  t={e['ts']} dir {'+' if e['dir']>0 else '-'} markets {e['markets']:3} ft120 {e['ft120']}")


if __name__ == "__main__":
    main()
