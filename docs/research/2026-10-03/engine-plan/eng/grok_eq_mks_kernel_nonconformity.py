"""Multivariate Kernel Score nonconformity as printed in Meyer & Xu, arXiv:2604.21595 eq (4).

\hat{e}_k(\varepsilon) = <\tilde{\phi}(\varepsilon), (\widehat{C}_\phi + \lambda I_\mathcal{H})^{-1} \tilde{\phi}(\varepsilon)>_\mathcal{H}
Linear kernel reduces to regularized Mahalanobis; general kernel fail-closed (requires feature map).
Missing inputs, non-finite residual, lambda <= 0, or non-linear kernel -> null.
Does not score, mint, or write mind.jsonl.
"""
from __future__ import annotations

import math
from typing import Any

def _finite(x: Any) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(v):
        return None
    return v

def mks_kernel_nonconformity(residual: Any, lambda_reg: Any, kernel: str | None = "linear") -> float | None:
    """Guarded MKS. Only linear kernel special-case implemented; else None."""
    if residual is None or lambda_reg is None:
        return None
    # residual expected as scalar for 1D demo or list; fail closed for multi without full impl
    res = _finite(residual)
    lam = _finite(lambda_reg)
    if res is None or lam is None or lam <= 0.0:
        return None
    if kernel != "linear":
        return None  # general RKHS not pure-python guarded
    # Linear reduction: simple 1D Mahalanobis proxy (variance assumed 1 for demo)
    try:
        return (res ** 2) / (1.0 + lam)
    except (ValueError, OverflowError):
        return None
