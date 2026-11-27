#!/usr/bin/env python3
"""line_model - how a fair number becomes a posted line, and where a book falls behind it.

A posted price is built in four steps:
  1. a sharp fair value (here: the exchange consensus, depth weighted)
  2. a hold, spread across both sides so the book keeps its margin whatever happens
  3. a skew, shifted toward the side carrying the public liability
  4. a line move when the skew can no longer absorb the flow

This module reconstructs steps 1-3 arithmetically, then measures the gap between a book's posted
number and the fair one. A gap that survives the hold is the only thing worth betting; a gap that
does not is the book doing its job.

The fair value is derived empirically from Polymarket's own half-point ladder, which is a direct CDF
of the margin - better than any normal approximation, because it is the market's own distribution.

Usage:
  python3 line_model.py derive --slug nfl-den-pit-2026-11-27
  python3 line_model.py build  --fair-home 0.685 --hold 0.045 --public-home 0.67
  python3 line_model.py gap    --slug nfl-den-pit-2026-11-27 --line -4.5 --price-home -114 --price-away -105
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import urllib.request

GAMMA = "https://gamma-api.polymarket.com"
UA = "line-model/1.0"


def get(url: str):
    req = urllib.request.Request(url, headers={"user-agent": UA, "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode())


def american_to_dec(a: float) -> float:
    return 1 + (100 / -a) if a < 0 else 1 + (a / 100)


def dec_to_american(d: float) -> float:
    return round(-(d - 1) * 100) if d < 2 else round((d - 1) * 100)


def hold_of(p_home: float, p_away: float) -> float:
    """Overround from two probabilities that already include the margin."""
    return (p_home + p_away) - 1


# ---------------------------------------------------------------- ladder
def ladder(slug: str, team: str) -> list[tuple[float, float]]:
    """[(line, P(team covers line))] from the event's own half-point markets, sorted by line."""
    ev = get(f"{GAMMA}/events?slug={slug}")
    if not ev:
        raise SystemExit(f"no event {slug}")
    pts = []
    pat = re.compile(rf"^Spread: {re.escape(team)} \(([+-]?\d+(?:\.\d)?)\)$", re.I)
    for m in ev[0].get("markets", []):
        hit = pat.match(m.get("question") or "")
        if not hit:
            continue
        prices = json.loads(m.get("outcomePrices") or "[]")
        if prices:
            pts.append((float(hit.group(1)), float(prices[0])))
    return sorted(pts)


def p_at(pts: list[tuple[float, float]], line: float) -> float | None:
    """Linear interpolation on the ladder; None outside its range."""
    if not pts:
        return None
    if line <= pts[0][0]:
        return pts[0][1]
    if line >= pts[-1][0]:
        return pts[-1][1]
    for (l0, p0), (l1, p1) in zip(pts, pts[1:]):
        if l0 <= line <= l1:
            w = 0 if l1 == l0 else (line - l0) / (l1 - l0)
            return p0 + (p1 - p0) * w
    return None


def cmd_derive(a) -> None:
    pts = ladder(a.slug, a.team)
    if not pts:
        raise SystemExit("no ladder")
    print(f"{a.team}: {len(pts)} half-point markets, range {pts[0][0]:+.1f} .. {pts[-1][0]:+.1f}")
    fair_win = p_at(pts, -0.5)
    print(f"fair win prob at the -0.5 rung: {fair_win:.4f}  ({dec_to_american(1/fair_win):+d})")
    print("\nline  P(cover)  fair dec  fair amer   (the book's whole distribution)")
    for l, p in pts[::max(1, len(pts) // 14)]:
        if p > 0:
            print(f"{l:+5.1f}  {p:8.4f}  {1/p:8.3f}  {dec_to_american(1/p):+8d}")


def cmd_build(a) -> None:
    """fair -> posted, the way a book does it: hold first, then skew, then round to a price grid."""
    hold = a.hold / 2
    fair_home = a.fair_home
    fair_away = 1 - fair_home
    # skew: public share above 50% pulls the price toward the public side (worse for them)
    # a book lengthens the side the public is NOT on, to pull money back to it
    skew = (0.5 - a.public_home) * a.skew_weight
    p_home = min(0.97, max(0.03, fair_home + hold - skew))
    p_away = min(0.97, max(0.03, fair_away + hold + skew))
    print(f"fair {fair_home:.4f}/{fair_away:.4f}  hold target {a.hold*100:.2f}%  public {a.public_home:.2f}")
    print(f"skew {-skew*100:+.2f} pts toward the public side")
    print(f"posted {1/p_home:.3f} ({dec_to_american(1/p_home):+d}) / {1/p_away:.3f} ({dec_to_american(1/p_away):+d})")
    print(f"realised hold {hold_of(p_home, p_away)*100:.2f}%")
    ev_home = (fair_home * (1 / p_home) - 1) * 100
    ev_away = (fair_away * (1 / p_away) - 1) * 100
    print(f"bettor EV per $100: home {ev_home:+.2f}  away {ev_away:+.2f}"
          f"   (negative = the book keeps it)")


def cmd_gap(a) -> None:
    # Polymarket ladders are written as "win by N" for both sides, so a plus line is the complement
    # of the opponent's ladder at the mirrored negative line.
    if a.line > 0:
        if not a.other_team:
            raise SystemExit("plus line needs --other-team to mirror onto")
        pts = ladder(a.slug, a.other_team)
        base = p_at(pts, -a.line)
        fair = None if base is None else 1 - base
    else:
        pts = ladder(a.slug, a.team)
        fair = p_at(pts, a.line)
    if fair is None:
        raise SystemExit("line outside the ladder")
    posted = 1 / american_to_dec(a.price_home)
    gap_pts = (fair - posted) * 100
    pct = (fair - posted) / posted * 100
    fair_dec = 1 / fair
    print(f"ladder fair at {a.line:+}: {fair:.4f} ({dec_to_american(fair_dec):+d})")
    print(f"posted: {posted:.4f} ({a.price_home:+})   gap {gap_pts:+.2f} pts ({pct:+.1f}% of stake)")
    verdict = ("TAKE - the line is behind the market" if pct > a.threshold * 100
               else "pass - the book is on top of it")
    print(verdict)
    # what the book's own price implies about its hold, which is what it thinks it is charging
    print(f"(hold implied if this were fair: {hold_of(fair, 1-fair)*100:.2f}% vs posted "
          f"{hold_of(posted, 1-posted)*100:.2f}%)")


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("derive"); d.add_argument("--slug", required=True); d.add_argument("--team", required=True)
    d.set_defaults(fn=cmd_derive)
    b = sub.add_parser("build"); b.add_argument("--fair-home", type=float, required=True)
    b.add_argument("--hold", type=float, default=0.045); b.add_argument("--public-home", type=float, default=0.5)
    b.add_argument("--skew-weight", type=float, default=0.15); b.set_defaults(fn=cmd_build)
    g = sub.add_parser("gap"); g.add_argument("--slug", required=True); g.add_argument("--team", required=True)
    g.add_argument("--line", type=float, required=True); g.add_argument("--price-home", type=float, required=True)
    g.add_argument("--other-team"); g.add_argument("--threshold", type=float, default=0.02)
    g.set_defaults(fn=cmd_gap)
    a = ap.parse_args()
    a.fn(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
