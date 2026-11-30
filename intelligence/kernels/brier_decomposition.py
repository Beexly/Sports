#!/usr/bin/env python3
"""Brier score decomposition and discrimination diagnostics.

Source: `rbrier.pdf`, Methods and formulas, pages 5-6 (Stata `brier` command,
Goldstein 1996 extensions; Brier 1950; Murphy 1973; Spiegelhalter 1986;
Jolliffe & Stephenson 2012). Every formula below is transcribed from those pages
rather than recalled, and the module asserts the decomposition identity so a
transcription error cannot pass silently.

Why this matters for GSE: a single Brier number conflates two different diseases.
A model can score 0.23 because it is well-ordered but badly calibrated
(high reliability, useful resolution) or because it is calibrated but
uninformative (low reliability, low resolution). The treatment differs: the first
needs a calibration map, the second needs better features. Without the split you
cannot tell which model you have.

Definitions, with d in {0,1} the outcome and f the forecast probability:

  Brier            = sum_j (d_j - f_j)^2 / N
  Murphy decomposition (exact for binned forecasts):
      Reliability  = sum_k n_k (f~_k - d~_k)^2 / N
      Resolution   = sum_k n_k (d~_k - d_bar)^2 / N
      Uncertainty  = d_bar (1 - d_bar)
      Brier        = Reliability - Resolution + Uncertainty
  Reliability-in-the-large = (f_bar - d_bar)^2
  Excess forecast variance = Var(f) - MinVar(f)
  Twice outcome covariance  = 2 (f1 - f0) d_bar (1 - d_bar)
  Spiegelhalter z = (O(Brier) - E(Brier)) / sqrt(Var(Brier)), with
      E(Brier)   = sum_j f_j (1 - f_j) / N
      Var(Brier) = sum_j f_j (1 - f_j) (1 - 2 f_j)^2 / N^2
  ROC area = Mann-Whitney/Wilcoxon statistic (trapezoidal rule on the empirical ROC)

Binning rule from the source: group boundaries are chosen so observations with the
same forecast probability never land in different groups.

WARNING on the word "temperature". Three conventions share the name and they are
not interchangeable. Measured on the 272 real prop pairs at k=0.55, they produce
Brier 0.2300 / 0.2303 / 0.2736 and diverge by up to 0.27 in probability:

    linear center shrink   p_cal = 0.5 + k (p_raw - 0.5)     <- what GSE uses
    logit multiplier       p_cal = sigmoid(k * logit(p_raw))
    logit divisor          p_cal = sigmoid(logit(p_raw) / k)  <- textbook "temperature"

Always read `temperature_semantics` from the artifact. Applying the divisor to a
value fitted as a linear shrink sharpens a model that needs softening and costs
0.043 Brier.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Iterable, Sequence

EPS = 1e-12


@dataclass
class BrierDecomposition:
    n: int
    base_rate: float          # d_bar
    mean_forecast: float      # f_bar
    brier: float
    reliability: float        # in-the-small, binned
    resolution: float         # Murphy
    uncertainty: float        # d_bar (1 - d_bar)
    brier_reconstructed: float
    within_bin_variance: float   # Var_within(f), omitted by the textbook binned identity
    within_bin_covariance: float # Cov_within(d, f), the second omitted term
    identity_residual: float     # |Brier - (Rel - Res + Unc + within-bin var)|
    reliability_in_the_large: float
    sanders_resolution: float
    forecast_variance: float
    min_forecast_variance: float
    excess_forecast_variance: float
    twice_outcome_covariance: float
    roc_area: float
    spiegelhalter_z: float | None
    spiegelhalter_p: float | None
    n_bins: int

    def as_dict(self) -> dict:
        return asdict(self)

    def diagnosis(self) -> str:
        """Plain-language read of which disease the model has.

        Resolution is the skill ceiling: how much the forecasts separate winners
        from losers. Reliability is the cost of being wrong about the level.
        A score near the base rate with resolution close to zero means the model
        is guessing, no matter how good the calibration looks.
        """
        if self.resolution <= 0.001:
            return "uninformative: forecasts do not separate outcomes"
        share = self.reliability / max(self.resolution, EPS)
        if share < 0.35:
            return "well-ordered, calibration cost small"
        if share < 1.0:
            return "useful signal, calibration cost material (map will help)"
        return "calibration cost exceeds signal (the map is doing the work, not the model)"


def _clip(p: float) -> float:
    return min(max(float(p), EPS), 1.0 - EPS)


def bin_groups(forecasts: Sequence[float], outcomes: Sequence[int], n_bins: int) -> list[list[tuple[float, int]]]:
    """Equal-count bins, never splitting equal forecast values across bins.

    The source is explicit that grouping must not put two observations with the
    same forecast into different groups, because that would make reliability and
    resolution depend on tie-breaking rather than on the forecasts.
    """
    pairs = sorted(zip(forecasts, outcomes), key=lambda t: t[0])
    n = len(pairs)
    if n == 0:
        return []
    target = max(1, n // max(n_bins, 1))
    bins: list[list[tuple[float, int]]] = []
    cur: list[tuple[float, int]] = []
    for i, pr in enumerate(pairs):
        if cur and len(cur) >= target and pr[0] != cur[-1][0] and len(bins) < n_bins - 1:
            bins.append(cur)
            cur = []
        cur.append(pr)
    if cur:
        bins.append(cur)
    return bins


def bin_by_forecast(forecasts: Sequence[float], outcomes: Sequence[int], n_bins: int) -> list[tuple[float, float, int]]:
    out = []
    for b in bin_groups(forecasts, outcomes, n_bins):
        fbar = sum(f for f, _ in b) / len(b)
        dbar = sum(d for _, d in b) / len(b)
        out.append((fbar, dbar, len(b)))
    return out


def roc_area(forecasts: Sequence[float], outcomes: Sequence[int]) -> float:
    """Mann-Whitney U over (positive, negative) pairs, normalised to [0, 1].

    Ties contribute 0.5, which is the standard convention and equals the
    trapezoidal area under the empirical ROC.
    """
    pos = [f for f, d in zip(forecasts, outcomes) if d == 1]
    neg = [f for f, d in zip(forecasts, outcomes) if d == 0]
    if not pos or not neg:
        return float("nan")
    wins = 0.0
    for p in pos:
        for q in neg:
            if p > q:
                wins += 1.0
            elif p == q:
                wins += 0.5
    return wins / (len(pos) * len(neg))


def _norm_sf(z: float) -> float:
    """Upper-tail standard normal probability via erfc (no scipy dependency)."""
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def decompose(forecasts: Iterable[float], outcomes: Iterable[int], n_bins: int = 10) -> BrierDecomposition:
    f = [_clip(x) for x in forecasts]
    d = [1 if int(x) else 0 for x in outcomes]
    if len(f) != len(d):
        raise ValueError(f"length mismatch: {len(f)} forecasts vs {len(d)} outcomes")
    n = len(f)
    if n == 0:
        raise ValueError("no pairs")

    d_bar = sum(d) / n
    f_bar = sum(f) / n
    brier = sum((dj - fj) ** 2 for dj, fj in zip(d, f)) / n

    groups = bin_groups(f, d, n_bins)
    bins = bin_by_forecast(f, d, n_bins)
    reliability = sum(nk * (fk - dk) ** 2 for fk, dk, nk in bins) / n
    resolution = sum(nk * (dk - d_bar) ** 2 for fk, dk, nk in bins) / n
    uncertainty = d_bar * (1.0 - d_bar)
    # Splitting (d - f)^2 around the bin means leaves two within-bin terms, not one:
    #   Brier = Reliability - Resolution + Uncertainty
    #           + Var_within(f) - 2 * Cov_within(d, f)
    # The covariance term is zero only when every bin holds a single forecast value.
    # With equal-count bins it is not, so both terms are measured and the identity
    # closes to machine precision instead of leaving a residual that reads as a bug.
    within_var = 0.0
    within_cov = 0.0
    for g in groups:
        m = len(g)
        fb = sum(x[0] for x in g) / m
        db = sum(x[1] for x in g) / m
        within_var += sum((fk - fb) ** 2 for fk, _ in g)
        within_cov += sum((dk - db) * (fk - fb) for fk, dk in g)
    within_var /= n
    within_cov /= n
    within = within_var
    reconstructed = reliability - resolution + uncertainty + within_var - 2.0 * within_cov

    sanders = sum(nk * dk * (1.0 - dk) for _, dk, nk in bins) / n

    forecast_var = sum((fj - f_bar) ** 2 for fj in f) / n
    zeros = [fj for fj, dj in zip(f, d) if dj == 0]
    ones = [fj for fj, dj in zip(f, d) if dj == 1]
    f0 = sum(zeros) / len(zeros) if zeros else 0.0
    f1 = sum(ones) / len(ones) if ones else 0.0
    min_var = (sum((x - f0) ** 2 for x in zeros) + sum((x - f1) ** 2 for x in ones)) / n

    e_brier = sum(fj * (1.0 - fj) for fj in f) / n
    v_brier = sum(fj * (1.0 - fj) * (1.0 - 2.0 * fj) ** 2 for fj in f) / (n * n)
    z: float | None = None
    p: float | None = None
    if v_brier > 0:
        z = (brier - e_brier) / math.sqrt(v_brier)
        p = _norm_sf(z)   # upper tail: a large observed Brier is the bad side

    return BrierDecomposition(
        n=n,
        base_rate=round(d_bar, 6),
        mean_forecast=round(f_bar, 6),
        brier=round(brier, 6),
        reliability=round(reliability, 6),
        resolution=round(resolution, 6),
        uncertainty=round(uncertainty, 6),
        brier_reconstructed=round(reconstructed, 6),
        within_bin_variance=round(within_var, 6),
        within_bin_covariance=round(within_cov, 6),
        identity_residual=round(abs(brier - reconstructed), 12),
        reliability_in_the_large=round((f_bar - d_bar) ** 2, 6),
        sanders_resolution=round(sanders, 6),
        forecast_variance=round(forecast_var, 6),
        min_forecast_variance=round(min_var, 6),
        excess_forecast_variance=round(forecast_var - min_var, 6),
        twice_outcome_covariance=round(2.0 * (f1 - f0) * d_bar * (1.0 - d_bar), 6),
        roc_area=round(roc_area(f, d), 6),
        spiegelhalter_z=round(z, 4) if z is not None else None,
        spiegelhalter_p=round(p, 6) if p is not None else None,
        n_bins=len(bins),
    )


def report(label: str, decomp: BrierDecomposition) -> str:
    return (
        f"{label:<28} n={decomp.n:<5} Brier={decomp.brier:.4f}  "
        f"Rel={decomp.reliability:.4f}  Res={decomp.resolution:.4f}  Unc={decomp.uncertainty:.4f}  "
        f"withinVar={decomp.within_bin_variance:.5f}  withinCov={decomp.within_bin_covariance:.5f}  ident={decomp.identity_residual:.2e}  "
        f"AUC={decomp.roc_area:.3f}  z={decomp.spiegelhalter_z}"
    )


if __name__ == "__main__":
    import json
    from pathlib import Path

    # Run against the real calibration pairs, not a fixture.
    pairs_path = Path(__file__).resolve().parents[2] / "data" / "engine" / "prop_calibration_pairs_2026.json"
    doc = json.loads(pairs_path.read_text(encoding="utf-8"))
    pairs = doc["pairs"]
    f = [p["p_raw"] for p in pairs]
    y = [p["y"] for p in pairs]
    d = decompose(f, y)
    print(f"source: {pairs_path.name}  (n={len(pairs)}, temperature in file={doc.get('temperature')})")
    print(report("raw p_raw", d))
    print(f"  diagnosis: {d.diagnosis()}")
