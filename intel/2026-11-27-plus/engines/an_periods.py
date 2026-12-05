#!/usr/bin/env python3
"""an_periods — capture period and derivative markets, not just the full game.

Action Network resolves a period in the request and returns that period's lines under the same envelope, so a
recursive walk of markets[book][period][market] yields full-game, half, quarter and (MLB) first-inning /
first-five lines with the public splits attached.

  python3 an_periods.py --sport nba --date 20261120 --periods event first_half first_quarter
  python3 an_periods.py --sport mlb --from 20260901 --to 20260920 --periods event first_inning first_five_innings
"""
import argparse, datetime, json, sqlite3, time, urllib.request

BOOKS = "15,30,75,123,69,71,68,66,122,76,23,24"
BASE = "https://api.actionnetwork.com/web/v2/scoreboard"
# accepted by the API: event, 1h/2h, 1q-4q, 1p-3p (hockey), 1i/f5 (MLB)
PERIODS = ["event", "1h", "2h", "1q", "2q", "3q", "4q", "1p", "2p", "3p", "1i", "f5"]


def get(url):
    req = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0", "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS periods (
        ts INTEGER, sport TEXT, date TEXT, event TEXT, event_id INTEGER, period TEXT, market TEXT,
        side TEXT, line REAL, odds INTEGER, money_pct REAL, ticket_pct REAL, book_id INTEGER,
        PRIMARY KEY (date, event_id, period, market, side, book_id))""")


def harvest(db, sport, date, periods):
    n = 0
    for period in periods:
        try:
            d = get(f"{BASE}/{sport}?date={date}&period={period}&bookIds={BOOKS}")
        except Exception as e:
            print(f"  {period}: {e}")
            continue
        for g in d.get("games", []):
            for book, pdata in (g.get("markets") or {}).items():
                for mtype, sides in (pdata.get("event") or {}).items():
                    for s in sides:
                        bi = s.get("bet_info") or {}
                        db.execute("""INSERT OR REPLACE INTO periods
                            (ts, sport, date, event, event_id, period, market, side, line, odds,
                             money_pct, ticket_pct, book_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                                   (int(time.time()), sport, date, f"{g['away_team_id']}@{g['home_team_id']}",
                                    g["id"], period, mtype, s.get("side"), s.get("value"), s.get("odds"),
                                    (bi.get("money") or {}).get("percent"), (bi.get("tickets") or {}).get("percent"),
                                    int(book)))
                        n += 1
        db.commit()
        time.sleep(0.4)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", required=True)
    ap.add_argument("--date")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    ap.add_argument("--periods", nargs="+", default=PERIODS)
    a = ap.parse_args()
    db = sqlite3.connect("odds.db")
    init(db)
    if a.date:
        dates = [a.date]
    else:
        s = datetime.date.fromisoformat(f"{a.start[:4]}-{a.start[4:6]}-{a.start[6:]}")
        e = datetime.date.fromisoformat(f"{a.end[:4]}-{a.end[4:6]}-{a.end[6:]}")
        dates = [(s + datetime.timedelta(days=i)).strftime("%Y%m%d") for i in range((e - s).days + 1)]
    total = 0
    for d in dates:
        got = harvest(db, a.sport, d, a.periods)
        total += got
        print(f"{a.sport} {d}: {got}")
    print("rows", total, "table periods",
          db.execute("select count(*) from periods").fetchone()[0])


if __name__ == "__main__":
    main()
