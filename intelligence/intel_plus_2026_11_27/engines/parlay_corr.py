#!/usr/bin/env python3
"""parlay_corr — measure actual same-game joint rates against the independence product.

A parlay price is only wrong if the legs are correlated and the book priced them as independent. This engine takes
settled markets sharing an event, pairs them, and compares the realised joint hit rate with the product of the
individual rates — the gap *is* the correlation the book has to charge for.

  python3 parlay_corr.py --db odds.db --min-legs 2 --out parlay_corr.csv
"""
import argparse, csv, itertools, sqlite3, statistics


def rows(db):
    out = {}
    for series, ticker, y in db.execute("SELECT series, ticker, result FROM period_train"):
        parts = ticker.split("-")
        if len(parts) < 3:
            continue
        event = "-".join(parts[1:-1])          # SERIES-DATEAWAYHOME-STRIKE
        out.setdefault(event, []).append((series, ticker, y))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="odds.db")
    ap.add_argument("--min-events", type=int, default=4)
    ap.add_argument("--out", default="parlay_corr.csv")
    a = ap.parse_args()
    db = sqlite3.connect(a.db)
    by_event = rows(db)
    pairs = {}
    for event, legs in by_event.items():
        if len(legs) < 2:
            continue
        for (s1, t1, y1), (s2, t2, y2) in itertools.combinations(legs, 2):
            if s1 == s2:                       # same ladder, adjacent rungs — not an SGP pair
                continue
            k = tuple(sorted((s1, s2)))
            pairs.setdefault(k, []).append((y1, y2))
    out = []
    for (s1, s2), obs in pairs.items():
        if len(obs) < a.min_events:
            continue
        p1 = statistics.mean(o[0] for o in obs)
        p2 = statistics.mean(o[1] for o in obs)
        joint = statistics.mean(1.0 if (o[0] and o[1]) else 0.0 for o in obs)
        corr = joint - p1 * p2
        out.append({"leg_a": s1, "leg_b": s2, "n": len(obs), "p_a": round(p1, 4), "p_b": round(p2, 4),
                    "joint": round(joint, 4), "independence": round(p1 * p2, 4),
                    "corr_pts": round(corr, 4)})
    out.sort(key=lambda r: -abs(r["corr_pts"]))
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()) if out else ["leg_a"])
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} leg pairs -> {a.out}")
    for r in out[:8]:
        print(f"  {r['leg_a']} x {r['leg_b']}: n={r['n']} joint {r['joint']:.3f} vs indep "
              f"{r['independence']:.3f} ({r['corr_pts']:+.3f})")


if __name__ == "__main__":
    main()
