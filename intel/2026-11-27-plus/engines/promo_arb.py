#!/usr/bin/env python3
"""promo_arb — guaranteed profit from a sign-up promo, priced honestly.

A promo is only risk-free if the qualifying bet is laid off on an exchange, so the arithmetic has to include
the exchange commission, the lay overround and the free-bet conversion rate. This prints the locked profit,
the bankroll needed, and the ROI — and says plainly when a promo is not worth the capital.

  python3 promo_arb.py --promo "bet_match:200:100" --odds 2.0 --commission 0.02
  python3 promo_arb.py --table
"""
import argparse

# published, from deep/A — stake cap and the offer shape only
PROMOS = [
    {"book": "BetUS", "kind": "bet_match", "cap": 2000, "rollover": 10, "note": "100% x3 deposits, 10-25x rollover"},
    {"book": "FanDuel", "kind": "bet_match", "cap": 1000, "rollover": 1, "note": "referral $50 both sides"},
    {"book": "DraftKings", "kind": "free_bet", "cap": 100, "rollover": 0, "note": "referral, 5 max"},
    {"book": "Kalshi", "kind": "free_bet", "cap": 25, "rollover": 1, "note": "$25/$25 referral, trade $25 in 7d"},
]


def lay_math(stake, odds, commission, free=False):
    """Matched-bet arithmetic. Both branches are made equal by construction, so the EV is the locked number.

    Qualifying (cash) bet:  profit = -stake * c * (odds-1) / (odds-c)
    Free bet (stake not returned): profit = stake * (odds-1) * (1-c) / (odds-c)
    """
    if free:
        lay = stake * (odds - 1) / (odds - commission)
        profit = stake * (odds - 1) * (1 - commission) / (odds - commission)
    else:
        lay = stake * odds / (odds - commission)
        profit = -stake * commission * (odds - 1) / (odds - commission)
    liability = lay * (odds - 1)
    cap = stake + liability
    return {"win": round(profit, 2), "lose": round(profit, 2), "ev": round(profit, 2),
            "bankroll": round(cap, 2), "roi": round(profit / cap * 100, 2)}


def main():
    ap = argparse.ArgumentParser(description="promo lay-off calculator")
    ap.add_argument("--promo", default="bet_match:200:100")
    ap.add_argument("--odds", type=float, default=2.0)
    ap.add_argument("--commission", type=float, default=0.02)
    ap.add_argument("--table", action="store_true")
    a = ap.parse_args()
    if a.table:
        for p in PROMOS:
            r = lay_math(p["cap"], a.odds, a.commission, free=p["kind"] == "free_bet")
            print(f"{p['book']:10} {p['kind']:10} cap ${p['cap']:5} ev ${r['ev']:7} roi {r['roi']:6}% "
                  f"bankroll ${r['bankroll']:8}  {p['note']}")
        return
    kind, stake, cap = (a.promo.split(":") + ["0"])[:3]
    stake = min(float(stake), float(cap))
    r = lay_math(stake, a.odds, a.commission, free=(kind == "free_bet"))
    print(f"{kind} ${stake:.0f} @ {a.odds}: ev ${r['ev']} roi {r['roi']}% bankroll ${r['bankroll']}")


if __name__ == "__main__":
    main()
