#!/usr/bin/env python3
"""model_baseline — the loop closes: fit on the corpus, score against the market's own price.

Deliberately small and transparent: a logistic model on three features (market implied, money-minus-ticket gap,
book count) with a date split, scored by Brier against the market implied probability on the same rows. If it
cannot beat the market here it should not be trusted with money; if it can, the gap features are worth more work.

  python3 model_baseline.py --data train.jsonl --holdout-after 20261115
"""
import argparse, json, math, statistics, sys


def load(path):
    rows = []
    for line in open(path):
        r = json.loads(line)
        if r.get("implied") is None or r.get("y") not in (0, 1):
            continue
        r["x"] = [1.0, r["implied"], ((r.get("money_pct") or 0) - (r.get("ticket_pct") or 0)) / 100.0,
                  min(12, r.get("books") or 0) / 12.0]
        rows.append(r)
    return rows


def sigmoid(z):
    return 1 / (1 + math.exp(-max(-30, min(30, z))))


def fit(rows, iters=3000, lr=0.35):
    w = [0.0] * 4
    for _ in range(iters):
        g = [0.0] * 4
        for r in rows:
            p = sigmoid(sum(wi * xi for wi, xi in zip(w, r["x"])))
            e = p - r["y"]
            for i in range(4):
                g[i] += e * r["x"][i]
        for i in range(4):
            w[i] -= lr * g[i] / max(1, len(rows))
    return w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train.jsonl")
    ap.add_argument("--holdout-after", default="20261115")
    ap.add_argument("--baseline", default="implied", choices=["implied", "fair"])
    a = ap.parse_args()
    rows = load(a.data)
    tr = [r for r in rows if r["date"] <= a.holdout_after]
    te = [r for r in rows if r["date"] > a.holdout_after]
    if len(tr) < 100 or len(te) < 50:
        sys.exit(f"not enough rows: train {len(tr)} / test {len(te)}")
    w = fit(tr)
    brier = lambda ps, ys: statistics.mean((p - y) ** 2 for p, y in zip(ps, ys))
    mp = [(r.get(a.baseline) if r.get(a.baseline) is not None else r["implied"]) for r in te]
    op = [sigmoid(sum(wi * xi for wi, xi in zip(w, r["x"]))) for r in te]
    ys = [r["y"] for r in te]
    print(f"weights {[round(x,3) for x in w]}")
    print(f"train {len(tr)}  test {len(te)}")
    print(f"market Brier {brier(mp, ys):.4f}   model Brier {brier(op, ys):.4f}")
    hit = lambda ps: sum(1 for p, y in zip(ps, ys) if (p > 0.5) == (y == 1)) / len(ys)
    print(f"market hit {hit(mp):.3f}   model hit {hit(op):.3f}")
    edge = [(p - m, r) for p, m, r in zip(op, mp, te)]
    edge.sort(key=lambda x: -x[0])
    print("top edges (model - market):")
    for d, r in edge[:5]:
        print(f"  {d:+.3f}  {r['event']} {r['market']} {r['side']} @{r['odds']}")


if __name__ == "__main__":
    main()
