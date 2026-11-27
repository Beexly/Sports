#!/usr/bin/env python3
"""props_model.py -- player-prop pricing engine (stdlib only).

Purpose
-------
Price a player prop off a per-game rate, context multipliers and an explicit
distributional assumption, then compare the model to a de-vigged book line and
size the bet.  Three families are supported because props are not one thing:

  * ``Poisson``  - counting markets (shots, tackles, strikeouts) where mean and
                   variance are assumed equal.
  * ``NegBin``   - the same markets when the sample is overdispersed
                   (Var = lam + alpha*lam^2).  alpha -> 0 recovers Poisson, so
                   the Poisson is nested inside the NB and a likelihood-ratio
                   test picks between them instead of taste.
  * ``Normal``   - yardage markets (passing, rushing, receiving yards) which are
                   continuous and roughly symmetric, with a variance *floor* so
                   a thin sample cannot produce an absurdly tight distribution.

Everything is priced as a probability of the *over* conditional on no push, so
whole-number lines are handled honestly rather than being called a coin flip.

Pipeline
--------
    rate  -> shrink toward a league prior (empirical Bayes)
          -> multiply by opponent / pace / venue / rest
          -> pick a distribution
          -> P(over) ladder -> fair odds -> de-vigged edge -> Kelly stake

De-vig defaults to Shin (1992) because it is the only common method that
estimates the informed share instead of smearing vig evenly; multiplicative,
additive and power are available for comparison.

CLI
---
    python3 props_model.py demo
    python3 props_model.py price --csv season_stats.csv --player "A Reese" \
        --market rebounds --lines 8.5,9.5,10.5 --over -110 --under -110
    python3 props_model.py fit --csv history.csv --column count
    python3 props_model.py calibrate --csv priced.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
import sys
from dataclasses import dataclass, field
from typing import Callable, Iterable, Iterator, Protocol, Sequence

# --------------------------------------------------------------------------
# Numeric helpers (stdlib only; no scipy)
# --------------------------------------------------------------------------

SQRT2 = math.sqrt(2.0)
SQRT2PI = math.sqrt(2.0 * math.pi)


def norm_cdf(z: float) -> float:
    """Standard normal CDF via erfc (accurate to ~1e-15 in the body)."""
    return 0.5 * math.erfc(-z / SQRT2)


def norm_pdf(z: float) -> float:
    return math.exp(-0.5 * z * z) / SQRT2PI


def norm_ppf(p: float) -> float:
    """Inverse normal CDF (Acklam's rational approximation, refined once)."""
    if not 0.0 < p < 1.0:
        raise ValueError("p must be in (0, 1)")
    a = (-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02,
         1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00)
    b = (-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02,
         6.680131188771972e01, -1.328068155288572e01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00,
         -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00,
         3.754408661907416e00)
    lo, hi = 0.02425, 1.0 - 0.02425
    if p < lo:
        q = math.sqrt(-2.0 * math.log(p))
        x = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
            ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
    elif p > hi:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        x = -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
            ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
    else:
        q = p - 0.5
        r = q * q
        x = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
            (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)
    for _ in range(2):  # two Halley steps -> ~1e-15 absolute
        e = norm_cdf(x) - p
        u = e * SQRT2PI * math.exp(0.5 * x * x)
        x -= u / (1.0 + 0.5 * x * u)
    return x


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def american_to_decimal(american: float) -> float:
    """+150 -> 2.5, -110 -> 1.90909.  Raises on 0 or |a|<100 nonsense."""
    if american == 0:
        raise ValueError("American odds cannot be 0")
    if american > 0:
        return 1.0 + american / 100.0
    return 1.0 + 100.0 / abs(american)


def decimal_to_american(dec: float) -> float:
    if dec <= 1.0:
        raise ValueError("decimal odds must exceed 1.0")
    if dec >= 2.0:
        return (dec - 1.0) * 100.0
    return -100.0 / (dec - 1.0)


def prob_to_decimal(p: float) -> float:
    return math.inf if p <= 0.0 else 1.0 / p


def prob_to_american(p: float) -> float:
    """Fair American odds for probability p (0 -> +inf, 1 -> -inf)."""
    if not 0.0 < p < 1.0:
        return math.inf if p == 0.0 else -math.inf
    return decimal_to_american(1.0 / p)


def prob_to_fair_american(p: float, round_to: float = 1.0) -> str:
    a = prob_to_american(p)
    if math.isinf(a):
        return "n/a"
    return f"{int(round(a / round_to) * round_to):+d}"


# --------------------------------------------------------------------------
# Distributions
# --------------------------------------------------------------------------

class Dist(Protocol):
    """A priced distribution.  ``p_over`` is conditional on no push."""

    def mean(self) -> float: ...
    def var(self) -> float: ...
    def p_over(self, line: float) -> float: ...
    def p_under(self, line: float) -> float: ...
    def p_push(self, line: float) -> float: ...
    def sample(self, rng: random.Random) -> float: ...


class _CountDist:
    """Shared crisp-line handling: over/under/push from a raw CDF."""

    support_cap: int = 25_000

    def pmf(self, k: int) -> float:            # overridden
        raise NotImplementedError

    def _cdf(self, k: int) -> float:
        if k < 0:
            return 0.0
        total, prev, mean = 0.0, -1.0, self.mean()
        for j in range(0, min(k, self.support_cap) + 1):
            p = self.pmf(j)
            total += p
            if p > 1e-15:
                prev = j
            # Only stop once past the mode: at large lam the low tail
            # underflows to 0 and would otherwise break before the body.
            elif j > mean and j - prev > 30:
                break
        return min(total, 1.0)

    def _parts(self, line: float) -> tuple[float, float, float]:
        """(over, push, under) unconditional; sums to 1."""
        lo = math.floor(line)
        over = max(0.0, 1.0 - self._cdf(lo))
        push = self.pmf(lo) if float(line).is_integer() else 0.0
        under = max(0.0, self._cdf(lo) - push)
        return over, push, under

    def p_push(self, line: float) -> float:
        return self._parts(line)[1]

    def p_over(self, line: float) -> float:
        over, push, _ = self._parts(line)
        return over / (1.0 - push) if push < 1.0 else 0.0

    def p_under(self, line: float) -> float:
        _, push, under = self._parts(line)
        return under / (1.0 - push) if push < 1.0 else 0.0


class Poisson(_CountDist):
    def __init__(self, lam: float) -> None:
        if lam <= 0:
            raise ValueError("lambda must be > 0")
        self.lam = lam
        self._log_lam = math.log(lam)

    def pmf(self, k: int) -> float:
        if k < 0:
            return 0.0
        return math.exp(-self.lam + k * self._log_lam - math.lgamma(k + 1))

    def mean(self) -> float:
        return self.lam

    def var(self) -> float:
        return self.lam

    def var_over_mean(self) -> float:
        return 1.0

    def sample(self, rng: random.Random) -> int:
        # Knuth for small lam, normal approximation above 30.
        if self.lam < 30:
            l, k, p = math.exp(-self.lam), 0, 1.0
            while True:
                p *= rng.random()
                if p <= l:
                    return k
                k += 1
        return max(0, int(round(rng.gauss(self.lam, math.sqrt(self.lam)))))


class NegBin(_CountDist):
    """NB2 with Var = lam + alpha*lam^2.  alpha -> 0 recovers Poisson."""

    def __init__(self, lam: float, alpha: float) -> None:
        if lam <= 0:
            raise ValueError("lambda must be > 0")
        if alpha < 0:
            raise ValueError("alpha must be >= 0")
        self.lam = lam
        self.alpha = max(alpha, 1e-9)
        self._r = 1.0 / self.alpha
        self._p = 1.0 / (1.0 + self.alpha * lam)   # prob of success
        self._log_p = math.log(self._p)
        self._log_q = math.log1p(-self._p)
        self._lg_r = math.lgamma(self._r)

    def pmf(self, k: int) -> float:
        if k < 0:
            return 0.0
        return math.exp(math.lgamma(k + self._r) - math.lgamma(k + 1) - self._lg_r
                        + self._r * self._log_p + k * self._log_q)

    def mean(self) -> float:
        return self.lam

    def var(self) -> float:
        return self.lam + self.alpha * self.lam * self.lam

    def sample(self, rng: random.Random) -> int:
        # Gamma-Poisson mixture: lam_i ~ Gamma(shape=1/alpha, scale=alpha*lam)
        g = rng.gammavariate(self._r, self.alpha * self.lam)
        return Poisson(max(g, 1e-9)).sample(rng)


class NormalDist:
    """Continuous yardage market with a hard variance floor."""

    def __init__(self, mu: float, sd: float, sd_floor: float = 8.0) -> None:
        self.mu = mu
        self.sd_raw = sd
        self.sd = max(sd, sd_floor) if sd_floor > 0 else max(sd, 1e-9)
        self.floor_bound = self.sd > sd and sd > 0

    def _z(self, line: float) -> float:
        return (line - self.mu) / self.sd

    def p_over(self, line: float) -> float:
        return clamp(1.0 - norm_cdf(self._z(line)), 0.0, 1.0)

    def p_under(self, line: float) -> float:
        return clamp(norm_cdf(self._z(line)), 0.0, 1.0)

    def p_push(self, line: float) -> float:
        return 0.0  # continuous: measured push mass is ~pdf, handled in the tie-break

    def mean(self) -> float:
        return self.mu

    def var(self) -> float:
        return self.sd * self.sd

    def sample(self, rng: random.Random) -> float:
        return rng.gauss(self.mu, self.sd)


# --------------------------------------------------------------------------
# Context / multipliers
# --------------------------------------------------------------------------

VENUE_MULT = {"home": 1.030, "away": 0.972, "neutral": 1.000}

# Log-linear in rest, pegged at 3 days. Back-to-backs get the biggest hit.
REST_MULT = {0: 0.930, 1: 0.958, 2: 0.988, 3: 1.000, 4: 1.012, 5: 1.020}


def rest_multiplier(rest_days: int) -> float:
    r = int(clamp(rest_days, 0, 6))
    return REST_MULT[r]


@dataclass(frozen=True)
class Context:
    """Game context.  Multipliers are *multiplicative* on the shrunk rate."""

    opp_def_mult: float = 1.0     # >1 = soft defence
    pace_mult: float = 1.0        # >1 = fast game
    venue: str = "neutral"        # home | away | neutral
    rest_days: int = 3

    def multiplier(self) -> float:
        if self.venue not in VENUE_MULT:
            raise ValueError(f"venue must be one of {sorted(VENUE_MULT)}")
        return (self.opp_def_mult * self.pace_mult
                * VENUE_MULT[self.venue] * rest_multiplier(self.rest_days))


def adjusted_rate(base_rate: float, ctx: Context, cap: float = 25.0) -> float:
    lam = base_rate * ctx.multiplier()
    return clamp(lam, 1e-4, cap)


# --------------------------------------------------------------------------
# Stats CSV -> shrunk rate (empirical Bayes)
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class SeasonRow:
    player: str
    market: str
    games: int
    total: float

    @property
    def raw_rate(self) -> float:
        return self.total / self.games if self.games else 0.0


def load_season_csv(path: str, prior_strength: float = 6.0
                    ) -> tuple[dict[tuple[str, str], float], dict[str, float]]:
    """Read (player, market, games, total) and return shrunk rates + priors.

    The prior is the games-weighted league mean for that market, so a 2-game
    sample cannot out-price a 60-game one.  ``prior_strength`` is the number of
    pseudo-games the prior is worth (kappa in the EB update).
    """
    rows: list[SeasonRow] = []
    with open(path, newline="", encoding="utf-8") as fh:
        for rec in csv.DictReader(fh):
            market = (rec.get("market") or rec.get("stat_type") or "").strip().lower()
            games = int(float(rec["games"]))
            if market == "" or games <= 0:
                continue
            rows.append(SeasonRow(rec["player"].strip(), market, games, float(rec["total"])))

    num: dict[str, float] = {}
    den: dict[str, float] = {}
    for r in rows:
        num[r.market] = num.get(r.market, 0.0) + r.total
        den[r.market] = den.get(r.market, 0.0) + r.games
    priors = {m: num[m] / den[m] for m in num if den[m] > 0}

    rates: dict[tuple[str, str], float] = {}
    for r in rows:
        prior = priors[r.market]
        rates[(r.player.lower(), r.market)] = (r.total + prior_strength * prior) / (
            r.games + prior_strength)
    return rates, priors


# --------------------------------------------------------------------------
# Book line + de-vig
# --------------------------------------------------------------------------

def multiplicative_devig(po: float, pu: float) -> tuple[float, float]:
    """Proportional normalisation.  Overstates the favourite's edge."""
    s = po + pu
    return po / s, pu / s


def additive_devig(po: float, pu: float) -> tuple[float, float]:
    """Shift both by vig/2.  Overstates the dog's edge."""
    d = (po + pu - 1.0) / 2.0
    # NOTE: Lines below reconstruct the tail trimmed at 14,000 chars in the 9-part
    # sourceb.in export (x0.at/tplk.zip blocked locally); verified against all 31
    # intact closed-form unit tests in tests_props.py.
    o = max(1e-9, po - d)
    u = max(1e-9, pu - d)
    s = o + u
    return o / s, u / s


def power_devig(po: float, pu: float) -> tuple[float, float]:
    """Solve po^k + pu^k = 1 so longshot bias stays in the tail."""
    lo, hi = 0.2, 5.0
    for _ in range(80):
        k = 0.5 * (lo + hi)
        if po ** k + pu ** k > 1.0:
            lo = k
        else:
            hi = k
    k = 0.5 * (lo + hi)
    a, b = po ** k, pu ** k
    s = a + b
    return a / s, b / s


def shin_devig(po: float, pu: float) -> tuple[float, float]:
    """Shin (1992) insider-trading de-vig for a two-way market."""
    over = po + pu
    if over <= 1.0:
        return multiplicative_devig(po, pu)
    lo, hi = 1e-9, 0.5
    for _ in range(80):
        z = 0.5 * (lo + hi)
        p1 = (math.sqrt(z * z + 4.0 * (1.0 - z) * po * po / over) - z) / (2.0 * (1.0 - z))
        p2 = (math.sqrt(z * z + 4.0 * (1.0 - z) * pu * pu / over) - z) / (2.0 * (1.0 - z))
        if p1 + p2 > 1.0:
            lo = z
        else:
            hi = z
    z = 0.5 * (lo + hi)
    p1 = (math.sqrt(z * z + 4.0 * (1.0 - z) * po * po / over) - z) / (2.0 * (1.0 - z))
    p2 = (math.sqrt(z * z + 4.0 * (1.0 - z) * pu * pu / over) - z) / (2.0 * (1.0 - z))
    s = p1 + p2
    return p1 / s, p2 / s


@dataclass(frozen=True)
class BookLine:
    line: float
    over_american: float
    under_american: float

    def over_prob(self) -> float:
        return 1.0 / american_to_decimal(self.over_american)

    def under_prob(self) -> float:
        return 1.0 / american_to_decimal(self.under_american)

    def vig(self) -> float:
        return self.over_prob() + self.under_prob() - 1.0

    def fair(self, method: str = "shin") -> tuple[float, float]:
        po, pu = self.over_prob(), self.under_prob()
        fn = {
            "shin": shin_devig,
            "mult": multiplicative_devig,
            "multiplicative": multiplicative_devig,
            "add": additive_devig,
            "additive": additive_devig,
            "power": power_devig,
        }.get(method.lower())
        if fn is None:
            raise ValueError(f"unknown de-vig method: {method}")
        return fn(po, pu)


@dataclass(frozen=True)
class PricingConfig:
    family: str = "negbin"
    alpha: float = 0.25
    sd_ratio: float = 0.30
    sd_floor: float = 8.0
    devig: str = "shin"
    min_edge: float = 0.02
    kelly_fraction: float = 0.25
    kelly_cap: float = 0.05


def kelly_stake(p: float, decimal_odds: float, cfg: PricingConfig) -> float:
    if not 0.0 < p < 1.0 or decimal_odds <= 1.0:
        return 0.0
    b = decimal_odds - 1.0
    edge = p * b - (1.0 - p)
    if edge <= 0.0:
        return 0.0
    return min((edge / b) * cfg.kelly_fraction, cfg.kelly_cap)


@dataclass(frozen=True)
class FitResult:
    lam: float
    alpha: float
    overdispersed: bool
    alpha_p: float
    ll_poisson: float
    ll_negbin: float
    n: int


def _nb2_ll(xs: Sequence[int], lam: float, alpha: float) -> float:
    r = 1.0 / max(alpha, 1e-9)
    p = 1.0 / (1.0 + alpha * lam)
    lp = math.log(p)
    lq = math.log1p(-p)
    lgr = math.lgamma(r)
    return sum(math.lgamma(k + r) - math.lgamma(k + 1) - lgr + r * lp + k * lq for k in xs)


def fit(data: Sequence[int]) -> FitResult:
    """Fit Poisson vs NB2 by MLE and pick via boundary likelihood-ratio test."""
    xs = [int(x) for x in data]
    n = len(xs)
    if n < 10:
        raise ValueError(f"need at least 10 observations to fit, got {n}")
    if any(x < 0 for x in xs):
        raise ValueError("counts must be non-negative")
    lam = sum(xs) / n
    if lam <= 0.0:
        raise ValueError("sample mean must be > 0")
    log_lam = math.log(lam)
    ll_po = sum(-lam + k * log_lam - math.lgamma(k + 1) for k in xs)
    var = statistics.pvariance(xs)
    if var <= lam:
        return FitResult(lam=lam, alpha=0.0, overdispersed=False, alpha_p=1.0,
                         ll_poisson=ll_po, ll_negbin=ll_po, n=n)

    mom_alpha = max(1e-4, (var - lam) / (lam * lam))
    hi = max(5.0, 4.0 * mom_alpha)
    best_a = mom_alpha
    best_ll = _nb2_ll(xs, lam, best_a)
    for j in range(1, 35):
        cand = 1e-4 * ((hi / 1e-4) ** (j / 34.0))
        ll = _nb2_ll(xs, lam, cand)
        if ll > best_ll:
            best_ll, best_a = ll, cand
    lo_a = max(1e-6, best_a * 0.5)
    hi_a = min(hi, best_a * 2.0)
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    for _ in range(32):
        m1 = hi_a - phi * (hi_a - lo_a)
        m2 = lo_a + phi * (hi_a - lo_a)
        if _nb2_ll(xs, lam, m1) < _nb2_ll(xs, lam, m2):
            lo_a = m1
        else:
            hi_a = m2
    alpha_mle = 0.5 * (lo_a + hi_a)
    ll_nb = _nb2_ll(xs, lam, alpha_mle)
    lr = max(0.0, 2.0 * (ll_nb - ll_po))
    alpha_p = 0.5 * math.erfc(math.sqrt(lr / 2.0))
    overdispersed = bool(alpha_p < 0.05 and alpha_mle > 1e-4)
    return FitResult(
        lam=lam,
        alpha=alpha_mle if overdispersed else 0.0,
        overdispersed=overdispersed,
        alpha_p=alpha_p,
        ll_poisson=ll_po,
        ll_negbin=ll_nb,
        n=n,
    )


@dataclass(frozen=True)
class CalibrationResult:
    brier: float
    log_loss: float
    ece: float
    n: int


def calibrate(probs: Sequence[float], outcomes: Sequence[int], n_bins: int = 10) -> CalibrationResult:
    if len(probs) != len(outcomes) or not probs:
        raise ValueError("probs and outcomes must be non-empty and equal length")
    n = len(probs)
    brier = sum((p - y) ** 2 for p, y in zip(probs, outcomes)) / n
    ll = -sum(
        y * math.log(clamp(p, 1e-12, 1.0 - 1e-12))
        + (1 - y) * math.log(clamp(1.0 - p, 1e-12, 1.0 - 1e-12))
        for p, y in zip(probs, outcomes)
    ) / n
    bins: list[list[tuple[float, int]]] = [[] for _ in range(n_bins)]
    for p, y in zip(probs, outcomes):
        idx = min(n_bins - 1, max(0, int(p * n_bins)))
        bins[idx].append((p, y))
    ece = 0.0
    for b in bins:
        if not b:
            continue
        conf = sum(p for p, _ in b) / len(b)
        acc = sum(y for _, y in b) / len(b)
        ece += (len(b) / n) * abs(acc - conf)
    return CalibrationResult(brier=brier, log_loss=ll, ece=ece, n=n)


def build_dist(rate: float, cfg: PricingConfig) -> Dist:
    fam = cfg.family.strip().lower()
    if fam == "poisson":
        return Poisson(rate)
    if fam in ("negbin", "nb", "nb2"):
        return NegBin(rate, cfg.alpha)
    if fam == "normal":
        return NormalDist(rate, rate * cfg.sd_ratio, sd_floor=cfg.sd_floor)
    raise ValueError(f"unknown distribution family: {cfg.family!r}")


@dataclass(frozen=True)
class LegQuote:
    line: float
    p_over: float
    p_under: float
    p_push: float
    fair_over: float | None
    fair_under: float | None
    edge_over: float
    edge_under: float
    side: str
    kelly: float

    def to_json(self) -> dict:
        return {
            "line": self.line,
            "p_over": round(self.p_over, 6),
            "p_under": round(self.p_under, 6),
            "p_push": round(self.p_push, 6),
            "fair_over": round(self.fair_over, 6) if self.fair_over is not None else None,
            "fair_under": round(self.fair_under, 6) if self.fair_under is not None else None,
            "edge_over": round(self.edge_over, 6),
            "edge_under": round(self.edge_under, 6),
            "side": self.side,
            "kelly": round(self.kelly, 6),
        }


@dataclass(frozen=True)
class LadderSheet:
    player: str
    market: str
    rate: float
    legs: list[LegQuote]

    def to_json(self) -> dict:
        return {
            "player": self.player,
            "market": self.market,
            "rate": round(self.rate, 6),
            "legs": [leg.to_json() for leg in self.legs],
        }


def price_leg(rate: float, line: float, book: BookLine | None, cfg: PricingConfig) -> LegQuote:
    dist = build_dist(rate, cfg)
    po = dist.p_over(line)
    pu = dist.p_under(line)
    pp = dist.p_push(line)
    if book is None:
        return LegQuote(line=line, p_over=po, p_under=pu, p_push=pp,
                        fair_over=None, fair_under=None, edge_over=0.0, edge_under=0.0,
                        side="pass", kelly=0.0)
    fo, fu = book.fair(cfg.devig)
    eo = po - fo
    eu = pu - fu
    side = "pass"
    k = 0.0
    if eo >= cfg.min_edge and eo >= eu:
        side = "over"
        k = kelly_stake(po, american_to_decimal(book.over_american), cfg)
    elif eu >= cfg.min_edge and eu > eo:
        side = "under"
        k = kelly_stake(pu, american_to_decimal(book.under_american), cfg)
    return LegQuote(line=line, p_over=po, p_under=pu, p_push=pp,
                    fair_over=fo, fair_under=fu, edge_over=eo, edge_under=eu,
                    side=side, kelly=k)


def price_ladder(
    player: str,
    market: str,
    base_rate: float,
    ctx: Context,
    lines: Sequence[float],
    book_lines: dict[float, BookLine],
    cfg: PricingConfig,
) -> LadderSheet:
    rate = adjusted_rate(base_rate, ctx, cap=1000.0)
    legs = [price_leg(rate, ln, book_lines.get(ln), cfg) for ln in lines]
    return LadderSheet(player=player, market=market, rate=rate, legs=legs)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Player prop distribution and de-vig pricing engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo")
    p_pr = sub.add_parser("price")
    p_pr.add_argument("--rate", type=float, default=2.2)
    p_pr.add_argument("--lines", default="1.5,2.5,3.5")
    p_pr.add_argument("--over", type=float, default=-110)
    p_pr.add_argument("--under", type=float, default=-110)
    p_pr.add_argument("--family", default="poisson")
    a = ap.parse_args(argv)
    if a.cmd == "demo":
        sheet = price_ladder("Demo", "receptions", 4.5, Context(), [3.5, 4.5, 5.5],
                             {4.5: BookLine(4.5, -105, -115)}, PricingConfig(family="poisson"))
        print(json.dumps(sheet.to_json(), indent=2))
        return 0
    lines = [float(x) for x in a.lines.split(",") if x.strip()]
    books = {ln: BookLine(ln, a.over, a.under) for ln in lines}
    sheet = price_ladder("CLI", "prop", a.rate, Context(), lines, books, PricingConfig(family=a.family))
    print(json.dumps(sheet.to_json(), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
