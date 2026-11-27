#!/usr/bin/env python3
"""edge_engine - de-vig, fair probability, fee-net edge and public-fade signals.

Four independent de-vig methods, because the choice is the model:
  mul    multiplicative (proportional) - what a spreadsheet does, biased to the favourite
  add    additive - equal vig per outcome, biased to the dog
  power  p_i^k solved so the book sums to 1 - keeps longshot bias in the tail
  shin   Shin (1992) insider-trading model - the only one that estimates the informed share

`scan` joins three public surfaces:
  kalshi mid   (limit-order-book price = sharpest available public probability)
  covers split (what the public is actually on)
  caesars price (a book to beat)
and prints, per side: fair prob, book implied, edge after Kalshi taker fee, Kelly stake, and a
public-divergence flag. Divergence alone is not an edge; it is a filter on top of one.

Usage:
  python3 edge_engine.py devig --odds 1.91,1.91 [--method shin]
  python3 edge_engine.py scan  --file joint.json [--bankroll 1000] [--kelly 0.25]
  python3 edge_engine.py clv   --db clv.db --report
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sqlite3
import sys

METHODS = ("mul", "add", "power", "shin")


def implied(decimal_odds: list[float]) -> list[float]:
    return [1 / d for d in decimal_odds]


def vig(decimal_odds: list[float]) -> float:
    return sum(implied(decimal_odds)) - 1


def devig(decimal_odds: list[float], method: str = "shin") -> list[float]:
    """Return fair probabilities that sum to 1."""
    q = implied(decimal_odds)
    over = sum(q)
    if method == "mul":
        return [x / over for x in q]
    if method == "add":
        return [x - (over - 1) / len(q) for x in q]
    if method == "power":
        lo, hi = 0.2, 3.0
        for _ in range(80):
            k = (lo + hi) / 2
            s = sum(x ** k for x in q)
            lo, hi = (k, hi) if s > 1 else (lo, k)
        k = (lo + hi) / 2
        tot = sum(x ** k for x in q)
        return [x ** k / tot for x in q]
    if method == "shin":
        # solve for z in  p_i = (sqrt(z^2 + 4(1-z) q_i^2/over) - z) / (2(1-z))
        lo, hi = 1e-9, 0.5
        for _ in range(80):
            z = (lo + hi) / 2
            p = [(math.sqrt(z * z + 4 * (1 - z) * qi * qi / over) - z) / (2 * (1 - z)) for qi in q]
            lo, hi = (z, hi) if sum(p) > 1 else (lo, z)
        z = (lo + hi) / 2
        p = [(math.sqrt(z * z + 4 * (1 - z) * qi * qi / over) - z) / (2 * (1 - z)) for qi in q]
        tot = sum(p)
        return [x / tot for x in p]
    raise ValueError(f"unknown method {method}")


def kalshi_fee(price: float, contracts: float = 1) -> float:
    return math.ceil(0.07 * contracts * price * (1 - price) * 100) / 100


def kelly(fair: float, decimal_odds: float, frac: float = 0.25) -> float:
    b = decimal_odds - 1
    edge = fair * b - (1 - fair)
    if edge <= 0:
        return 0.0
    return max(0.0, frac * edge / b)


def cmd_devig(a) -> None:
    odds = [float(x) for x in a.odds.split(",")]
    print(f"input odds {odds}  vig {vig(odds)*100:.2f}%")
    for m in METHODS:
        p = devig(odds, m)
        print(f"  {m:6} -> " + "  ".join(f"{x*100:6.2f}%" for x in p))


def cmd_scan(a) -> None:
    """joint.json: [{event, side, kalshi_mid, kalshi_fee_paid, decimal_odds, public_pct}]"""
    games = json.load(open(a.file))
    rows = []
    # Fair probability comes from the order book (Kalshi mid), NOT from the book being beaten:
    # de-vigging the book against itself always returns -vig/2 and hides every real edge.
    for g in games:
        sides = g["sides"]
        if len(sides) < 2 or any(s.get("kalshi_mid") is None for s in sides):
            continue
        for s in sides:
            fair = s["kalshi_mid"]
            edge = fair - s["decimal_odds"] ** -1
            rows.append({
                "event": g["event"], "side": s["side"], "method": "book",
                "fair": fair, "book_implied": s["decimal_odds"] ** -1, "fee": 0.0,
                "edge": edge, "public_pct": s.get("public_pct"),
                "kalshi_mid": fair,
                "stake": kelly(fair, s["decimal_odds"], a.kelly) * a.bankroll,
            })
    print(f"{'event':34} {'side':22} {'method':5} {'fair%':>6} {'book%':>6} {'edge%':>6} "
          f"{'pub%':>5} {'stake$':>7} flag")
    for r in sorted(rows, key=lambda x: -x["edge"]):
        flag = []
        if r["edge"] > a.threshold:
            flag.append("VALUE")
        if r["public_pct"] is not None:
            side_public = r["public_pct"]
            if r["edge"] > a.threshold and side_public < 45:
                flag.append("FADE")
            if r["edge"] > a.threshold and side_public > 55:
                flag.append("STEAM")
        if r["stake"] >= a.bankroll * 0.01:
            flag.append("SIZE")
        print(f"{r['event'][:34]:34} {r['side'][:22]:22} {r['method']:5} "
              f"{r['fair']*100:6.2f} {r['book_implied']*100:6.2f} {r['edge']*100:+6.2f} "
              f"{(r['public_pct'] if r['public_pct'] is not None else -1):5.0f} {r['stake']:7.2f} "
              f"{','.join(flag)}")
    hits = [r for r in rows if r["edge"] > a.threshold]
    print(f"{len(hits)} sides over +{a.threshold*100:.1f}% edge (fair = Kalshi mid)")


def cmd_clv(a) -> None:
    db = sqlite3.connect(a.db)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS plays(
      id INTEGER PRIMARY KEY, ts INTEGER, event TEXT, side TEXT, book TEXT,
      taken_decimal REAL, fair_prob REAL, closing_decimal REAL, settled INTEGER DEFAULT 0);
    """)
    db.commit()
    if a.add:
        e, s, b, od, fair = a.add.split("|")
        db.execute("INSERT INTO plays(ts,event,side,book,taken_decimal,fair_prob) VALUES(strftime('%s','now'),?,?,?,?,?)",
                   (e, s, b, float(od), float(fair)))
        db.commit()
        print("added")
    if a.close:
        pid, closing = a.close.split("|")
        db.execute("UPDATE plays SET closing_decimal=?, settled=1 WHERE id=?", (float(closing), int(pid)))
        db.commit()
        print("closed")
    if a.report:
        rows = db.execute("SELECT id,event,side,taken_decimal,closing_decimal,fair_prob FROM plays "
                          "WHERE closing_decimal IS NOT NULL").fetchall()
        if not rows:
            print("no settled rows")
            return
        beat = sum(1 for r in rows if r[3] < r[4])
        clv = sum((1 / r[3]) - (1 / r[4]) for r in rows) / len(rows)
        print(f"n={len(rows)} beat_close={beat} ({beat/len(rows)*100:.1f}%) mean_clv={clv*100:+.2f}%")
        for r in rows[:15]:
            print(f"  {r[0]:4} {r[1][:30]:30} {r[2][:18]:18} taken {r[3]} close {r[4]}")
    db.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("devig"); d.add_argument("--odds", required=True); d.set_defaults(fn=cmd_devig)
    s = sub.add_parser("scan"); s.add_argument("--file", required=True)
    s.add_argument("--bankroll", type=float, default=1000.0); s.add_argument("--kelly", type=float, default=0.25)
    s.add_argument("--threshold", type=float, default=0.02); s.set_defaults(fn=cmd_scan)
    c = sub.add_parser("clv"); c.add_argument("--db", default="clv.db")
    c.add_argument("--add"); c.add_argument("--close"); c.add_argument("--report", action="store_true")
    c.set_defaults(fn=cmd_clv)
    a = ap.parse_args()
    a.fn(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
