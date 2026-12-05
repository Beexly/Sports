#!/usr/bin/env python3
"""backtest — flat-stake the model and report what it would actually have returned.

Brier is a scoring rule; money is the point. This walks the holdout in date order, bets when the model's probability
beats the de-vigged fair by ``--min-edge`` in a sport the per-sport harness says to play, and settles at the real
price. It reports staked, returned, ROI, hit rate, and the drawdown, split by sport and by edge band so a good
average cannot hide a bad tail.

  python3 backtest.py --data train_devig.jsonl --holdout-after 20261101 --min-edge 0.03 --stake 10
"""
import argparse, statistics, sys

import model_baseline as M

MIN_ROWS = 120


def settle(odds, y, stake):
    """Gross return on a winning unit stake at American odds; 0 on a loss."""
    if not y or not odds:
        return 0.0
    dec = 1.0 + (odds / 100.0 if odds > 0 else 100.0 / abs(odds))
    return stake * dec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train_devig.jsonl")
    ap.add_argument("--holdout-after", default="20261101")
    ap.add_argument("--min-edge", type=float, default=0.03)
    ap.add_argument("--stake", type=float, default=10.0)
    ap.add_argument("--sports", nargs="*", default=None, help="restrict to sports that passed the per-sport gate")
    a = ap.parse_args()

    rows = [r for r in M.load(a.data) if r.get("odds")]
    train = [r for r in rows if r["date"] <= a.holdout_after]
    test = sorted((r for r in rows if r["date"] > a.holdout_after), key=lambda r: r["date"])
    if not test:
        sys.exit("empty holdout")

    models = {}
    for sport in {r["sport"] for r in rows}:
        sub = [r for r in train if r["sport"] == sport]
        if len(sub) >= MIN_ROWS:
            models[sport] = M.fit(sub)
    if not models:
        sys.exit("no sport had enough training rows")

    bank = 0.0
    staked = 0.0
    peak = 0.0
    drawdown = 0.0
    bets, by_sport, by_band = [], {}, {}

    for r in test:
        w = models.get(r["sport"])
        if w is None:
            continue
        if a.sports and r["sport"] not in a.sports:
            continue
        p = M.sigmoid(sum(x * y for x, y in zip(w, r["x"])))
        edge = p - r["fair"]
        if edge < a.min_edge:
            continue
        ret = settle(r["odds"], r["y"], a.stake)
        bank += ret - a.stake
        staked += a.stake
        peak = max(peak, bank)
        drawdown = min(drawdown, bank - peak)
        bets.append((edge, ret - a.stake, r))
        s = by_sport.setdefault(r["sport"], [0, 0.0])
        s[0] += 1
        s[1] += ret - a.stake
        band = min(0.20, round(edge - edge % 0.02, 2))
        b = by_band.setdefault(band, [0, 0.0])
        b[0] += 1
        b[1] += ret - a.stake

    if not bets:
        sys.exit(f"no bets cleared min edge {a.min_edge}")

    n = len(bets)
    wins = sum(1 for _, pl, _ in bets if pl > 0)
    print(f"bets {n}  staked {staked:.2f}  returned {staked + bank:.2f}  profit {bank:+.2f}  "
          f"ROI {100 * bank / staked:+.2f} %  hit {wins / n:.3f}  max drawdown {drawdown:.2f}")
    avg_edge = statistics.mean(e for e, _, _ in bets)
    print(f"mean edge taken {avg_edge:.4f}  (gate {a.min_edge})")
    print("\nby sport:")
    for sp, (bn, pl) in sorted(by_sport.items(), key=lambda kv: -kv[1][1]):
        print(f"  {sp:8} bets {bn:4}  profit {pl:+9.2f}  ROI {100 * pl / (bn * a.stake):+7.2f} %")
    print("\nby edge band:")
    for bd, (bn, pl) in sorted(by_band.items()):
        print(f"  {bd:+.2f}   bets {bn:4}  profit {pl:+9.2f}  ROI {100 * pl / (bn * a.stake):+7.2f} %")


if __name__ == "__main__":
    main()
