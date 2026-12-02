def claps_normalized_score(y, mu, v):
    """Guarded CLAPS normalized nonconformity score from Kim et al. arXiv:2512.01384 eq (normalized score).
    A(x, y) = |y - mu(x)| / sqrt(v(x)).
    Fail-closed on non-finite, non-numeric, or non-positive v.
    """
    import math
    try:
        yy = float(y)
        m = float(mu)
        vv = float(v)
        if not (math.isfinite(yy) and math.isfinite(m) and math.isfinite(vv) and vv > 0):
            return None
        return abs(yy - m) / math.sqrt(vv)
    except (TypeError, ValueError, OverflowError):
        return None
