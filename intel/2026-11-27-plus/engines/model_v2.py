#!/usr/bin/env python3
"""model_v2 — richer features, same discipline: date split, per sport, scored against the de-vigged fair.

v1 used four features (intercept, fair, money gap, book count). This adds what the capture actually contains and v1
ignored: the line's magnitude (a -9.5 spread and a -1.5 spread are different bets), the absolute money and ticket
shares rather than only their difference, and market dummies. It is per-sport because the blend hid structure.

  python3 model_v2.py --data train_devig.jsonl --holdout-after 20261101
"""
import argparse, statistics, sys

import model_baseline as M

MIN_ROWS = 150
MARKETS = ("moneyline", "spread", "total")


def feats(r):
    money = (r.get("money_pct") or 50) / 100
    tick = (r.get("ticket_pct") or 50) / 100
    return [
        1.0,
        r["fair"],
        money - tick,
        min(12, r.get("books") or 0) / 12,
        min(30, abs(r.get("line") or 0)) / 30,      # line magnitude, so a big spread is not a small one
        money,
        tick,
        1.0 if r["market"] == "spread" else 0.0,
        1.0 if r["market"] == "total" else 0.0,
        (money - tick) * (1.0 if r["market"] == "moneyline" else 0.0),
    ]


def prep(rows):
    out = []
    for r in rows:
        if r.get("fair") is None or r.get("odds") is None:
            continue
        out.append({"x": feats(r), "y": r["y"], "r": r})
    return out


def fit(rows, iters=2500, lr=0.3):
    w = [0.0] * len(rows[0]["x"])
    for _ in range(iters):
        g = [0.0] * len(w)
        for r in rows:
            p = M.sigmoid(sum(a * b for a, b in zip(w, r["x"])))
            e = p - r["y"]
            for i in range(len(w)):
                g[i] += e * r["x"][i]
        for i in range(len(w)):
            w[i] -= lr * g[i] / max(1, len(rows))
    return w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train_devig.jsonl")
    ap.add_argument("--holdout-after", default="20261101")
    a = ap.parse_args()
    raw = [r for r in M.load(a.data) if r.get("odds")]
    train = prep([r for r in raw if r["date"] <= a.holdout_after])
    test = prep([r for r in raw if r["date"] > a.holdout_after])
    if len(train) < MIN_ROWS or not test:
        sys.exit("not enough rows")

    print(f"train {len(train)} test {len(test)}")
    for sport in sorted({r["r"]["sport"] for r in test}):
        tr = [r for r in train if r["r"]["sport"] == sport]
        te = [r for r in test if r["r"]["sport"] == sport]
        if len(tr) < MIN_ROWS or len(te) < 40:
            print(f"{sport:8} skipped ({len(tr)}/{len(te)})")
            continue
        w = fit(tr)
        probs = [M.sigmoid(sum(a * b for a, b in zip(w, r["x"]))) for r in te]
        brier = statistics.mean((p - r["y"]) ** 2 for p, r in zip(probs, te))
        market = statistics.mean((r["r"]["fair"] - r["y"]) ** 2 for r in te)
        hit = sum(1 for p, r in zip(probs, te) if (p > 0.5) == (r["y"] == 1)) / len(te)
        verdict = "beats v1 candidate" if brier < market else "loses to market"
        print(f"{sport:8} n={len(te):5} brier {brier:.4f} market {market:.4f} hit {hit:.3f} -> {verdict}")
        print(f"         weights {[round(x, 2) for x in w]}")


if __name__ == "__main__":
    main()
