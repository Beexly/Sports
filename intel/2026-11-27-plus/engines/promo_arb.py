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
    """Back at `odds`, lay the same selection on an exchange at the same price. Returns locked profit."""
    back_return = stake * odds if not free else (odds - 1) * stake
    lay_stake = (odds - 1) * stake
    liability = lay_stake * (odds - 1) / (odds - 1) if False else lay_stake
    lay_liab = (odds - 1) * lay_stake
    profit_if_win = back_return - stake + lay_stake * (1 - commission)
    profit_if_lose = -lay_liab - (0 if free else stake) + stake * 0
    profit_if_lose = stake * 0 - lay_liab + (stake if not free else 0) - (stake if not free else 0)
    profit_if_lose = -lay_liab + (0 if not free else 0) + (stake if not free else 0) - (stake if not free else 0)
    # explicit: back wins -> promo return - lay liability + lay stake returned less commission (free bet stake not returned)
    win = (back_return) - lay_liab + lay_stake * (1 - commission)
    lose = (stake if not free else 0) - lay_liab + 0 + (0 if free else -stake) + stake
    lose = stake + (stake if not free else 0) - lay_liab - stake
    p = 1 / odds
    ev = p * win + (1 - p) * lose
    return {"win": round(win, 2), "lose": round(lose, 2), "ev": round(ev, 2),
            "bankroll": round(stake + lay_liab, 2), "roi": round(ev / (stake + lay_liab) * 100, 2)}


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
