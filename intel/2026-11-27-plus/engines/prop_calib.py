#!/usr/bin/env python3
"""prop_calib — calibration of prop prices, and an isotonic correction fitted out-of-sample.

Prop markets are the least calibrated corner of the board: longshot bias is strongest there and the tails are where
stake is actually deployed. This measures the reliability of the price itself, fits an isotonic map on one half of the
rows, and reports ECE before and after on the other half — so "calibrated" is a measurement, not an adjective.

  python3 prop_calib.py --db odds.db --bins 10
"""
import argparse, random, sqlite3, statistics

BINS = 10


def ece(pairs, bins=BINS):
    tot = 0.0
    n = len(pairs)
    for i in range(bins):
        lo, hi = i / bins, (i + 1) / bins
        sub = [(p, y) for p, y in pairs if lo <= p < hi or (i == bins - 1 and p >= hi)]
        if not sub:
            continue
        mp = statistics.mean(p for p, _ in sub)
        obs = statistics.mean(y for _, y in sub)
        tot += abs(mp - obs) * len(sub) / max(1, n)
    return tot


def reliability(pairs, bins=BINS):
    out = []
    for i in range(bins):
        lo, hi = i / bins, (i + 1) / bins
        sub = [(p, y) for p, y in pairs if lo <= p < hi or (i == bins - 1 and p >= hi)]
        if len(sub) < 10:
            continue
        out.append((lo, hi, len(sub), statistics.mean(p for p, _ in sub), statistics.mean(y for _, y in sub)))
    return out


def isotonic(pairs):
    """Pool-adjacent-violators on sorted price levels; returns a step map."""
    s = sorted(pairs)
    blocks = [[p, y, 1] for p, y in s]
    i = 0
    while i < len(blocks) - 1:
        if blocks[i][1] / blocks[i][2] > blocks[i + 1][1] / blocks[i + 1][2]:
            blocks[i][0] = (blocks[i][0] * blocks[i][2] + blocks[i + 1][0] * blocks[i + 1][2]) / (
                blocks[i][2] + blocks[i + 1][2])
            blocks[i][1] += blocks[i + 1][1]
            blocks[i][2] += blocks[i + 1][2]
            blocks.pop(i + 1)
            i = max(0, i - 1)
        else:
            i += 1
    return [(b[0], b[1] / b[2]) for b in blocks]


def apply_map(p, table):
    prev = None
    for x, y in table:
        if p <= x:
            return y
        prev = y
    return prev if prev is not None else p


def brier_of(pairs):
    return statistics.mean((p - y) ** 2 for p, y in pairs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="odds.db")
    ap.add_argument("--bins", type=int, default=BINS)
    ap.add_argument("--split", type=float, default=0.5)
    a = ap.parse_args()
    db = sqlite3.connect(a.db)
    rows = [(float(m), int(y)) for m, y in db.execute(
        """SELECT first_mid, result FROM period_train
           WHERE first_mid IS NOT NULL AND result IN (0, 1) AND first_mid > 0.01 AND first_mid < 0.99""")]
    if len(rows) < 200:
        raise SystemExit(f"only {len(rows)} settled prop rows")
    random.Random(11).shuffle(rows)
    cut = int(len(rows) * a.split)
    train, test = rows[:cut], rows[cut:]

    print(f"n={len(rows)} train={len(train)} test={len(test)}")
    print("\nraw price reliability (test):")
    for lo, hi, n, mp, obs in reliability(test, a.bins):
        print(f"  {lo:.1f}-{hi:.1f}  n={n:5}  said {mp:.3f}  happened {obs:.3f}")

    table = isotonic(train)
    corrected = [(min(0.985, max(0.015, apply_map(p, table))), y) for p, y in test]

    # Platt scaling: a two-parameter logistic on the logit of the price, which cannot collapse the tails
    import math
    L = lambda p: math.log(min(1 - 1e-6, max(1e-6, p)) / (1 - min(1 - 1e-6, max(1e-6, p))))
    S = lambda z: 1 / (1 + math.exp(-max(-30, min(30, z))))
    a1, a2 = 1.0, 0.0
    for _ in range(400):
        g1 = g2 = 0.0
        for p, y in train:
            e = S(a1 * L(p) + a2) - y
            g1 += e * L(p)
            g2 += e
        a1 -= 0.5 * g1 / len(train)
        a2 -= 0.5 * g2 / len(train)
    platt = [(S(a1 * L(p) + a2), y) for p, y in test]
    print(f"\nplatt a={a1:.3f} b={a2:.3f}")
    print(f"ECE platt    {ece(platt, a.bins):.4f}")
    print(f"Brier platt {brier_of(platt):.4f}")
    print(f"\nECE raw      {ece(test, a.bins):.4f}")
    print(f"ECE isotonic {ece(corrected, a.bins):.4f}")
    print(f"Brier raw {brier_of(test):.4f}  isotonic {brier_of(corrected):.4f}")
    print("\ncorrection map (price -> corrected), every 10th step:")
    for x, y in table[::max(1, len(table) // 10)]:
        print(f"  {x:.3f} -> {y:.3f}")


if __name__ == "__main__":
    main()
