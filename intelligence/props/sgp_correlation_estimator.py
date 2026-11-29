"""
Same-game leg correlation estimator.

WHY THIS EXISTS
---------------
`intelligence/colab/run_monte_carlo.py` prices same-game parlays through a
Gaussian copula, and the copula needs a correlation matrix. Until now that matrix
was hand-set and labelled ILLUSTRATIVE, because nothing in the repo estimated
same-game leg dependence from data. A price calculator whose dependency structure
is invented is not a model of a market.

This script estimates the matrix from real plays. It reads nflverse play-by-play
(CC-BY 4.0, the repo's legal foundation for this class of work), aggregates to
player-game level, and measures the pairwise co-movement of the four legs a real
SGP is built from:

    QB passing yards, QB passing TDs, WR receiving yards, WR anytime TD

WHAT IT MEASURES, AND WHAT IT DOES NOT
--------------------------------------
It measures CO-MOVEMENT BETWEEN TEAMMATES IN THE SAME GAME -- the dependence a
book either ignores or approximates with a linear heuristic when it prices a
same-game parlay.

It does NOT:
* claim these are the correlations a book uses (it publishes none);
* adjust for opponent, weather, or game script (those are separate features);
* treat a correlation as causal. Two legs moving together is a fact about the
  joint distribution, not a mechanism.

A binary leg (anytime TD) is correlated against a continuous leg with the
point-biserial coefficient, which is the Pearson coefficient computed with the
0/1 series left as-is -- stated explicitly because the interpretation differs from
a correlation between two continuous legs.

Usage
-----
    python intelligence/props/sgp_correlation_estimator.py
    python intelligence/props/sgp_correlation_estimator.py --seasons 2024 2025 --min-games 8
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats as sp_stats
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import hyp2f1, ndtr, ndtri

REPO_ROOT = Path(__file__).resolve().parents[2]
PBP_DIR = REPO_ROOT / "data" / "nflverse" / "pbp"
PBP_FALLBACK_DIRS = [
    PBP_DIR,
    PBP_DIR / "w11_w12_live",
    REPO_ROOT / "intelligence" / "coaching" / "data",
    REPO_ROOT / "data" / "nflverse" / "cache_v6_full_deep" / "nflverse_releases",
]
OUT_JSON = REPO_ROOT / "data" / "snapshots" / "sgp_correlations.json"
CALIBRATION_SGP_OUT_JSON = (
    REPO_ROOT / "data" / "calibration" / "wiring_order_v2_sgp_bca_correlations_2026_11_29.json"
)

#: The four legs of the sample parlay, in the order the Monte Carlo runner uses.
LEG_NAMES = ["qb_pass_yards", "qb_pass_tds", "wr_rec_yards", "wr_anytime_td"]
DEFAULT_BCA_REPLICATIONS = 8000


@dataclass
class CorrelationReport:
    seasons: List[int]
    n_games: int
    n_team_games: int
    min_games: int
    leg_names: List[str]
    matrix: List[List[float]]
    pair_samples: Dict[str, int]
    notes: List[str]
    #: Own-team legs against the opposing team's legs. Empty when no cross pairs
    #: could be formed. Same leg order as `matrix`.
    cross_matrix: List[List[float]] = field(default_factory=list)
    cross_samples: Dict[str, int] = field(default_factory=dict)
    #: 8x8 joint matrix across both teams ([own x4, opp x4]) and its smallest
    #: eigenvalue. Empty when no cross pairs could be formed.
    joint_matrix: List[List[float]] = field(default_factory=list)
    joint_min_eigenvalue: Optional[float] = None
    #: Wiring Order V2 Amendment Item M: CASI Ch. 11 B=8000 BCa interval for
    #: lambda_max(Sigma_SGP), Jackknife-After-Bootstrap SE error, and empirical
    #: influence top-3 games (CASI Ch. 10.3 & 10.5).
    bca_eigenvalue_band: Dict[str, Any] = field(default_factory=dict)
    #: Posterior (CASI Ch. 3.1 Hotelling-Jeffreys) + BCa intervals for every leg pair.
    posterior_correlation_intervals: Dict[str, Dict[str, float]] = field(default_factory=dict)
    #: Standing CASI Ch. 3.1 numerical anchor check (r_hat=0.498, n=22 -> [0.093, 0.750]).
    casi_ch3_anchor_check: Dict[str, Any] = field(default_factory=dict)
    #: Delivery 23 #2: Nelsen (2006) Kendall tau inversion, (tau, rho) consistency band,
    #: Gumbel/Clayton/Example-5.23 tail dependence, and Gaussian tail-independence warning.
    nelsen_tau_inversion_and_tail_dependence: Dict[str, Any] = field(default_factory=dict)
    #: Delivery 23 #2: Nelsen Sec. 2.10, 3.5 & Kimberling Thm 4.6.2 multi-leg compatibility gate.
    nelsen_multileg_compatibility_gate: Dict[str, Any] = field(default_factory=dict)
    refit_cadence: str = "weekly_post_mnf_settlement"


def jeffreys_correlation_posterior_interval(
    r_hat: float,
    n: int,
    level: float = 0.95,
    grid_size: int = 20001,
) -> Dict[str, float]:
    """
    Exact objective-Bayes posterior interval for Pearson correlation rho under
    Hotelling's (1953) exact bivariate-normal sampling density paired with
    Jeffreys' prior pi^J(rho) = 1 / (1 - rho^2) (Efron & Hastie CASI Ch. 3.1,
    Eqs. 3.9-3.11; reproduces r_hat=0.498, n=22 -> [0.093, 0.750]).
    """
    if not np.isfinite(r_hat) or n < 4:
        return {"low": float("nan"), "high": float("nan"), "median": float("nan")}
    r_clamped = float(np.clip(r_hat, -0.9995, 0.9995))
    alpha_tail = (1.0 - level) / 2.0
    if n > 400:
        # Asymptotically exact Fisher-z with Jeffreys O(1/n) correction for large n
        z = np.arctanh(r_clamped) + r_clamped / (2.0 * max(1.0, n - 1.0))
        se = 1.0 / np.sqrt(max(1.0, n - 3.0))
        z_crit = float(ndtri(1.0 - alpha_tail))
        return {
            "low": float(np.tanh(z - z_crit * se)),
            "high": float(np.tanh(z + z_crit * se)),
            "median": float(np.tanh(z)),
        }
    rhos = np.linspace(-0.9995, 0.9995, grid_size)
    log_one_minus_rho2 = np.log1p(-rhos * rhos)
    log_one_minus_rhor = np.log1p(-rhos * r_clamped)
    hg = hyp2f1(0.5, 0.5, n - 0.5, 0.5 * (1.0 + rhos * r_clamped))
    log_lik = 0.5 * (n - 1.0) * log_one_minus_rho2 - (n - 1.5) * log_one_minus_rhor + np.log(np.maximum(hg, 1e-300))
    # Jeffreys prior pi(rho) = (1 - rho^2)^(-1) -> log_prior = -log(1 - rho^2)
    log_post = log_lik - log_one_minus_rho2
    post = np.exp(log_post - np.max(log_post))
    # Trapezoidal integration on uniform grid
    weights = post.copy()
    weights[0] *= 0.5
    weights[-1] *= 0.5
    cdf = np.cumsum(weights)
    cdf /= cdf[-1]
    low = float(np.interp(alpha_tail, cdf, rhos))
    med = float(np.interp(0.5, cdf, rhos))
    high = float(np.interp(1.0 - alpha_tail, cdf, rhos))
    return {"low": low, "high": high, "median": med}


def _bca_from_boot_and_jackknife(
    theta_hat: float,
    boot_draws: np.ndarray,
    loo_estimates: np.ndarray,
    alphas: Tuple[float, ...] = (0.025, 0.05, 0.90, 0.95, 0.975),
) -> Dict[str, Any]:
    """
    CASI Ch. 11 (Eqs. 11.29-11.33) Bias-Corrected and Accelerated (BCa) intervals.
    """
    b_count = len(boot_draws)
    prop_less = float(np.mean(boot_draws < theta_hat))
    prop_clamped = float(np.clip(prop_less, 0.5 / b_count, 1.0 - 0.5 / b_count))
    z0 = float(ndtri(prop_clamped))

    theta_dot = float(np.mean(loo_estimates))
    diffs = theta_dot - loo_estimates
    denom_sq = float(np.sum(diffs * diffs))
    if denom_sq > 1e-24:
        accel = float(np.sum(diffs ** 3) / (6.0 * (denom_sq ** 1.5)))
    else:
        accel = 0.0

    # Clamp acceleration so 1 - a*(z0 + z_alpha) stays strictly positive on finite toy samples
    accel = float(np.clip(accel, -0.25, 0.25))
    sorted_boot = np.sort(boot_draws)

    quantiles: Dict[str, float] = {}
    for alpha in alphas:
        z_a = float(ndtri(alpha))
        denom = 1.0 - accel * (z0 + z_a)
        adj_p = float(ndtr(z0 + (z0 + z_a) / denom)) if abs(denom) > 1e-9 else alpha
        adj_p = float(np.clip(adj_p, 0.0, 1.0))
        quantiles[f"q_{alpha:.3f}"] = float(np.quantile(sorted_boot, adj_p))

    return {
        "z0_bias_correction": round(z0, 6),
        "a_jackknife_acceleration": round(accel, 6),
        "quantiles": quantiles,
    }


def _batch_corr_matrices_from_3d(X_batch: np.ndarray) -> np.ndarray:
    """Vectorized correlation matrices over shape (batch, N, d) -> (batch, d, d)."""
    k = X_batch.shape[2]
    centered = X_batch - np.mean(X_batch, axis=1, keepdims=True)
    cov = np.einsum("bni,bnj->bij", centered, centered)
    diag = np.maximum(np.diagonal(cov, axis1=1, axis2=2), 0.0)
    sd = np.sqrt(diag)
    denom = sd[:, :, None] * sd[:, None, :]
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = np.where(denom > 1e-15, cov / denom, 0.0)
    corr = np.nan_to_num(corr, nan=0.0, posinf=0.0, neginf=0.0)
    eye_idx = np.arange(k)
    corr[:, eye_idx, eye_idx] = 1.0
    return corr


def _loo_corr_matrices(X: np.ndarray) -> np.ndarray:
    """Exact O(N d^2) leave-one-out correlation matrices for X of shape (N, d)."""
    n_obs, d_dim = X.shape
    s1 = np.sum(X, axis=0)
    s2 = X.T @ X
    s1_loo = s1[None, :] - X  # (N, d)
    outer_each = X[:, :, None] * X[:, None, :]  # (N, d, d)
    s2_loo = s2[None, :, :] - outer_each
    cov_num = s2_loo - (s1_loo[:, :, None] * s1_loo[:, None, :]) / float(max(1, n_obs - 1))
    diag = np.maximum(np.diagonal(cov_num, axis1=1, axis2=2), 0.0)
    sd = np.sqrt(diag)
    denom = sd[:, :, None] * sd[:, None, :]
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = np.where(denom > 1e-15, cov_num / denom, 0.0)
    corr = np.nan_to_num(corr, nan=0.0, posinf=0.0, neginf=0.0)
    eye_idx = np.arange(d_dim)
    corr[:, eye_idx, eye_idx] = 1.0
    return corr


def compute_sgp_bca_and_posterior_diagnostics(
    X_same_side: np.ndarray,
    row_labels: List[str],
    leg_names: List[str],
    X_joint: Optional[np.ndarray] = None,
    n_bootstrap: int = DEFAULT_BCA_REPLICATIONS,
    seed: int = 20261129,
) -> Tuple[Dict[str, Any], Dict[str, Dict[str, float]], Dict[str, Any]]:
    """
    Computes:
      1. CASI Ch. 11 B=8,000 BCa bootstrap interval (`bca_eigenvalue_band`) for
         lambda_max(Sigma_SGP), infinitesimal/leave-one-out jackknife SE (`ij_se`),
         Jackknife-After-Bootstrap SE relative error (`se_relative_error`), and
         top-3 empirical influence games (`influence_top3_games`, CASI Ch. 10.5).
      2. Pairwise posterior (Hotelling-Jeffreys) + BCa correlation intervals.
      3. CASI Ch. 3.1 anchor verification (r_hat=0.498, n=22 -> [0.093, 0.750]).
    """
    anchor = jeffreys_correlation_posterior_interval(0.498, 22, level=0.95)
    anchor_check = {
        "r_hat": 0.498,
        "n": 22,
        "jeffreys_ci95": [round(anchor["low"], 3), round(anchor["high"], 3)],
        "expected_casi_ch3_1_ci95": [0.093, 0.750],
        "anchor_verified": abs(anchor["low"] - 0.093) <= 0.003 and abs(anchor["high"] - 0.750) <= 0.003,
    }

    n_obs, k_legs = X_same_side.shape
    if n_obs < 4:
        return {}, {}, anchor_check

    # Point estimate
    base_corr = _batch_corr_matrices_from_3d(X_same_side[None, :, :])[0]
    ev_hat = float(np.linalg.eigvalsh(base_corr)[-1])

    # Exact leave-one-out jackknife
    loo_corrs = _loo_corr_matrices(X_same_side)  # (N, k, k)
    loo_max_ev = np.linalg.eigvalsh(loo_corrs)[:, -1]  # (N,)
    ev_loo_mean = float(np.mean(loo_max_ev))
    # Empirical influence values U_i = (N - 1) * (theta_(.) - theta_(-i)) (CASI Eq. 10.40)
    u_inf = (n_obs - 1.0) * (ev_loo_mean - loo_max_ev)
    ij_se = float(np.sqrt(np.sum((ev_loo_mean - loo_max_ev) ** 2) * (n_obs - 1.0) / n_obs))
    u_sq = u_inf ** 2
    u_sq_total = float(np.sum(u_sq)) if float(np.sum(u_sq)) > 0.0 else 1.0
    top3_idx = np.argsort(-u_sq)[: min(3, n_obs)]
    top3_share = float(np.sum(u_sq[top3_idx]) / u_sq_total)
    influence_top3_games = [
        {
            "row_id": str(row_labels[int(idx)]),
            "empirical_influence": round(float(u_inf[int(idx)]), 6),
            "se_variance_share": round(float(u_sq[int(idx)] / u_sq_total), 6),
        }
        for idx in top3_idx
    ]

    # Vectorized B=8,000 bootstrap in chunks of 1,000
    rng = np.random.default_rng(seed)
    boot_max_ev = np.empty(n_bootstrap, dtype=np.float64)
    boot_corrs = np.empty((n_bootstrap, k_legs, k_legs), dtype=np.float64)
    present_mask = np.zeros((n_bootstrap, n_obs), dtype=bool)
    chunk_size = 1000
    for start in range(0, n_bootstrap, chunk_size):
        end = min(start + chunk_size, n_bootstrap)
        b_len = end - start
        idx = rng.integers(0, n_obs, size=(b_len, n_obs))
        rows_grid = np.arange(b_len)[:, None]
        present_mask[start:end][rows_grid, idx] = True
        c_mat = _batch_corr_matrices_from_3d(X_same_side[idx])
        boot_corrs[start:end] = c_mat
        boot_max_ev[start:end] = np.linalg.eigvalsh(c_mat)[:, -1]

    boot_se = float(np.std(boot_max_ev, ddof=1))
    # Exact Jackknife-After-Bootstrap (Efron 1992 Eq. 2.14 / CASI Ch. 10.3 & Ch. 17):
    # subtract finite-B Monte Carlo omission noise so large-N datasets do not inflate JAB by sqrt(N/B).
    jab_ses = np.empty(n_obs, dtype=np.float64)
    omitted_counts = np.empty(n_obs, dtype=np.float64)
    for i_obs in range(n_obs):
        omitted_draws = boot_max_ev[~present_mask[:, i_obs]]
        omitted_counts[i_obs] = max(2.0, float(len(omitted_draws)))
        jab_ses[i_obs] = float(np.std(omitted_draws, ddof=1)) if len(omitted_draws) >= 2 else boot_se
    jab_mean = float(np.mean(jab_ses))
    raw_jab_var = float(((n_obs - 1.0) / n_obs) * np.sum((jab_ses - jab_mean) ** 2))
    centered_boot = boot_max_ev - float(np.mean(boot_max_ev))
    mu4 = float(np.mean(centered_boot ** 4))
    sigma2 = max(1e-24, boot_se ** 2)
    sd_unit_var = max(0.0, (mu4 - sigma2 ** 2) / (4.0 * sigma2))
    mc_omission_bias = float(((n_obs - 1.0) / n_obs) * sd_unit_var * np.sum(1.0 / omitted_counts - 1.0 / n_bootstrap))
    mc_floor_var = sd_unit_var / float(n_bootstrap)
    se_jab = float(np.sqrt(max(mc_floor_var, raw_jab_var - mc_omission_bias + mc_floor_var)))
    se_rel_err = float(se_jab / boot_se) if boot_se > 1e-12 else 0.0

    bca_ev = _bca_from_boot_and_jackknife(
        theta_hat=ev_hat,
        boot_draws=boot_max_ev,
        loo_estimates=loo_max_ev,
        alphas=(0.025, 0.050, 0.950, 0.975),
    )

    joint_bca_summary: Optional[Dict[str, Any]] = None
    if X_joint is not None and len(X_joint) >= 4:
        n_j = len(X_joint)
        j_base = _batch_corr_matrices_from_3d(X_joint[None, :, :])[0]
        j_ev_hat = float(np.linalg.eigvalsh(j_base)[-1])
        j_loo = np.linalg.eigvalsh(_loo_corr_matrices(X_joint))[:, -1]
        j_boot = np.empty(n_bootstrap, dtype=np.float64)
        for start in range(0, n_bootstrap, chunk_size):
            end = min(start + chunk_size, n_bootstrap)
            idx_j = rng.integers(0, n_j, size=(end - start, n_j))
            j_boot[start:end] = np.linalg.eigvalsh(_batch_corr_matrices_from_3d(X_joint[idx_j]))[:, -1]
        j_bca = _bca_from_boot_and_jackknife(
            theta_hat=j_ev_hat,
            boot_draws=j_boot,
            loo_estimates=j_loo,
            alphas=(0.025, 0.050, 0.950, 0.975),
        )
        joint_bca_summary = {
            "max_eigenvalue_hat": round(j_ev_hat, 6),
            "z0_bias_correction": j_bca["z0_bias_correction"],
            "a_jackknife_acceleration": j_bca["a_jackknife_acceleration"],
            "ci95_low": round(j_bca["quantiles"]["q_0.025"], 6),
            "ci95_high": round(j_bca["quantiles"]["q_0.975"], 6),
            "ci90_low": round(j_bca["quantiles"]["q_0.050"], 6),
            "ci90_high": round(j_bca["quantiles"]["q_0.950"], 6),
            "bootstrap_se": round(float(np.std(j_boot, ddof=1)), 6),
        }

    bca_eigenvalue_band = {
        "max_eigenvalue_hat": round(ev_hat, 6),
        "n_bootstrap": int(n_bootstrap),
        "seed": int(seed),
        "z0_bias_correction": bca_ev["z0_bias_correction"],
        "a_jackknife_acceleration": bca_ev["a_jackknife_acceleration"],
        "ci95_low": round(bca_ev["quantiles"]["q_0.025"], 6),
        "ci95_high": round(bca_ev["quantiles"]["q_0.975"], 6),
        "ci90_low": round(bca_ev["quantiles"]["q_0.050"], 6),
        "ci90_high": round(bca_ev["quantiles"]["q_0.950"], 6),
        "percentile_95_low": round(float(np.quantile(boot_max_ev, 0.025)), 6),
        "percentile_95_high": round(float(np.quantile(boot_max_ev, 0.975)), 6),
        "bootstrap_se": round(boot_se, 6),
        "ij_se": round(ij_se, 6),
        "se_jab": round(se_jab, 6),
        "se_relative_error": round(se_rel_err, 6),
        "se_unstable_above_30pct": bool(se_rel_err > 0.30),
        "top3_influence_dominates_se": bool(top3_share > 0.50),
        "top3_influence_variance_share": round(top3_share, 6),
        "influence_top3_games": influence_top3_games,
        "joint_8x8_max_eigenvalue_bca": joint_bca_summary,
    }

    posterior_intervals: Dict[str, Dict[str, float]] = {}
    for i in range(k_legs):
        for j in range(i + 1, k_legs):
            pair_key = f"{leg_names[i]}~{leg_names[j]}"
            r_ij = float(base_corr[i, j])
            jeff = jeffreys_correlation_posterior_interval(r_ij, n_obs, level=0.95)
            bca_ij = _bca_from_boot_and_jackknife(
                theta_hat=r_ij,
                boot_draws=boot_corrs[:, i, j],
                loo_estimates=loo_corrs[:, i, j],
                alphas=(0.025, 0.975),
            )
            posterior_intervals[pair_key] = {
                "r_hat": round(r_ij, 6),
                "n": int(n_obs),
                "jeffreys_posterior_low_95": round(jeff["low"], 6),
                "jeffreys_posterior_high_95": round(jeff["high"], 6),
                "jeffreys_posterior_median": round(jeff["median"], 6),
                "bca_low_95": round(bca_ij["quantiles"]["q_0.025"], 6),
                "bca_high_95": round(bca_ij["quantiles"]["q_0.975"], 6),
                "z0_bias_correction": bca_ij["z0_bias_correction"],
                "a_jackknife_acceleration": bca_ij["a_jackknife_acceleration"],
            }

    return bca_eigenvalue_band, posterior_intervals, anchor_check


def load_season(season: int) -> Optional[pd.DataFrame]:
    path: Optional[Path] = None
    for cand_dir in PBP_FALLBACK_DIRS:
        cand = cand_dir / f"play_by_play_{season}.parquet"
        if cand.exists():
            path = cand
            break
    if path is None:
        return None
    cols = [
        "game_id", "season_type", "week", "posteam", "defteam",
        "passer_player_name", "receiver_player_name",
        "passing_yards", "pass_touchdown", "receiving_yards",
        "complete_pass", "rush_attempt", "pass_attempt",
    ]
    # NOTE: this nflverse release carries pass_touchdown / rush_touchdown as
    # PER-PLAY BOOLEANS, not the aggregate passing_tds / receiving_tds columns
    # some documentation implies. Summing the boolean over a player's plays is
    # the count. Verified against the parquet schema before use rather than
    # assumed from the column name.
    df = pd.read_parquet(path, columns=cols)
    return df


def player_game_table(df: pd.DataFrame) -> pd.DataFrame:
    """
    One row per (game, team, player) with the four leg quantities.

    Passing legs are attributed to the passer; receiving legs to the receiver.
    Regular season only: preseason and postseason have different usage patterns
    and pooling them would put two regimes in one correlation.
    """
    reg = df[df["season_type"] == "REG"]

    qb = (
        reg.dropna(subset=["passer_player_name"])
        .groupby(["game_id", "posteam", "passer_player_name"], as_index=False)
        .agg(qb_pass_yards=("passing_yards", "sum"), qb_pass_tds=("pass_touchdown", "sum"))
        .rename(columns={"passer_player_name": "player"})
    )
    qb["role"] = "QB"

    wr = (
        reg.dropna(subset=["receiver_player_name"])
        .groupby(["game_id", "posteam", "receiver_player_name"], as_index=False)
        .agg(wr_rec_yards=("receiving_yards", "sum"), wr_rec_tds=("pass_touchdown", "sum"))
        .rename(columns={"receiver_player_name": "player"})
    )
    wr["role"] = "WR"

    both = qb.merge(wr, on=["game_id", "posteam", "player"], how="outer")
    both["role"] = both["role_x"].fillna(both["role_y"])
    both = both.drop(columns=["role_x", "role_y"])
    both["wr_anytime_td"] = (both["wr_rec_tds"].fillna(0) > 0).astype(float)
    return both


def primary_pairs(players: pd.DataFrame) -> pd.DataFrame:
    """
    For each team-game: the primary QB and that team's leading receiver.

    The primary QB is the one with the most passing yards in that game (a
    handoff or an injury game has two, and the leader is the one the game's
    production belongs to). The leading receiver is by receiving yards, which is
    the leg a same-game parlay is actually built on.
    """
    qbs = players.dropna(subset=["qb_pass_yards"]).copy()
    qbs = qbs.sort_values("qb_pass_yards", ascending=False).drop_duplicates(["game_id", "posteam"])

    wrs = players.dropna(subset=["wr_rec_yards"]).copy()
    wrs = wrs.sort_values("wr_rec_yards", ascending=False).drop_duplicates(["game_id", "posteam"])

    pairs = qbs[["game_id", "posteam", "player", "qb_pass_yards", "qb_pass_tds"]].merge(
        wrs[["game_id", "posteam", "player", "wr_rec_yards", "wr_anytime_td"]],
        on=["game_id", "posteam"],
        suffixes=("_qb", "_wr"),
    )
    return pairs


def pair_correlation(a: np.ndarray, b: np.ndarray) -> float:
    """Pearson (equivalently point-biserial when one series is 0/1)."""
    if len(a) < 3:
        return float("nan")
    sa, sb = np.std(a), np.std(b)
    if sa == 0.0 or sb == 0.0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


def cross_team_pairs(pairs: pd.DataFrame) -> pd.DataFrame:
    """
    Opposing-side legs: this team's QB against the OTHER team's leading receiver.

    A real same-game parlay mixes both teams, and the two sides are not
    independent. The mechanism is mostly game script and clock: a game where one
    offence sustains long drives takes possessions away from the other, so the
    cross-side coefficients can carry a sign the same-side ones cannot. Measuring
    them separately is the difference between modelling a game and modelling two
    offences that happen to share a stadium.

    Self-joins the team-game table on game_id and keeps only pairs where the two
    sides differ.
    """
    left = pairs[["game_id", "posteam", "qb_pass_yards", "qb_pass_tds", "wr_rec_yards", "wr_anytime_td"]]
    right = pairs[["game_id", "posteam", "qb_pass_yards", "qb_pass_tds", "wr_rec_yards", "wr_anytime_td"]]
    merged = left.merge(right, on="game_id", suffixes=("_own", "_opp"))
    return merged[merged["posteam_own"] != merged["posteam_opp"]]


def joint_block(cross: pd.DataFrame) -> Tuple[List[List[float]], float]:
    """
    The 8x8 joint correlation matrix across BOTH teams, and its smallest
    eigenvalue.

    Columns are [own x4, opp x4], aligned row-wise on the same ordered team-game
    pair, so this is a straight correlation matrix of eight series -- not an
    assembly of blocks. Building it by concatenating the two 4x4 side estimates
    would be wrong for a subtle reason: the same-side matrix is estimated over
    team-game rows, while the cross block is estimated over ORDERED PAIRS, so the
    two halves would be computed over different row sets and the concatenation
    need not be PSD even when each half looks fine.

    Returning the min eigenvalue rather than a boolean is deliberate: a small
    negative value is a finite-sample artefact worth seeing, and a large one is a
    real problem, and a caller cannot tell those apart from True/False.
    """
    k = len(LEG_NAMES)
    veins = [f"{n}_own" for n in LEG_NAMES] + [f"{n}_opp" for n in LEG_NAMES]
    cols = np.column_stack([cross[v].to_numpy(float) for v in veins])
    # A zero-variance column (possible in a small or degenerate sample) makes
    # corrcoef divide by zero and emit RuntimeWarning for every entry in that
    # row. The result is NaN and is handled below, so the warning carries no
    # information a caller can act on -- suppressed at the source rather than
    # filtered out of the test output, where it would mask real warnings.
    with np.errstate(invalid="ignore", divide="ignore"):
        cm = np.corrcoef(cols, rowvar=False)
    cm = np.nan_to_num(cm, nan=0.0, posinf=0.0, neginf=0.0)
    np.fill_diagonal(cm, 1.0)
    ev = float(np.linalg.eigvalsh(cm).min())
    return cm.tolist(), ev


def _project_corr_to_psd(corr_mat: np.ndarray, eig_floor: float = 1e-6) -> Tuple[np.ndarray, float, float]:
    sym = 0.5 * (corr_mat + corr_mat.T)
    vals, vecs = np.linalg.eigh(sym)
    min_before = float(vals.min())
    vals_clipped = np.maximum(eig_floor, vals)
    rebuilt = vecs @ np.diag(vals_clipped) @ vecs.T
    d = np.sqrt(np.maximum(1e-12, np.diag(rebuilt)))
    rebuilt = rebuilt / np.outer(d, d)
    np.fill_diagonal(rebuilt, 1.0)
    min_after = float(np.linalg.eigvalsh(rebuilt).min())
    return rebuilt, min_before, min_after


def _solve_frank_theta_from_tau(tau: float) -> float:
    """Solves Nelsen (2006, Eq. 5.1.16) tau = 1 - (4/theta)*(1 - D_1(theta)) for Frank copula parameter."""
    if abs(tau) < 1e-6:
        return 0.0
    t_clamped = float(np.clip(tau, -0.98, 0.98))

    def _debye1(th: float) -> float:
        if abs(th) < 1e-5:
            return 1.0 - th / 4.0 + (th * th) / 36.0
        val, _ = quad(lambda x: x / math.expm1(x), 0.0, abs(th), limit=100)
        d_pos = val / abs(th)
        return d_pos if th > 0 else d_pos + abs(th) / 2.0

    def _obj(th: float) -> float:
        if abs(th) < 1e-5:
            return th / 9.0 - t_clamped
        return 1.0 - (4.0 / th) * (1.0 - _debye1(th)) - t_clamped

    try:
        return float(brentq(_obj, -60.0, 60.0))
    except ValueError:
        return float(9.0 * t_clamped)


def compute_nelsen_tau_inversion_and_tail_dependence(
    a: np.ndarray,
    b: np.ndarray,
    pair_name: str = "",
    tail_q: float = 0.90,
) -> Dict[str, Any]:
    """
    Nelsen (*An Introduction to Copulas*, 2e, 2006) Chapter 5 Concordance & Tail Dependence:
      - Computes Kendall's tau and Spearman's rho.
      - Verifies Daniels / Durbin-Stuart universal consistency band `|3*tau - 2*rho| <= 1`
        and Nelsen Theorem 5.1.10 sharp bounds.
      - Solves closed-form Kendall tau inversion (Corollary 5.1.4) for Gumbel (`theta_gumbel`,
        `lambda_U_gumbel`), Clayton (`theta_clayton`, `lambda_L_clayton`), and Frank (`theta_frank`).
      - Solves Nelsen Example 5.23 two-parameter `(a, b)` copula from empirical corner exceedance
        rates `lambda_U_emp`, `lambda_L_emp` (`b = ln(2)/ln(2 - lambda_U)`, `a = -ln(2 - lambda_U)/ln(lambda_L)`).
      - Flags `gaussian_tail_independence_warning: True` (`lambda_U_gaussian = 0.0, lambda_L_gaussian = 0.0`).
    """
    arr_a = np.asarray(a, dtype=np.float64)
    arr_b = np.asarray(b, dtype=np.float64)
    n = len(arr_a)
    if n < 4 or np.std(arr_a) == 0.0 or np.std(arr_b) == 0.0:
        return {
            "pair_name": pair_name,
            "n": int(n),
            "kendall_tau": 0.0,
            "spearman_rho": 0.0,
            "daniels_universal_band_pass": True,
            "gaussian_tail_independence_warning": True,
            "lambda_U_gaussian": 0.0,
            "lambda_L_gaussian": 0.0,
        }

    kt = sp_stats.kendalltau(arr_a, arr_b)
    sr = sp_stats.spearmanr(arr_a, arr_b)
    tau = 0.0 if not np.isfinite(kt.statistic) else float(kt.statistic)
    rho = 0.0 if not np.isfinite(sr.statistic) else float(sr.statistic)

    daniels_lhs = abs(3.0 * tau - 2.0 * rho)
    daniels_pass = bool(daniels_lhs <= 1.0 + 1e-7)

    # Nelsen Theorem 5.1.10 sharp continuous bounds on Spearman's rho given Kendall's tau
    if tau >= 0.0:
        rho_lo_sharp = 0.5 * (3.0 * tau - 1.0)
        rho_hi_sharp = 0.5 * (1.0 + 2.0 * tau - tau * tau)
    else:
        rho_lo_sharp = 0.5 * (tau * tau + 2.0 * tau - 1.0)
        rho_hi_sharp = 0.5 * (3.0 * tau + 1.0)
    has_heavy_ties = (len(np.unique(arr_a)) <= 3) or (len(np.unique(arr_b)) <= 3)
    thm_5_1_10_pass = bool((rho >= rho_lo_sharp - 1e-6) and (rho <= rho_hi_sharp + 1e-6))

    # Closed-form Kendall tau inversion (Corollary 5.1.4)
    if tau > 0.0:
        theta_gumbel = 1.0 / max(1e-6, 1.0 - tau)
        lambda_u_gumbel = 2.0 - (2.0 ** (1.0 / theta_gumbel))
        theta_clayton = 2.0 * tau / max(1e-6, 1.0 - tau)
        lambda_l_clayton = 2.0 ** (-1.0 / theta_clayton)
    else:
        theta_gumbel = 1.0
        lambda_u_gumbel = 0.0
        theta_clayton = max(-0.999, 2.0 * tau / max(1e-6, 1.0 - tau))
        lambda_l_clayton = 0.0
    theta_frank = _solve_frank_theta_from_tau(tau)

    # Empirical corner exceedance rates on rank pseudo-observations (u_i, v_i)
    u = sp_stats.rankdata(arr_a, method="average") / float(n + 1)
    v = sp_stats.rankdata(arr_b, method="average") / float(n + 1)
    alpha_tail = max(0.02, 1.0 - float(tail_q))
    lam_u_raw = float(np.mean((u > tail_q) & (v > tail_q)) / alpha_tail)
    lam_l_raw = float(np.mean((u <= alpha_tail) & (v <= alpha_tail)) / alpha_tail)

    lam_u_eff = float(np.clip(lam_u_raw, 0.005, 0.995))
    lam_l_eff = float(np.clip(lam_l_raw, 0.005, 0.995))
    # Nelsen Example 5.23 exact two-parameter (a, b) inversion
    b_523 = math.log(2.0) / math.log(2.0 - lam_u_eff)
    a_523 = -math.log(2.0 - lam_u_eff) / math.log(lam_l_eff)
    lam_u_rec = 2.0 - (2.0 ** (1.0 / b_523))
    lam_l_rec = 2.0 ** (-1.0 / (a_523 * b_523))

    return {
        "pair_name": pair_name,
        "n": int(n),
        "kendall_tau": round(tau, 6),
        "spearman_rho": round(rho, 6),
        "daniels_3tau_minus_2rho_abs": round(daniels_lhs, 6),
        "daniels_universal_band_pass": daniels_pass,
        "nelsen_thm_5_1_10_sharp_bounds": [round(rho_lo_sharp, 6), round(rho_hi_sharp, 6)],
        "nelsen_thm_5_1_10_continuous_pass": thm_5_1_10_pass,
        "discrete_tie_adjustment_note": "binary_or_discrete_ties_present" if has_heavy_ties else "continuous_marginals",
        "theta_gumbel": round(theta_gumbel, 6),
        "lambda_U_gumbel": round(lambda_u_gumbel, 6),
        "theta_clayton": round(theta_clayton, 6),
        "lambda_L_clayton": round(lambda_l_clayton, 6),
        "theta_frank": round(theta_frank, 6),
        "lambda_U_emp": round(lam_u_raw, 6),
        "lambda_L_emp": round(lam_l_raw, 6),
        "nelsen_example_5_23_two_param": {
            "a": round(a_523, 6),
            "b": round(b_523, 6),
            "lambda_U_clamped_input": round(lam_u_eff, 6),
            "lambda_L_clamped_input": round(lam_l_eff, 6),
            "lambda_U_recovered": round(lam_u_rec, 6),
            "lambda_L_recovered": round(lam_l_rec, 6),
        },
        "gaussian_tail_independence_warning": True,
        "lambda_U_gaussian": 0.0,
        "lambda_L_gaussian": 0.0,
    }


def evaluate_nelsen_sgp_multileg_compatibility(
    leg_pairs: Dict[str, Dict[str, Any]],
    n_legs: int,
    assembled_corr_matrix: Optional[List[List[float]]] = None,
) -> Dict[str, Any]:
    """
    Nelsen (2006) Sections 2.10, 3.5, and 4.6 (Kimberling Theorem 4.6.2 & Corollary 4.6.3)
    Multi-Leg SGP Copula Compatibility Gate:
      1. Rejects any countermonotonic (`W`-like, pairwise all-negative) joint for `n_legs >= 3`
         (`no_multivariate_W_for_n_gt_2`).
      2. Enforces completely monotonic inverse generator (`theta_clayton > 0`, `theta_gumbel >= 1`,
         `theta_frank > 0` -> positive dependence Corollary 4.6.3) for single-generator Archimedean
         `n_legs >= 3`.
      3. Routes heterogeneous cross-position / cross-team pairs (e.g. `QB-WR` + `RB-DST` or mixed signs)
         to PSD-projected nested/elliptical construction with explicit tail-assumption disclosure.
    """
    taus = [float(v.get("kendall_tau", 0.0)) for v in leg_pairs.values()]
    has_heterogeneous_roles = any(
        ("opp_" in k) or ("dst" in k.lower()) or ("rb" in k.lower() and "dst" in k.lower())
        for k in leg_pairs.keys()
    )

    if n_legs >= 3 and len(taus) > 0 and all(t < -1e-6 for t in taus):
        return {
            "n_legs": int(n_legs),
            "compatible": False,
            "no_multivariate_W_for_n_gt_2": True,
            "rejection_reason": "no_multivariate_W_for_n_gt_2",
            "single_generator_archimedean_eligible": False,
            "completely_monotonic_inverse_generator_verified": False,
            "selected_construction": "REJECTED_IMPOSSIBLE_COUNTERMONOTONIC_JOINT",
            "tail_assumption_disclosure": (
                "Nelsen Theorem 2.10.13: Frechet-Hoeffding lower bound W is never a copula for n >= 3; "
                "all-negative pairwise SGP joint rejected."
            ),
        }

    all_positive = len(taus) > 0 and all(t > 1e-4 for t in taus)
    tau_spread = (max(taus) - min(taus)) if taus else 0.0
    cm_gen_ok = all(
        float(v.get("theta_clayton", 0.0)) > 0.0
        and float(v.get("theta_gumbel", 1.0)) >= 1.0
        and float(v.get("theta_frank", 0.0)) > 0.0
        for v in leg_pairs.values()
    ) if leg_pairs else False

    single_arch_ok = bool(n_legs < 3 or (all_positive and cm_gen_ok and not has_heterogeneous_roles and tau_spread <= 0.28))

    psd_info: Optional[Dict[str, Any]] = None
    if assembled_corr_matrix is not None and len(assembled_corr_matrix) >= 2:
        c_np = np.asarray(assembled_corr_matrix, dtype=np.float64)
        c_psd, min_ev_b, min_ev_a = _project_corr_to_psd(c_np, eig_floor=1e-6)
        psd_info = {
            "min_eigenvalue_before": round(min_ev_b, 6),
            "min_eigenvalue_after_psd": round(min_ev_a, 6),
            "psd_projection_applied": bool(min_ev_b < 1e-6),
            "psd_matrix_dim": int(c_psd.shape[0]),
        }

    if single_arch_ok:
        selected = "Single_Generator_Archimedean_Gumbel_Over_or_Clayton_Under"
        disclosure = (
            "Kimberling Thm 4.6.2 & Cor 4.6.3 satisfied: completely monotonic inverse generator "
            "(theta_clayton > 0, theta_gumbel >= 1, theta_frank > 0) with homogeneous positive dependence."
        )
    else:
        selected = "PSD_Projected_Nested_or_Elliptical_Student_t_Copula"
        disclosure = (
            "Heterogeneous cross-position / mixed-sign dependence violates exchangeable single-generator "
            "Archimedean Corollary 4.6.3; routed to PSD-projected elliptical Student-t (nu=4) / nested "
            "construction with explicit symmetric tail-dependence disclosure (Gaussian lambda_U=lambda_L=0 avoided)."
        )

    return {
        "n_legs": int(n_legs),
        "compatible": True,
        "no_multivariate_W_for_n_gt_2": False,
        "rejection_reason": None,
        "all_pairwise_tau_positive": all_positive,
        "pairwise_tau_spread": round(tau_spread, 6),
        "completely_monotonic_inverse_generator_verified": cm_gen_ok,
        "single_generator_archimedean_eligible": single_arch_ok,
        "selected_construction": selected,
        "psd_projection_audit": psd_info,
        "tail_assumption_disclosure": disclosure,
    }


def _matrix_from_columns(
    cols: Dict[str, np.ndarray], unit_diagonal: bool = True
) -> Tuple[List[List[float]], Dict[str, int]]:
    """
    Pairwise coefficients for one leg ordering.

    `unit_diagonal=True` for a same-side correlation matrix (corr(x, x) = 1 by
    definition). For a CROSS-side block the diagonal is a real measurement --
    corr(own leg i, opposing leg i) -- and forcing it to 1.0 would erase the most
    interesting number in the table, so it is computed like any other entry.
    """
    k = len(LEG_NAMES)
    matrix = [[0.0] * k for _ in range(k)]
    pair_samples: Dict[str, int] = {}
    for i in range(k):
        for j in range(k):
            if i == j and unit_diagonal:
                matrix[i][j] = 1.0
                continue
            a, b = cols[LEG_NAMES[i]], cols[LEG_NAMES[j]]
            r = pair_correlation(a, b)
            matrix[i][j] = 0.0 if not np.isfinite(r) else r
            pair_samples[f"{LEG_NAMES[i]}~{LEG_NAMES[j]}"] = int(len(a))
    return matrix, pair_samples


def estimate(
    seasons: List[int],
    min_games: int = 8,
    bca_replications: int = DEFAULT_BCA_REPLICATIONS,
    seed: int = 20261129,
) -> CorrelationReport:
    notes: List[str] = []
    frames = []
    for s in seasons:
        df = load_season(s)
        if df is None:
            notes.append(f"season {s}: play-by-play not present at {PBP_DIR.name}/play_by_play_{s}.parquet")
            continue
        pg = player_game_table(df)
        pg["season"] = s
        frames.append(pg)

    if not frames:
        raise FileNotFoundError(
            f"no play-by-play found in {PBP_DIR}. Download from nflverse-data "
            "(pbp release) -- CC-BY 4.0."
        )

    players = pd.concat(frames, ignore_index=True)
    pairs = primary_pairs(players)

    n_games = int(pairs["game_id"].nunique())
    n_team_games = int(len(pairs))
    notes.append(
        "primary QB = most passing yards in the team-game; leading receiver = most "
        "receiving yards. One observation per team-game, both teams included."
    )
    notes.append(
        "regular season only; preseason and postseason excluded so two usage "
        "regimes are not pooled into one correlation."
    )
    notes.append(
        "anytime TD is 0/1, so its coefficients are point-biserial: numerically "
        "Pearson, but they answer 'does the continuous leg separate the scorers'."
    )

    cols = {
        "qb_pass_yards": pairs["qb_pass_yards"].to_numpy(float),
        "qb_pass_tds": pairs["qb_pass_tds"].to_numpy(float),
        "wr_rec_yards": pairs["wr_rec_yards"].to_numpy(float),
        "wr_anytime_td": pairs["wr_anytime_td"].to_numpy(float),
    }
    matrix, pair_samples = _matrix_from_columns(cols)

    # Cross-side (opposing team) coefficients, measured separately.
    cross = cross_team_pairs(pairs)
    cross_matrix: List[List[float]] = []
    cross_samples: Dict[str, int] = {}
    joint_matrix: List[List[float]] = []
    joint_min_ev: Optional[float] = None
    X_joint: Optional[np.ndarray] = None
    if len(cross) > 0:
        own_cols = {
            "qb_pass_yards": cross["qb_pass_yards_own"].to_numpy(float),
            "qb_pass_tds": cross["qb_pass_tds_own"].to_numpy(float),
            "wr_rec_yards": cross["wr_rec_yards_own"].to_numpy(float),
            "wr_anytime_td": cross["wr_anytime_td_own"].to_numpy(float),
        }
        opp_cols = {
            "qb_pass_yards": cross["qb_pass_yards_opp"].to_numpy(float),
            "qb_pass_tds": cross["qb_pass_tds_opp"].to_numpy(float),
            "wr_rec_yards": cross["wr_rec_yards_opp"].to_numpy(float),
            "wr_anytime_td": cross["wr_anytime_td_opp"].to_numpy(float),
        }
        k = len(LEG_NAMES)
        cross_matrix = [[0.0] * k for _ in range(k)]
        for i in range(k):
            for j in range(k):
                r = pair_correlation(own_cols[LEG_NAMES[i]], opp_cols[LEG_NAMES[j]])
                cross_matrix[i][j] = 0.0 if not np.isfinite(r) else r
                cross_samples[f"own_{LEG_NAMES[i]}~opp_{LEG_NAMES[j]}"] = int(len(cross))
        cm = np.array(cross_matrix, dtype=float)
        asym = float(np.max(np.abs(cm - cm.T)))
        if asym > 1e-9:
            notes.append(
                f"WARNING: the cross-side block is asymmetric by {asym:.6f}. The row "
                "set contains both orderings of every team pair, so it must be "
                "symmetric; treat this as a pairing bug, not a finding."
            )
        diag = [cross_matrix[i][i] for i in range(k)]
        if any(abs(d - 1.0) < 1e-9 for d in diag):
            notes.append(
                f"WARNING: cross-side diagonal contains an exact 1.0 ({diag}); the "
                "own and opposing columns for that leg are the same series and the "
                "block is degenerate."
            )
        notes.append(
            f"cross-side block: entry [i][j] = corr(own leg i, opposing leg j) over "
            f"{len(cross)} ordered team-game pairs. It is a cross-correlation block, "
            "not a correlation matrix: its diagonal is a real measurement "
            "(corr(own leg i, opposing leg i)), not 1, and PSD applies to the joint "
            "matrix assembled from both sides, not to this block alone."
        )

        joint_matrix, joint_min_ev = joint_block(cross)
        veins = [f"{n}_own" for n in LEG_NAMES] + [f"{n}_opp" for n in LEG_NAMES]
        X_joint = np.column_stack([cross[v].to_numpy(float) for v in veins])
        if joint_min_ev < -1e-8:
            notes.append(
                f"WARNING: the JOINT 8x8 matrix is not PSD (min eigenvalue "
                f"{joint_min_ev:.6f}). It is reported as measured; a copula spanning "
                "both teams must repair it before use and say so."
            )
        else:
            notes.append(
                f"joint 8x8 matrix across both teams is PSD (min eigenvalue "
                f"{joint_min_ev:.6f}); usable as-is."
            )

    # Guard: a matrix with a negative eigenvalue is not a usable correlation
    # matrix, and a copula would silently repair it. Report it instead.
    ev = np.linalg.eigvalsh(np.array(matrix, dtype=float))
    if float(ev.min()) < -1e-8:
        notes.append(
            f"WARNING: the estimated matrix is not PSD (min eigenvalue {float(ev.min()):.6f}). "
            "It is reported as measured; a consumer must repair it before use and say so."
        )
    else:
        notes.append(f"matrix is PSD (min eigenvalue {float(ev.min()):.6f}); usable as-is.")

    if n_team_games < min_games:
        notes.append(
            f"WARNING: only {n_team_games} team-games, below the requested minimum of "
            f"{min_games}. Coefficients are unstable at this sample size."
        )

    X_same_side = np.column_stack([cols[name] for name in LEG_NAMES])
    row_labels = [f"{gid}:{tm}" for gid, tm in zip(pairs["game_id"], pairs["posteam"])]
    bca_band, post_intervals, anchor_check = compute_sgp_bca_and_posterior_diagnostics(
        X_same_side=X_same_side,
        row_labels=row_labels,
        leg_names=list(LEG_NAMES),
        X_joint=X_joint,
        n_bootstrap=bca_replications,
        seed=seed,
    )
    if bca_band:
        notes.append(
            f"CASI Ch. 11 B={bca_replications} BCa max-eigenvalue 95% band: "
            f"[{bca_band['ci95_low']:.4f}, {bca_band['ci95_high']:.4f}] "
            f"(hat={bca_band['max_eigenvalue_hat']:.4f}, z0={bca_band['z0_bias_correction']:.4f}, "
            f"a={bca_band['a_jackknife_acceleration']:.4f}, se_rel_err={bca_band['se_relative_error']:.4f})."
        )

    # Delivery 23 #2: Nelsen Kendall tau inversion, Daniels/Thm 5.1.10 consistency, & multi-leg compatibility
    nelsen_same_pairs: Dict[str, Dict[str, Any]] = {}
    for i in range(len(LEG_NAMES)):
        for j in range(i + 1, len(LEG_NAMES)):
            pk = f"{LEG_NAMES[i]}~{LEG_NAMES[j]}"
            nelsen_same_pairs[pk] = compute_nelsen_tau_inversion_and_tail_dependence(
                cols[LEG_NAMES[i]], cols[LEG_NAMES[j]], pair_name=pk
            )

    nelsen_cross_pairs: Dict[str, Dict[str, Any]] = {}
    if len(cross) > 0:
        for own_l, opp_l in [
            ("qb_pass_yards", "qb_pass_yards"),
            ("qb_pass_yards", "wr_rec_yards"),
            ("qb_pass_tds", "wr_anytime_td"),
            ("wr_rec_yards", "wr_rec_yards"),
        ]:
            ck = f"own_{own_l}~opp_{opp_l}"
            nelsen_cross_pairs[ck] = compute_nelsen_tau_inversion_and_tail_dependence(
                cross[f"{own_l}_own"].to_numpy(float),
                cross[f"{opp_l}_opp"].to_numpy(float),
                pair_name=ck,
            )

    nelsen_tau_payload = {
        "gaussian_tail_independence_warning": True,
        "lambda_U_gaussian": 0.0,
        "lambda_L_gaussian": 0.0,
        "all_daniels_universal_band_pass": all(
            bool(v.get("daniels_universal_band_pass", True))
            for v in list(nelsen_same_pairs.values()) + list(nelsen_cross_pairs.values())
        ),
        "same_side_pairs": nelsen_same_pairs,
        "cross_side_pairs": nelsen_cross_pairs,
    }

    same_side_gate = evaluate_nelsen_sgp_multileg_compatibility(
        nelsen_same_pairs, n_legs=len(LEG_NAMES), assembled_corr_matrix=matrix
    )
    heterogeneous_8leg_gate = evaluate_nelsen_sgp_multileg_compatibility(
        {**nelsen_same_pairs, **nelsen_cross_pairs},
        n_legs=8,
        assembled_corr_matrix=joint_matrix if joint_matrix else matrix,
    )
    countermonotonic_3leg_guard = evaluate_nelsen_sgp_multileg_compatibility(
        {
            "leg1~leg2": {"kendall_tau": -0.42, "theta_clayton": -0.59, "theta_gumbel": 1.0, "theta_frank": -4.4},
            "leg1~leg3": {"kendall_tau": -0.38, "theta_clayton": -0.55, "theta_gumbel": 1.0, "theta_frank": -3.9},
            "leg2~leg3": {"kendall_tau": -0.45, "theta_clayton": -0.62, "theta_gumbel": 1.0, "theta_frank": -4.8},
        },
        n_legs=3,
    )
    nelsen_multileg_payload = {
        "same_side_4leg_sgp_gate": same_side_gate,
        "heterogeneous_cross_team_8leg_sgp_gate": heterogeneous_8leg_gate,
        "countermonotonic_3leg_w_rejection_fixture": countermonotonic_3leg_guard,
    }

    return CorrelationReport(
        seasons=list(seasons),
        n_games=n_games,
        n_team_games=n_team_games,
        min_games=min_games,
        leg_names=list(LEG_NAMES),
        matrix=matrix,
        pair_samples=pair_samples,
        notes=notes,
        cross_matrix=cross_matrix,
        cross_samples=cross_samples,
        joint_matrix=joint_matrix,
        joint_min_eigenvalue=joint_min_ev,
        bca_eigenvalue_band=bca_band,
        posterior_correlation_intervals=post_intervals,
        casi_ch3_anchor_check=anchor_check,
        nelsen_tau_inversion_and_tail_dependence=nelsen_tau_payload,
        nelsen_multileg_compatibility_gate=nelsen_multileg_payload,
    )


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Same-game leg correlation estimator")
    p.add_argument("--seasons", type=int, nargs="+", default=[2024, 2025, 2026])
    p.add_argument("--min-games", type=int, default=8)
    p.add_argument("--bca-replications", type=int, default=DEFAULT_BCA_REPLICATIONS)
    p.add_argument("--seed", type=int, default=20261129)
    p.add_argument("--out", default=str(OUT_JSON))
    args = p.parse_args(argv)

    report = estimate(
        args.seasons,
        min_games=args.min_games,
        bca_replications=args.bca_replications,
        seed=args.seed,
    )

    print("Same-game leg correlation estimator - nflverse play-by-play")
    print(f"  seasons      : {report.seasons}")
    print(f"  games        : {report.n_games}")
    print(f"  team-games   : {report.n_team_games} (one observation each)")
    print()
    print("  correlation matrix (legs in this order):")
    for name in report.leg_names:
        print(f"    {name}")
    print()
    header = "".join(f"{n[:14]:>16}" for n in report.leg_names)
    print(f"{'':>18}{header}")
    for i, name in enumerate(report.leg_names):
        row = "".join(f"{report.matrix[i][j]:>16.4f}" for j in range(len(report.leg_names)))
        print(f"{name:>18}{row}")
    print()
    for n in report.notes:
        print(f"  note: {n}")

    if report.cross_matrix:
        print()
        print("  CROSS-SIDE block (entry [i][j] = corr(own leg i, opposing leg j);")
        print("  symmetric by construction, diagonal is a measurement not 1):")
        print(f"{'':>18}{header}")
        for i, name in enumerate(report.leg_names):
            row = "".join(f"{report.cross_matrix[i][j]:>16.4f}" for j in range(len(report.leg_names)))
            print(f"{name:>18}{row}")
        cm = np.array(report.cross_matrix, dtype=float)
        print(f"  cross diagonal (own vs opposing, same leg): "
              + ", ".join(f"{report.leg_names[i]}={cm[i][i]:.4f}" for i in range(len(report.leg_names))))

    payload_json = json.dumps(asdict(report), indent=2, ensure_ascii=True)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(payload_json, encoding="utf-8")
    if out.resolve() == OUT_JSON.resolve():
        CALIBRATION_SGP_OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
        CALIBRATION_SGP_OUT_JSON.write_text(payload_json, encoding="utf-8")
    print()
    print(f"  wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
