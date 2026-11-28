#!/usr/bin/env python3
"""devig — build the honest baseline: two-way de-vigged probabilities from the capture.

A raw implied price contains the hold, so beating it is partly just removing vig. This computes the fair price from
both sides of the same market on the same event and writes it back as `fair`, so the model is scored against the
number the book actually believed rather than the number it charged.

  python3 devig.py --out train_devig.jsonl --data train.jsonl
"""
import argparse, json, statistics


def imp(a):
    return 100 / (a + 100) if a > 0 else -a / (-a + 100)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train.jsonl")
    ap.add_argument("--out", default="train_devig.jsonl")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.data)]
    # opposite side of the same (event, market, date)
    idx = {}
    for r in rows:
        if r.get("odds") is None:
            continue
        idx[(r["date"], r["event"], r["market"], r["side"])] = r["odds"]
    opp = {"home": "away", "away": "home", "over": "under", "under": "over"}
    kept = dropped = 0
    with open(a.out, "w") as f:
        for r in rows:
            o = idx.get((r["date"], r["event"], r["market"], opp.get(r["side"], "")))
            if r.get("odds") is None or o is None:
                dropped += 1
                continue
            p, q = imp(r["odds"]), imp(o)
            if p + q <= 0:
                dropped += 1
                continue
            fair = p / (p + q)
            r["fair"] = round(fair, 4)
            r["hold"] = round(p + q - 1, 4)
            if r.get("x"):
                r["x"][1] = fair                  # swap implied -> fair for any downstream scorer
            f.write(json.dumps(r) + "\n")
            kept += 1
    holds = [json.loads(l)["hold"] for l in open(a.out)] or [0]
    print(f"{kept} rows with a two-way fair price, {dropped} dropped (no opposite side)")
    print(f"median hold {statistics.median(holds)*100:.2f} %  p10 {sorted(holds)[len(holds)//10]*100:.2f} %")


if __name__ == "__main__":
    main()
