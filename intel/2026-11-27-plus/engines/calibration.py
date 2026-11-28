#!/usr/bin/env python3
"""calibration — the accuracy instrument: reliability curve, ECE, log-loss, per-bucket skill.

A model is not accurate because its Brier is low; it is accurate when its 0.60s win 60 % of the time. This builds
the reliability table, the expected calibration error, and the per-bucket skill against the market, so a claim of
"better" has a shape and a size.

  python3 calibration.py --data train.jsonl --holdout-after 20261110 --bins 10
"""
import argparse, json, math, statistics, sys

import model_baseline as M


def load(path, cut):
    rows = [r for r in M.load(path) if r["date"] > cut]
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train.jsonl")
    ap.add_argument("--holdout-after", default="20261110")
    ap.add_argument("--bins", type=int, default=10)
    ap.add_argument("--weights", help="comma separated 4 weights; omit to refit on the training slice")
    ap.add_argument("--sport", help="restrict to one sport")
    a = ap.parse_args()
    allrows = [r for r in M.load(a.data) if not a.sport or r["sport"] == a.sport]
    tr = [r for r in allrows if r["date"] <= a.holdout_after]
    te = [r for r in allrows if r["date"] > a.holdout_after]
    if not te:
        sys.exit("empty holdout")
    w = [float(x) for x in a.weights.split(",")] if a.weights else M.fit(tr)
    probs = [M.sigmoid(sum(wi * xi for wi, xi in zip(w, r["x"]))) for r in te]
    ys = [r["y"] for r in te]
    mk = [r["implied"] for r in te]

    print(f"n={len(te)}  sport={a.sport or 'all'}  weights={[round(x,3) for x in w]}")
    logloss = lambda ps: -statistics.mean(y * math.log(max(1e-9, p)) + (1 - y) * math.log(max(1e-9, 1 - p))
                                          for p, y in zip(ps, ys))
    brier = lambda ps: statistics.mean((p - y) ** 2 for p, y in zip(ps, ys))
    print(f"model  brier {brier(probs):.4f}  logloss {logloss(probs):.4f}")
    print(f"market brier {brier(mk):.4f}  logloss {logloss(mk):.4f}")

    print(f"\nreliability ({a.bins} bins): bin  n  mean_p  obs_rate  gap")
    ece = 0.0
    for i in range(a.bins):
        lo, hi = i / a.bins, (i + 1) / a.bins
        idx = [j for j, p in enumerate(probs) if lo <= p < hi or (i == a.bins - 1 and p == 1.0)]
        if not idx:
            continue
        mp = statistics.mean(probs[j] for j in idx)
        obs = statistics.mean(ys[j] for j in idx)
        gap = abs(mp - obs)
        ece += gap * len(idx) / len(te)
        print(f"  {lo:.1f}-{hi:.1f}  {len(idx):4}  {mp:.3f}  {obs:.3f}  {gap:+.3f}")
    print(f"ECE {ece:.4f}")

    print("\nskill by price band (model vs market, Brier):")
    for lo, hi in ((0, .2), (.2, .4), (.4, .6), (.6, .8), (.8, 1.01)):
        idx = [j for j, p in enumerate(mk) if lo <= p < hi]
        if len(idx) < 20:
            continue
        print(f"  {lo:.1f}-{hi:.1f}  n={len(idx):4}  model {statistics.mean((probs[j]-ys[j])**2 for j in idx):.4f}"
              f"  market {statistics.mean((mk[j]-ys[j])**2 for j in idx):.4f}")


if __name__ == "__main__":
    main()
