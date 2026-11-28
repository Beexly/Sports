#!/usr/bin/env python3
"""dataset — build a labelled training corpus from the captured books.

One row per (event, market, side, date) with the features the books expose and the outcome as the label. Feeds
any model that has to learn price → result, and doubles as an evaluation set for the shadow book.

  python3 dataset.py --out train.jsonl --sports nba nfl nhl
"""
import argparse, datetime, json, pathlib, sqlite3, sys, urllib.request

ESPN = "https://site.api.espn.com/apis/site/v2/sports"
PATH = {"nba": "basketball/nba", "nfl": "football/nfl", "nhl": "hockey/nhl", "mlb": "baseball/mlb",
        "ncaaf": "football/college-football", "ncaab": "basketball/mens-college-basketball"}


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={"accept": "application/json", "user-agent": "ds/1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def finals(sport, date):
    """date 20261120 -> {home_display: (home_score, away_score, away_display)}"""
    try:
        sb = get(f"{ESPN}/{PATH[sport]}/scoreboard?dates={date}")
    except Exception:
        return {}
    out = {}
    for ev in sb.get("events", []):
        c = ev["competitions"][0]
        if not c.get("status", {}).get("type", {}).get("completed"):
            continue
        teams = {t["homeAway"]: t for t in c["competitors"]}
        h, a = teams.get("home"), teams.get("away")
        if not h or not a:
            continue
        name = h["team"]["displayName"]
        val = (int(h.get("score") or 0), int(a.get("score") or 0), a["team"]["displayName"])
        out[name.split()[-1].lower()] = val
        out[name.split()[0].lower()] = val          # college feeds use city names ("Miami (FL)")
    return out


def implied(american):
    if american is None:
        return None
    return 100 / (american + 100) if american > 0 else -american / (-american + 100)


def label(row, match):
    if match is None:
        return None
    home_s, away_s, _away_name = match
    market = row.get("market")
    side = row.get("side")
    line = row.get("line")
    if market in ("moneyline", "spread"):
        if side not in ("home", "away"):
            return None
        diff = (home_s - away_s) if side == "home" else (away_s - home_s)
        if market == "moneyline":
            return "push" if diff == 0 else int(diff > 0)
        if line is not None:
            margin = diff + line
            return "push" if margin == 0 else int(margin > 0)
        return None
    if market == "total" and line is not None:
        if side not in ("over", "under"):
            return None
        total = home_s + away_s
        if total == line:
            return "push"
        over = (total > line) if side == "over" else (total < line)
        return int(over)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="train.jsonl")
    ap.add_argument("--sports", nargs="+", default=["nba", "nfl", "nhl", "ncaaf", "ncaab"])
    ap.add_argument("--min-books", type=int, default=2)
    a = ap.parse_args()
    db = sqlite3.connect("odds.db")
    rows = db.execute("""SELECT sport, date, event, market, side, AVG(line), AVG(odds),
                                AVG(money_pct), AVG(ticket_pct), COUNT(*)
                         FROM splits WHERE market IN ('moneyline','spread','total')
                         GROUP BY sport, date, event, market, side""").fetchall()
    cache = {}
    n = kept = pushes = 0
    with open(a.out, "w") as f:
        for sport, date, event, market, side, line, odds, money, tickets, books in rows:
            if sport not in a.sports or books < a.min_books or date > datetime.date.today().strftime("%Y%m%d"):
                continue
            n += 1
            if (sport, date) not in cache:
                cache[(sport, date)] = finals(sport, date)
            home_raw = event.split(" at ")[-1]
            home = home_raw.split()[-1].lower()
            m_cache = cache[(sport, date)]
            match = m_cache.get(home) or m_cache.get(home_raw.split()[0].lower().strip("()"))
            y = label({"market": market, "side": side, "line": line}, match)
            if y is None:
                continue
            if y == "push":
                pushes += 1
            rec = {"sport": sport, "date": date, "event": event, "market": market, "side": side,
                   "line": line, "odds": round(odds) if odds else None, "implied": round(implied(odds), 4) if odds else None,
                   "money_pct": round(money, 1) if money is not None else None,
                   "ticket_pct": round(tickets, 1) if tickets is not None else None,
                   "books": books, "y": y}
            f.write(json.dumps(rec) + "\n")
            kept += 1
    print(f"{kept} rows written ({pushes} push) of {n} candidates -> {a.out}")


def side_of(rows, event):
    """Side is carried by the caller loop; helper keeps label() honest for spreads and totals."""
    return "home"


if __name__ == "__main__":
    main()
