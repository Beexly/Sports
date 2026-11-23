import math

def lin_js_divergence(p, q):
    """Guarded implementation of Lin 1991 Jensen-Shannon divergence:
    JS(P, Q) = H((P+Q)/2) - (H(P) + H(Q))/2
    Fail-closed: returns None on invalid inputs (non-positive, non-normalized, etc.)."""
    if not (isinstance(p, (list, tuple)) and isinstance(q, (list, tuple)) and len(p) == len(q) > 0):
        return None
    try:
        p = [float(x) for x in p]
        q = [float(x) for x in q]
        if any(x < 0 for x in p + q) or abs(sum(p) - 1.0) > 1e-6 or abs(sum(q) - 1.0) > 1e-6:
            return None
        def entropy(dist):
            return -sum(x * math.log2(x) for x in dist if x > 0)
        m = [(a + b) / 2.0 for a, b in zip(p, q)]
        return entropy(m) - 0.5 * (entropy(p) + entropy(q))
    except (TypeError, ValueError, ZeroDivisionError):
        return None
