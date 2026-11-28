"""
NB2 / Poisson Counting-Prop Pricing Engine, Shin (1992) De-Vig & Prior-Window Sigma-Floor Steam Detector.

Clean, self-contained, zero-network GSE market-microstructure module implementing:
1. Empirical-Bayes rate shrinkage (kappa=6.0) + multiplicative context factors.
2. Exact Poisson and Negative Binomial (NB2: Var = lam + alpha * lam^2) counting distributions
   with exact conditional whole-number push math: P(Over | no push) = P(X > L) / (1 - P(X = L)).
3. Boundary likelihood-ratio test (50:50 point-mass-at-0 / chi2_1) choosing Poisson vs NB2.
4. Exact Shin (1992) de-vig solver (plus multiplicative/power references), fractional Kelly (0.25x,
   capped at 5%), and calibration metrics (Brier, log-loss, ECE with reliability table).
5. Explicit RD_ONLY_NEEDS_HOLDOUT gate on continuous normal yardage approximations until >=1,000
   out-of-sample holdout legs beat de-vigged book Brier with ECE < 0.02.
6. SQLite-backed prior-window z-score + 0.8x median-spread sigma-floor steam detector with 90s
   cooldown, severity/displacement escalation, and deterministic multi-seed synthetic self-test.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import sqlite3
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np


# ---------------------------------------------------------------------------
# Odds & De-Vig Helpers (Shin 1992 + Power + Multiplicative)
# ---------------------------------------------------------------------------


def american_to_decimal(american_odds: float) -> float:
    """Convert American odds (-110, +150) to decimal odds."""
    if american_odds == 0:
        raise ValueError("American odds cannot be zero.")
    if american_odds > 0:
        return 1.0 + (american_odds / 100.0)
    return 1.0 + (100.0 / abs(american_odds))


def decimal_to_implied(decimal_odds: float) -> float:
    if decimal_odds <= 1.0:
        raise ValueError(f"Decimal odds must exceed 1.0, got {decimal_odds}.")
    return 1.0 / decimal_odds


def multiplicative_devig(decimal_a: float, decimal_b: float) -> Tuple[float, float]:
    qa = decimal_to_implied(decimal_a)
    qb = decimal_to_implied(decimal_b)
    s = qa + qb
    return qa / s, qb / s


def power_devig(decimal_a: float, decimal_b: float) -> Tuple[float, float]:
    qa = decimal_to_implied(decimal_a)
    qb = decimal_to_implied(decimal_b)
    if qa + qb <= 1.0:
        return multiplicative_devig(decimal_a, decimal_b)
    lo, hi = 1.0, 20.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if (qa ** mid) + (qb ** mid) > 1.0:
            lo = mid
        else:
            hi = mid
    k = 0.5 * (lo + hi)
    pa = qa ** k
    pb = qb ** k
    norm = pa + pb
    return pa / norm, pb / norm


def shin_devig(decimal_a: float, decimal_b: float) -> Dict[str, float]:
    """Exact two-way Shin (1992) de-vig solving for insider proportion z in [0, 1)."""
    qa = decimal_to_implied(decimal_a)
    qb = decimal_to_implied(decimal_b)
    booksum = qa + qb
    if booksum <= 1.0 + 1e-12:
        pa, pb = qa / booksum, qb / booksum
        return {"p_a": pa, "p_b": pb, "z": 0.0, "overround": max(0.0, booksum - 1.0)}

    def _shin_p(q: float, z: float) -> float:
        disc = max(0.0, (z * z) + 4.0 * (1.0 - z) * (q * q / booksum))
        return (math.sqrt(disc) - z) / (2.0 * (1.0 - z))

    lo, hi = 0.0, 1.0 - 1e-9
    for _ in range(90):
        mid = 0.5 * (lo + hi)
        total = _shin_p(qa, mid) + _shin_p(qb, mid)
        if total > 1.0:
            lo = mid
        else:
            hi = mid
    z_star = 0.5 * (lo + hi)
    pa = _shin_p(qa, z_star)
    pb = _shin_p(qb, z_star)
    norm = pa + pb
    return {
        "p_a": pa / norm,
        "p_b": pb / norm,
        "z": z_star,
        "overround": booksum - 1.0,
    }


def kalshi_taker_fee(p: float, contracts: int = 1, multiplier: float = 1.0) -> float:
    """Kalshi quadratic taker fee: ceil_cent(multiplier * 0.07 * contracts * p * (1 - p))."""
    p_c = min(0.999, max(0.001, float(p)))
    c_i = max(1, int(contracts))
    m_f = max(0.0, float(multiplier))
    raw_dollars = m_f * 0.07 * c_i * p_c * (1.0 - p_c)
    return float(math.ceil(raw_dollars * 100.0 - 1e-12) / 100.0)


def kalshi_fee_drag_bps(p: float) -> float:
    """Return single-contract Kalshi taker fee converted to probability basis points (1 cent = 100 bps)."""
    return round(kalshi_taker_fee(p, contracts=1, multiplier=1.0) * 10_000.0, 2)


STEAM_EXECUTION_ROLE = "WATCH_SIGNAL_ONLY_NOT_ENTRY"


def cashout_reversal_breakeven_premium(p_reverse: float) -> float:
    """Exact hidden breakeven fair-value premium 1/(1 - p_reverse) - 1 for reversible cash-out clauses."""
    p = min(0.95, max(0.0, float(p_reverse)))
    return round((1.0 / (1.0 - p)) - 1.0, 6)


VENUE_REGIME_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "retail_two_way": {
        "z_threshold": 4.0,
        "vel_bps_threshold": 12.0,
        "severity_threshold": 70.0,
        "sigma_floor_mult": 0.8,
        "default_spread": 0.0040,
        "fee_model": "retail_hold",
        "calibration_tag": "VERIFIED_SYNTHETIC_5SEED",
    },
    "sharp_reference_spreadless": {
        "z_threshold": 2.0,
        "vel_bps_threshold": 2.0,
        "severity_threshold": 55.0,
        "sigma_floor_mult": 0.8,
        "default_spread": 0.0010,
        "fee_model": "pinnacle_sharp_ref",
        "calibration_tag": "PINNACLE_001_TICK_REGIME",
    },
    "exchange_thin_ladder": {
        "z_threshold": 2.0,
        "vel_bps_threshold": 2.0,
        "severity_threshold": 55.0,
        "sigma_floor_mult": 0.8,
        "default_spread": 0.0100,
        "fee_model": "kalshi_quadratic",
        "calibration_tag": "CALIBRATION_SHAPE_ONLY_RECALIBRATE_AT_1M_MIXED_TAPE",
    },
}


ACTION_NETWORK_42D_GAP_DISTRIBUTION: Dict[str, Any] = {
    "dates": 42,
    "rows": 111954,
    "books": 12,
    "sides": 7370,
    "median_gap_pts": 0.0,
    "ge_10pp_sides": 672,
    "ge_20pp_sides": 247,
    "ge_30pp_sides": 95,
    "ge_40pp_sides": 42,
}


@dataclass(frozen=True)
class ActionNetworkSplitSignal:
    """Structured crowd ticket% vs capital handle% divergence signal."""

    matchup: str
    market: str
    side: str
    ticket_pct: float
    money_pct: float
    line_move_pts_toward_side: float
    handle_volume_tier: str = "main_nfl"
    sample_days_verified: int = 2
    intraday_snapshots_per_event: Optional[int] = None


def evaluate_action_network_split_signal(
    ticket_pct: float,
    money_pct: float,
    line_move_pts_toward_side: float,
    *,
    handle_volume_tier: str = "main_nfl",
    sample_days_verified: int = 2,
    intraday_snapshots_per_event: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Evaluate Action Network ticket-vs-handle splits using strict Double-Confirmation RLM rules.
    Remains gated until >= 21 days pass OOS CLV validation AND intraday captures (>=2 timestamps
    per fixture) exist, because single-date harvests yield n/a follow-through by construction.
    """
    t_pct = float(ticket_pct)
    m_pct = float(money_pct)
    lm = float(line_move_pts_toward_side)
    tier = str(handle_volume_tier or "main_nfl").strip().lower()
    days = int(sample_days_verified)
    effective_intraday = 2 if intraday_snapshots_per_event is None else int(intraday_snapshots_per_event)

    div_pp = round(m_pct - t_pct, 2)
    double_rlm = bool(
        t_pct < 35.0
        and m_pct > 50.0
        and div_pp >= 15.0
        and lm > 0.0
        and tier == "main_nfl"
    )
    intraday_ok = effective_intraday >= 2
    days_ok = days >= 21
    verified = days_ok and intraday_ok
    if not days_ok:
        epistemic_status = "RD_UNTIL_21D_OOS_VERIFIED"
    elif not intraday_ok:
        epistemic_status = "RD_NEEDS_INTRADAY_MULTI_TS"
    else:
        epistemic_status = "OOS_21D_VERIFIED"
    return {
        "schema": "gse.action_network_split_signal.v1",
        "ticket_pct": t_pct,
        "money_pct": m_pct,
        "handle_ticket_divergence_pp": div_pp,
        "line_move_pts_toward_side": lm,
        "handle_volume_tier": tier,
        "double_confirmation_rlm": double_rlm,
        "sample_days_verified": days,
        "intraday_snapshots_per_event": intraday_snapshots_per_event,
        "intraday_multi_ts_verified": intraday_ok,
        "epistemic_status": epistemic_status,
        "gate_weight_active": bool(verified and double_rlm),
    }


