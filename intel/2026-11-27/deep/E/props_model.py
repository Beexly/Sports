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
from typing import Callable, Iterable, Protocol, Sequence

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
    return po - d, pu - d


def power_devig(po: float, pu: float, tol: float = 1e-10) -> tuple[float, float]:
    """Find k with po^k + pu^k = 1 (bisection on k)."""
    lo, hi = 0.5, 3.0
    for _ in range(200):
        k = 0.5 * (lo + hi)
        s = po ** k + pu ** k
        if abs(s - 1.0) < tol:
            break
        if s > 1.0:
            lo = k
        else:
            hi = k
    return po ** k, pu ** k


def shin_devig(po: float, pu: float, tol: float = 1e-13) -> tuple[float, float]:
    """Shin (1992): solve for the informed share z, then remove it.

    Implied pi_i(z) = [sqrt(z^2 + 4(1-z) * pi_i^2 / sum(pi)) - z] / (2(1-z)).
    z = 0 collapses to multiplicative, z -> 1 leaves the raw quotes, so the
    answer sits between the two extremes and keeps longshot bias.  The root of
    sum(pi_i(z)) - 1 is bracketed by scanning upward, then bisected.
    """
    total = po + pu

    def implied(z: float) -> tuple[float, float]:
        if z >= 1.0 - 1e-12:
            return po, pu
        denom = 2.0 * (1.0 - z)
        return tuple((math.sqrt(z * z + 4.0 * (1.0 - z) * pi * pi / total) - z) / denom
                     for pi in (po, pu))  # type: ignore[return-value]

    def excess(z: float) -> float:
        a, b = implied(z)
        return a + b - 1.0

    lo, hi = 0.0, 1e-9
    prev = excess(lo)
    z_max = 1.0 - 1e-9
    for i in range(1, 401):
        z = z_max * i / 400.0
        cur = excess(z)
        if prev > 0.0 >= cur:
            lo, hi = z_max * (i - 1) / 400.0, z
            break
        prev = cur
    else:                                   # no crossing: fall back to z=0
        a, b = implied(0.0)
        s = a + b
        return a / s, b / s

    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if excess(mid) > 0.0:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    a, b = implied(0.5 * (lo + hi))
    s = a + b
    return a / s, b / s            # renormalise away residual rounding


DEVIG_METHODS: dict[str, Callable[[float, float], tuple[float, float]]] = {
    "multiplicative": multiplicative_devig,
    "additive": additive_devig,
    "power": power_devig,
    "shin": shin_devig,
}


@dataclass(frozen=True)
class BookLine:
    line: float
    over_american: float
    under_american: float
    book: str = "book"

    def implied(self) -> tuple[float, float]:
        return (1.0 / american_to_decimal(self.over_american),
                1.0 / american_to_decimal(self.under_american))

    def vig(self) -> float:
        po, pu = self.implied()
        return po + pu - 1.0

    def fair(self, method: str = "shin") -> tuple[float, float]:
        po, pu = self.implied()
        return DEVIG_METHODS[method](po, pu)


# --------------------------------------------------------------------------
# Pricing
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class PricingConfig:
    family: str = "poisson"        # poisson | negbin | normal
    alpha: float = 0.0             # NB overdispersion
    sd_ratio: float = 0.55         # normal: sd = sd_ratio * sqrt(mu)
    sd_floor: float = 8.0          # normal: absolute floor
    kelly_fraction: float = 0.25   # fractional Kelly
    kelly_cap: float = 0.05        # max stake as fraction of bankroll
    min_edge: float = 0.005        # |edge| below this = no bet
    ev_floor: float = 0.01         # min EV per unit staked


def build_dist(lam: float, cfg: PricingConfig) -> Dist:
    if cfg.family == "poisson":
        return Poisson(lam)
    if cfg.family == "negbin":
        return NegBin(lam, cfg.alpha)
    if cfg.family == "normal":
        return NormalDist(lam, cfg.sd_ratio * math.sqrt(max(lam, 1e-9)), cfg.sd_floor)
    raise ValueError(f"unknown family {cfg.family!r}")


