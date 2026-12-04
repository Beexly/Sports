"""Clean-room conditional and empirical prop quantile estimator (Phase P1).

Produces calibrated tail, interquartile, median, and ceiling estimates with
optional 2D D-vine copula conditioning via ``pyvinecopulib`` and an exact,
dependency-free empirical linear interpolation fallback.
"""

from __future__ import annotations

import importlib
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

ConfidenceBand = Literal["TIGHT", "MODERATE", "WIDE"]
QuantileMethod = Literal["vine_copula_conditional", "empirical_linear"]

_QUANTILE_LEVELS: tuple[float, ...] = (0.10, 0.40, 0.50, 0.60, 0.90)
_PROB_EPS = 1e-6


@dataclass(frozen=True)
class PropQuantileResult:
    """Calibrated prop distribution summary across tail, core, and ceiling quantiles."""

    floor_q10: float
    q40: float
    median_q50: float
    q60: float
    ceiling_q90: float
    core_spread: float
    confidence_band: ConfidenceBand
    method: QuantileMethod


def _validate_finite_sequence(values: Sequence[float], name: str) -> list[float]:
    if isinstance(values, (str, bytes)) or len(values) == 0:
        raise ValueError(f"{name} must be a non-empty numeric sequence")
    cleaned: list[float] = []
    for idx, raw in enumerate(values):
        if isinstance(raw, bool):
            raise ValueError(f"{name}[{idx}] must be numeric, not bool")
        val = float(raw)
        if not math.isfinite(val):
            raise ValueError(f"{name}[{idx}] must be finite (got {raw!r})")
        cleaned.append(val)
    return cleaned


def _empirical_linear_quantile(sorted_vals: Sequence[float], prob: float) -> float:
    """Compute Type-7 linear interpolated empirical quantile on pre-sorted values."""
    n = len(sorted_vals)
    if n == 1:
        return sorted_vals[0]
    p = max(0.0, min(1.0, prob))
    pos = p * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def _weibull_ranks(values: Sequence[float]) -> list[float]:
    """Map values to average-tie Weibull pseudo-observations in (0, 1)."""
    n = len(values)
    indexed = sorted(enumerate(values), key=lambda item: item[1])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i + 1
        while j < n and indexed[j][1] == indexed[i][1]:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        u_val = max(_PROB_EPS, min(1.0 - _PROB_EPS, avg_rank / float(n + 1)))
        for k in range(i, j):
            ranks[indexed[k][0]] = u_val
        i = j
    return ranks


def _interpolate_monotone(xs: Sequence[float], ys: Sequence[float], x_val: float) -> float:
    """Linearly interpolate a piecewise monotone curve with flat endpoint clamping."""
    if x_val <= xs[0]:
        return ys[0]
    if x_val >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        x0, x1 = xs[i], xs[i + 1]
        if x0 <= x_val <= x1:
            if x1 == x0:
                return ys[i]
            w = (x_val - x0) / (x1 - x0)
            return ys[i] * (1.0 - w) + ys[i + 1] * w
    return ys[-1]


def _try_vine_conditional_quantiles(
    samples: list[float],
    covariates: list[float],
    target_covariate: float,
) -> list[float] | None:
    """Attempt 2D copula conditional quantile estimation via pyvinecopulib."""
    if max(samples) == min(samples) or max(covariates) == min(covariates):
        return None
    try:
        np: Any = importlib.import_module("numpy")
        pv: Any = importlib.import_module("pyvinecopulib")
    except ImportError:
        return None

    u_cov = _weibull_ranks(covariates)
    u_samp = _weibull_ranks(samples)
    pairs = sorted(zip(covariates, u_cov, strict=True), key=lambda item: item[0])
    cov_sorted_vals = [p[0] for p in pairs]
    cov_sorted_u = [p[1] for p in pairs]
    target_u = max(_PROB_EPS, min(1.0 - _PROB_EPS, _interpolate_monotone(
        cov_sorted_vals, cov_sorted_u, target_covariate
    )))

    u_matrix = np.asfortranarray(np.column_stack([u_cov, u_samp]), dtype=np.float64)
    bicop = pv.Bicop.from_data(u_matrix)
    grid = np.asfortranarray(
        [[target_u, q] for q in _QUANTILE_LEVELS],
        dtype=np.float64,
    )
    cond_u = bicop.hinv1(grid)
    samp_pairs = sorted(zip(u_samp, samples, strict=True), key=lambda item: item[0])
    u_sorted = [p[0] for p in samp_pairs]
    y_sorted = [p[1] for p in samp_pairs]
    out: list[float] = []
    for raw_u in cond_u:
        u_f = float(raw_u)
        if not math.isfinite(u_f):
            return None
        clipped_u = max(_PROB_EPS, min(1.0 - _PROB_EPS, u_f))
        out.append(_interpolate_monotone(u_sorted, y_sorted, clipped_u))
    return out


