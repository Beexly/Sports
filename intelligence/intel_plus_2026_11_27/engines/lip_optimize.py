#!/usr/bin/env python3
"""lip_optimize — best quote for a Kalshi liquidity-incentive market.

LIP pays for *displayed depth*, not fills. Score per snapshot is
`DF^max(target_to_beat - price, 0) * size`, normalised across everyone quoting that side, sampled once a
second at a random instant, reward capped per day. So the optimisation is not "quote tightest" — it is
maximise score share per unit of adverse-selection risk.

  python3 lip_optimize.py --list                 # live schedules
  python3 lip_optimize.py --ticker KXNBA-...     # optimal quote on one market
  python3 lip_optimize.py --ticker ... --json

Model: competitors are the levels already in the book. Our share = score_us / (score_us + score_book).
EV per window = share * reward - size * p_adverse * distance. p_adverse is the probability the price is
stale on the wrong side (default 0.06/level, overridable), distance = |quote - mid| in cents.
"""
import argparse, json, math, sys, urllib.request

API = "https://api.elections.kalshi.com/trade-api/v2"


def get(path, timeout=20):
    req = urllib.request.Request(API + path, headers={"accept": "application/json", "user-agent": "lip/1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def schedules(limit=50):
    d = get(f"/incentive_schedules?status=active&limit={limit}")
    return [s for s in d.get("schedules", []) if s.get("incentive_type") == "liquidity"]


def book(ticker):
    d = get(f"/markets/{ticker}/orderbook")
    b = d.get("orderbook_fp") or d.get("orderbook") or {}
    ys = b.get("yes_dollars") or b.get("yes") or []
    ns = b.get("no_dollars") or b.get("no") or []
    bid = float(ys[-1][0]) if ys else None
    ask = 1 - float(ns[-1][0]) if ns else None
    return bid, ask, [(float(p), float(s)) for p, s in ys], [(float(p), float(s)) for p, s in ns]


def score(df, target, price, size):
    return (df ** max(target - price, 0.0)) * size


def resolve(ticker):
    """Accept a market ticker or an event ticker; return a market with a real book."""
    bid, ask, ys, ns = book(ticker)
    if bid is not None or ask is not None:
        return ticker
    for q in (f"event_ticker={ticker}", f"series_ticker={ticker}"):
        try:
            d = get(f"/markets?{q}&limit=100&status=open")
        except Exception:
            continue
        mk = sorted(d.get("markets", []), key=lambda m: float(m.get("volume_fp") or 0), reverse=True)
        if mk:
            return mk[0]["ticker"]
    return ticker


def optimise(ticker, sched, p_adverse=0.06, sizes=None, step=0.01):
    ticker = resolve(ticker)
    bid, ask, ys, ns = book(ticker)
    if bid is None and ask is None:
        return {"ticker": ticker, "error": "empty book"}
    mid = ((bid or ask) + (ask or bid)) / 2
    target = float(sched.get("target_size_fp") or 100)
    df = float(sched.get("discount_factor_bps") or 5000) / 10000.0
    reward = float(sched.get("reward") or 0) / 1e6
    sizes = sizes or [max(1, target * k) for k in (1, 3, 10, 30)]
    best = None
    for side, levels, ref in (("yes", ys, bid), ("no", ns, 1 - (ask or 0.99))):
        if ref is None:
            continue
        for size in sizes:
            for i in range(0, int(round(0.10 / step)) + 1):
                price = round(ref + i * step, 2)          # quoting *behind* the touch costs nothing in score
                if price <= 0 or price >= 1:
                    continue
                ours = score(df, target, price, size)
                theirs = sum(score(df, target, p, s) for p, s in levels) or 1e-9
                share = ours / (ours + theirs)
                dist = abs(price - mid)
                ev = share * reward - size * p_adverse * dist
                ev_per_risk = ev / (size * max(dist, 0.005))
                cand = {"side": side, "price": price, "size": size, "share": round(share, 6),
                        "ev_window": round(ev, 4), "ev_per_risk": round(ev_per_risk, 4)}
                if best is None or cand["ev_per_risk"] > best["ev_per_risk"]:
                    best = cand
    return {"ticker": ticker, "mid": round(mid, 3), "reward_usd": reward, "df": df, "target": target,
            "days": sched.get("window_days"), "optimal": best}


def main():
    ap = argparse.ArgumentParser(description="optimal LIP quote")
    ap.add_argument("--ticker")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--p-adverse", type=float, default=0.06)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.list or not a.ticker:
        for s in schedules(a.limit):
            print(f"{(s.get('event_ticker') or s.get('series_ticker')):34} reward ${float(s.get('reward') or 0)/1e6:8.2f} "
                  f"df {float(s.get('discount_factor_bps',0))/10000:.2f} target {s.get('target_size_fp')} "
                  f"{s.get('window_days')}d {s.get('ends','')[:10]}")
        if not a.ticker:
            return
    sched = next((s for s in schedules(200) if s.get("event_ticker") == a.ticker
                  or s.get("series_ticker") == a.ticker.split("-")[0]), None)
    if not sched:
        print("no active liquidity schedule for", a.ticker, file=sys.stderr)
        sys.exit(2)
    r = optimise(a.ticker, sched, a.p_adverse)
    print(json.dumps(r, indent=1) if a.json else
          f"{r['ticker']} mid {r['mid']} reward ${r['reward_usd']}\n"
          f"best: {r['optimal']['side']} {r['optimal']['price']} x{r['optimal']['size']} "
          f"share {r['optimal']['share']:.2%} ev/window ${r['optimal']['ev_window']}")


if __name__ == "__main__":
    main()