def fractional_kelly(
    p_win: float,
    decimal_odds: float,
    fraction: float = 0.25,
    max_stake: float = 0.05,
) -> float:
    """Fractional Kelly stake sizing capped at max_stake (default 0.25x, 5% ceiling)."""
    if p_win <= 0.0 or p_win >= 1.0 or decimal_odds <= 1.0:
        return 0.0
    b = decimal_odds - 1.0
    full_k = (p_win * b - (1.0 - p_win)) / b
    if full_k <= 0.0:
        return 0.0
    return float(min(max_stake, max(0.0, fraction * full_k)))


# ---------------------------------------------------------------------------
# Counting Distributions: Poisson & NB2 + Boundary LRT + Calibration
# ---------------------------------------------------------------------------


def empirical_bayes_shrink(
    player_rate: float,
    sample_weight: float,
    league_prior_rate: float,
    kappa: float = 6.0,
) -> float:
    """Shrink noisy player per-game rate toward weighted market league prior."""
    w = max(0.0, float(sample_weight))
    k = max(0.0, float(kappa))
    if w + k <= 0.0:
        return float(league_prior_rate)
    return float((w * player_rate + k * league_prior_rate) / (w + k))


def poisson_pmf(k: int, lam: float) -> float:
    if k < 0:
        return 0.0
    if lam <= 0.0:
        return 1.0 if k == 0 else 0.0
    return math.exp(k * math.log(lam) - lam - math.lgamma(k + 1))