def compute_prop_quantiles(
    samples: Sequence[float],
    *,
    covariates: Sequence[float] | None = None,
    target_covariate: float | None = None,
    min_vine_samples: int = 12,
) -> PropQuantileResult:
    """Compute calibrated empirical or bivariate copula-conditioned prop quantiles.

    Args:
        samples: Observed historical stat outcomes (yards, receptions, points, etc.).
        covariates: Optional paired context variable aligned with ``samples``.
        target_covariate: Context value at which to evaluate conditional quantiles.
        min_vine_samples: Minimum paired sample count required before invoking vine fitting.

    Returns:
        Frozen ``PropQuantileResult`` with guaranteed non-decreasing quantiles and
        descriptive spread classification (``TIGHT``, ``MODERATE``, or ``WIDE``).
    """
    if (
        isinstance(min_vine_samples, bool)
        or not isinstance(min_vine_samples, int)
        or min_vine_samples < 4
    ):
        raise ValueError("min_vine_samples must be an integer >= 4")

    clean_samples = _validate_finite_sequence(samples, "samples")
    if (covariates is None) != (target_covariate is None):
        raise ValueError("covariates and target_covariate must either both be set or both be None")

    raw_quantiles: list[float] | None = None
    method: QuantileMethod = "empirical_linear"

    if covariates is not None and target_covariate is not None:
        clean_cov = _validate_finite_sequence(covariates, "covariates")
        if len(clean_cov) != len(clean_samples):
            raise ValueError("covariates length must match samples length")
        if isinstance(target_covariate, bool):
            raise ValueError("target_covariate must be numeric, not bool")
        target_f = float(target_covariate)
        if not math.isfinite(target_f):
            raise ValueError("target_covariate must be finite")
        if len(clean_samples) >= min_vine_samples:
            cond = _try_vine_conditional_quantiles(clean_samples, clean_cov, target_f)
            if cond is not None:
                raw_quantiles = cond
                method = "vine_copula_conditional"

    if raw_quantiles is None:
        sorted_vals = sorted(clean_samples)
        raw_quantiles = [_empirical_linear_quantile(sorted_vals, q) for q in _QUANTILE_LEVELS]
        method = "empirical_linear"

    # Enforce strict non-decreasing order after finite rounding.
    rounded = [round(v, 4) for v in raw_quantiles]
    for i in range(1, len(rounded)):
        if rounded[i] < rounded[i - 1]:
            rounded[i] = rounded[i - 1]

    q10, q40, q50, q60, q90 = rounded
    core_spread = round(max(0.0, q60 - q40), 4)
    rel_spread = core_spread / max(abs(q50), 1.0)
    if rel_spread <= 0.12:
        band: ConfidenceBand = "TIGHT"
    elif rel_spread <= 0.30:
        band = "MODERATE"
    else:
        band = "WIDE"

    return PropQuantileResult(
        floor_q10=q10,
        q40=q40,
        median_q50=q50,
        q60=q60,
        ceiling_q90=q90,
        core_spread=core_spread,
        confidence_band=band,
        method=method,
    )
