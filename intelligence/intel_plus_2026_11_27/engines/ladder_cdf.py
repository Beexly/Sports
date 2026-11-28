#!/usr/bin/env python3
"""ladder_cdf — turn a strike ladder into a distribution.

A strike ladder on a spread or total *is* a CDF: P(margin <= k) read off the ask side, one rung at a time.
This engine rebuilds that CDF, differences it into a PMF, and reports median, quartiles and tails. It is the
`/implied_distribution` endpoint recommended in dossier G.

  python3 ladder_cdf.py --event KXNFLGAME-26NOV27DENPIT --type spread
  python3 ladder_cdf.py --venue polymarket --event 42864827... --type total --json
"""
import argparse, json, pathlib, sqlite3, statistics

DB = pathlib.Path(__file__).with_name("ladders.db")


def load(venue, event, mtype, ts_window=1800):
    db = sqlite3.connect(DB)
    rows = db.execute("""SELECT strike, bid, ask, bid_depth, ask_depth, MAX(ts) FROM ladder
        WHERE venue=? AND event_id=? AND market_type=? AND strike IS NOT NULL
          AND ts > (SELECT MAX(ts)-? FROM ladder WHERE event_id=?)
        GROUP BY strike ORDER BY strike""", (venue, event, mtype, ts_window if False else ts_window, event)).fetchall()
    db.close()
    return rows


def cdf(rows):
    """Rows alternate: the 'YES' side is low-strike (home covers) at low strikes for spreads."""
    pts = [(s, a if a is not None else (b if b is not None else None)) for s, b, a, _, _, _ in rows]
    pts = [(s, p) for s, p in pts if p is not None]
    return pts


def summarise(pts):
    if not pts:
        return {"n": 0}
    xs = [s for s, _ in pts]
    ps = [p for _, p in pts]
    pmf = {}
    prev = 0.0
    for s, p in pts:
        pmf[s] = max(0.0, p - prev)
        prev = p
    tot = sum(pmf.values()) or 1.0
    pmf = {k: v / tot for k, v in pmf.items()}
    acc, med, q1, q3, q5, q95 = 0.0, None, None, None, None, None
    for s in sorted(pmf):
        acc += pmf[s]
        if q5 is None and acc >= 0.05:
            q5 = s
        if q1 is None and acc >= 0.25:
            q1 = s
        if med is None and acc >= 0.50:
            med = s
        if q3 is None and acc >= 0.75:
            q3 = s
        if q95 is None and acc >= 0.95:
            q95 = s
    ev = sum(s * p for s, p in pmf.items())
    var = sum((s - ev) ** 2 * p for s, p in pmf.items())
    cover = next((s for s, p in pts if p >= 0.5), None)
    return {"n": len(pts), "cover_strike": cover, "median": med, "q1": q1, "q3": q3, "q5": q5, "q95": q95,
            "iqr": (q3 - q1) if q3 and q1 else None,
            "mean": round(ev, 3), "sd": round(var ** 0.5, 3) if var > 0 else None,
            "tails": {"p_under_min": round(pts[0][1], 4), "p_over_max": round(1 - pts[-1][1], 4)},
            "cdf": {str(s): round(p, 4) for s, p in pts}, "pmf": {str(s): round(p, 4) for s, p in sorted(pmf.items())}}


def main():
    ap = argparse.ArgumentParser(description="strike ladder -> PMF/CDF/quantiles")
    ap.add_argument("--venue", default="kalshi")
    ap.add_argument("--event", required=True)
    ap.add_argument("--type", default="spread")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--export", help="write the full CDF to this csv")
    a = ap.parse_args()
    pts = cdf(load(a.venue, a.event, a.type))
    out = summarise(pts)
    if a.export:
        import csv
        with open(a.export, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["strike", "cdf"])
            for s_, p_ in pts:
                w.writerow([s_, p_])
        print(f"exported {len(pts)} rungs -> {a.export}")
    if a.json:
        print(json.dumps(out, indent=1))
        return
    if not out.get("n"):
        print("no ladder slice")
        return
    print(f"{a.venue} {a.event} {a.type}: {out['n']} rungs")
    print(f"cover strike {out['cover_strike']}  median {out['median']}  IQR {out['q1']}..{out['q3']}  sd {out['sd']}")
    print(f"tails: P(<min)={out['tails']['p_under_min']}  P(>max)={out['tails']['p_over_max']}")
    print(f"quantiles: P5={out['q5']} P25={out['q1']} med={out['median']} P75={out['q3']} P95={out['q95']}")


if __name__ == "__main__":
    main()
