#!/usr/bin/env python3
"""games — persist finished-game scores, so scoring-rate models have something to fit.

The odds capture has prices and the result of one bet; a rates model needs the actual scores of every completed game
in the window, home and away, per date. ESPN's scoreboard carries them and nothing else here does.

  python3 games.py --sports nba nfl nhl ncaaf --from 20261001 --to 20261127
"""
import argparse, datetime, sqlite3, sys, time
import dataset as D

PATH = D.PATH


def fetch(sport, date):
    import json, urllib.request
    url = f"{D.ESPN}/{PATH[sport]}/scoreboard?dates={date}"
    req = urllib.request.Request(url, headers={"accept": "application/json", "user-agent": "g/1"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sports", nargs="+", default=["nba", "nfl", "nhl"])
    ap.add_argument("--to", required=True)
    ap.add_argument("--from", dest="start", required=True)
    ap.add_argument("--db", default="odds.db")
    a = ap.parse_args()

    db = sqlite3.connect(a.db)
    db.execute("PRAGMA busy_timeout=20000")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("""CREATE TABLE IF NOT EXISTS games (
        sport TEXT, date TEXT, event TEXT, home TEXT, away TEXT, home_score INT, away_score INT, total INT, margin INT,
        PRIMARY KEY (sport, date, event))""")

    s = datetime.date.fromisoformat(f"{a.start[:4]}-{a.start[4:6]}-{a.start[6:]}")
    e = datetime.date.fromisoformat(f"{a.to[:4]}-{a.to[4:6]}-{a.to[6:]}")
    days = [(s + datetime.timedelta(days=i)).strftime("%Y%m%d") for i in range((e - s).days + 1)]
    n = 0
    for sport in a.sports:
        for d in days:
            try:
                sb = fetch(sport, d)
            except Exception:
                continue
            for ev in sb.get("events", []):
                c = ev["competitions"][0]
                if not c.get("status", {}).get("type", {}).get("completed"):
                    continue
                t = {x["homeAway"]: x for x in c["competitors"]}
                if "home" not in t or "away" not in t:
                    continue
                hs, as_ = int(t["home"].get("score") or 0), int(t["away"].get("score") or 0)
                db.execute("INSERT OR REPLACE INTO games VALUES (?,?,?,?,?,?,?,?,?)",
                           (sport, d, ev["name"], t["home"]["team"].get("abbreviation", ""),
                            t["away"]["team"].get("abbreviation", ""), hs, as_, hs + as_, hs - as_))
                n += 1
            db.commit()
            time.sleep(0.25)
        print(sport, n)
    print("games", db.execute("select count(*) from games").fetchone()[0])


if __name__ == "__main__":
    main()
