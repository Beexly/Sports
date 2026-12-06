def split_conformal_coverage(y_true, in_interval):
    """Guarded empirical coverage check for split conformal: P(Y in C(X)) >= 1-alpha.
    From Mandiwana et al. arXiv:2612.04611 (page open).
    Returns fraction covered if finite numeric, else None (fail-closed).
    """
    import math
    try:
        if not isinstance(y_true, (list, tuple)) or not isinstance(in_interval, (list, tuple)):
            return None
        if len(y_true) != len(in_interval) or len(y_true) == 0:
            return None
        covered = 0
        for yt, ii in zip(y_true, in_interval):
            if not (isinstance(yt, (int, float)) and isinstance(ii, bool)):
                return None
            if not math.isfinite(float(yt)):
                return None
            if ii:
                covered += 1
        return covered / len(y_true)
    except (TypeError, ValueError, OverflowError):
        return None
