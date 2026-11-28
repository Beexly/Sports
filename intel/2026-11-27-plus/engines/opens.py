#!/usr/bin/env python3
"""opens — capture opening numbers against the current best price, per game.

The opening number is the book's first opinion and the best price is where the market is now; the gap between them is
the movement, and it is the only public view of the open→now direction. Sources that publish an explicit open column
are rare, which is why this exists as its own capture rather than a field on the odds tables.

  python3 opens.py --text bp_totals.txt --sport nfl --market total
"""
import argparse, csv, sqlite3, time

import bettingpros


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True)
    ap.add_argument("--sport", required=True)
    ap.add_argument("--market", required=True, choices=["spread", "total", "moneyline"])
    ap.add_argument("--db", default="odds.db")
    ap.add_argument("--out", default="opens.csv")
    a = ap.parse_args()

    rows = bettingpros.parse(open(a.text).read(), a.sport, a.market)
    db = sqlite3.connect(a.db)
    db.execute("PRAGMA busy_timeout=20000")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("""CREATE TABLE IF NOT EXISTS opens (
        ts INTEGER, sport TEXT, market TEXT, team TEXT, opponent TEXT, open_line TEXT, open_odds TEXT,
        best_line TEXT, best_odds TEXT, moved INTEGER, PRIMARY KEY (sport, market, team))""")

    moved = 0
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["team"])
        w.writeheader(); w.writerows(rows)

    for r in rows:
        m = 1 if (r["open"] != r["best"] and r["best"]) else 0
        moved += m
        db.execute("INSERT OR REPLACE INTO opens VALUES (?,?,?,?,?,?,?,?,?,?)",
                   (int(time.time()), a.sport, a.market, r["team"], r["opponent"] or "", r["open"],
                    r["open_odds"] or "", r["best"] or "", r["best_odds"] or "", m))
    db.commit()
    print(f"{len(rows)} rows, {moved} with a line move between open and best")


if __name__ == "__main__":
    main()
