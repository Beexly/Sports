#!/usr/bin/env python3
"""prop_price — apply the measured prop calibration to a raw prop price.

Prop prices are over-confident: fitted on a date split, the Platt slope is 0.792 (well under 1), which means the
market's 0.60 wins far less than 60 % of the time. This maps a raw price to a believable one, and reports the shift so
a caller can see how far it moved.

  python3 prop_price.py --price 0.62
  python3 prop_price.py --fit --db odds.db          # re-fit the pair on the settled corpus
"""
import argparse, math, sqlite3, statistics

# Two calibrators, and they must not be mixed. The Kalshi pair was fitted on binary YES/NO milestone
# contracts whose base rate is ~0.47 and whose YES side is retail-heavy; a two-way sportsbook over/under
# is symmetric and centred near 0.50, so carrying the Kalshi intercept (-0.461) onto a book stamps a
# phantom UNDER lean of ~9-14 points on every leg.
PRESETS = {
    "kalshi": (0.792, -0.461),   # binary YES/NO, fitted, date-split
    "book": (0.792, 0.0),        # two-way O/U: temperature only, so over + under stay exactly 1.0
    "raw": (1.0, 0.0),           # no correction
}
DEFAULT_A = 0.792
DEFAULT_B = -0.461


def logit(p):
    p = min(1 - 1e-6, max(1e-6, p))
    return math.log(p / (1 - p))


def sigmoid(z):
    return 1 / (1 + math.exp(-max(-30, min(30, z))))


def correct(p, a=DEFAULT_A, b=DEFAULT_B):
    return sigmoid(a * logit(p) + b)


def fit(db_path):
    db = sqlite3.connect(db_path)
    rows = [(float(m), int(y)) for m, y in db.execute(
        """SELECT first_mid, result FROM period_train
           WHERE first_mid IS NOT NULL AND result IN (0,1) AND first_mid > 0.01 AND first_mid < 0.99""")]
    a, b = 1.0, 0.0
    for _ in range(400):
        g1 = g2 = 0.0
        for p, y in rows:
            e = sigmoid(a * logit(p) + b) - y
            g1 += e * logit(p)
            g2 += e
        a -= 0.5 * g1 / len(rows)
        b -= 0.5 * g2 / len(rows)
    ece = statistics.mean(abs(correct(p, a, b) - y) for p, y in rows)
    return a, b, len(rows), ece


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--price", type=float)
    ap.add_argument("--preset", choices=list(PRESETS), default="kalshi")
    ap.add_argument("--fit", action="store_true")
    ap.add_argument("--db", default="odds.db")
    a = ap.parse_args()
    if a.fit:
        fa, fb, n, e = fit(a.db)
        print(f"fitted on {n} rows: a={fa:.4f} b={fb:.4f} mean|error| {e:.4f}")
        if fa < 1:
            print("a < 1 — the source is over-confident and the correction shrinks it toward 0.5")
        return
    if a.price is None:
        raise SystemExit("give --price or --fit")
    slope, icpt = PRESETS[a.preset]
    out = correct(a.price, slope, icpt)
    print(f"[{a.preset} a={slope} b={icpt}] {a.price:.4f} -> {out:.4f}  ({100 * (out - a.price):+.2f} prob pts)")


if __name__ == "__main__":
    main()
