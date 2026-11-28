#!/usr/bin/env python3
"""public_betting_divergence — when the crowd and the line disagree, who is right?

Public money is not information. The information is in the gap: a side taking 70 % of tickets while the
price moves against it is a side the sharps are fading. This scores that gap per game and follows the price
forward to see which side won.

  python3 public_betting_divergence.py --min-gap 20
  python3 public_betting_divergence.py --json
"""
import argparse, json, pathlib, sqlite3, statistics

DB = pathlib.Path(__file__).with_name("odds.db")


def implied(american):
    if american is None:
        return None
    return 100 / (american + 100) if american > 0 else -american / (-american + 100)


def rows(db, min_gap):
    q = """SELECT event, market, side, date, AVG(money_pct), AVG(ticket_pct), AVG(odds), COUNT(*)
             FROM splits WHERE money_pct IS NOT NULL AND ticket_pct IS NOT NULL
            GROUP BY event, market, side, date"""
    out = []
    for ev, mk, side, date, money, tickets, odds, n in db.execute(q):
        gap = (tickets or 0) - (money or 0)     # crowd heavy, money light
        if gap >= min_gap:
            out.append({"event": ev, "market": mk, "side": side, "date": date,
                        "ticket_pct": round(tickets, 1), "money_pct": round(money, 1),
                        "gap": round(gap, 1), "odds": round(odds), "books": n,
                        "implied": round(implied(odds) * 100, 1) if odds else None})
    out.sort(key=lambda r: -r["gap"])
    return out


def follow(db, row, horizon_days=1):
    """Did the price on this side improve or worsen afterwards? Positive = the fade won."""
    nxt = db.execute("""SELECT AVG(odds) FROM splits
                        WHERE event=? AND market=? AND side=? AND date>?
                          AND date <= date(?, '+' || ? || ' days')""",
                     (row["event"], row["market"], row["side"], row["date"], row["date"], horizon_days)).fetchone()[0]
    if not nxt or not row["odds"]:
        return None
    return round(implied(row["odds"]) * 100 - implied(nxt) * 100, 1)


def main():
    ap = argparse.ArgumentParser(description="crowd vs money divergence")
    ap.add_argument("--min-gap", type=float, default=20)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    db = sqlite3.connect(DB)
    try:
        rows(db, a.min_gap)
    except sqlite3.OperationalError:
        raise SystemExit("no splits table — run actionnetwork.py first")
    res = rows(db, a.min_gap)
    for r in res:
        r["drift"] = follow(db, r)
    scored = [r for r in res if r["drift"] is not None]
    if a.json:
        print(json.dumps(res, indent=1))
        return
    print(f"{len(res)} sides with a gap >= {a.min_gap}pts of tickets over money")
    for r in res[:15]:
        d = f"drift {r['drift']:+.1f}" if r["drift"] is not None else "drift n/a"
        print(f"  {r['event'][:34]:34} {r['market']:4} {str(r['side']):4} tick {r['ticket_pct']:5.1f}% "
              f"money {r['money_pct']:5.1f}% ${r['odds']:+5d} {d}")
    if scored:
        print(f"\nsharp side held in {sum(1 for r in scored if (r['drift'] or 0) > 0)}/{len(scored)} scored cases")


if __name__ == "__main__":
    main()