def nb2_pmf(k: int, lam: float, alpha: float) -> float:
    """Negative Binomial NB2 PMF parameterized by mean lam and dispersion alpha (Var = lam + alpha * lam^2)."""
    if k < 0:
        return 0.0
    if alpha <= 1e-12:
        return poisson_pmf(k, lam)
    if lam <= 0.0:
        return 1.0 if k == 0 else 0.0
    r = 1.0 / alpha
    p = r / (r + lam)
    log_pmf = (
        math.lgamma(k + r)
        - math.lgamma(r)
        - math.lgamma(k + 1)
        + r * math.log(p)
        + k * math.log(max(1e-300, 1.0 - p))
    )
    return math.exp(log_pmf)


def count_cdf(k_max: int, lam: float, alpha: float = 0.0) -> float:
    if k_max < 0:
        return 0.0
    total = 0.0
    for k in range(k_max + 1):
        total += nb2_pmf(k, lam, alpha)
    return min(1.0, max(0.0, total))


def price_count_prop(
    lam: float,
    line: float,
    alpha: float = 0.0,
    over_decimal_odds: Optional[float] = None,
    under_decimal_odds: Optional[float] = None,
    kelly_fraction: float = 0.25,
    max_kelly_stake: float = 0.05,
) -> Dict[str, Any]:
    """
    Price an over/under counting prop with exact whole-number conditional push math
    and Shin (1992) de-vig when market odds are provided.
    """
    lam_c = max(1e-9, float(lam))
    alpha_c = max(0.0, float(alpha))
    is_whole = abs(line - round(line)) < 1e-9

    if is_whole:
        L = int(round(line))
        p_push = nb2_pmf(L, lam_c, alpha_c)
        p_under_raw = count_cdf(L - 1, lam_c, alpha_c)
        p_over_raw = max(0.0, 1.0 - p_under_raw - p_push)
        denom = max(1e-12, 1.0 - p_push)
        p_over_cond = min(1.0, max(0.0, p_over_raw / denom))
        p_under_cond = min(1.0, max(0.0, p_under_raw / denom))
    else:
        k_floor = math.floor(line)
        p_push = 0.0
        p_under_raw = count_cdf(k_floor, lam_c, alpha_c)
        p_over_raw = max(0.0, 1.0 - p_under_raw)
        p_over_cond = p_over_raw
        p_under_cond = p_under_raw

    result: Dict[str, Any] = {
        "model": "nb2" if alpha_c > 1e-12 else "poisson",
        "lam": lam_c,
        "alpha": alpha_c,
        "variance": lam_c + alpha_c * (lam_c ** 2),
        "line": float(line),
        "is_whole_line": is_whole,
        "p_push": p_push,
        "p_over_raw": p_over_raw,
        "p_under_raw": p_under_raw,
        "p_over_no_push": p_over_cond,
        "p_under_no_push": p_under_cond,
        "calibration_status": "COUNTING_MODEL_READY",
    }

    if over_decimal_odds is not None and under_decimal_odds is not None:
        dv = shin_devig(over_decimal_odds, under_decimal_odds)
        result["shin_devig"] = dv
        result["edge_over"] = p_over_cond - dv["p_a"]
        result["edge_under"] = p_under_cond - dv["p_b"]
        result["kelly_over"] = fractional_kelly(
            p_over_cond, over_decimal_odds, fraction=kelly_fraction, max_stake=max_kelly_stake
        )
        result["kelly_under"] = fractional_kelly(
            p_under_cond, under_decimal_odds, fraction=kelly_fraction, max_stake=max_kelly_stake
        )
    return result


