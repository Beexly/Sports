#!/usr/bin/env python3
"""pinnacle_periods — period prices from the sharpest book, de-vigged, as training ground truth.

Full game and first half (and any other period the feed exposes) for every matchup on the board, stored per side
with the raw American price and the no-vig fair probability. Prediction markets are not needed for this: the
sharp book *is* the fair value, and its price history is the label source for every softer book.

  python3 pinnacle_periods.py --sports nba nfl nhl --out periods_pin.csv
"""
import argparse, csv, sqlite3, sys, time
import pinnacle as P

PERIOD = {0: "event", 1: "1h", 2: "2h", 3: "1q", 4: "2q", 5: "3q", 6: "4q", 7: "1p", 8: "2p", 9: "3p"}


def norm_type(t):
    t = str(t).lower().replace("_", "").replace("-", "")
    for k in ("moneyline", "spread", "teamtotal", "total"):
        if k in t:
            return k
    return None


def devig(pairs):
    """pairs = [(designation, american)] -> fair prob per designation, proportional de-vig."""
    imp = {d: (100 / (a + 100) if a > 0 else -a / (-a + 100)) for d, a in pairs if a}
    s = sum(imp.values())
    return {d: v / s for d, v in imp.items()} if s else {}


def run(sports, out_path, db_path="odds.db"):
    db = sqlite3.connect(db_path, timeout=20.0)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA busy_timeout=20000")
    db.execute("""CREATE TABLE IF NOT EXISTS pin_periods (
        ts INTEGER, sport TEXT, event TEXT, period TEXT, market TEXT, side TEXT, line REAL, price INTEGER,
        fair REAL, PRIMARY KEY (event, period, market, side))""")
    rows = []
    for sport in sports:
        try:
            ms = P.matchups(sport)
        except Exception as e:
            print(sport, "matchups failed:", e)
            continue
        print(sport, len(ms), "matchups", flush=True)
        for m in ms:
            try:
                raw = P.get(f"/matchups/{m['id']}/markets/related/straight")
            except Exception:
                continue
            by_key = {}
            for mk in raw:
                if mk.get("isAlternate"):
                    continue
                t = norm_type(mk.get("type"))
                if not t:
                    continue
                if t == "teamtotal":
                    team_side = str(mk.get("team") or mk.get("side") or "").strip().lower()
                    if not team_side:
                        continue
                    t = f"teamtotal_{team_side}"
                per = PERIOD.get(mk.get("period"), str(mk.get("period")))
                sides_here = []
                seen_desig = set()
                for pr in mk.get("prices", []):
                    d, p = pr.get("designation"), pr.get("price")
                    if p is None or d is None:
                        continue
                    d_str = str(d)
                    if d_str in seen_desig:
                        continue
                    seen_desig.add(d_str)
                    sides_here.append((d_str, int(p), pr.get("points")))
                if len(sides_here) == 2 and (per, t) not in by_key:
                    by_key[(per, t)] = sides_here
            for (per, t), sides in by_key.items():
                fair = devig([(d, p) for d, p, _ in sides])
                for d, p, pts in sides:
                    db.execute("INSERT OR REPLACE INTO pin_periods VALUES (?,?,?,?,?,?,?,?,?)",
                               (int(time.time()), sport, m["id"], per, t, d, pts, p, fair.get(d)))
                    rows.append({"sport": sport, "event": m["id"], "period": per, "market": t, "side": d,
                                 "line": pts, "price": p, "fair": round(fair.get(d, 0), 5)})
            db.commit()
            time.sleep(0.1)
    db.commit()
    if out_path:
        with open(out_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["sport"])
            w.writeheader()
            w.writerows(rows)
    print("rows", len(rows), "table", db.execute("select count(*) from pin_periods").fetchone()[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sports", nargs="+", default=["nba", "nfl", "nhl"])
    ap.add_argument("--out", default="periods_pin.csv")
    ap.add_argument("--db", default="odds.db")
    a = ap.parse_args()
    run(a.sports, a.out, a.db)


if __name__ == "__main__":
    main()
