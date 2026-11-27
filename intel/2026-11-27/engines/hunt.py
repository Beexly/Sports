#!/usr/bin/env python3
"""hunt - rank every posted price on a book's board against the exchange ladder.

For each fixture it builds the fair distribution from Polymarket's half-point ladder (spread, total),
then scores every price the book posts against it: spread both sides, total both sides, moneyline both
sides. Output is sorted by how far behind the market the book is, which is the only ordering that
matters if the goal is to be early rather than to be busy.

Also flags internal disagreement: when a book's own moneyline implies a handicap more than `--internal`
points away from the handicap it posts, one of the two is stale, and the stale side is the trade.

Usage:
  python3 hunt.py --book czr_tab.json --covers covers.json [--min-edge 0.03] [--top 20]
"""
from __future__ import annotations

import argparse
import pathlib
import datetime
import json
import re
import sys

import line_model as L
import polymarket_engine as P
import spread_model as S

SIGMA_FALLBACK = True


def slug_candidates(codes: tuple[str, str]) -> list[str]:
    today = datetime.date.today()
    return [f"nfl-{codes[0]}-{codes[1]}-{(today + datetime.timedelta(days=d)).isoformat()}"
            for d in range(0, 8)]


def find_event(codes: tuple[str, str]) -> str | None:
    for slug in slug_candidates(codes):
        try:
            if P.get(f"{P.GAMMA}/events?slug={slug}"):
                return slug
        except Exception:
            continue
    return None


def fair_spread(ev: str, team: str, other: str, line: float) -> float | None:
    if line is None:
        return None
    if line < 0:
        return L.p_at(L.ladder(ev, team), line)
    base = L.p_at(L.ladder(ev, other), -line)
    return None if base is None else 1 - base


def fair_total(ev: str, question_prefix: str, line: float, over: bool) -> float | None:
    evj = L.get(f"{L.GAMMA}/events?slug={ev}")
    pts = []
    pat = re.compile(rf"^{re.escape(question_prefix)}: O/U ([0-9.]+)$")
    for m in (evj[0].get("markets") if evj else []):
        hit = pat.match(m.get("question") or "")
        if not hit:
            continue
        prices = json.loads(m.get("outcomePrices") or "[]")
        if prices:
            pts.append((float(hit.group(1)), float(prices[0])))
    pts.sort()
    p_over = L.p_at(pts, line) if pts else None
    if p_over is None:
        return None
    return p_over if over else 1 - p_over


def main() -> int:
    ap = argparse.ArgumentParser()
    fx = pathlib.Path(__file__).parent / "fixtures"
    ap.add_argument("--book", default=str(fx / "czr_tab.json"))
    ap.add_argument("--covers", default=str(fx / "covers.json"))
    ap.add_argument("--min-edge", type=float, default=0.03)
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--internal", type=float, default=1.5)
    a = ap.parse_args()

    covers = {}
    for g in json.load(open(a.covers)):
        covers[(g["away"] + " at " + g["home"]).lower()] = g

    rows = []
    for comp in json.load(open(a.book))["competitions"]:
        for ev in comp["events"]:
            away, home = [x.strip() for x in ev["name"].split(" at ")]
            cg = covers.get(ev["name"].lower())
            if not cg:
                continue
            nick = {away.lower(): away.split()[-1], home.lower(): home.split()[-1]}
            slug = find_event((cg["away_code"], cg["home_code"]))
            if not slug:
                continue
            markets = {m["name"].strip("|"): m for g in ev["keyMarketGroups"] for m in g["markets"]}
            # Covers publishes the signed handicap per side; the book's own `line` field does not
            # carry the sign reliably, so trust the board and only use the book for magnitudes.
            side_line = {away.lower(): float(cg["away_spread"]), home.lower(): float(cg["home_spread"])}
            spread = markets.get("Spread")
            total = markets.get("Total Points")
            ml = markets.get("Money Line")

            if spread:
                for sel in spread["selections"]:
                    nm = sel["name"].strip("|").strip().lower()
                    line = side_line.get(nm)
                    other = home if nm == away.lower() else away
                    if line is None:
                        continue
                    fair = fair_spread(slug, nick[nm], nick[other.lower()], line)
                    if fair:
                        posted = 1 / sel["price"]["d"]
                        rows.append(("spread", sel["name"], line, fair, posted, ev["name"],
                                     (fair - posted) / posted * 100))
            if total:
                for sel in total["selections"]:
                    fair = fair_total(slug, f"{nick[away.lower()]} vs. {nick[home.lower()]}", float(total["line"]),
                                      sel["type"] == "over")
                    if fair:
                        posted = 1 / sel["price"]["d"]
                        rows.append(("total", sel["name"], float(total["line"]), fair, posted,
                                     ev["name"], (fair - posted) / posted * 100))
            if ml:
                for sel in ml["selections"]:
                    posted = 1 / sel["price"]["d"]
                    if spread:
                        nm = sel["name"].strip("|").strip().lower()
                        if nm not in side_line:
                            continue
                        fair_line = S.spread_for_p(posted, float(total["line"]) if total else 44.0)
                        gap = abs(fair_line - side_line[nm])
                        if gap >= a.internal:
                            rows.append(("internal", sel["name"], fair_line, None, posted,
                                     ev["name"] + f" [ML implies {fair_line:+.1f}, posted "
                                     f"{side_line[nm]:+.1f}]", gap))

    prices = sorted([r for r in rows if r[0] != "internal"], key=lambda r: -r[6])
    internals = sorted([r for r in rows if r[0] == "internal"], key=lambda r: -r[6])

    print(f"== prices behind the exchange ladder  ({len(prices)} priced)")
    print(f"{'kind':8} {'selection':22} {'line':>6} {'fair%':>6} {'post%':>6} {'edge%':>7}  event")
    for kind, name, line, fair, posted, event, edge in prices[:a.top]:
        print(f"{kind:8} {name[:22]:22} {line:+6.1f} {fair*100:6.2f} {posted*100:6.2f} "
              f"{edge:+7.2f}  {event[:42]}")
    takes = [r for r in prices if r[6] >= a.min_edge * 100]
    print(f"{len(takes)} at or above +{a.min_edge*100:.0f}%")

    if internals:
        print(f"\n== internal: moneyline implies a handicap the book does not post (>= {a.internal} pts)")
        for kind, name, fair_line, _, posted, event, gap in internals[:8]:
            print(f"{name[:24]:24} ML {posted*100:5.2f}%  gap {gap:.1f} pts  {event[:70]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
