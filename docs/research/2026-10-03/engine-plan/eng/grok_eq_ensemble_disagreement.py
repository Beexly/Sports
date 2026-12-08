"""Ensemble disagreement from Jarboui & Picone arXiv:2612.06068v1 printed equation (22).

u(x) = H(p_bar(x)) - (1/T) sum_{t=1}^T H(p_t(x))

where p_bar is the average of the T probability vectors, H is Shannon entropy (0 log 0 = 0).

Returns the disagreement or None fail-closed on empty/invalid inputs, non-probability vectors, or non-finite results.
Does not score picks or write mind. Lin 1991 held.
"""
from __future__ import annotations

import math
from typing import Optional, Sequence


def _shannon_entropy(probs: Sequence[float]) -> Optional[float]:
    """Shannon entropy H(p) = -sum p_j log p_j, or None if invalid."""
    if not probs:
        return None
    try:
        p = [float(v) for v in probs]
        if any(not math.isfinite(v) or v < 0.0 for v in p):
            return None
        s = sum(p)
        if not (0.99 <= s <= 1.01):
            return None
        h = 0.0
        for v in p:
            if v > 0.0:
                h -= v * math.log(v)
        return float(h) if math.isfinite(h) else None
    except (TypeError, ValueError, OverflowError):
        return None


def ensemble_disagreement(
    prob_vectors: Optional[Sequence[Sequence[float]]],
) -> Optional[float]:
    """Return ensemble disagreement u = H(mean p) - mean H(p_t), or None fail-closed.

    prob_vectors: list of T probability vectors, each a distribution over classes.
    """
    if prob_vectors is None or not prob_vectors:
        return None
    try:
        vectors = [list(pv) for pv in prob_vectors]
        if any(not v for v in vectors):
            return None
        # all same length
        lengths = {len(v) for v in vectors}
        if len(lengths) != 1:
            return None
        entropies = []
        for v in vectors:
            h = _shannon_entropy(v)
            if h is None:
                return None
            entropies.append(h)
        # mean vector
        k = lengths.pop()
        mean_p = [sum(v[i] for v in vectors) / len(vectors) for i in range(k)]
        h_mean = _shannon_entropy(mean_p)
        if h_mean is None:
            return None
        mean_h = sum(entropies) / len(entropies)
        u = h_mean - mean_h
        if not math.isfinite(u) or u < -1e-8:  # mutual info >=0
            return None
        return float(max(u, 0.0))
    except (TypeError, ValueError, OverflowError, ZeroDivisionError):
        return None
