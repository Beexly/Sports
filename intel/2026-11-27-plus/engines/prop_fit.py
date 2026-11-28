#!/usr/bin/env python3
"""prop_fit - fit the book-side calibrator on real settlements.

p_cal = sigmoid(a + b * logit(p_fair)). If the market's own fair price is already honest, expect a ~ 0 and b ~ 1; a
b < 1 means the market is over-confident and the correction adds value. This is the fit that replaces the borrowed
Kalshi intercept, and it prints the ECE it actually achieves rather than the one we hope for.

  python3 prop_fit.py --league nhl --min-n 200
"""
import argparse, math, sqlite3
from collections import defaultdict

EPS = 1e-6


def logit(p):
    p = min(1 - EPS, max(EPS, p))
    return math.log(p / (1 - p))


def sig(x):
    return 1 / (1 + math.exp(-x))


def fit(xs, ys, ridge=1e-6, iters=4000, lr=0.35):
    """Plain 2-parameter logistic fit by full-batch gradient descent - no scipy dependency, deterministic."""
    a = b = 0.0
    n = len(xs)
    for _ in range(iters):
        ga = gb = 0.0
        for x, y in zip(xs, ys):
            e = sig(a + b * x) - y
            ga += e
            gb += e * x
        a -= lr * (ga / n + ridge * a)
        b -= lr * (gb / n + ridge * (b - 1.0))
    return a, b


def ece(pairs, bins=10):
    buckets = defaultdict(list)
    for p, y in pairs:
        buckets[min(bins - 1, int(p * bins))].append((p, y))
    tot = sum(len(v) for v in buckets.values())
    return sum(len(v) / tot * abs(sum(p for p, _ in v) / len(v) - sum(y for _, y in v) / len(v))
               for v in buckets.values() if v)


def brier(pairs):
    return sum((p - y) ** 2 for p, y in pairs) / len(pairs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--league", default="nhl")
    ap.add_argument("--db", default="props.db")
    ap.add_argument("--min-n", type=int, default=100)
    ap.add_argument("--split", default=None, help="holdout: date >= this trains on the rest")
    a = ap.parse_args()

    db = sqlite3.connect(a.db, timeout=30)
    rows = db.execute("""
        SELECT s.stat, s.date, s.over_won, avg(b.fair_over)
          FROM prop_settled s JOIN book_props b
            ON b.league = s.league AND b.player = s.player AND b.date LIKE s.date || '%'
           AND b.stat = s.stat AND b.line = s.line
         WHERE s.league = ? AND b.fair_over IS NOT NULL
         GROUP BY s.stat, s.date, s.player, s.line""", (a.league.upper(),)).fetchall()
    if not rows:
        raise SystemExit("nothing joined yet - run prop_settle.py first")
    print(f"{len(rows)} settled levels, {len({r[1] for r in rows})} dates")

    by_stat = defaultdict(list)
    for stat, date, y, fair in rows:
        by_stat[stat].append((fair, y, date))

    per = {}
    for stat, lst in sorted(by_stat.items(), key=lambda kv: -len(kv[1])):
        if len(lst) < a.min_n:
            continue
        if a.split:
            tr = [(f, y) for f, y, d in lst if d < a.split]
            te = [(f, y) for f, y, d in lst if d >= a.split]
        else:
            cut = int(len(lst) * 0.7)
            tr = [(f, y) for f, y, _ in lst[:cut]]
            te = [(f, y) for f, y, _ in lst[cut:]]
        if len(tr) < a.min_n // 2 or not te:
            continue
        aa, bb = fit([logit(f) for f, _ in tr], [y for _, y in tr])
        before = [(f, y) for f, y in te]
        after = [(sig(aa + bb * logit(f)), y) for f, y in te]
        per[stat] = (len(lst), aa, bb, brier(before), brier(after), ece(before), ece(after))
        print(f"{stat:26} n={len(lst):5} a={aa:+.3f} b={bb:.3f}  brier {brier(before):.4f}->{brier(after):.4f}"
              f"  ece {ece(before):.4f}->{ece(after):.4f}")

    allpairs = [(f, y, d) for _, lst in by_stat.items() for f, y, d in lst]
    allpairs.sort(key=lambda t: t[2])
    cut = int(len(allpairs) * 0.7)
    aa, bb = fit([logit(f) for f, _, _ in allpairs[:cut]], [y for _, y, _ in allpairs[:cut]])
    te = allpairs[cut:]
    after = [(sig(aa + bb * logit(f)), y) for f, y, _ in te]
    before = [(f, y) for f, y, _ in te]
    print(f"\nPOOLED {a.league.upper()}  a={aa:+.3f} b={bb:.3f}  brier {brier(before):.4f}->{brier(after):.4f}"
          f"  ece {ece(before):.4f}->{ece(after):.4f}  (n_test={len(te)})")
    print(f"  market base rate {sum(y for _, y, _ in te) / len(te):.4f}, mean fair {sum(f for f, _, _ in te) / len(te):.4f}")


if __name__ == "__main__":
    main()
