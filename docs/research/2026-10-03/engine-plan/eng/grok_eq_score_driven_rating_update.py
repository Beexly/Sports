def score_driven_rating_update(rating: float, score: float, k_factor: float = 16.0) -> float:
    """Guarded score-driven rating update. Fail-closed on invalid inputs.
    Printed from arXiv:2604.09143v1 eq (6): r_{t+1}^{(i)} = r_t^{(i)} + K * nabla_i(r_t; y_t)
    """
    if not isinstance(rating, (int, float)) or not isinstance(score, (int, float)) or not isinstance(k_factor, (int, float)):
        raise TypeError("inputs must be numeric")
    if k_factor <= 0:
        raise ValueError("K-factor must be positive")
    if rating < 0:
        raise ValueError("rating must be non-negative")
    return rating + k_factor * score
