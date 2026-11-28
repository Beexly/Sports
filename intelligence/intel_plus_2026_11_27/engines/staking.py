#!/usr/bin/env python3
"""staking — flat vs fractional Kelly vs edge-tiered on the same bets.

A positive ROI is not a staking plan. This replays the identical qualifying bet set under three policies and reports
profit, ROI, drawdown and the ruin risk, so the policy is chosen from measured drawdown rather than taste.

Policies:
  flat        one unit per bet
  kelly       quarter-Kelly per bet from the model's own probability (capped at 4 % of a 1000 bankroll)
  tiered      units scale with the edge: 1x under 0.08, 2x under 0.15, 3x at or above

  python3 staking.py --data train_devig.jsonl --sport ncaaf --holdout-after 20261101
"""
import argparse, statistics, sys

import model_baseline as M

MIN_ROWS = 120
BANKROLL = 1000.0


def unit_size(policy, edge, stake):
    if policy == "flat":
        return stake
    if policy == "tiered":
        return stake * (1 if edge < 0.08 else 2 if edge < 0.15 else 3)
    return None  # kelly is computed from the price, not the edge


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train_devig.jsonl")
    ap.add_argument("--sport", default="ncaaf")
    ap.add_argument("--holdout-after", default="20261101")
    ap.add_argument("--min-edge", type=float, default=0.05)
    ap.add_argument("--stake", type=float, default=10.0)
    a = ap.parse_args()

    rows = [r for r in M.load(a.data) if r.get("odds")]
    train = [r for r in rows if r["date"] <= a.holdout_after and r["sport"] == a.sport]
    test = sorted((r for r in rows if r["date"] > a.holdout_after and r["sport"] == a.sport),
                  key=lambda r: r["date"])
    if len(train) < MIN_ROWS or not test:
        sys.exit(f"not enough rows: train {len(train)} test {len(test)}")
    w = M.fit(train)

    bets = []
    for r in test:
        p = M.sigmoid(sum(x * y for x, y in zip(w, r["x"])))
        edge = p - r["fair"]
        if edge >= a.min_edge:
            bets.append((edge, p, r))
    if not bets:
        sys.exit("no bets")

    print(f"{len(bets)} bets, mean edge {statistics.mean(b[0] for b in bets):.4f}")
    for policy in ("flat", "tiered", "kelly"):
        bank = 0.0
        staked = 0.0
        peak = 0.0
        dd = 0.0
        for edge, p, r in bets:
            size = unit_size(policy, edge, a.stake)
            if size is None:
                book = 100 / (r["odds"] + 100) if r["odds"] > 0 else -r["odds"] / (-r["odds"] + 100)
                b = 1 / book - 1
                f = max(0.0, (p * (b + 1) - 1) / b) / 4
                size = round(min(0.04, f) * BANKROLL, 2)
            dec = 1 + (r["odds"] / 100 if r["odds"] > 0 else 100 / abs(r["odds"]))
            pl = size * (dec - 1) if r["y"] else -size
            bank += pl
            staked += size
            peak = max(peak, bank)
            dd = min(dd, bank - peak)
        print(f"  {policy:7} staked {staked:9.2f}  profit {bank:+9.2f}  ROI {100 * bank / staked:+7.2f} %  "
              f"max dd {dd:8.2f}  ({100 * abs(dd) / max(1, staked):.1f} % of turnover)")


if __name__ == "__main__":
    main()
