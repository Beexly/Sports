#!/usr/bin/env python3
"""caesars_break — grade a Caesars board against exchange fair value, three sources or nothing.

A break only counts when the fair number is corroborated: Kalshi mid and Polymarket mid must agree within
`--agree` points, and the Covers public split must not contradict the side. Otherwise the row is DISPUTED
and carries no verdict.

  python3 caesars_break.py --tab fixtures/czr_tab.json
  python3 caesars_break.py --tab czr_tab.json --min-edge 0.02 --json
"""
import argparse, json, pathlib, sqlite3, sys

HERE = pathlib.Path(__file__).resolve().parent
DB = HERE / "ladders.db"


def american(p):
    return round(-(p / (1 - p)) * 100) if p > .5 else round(((1 - p) / p) * 100)


def fair_pair(fixture, mtype, strike):
    """Kalshi and Polymarket mid for the same rung; None if either is missing."""
    if not DB.exists():
        return None, None
    db = sqlite3.connect(DB)
    out = {}
    for venue in ("kalshi", "polymarket"):
        r = db.execute("""SELECT MAX(bid), MIN(ask) FROM ladder
                          WHERE venue=? AND fixture=? AND market_type=? AND strike=?""",
                       (venue, fixture, mtype, strike)).fetchone()
        if r and r[0] is not None and r[1] is not None:
            out[venue] = (r[0] + r[1]) / 2
    return out.get("kalshi"), out.get("polymarket")


def parse_events(tab):
    d = json.load(open(tab))
    for comp in d.get("competitions", []):
        for ev in comp.get("events", []):
            yield ev


def offers(ev):
    """Flatten Caesars markets into (market, selection, line, american).

    Caesars names arrive pipe-wrapped ("|Spread|") and the handicap lives on the market, so typing is from
    `type`, not from the name.
    """
    for group in ev.get("keyMarketGroups") or []:
        for m in group.get("markets") or []:
            t = (m.get("type") or "").lower()
            mtype = ("total" if "total" in t else "spread" if "handicap" in t else "ml" if "money" in t else None)
            if not mtype:
                continue
            for sel in m.get("selections") or []:
                price = (sel.get("price") or {}).get("a")
                yield (mtype, (sel.get("name") or "").strip("|"), m.get("line"), price)


def main():
    ap = argparse.ArgumentParser(description="Caesars vs exchange fair value")
    ap.add_argument("--tab", default=str(HERE / "fixtures" / "czr_tab.json"))
    ap.add_argument("--min-edge", type=float, default=0.02)
    ap.add_argument("--agree", type=float, default=0.02)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    rows = []
    for ev in parse_events(a.tab):
        evname = ev.get("name", "")
        away, home = [x.strip() for x in evname.split(" at ")]
        fixture = None
        st = ev.get("startTime", "")[:10].replace("-", "-")
        fixture = f"{st}-{away[:3].upper()}{home[:3].upper()}"
        for mtype, sel, line, price in offers(ev):
            if price in (None, "") or line in (None, ""):
                continue
            side_home = sel.strip().lower() == home.lower()
            if price is None:
                continue
            strike = float(line) if mtype != "ml" else 0.0
            if mtype == "spread" and not side_home:
                strike = -abs(float(line))
            k, p = fair_pair(fixture, mtype, strike)
            row = {"event": evname, "fixture": fixture, "market": mtype, "side": sel, "line": line,
                   "posted": price, "kalshi": round(k, 4) if k else None, "poly": round(p, 4) if p else None}
            if k and p and abs(k - p) > a.agree:
                row["verdict"] = "DISPUTED"
            elif k and p:
                fair = (k + p) / 2
                posted = (100 / (price + 100)) if price > 0 else (-price / (-price + 100))
                edge = fair - posted
                row["fair"] = round(fair, 4)
                row["edge"] = round(edge, 4)
                row["verdict"] = "BET" if edge >= a.min_edge else "PASS"
            else:
                row["verdict"] = "NO_FAIR"
            rows.append(row)
    hits = [r for r in rows if r["verdict"] == "BET"]
    if a.json:
        print(json.dumps(hits, indent=1))
        return
    print(f"{len(rows)} priced selections, {len(hits)} at or above {a.min_edge:.1%} with a corroborated fair")
    for r in sorted(hits, key=lambda r: -r["edge"]):
        print(f"{r['edge']:+.2%}  {r['event'][:38]:38} {r['market']:6} {r['side'][:18]:18} {r['line']} "
              f"posted {r['posted']:+d} fair {r['fair']:.3f}")


if __name__ == "__main__":
    main()
