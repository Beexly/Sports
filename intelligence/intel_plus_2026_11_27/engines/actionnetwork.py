#!/usr/bin/env python3
"""actionnetwork — odds and public betting splits across twelve books.

The v2 scoreboard carries, per book and per side, `bet_info.money.percent` and `bet_info.tickets.percent`.
That is the public-money surface no other free endpoint exposes. Rows land in odds.db (`splits` table).

  python3 actionnetwork.py --sport nfl --dates 20261123,20261126
  python3 actionnetwork.py --sport nfl --days 7 --out splits.json
"""
import argparse, datetime, json, pathlib, sqlite3, subprocess, sys

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
BOOKS = "15,30,68,69,71,75,76,123,1006,1005,972,1903"
DB = pathlib.Path(__file__).with_name("odds.db")


DIVISION_PARAM = {"ncaaf": "&division=FBS", "ncaab": "&division=D1"}


def fetch(sport, date):
    div = DIVISION_PARAM.get(sport, "")
    url = (f"https://api.actionnetwork.com/web/v2/scoreboard/{sport}"
           f"?bookIds={BOOKS}&periods=event{div}&date={date}")
    r = subprocess.run(["curl", "-s", "-m", "40", "-A", UA, "-H", "accept: application/json", url],
                       capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {}


def rows_from(payload, sport, date):
    out = []
    for g in payload.get("games", []):
        teams = {t["id"]: t.get("display_name") or t.get("abbr") for t in g.get("teams", [])}
        away = teams.get(g.get("away_team_id"), "?")
        home = teams.get(g.get("home_team_id"), "?")
        ev = f"{away} at {home}"
        for book, blob in (g.get("markets") or {}).items():
            event = blob.get("event") or {}
            for mtype in ("moneyline", "spread", "total"):
                for o in event.get(mtype) or []:
                    bi = o.get("bet_info") or {}
                    out.append({
                        "book_id": book, "event": ev, "market": mtype, "side": o.get("side"),
                        "line": o.get("value"), "odds": o.get("odds"),
                        "money_pct": (bi.get("money") or {}).get("percent"),
                        "ticket_pct": (bi.get("tickets") or {}).get("percent"),
                        "sport": sport, "date": date})
    return out


def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS splits(
        book_id TEXT, event TEXT, market TEXT, side TEXT, line REAL, odds INTEGER,
        money_pct REAL, ticket_pct REAL, sport TEXT, date TEXT)""")
    db.commit()


def main():
    ap = argparse.ArgumentParser(description="Action Network odds + public splits")
    ap.add_argument("--sport", default="nfl")
    ap.add_argument("--dates", help="comma separated YYYYMMDD")
    ap.add_argument("--days", type=int, default=1)
    ap.add_argument("--out", default=str(DB))
    a = ap.parse_args()
    if a.dates:
        dates = a.dates.split(",")
    else:
        today = datetime.date.today()
        dates = [(today + datetime.timedelta(days=i)).strftime("%Y%m%d") for i in range(a.days)]
    db = sqlite3.connect(a.out)
    schema(db)
    total = 0
    for d in dates:
        rows = rows_from(fetch(a.sport, d), a.sport, d)
        for r in rows:
            db.execute("INSERT INTO splits VALUES(?,?,?,?,?,?,?,?,?,?)",
                       (r["book_id"], r["event"], r["market"], r["side"], r["line"], r["odds"],
                        r["money_pct"], r["ticket_pct"], r["sport"], r["date"]))
        db.commit()
        total += len(rows)
        print(f"  {d}: {len(rows)} rows", flush=True)
    print(f"rows={total}")


if __name__ == "__main__":
    main()
