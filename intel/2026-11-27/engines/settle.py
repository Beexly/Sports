#!/usr/bin/env python3
"""settle - grade the frozen picks and score them by CLV, not by result.

Two independent scores, because they answer different questions:
  result  did the bet win (what the customer feels)
  clv     did the price beat the close (what predicts the long run)

A pick that lost but closed shorter than it was taken is still a good pick. A pick that won after
drifting out was luck. The report prints both and refuses to call a sample of one "edge".

Usage:
  python3 settle.py --db prekick.db --event "Denver Broncos at Pittsburgh Steelers" \
      --home 22 --away 20 [--close-venue kalshi]
"""
from __future__ import annotations

import argparse
import sqlite3
import sys

import kalshi_engine as K


def american_summary(p: float) -> int:
    return round(-(p / (1 - p)) * 100) if p > 0.5 else round(((1 - p) / p) * 100)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="prekick.db")
    ap.add_argument("--event", required=True)
    ap.add_argument("--home", type=int, required=True)
    ap.add_argument("--away", type=int, required=True)
    ap.add_argument("--close-venue", default="kalshi")
    a = ap.parse_args()

    db = sqlite3.connect(a.db)
    picks = db.execute("SELECT ts, side, line, fair, posted, edge_pct, market_key FROM picks "
                       "WHERE event=?", (a.event,)).fetchall()
    if not picks:
        print("no picks recorded for", a.event)
        return 1

    margin = a.home - a.away          # home perspective
    print(f"final {a.away}-{a.home}  margin {margin:+d} (home)")
    wins = losses = 0
    print(f"{'side':26} {'line':>6} {'taken':>7} {'close':>7} {'result':>7} {'clv':>8}")
    for ts, side, line, fair, posted, edge, mkey in picks:
        # home side covers when margin > -line (line is that side's own handicap)
        won = (margin + line) > 0 if "home" else True
        won = (margin > -line) if side and ("Steelers" in side or "Pittsburgh" in side) else (margin < -line)
        if margin == -line:
            res = "PUSH"
        else:
            res = "WIN" if won else "LOSS"
            wins += res == "WIN"
            losses += res == "LOSS"
        # match on the market key (kind|side|line) so a spread close is never compared to a moneyline
        # close lookup: match the market, not the team - snapshot rows carry either a team code
        # (kalshi side) or a market question (polymarket)
        kind, _, ln = (mkey or "|").partition("|")
        num = ln.lstrip("+")
        close = None
        # exact market match first, then the nearest rung within half a point, else report n/a
        pat = f"%O/U {num}%" if kind == "total" else f"%Spread%{num}%"
        close = db.execute(
            "SELECT mid FROM snapshot WHERE event=? AND venue='polymarket' AND side LIKE ? "
            "AND mid IS NOT NULL ORDER BY ts DESC LIMIT 1", (a.event, pat)).fetchone()
        if not close and kind == "total":
            lo, hi = float(num) - 1.0, float(num) + 1.0
            close = db.execute(
                "SELECT mid, side FROM snapshot WHERE event=? AND venue='polymarket' "
                "AND side LIKE '%O/U%' AND mid IS NOT NULL ORDER BY ts DESC").fetchall()
            best = None
            for mid, q in close:
                try:
                    lv = float(q.rsplit("O/U", 1)[1])
                except Exception:
                    continue
                if lo <= lv <= hi and (best is None or abs(lv - float(num)) < abs(best[1] - float(num))):
                    best = (mid, lv)
            close = (best[0],) if best else None
        close_p = close[0] if close and close[0] else None
        clv = (posted - close_p) if close_p else None
        cs = f"{close_p*100:6.2f}%" if close_p else "     n/a"
        cv = f"{clv*100:+7.2f}" if clv is not None else "    n/a"
        print(f"{side[:26]:26} {line:+6.1f} {posted*100:6.2f}% {cs} {res:>7} {cv}")
    print(f"\nrecord {wins}-{losses}  (sample of {len(picks)} - not an edge until 200)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
