"""
Two-Stage Hurdle Gamma/Lognormal Yardage Pricer & Student-t SGP Copula Auditor.

Closes Blind Spots #3 and #4 surfaced in the 2026-11-27 Deep-Research Audit:
1. Standard Gaussian approximations misprice receiving and rushing yardage props
   because NFL yardage has a non-trivial zero spike (missed targets, early script
   exit, decoy snaps) and strong positive right-tail skewness (one broken tackle or
   explosive catch clears low WR3/WR4 lines like 11.5 yards).
2. Two-Stage Hurdle Gamma / Lognormal decomposes yardage into:
     - Stage 1 (Hurdle): p_active_positive = P(Y > 0)
     - Stage 2 (Positive Tail): Y | (Y > 0) ~ Gamma(k, theta) or Lognormal(mu, sigma)
   plus Rule 87 right-tail single-catch explosive Under trap vetoing.
3. Student-t SGP Copula simulation (vs Gaussian copula and naive independence)
   captures joint tail dependence across extreme game scripts, flags contradictory
   script legs, enforces Rule 80 (indoor dome Alt Total Under >= 50.5 ban), and
   enforces Rule 88 (sportsbook correlation tax <= 18% ceiling).
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
from scipy import stats

from intelligence.markets.nb2_prop_pricing_and_steam_detector import (
    american_to_decimal,
    fractional_kelly,
    shin_devig,
)


@dataclass(frozen=True)
class HurdleYardageSpec:
    """Two-stage zero-inflated hurdle specification for continuous NFL yardage props."""

    player: str
    team: str
    market: str  # "rec_yds" | "rush_yds" | "pass_yds"
    p_active_positive: float  # P(Y > 0) in (0, 1]
    cond_mean: float  # E[Y | Y > 0] > 0
    cond_cv: float  # sigma / mean > 0 for Y | Y > 0
    family: str = "gamma"  # "gamma" | "lognormal"
    avg_yards_per_touch: float = 10.5
    expected_touches_if_active: float = 4.0


def hurdle_spec_from_quantiles(
    player: str,
    team: str,
    market: str,
    q25: float,
    q50: float,
    q75: float,
    *,
    p_active_positive: float = 0.92,
    family: str = "gamma",
    avg_yards_per_touch: float = 10.5,
) -> HurdleYardageSpec:
    """Construct a HurdleYardageSpec from projected Q25/Q50/Q75 quantiles."""
    p_pos = min(1.0, max(0.05, float(p_active_positive)))
    med = max(1.0, float(q50))
    lo = max(0.0, float(q25))
    hi = max(lo + 1.0, float(q75))
    iqr = max(1.0, hi - lo)
    # Normal-equivalent IQR is 1.349 sigma; inflate slightly for conditional Y>0 scale
    sigma_est = max(1.5, iqr / 1.349)
    cond_mean = max(1.5, med / max(0.55, p_pos))
    cond_cv = min(1.60, max(0.20, sigma_est / cond_mean))
    touches = max(1.0, cond_mean / max(3.0, float(avg_yards_per_touch)))
    return HurdleYardageSpec(
        player=player,
        team=team,
        market=market,
        p_active_positive=p_pos,
        cond_mean=round(cond_mean, 4),
        cond_cv=round(cond_cv, 4),
        family=family.lower().strip() if family else "gamma",
        avg_yards_per_touch=float(avg_yards_per_touch),
        expected_touches_if_active=round(touches, 3),
    )


def _positive_tail_cdf_and_skew(
    x: float,
    *,
    cond_mean: float,
    cond_cv: float,
    family: str,
) -> tuple[float, float]:
    """Return (P(Y <= x | Y > 0), right-tail skewness) for Gamma or Lognormal."""
    mu = max(1e-6, float(cond_mean))
    cv = max(0.05, float(cond_cv))
    fam = (family or "gamma").strip().lower()
    if x <= 0.0:
        return 0.0, (2.0 * cv if fam == "gamma" else (cv ** 2 + 3.0) * cv)

    if fam == "lognormal":
        sigma2 = math.log(1.0 + cv * cv)
        sigma = math.sqrt(sigma2)
        mu_ln = math.log(mu) - 0.5 * sigma2
        z_val = (math.log(x) - mu_ln) / max(1e-9, sigma)
        cdf = 0.5 * (1.0 + math.erf(z_val / math.sqrt(2.0)))
        skew = (math.exp(sigma2) + 2.0) * math.sqrt(max(1e-9, math.exp(sigma2) - 1.0))
        return min(1.0, max(0.0, cdf)), float(skew)

    if fam != "gamma":
        raise ValueError(f"Unsupported hurdle yardage family '{family}'; expected 'gamma' or 'lognormal'")

    k_shape = 1.0 / (cv * cv)
    theta_scale = mu * (cv * cv)
    cdf = float(stats.gamma.cdf(x, a=k_shape, scale=theta_scale))
    skew = 2.0 / math.sqrt(k_shape)
    return min(1.0, max(0.0, cdf)), float(skew)


def price_hurdle_yardage_prop(
    spec: HurdleYardageSpec,
    *,
    line: float,
    over_american: float = -110.0,
    under_american: float = -110.0,
    lean: str = "AUTO",
) -> Dict[str, Any]:
    """
    Price an Over/Under continuous yardage prop via Two-Stage Hurdle Gamma/Lognormal,
    apply Shin (1992) two-way de-vig, and enforce Rule 87 low-floor Under trap vetoes.
    """
    p_pos = min(1.0, max(1e-4, float(spec.p_active_positive)))
    p_zero = 1.0 - p_pos
    line_f = max(0.0, float(line))

    if line_f <= 0.0:
        f_pos = 0.0
        _, skewness = _positive_tail_cdf_and_skew(
            1.0, cond_mean=spec.cond_mean, cond_cv=spec.cond_cv, family=spec.family
        )
    else:
        f_pos, skewness = _positive_tail_cdf_and_skew(
            line_f, cond_mean=spec.cond_mean, cond_cv=spec.cond_cv, family=spec.family
        )

    p_under = min(1.0, max(0.0, p_zero + p_pos * f_pos))
    p_over = min(1.0, max(0.0, 1.0 - p_under))

    dec_over = american_to_decimal(float(over_american))
    dec_under = american_to_decimal(float(under_american))
    shin = shin_devig(dec_over, dec_under)
    net_edge_over = p_over - float(shin["p_a"])
    net_edge_under = p_under - float(shin["p_b"])

    lean_norm = str(lean or "AUTO").strip().upper()
    if lean_norm not in ("OVER", "UNDER"):
        lean_norm = "OVER" if net_edge_over >= net_edge_under else "UNDER"

    mkt_lower = str(spec.market or "").strip().lower()
    p_single_catch_clears_line = math.exp(-line_f / max(3.0, float(spec.avg_yards_per_touch)))
    low_floor_under_trap = bool(
        lean_norm == "UNDER"
        and mkt_lower in ("rec_yds", "rush_yds")
        and line_f <= 16.5
        and (p_single_catch_clears_line >= 0.22 or skewness >= 1.5)
    )

    vetoes: List[str] = []
    if low_floor_under_trap:
        vetoes.append("RULE_087_LOW_FLOOR_RIGHT_TAIL_UNDER_TRAP")

    chosen_p = p_over if lean_norm == "OVER" else p_under
    chosen_dec = dec_over if lean_norm == "OVER" else dec_under
    chosen_edge = net_edge_over if lean_norm == "OVER" else net_edge_under
    kelly = (
        0.0
        if low_floor_under_trap or chosen_edge <= 0.0
        else fractional_kelly(chosen_p, chosen_dec, fraction=0.25, max_stake=0.05)
    )

    return {
        "schema": "gse.hurdle_yardage_price.v1",
        "player": spec.player,
        "team": spec.team,
        "market": spec.market,
        "family": spec.family,
        "line": float(line_f),
        "lean": lean_norm,
        "p_zero": round(p_zero, 6),
        "p_active_positive": round(p_pos, 6),
        "f_pos_line": round(f_pos, 6),
        "p_over": round(p_over, 6),
        "p_under": round(p_under, 6),
        "skewness": round(skewness, 4),
        "p_single_catch_clears_line": round(p_single_catch_clears_line, 4),
        "low_floor_under_trap": low_floor_under_trap,
        "vetoes": vetoes,
        "shin_p_over_fair": round(float(shin["p_a"]), 6),
        "shin_p_under_fair": round(float(shin["p_b"]), 6),
        "shin_z": round(float(shin["z"]), 6),
        "net_edge_over": round(net_edge_over, 6),
        "net_edge_under": round(net_edge_under, 6),
        "selected_edge": round(chosen_edge, 6),
        "kelly_fraction": round(float(kelly), 4),
    }


@dataclass(frozen=True)
class SgpLegSpec:
    """Single Same-Game Parlay leg for Student-t vs Gaussian copula audit."""

    leg_id: str
    team: str
    market: str
    side: str  # "OVER" | "UNDER" | "HOME" | "AWAY"
    p_marginal: float
    role_tag: str = ""  # e.g. "qb_pass_over", "wr_rec_over", "rb_rush_over", "dome_alt_total_under"


def _nearest_psd_correlation(mat: np.ndarray, min_eig: float = 1e-4) -> np.ndarray:
    """Project an arbitrary symmetric matrix onto the valid unit-diagonal PSD correlation manifold."""
    sym = 0.5 * (mat + mat.T)
    vals, vecs = np.linalg.eigh(sym)
    vals_clipped = np.maximum(vals, float(min_eig))
    psd = (vecs * vals_clipped) @ vecs.T
    d = np.sqrt(np.maximum(1e-12, np.diag(psd)))
    corr = psd / np.outer(d, d)
    corr = 0.5 * (corr + corr.T)
    np.fill_diagonal(corr, 1.0)
    return corr


def evaluate_sgp_student_t_copula(
    legs: Sequence[SgpLegSpec],
    corr_matrix: Sequence[Sequence[float]],
    *,
    book_american_odds: float,
    df: float = 5.0,
    n_sims: int = 20000,
    seed: int = 20261127,
    max_correlation_tax: float = 0.18,
    environment: str = "outdoor",
    closing_total: float = 44.0,
) -> Dict[str, Any]:
    """
    Price multi-leg SGP joint win probabilities under both Gaussian and Student-t copulas,
    detect contradictory scripts, enforce Rule 80 dome alt-total Under bans, and audit the
    sportsbook's implied correlation tax (Rule 88).
    """
    n_legs = len(legs)
    if n_legs < 2:
        raise ValueError("SGP copula evaluation requires at least 2 legs")

    r_raw = np.asarray(corr_matrix, dtype=np.float64)
    if r_raw.shape != (n_legs, n_legs):
        raise ValueError(f"corr_matrix shape {r_raw.shape} does not match {n_legs} legs")
    r_psd = _nearest_psd_correlation(r_raw, min_eig=1e-4)

    p_marginals = np.array([min(0.995, max(0.005, float(lg.p_marginal))) for lg in legs], dtype=np.float64)
    p_indep = float(np.prod(p_marginals))

    rng = np.random.default_rng(int(seed))
    chol = np.linalg.cholesky(r_psd)
    std_norm = rng.standard_normal((int(n_sims), n_legs))
    z_corr = std_norm @ chol.T

    # Gaussian copula exceedance thresholds (upper tail U > 1 - p_i  <=>  Z > Phi^-1(1 - p_i))
    g_thresh = stats.norm.ppf(1.0 - p_marginals)
    g_hits = np.all(z_corr > g_thresh[None, :], axis=1)
    p_joint_gaussian = float(np.mean(g_hits))

    # Student-t copula with heavy-tail chi2 scaling
    df_f = max(2.1, float(df))
    w_scale = rng.chisquare(df_f, size=int(n_sims)) / df_f
    t_corr = z_corr / np.sqrt(w_scale)[:, None]
    t_thresh = stats.t.ppf(1.0 - p_marginals, df=df_f)
    t_hits = np.all(t_corr > t_thresh[None, :], axis=1)
    p_joint_student_t = float(np.mean(t_hits))

    dec_book = american_to_decimal(float(book_american_odds))
    book_implied_prob = 1.0 / dec_book
    correlation_tax = (book_implied_prob - p_joint_student_t) / max(1e-6, book_implied_prob)
    ev_ratio = (p_joint_student_t * dec_book) - 1.0

    # Script contradiction, tax, and Rule 80 checks
    vetoes: List[str] = []
    contradictions: List[str] = []

    tags_by_team: Dict[str, set[str]] = {}
    for lg in legs:
        tags_by_team.setdefault(str(lg.team).upper(), set()).add(str(lg.role_tag or "").lower())
        if str(lg.role_tag or "").lower() == "dome_alt_total_under" and (
            str(environment).strip().lower() in ("indoor_dome", "dome", "closed")
            and float(closing_total) >= 50.5
        ):
            vetoes.append("RULE_080_DOME_ALT_TOTAL_UNDER_ANCHOR_50_5")

    for tm, tag_set in tags_by_team.items():
        if "rb_rush_over" in tag_set and ("trailing_qb_pass_over" in tag_set or "qb_pass_over" in tag_set):
            contradictions.append(f"{tm}:rb_rush_over_vs_qb_pass_over")

    for i in range(n_legs):
        for j in range(i + 1, n_legs):
            if float(r_psd[i, j]) < -0.25 and legs[i].side.upper() == "OVER" and legs[j].side.upper() == "OVER":
                contradictions.append(f"{legs[i].leg_id}_vs_{legs[j].leg_id}(r={r_psd[i, j]:.2f})")

    if contradictions or correlation_tax > float(max_correlation_tax) or ev_ratio <= 0.02:
        vetoes.append("RULE_088_SGP_SCRIPT_CONTRADICTION_OR_TAX_OVER_18PCT")

    vetoes = list(dict.fromkeys(vetoes))
    approved = len(vetoes) == 0
    kelly = fractional_kelly(p_joint_student_t, dec_book, fraction=0.25, max_stake=0.03) if approved else 0.0

    return {
        "schema": "gse.sgp_student_t_copula.v1",
        "approved": approved,
        "vetoes": vetoes,
        "contradictions": contradictions,
        "legs_count": n_legs,
        "df": df_f,
        "n_sims": int(n_sims),
        "p_indep": round(p_indep, 6),
        "p_joint_gaussian": round(p_joint_gaussian, 6),
        "p_joint_student_t": round(p_joint_student_t, 6),
        "tail_lift_vs_gaussian": round(p_joint_student_t - p_joint_gaussian, 6),
        "book_american_odds": float(book_american_odds),
        "book_implied_prob": round(book_implied_prob, 6),
        "correlation_tax": round(correlation_tax, 6),
        "max_correlation_tax": float(max_correlation_tax),
        "ev_ratio": round(ev_ratio, 6),
        "kelly_fraction": round(float(kelly), 4),
    }


def evaluate_sgp_from_trajectory_worlds(
    legs: Sequence[SgpLegSpec],
    world_outcomes: np.ndarray,
    *,
    book_american_odds: float,
    corr_floor_matrix: Optional[Sequence[Sequence[float]]] = None,
    max_correlation_tax: float = 0.18,
    environment: str = "outdoor",
    closing_total: float = 44.0,
) -> Dict[str, Any]:
    """Price N-leg SGP by counting joint leg occurrences over simulated worlds (US20240202391A1)."""
    n_legs = len(legs)
    if n_legs < 2:
        raise ValueError("Trajectory SGP evaluation requires at least 2 legs")

    arr = np.asarray(world_outcomes, dtype=bool)
    if arr.ndim != 2 or arr.shape[1] != n_legs or arr.shape[0] < 10:
        raise ValueError(f"world_outcomes must have shape (N>=10, {n_legs}), got {arr.shape}")

    n_worlds = int(arr.shape[0])
    joint_hits = np.all(arr, axis=1)
    p_joint = float(np.mean(joint_hits))
    se_joint = math.sqrt(max(1e-12, p_joint * (1.0 - p_joint) / n_worlds))

    emp_marginals = np.mean(arr.astype(np.float64), axis=0)
    p_indep = float(np.prod(np.clip(emp_marginals, 1e-4, 0.999)))

    if corr_floor_matrix is not None:
        r_mat = np.asarray(corr_floor_matrix, dtype=np.float64)
    else:
        arr_f = arr.astype(np.float64)
        std_c = np.std(arr_f, axis=0)
        if np.any(std_c < 1e-9):
            r_mat = np.eye(n_legs, dtype=np.float64)
        else:
            r_mat = np.corrcoef(arr_f, rowvar=False)
            r_mat = np.nan_to_num(r_mat, nan=0.0)
            np.fill_diagonal(r_mat, 1.0)

    copula_floor = evaluate_sgp_student_t_copula(
        legs,
        r_mat,
        book_american_odds=book_american_odds,
        max_correlation_tax=max_correlation_tax,
        environment=environment,
        closing_total=closing_total,
    )

    dec_book = american_to_decimal(float(book_american_odds))
    book_implied_prob = 1.0 / dec_book
    correlation_tax = (book_implied_prob - p_joint) / max(1e-6, book_implied_prob)
    ev_ratio = (p_joint * dec_book) - 1.0

    vetoes: List[str] = list(copula_floor["vetoes"])
    if correlation_tax <= float(max_correlation_tax) and ev_ratio > 0.02 and not copula_floor["contradictions"]:
        vetoes = [v for v in vetoes if v != "RULE_088_SGP_SCRIPT_CONTRADICTION_OR_TAX_OVER_18PCT"]
    if copula_floor["contradictions"] or correlation_tax > float(max_correlation_tax) or ev_ratio <= 0.02:
        if "RULE_088_SGP_SCRIPT_CONTRADICTION_OR_TAX_OVER_18PCT" not in vetoes:
            vetoes.append("RULE_088_SGP_SCRIPT_CONTRADICTION_OR_TAX_OVER_18PCT")

    approved = len(vetoes) == 0
    kelly = fractional_kelly(p_joint, dec_book, fraction=0.25, max_stake=0.03) if approved else 0.0

    return {
        "schema": "gse.sgp_trajectory_pricer.v1",
        "pricing_mechanism": "MONTE_CARLO_TRAJECTORY_JOINT_COUNT_US20240202391A1",
        "approved": approved,
        "vetoes": vetoes,
        "legs_count": n_legs,
        "n_worlds": n_worlds,
        "p_indep": round(p_indep, 6),
        "p_joint_trajectory": round(p_joint, 6),
        "p_joint_se": round(se_joint, 6),
        "tail_lift_vs_indep": round(p_joint - p_indep, 6),
        "book_american_odds": float(book_american_odds),
        "book_implied_prob": round(book_implied_prob, 6),
        "correlation_tax": round(correlation_tax, 6),
        "ev_ratio": round(ev_ratio, 6),
        "kelly_fraction": round(float(kelly), 4),
        "copula_sanity_floor": copula_floor,
    }
