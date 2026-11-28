#!/usr/bin/env python3
"""playerprops — multi-book prop prices from the playerprops.ai predictor feed, and who is soft on them.

One public endpoint carries what we could not get from DraftKings or FanDuel directly: every book's line and both
sides for every player prop, plus the third-party model's minutes projection, injury status and a defensive rank.

  python3 playerprops.py --file pp_nba.json
  python3 playerprops.py --file pp_nba.json --soft
"""
import argparse, json, math, sqlite3, statistics
from collections import defaultdict


def imp(a):
    if a is None:
        return None
    return 100 / (a + 100) if a > 0 else -a / (-a + 100)


def norm_inj(v):
    if v is None:
        return None
    if isinstance(v, dict):
        return str(v.get("status") or v.get("description") or v)[:40]
    return str(v)[:40]


def load(path):
    rows = []
    for ev in json.load(open(path)):
        for p in ev.get("players") or []:
            for stat, s in (p.get("stats") or {}).items():
                for play in s.get("plays") or []:
                    rows.append({"league": ev.get("league"), "event": ev.get("eventId"), "date": ev.get("date"),
                                 "player": p.get("playerName"), "team": p.get("team"),
                                 "pos": p.get("positionAbrv"), "stat": stat,
                                 "minutes": p.get("riMinutes"), "b2b": p.get("isB2B"),
                                 "injury": norm_inj(p.get("injuryStatus")), "book": play.get("source"),
                                 "line": play.get("line"), "over": play.get("over"), "under": play.get("under"),
                                 "def_rank": s.get("defRank")})
    return rows


def store(rows, db_path):
    db = sqlite3.connect(db_path)
    db.execute("PRAGMA busy_timeout=20000")
    db.execute("""CREATE TABLE IF NOT EXISTS book_props (
        league TEXT, event TEXT, date TEXT, player TEXT, team TEXT, pos TEXT, stat TEXT, minutes REAL,
        b2b INT, injury TEXT, book TEXT, line REAL, over INT, under INT, def_rank INT,
        fair_over REAL, PRIMARY KEY (event, player, stat, book, line))""")
    # de-vig per (player, stat, line) across books, so fair is independent of any single book
    groups = defaultdict(list)
    for r in rows:
        if r["over"] is not None and r["under"] is not None:
            groups[(r["event"], r["player"], r["stat"], r["line"])].append((r["over"], r["under"]))
    fair = {}
    for k, pairs in groups.items():
        po = [imp(o) for o, _ in pairs]
        pu = [imp(u) for _, u in pairs]
        m_o, m_u = statistics.median(po), statistics.median(pu)
        if m_o + m_u > 0:
            fair[k] = m_o / (m_o + m_u)
    n = 0
    for r in rows:
        f = fair.get((r["event"], r["player"], r["stat"], r["line"]))
        db.execute("INSERT OR REPLACE INTO book_props VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (r["league"], r["event"], r["date"], r["player"], r["team"], r["pos"], r["stat"], r["minutes"],
                    int(bool(r["b2b"])), r["injury"], r["book"], r["line"], r["over"], r["under"], r["def_rank"], f))
        n += 1
    db.commit()
    return n, len(fair)


def soft(db_path):
    """Per book: how far it sits from the cross-book fair on the same player and line."""
    db = sqlite3.connect(db_path)
    dev = defaultdict(list)
    for book, over, under, fair in db.execute(
            """SELECT book, over, under, fair_over FROM book_props
               WHERE fair_over IS NOT NULL AND over IS NOT NULL AND under IS NOT NULL"""):
        po, pu = imp(over), imp(under)
        if not po or not pu:
            continue
        # de-vig inside the book first, so the hold does not masquerade as edge
        dev[book].append(po / (po + pu) - fair)
    print(f"{'book':14} {'props':>6} {'mean dev vs consensus':>22} {'sd':>7}")
    for book, d in sorted(dev.items(), key=lambda kv: -statistics.mean(kv[1])):
        print(f"{book:14} {len(d):6} {statistics.mean(d) * 100:21.2f}% {statistics.pstdev(d) * 100:6.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--db", default="odds.db")
    ap.add_argument("--soft", action="store_true")
    a = ap.parse_args()
    rows = load(a.file)
    n, fairs = store(rows, a.db)
    books = {r["book"] for r in rows}
    print(f"{n} prop quotes, {len(rows) and len({(r['player'], r['stat']) for r in rows})} player-stats, "
          f"{len(books)} books, {fairs} de-vigged levels")
    if a.soft:
        soft(a.db)


if __name__ == "__main__":
    main()