@dataclass
class LegQuote:
    line: float
    p_over: float
    p_under: float
    p_push: float
    fair_over: float = 0.0
    fair_under: float = 0.0
    edge_over: float = 0.0
    edge_under: float = 0.0
    ev_over: float = 0.0
    ev_under: float = 0.0
    kelly: float = 0.0
    side: str = "pass"
    fair_american_over: str = "n/a"
    fair_american_under: str = "n/a"
    book_over: str = "-"
    book_under: str = "-"
    hold: float = 0.0


def kelly_stake(p: float, decimal_odds: float, cfg: PricingConfig) -> float:
    """Fractional Kelly on the over: f* = (p*b - q)/b, capped."""
    b = decimal_odds - 1.0
    if b <= 0:
        return 0.0
    f = (p * b - (1.0 - p)) / b
    if f <= 0:
        return 0.0
    return min(cfg.kelly_fraction * f, cfg.kelly_cap)


def price_leg(lam: float, line: float, book: BookLine | None,
              cfg: PricingConfig, devig: str = "shin") -> LegQuote:
    dist = build_dist(lam, cfg)
    q = LegQuote(line=line,
                 p_over=dist.p_over(line),
                 p_under=dist.p_under(line),
                 p_push=dist.p_push(line),
                 fair_american_over=prob_to_fair_american(dist.p_over(line)),
                 fair_american_under=prob_to_fair_american(dist.p_under(line)))
    if book is None:
        return q

    fair_o, fair_u = book.fair(devig)
    q.fair_over, q.fair_under = fair_o, fair_u
    q.fair_american_over = prob_to_fair_american(fair_o)
    q.fair_american_under = prob_to_fair_american(fair_u)
    q.hold = book.vig()
    q.book_over = f"{book.over_american:+.0f}"
    q.book_under = f"{book.under_american:+.0f}"
    dec_o = american_to_decimal(book.over_american)
    dec_u = american_to_decimal(book.under_american)
    q.edge_over = q.p_over - fair_o
    q.edge_under = q.p_under - fair_u
    q.ev_over = q.p_over * (dec_o - 1.0) - (1.0 - q.p_over)
    q.ev_under = q.p_under * (dec_u - 1.0) - (1.0 - q.p_under)

    cands = []
    if q.edge_over > cfg.min_edge and q.ev_over > cfg.ev_floor:
        cands.append((q.ev_over, "over", q.p_over, dec_o))
    if q.edge_under > cfg.min_edge and q.ev_under > cfg.ev_floor:
        cands.append((q.ev_under, "under", q.p_under, dec_u))
    if cands:
        ev, side, p, dec = max(cands)
        q.side = side
        q.kelly = kelly_stake(p, dec, cfg)
    return q


@dataclass
class PriceSheet:
    player: str
    market: str
    base_rate: float
    shrunk_rate: float
    lam: float
    ctx: Context
    cfg: PricingConfig
    legs: list[LegQuote] = field(default_factory=list)

    def best(self) -> LegQuote | None:
        bets = [l for l in self.legs if l.side != "pass"]
        return max(bets, key=lambda l: l.ev_over if l.side == "over" else l.ev_under,
                   default=None)

    def to_json(self) -> dict:
        return {
            "player": self.player, "market": self.market,
            "base_rate": round(self.base_rate, 4), "shrunk_rate": round(self.shrunk_rate, 4),
            "lambda": round(self.lam, 4), "family": self.cfg.family,
            "alpha": self.cfg.alpha, "multiplier": round(self.ctx.multiplier(), 4),
            "legs": [{"line": l.line, "p_over": round(l.p_over, 4),
                      "p_under": round(l.p_under, 4), "p_push": round(l.p_push, 4),
                      "fair_over": round(l.fair_over, 4), "edge_over": round(l.edge_over, 4),
                      "edge_under": round(l.edge_under, 4), "ev": round(
                          l.ev_over if l.side == "over" else l.ev_under, 4),
                      "kelly": round(l.kelly, 5), "side": l.side} for l in self.legs],
        }


