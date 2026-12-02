"""Score-driven Elo rating update as printed in Holý & Černý arXiv:2604.09143 eq (2).

r_new = r_old + K * (y - 1/(1+10**(-(rA-rB)/400)))
Missing inputs, non-finite, K not positive finite, y not 0/1, ratings non-finite -> None.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations


def score_driven_elo_update(
    r_old: float | int | None,
    y: float | int | None,
    r_opp: float | int | None,
    k: float | int | None = 16.0,
) -> float | None:
    if r_old is None or y is None or r_opp is None or k is None:
        return None
    try:
        ro = float(r_old)
        yy = float(y)
        ropp = float(r_opp)
        kk = float(k)
    except (TypeError, ValueError):
        return None
    if not (ro == ro and yy == yy and ropp == ropp and kk == kk):
        return None
    if kk <= 0.0:
        return None
    if yy not in (0.0, 1.0):
        return None
    expected = 1.0 / (1.0 + 10.0 ** (-(ro - ropp) / 400.0))
    if not (expected == expected):
        return None
    return ro + kk * (yy - expected)
