#!/usr/bin/env python3
"""props_model_v2 — base-rate prop model, fitted and scored against the market on a date split.

The v1 model hand-set sd_ratio and an 8-yard floor, and never saw a holdout. This one is fitted on a train
split and scored on validation and test splits against the market's own price, with Brier, log-loss and ECE.
It will lose to the market in most buckets — that is the honest starting point a real model has to beat.

  python3 props_model_v2.py fit --data holdout.jsonl
  python3 props_model_v2.py score --data holdout.jsonl --split test
"""
import argparse, json, math, pathlib, statistics, sys, zlib

PARAMS = pathlib.Path(__file__).with_name("props_params.json")
TRAIN_END = "2024-09-01"
VAL_END = "2025-08-01"


def load(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def split_of(close, ticker=""):
    """Date split when the corpus spans seasons, hash split when it does not (one week of captures)."""
    if close < TRAIN_END:
        return "train"
    if close < VAL_END:
        return "val"
    h = zlib.crc32(ticker.encode()) % 100
    return "train" if h < 60 else "val" if h < 80 else "test"


def bucket(r):
    return f"{r['series']}:{r['line']}"


def fit(rows):
    """Beta-smoothed base rate per (series, line); alpha=8 pseudo-counts at the series base rate."""
    fam = {}
    for r in rows:
        fam.setdefault(r["series"], []).append(r["result"])
    base = {k: (sum(v) + 1) / (len(v) + 2) for k, v in fam.items()}
    cnt = {}
    for r in rows:
        b = bucket(r)
        c = cnt.setdefault(b, [0, 0])
        c[0] += r["result"]
        c[1] += 1
    params = {}
    for b, (hits, n) in cnt.items():
        series = b.split(":")[0]
        prior = base.get(series, 0.2)
        params[b] = (hits + 8 * prior) / (n + 8)
    return {"params": params, "base": base, "n_train": len(rows)}


def predict(params, r):
    """Accepts either the fitted {"params","base"} object or a bare bucket map."""
    table = params.get("params", params)
    base = params.get("base", {})
    b = bucket(r)
    if b in table:
        return table[b]
    return base.get(r["series"], 0.2)


def score(rows, params):
    n = len(rows)
    if not n:
        return {"n": 0}
    br = sum((predict(params, r) - r["result"]) ** 2 for r in rows) / n
    ll = -sum(r["result"] * math.log(max(1e-6, predict(params, r))) +
              (1 - r["result"]) * math.log(max(1e-6, 1 - predict(params, r))) for r in rows) / n
    mbr = sum((r["price"] - r["result"]) ** 2 for r in rows if r["price"] is not None) / max(1, sum(1 for r in rows if r["price"] is not None))
    mll = -sum(r["result"] * math.log(max(1e-6, r["price"])) + (1 - r["result"]) * math.log(max(1e-6, 1 - r["price"]))
               for r in rows if r["price"] is not None) / max(1, sum(1 for r in rows if r["price"] is not None))
    bins = [[] for _ in range(10)]
    for r in rows:
        bins[min(9, int(predict(params, r) * 10))].append(r)
    ece = sum(abs(sum(x["result"] for x in b) / len(b) - sum(predict(params, x) for x in b) / len(b)) * len(b)
              for b in bins if b) / n
    return {"n": n, "brier": round(br, 4), "logloss": round(ll, 4), "market_brier": round(mbr, 4),
            "market_logloss": round(mll, 4), "ece": round(ece, 4),
            "beats_market": br < mbr}


def main():
    ap = argparse.ArgumentParser(description="prop base-rate model with holdout")
    ap.add_argument("cmd", choices=["fit", "score", "calibration"])
    ap.add_argument("--data", default="holdout.jsonl")
    ap.add_argument("--split", default="test", choices=["train", "val", "test"])
    ap.add_argument("--contested", action="store_true", help="only legs priced 0.15-0.85")
    a = ap.parse_args()
    rows = [r for r in load(a.data) if r.get("line") is not None]
    if a.cmd == "fit":
        p = fit([r for r in rows if split_of(r["close"], r["ticker"]) == "train"])
        PARAMS.write_text(json.dumps(p))
        print(f"fitted {len(p['params'])} buckets on {p['n_train']} rows -> {PARAMS}")
        return
    params = json.loads(PARAMS.read_text())["params"] | json.loads(PARAMS.read_text())["base"] | {}
    p = json.loads(PARAMS.read_text())
    params = {"params": p["params"], "base": p["base"]}
    sel = [r for r in rows if split_of(r["close"], r["ticker"]) == a.split]
    if a.contested:
        rows = [r for r in rows if r["price"] is not None and 0.15 < r["price"] < 0.85]
        sel = [r for r in sel if r["price"] is not None and 0.15 < r["price"] < 0.85]
    if a.cmd == "score":
        for sp in ("val", "test"):
            print(sp, score([r for r in rows if split_of(r["close"], r["ticker"]) == sp], params))
        return
    for lo in range(0, 10):
        b = [r for r in sel if min(9, int(predict(params, r) * 10)) == lo]
        if b:
            print(f"{lo/10:.1f}-{(lo+1)/10:.1f}: n={len(b):4} pred={sum(predict(params,x) for x in b)/len(b):.3f} actual={sum(x['result'] for x in b)/len(b):.3f}")


if __name__ == "__main__":
    main()