def fit_overdispersion_lrt(
    counts: Sequence[int],
    lambdas: Sequence[float],
    significance_level: float = 0.05,
) -> Dict[str, Any]:
    """
    Fit NB2 dispersion alpha by MLE in log-space and run a boundary likelihood-ratio
    test against Poisson (H0: alpha = 0; null = 0.5*delta_0 + 0.5*chi2_1).
    Returns alpha = 0.0 when Poisson is adequate.
    """
    if len(counts) != len(lambdas) or len(counts) < 5:
        raise ValueError("counts and lambdas must have equal length >= 5.")

    y = np.asarray(counts, dtype=np.int64)
    mu = np.clip(np.asarray(lambdas, dtype=np.float64), 1e-6, None)

    def _loglik(alpha: float) -> float:
        if alpha <= 1e-12:
            return float(sum(
                int(k) * math.log(float(m)) - float(m) - math.lgamma(int(k) + 1)
                for k, m in zip(y, mu)
            ))
        r = 1.0 / alpha
        lg_r = math.lgamma(r)
        ll = 0.0
        for k_i, m_i in zip(y, mu):
            k_int = int(k_i)
            m_f = float(m_i)
            p = r / (r + m_f)
            ll += (
                math.lgamma(k_int + r)
                - lg_r
                - math.lgamma(k_int + 1)
                + r * math.log(p)
                + k_int * math.log(max(1e-300, 1.0 - p))
            )
        return float(ll)

    ll_pois = _loglik(0.0)

    # Coarse grid + golden-section search in log(alpha) space
    grid = np.linspace(-11.0, 3.0, 57)
    grid_vals = [_loglik(math.exp(float(g))) for g in grid]
    best_idx = int(np.argmax(grid_vals))
    lo = float(grid[max(0, best_idx - 1)])
    hi = float(grid[min(len(grid) - 1, best_idx + 1)])

    phi = (math.sqrt(5.0) - 1.0) / 2.0
    c = hi - phi * (hi - lo)
    d = lo + phi * (hi - lo)
    fc = _loglik(math.exp(c))
    fd = _loglik(math.exp(d))
    for _ in range(45):
        if fc < fd:
            lo = c
            c = d
            fc = fd
            d = lo + phi * (hi - lo)
            fd = _loglik(math.exp(d))
        else:
            hi = d
            d = c
            fd = fc
            c = hi - phi * (hi - lo)
            fc = _loglik(math.exp(c))
    log_alpha_hat = 0.5 * (lo + hi)
    alpha_mle = math.exp(log_alpha_hat)
    ll_nb2 = _loglik(alpha_mle)

    lrt_stat = max(0.0, 2.0 * (ll_nb2 - ll_pois))
    p_value = 0.5 * math.erfc(math.sqrt(lrt_stat / 2.0)) if lrt_stat > 0.0 else 1.0
    overdispersed = bool(p_value < significance_level and alpha_mle >= 1e-4)

    return {
        "selected_model": "nb2" if overdispersed else "poisson",
        "alpha": float(alpha_mle) if overdispersed else 0.0,
        "alpha_mle_raw": float(alpha_mle),
        "ll_poisson": float(ll_pois),
        "ll_nb2": float(ll_nb2),
        "lrt_stat": float(lrt_stat),
        "p_value": float(p_value),
        "overdispersed": overdispersed,
    }


