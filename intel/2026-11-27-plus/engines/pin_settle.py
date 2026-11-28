#!/usr/bin/env python3
"""pin_settle - grade Pinnacle prop snapshots against ESPN box scores.

Pinnacle rows carry the fixture (date, away, home), so a price ties to exactly one game. Markets are Pinnacle's
"Total <stat>" strings, mapped explicitly: anything unmapped is reported, never silently skipped.
"""
import argparse, sqlite3, time

import prop_settle as PS

SPORT = {"nhl": ("hockey", "nhl"), "nba": ("basketball", "nba"), "nfl": ("football", "nfl"),
         "cfb": ("football", "college-football")}

MARKET = {
    "nhl": {"Total Goals": "Goals", "Total Assists": "Assists", "Total Points": "Points",
            "Total Shots On Goal": "Shots on Goal", "Total Saves": "Saves", "Total Hits": "Hits",
            "Total Blocked Shots": "Blocks", "Total Goals Against": "Goals Against"},
    "nba": {"Total Points": "Points", "Total Rebounds": "Rebounds", "Total Assists": "Assists",
            "Total Three Point Shots Made": "3-PT Made", "Total Steals": "Steals",
            "Total Blocked Shots": "Blocks", "Total Turnovers": "Turnovers"},
    "nfl": {"Total Passing Yards": "Pass Yards", "Total Touchdown Passes": "Pass TDs",
            "Total Rushing Yards": "Rush Yards", "Total Rushing Attempts": "Rush Attempts",
            "Total Receptions": "Receptions", "Total Receiving Yards": "Receiving Yards",
            "Total Touchdown Receptions": "Receiving TDs", "Total Tackles": "Tackles",
            "Total Sacks": "Sacks", "Total Field Goals": "Field Goals"},
}


def nfl(group, labels, vals):
    d = {str(k).strip(): v for k, v in zip(labels, vals)}
    g = (group or "").lower()
    o = {}
    pairs = {"passing": (("passingYards", "Pass Yards"), ("passingTouchdowns", "Pass TDs"),
                         ("interceptions", "Interceptions Thrown")),
             "rushing": (("rushingYards", "Rush Yards"), ("rushingAttempts", "Rush Attempts"),
                         ("rushingTouchdowns", "Rush TDs")),
             "receiving": (("receptions", "Receptions"), ("receivingYards", "Receiving Yards"),
                           ("receivingTouchdowns", "Receiving TDs"), ("longReception", "Longest Reception")),
             "defensive": (("totalTackles", "Tackles"), ("sacks", "Sacks"))}.get(g, ())
    for src, dst in pairs:
        if PS.num(d.get(src)) is not None:
            o[dst] = PS.num(d[src])
    if g == "kicking":
        fg = d.get("fieldGoalsMade/fieldGoalAttempts")
        if isinstance(fg, str) and "/" in fg:
            o["Field Goals"] = PS.num(fg.split("/")[0])
    return o


def players(sport, league, event):
    js = PS.get(f"https://site.api.espn.com/apis/site/v2/sports/{sport}/{league}/summary?event={event}")
    out = []
    for team in (js or {}).get("boxscore", {}).get("players", []) or []:
        for grp in team.get("statistics", []) or []:
            labels = grp.get("keys") or grp.get("names") or grp.get("labels") or []
            for ath in grp.get("athletes", []) or []:
                nm = (ath.get("athlete") or {}).get("displayName")
                if nm and labels and ath.get("stats"):
                    out.append((nm, grp.get("name"), labels, ath["stats"]))
    return out


def norm(s):
    return "".join(ch for ch in (s or "").lower() if ch.isalnum())


