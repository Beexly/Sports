def quantilegs_rgb_mae(y, yhat):
    """Guarded RGB-MAE from QuantileGS arXiv:2611.21253 eq (6).
    e_i = ||yhat_i - y_i||_1 / 3  for RGB vectors in [0,1]^3.
    Fail-closed on non-finite, non-numeric, or wrong length.
    """
    import math
    try:
        if not (isinstance(y, (list, tuple)) and isinstance(yhat, (list, tuple))):
            return None
        if len(y) != 3 or len(yhat) != 3:
            return None
        s = 0.0
        for a, b in zip(y, yhat):
            aa = float(a)
            bb = float(b)
            if not (math.isfinite(aa) and math.isfinite(bb)):
                return None
            s += abs(bb - aa)
        return s / 3.0
    except (TypeError, ValueError, OverflowError):
        return None
