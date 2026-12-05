#!/usr/bin/env python3
"""model_permarket — fit per (sport, market) rather than per sport.

A total and a spread are different bets with different drivers; one weight set per sport still averages them. This
splits every sport into moneyline / spread / total and scores each against the market, so the gap between "the model
is good at NCAAF" and "the model is good at NCAAF moneylines" is measured rather than assumed.

  python3 model_permarket.py --data train_b15_devig.jsonl --holdout-after 20261101
"""
import argparse, statistics, sys

import model_baseline as M
import model_v2 as V2

MIN_TRAIN, MIN_TEST = 200, 60
MARKETS = ("moneyline", "spread", "total")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train_devig.jsonl")
    ap.add_argument("--holdout-after", default="20261101")
    a = ap.parse_args()

    rows = [r for r in M.load(a.data) if r.get("fair") is not None and r.get("odds")]
    for r in rows:
        r["x"] = V2.feats(r)
    train = [r for r in rows if r["date"] <= a.holdout_after]
    test = [r for r in rows if r["date"] > a.holdout_after]
    print(f"train {len(train)} test {len(test)}")

    table = []
    for sport in sorted({r["sport"] for r in test}):
        for market in MARKETS:
            tr = [r for r in train if r["sport"] == sport and r["market"] == market]
            te = [r for r in test if r["sport"] == sport and r["market"] == market]
            if len(tr) < MIN_TRAIN or len(te) < MIN_TEST:
                continue
            w = V2.fit(tr)
            probs = [M.sigmoid(sum(x * y for x, y in zip(w, r["x"]))) for r in te]
            brier = statistics.mean((p - r["y"]) ** 2 for p, r in zip(probs, te))
            market_b = statistics.mean((r["fair"] - r["y"]) ** 2 for r in te)
            hit = sum(1 for p, r in zip(probs, te) if (p > 0.5) == (r["y"] == 1)) / len(te)
            verdict = "PLAY" if brier < market_b else "market"
            table.append((sport, market, len(te), brier, market_b, hit, verdict))

    table.sort(key=lambda x: x[3] - x[4])
    print(f"\n{'sport':8} {'market':10} {'n':>5} {'model':>7} {'market':>7} {'hit':>6}  verdict")
    for sport, market, n, b, mb, hit, v in table:
        print(f"{sport:8} {market:10} {n:5} {b:7.4f} {mb:7.4f} {hit:6.3f}  {v}")

    play = [t for t in table if t[6] == "PLAY"]
    print(f"\n{len(play)} of {len(table)} sport-market cells beat the market")
    for sport, market, n, b, mb, _, _ in play:
        print(f"  deploy: {sport} {market} (n={n}, {mb - b:+.4f} better than market)")


if __name__ == "__main__":
    main()