def find_event(sb, away, home):
    for e in (sb or {}).get("events", []) or []:
        comps = (e.get("competitions") or [{}])[0].get("competitors") or []
        names = {norm(c.get("team", {}).get("displayName")) for c in comps}
        if norm(away) in names and norm(home) in names:
            return e.get("id")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snaps", default="pin_snaps.db")
    ap.add_argument("--out", default="props.db")
    ap.add_argument("--before", default=None, help="only settle dates before this YYYY-MM-DD")
    a = ap.parse_args()
    snaps = sqlite3.connect(a.snaps, timeout=30)
    db = sqlite3.connect(a.out, timeout=30)
    db.execute("PRAGMA busy_timeout=20000")
    db.execute("""CREATE TABLE IF NOT EXISTS pin_settled (sport TEXT, date TEXT, game TEXT, player TEXT,
                  stat TEXT, line REAL, actual REAL, over_won INTEGER, fair REAL, price INTEGER,
                  PRIMARY KEY (sport, date, game, player, stat, line))""")
    todo = snaps.execute("""SELECT sport, date, away, home, player, market, line, avg(fair), max(price)
                              FROM pin_props_snap GROUP BY sport, date, away, home, player, market, line""").fetchall()
    todo = [r for r in todo if r[1] and (not a.before or r[1] < a.before)]
    if not todo:
        print("nothing to settle")
        return
    games = {}
    for sport, date, away, home, player, market, line, fair, price in todo:
        games.setdefault((sport, date, away, home), []).append((player, market, line, fair, price))
    print(f"{len(todo)} levels across {len(games)} fixtures")
    graded = 0
    for (sport, date, away, home), rows in sorted(games.items()):
        sp, lg = SPORT.get(sport, (None, None))
        if not sp:
            continue
        url = f"https://site.api.espn.com/apis/site/v2/sports/{sp}/{lg}/scoreboard?dates={date.replace('-', '')}"
        ev = find_event(PS.get(url), away, home)
        if not ev:
            print(f"  {date} {away}@{home}: no ESPN final yet")
            continue
        table = {}
        for nm, group, labels, vals in players(sp, lg, ev):
            got = nfl(group, labels, vals) if sport in ("nfl", "cfb") else PS.STATS[sport](labels, vals)
            table.setdefault(nm, {}).update(got)
        mp = MARKET.get(sport, {})
        for player, market, line, fair, price in rows:
            stat = mp.get(market)
            if not stat or stat not in table.get(player, {}):
                continue
            actual = table[player][stat]
            db.execute("INSERT OR REPLACE INTO pin_settled VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (sport.upper(), date, f"{away}@{home}", player, stat, line, actual,
                        int(actual > line), fair, price))
            graded += 1
        db.commit()
        time.sleep(0.2)
    total = db.execute("SELECT count(*) FROM pin_settled").fetchone()[0]
    print(f"graded {graded} this pass, pin_settled total {total}")
    ungraded = {}
    for sport, date, away, home, player, market, line, fair, price in todo:
        if market not in MARKET.get(sport, {}):
            ungraded[market] = ungraded.get(market, 0) + 1
    if ungraded:
        top = sorted(ungraded.items(), key=lambda kv: -kv[1])[:6]
        print("  no stat map (not graded):", ", ".join(f"{m} x{n}" for m, n in top))


if __name__ == "__main__":
    main()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snaps", default="pin_snaps.db")
    ap.add_argument("--out", default="props.db")
    ap.add_argument("--before", default=None, help="only settle dates strictly before this YYYY-MM-DD")
    a = ap.parse_args()

    snaps = sqlite3.connect(a.snaps, timeout=30)
    db = sqlite3.connect(a.out, timeout=30)
    db.execute("PRAGMA busy_timeout=20000")
    db.execute("""CREATE TABLE IF NOT EXISTS pin_settled (sport TEXT, date TEXT, game TEXT, player TEXT,
                  stat TEXT, line REAL, actual REAL, over_won INTEGER, fair REAL, price INTEGER,
                  PRIMARY KEY (sport, date, game, player, stat, line))""")

    todo = snaps.execute("""SELECT sport, date, away, home, player, market, line, avg(fair), max(price)
                              FROM pin_props_snap GROUP BY sport, date, away, home, player, market, line""").fetchall()
    todo = [r for r in todo if r[1] and (not a.before or r[1] < a.before)]
    if not todo:
        print("nothing to settle")
        return
    games = {}
    for sport, date, away, home, player, market, line, fair, price in todo:
        games.setdefault((sport, date, away, home), []).append((player, market, line, fair, price))
    print(f"{len(todo)} levels across {len(games)} fixtures")

    graded = 0
    for (sport, date, away, home), rows in sorted(games.items()):
        sp, lg = SPORT.get(sport, (None, None))
        if not sp:
            continue
        sb = PS.get(f"https://site.api.espn.com/apis/site/v2/sports/{sp}/{lg}/scoreboard?dates={date.replace('-', '')}")
        ev = find_event(sb, away, home)
        if not ev:
            print(f"  {date} {away}@{home}: no ESPN final yet")
            continue
        table = {}
        for nm, group, labels, vals in players(sp, lg, ev):
            got = nfl(group, labels, vals) if sport in ("nfl", "cfb") else PS.STATS[sport](labels, vals)
            table.setdefault(nm, {}).update(got)
        mp = MARKET.get(sport, {})
        for player, market, line, fair, price in rows:
            stat = mp.get(market)
            if not stat or stat not in table.get(player, {}):
                continue
            actual = table[player][stat]
            db.execute("INSERT OR REPLACE INTO pin_settled VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (sport.upper(), date, f"{away}@{home}", player, stat, line, actual,
                        int(actual > line), fair, price))
            graded += 1
        db.commit()
        time.sleep(0.2)
    total = db.execute("SELECT count(*) FROM pin_settled").fetchone()[0]
    print(f"graded {graded} this pass, pin_settled total {total}")
    ungraded = {}
    for sport, date, away, home, player, market, line, fair, price in todo:
        if market not in MARKET.get(sport, {}):
            ungraded[market] = ungraded.get(market, 0) + 1
    if ungraded:
        top = sorted(ungraded.items(), key=lambda kv: -kv[1])[:6]
        print("  no stat map (not graded):", ", ".join(f"{m} x{n}" for m, n in top))


if __name__ == "__main__":
    main()