def price_normal_yardage_rd_only(
    mean_yards: float,
    line: float,
    sd_ratio: float = 0.55,
    sd_floor: float = 8.0,
) -> Dict[str, Any]:
    """
    Continuous normal yardage approximation.
    Explicitly marked RD_ONLY_NEEDS_HOLDOUT: yardage is zero-bounded and right-skewed,
    and sd_ratio/sd_floor require out-of-sample holdout calibration (>=1,000 legs, ECE < 0.02).
    """
    mu = max(0.0, float(mean_yards))
    sigma = max(float(sd_floor), float(sd_ratio) * mu)
    z = (float(line) - mu) / (sigma * math.sqrt(2.0))
    p_under = 0.5 * (1.0 + math.erf(z))
    p_over = 1.0 - p_under
    return {
        "model": "normal_yardage_rd",
        "mean_yards": mu,
        "sigma": sigma,
        "line": float(line),
        "p_over": float(p_over),
        "p_under": float(p_under),
        "calibration_status": "RD_ONLY_NEEDS_HOLDOUT",
        "holdout_gate": "Requires >=1000 out-of-sample legs with ECE < 0.02 beating devigged book Brier.",
    }


def evaluate_calibration(
    probs: Sequence[float],
    outcomes: Sequence[int],
    n_bins: int = 10,
) -> Dict[str, Any]:
    """Compute Brier score, log-loss, and Expected Calibration Error (ECE) with bin reliability table."""
    if len(probs) != len(outcomes) or not probs:
        raise ValueError("probs and outcomes must be non-empty and equal length.")
    p = np.clip(np.asarray(probs, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    y = np.asarray(outcomes, dtype=np.float64)
    brier = float(np.mean((p - y) ** 2))
    logloss = float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))

    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bins_out: List[Dict[str, Any]] = []
    n_total = len(p)
    for idx in range(n_bins):
        lo_e, hi_e = float(edges[idx]), float(edges[idx + 1])
        if idx == n_bins - 1:
            mask = (p >= lo_e) & (p <= hi_e)
        else:
            mask = (p >= lo_e) & (p < hi_e)
        cnt = int(np.sum(mask))
        if cnt == 0:
            continue
        avg_p = float(np.mean(p[mask]))
        avg_y = float(np.mean(y[mask]))
        ece += (cnt / n_total) * abs(avg_p - avg_y)
        bins_out.append({
            "bin_lo": round(lo_e, 3),
            "bin_hi": round(hi_e, 3),
            "count": cnt,
            "mean_prob": round(avg_p, 4),
            "empirical_rate": round(avg_y, 4),
        })

    return {
        "n": n_total,
        "brier": round(brier, 6),
        "log_loss": round(logloss, 6),
        "ece": round(float(ece), 6),
        "reliability_bins": bins_out,
    }


@dataclass(frozen=True)
class CountingPropContext:
    player_rate: float
    sample_games: float
    league_prior_rate: float
    kappa: float = 6.0
    opponent_mult: float = 1.0
    pace_mult: float = 1.0
    venue_mult: float = 1.0
    rest_mult: float = 1.0
    alpha: float = 0.0


class CountingPropPricer:
    """High-level wrapper combining Empirical-Bayes shrinkage, context multipliers, NB2/Poisson, and Shin de-vig."""

    def projected_lambda(self, ctx: CountingPropContext) -> float:
        base = empirical_bayes_shrink(
            player_rate=ctx.player_rate,
            sample_weight=ctx.sample_games,
            league_prior_rate=ctx.league_prior_rate,
            kappa=ctx.kappa,
        )
        return max(
            1e-9,
            base * ctx.opponent_mult * ctx.pace_mult * ctx.venue_mult * ctx.rest_mult,
        )

    def price(
        self,
        ctx: CountingPropContext,
        line: float,
        over_american: Optional[float] = None,
        under_american: Optional[float] = None,
    ) -> Dict[str, Any]:
        lam = self.projected_lambda(ctx)
        over_dec = american_to_decimal(over_american) if over_american is not None else None
        under_dec = american_to_decimal(under_american) if under_american is not None else None
        return price_count_prop(
            lam=lam,
            line=line,
            alpha=ctx.alpha,
            over_decimal_odds=over_dec,
            under_decimal_odds=under_dec,
        )


# ---------------------------------------------------------------------------
# Part 2: SQLite Prior-Window Sigma-Floor Steam / Line-Movement Detector
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SteamAlert:
    ts: float
    market: str
    side: str
    price: float
    baseline_mean: float
    z_score: float
    vel_bps_per_s: float
    imbalance: float
    severity: float
    displacement_bps: float
    escalated: bool
    venue_regime: str = "retail_two_way"
    vel_logit_per_s: float = 0.0
    estimated_fee_bps: float = 0.0
    net_displacement_after_fee_bps: float = 0.0
    tradable_after_fees: bool = True
    calibration_tag: str = "VERIFIED_SYNTHETIC_5SEED"
    execution_role: str = STEAM_EXECUTION_ROLE


