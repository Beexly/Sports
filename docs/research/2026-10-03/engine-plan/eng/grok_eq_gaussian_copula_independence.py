"""Gaussian copula CDF as printed in Watts arXiv:2611.10152 eq (2).

C_R(u1, ..., ud) = Phi_R( Phi^{-1}(u1), ..., Phi^{-1}(ud) )
For d=2 and rho=0 this reduces to the product of the uniforms.
Missing, non-finite, u not in (0,1), |rho| > 1 -> None.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations


def gaussian_copula_independence(u1: float | int | None, u2: float | int | None) -> float | None:
    """Fail-closed independence case of the printed Gaussian copula (rho=0)."""
    if u1 is None or u2 is None:
        return None
    try:
        uu1 = float(u1)
        uu2 = float(u2)
    except (TypeError, ValueError):
        return None
    if not (uu1 == uu1 and uu2 == uu2):
        return None
    if not (0.0 < uu1 < 1.0 and 0.0 < uu2 < 1.0):
        return None
    return uu1 * uu2
