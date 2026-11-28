#!/usr/bin/env python3
"""ruin — bootstrap the bet set into bankroll paths and measure ruin, profit and terminal spread.

A drawdown figure is one path. This resamples the observed bets (with replacement) into many paths, applies the
staking policy and a bankroll, and reports the share that hits ruin, the share that ends ahead, and the terminal
distribution. Resampling keeps the observed edge and price mix, so the answer is about variance rather than about a
different theory.

  python3 ruin.py --data train_b15_devig.jsonl --sport ncaaf --bankroll 1000 --paths 2000
"""
import argparse, random, statistics, sys

import model_baseline as M

MIN_ROWS = 150


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train_devig.jsonl")
    ap.add_argument("--sport", default="ncaaf")
    ap.add_argument("--holdout-after", default="20261101")
    ap.add_argument("--min-edge", type=float, default=0.05)
    ap.add_argument("--bankroll", type=float, default=1000.0)
    ap.add_argument("--unit", type=float, default=10.0)
    ap.add_argument("--paths", type=int, default=2000)
    ap.add_argument("--horizon", type=int, default=117, help="bets per path; default matches the observed sample")
    ap.add_argument("--ruin-frac", type=float, default=0.2, help="ruin when the bankroll falls below this share")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()

    rows = [r for r in M.load(a.data) if r.get("odds") and r["sport"] == a.sport]
    train = [r for r in rows if r["date"] <= a.holdout_after]
    test = [r for r in rows if r["date"] > a.holdout_after]
    if len(train) < MIN_ROWS or not test:
        sys.exit("not enough rows")
    w = M.fit(train)
    bet = []
    for r in test:
        p = M.sigmoid(sum(x * y for x, y in zip(w, r["x"])))
        if p - r["fair"] >= a.min_edge:
            bet.append(r)
    if not bet:
        sys.exit("no bets at this gate")

    rng = random.Random(a.seed)
    terminals, ruined, ahead = [], 0, 0
    for _ in range(a.paths):
        bank = a.bankroll
        for _ in range(a.horizon):
            r = rng.choice(bet)
            size = a.unit * (1 if (p := M.sigmoid(sum(x * y for x, y in zip(w, r["x"])))) - r["fair"] < 0.08
                             else 2 if p - r["fair"] < 0.15 else 3)
            size = min(size, bank * 0.05)
            if r["y"]:
                dec = 1 + (r["odds"] / 100 if r["odds"] > 0 else 100 / abs(r["odds"]))
                bank += size * (dec - 1)
            else:
                bank -= size
            if bank <= a.bankroll * a.ruin_frac:
                break
        terminals.append(bank)
        ruined += bank <= a.bankroll * a.ruin_frac
        ahead += bank > a.bankroll

    terminals.sort()
    print(f"paths {a.paths}  horizon {a.horizon} bets  bankroll {a.bankroll:.0f}")
    print(f"ruin (<{a.ruin_frac:.0%}) {100 * ruined / a.paths:5.1f} %   ahead {100 * ahead / a.paths:5.1f} %")
    print(f"terminal median {statistics.median(terminals):9.2f}  p10 {terminals[len(terminals) // 10]:9.2f}  "
          f"p90 {terminals[9 * len(terminals) // 10]:9.2f}")


if __name__ == "__main__":
    main()
