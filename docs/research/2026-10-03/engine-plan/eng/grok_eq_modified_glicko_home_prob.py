"""Guarded home-win probability for modified Glicko (strength-dependent draws).

From Shelopugin and Sirotkin, arXiv:2611.15378, equation (7):
P(Y_ij=1) = exp( θ_i + (1/4) * x_ij * (α_0 + α_1 * (θ_i + θ_j)/2) ) / D_ij

D_ij is the sum of the three numerators from (7)-(9).
Fail-closed on non-finite, non-numeric inputs.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math


def modified_glicko_home_prob(theta_i, theta_j, x_ij, alpha0, alpha1, beta0, beta1):
    """Return P(home win) or None on failure."""
    try:
        ti = float(theta_i)
        tj = float(theta_j)
        x = float(x_ij)
        a0 = float(alpha0)
        a1 = float(alpha1)
        b0 = float(beta0)
        b1 = float(beta1)
        vals = (ti, tj, x, a0, a1, b0, b1)
        if not all(math.isfinite(v) for v in vals):
            return None
        avg = (ti + tj) / 2.0
        order = (1.0 / 4.0) * x * (a0 + a1 * avg)
        num_home = math.exp(ti + order)
        num_away = math.exp(tj - order)
        num_draw = math.exp(b0 + (1.0 + b1) * avg)
        d = num_home + num_away + num_draw
        if d == 0 or not math.isfinite(d) or d < 0:
            return None
        p = num_home / d
        if not math.isfinite(p) or p < 0 or p > 1:
            return None
        return p
    except (TypeError, ValueError, OverflowError):
        return None