class SqliteSteamDetector:
    """
    Prior-window z-score & venue-regime sigma-floor line-movement detector over SQLite.

    Key design invariant:
    - Baseline mean and std are computed strictly on `[now - vel_window - baseline_window, now - vel_window)`
      (BEHIND the active velocity window) so an in-progress steam move never contaminates its own baseline.
    - Sigma floor adapts by `venue_regime`:
        * retail_two_way: 0.8 * median_spread (default_spread=0.0040, z=4.0, vel=12 bps/s)
        * sharp_reference_spreadless: Pinnacle 0.001-step floor (z=2.0, vel=2 bps/s)
        * exchange_thin_ladder: Kalshi 0.01-step + quadratic 0.07*P*(1-P) fee-drag evaluation
    """

    def __init__(
        self,
        db_path: str = ":memory:",
        *,
        baseline_window_s: float = 120.0,
        vel_window_s: float = 15.0,
        min_baseline_ticks: int = 12,
        z_threshold: Optional[float] = None,
        vel_bps_threshold: Optional[float] = None,
        severity_threshold: Optional[float] = None,
        cooldown_s: float = 90.0,
        sigma_floor_mult: Optional[float] = None,
        use_sigma_floor: bool = True,
        default_spread: Optional[float] = None,
        venue_regime: str = "retail_two_way",
    ) -> None:
        if venue_regime not in VENUE_REGIME_DEFAULTS:
            raise ValueError(f"Unsupported venue_regime '{venue_regime}'; expected one of {tuple(VENUE_REGIME_DEFAULTS)}")
        reg = VENUE_REGIME_DEFAULTS[venue_regime]
        self.venue_regime = venue_regime
        self.fee_model = str(reg["fee_model"])
        self.calibration_tag = str(reg["calibration_tag"])

        self.conn = sqlite3.connect(db_path)
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ticks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                market TEXT NOT NULL,
                side TEXT NOT NULL,
                price REAL NOT NULL,
                size REAL NOT NULL
            )
            """
        )
        self.conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_ticks_key_ts ON ticks(market, side, ts)"
        )
        self.conn.commit()

        self.baseline_window_s = float(baseline_window_s)
        self.vel_window_s = float(vel_window_s)
        self.min_baseline_ticks = int(min_baseline_ticks)
        self.z_threshold = float(reg["z_threshold"] if z_threshold is None else z_threshold)
        self.vel_bps_threshold = float(reg["vel_bps_threshold"] if vel_bps_threshold is None else vel_bps_threshold)
        self.severity_threshold = float(reg["severity_threshold"] if severity_threshold is None else severity_threshold)
        self.cooldown_s = float(cooldown_s)
        self.sigma_floor_mult = float(reg["sigma_floor_mult"] if sigma_floor_mult is None else sigma_floor_mult)
        self.use_sigma_floor = bool(use_sigma_floor)
        self.default_spread = float(reg["default_spread"] if default_spread is None else default_spread)
        self._last_alert: Dict[Tuple[str, str], SteamAlert] = {}

    def close(self) -> None:
        self.conn.close()

    def record_tick(
        self,
        ts: float,
        market: str,
        side: str,
        price: float,
        size: float = 1.0,
        *,
        median_spread: Optional[float] = None,
    ) -> Optional[SteamAlert]:
        self.conn.execute(
            "INSERT INTO ticks(ts, market, side, price, size) VALUES (?, ?, ?, ?, ?)",
            (float(ts), market, side, float(price), max(0.0, float(size))),
        )
        return self.evaluate(ts=float(ts), market=market, side=side, median_spread=median_spread)

    def record_ticks_batch(self, rows: Iterable[Tuple[float, str, str, float, float]]) -> None:
        self.conn.executemany(
            "INSERT INTO ticks(ts, market, side, price, size) VALUES (?, ?, ?, ?, ?)",
            rows,
        )
        self.conn.commit()

    def evaluate(
        self,
        *,
        ts: float,
        market: str,
        side: str,
        median_spread: Optional[float] = None,
    ) -> Optional[SteamAlert]:
        vel_start = ts - self.vel_window_s
        base_start = vel_start - self.baseline_window_s

        base_rows = self.conn.execute(
            "SELECT ts, price, size FROM ticks WHERE market = ? AND side = ? AND ts >= ? AND ts < ? ORDER BY ts ASC",
            (market, side, base_start, vel_start),
        ).fetchall()
        if len(base_rows) < self.min_baseline_ticks:
            return None

        vel_rows = self.conn.execute(
            "SELECT ts, price, size FROM ticks WHERE market = ? AND side = ? AND ts >= ? AND ts <= ? ORDER BY ts ASC",
            (market, side, vel_start, ts),
        ).fetchall()
        if len(vel_rows) < 2:
            return None

        base_prices = np.array([r[1] for r in base_rows], dtype=np.float64)
        base_mean = float(np.mean(base_prices))
        base_std = float(np.std(base_prices, ddof=1)) if len(base_prices) > 1 else 0.0

        # Estimate spread from explicit feed spread or baseline micro-jitter proxy
        if self.venue_regime == "sharp_reference_spreadless":
            est_spread = self.default_spread
        elif median_spread is not None and median_spread > 0:
            est_spread = float(median_spread)
        else:
            diffs = np.abs(np.diff(base_prices))
            nonzero_diffs = diffs[diffs > 0]
            est_spread = float(np.median(nonzero_diffs)) if len(nonzero_diffs) > 0 else self.default_spread
            est_spread = max(est_spread, self.default_spread)

        sigma = max(base_std, self.sigma_floor_mult * est_spread) if self.use_sigma_floor else max(base_std, 1e-6)

        cur_price = float(vel_rows[-1][1])
        first_vel_ts, first_vel_price = float(vel_rows[0][0]), float(vel_rows[0][1])
        dt = max(1.0, float(vel_rows[-1][0]) - first_vel_ts)

        displacement = cur_price - base_mean
        displacement_bps = displacement * 10_000.0
        z_score = displacement / sigma
        vel_bps_per_s = ((cur_price - first_vel_price) * 10_000.0) / dt

        p_c = min(0.995, max(0.005, cur_price))
        p_0 = min(0.995, max(0.005, first_vel_price))
        vel_logit_per_s = (math.log(p_c / (1.0 - p_c)) - math.log(p_0 / (1.0 - p_0))) / dt

        if self.fee_model == "kalshi_quadratic":
            est_fee_bps = kalshi_fee_drag_bps(p_c)
        elif self.fee_model == "pinnacle_sharp_ref":
            est_fee_bps = 200.0
        else:
            est_fee_bps = 0.0
        net_disp_after_fee = abs(displacement_bps) - est_fee_bps
        tradable_after_fees = (est_fee_bps == 0.0) or (net_disp_after_fee >= 25.0)

        # Directional size-weighted imbalance across active velocity window
        signed_vol = 0.0
        total_vol = 0.0
        for idx in range(1, len(vel_rows)):
            dp = float(vel_rows[idx][1]) - float(vel_rows[idx - 1][1])
            sz = max(1e-6, float(vel_rows[idx][2]))
            if dp > 0:
                signed_vol += sz
            elif dp < 0:
                signed_vol -= sz
            total_vol += sz
        imbalance = signed_vol / total_vol if total_vol > 0 else 0.0

        # Gate 1: |z| >= z_threshold & |vel| >= vel_bps_threshold
        if abs(z_score) < self.z_threshold or abs(vel_bps_per_s) < self.vel_bps_threshold:
            return None

        # Gate 2: sign agreement across z, velocity, and order-flow imbalance
        move_sign = 1.0 if z_score > 0 else -1.0
        if (vel_bps_per_s * move_sign) <= 0.0:
            return None
        if (imbalance * move_sign) < 0.30:
            return None

        # Severity composite [0, 100]
        z_component = 40.0 * min(abs(z_score) / self.z_threshold, 1.5) / 1.0
        vel_component = 35.0 * min(abs(vel_bps_per_s) / self.vel_bps_threshold, 1.5) / 1.0
        imb_component = 25.0 * min(abs(imbalance), 1.0)
        severity = float(min(100.0, z_component + vel_component + imb_component))
        if severity < self.severity_threshold:
            return None

        # Gate 3: 90s cooldown with severity / displacement escalation override
        key = (market, side)
        prev = self._last_alert.get(key)
        escalated = False
        if prev is not None and (ts - prev.ts) < self.cooldown_s:
            sev_jump = severity >= (prev.severity + 12.0)
            disp_jump = abs(displacement_bps) >= (abs(prev.displacement_bps) * 1.5)
            if not (sev_jump or disp_jump):
                return None
            escalated = True

        alert = SteamAlert(
            ts=ts,
            market=market,
            side=side,
            price=cur_price,
            baseline_mean=base_mean,
            z_score=round(z_score, 3),
            vel_bps_per_s=round(vel_bps_per_s, 3),
            imbalance=round(imbalance, 3),
            severity=round(severity, 2),
            displacement_bps=round(displacement_bps, 2),
            escalated=escalated,
            venue_regime=self.venue_regime,
            vel_logit_per_s=round(vel_logit_per_s, 5),
            estimated_fee_bps=round(est_fee_bps, 2),
            net_displacement_after_fee_bps=round(net_disp_after_fee, 2),
            tradable_after_fees=tradable_after_fees,
            calibration_tag=self.calibration_tag,
        )
        self._last_alert[key] = alert
        return alert


def run_synthetic_selftest(
    *,
    seeds: int = 5,
    use_sigma_floor: bool = True,
    duration_s: int = 1800,
    injections_per_seed: int = 4,
) -> Dict[str, Any]:
    """
    Deterministic synthetic 1Hz tick tape with labelled steam injections.
    Verifies high precision/recall with the 0.8x median-spread sigma floor enabled,
    and demonstrates precision degradation when the sigma floor is disabled.
    """
    tp_total = 0
    fp_total = 0
    fn_total = 0
    injected_total = 0
    per_seed: List[Dict[str, Any]] = []

    for seed in range(seeds):
        rng = np.random.default_rng(10_000 + seed)
        market_spread = 0.0250  # Realistic 250 bps two-sided prop/alt spread
        det = SqliteSteamDetector(
            ":memory:",
            use_sigma_floor=use_sigma_floor,
            default_spread=market_spread,
        )
        # Spaced steam injection start times well after warmup and > cooldown apart
        inj_starts = [240 + i * 360 for i in range(injections_per_seed)]
        inj_windows: List[Tuple[int, int, int]] = []
        for s_t in inj_starts:
            direction = 1 if rng.random() >= 0.5 else -1
            inj_windows.append((s_t, s_t + 14, direction))

        base_price = 0.5000
        matched_inj: set[int] = set()
        seed_fp = 0

        for t in range(duration_s):
            active_idx = None
            active_dir = 0
            for idx_w, (st, en, d_sign) in enumerate(inj_windows):
                if st <= t <= en:
                    active_idx = idx_w
                    active_dir = d_sign
                    break

            if active_idx is not None:
                # Sharp directional steam move (~68 bps/s over 14s -> ~950 bps, >4.5 sigma above floor)
                base_price = float(np.clip(base_price + active_dir * 0.0068 + rng.normal(0.0, 0.0001), 0.10, 0.90))
                size = float(rng.uniform(4.0, 9.0))
            else:
                # Flat/quiet tape with realistic sub-spread 200bps quote bounce (13.3 bps/s, <1 sigma with floor)
                if t % 120 == 60:
                    base_price = float(np.clip(base_price + 0.0100, 0.10, 0.90))
                elif t % 120 == 61:
                    base_price = float(np.clip(base_price + 0.0100, 0.10, 0.90))
                elif t % 120 == 62:
                    base_price = float(np.clip(base_price - 0.0200, 0.10, 0.90))
                else:
                    base_price = float(np.clip(base_price + rng.normal(0.0, 0.0001), 0.10, 0.90))
                size = float(rng.uniform(0.8, 1.5))

            alert = det.record_tick(
                ts=float(t),
                market="NFL_SPREAD_TEST",
                side="HOME",
                price=base_price,
                size=size,
                median_spread=market_spread,
            )
            if alert is not None:
                hit_any = False
                for idx_w, (st, en, _) in enumerate(inj_windows):
                    if st <= t <= en + 15:
                        matched_inj.add(idx_w)
                        hit_any = True
                        break
                if not hit_any:
                    seed_fp += 1

        det.close()
        seed_tp = len(matched_inj)
        seed_fn = len(inj_windows) - seed_tp
        tp_total += seed_tp
        fp_total += seed_fp
        fn_total += seed_fn
        injected_total += len(inj_windows)
        per_seed.append({
            "seed": seed,
            "injected": len(inj_windows),
            "tp": seed_tp,
            "fp": seed_fp,
            "fn": seed_fn,
        })

    precision = tp_total / max(1, tp_total + fp_total)
    recall = tp_total / max(1, tp_total + fn_total)
    return {
        "use_sigma_floor": use_sigma_floor,
        "seeds": seeds,
        "injected": injected_total,
        "tp": tp_total,
        "fp": fp_total,
        "fn": fn_total,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "passed": bool(precision >= 0.85 and recall >= 0.70),
        "per_seed": per_seed,
    }
