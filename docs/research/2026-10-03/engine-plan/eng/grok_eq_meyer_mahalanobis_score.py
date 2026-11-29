def meyer_mahalanobis_score(residual, mean, cov_reg_inv):
    """Guarded regularized Mahalanobis nonconformity score from arXiv:2604.21595.
    Printed: S(ε) = (ε - ε̄)^T (Σ̂ + λI)^{-1} (ε - ε̄)
    Fail-closed on non-finite, non-numeric, or shape mismatch.
    """
    import math
    try:
        if not isinstance(residual, (list, tuple)) or not isinstance(mean, (list, tuple)) or not isinstance(cov_reg_inv, (list, tuple)):
            return None
        n = len(residual)
        if n == 0 or len(mean) != n or len(cov_reg_inv) != n:
            return None
        for row in cov_reg_inv:
            if not isinstance(row, (list, tuple)) or len(row) != n:
                return None
        # delta = residual - mean
        delta = []
        for i in range(n):
            a = float(residual[i])
            b = float(mean[i])
            if not (math.isfinite(a) and math.isfinite(b)):
                return None
            delta.append(a - b)
        # cov_reg_inv @ delta
        quad = []
        for i in range(n):
            s = 0.0
            for j in range(n):
                c = float(cov_reg_inv[i][j])
                d = delta[j]
                if not (math.isfinite(c) and math.isfinite(d)):
                    return None
                s += c * d
            quad.append(s)
        # delta · quad
        score = 0.0
        for i in range(n):
            if not math.isfinite(quad[i]):
                return None
            score += delta[i] * quad[i]
        if not math.isfinite(score) or score < 0:
            return None
        return score
    except (TypeError, ValueError, OverflowError, IndexError):
        return None
