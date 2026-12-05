#!/usr/bin/env python3
"""epoch_audit — counterfactual replay: what would the current stack have let through?

Every historical settled row is re-scored by the present gates — per-market model, calibrated probability, edge gate,
sport skip list — and sorted into what it would have bet, passed, and avoided. This is not a live record and never
should be presented as one: it is a hypothetical walk-forward replay on already-known outcomes.

  python3 epoch_audit.py --data train_b15_devig.jsonl --holdout-after 20261101
"""
import argparse, statistics, sys

import model_baseline as M
import model_v2 as V2

MIN_TRAIN = 200
SKIP = {"nba": {"spread"}}          # measured losers in PER_MARKET.md


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train_b15_devig.jsonl")
    ap.add_argument("--holdout-after", default="20261101")
    ap.add_argument("--min-edge", type=float, default=0.05)
    ap.add_argument("--slope", type=float, default=0.792)
    ap.add_argument("--intercept", type=float, default=0.0, help="0 = symmetric book calibration")
    a = ap.parse_args()

    rows = [r for r in M.load(a.data) if r.get("fair") is not None and r.get("odds")]
    for r in rows:
        r["x"] = V2.feats(r)
    train = [r for r in rows if r["date"] <= a.holdout_after]
    test = [r for r in rows if r["date"] > a.holdout_after]
    if not test:
        sys.exit("empty holdout")

    models = {}
    for sport in {r["sport"] for r in rows}:
        for market in {r["market"] for r in rows}:
            sub = [r for r in train if r["sport"] == sport and r["market"] == market]
            if len(sub) >= MIN_TRAIN:
                models[(sport, market)] = V2.fit(sub)

    import math
    def cal(p):
        p = min(1 - 1e-6, max(1e-6, p))
        return 1 / (1 + math.exp(-(a.slope * math.log(p / (1 - p)) + a.intercept)))

    bet = passed = skipped_market = 0
    won = lost = 0
    avoided_loss = avoided_win = 0
    for r in test:
        w = models.get((r["sport"], r["market"]))
        if w is None:
            continue
        p = cal(M.sigmoid(sum(x * y for x, y in zip(w, r["x"]))))
        edge = p - r["fair"]
        if edge < a.min_edge:
            passed += 1
            if r["y"] == 0:
                avoided_loss += 1
            else:
                avoided_win += 1
            continue
        if r["market"] in SKIP.get(r["sport"], set()):
            skipped_market += 1
            continue
        bet += 1
        if r["y"]:
            won += 1
        else:
            lost += 1

    scored = bet + passed + skipped_market
    print(f"replayed {scored} settled rows (COUNTERFACTUAL, not live picks)")
    print(f"  would bet     {bet:5}  ({100 * bet / max(1, scored):.1f} %)  record {won}-{lost}")
    print(f"  would pass    {passed:5}  (of those, {avoided_loss} were losses — avoided)")
    print(f"  skipped: sport-market blacklist {skipped_market}")
    if bet:
        print(f"  hit {won / bet:.3f}  (avoided-loss rate among passes {avoided_loss / max(1, passed):.3f})")


if __name__ == "__main__":
    main()
