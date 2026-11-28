#!/usr/bin/env python3
"""folds — walk-forward blocks: is the edge stable, or was it one hot streak?

Splits the holdout into consecutive date blocks, fits only on data before each block, and reports block ROI. A real
edge shows up in most blocks at varying size; a streak shows up as one block carrying everything and the rest flat or
negative. This is the instrument the headline ROI cannot provide.

  python3 folds.py --data train_b15_devig.jsonl --sport ncaaf --blocks 6 --min-edge 0.05
"""
import argparse, statistics, sys

import model_baseline as M

MIN_ROWS = 150


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train_devig.jsonl")
    ap.add_argument("--sport", default="ncaaf")
    ap.add_argument("--blocks", type=int, default=6)
    ap.add_argument("--min-edge", type=float, default=0.05)
    ap.add_argument("--stake", type=float, default=10.0)
    a = ap.parse_args()

    rows = [r for r in M.load(a.data) if r.get("odds") and r["sport"] == a.sport]
    dates = sorted({r["date"] for r in rows})
    if len(dates) < a.blocks * 3:
        sys.exit(f"only {len(dates)} dates, need at least {a.blocks * 3}")
    size = len(dates) // (a.blocks + 1)
    print(f"{len(rows)} rows over {len(dates)} dates, {a.blocks} blocks of {size} dates")

    results = []
    for b in range(a.blocks):
        cut_idx = size * (b + 1)
        train_dates = set(dates[:cut_idx])
        block_dates = set(dates[cut_idx:cut_idx + size])
        train = [r for r in rows if r["date"] in train_dates]
        block = [r for r in rows if r["date"] in block_dates]
        if len(train) < MIN_ROWS or not block:
            print(f"  block {b+1}: skipped (train {len(train)}, bet {len(block)})")
            continue
        w = M.fit(train)
        staked = profit = bets = wins = 0.0
        for r in block:
            p = M.sigmoid(sum(x * y for x, y in zip(w, r["x"])))
            if p - r["fair"] < a.min_edge:
                continue
            bets += 1
            staked += a.stake
            if r["y"]:
                dec = 1 + (r["odds"] / 100 if r["odds"] > 0 else 100 / abs(r["odds"]))
                profit += a.stake * (dec - 1)
                wins += 1
            else:
                profit -= a.stake
        roi = 100 * profit / staked if staked else 0.0
        first, last = min(block_dates), max(block_dates)
        print(f"  block {b+1} {first}-{last}: bets {int(bets):3}  profit {profit:+8.2f}  ROI {roi:+7.2f} %  "
              f"hit {wins / bets if bets else 0:.3f}")
        if bets:
            results.append(roi)

    if results:
        pos = sum(1 for r in results if r > 0)
        print(f"\n{pos} of {len(results)} betting blocks positive; median ROI {statistics.median(results):+.2f} %")


if __name__ == "__main__":
    main()
