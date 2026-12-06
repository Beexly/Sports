"""Score-driven rating update from Holý & Černý (arXiv:2604.09143).

Implements the general score-driven rating system (eq. 6-7) specialized to
the binary win/loss case with logistic link, which recovers the classical
Elo update (eq. 2/5).

Guarded: rejects invalid inputs and returns None (fail-closed).
"""
from typing import Optional, Tuple


def score_driven_elo_update(
    r_a: float,
    r_b: float,
    y_a: float,
    K: float = 16.0,
) -> Optional[Tuple[float, float]]:
    """Update ratings for players A and B using the score (gradient of log-likelihood).

    For binary outcome y_a in {0, 1} with logistic probability
    p = 1 / (1 + 10**(-(r_a - r_b)/400)),
    the score for A is (y_a - p) * ln(10)/400, and for B is -score_A.
    The rating update is r_new = r + K * score (eq. 6).

    Fail-closed: returns None if any argument is invalid.
    """
    # Guard: finite floats, binary outcome, positive K
    if not all(isinstance(x, (int, float)) and x == x and abs(x) != float("inf")
               for x in (r_a, r_b, y_a, K)):
        return None
    if y_a not in (0.0, 1.0):
        return None
    if K <= 0:
        return None

    # Expected score under logistic (eq. 4)
    diff = r_a - r_b
    p_a = 1.0 / (1.0 + 10.0 ** (-diff / 400.0))

    # Score = partial ln f / partial r  (eq. 7)
    # ln f = y ln p + (1-y) ln(1-p)
    # d(ln f)/d r_a = (y - p) * (ln(10)/400)
    import math
    scale = math.log(10.0) / 400.0
    score_a = (y_a - p_a) * scale
    score_b = -score_a

    # Update (eq. 6)
    r_a_new = r_a + K * score_a
    r_b_new = r_b + K * score_b

    return (r_a_new, r_b_new)
