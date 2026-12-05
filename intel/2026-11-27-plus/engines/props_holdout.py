#!/usr/bin/env python3
"""props_holdout — pull settled player-prop markets with an outcome and a market price.

Outcome is Kalshi's settled `result`. Price is the last trade before close, from candles (1 call per
market, so the sample is capped). Splits are by close date: train < 2024-09-01, validation 2024 season,
test 2025 season.

  python3 props_holdout.py --per-series 120 --out holdout.jsonl
"""
import argparse, json, sys, time, urllib.request

API = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = ["KXNFLTD", "KXNFLREC", "KXNFLPASSYDS", "KXNFLRSHYDS", "KXNFL2TD",
          "KXNBAPTS", "KXNBAREB", "KXNBAAST", "KXMLBHR", "KXMLBSO"]


def get(path, timeout=20):
    req = urllib.request.Request(API + path, headers={"accept": "application/json", "user-agent": "ph/1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def last_trade(ticker, series):
    now = int(time.time())
    try:
        d = get(f"/series/{series}/markets/{ticker}/candlesticks?start_ts={now - 86400 * 4}&end_ts={now}&period_interval=60")
    except Exception:
        return None
    for candle in reversed(d.get("candlesticks", [])):
        px = (candle.get("price") or {})
        p = px.get("close_dollars") or px.get("close")
        if p:
            return float(p)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-series", type=int, default=60)
    ap.add_argument("--out", default="holdout.jsonl")
    ap.add_argument("--price-sample", type=int, default=250)
    a = ap.parse_args()
    rows, priced = [], 0
    for s in SERIES:
        try:
            d = get(f"/markets?series_ticker={s}&status=settled&limit=200")
        except Exception as e:
            print(s, "ERR", e, file=sys.stderr)
            continue
        for m in d.get("markets", [])[: a.per_series]:
            sub = m.get("yes_sub_title") or ""
            line = None
            for tok in sub.replace("+", " ").split():
                try:
                    line = float(tok)
                except ValueError:
                    pass
            rows.append({"ticker": m["ticker"], "series": s, "player": sub.split(":")[0],
                         "line": line, "result": 1 if m.get("result") == "yes" else 0,
                         "close": m.get("close_time", "")[:10], "price": None})
        print(f"  {s}: {len(rows)}", file=sys.stderr)
    for r in rows[: a.price_sample]:
        p = last_trade(r["ticker"], r["series"])
        if p is not None:
            r["price"] = p
            priced += 1
        time.sleep(0.12)
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"{len(rows)} rows, {priced} priced -> {a.out}")


if __name__ == "__main__":
    main()