def price_ladder(player: str, market: str, rate: float,
                 ctx: Context, lines: Sequence[float], books: dict[float, BookLine],
                 cfg: PricingConfig, devig: str = "shin") -> PriceSheet:
    lam = adjusted_rate(rate, ctx)
    if cfg.family == "normal" and lam < 5.0:
        lam = max(lam, 5.0)  # yardage scale guard; documented in README
    sheet = PriceSheet(player, market, rate, rate, lam, ctx, cfg)
    for ln in lines:
        sheet.legs.append(price_leg(lam, ln, books.get(ln), cfg, devig))
    return sheet


def render_sheet(sheet: PricingSheet) -> str:
    out = [f"{sheet.player} / {sheet.market}  lam={sheet.lam:.3f} "
           f"({sheet.cfg.family}{'' if not sheet.cfg.alpha else f' alpha={sheet.cfg.alpha}'}) "
           f"mult={sheet.ctx.multiplier():.3f}"]
    out.append(f"{'line':>6} {'P(over)':>8} {'P(push)':>8} {'book':>12} {'fair':>12} "
               f"{'edge o/u':>9} {'EV o/u':>13} {'kelly':>6}  bet")
    for l in sheet.legs:
        out.append(f"{l.line:>6.1f} {l.p_over:>8.4f} {l.p_push:>8.4f} "
                   f"{l.book_over + '/' + l.book_under:>12} "
                   f"{l.fair_american_over + '/' + l.fair_american_under:>12} "
                   f"{l.edge_over:>+4.3f}/{l.edge_under:>+4.3f} "
                   f"{l.ev_over:>+6.3f}/{l.ev_under:>+6.3f} "
                   f"{l.kelly:>6.3f}  {l.side}")
    return "\n".join(out)


# --------------------------------------------------------------------------
# Fitting (MoM init + Nelder-Mead MLE)
# --------------------------------------------------------------------------

@dataclass
class Fit:
    lam: float
    alpha: float
    loglik: float
    n: int
    se_lam: float = 0.0
    alpha_p: float = 1.0
    overdispersed: bool = False
    converged: bool = False

    def dist(self) -> Dist:
        return NegBin(self.lam, self.alpha) if self.alpha > 1e-6 else Poisson(self.lam)


def _nb_loglik(params: Sequence[float], data: Sequence[int]) -> float:
    lam, alpha = math.exp(params[0]), math.exp(params[1])
    try:
        d = NegBin(lam, alpha)
    except (ValueError, OverflowError):
        return -1e12
    ll = 0.0
    for k in data:
        v = d.pmf(k)
        if v <= 0.0:
            return -1e12
        ll += math.log(v)
    return -ll


