#!/usr/bin/env python3
"""pinnacle_props — sharp player props with lines, prices, de-vigged fair, and the limit.

Pinnacle exposes player props as `special` matchups under the sport feed: each carries the player and market in its
`special.description`, Over/Under participants, a real line, a price and a `maxRiskStake`. That is a prop corpus with
a sharp fair value and a size attached — the limit is the intelligence most prop screens never show, because it is
the book telling you how much it will take.

  python3 pinnacle_props.py --sports nba nfl --max 60 --out pin_props.csv
"""
import argparse, csv, sqlite3, sys, time
import pinnacle as P

CATS = ("Player Props",)


def devig(pairs):
    imp = {d: (100 / (a + 100) if a > 0 else -a / (-a + 100)) for d, a in pairs if a}
    s = sum(imp.values())
    return {d: v / s for d, v in imp.items()} if s else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sports", nargs="+", default=["nba", "nfl", "nhl"])
    ap.add_argument("--max", type=int, default=80, help="max specials per sport")
    ap.add_argument("--out", default="pin_props.csv")
    a = ap.parse_args()
    db = sqlite3.connect("odds.db")
    db.execute("PRAGMA busy_timeout=20000")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("""CREATE TABLE IF NOT EXISTS pin_props (
        ts INTEGER, sport TEXT, matchup INTEGER, special INTEGER, description TEXT, market TEXT, period INTEGER,
        line REAL, side TEXT, price INTEGER, fair REAL, limit_amount REAL,
        PRIMARY KEY (special, period, line, side))""")
    rows = []
    for sport in a.sports:
        sid = P.SPORTS.get(sport)
        if not sid:
            continue
        try:
            feed = P.get(f"/sports/{sid}/matchups")
        except Exception as e:
            print(sport, "feed failed", e)
            continue
        # parentId -> (start, away, home) so every prop row carries the fixture it belongs to; without this a
        # price can never be settled against a box score, which is the whole point of capturing it
        info = {}
        for m in feed:
            parts = [q.get("name", "") for q in (m.get("participants") or [])]
            if len(parts) >= 2:
                info[m["id"]] = (str(m.get("startTime", ""))[:10], parts[0], parts[1])
        specs = [x for x in feed if x.get("type") == "special"
                 and (x.get("special") or {}).get("category") in CATS][:a.max]
        # parentId -> (date, away, home): a prop price that cannot be tied to a fixture can never be settled
        info = {}
        for m in feed:
            parts = [q.get("name", "") for q in (m.get("participants") or [])]
            if len(parts) >= 2:
                info[m["id"]] = (str(m.get("startTime", ""))[:10], parts[0], parts[1])
        print(sport, len(specs), "specials")
        for sp in specs:
            desc = (sp.get("special") or {}).get("description") or ""
            player, _, market = desc.rpartition(" Total ")
            market = ("Total " + market) if market else desc
            try:
                ms = P.get(f"/matchups/{sp['id']}/markets/related/straight")
            except Exception:
                continue
            for m in ms:
                if m.get("type") not in ("total", "spread", "moneyline"):
                    continue
                prices = [(p.get("designation"), p.get("price")) for p in m.get("prices", []) if p.get("price")]
                if not {d for d, _ in prices} >= {"over", "under"}:
                    continue
                if len(prices) < 2:
                    continue
                fair = devig(prices)
                lim = (m.get("limits") or [{}])[0].get("amount")
                pts = (m.get("prices") or [{}])[0].get("points")
                d0, away, home = info.get(sp.get("parentId"), ("", "", ""))
                for d, p in prices:
                    db.execute("INSERT OR REPLACE INTO pin_props VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                               (int(time.time()), sport, sp.get("parentId"), sp["id"], player.strip() or desc,
                                market, m.get("period"), pts, d, p, fair.get(d), lim))
                    rows.append({"sport": sport, "date": d0, "away": away, "home": home,
                                 "matchup": sp.get("parentId"), "player": player.strip(),
                                 "market": market, "period": m.get("period"), "line": pts, "side": d,
                                 "price": p, "fair": round(fair.get(d, 0), 5), "limit": lim})
            db.commit()
            time.sleep(0.2)
    if rows:
        with open(a.out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)
    print("rows", len(rows), "table", db.execute("select count(*) from pin_props").fetchone()[0])
    for r in rows[:3]:
        print(f"  {r['player']} {r['market']} {r['line']} {r['side']} @{r['price']} fair {r['fair']} limit {r['limit']}")


if __name__ == "__main__":
    main()
