def score_driven_rating_update(r, K, score):
    """Guarded score-driven rating update from Holý & Černý arXiv:2604.09143 eq (6).
    r_{t+1}^{(i)} = r_t^{(i)} + K * nabla_i(r_t; y_t)
    Fail-closed: returns None on invalid input.
    """
    try:
        r = float(r)
        K = float(K)
        score = float(score)
        if not (K > 0):
            return None
        return r + K * score
    except (TypeError, ValueError):
        return None