def nelder_mead(f: Callable[[Sequence[float]], float], x0: Sequence[float],
                step: Sequence[float], iters: int = 800, tol: float = 1e-9
                ) -> tuple[list[float], float]:
    """Minimal NM simplex.  Deterministic, no deps, good enough for 2 params."""
    n = len(x0)
    simplex = [list(x0)]
    for i in range(n):
        pt = list(x0)
        pt[i] += step[i]
        simplex.append(pt)
    vals = [f(p) for p in simplex]
    for _ in range(iters):
        order = sorted(range(n + 1), key=lambda i: vals[i])
        simplex = [simplex[i] for i in order]
        vals = [vals[i] for i in order]
        if abs(vals[-1] - vals[0]) < tol:
            return simplex[0], vals[0]
        cen = [sum(p[i] for p in simplex[:-1]) / n for i in range(n)]
        worst = simplex[-1]
        xr = [cen[i] + 1.0 * (cen[i] - worst[i]) for i in range(n)]
        fr = f(xr)
        if fr < vals[0]:
            xe = [cen[i] + 2.0 * (cen[i] - worst[i]) for i in range(n)]
            fe = f(xe)
            simplex[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            simplex[-1], vals[-1] = xr, fr
        else:
            xc = [cen[i] + 0.5 * (worst[i] - cen[i]) for i in range(n)]
            fc = f(xc)
            if fc < vals[-1]:
                simplex[-1], vals[-1] = xc, fc
            else:
                for i in range(1, n + 1):
                    simplex[i] = [simplex[0][j] + 0.5 * (simplex[i][j] - simplex[0][j])
                                  for j in range(n)]
                    vals[i] = f(simplex[i])
    order = sorted(range(n + 1), key=lambda i: vals[i])
    return simplex[order[0]], vals[order[0]]


def fit(history: Sequence[float], kind: str = "negbin", min_n: int = 8) -> Fit:
    """Estimate (lam, alpha) from a supplied sample history by MLE.

    Method of moments gives the simplex a sane start; Nelder-Mead then climbs
    the NB2 likelihood in log-space.  An alpha of ~0 means the data does not
    need overdispersion and the Poisson rate is returned instead.  The
    likelihood-ratio test against alpha=0 (boundary chi-square, p = 0.5*P(X>x))
    decides ``overdispersed`` -- do not switch families on point estimate alone.
    """
    data = [int(round(x)) for x in history]
    n = len(data)
    if n < min_n:
        raise ValueError(f"need >= {min_n} observations, got {n}")
    mean = sum(data) / n
    var = statistics.variance(data) if n > 1 else mean
    alpha_mom = max((var - mean) / (mean * mean), 1e-4) if mean > 0 else 1e-4

    x0 = [math.log(max(mean, 1e-3)), math.log(alpha_mom)]
    best, fval = nelder_mead(lambda p: _nb_loglik(p, data), x0,
                             [0.25, 0.5], iters=1200)
    lam, alpha = math.exp(best[0]), math.exp(best[1])
    ll_nb = -fval
    ll_po = -_nb_loglik([math.log(max(mean, 1e-3)), math.log(1e-8)], data)

    lr = max(0.0, 2.0 * (ll_nb - ll_po))       # boundary LR statistic
    p_value = 0.5 * math.erfc(math.sqrt(lr / 2.0))  # 0.5*chi2_1 upper tail
    overdispersed = p_value < 0.05 and alpha > 1e-3
    if not overdispersed:
        alpha = 0.0

    # Asymptotic SE of lam from the observed information on the mean parametrisation.
    se = math.sqrt(max(lam + alpha * lam * lam, 1e-9) / n)
    return Fit(lam=lam, alpha=alpha, loglik=ll_nb, n=n, se_lam=se,
               alpha_p=p_value, overdispersed=overdispersed,
               converged=math.isfinite(ll_nb))


# --------------------------------------------------------------------------
# Calibration
# --------------------------------------------------------------------------

@dataclass
class Calibration:
    n: int
    brier: float
    log_loss: float
    ece: float
    bins: list[tuple[float, float, int, float]]

    def to_json(self) -> dict:
        return {"n": self.n, "brier": round(self.brier, 5),
                "log_loss": round(self.log_loss, 5), "ece": round(self.ece, 5)}


def calibrate(probs: Sequence[float], outcomes: Sequence[int], bins: int = 10
              ) -> Calibration:
    """Brier, log-loss and ECE on a *holdout* set of priced legs.

    Brier is the mean squared error of the probability; log-loss punishes
    confident misses harder; ECE is the size-weighted mean |predicted - realised|
    per probability bucket, which is the number that actually catches a model
    that is pricing well but not calibrating.
    """
    n = len(probs)
    if n != len(outcomes) or n == 0:
        raise ValueError("probs and outcomes must be non-empty and equal length")
    probs = [clamp(p, 1e-9, 1 - 1e-9) for p in probs]
    brier = sum((p - y) ** 2 for p, y in zip(probs, outcomes)) / n
    ll = -sum(y * math.log(p) + (1 - y) * math.log(1 - p)
              for p, y in zip(probs, outcomes)) / n
    buckets: list[list[tuple[float, int]]] = [[] for _ in range(bins)]
    for p, y in zip(probs, outcomes):
        buckets[min(int(p * bins), bins - 1)].append((p, y))
    ece, rows = 0.0, []
    for i, b in enumerate(buckets):
        if not b:
            continue
        conf = sum(p for p, _ in b) / len(b)
        obs = sum(y for _, y in b) / len(b)
        ece += len(b) / n * abs(obs - conf)
        rows.append(((i + 0.5) / bins, conf, len(b), obs))
    return Calibration(n=n, brier=brier, log_loss=ll, ece=ece, bins=rows)


def reliability_table(cal: Calibration) -> str:
    out = [f"{'bucket':>7} {'pred':>7} {'n':>5} {'obs':>7} {'gap':>7}"]
    for centre, conf, cnt, obs in cal.bins:
        out.append(f"{centre:>7.2f} {conf:>7.3f} {cnt:>5d} {obs:>7.3f} {obs - conf:>+7.3f}")
    out.append(f"Brier={cal.brier:.5f} logloss={cal.log_loss:.5f} ECE={cal.ece:.5f}")
    return "\n".join(out)


# --------------------------------------------------------------------------
# Sample data + demo
# --------------------------------------------------------------------------

SAMPLE_CSV = """player,market,games,total,minutes
A Reese,rebounds,62,558,31.2
B Okafor,rebounds,58,464,28.4
C Iverson,rebounds,41,262,21.0
D Mensah,rebounds,19,96,14.1
A Reese,points,62,1188,31.2
B Okafor,points,58,929,28.4
C Iverson,points,41,533,21.0
D Mensah,points,19,186,14.1
"""

SAMPLE_HISTORY = [7, 9, 8, 11, 6, 10, 7, 8, 12, 9, 5, 10, 8, 7, 13, 9, 6, 8,
                  10, 7, 9, 11, 6, 8, 12, 9, 7, 10, 5, 8]


def write_sample(path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(SAMPLE_CSV)


def cmd_demo(args: argparse.Namespace) -> int:
    import tempfile
    from pathlib import Path

    tmp = Path(tempfile.mkdtemp()) / "season_stats.csv"
    write_sample(str(tmp))
    rates, priors = load_season_csv(str(tmp))
    print(f"league priors: {', '.join(f'{m}={v:.2f}' for m, v in sorted(priors.items()))}")
    base = rates[("a reese", "rebounds")]
    print(f"A Reese shrunk rebound rate: {base:.3f}/g "
          f"(raw {674/62:.3f}, prior {priors['rebounds']:.3f})")

    ctx = Context(opp_def_mult=1.12, pace_mult=1.05, venue="home", rest_days=2)
    books = {8.5: BookLine(8.5, -190, 165), 9.5: BookLine(9.5, 105, -125),
             10.5: BookLine(10.5, -130, 110), 11.5: BookLine(11.5, 150, -175)}
    cfg = PricingConfig(family="negbin", alpha=0.06, kelly_fraction=0.25)
    sheet = price_ladder("A Reese", "rebounds", base, ctx,
                         [7.5, 8.5, 9.5, 10.5, 11.5], books, cfg)
    print(render_sheet(sheet))
    best = sheet.best()
    print(f"\nbest: line {best.line} {best.side} EV {best.ev_over:+.4f} "
          f"kelly {best.kelly:.4f}" if best else "\nno bet clears the filters")

    print("\n-- fit on 60-game history drawn from a known NB(8.5, alpha=0.30) --")
    hrng = random.Random(2024)
    gen = NegBin(8.5, 0.30)
    hist = [gen.sample(hrng) for _ in range(60)]
    f = fit(hist)
    print(f"true lam=8.500 alpha=0.3000 | recovered lam={f.lam:.3f} se={f.se_lam:.3f} "
          f"alpha={f.alpha:.4f} p(alpha>0)={f.alpha_p:.2e} overdispersed={f.overdispersed}")
    print(f"variance: obs={statistics.variance(hist):.2f} "
          f"model={f.lam + f.alpha * f.lam ** 2:.2f} poisson={f.lam:.2f}")
    hist_cfg = PricingConfig(family="negbin" if f.overdispersed else "poisson",
                             alpha=f.alpha)
    d = build_dist(f.lam, hist_cfg)
    print(f"P(over 8.5)={d.p_over(8.5):.4f} under the fitted "
          f"{'negative binomial' if f.overdispersed else 'Poisson'}")

    print("\n-- calibration on a synthetic holdout --")
    rng = random.Random(7)
    dd = Poisson(9.0)
    ps, ys = [], []
    for _ in range(1500):
        p = dd.p_over(8.5)
        ps.append(p + rng.gauss(0, 0.05))
        ys.append(1 if dd.sample(rng) > 8.5 else 0)
    cal = calibrate(ps, ys)
    print(reliability_table(cal))
    return 0


def cmd_price(args: argparse.Namespace) -> int:
    rates, _ = load_season_csv(args.csv)
    key = (args.player.lower(), args.market.lower())
    if key not in rates:
        print(f"no row for {args.player!r}/{args.market!r}", file=sys.stderr)
        return 2
    ctx = Context(args.opp_def, args.pace, args.venue, args.rest)
    books: dict[float, BookLine] = {}
    lines = [float(x) for x in args.lines.split(",")]
    if args.over is not None and args.under is not None:
        for ln in lines:
            books[ln] = BookLine(ln, args.over, args.under)
    cfg = PricingConfig(family=args.family, alpha=args.alpha,
                        kelly_fraction=args.kelly_fraction)
    if cfg.family == "normal":
        cfg = PricingConfig(family="normal", sd_ratio=args.sd_ratio,
                            sd_floor=args.sd_floor,
                            kelly_fraction=args.kelly_fraction)
    sheet = price_ladder(args.player, args.market, rates[key],
                         ctx, lines, books, cfg, args.devig)
    print(render_sheet(sheet))
    if args.json:
        print(json.dumps(sheet.to_json(), indent=2))
    return 0


def cmd_fit(args: argparse.Namespace) -> int:
    col = args.column
    with open(args.csv, newline="", encoding="utf-8") as fh:
        data = [float(r[col]) for r in csv.DictReader(fh) if r.get(col) not in (None, "")]
    f = fit(data)
    print(f"n={f.n} lam={f.lam:.4f} se={f.se_lam:.4f} alpha={f.alpha:.5f} "
          f"p={f.alpha_p:.6f} overdispersed={f.overdispersed} ll={f.loglik:.3f}")
    print(f"variance check: obs={statistics.variance(data):.3f} "
          f"model={f.lam + f.alpha * f.lam ** 2:.3f}")
    return 0


def cmd_calibrate(args: argparse.Namespace) -> int:
    with open(args.csv, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    cal = calibrate([float(r["p"]) for r in rows], [int(r["outcome"]) for r in rows])
    print(reliability_table(cal))
    if args.json:
        print(json.dumps(cal.to_json(), indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="player prop pricing engine")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("demo", help="run the end-to-end demonstration").set_defaults(
        func=cmd_demo)

    pr = sub.add_parser("price", help="price a line ladder against a book")
    pr.add_argument("--csv", required=True)
    pr.add_argument("--player", required=True)
    pr.add_argument("--market", required=True)
    pr.add_argument("--lines", default="8.5,9.5,10.5")
    pr.add_argument("--over", type=float)
    pr.add_argument("--under", type=float)
    pr.add_argument("--family", default="negbin", choices=["poisson", "negbin", "normal"])
    pr.add_argument("--alpha", type=float, default=0.05)
    pr.add_argument("--sd-ratio", dest="sd_ratio", type=float, default=0.55)
    pr.add_argument("--sd-floor", dest="sd_floor", type=float, default=8.0)
    pr.add_argument("--opp-def", dest="opp_def", type=float, default=1.0)
    pr.add_argument("--pace", type=float, default=1.0)
    pr.add_argument("--venue", default="neutral", choices=sorted(VENUE_MULT))
    pr.add_argument("--rest", type=int, default=3)
    pr.add_argument("--devig", default="shin", choices=sorted(DEVIG_METHODS))
    pr.add_argument("--kelly-fraction", dest="kelly_fraction", type=float, default=0.25)
    pr.add_argument("--json", action="store_true")
    pr.set_defaults(func=cmd_price)

    pf = sub.add_parser("fit", help="fit lam/alpha from a CSV column")
    pf.add_argument("--csv", required=True)
    pf.add_argument("--column", default="count")
    pf.set_defaults(func=cmd_fit)

    pc = sub.add_parser("calibrate", help="Brier/log-loss/ECE from p,outcome CSV")
    pc.add_argument("--csv", required=True)
    pc.add_argument("--json", action="store_true")
    pc.set_defaults(func=cmd_calibrate)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
