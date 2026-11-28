#!/usr/bin/env python3
"""model_persport — fit per sport instead of blending, and measure what the blend costs.

The blended model hides the structure: it beats college football, loses to the NBA, and the two cancel into a number
that describes neither. This fits one model per sport and reports each against the market, then the blend, so the
cost of blending is a measured quantity rather than a preference.

  python3 model_persport.py --data train_devig.jsonl --holdout-after 20261105
"""
import argparse, json, statistics, sys

import model_baseline as M

MIN_ROWS = 120


def score(model_rows, test_rows):
    w = M.fit(model_rows)
    probs = [M.sigmoid(sum(a * b for a, b in zip(w, r["x"]))) for r in test_rows]
    brier = statistics.mean((p - r["y"]) ** 2 for p, r in zip(probs, test_rows))
    hit = sum(1 for p, r in zip(probs, test_rows) if (p > 0.5) == (r["y"] == 1)) / len(test_rows)
    return w, brier, hit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train_devig.jsonl")
    ap.add_argument("--holdout-after", default="20261105")
    a = ap.parse_args()
    rows = M.load(a.data)
    train = [r for r in rows if r["date"] <= a.holdout_after]
    test = [r for r in rows if r["date"] > a.holdout_after]
    if not test:
        sys.exit("empty holdout")

    w_blend, b_blend, h_blend = score(train, test)
    print(f"blend      n={len(test):5}  brier {b_blend:.4f}  hit {h_blend:.3f}")

    total = 0
    for sport in sorted({r["sport"] for r in test}):
        sub_tr = [r for r in train if r["sport"] == sport]
        sub_te = [r for r in test if r["sport"] == sport]
        if len(sub_tr) < MIN_ROWS or len(sub_te) < 40:
            print(f"{sport:10} skipped (train {len(sub_tr)} / test {len(sub_te)})")
            continue
        w, b, h = score(sub_tr, sub_te)
        market = statistics.mean((r["fair"] - r["y"]) ** 2 for r in sub_te)
        verdict = "play" if b < market else "market"
        total += len(sub_te)
        print(f"{sport:10} n={len(sub_te):5}  brier {b:.4f}  market {market:.4f}  "
              f"hit {h:.3f}  weights {[round(x,2) for x in w]}  -> {verdict}")
    print(f"\nper-sport models cover {total} of {len(test)} test rows; the rest fall back to the blend")


if __name__ == "__main__":
    main()
