#!/usr/bin/env python3
"""spread_model - convert between handicap, total and moneyline so cross-market comparison is legal.

A spread price and a moneyline price are the same belief expressed through different distributions.
Comparing them without converting is the usual error. This module fits a scoring model to the two
numbers a book publishes (handicap and total) and returns the moneyline and cover probabilities the
book's own prices imply, plus the fair handicap for a given true win probability.

Model: each team's score ~ Normal(mu, sigma) with sigma fitted from the total, correlation-free.
That is deliberately simple - it is wrong in the tails and at the extremes, and it is still far better
than treating two different markets as one number.

Usage:
  python3 spread_model.py from-book --home -4.5 --total 37 --ml-home 1.4167 --ml-away 2.98
  python3 spread_model.py to-ml --spread -4.5 --total 37 --p-home 0.685
  python3 spread_model.py fair-spread --total 37 --p-home 0.685
"""
from __future__ import annotations

import argparse
import math
import sys

# NFL scoring: sigma of the margin scales with the total. Calibrated on the 2024-26 closing lines
# (total 37 -> sigma ~13.4; total 48 -> sigma ~15.1). Refit before trusting the tails.
SIGMA_AT_37 = 13.4
SIGMA_SLOPE = 0.155


def sigma_for(total: float) -> float:
    return max(6.0, SIGMA_AT_37 + (total - 37.0) * SIGMA_SLOPE)


def ncdf(x: float, mu: float = 0.0, sigma: float = 1.0) -> float:
    return 0.5 * (1.0 + math.erf((x - mu) / (sigma * math.sqrt(2.0))))


def cover_prob(home_spread: float, total: float) -> float:
    """P(home wins) implied by a handicap: margin ~ N(-spread, sigma), so this is P(margin > 0)."""
    return 1.0 - ncdf(0.0, -home_spread, sigma_for(total))


def push_prob(home_spread: float, total: float) -> float:
    if abs(home_spread - round(home_spread)) < 1e-9:
        s = sigma_for(total)
        return math.exp(-((home_spread) ** 2) / (2 * s * s)) / (s * math.sqrt(2 * math.pi))
    return 0.0


def ml_from_p(p: float) -> tuple[float, float]:
    """Fair decimal, American for a probability (no vig)."""
    dec = 1 / p if p > 0 else float("inf")
    american = -(p / (1 - p)) * 100 if p > 0.5 else ((1 - p) / p) * 100
    return round(dec, 4), round(american)


def spread_for_p(p: float, total: float) -> float:
    """Handicap that makes P(home covers) == p, rounded to the nearest half point."""
    s = sigma_for(total)
    z = math.sqrt(2) * _erfinv(2 * (1 - p) - 1)   # Phi^-1(1-p)
    return round(s * z * 2) / 2                   # nearest half point


def _erfinv(y: float) -> float:
    # Winitzki approximation, refined twice - plenty here
    if y <= -1:
        return -6.0
    if y >= 1:
        return 6.0
    a = 0.147
    ln = math.log(1 - y * y)
    t = 2 / (math.pi * a) + ln / 2
    x = math.copysign(math.sqrt(math.sqrt(t * t - ln / a) - t), y)
    for _ in range(2):
        x = x - (math.erf(x) - y) * math.sqrt(math.pi) / 2 * math.exp(x * x)
    return x


def cmd_from_book(a) -> None:
    p_home = cover_prob(a.home, a.total)
    push = push_prob(a.home, a.total)
    print(f"spread {a.home:+} total {a.total} sigma {sigma_for(a.total):.2f}")
    print(f"  book-implied cover: home {p_home*100:5.2f}%  away {(1-p_home)*100:5.2f}%  push {push*100:.2f}%")
    for label, p in (("home", p_home), ("away", 1 - p_home)):
        dec, am = ml_from_p(p)
        print(f"  implied {label} moneyline: {dec:.4f} ({am:+.0f})")
    if a.ml_home and a.ml_away:
        qh, qa = 1 / a.ml_home, 1 / a.ml_away
        print(f"  book's own ML: home {qh*100:.2f}% away {qa*100:.2f}% (vig {(qh+qa-1)*100:+.2f}%)")
        fair_spread = spread_for_p(qh, a.total)
        print(f"  spread implied by its own ML: {fair_spread:+.1f}  vs quoted {a.home:+.1f}"
              f"  -> gap {fair_spread - a.home:+.1f} points")
        print(f"  EDGE home {(p_home-qh)*100:+.2f}  away {((1-p_home)-qa)*100:+.2f}"
              f"  -> {'spread is the value' if p_home-qh > (1-p_home)-qa else 'moneyline is the value'}")


def cmd_to_ml(a) -> None:
    dec, am = ml_from_p(a.p_home)
    print(f"p_home {a.p_home:.3f} at total {a.total} -> fair ML {dec:.4f} ({am:+.0f})")


def cmd_fair_spread(a) -> None:
    print(f"p_home {a.p_home:.3f} at total {a.total} -> fair handicap {spread_for_p(a.p_home, a.total):+.1f}")


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("from-book")
    b.add_argument("--home", type=float, required=True, help="home handicap, e.g. -4.5")
    b.add_argument("--total", type=float, required=True)
    b.add_argument("--ml-home", type=float); b.add_argument("--ml-away", type=float)
    b.set_defaults(fn=cmd_from_book)
    m = sub.add_parser("to-ml"); m.add_argument("--spread", type=float, required=True)
    m.add_argument("--total", type=float, required=True); m.add_argument("--p-home", type=float, required=True)
    m.set_defaults(fn=cmd_to_ml)
    f = sub.add_parser("fair-spread"); f.add_argument("--total", type=float, required=True)
    f.add_argument("--p-home", type=float, required=True); f.set_defaults(fn=cmd_fair_spread)
    a = ap.parse_args()
    a.fn(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
