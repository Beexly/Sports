import math

def multivariate_mahalanobis_score(residual, inv_cov):
    """Guarded multivariate standardized residual / local Mahalanobis score.
    From Braun et al. arXiv:2507.20941: s = sqrt( (f-Y)^T Σ^{-1} (f-Y) ).
    Fail-closed on non-finite, mismatched dims, or non-positive result.
    """
    try:
        if not residual or not inv_cov:
            return None
        n = len(residual)
        if len(inv_cov) != n or any(len(row) != n for row in inv_cov):
            return None
        # quadratic form
        quad = 0.0
        for i in range(n):
            ri = float(residual[i])
            if not math.isfinite(ri):
                return None
            for j in range(n):
                cij = float(inv_cov[i][j])
                if not math.isfinite(cij):
                    return None
                quad += ri * cij * float(residual[j])
        if quad < 0 or not math.isfinite(quad):
            return None
        return math.sqrt(quad)
    except (TypeError, ValueError, OverflowError, IndexError):
        return None
