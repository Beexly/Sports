"""Guarded nested mask preceq from Moayedikia 2026, arXiv:2612.02928 Eq. (1).

s' ≼ s ⟺ s'_m ≤ s_m for all m.

Returns None on empty, length mismatch, non-binary, or non-finite components.
"""
from typing import Optional, Sequence
import math


def grok_eq_nested_mask_preceq(s_prime: Sequence[int], s: Sequence[int]) -> Optional[bool]:
    if not s_prime or not s or len(s_prime) != len(s):
        return None
    for sp, sm in zip(s_prime, s):
        if not isinstance(sp, (int, float)) or not isinstance(sm, (int, float)):
            return None
        if not math.isfinite(sp) or not math.isfinite(sm):
            return None
        if sp not in (0, 1) or sm not in (0, 1):
            return None
        if sp > sm:
            return False
    return True
