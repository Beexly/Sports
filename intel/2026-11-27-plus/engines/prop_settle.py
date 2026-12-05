#!/usr/bin/env python3
"""prop_settle - join every captured prop price to what the player actually did.

A price is useless for calibration until it meets a box score. This walks ESPN box scores for the league/dates we
priced, computes each stat, and writes prop_settled(actual, over_won) so prop_fit.py can fit b_book on settlements
instead of borrowing an intercept from another instrument.

  python3 prop_settle.py --league nhl --days 20
"""
import argparse, json, sqlite3, sys, time, urllib.request

UA = {"user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"}
SPORT = {"nhl": ("hockey", "nhl"), "nba": ("basketball", "nba"), "nfl": ("football", "nfl"),
         "cfb": ("football", "college-football")}


def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                print(f"  ! {url} -> {e}", file=sys.stderr)
                return None
            time.sleep(1.5 * (i + 1))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def toi(v):
    return int(v.split(":")[0]) + int(v.split(":")[1]) / 60 if isinstance(v, str) and ":" in v else num(v)


def nhl(labels, vals):
    d = {str(k).strip().lower(): v for k, v in zip(labels, vals)}
    o, g, a = {}, num(d.get("goals")), num(d.get("assists"))
    if g is not None: o["Goals"] = g
    if a is not None: o["Assists"] = a
    if None not in (g, a): o["Points"] = g + a
    if num(d.get("shotstotal")) is not None: o["Shots on Goal"] = num(d["shotstotal"])
    # ESPN's hockey box score has no per-player power-play goals/assists (only PP time on ice), so a PPP line
    # grades as unjoinable here rather than as a silent zero.
    for src, dst in (("saves", "Saves"), ("hits", "Hits"), ("blockedshots", "Blocks"), ("goalsagainst", "Goals Against")):
        if num(d.get(src)) is not None: o[dst] = num(d[src])
    if d.get("timeonice"): o["Time On Ice"] = toi(d["timeonice"])
    return o


def nba(labels, vals):
    d = {str(k).strip().lower(): v for k, v in zip(labels, vals)}
    o, p, r, a = {}, num(d.get("points")), num(d.get("rebounds")), num(d.get("assists"))
    if p is not None: o["Points"] = p
    if r is not None: o["Rebounds"] = r
    if a is not None: o["Assists"] = a
    if None not in (p, r): o["Points + Rebounds"] = p + r
    if None not in (p, a): o["Points + Assists"] = p + a
    if None not in (r, a): o["Rebounds + Assists"] = r + a
    if None not in (p, r, a):
        o["Points + Rebounds + Assists"] = p + r + a
        ten = sum(1 for x in (p, r, a) if x >= 10)
        o["Double Double"], o["Triple Double"] = float(ten >= 2), float(ten >= 3)
    if num(d.get("threepointfieldgoalsmade")) is not None: o["3-PT Made"] = num(d["threepointfieldgoalsmade"])
    for src, dst in (("steals", "Steals"), ("blocks", "Blocks"), ("turnovers", "Turnovers")):
        if num(d.get(src)) is not None: o[dst] = num(d[src])
    return o


STATS = {"nhl": nhl, "nba": nba}


def players(sport, league, event):
    js = get(f"https://site.api.espn.com/apis/site/v2/sports/{sport}/{league}/summary?event={event}")
    out = []
    for team in (js or {}).get("boxscore", {}).get("players", []) or []:
        for grp in team.get("statistics", []) or []:
            labels = grp.get("keys") or grp.get("names") or grp.get("labels") or []
            for ath in grp.get("athletes", []) or []:
                nm = (ath.get("athlete") or {}).get("displayName")
                if nm and labels and ath.get("stats"):
                    out.append((nm, labels, ath["stats"]))
    # forwards/defenses/skaters repeat the same player with the same numbers; keep one
    seen, uniq = set(), []
    for row in out:
        if row[0] not in seen:
            seen.add(row[0])
            uniq.append(row)
    return uniq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--league", default="nhl", choices=list(SPORT))
    ap.add_argument("--db", default="props.db")
    ap.add_argument("--days", type=int, default=None)
    ap.add_argument("--limit-dates", type=int, default=None)
    a = ap.parse_args()
    if a.league not in STATS:
        sys.exit(f"no stat map for {a.league} yet")

    db = sqlite3.connect(a.db, timeout=30)
    db.execute("PRAGMA busy_timeout=20000")
    db.execute("""CREATE TABLE IF NOT EXISTS prop_settled (league TEXT, date TEXT, player TEXT, stat TEXT,
                  line REAL, actual REAL, over_won INTEGER, event TEXT,
                  PRIMARY KEY (league, date, player, stat, line, event))""")
    dates = sorted({r[0][:10] for r in db.execute(
        "SELECT DISTINCT date FROM book_props WHERE upper(league)=upper(?)", (a.league,))})
    if a.days:
        dates = dates[-a.days:]
    if a.limit_dates:
        dates = dates[:a.limit_dates]
    print(f"{a.league}: {len(dates)} dates {dates[0] if dates else '-'}..{dates[-1] if dates else '-'}")
    sport, lg = SPORT[a.league]
    wrote = 0
    for date in dates:
        sb = get(f"https://site.api.espn.com/apis/site/v2/sports/{sport}/{lg}/scoreboard?dates={date.replace('-','')}")
        events = [e.get("id") for e in (sb or {}).get("events", []) or []]
        want = {}
        for player, stat, line in db.execute(
                "SELECT DISTINCT player, stat, line FROM book_props WHERE upper(league)=upper(?) AND date LIKE ?",
                (a.league, date + "%")):
            want.setdefault(player, {}).setdefault(stat, set()).add(line)
        if not events or not want:
            print(f"  {date}: {len(events)} games, {len(want)} priced players, nothing joined")
            continue
        n = 0
        for ev in events:
            for nm, labels, vals in players(sport, lg, ev):
                if nm not in want:
                    continue
                got = STATS[a.league](labels, vals)
                for stat, lines in want[nm].items():
                    if stat not in got:
                        continue
                    for line in lines:
                        db.execute("INSERT OR REPLACE INTO prop_settled VALUES (?,?,?,?,?,?,?,?)",
                                   (a.league.upper(), date, nm, stat, line, got[stat], int(got[stat] > line), ev))
                        n += 1
            time.sleep(0.2)
        db.commit()
        wrote += n
        print(f"  {date}: {len(events)} games, {n} rows joined ({wrote} total)")
    total = db.execute("SELECT count(*) FROM prop_settled WHERE league=?", (a.league.upper(),)).fetchone()[0]
    print(f"prop_settled[{a.league}]: {total}")


if __name__ == "__main__":
    main()
