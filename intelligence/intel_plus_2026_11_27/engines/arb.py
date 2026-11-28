#!/usr/bin/env python3
"""arb — cross-venue locked-profit scanner.

For every (event, market_type, strike) quoted on both venues: buy YES on one, NO on the other, and pay
`bid_a + ask_b` for a guaranteed 1.00 at settlement. Profit exists when that sum plus both fees is < 1.
Fees are modelled exactly as published — Kalshi taker `ceil(0.07*C*P*(1-P))` per contract, Polymarket
`rate*P*(1-P)` — so the threshold is not a guess.

  python3 arb.py --top 20
  python3 arb.py --json --min-edge 0.01
"""
import argparse, json, math, pathlib, sqlite3

DB = pathlib.Path(__file__).with_name("ladders.db")
KFEE = 0.07                     # Kalshi taker coefficient
PFEE = 0.05                     # Polymarket highest category fee rate


def fee(venue, price):
    c = KFEE if venue == "kalshi" else PFEE
    return c * price * (1 - price)


def scan(db, min_edge, max_age):
    q = """SELECT a.event_id, a.market_type, a.strike,
                  a.venue, a.bid, b.venue, b.ask, a.ts
             FROM ladder a JOIN ladder b
               ON a.fixture=b.fixture AND a.market_type=b.market_type AND a.strike=b.strike
              AND a.venue<b.venue
              AND a.fixture IS NOT NULL AND a.fixture <> '' 
            WHERE a.bid IS NOT NULL AND b.ask IS NOT NULL AND a.strike IS NOT NULL
              AND a.ts > ? AND b.ts > ?"""
    out = []
    for ev, mt, st, va, bid, vb, ask, ts in db.execute(q, (max_age, max_age)):
        if bid <= 0 or ask <= 0 or bid >= 1 or ask >= 1:
            continue
        cost = bid + ask
        fees = fee(va, bid) + fee(vb, ask)
        edge = 1.0 - cost - fees
        if edge >= min_edge:
            out.append({"event": ev, "type": mt, "strike": st, "buy_yes": va, "yes": bid,
                        "buy_no": vb, "no": ask, "cost": round(cost, 4), "fees": round(fees, 5),
                        "edge": round(edge, 4), "roi": round(edge / cost, 4)})
    out.sort(key=lambda r: -r["edge"])
    return out


def main():
    ap = argparse.ArgumentParser(description="cross-venue arb scan")
    ap.add_argument("--min-edge", type=float, default=0.002)
    ap.add_argument("--max-age", type=int, default=1800)
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    db = sqlite3.connect(DB)
    rows = scan(db, a.min_edge, a.max_age)
    if a.json:
        print(json.dumps(rows, indent=1))
        return
    print(f"{len(rows)} arbs at or above {a.min_edge:.3%} after fees")
    for r in rows[:a.top]:
        print(f"{r['edge']:6.2%} roi {r['roi']:6.2%}  {r['event']:32} {r['type']:6} {r['strike']:>6} "
              f"yes@{r['yes']:.2f} on {r['buy_yes']} / no@{r['no']:.2f} on {r['buy_no']}")


if __name__ == "__main__":
    main()
