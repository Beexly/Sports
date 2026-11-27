#!/usr/bin/env python3
"""poly_rebate_optimize — where to quote for Polymarket's maker rebate.

Polymarket's ladder pays a rebate that scales with 30-day weighted volume (3–15 %), plus a taker tier
(10–60 %). Rebate is a fraction of the fee the *taker* pays, so the maker's reward is a function of how
far inside the spread the quote sits, how much size is on it, and `rebateRate`.

  python3 poly_rebate_optimize.py --token <clobTokenId> --wv 250000
  python3 poly_rebate_optimize.py --top 10

Output: rebate tier, optimal offset from mid, expected rebate per 1,000 shares, and the spread capture it
gives up. A quote deeper than `rewardsMaxSpread` earns nothing, so the optimum is bounded by that.
"""
import argparse, json, urllib.request

CLOB = "https://clob.polymarket.com"
GAMMA = "https://gamma-api.polymarket.com"
TIERS = [(0, 0.03), (50_000, 0.04), (100_000, 0.06), (250_000, 0.09), (500_000, 0.12), (1_000_000, 0.15)]


def tier(wv):
    r = 0.0
    for v, rate in TIERS:
        if wv >= v:
            r = rate
    return r


def book(token):
    req = urllib.request.Request(f"{CLOB}/book?token_id={token}",
        headers={"accept": "application/json", "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0 Safari/537.36"})
    with urllib.request.urlopen(req, timeout=20) as x:
        d = json.load(x)
    bids = sorted((float(b["price"]) for b in d.get("bids") or []), reverse=True)
    asks = sorted(float(a["price"]) for a in d.get("asks") or [])
    return (bids[0] if bids else None), (asks[0] if asks else None)


def optimise(token, wv, fee_rate=0.05, shares=1000, max_spread=0.015, step=0.001):
    bid, ask = book(token)
    if bid is None or ask is None:
        return {"token": token, "error": "one-sided book"}
    mid = (bid + ask) / 2
    rate = tier(wv)
    best = None
    for side, touch in (("bid", bid), ("ask", ask)):
        for i in range(0, int(max_spread / step) + 1):
            px = round(mid - i * step if side == "bid" else mid + i * step, 4)
            if px <= 0.01 or px >= 0.99:
                continue
            offset = abs(px - mid)
            if offset > max_spread:
                continue
            fee = shares * fee_rate * px * (1 - px)          # taker fee the rebate is a fraction of
            rebate = fee * rate * 0.25                        # rebateRate 0.25 per market
            capture = offset * shares                         # cents given up
            net = rebate - capture
            cand = {"side": side, "price": px, "offset": round(offset, 4), "rebate": round(rebate, 4),
                    "capture_cost": round(capture, 4), "net": round(net, 4)}
            if best is None or cand["net"] > best["net"]:
                best = cand
    return {"token": token, "bid": bid, "ask": ask, "spread": round(ask - bid, 4), "tier": rate,
            "optimal": best, "verdict": "quote" if best and best["net"] > 0 else "skip — rebate < capture"}


def top(n=10):
    req = urllib.request.Request(f"{GAMMA}/markets?closed=false&limit=200&order=volume24hr&ascending=false",
                                 headers={"accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as x:
        mk = json.load(x)
    for m in mk[:n]:
        toks = json.loads(m.get("clobTokenIds") or "[]")
        if not toks:
            continue
        yield toks[0], m.get("question", "")[:50]


def main():
    ap = argparse.ArgumentParser(description="optimal Polymarket maker quote")
    ap.add_argument("--token")
    ap.add_argument("--wv", type=float, default=0.0, help="30-day weighted volume in USD")
    ap.add_argument("--shares", type=int, default=1000)
    ap.add_argument("--top", type=int, default=0)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    targets = [(a.token, "")] if a.token else list(top(a.top or 10))
    for tok, label in targets:
        try:
            r = optimise(tok, a.wv, shares=a.shares)
        except Exception as e:
            print(tok, "ERR", e)
            continue
        if a.json:
            print(json.dumps(r))
        elif "optimal" in r:
            o = r["optimal"]
            print(f"{tok[:20]} spread {r['spread']} tier {r['tier']:.0%} -> {o['side']} {o['price']} "
                  f"net {o['net']:.3f} ({r['verdict']})")
        else:
            print(tok[:20], r.get("error"))


if __name__ == "__main__":
    main()
