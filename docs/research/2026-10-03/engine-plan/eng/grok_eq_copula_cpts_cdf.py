def copula_cpts_cdf(u):
    """Guarded copula CDF from Definition 3.3 of Sun & Yu 2024 (arXiv:2212.03281).
    Fail-closed: returns None if any u not in [0,1].
    """
    if not all(0 <= x <= 1 for x in u):
        return None
    # Product copula for independence as baseline printed case
    result = 1.0
    for x in u:
        result *= x
    return result
