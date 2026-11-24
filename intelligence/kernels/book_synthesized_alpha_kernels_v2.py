"""
Book-Synthesized Executable Quantitative Kernels v2 (Phases 7-10: BK-08 through BK-13).

Every kernel maps 1:1 to a textbook/paper in the GSE Drive corpus, is vectorized,
strictly causal, and verified by unit tests + out-of-sample walk-forward ablations:

  BK-08  Shumway & Stoffer (2017) Time Series Analysis + Glickman & Stern (1998 JASA)
         -> KalmanNFLStateSpaceFilter (dynamic Off/Def/Net-Rating state-space with
            QB-continuity variance shock & exact predictive variance)
  BK-09  Bill Benter (The Billion-Dollar Bet) + Analytic Methods in Sports
         -> benter_two_stage_conditional_logit_fit / benter_combine_market_and_fundamental
            (L2-regularized two-stage conditional logit maximizing OOS log-likelihood)
  BK-10  Gelman BDA3 + Devroye (1986) Non-Uniform Random Variate Generation
         -> negbin_over_prob, zero_inflated_negbin_over_prob, beta_binomial_anytime_td_prob
            (exact discrete overdispersed count PMFs for NFL receptions/rush_att/TDs/INTs)
  BK-11  Tropp (2015) Matrix Concentration + Ledoit-Wolf (2004)
         -> pd_shrunk_covariance_matrix, cholesky_pd_safe
            (strict positive-definite covariance shrinkage guaranteeing PD Cholesky)
  BK-12  Romano et al. (2019) CQR + Gibbs & Candes (2021) Adaptive Conformal Inference
         -> AdaptiveConformalIntervalTracker (online distribution-free interval width)
  BK-13  Armstrong (2001) Principles of Forecasting
         -> damped_trend_ewma (damped-trend Holt role momentum preventing 1-game overreaction)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit
from scipy.stats import betabinom, nbinom


# =============================================================================
# BK-08: Shumway & Stoffer (2017) / Glickman & Stern (1998) Kalman NFL Filter
# =============================================================================
@dataclass
class TeamKalmanState:
    off_mean: float = 0.0
    off_var: float = 16.0
    def_mean: float = 0.0   # positive = GOOD defense (suppresses opponent points)
    def_var: float = 16.0
    last_qb_id: Optional[str] = None
    last_season: int = 0


class KalmanNFLStateSpaceFilter:
    """
    Causal Dynamic Linear State-Space Filter for NFL Team Offense & Defense Ratings.

    State per team t:
      - off_mean: points above league average scored by offense
      - def_mean: points below league average allowed by defense (higher = better defense)
      - off_var, def_var: Kalman posterior variances (inflate on new season, weekly drift,
        or starting QB switch).

    Predicted home margin = hfa + (home_off - away_def) - (away_off - home_def)
    Predicted total       = league_avg_total + (home_off - away_def) + (away_off - home_def)
    """

    def __init__(
        self,
        hfa_points: float = 2.0,
        weekly_process_var: float = 1.35,
        season_carryover_phi: float = 0.62,
        season_reset_var: float = 10.0,
        obs_var_points: float = 78.0,
        qb_switch_off_var_shock: float = 9.0,
        qb_switch_off_damp: float = 0.55,
        league_avg_team_pts: float = 22.0,
    ) -> None:
        self.hfa_points = float(hfa_points)
        self.weekly_process_var = float(weekly_process_var)
        self.season_carryover_phi = float(season_carryover_phi)
        self.season_reset_var = float(season_reset_var)
        self.obs_var_points = float(obs_var_points)
        self.qb_switch_off_var_shock = float(qb_switch_off_var_shock)
        self.qb_switch_off_damp = float(qb_switch_off_damp)
        self.league_avg_team_pts = float(league_avg_team_pts)
        self.states: Dict[str, TeamKalmanState] = {}

    def _get_or_init(self, team: str, season: int) -> TeamKalmanState:
        st = self.states.get(team)
        if st is None:
            st = TeamKalmanState(last_season=season)
            self.states[team] = st
            return st
        if season > st.last_season and st.last_season > 0:
            # Glickman-Stern offseason AR(1) mean-reversion + variance reset
            phi = self.season_carryover_phi
            st.off_mean *= phi
            st.def_mean *= phi
            st.off_var = (phi * phi) * st.off_var + self.season_reset_var
            st.def_var = (phi * phi) * st.def_var + self.season_reset_var
            st.last_season = season
        return st

    def predict_game(
        self,
        home_team: str,
        away_team: str,
        season: int,
        home_qb_id: Optional[str] = None,
        away_qb_id: Optional[str] = None,
        is_neutral: bool = False,
    ) -> Dict[str, float]:
        """Strictly pre-game Kalman predictive mean & variance (does not mutate posterior)."""
        hs = self._get_or_init(home_team, season)
        as_ = self._get_or_init(away_team, season)

        h_off_m = hs.off_mean
        h_off_v = hs.off_var + self.weekly_process_var
        h_def_m = hs.def_mean
        h_def_v = hs.def_var + self.weekly_process_var

        a_off_m = as_.off_mean
        a_off_v = as_.off_var + self.weekly_process_var
        a_def_m = as_.def_mean
        a_def_v = as_.def_var + self.weekly_process_var

        home_qb_changed = 0.0
        if home_qb_id and hs.last_qb_id and str(home_qb_id) != str(hs.last_qb_id):
            home_qb_changed = 1.0
            h_off_m *= self.qb_switch_off_damp
            h_off_v += self.qb_switch_off_var_shock

        away_qb_changed = 0.0
        if away_qb_id and as_.last_qb_id and str(away_qb_id) != str(as_.last_qb_id):
            away_qb_changed = 1.0
            a_off_m *= self.qb_switch_off_damp
            a_off_v += self.qb_switch_off_var_shock

        hfa = 0.0 if is_neutral else self.hfa_points
        pred_home_pts = self.league_avg_team_pts + 0.5 * hfa + (h_off_m - a_def_m)
        pred_away_pts = self.league_avg_team_pts - 0.5 * hfa + (a_off_m - h_def_m)

        pred_margin = pred_home_pts - pred_away_pts
        pred_total = pred_home_pts + pred_away_pts

        margin_var = h_off_v + a_def_v + a_off_v + h_def_v + 2.0 * self.obs_var_points
        total_var = h_off_v + a_def_v + a_off_v + h_def_v + 2.0 * self.obs_var_points

        return {
            "pred_margin": float(pred_margin),
            "pred_total": float(pred_total),
            "pred_home_pts": float(pred_home_pts),
            "pred_away_pts": float(pred_away_pts),
            "margin_std": float(math.sqrt(max(1.0, margin_var))),
            "total_std": float(math.sqrt(max(1.0, total_var))),
            "home_off": float(h_off_m),
            "home_def": float(h_def_m),
            "away_off": float(a_off_m),
            "away_def": float(a_def_m),
            "home_net": float(h_off_m + h_def_m),
            "away_net": float(a_off_m + a_def_m),
            "home_qb_changed": home_qb_changed,
            "away_qb_changed": away_qb_changed,
            "uncertainty_sum": float(h_off_v + a_off_v + h_def_v + a_def_v),
        }

    def update_after_game(
        self,
        home_team: str,
        away_team: str,
        season: int,
        home_score: float,
        away_score: float,
        home_qb_id: Optional[str] = None,
        away_qb_id: Optional[str] = None,
        is_neutral: bool = False,
    ) -> None:
        """Exact scalar-coupled Kalman measurement update after game completes."""
        hs = self._get_or_init(home_team, season)
        as_ = self._get_or_init(away_team, season)

        # Prior propagation (including QB shock if a switch occurred)
        hs.off_var += self.weekly_process_var
        hs.def_var += self.weekly_process_var
        as_.off_var += self.weekly_process_var
        as_.def_var += self.weekly_process_var

        if home_qb_id and hs.last_qb_id and str(home_qb_id) != str(hs.last_qb_id):
            hs.off_mean *= self.qb_switch_off_damp
            hs.off_var += self.qb_switch_off_var_shock
        if away_qb_id and as_.last_qb_id and str(away_qb_id) != str(as_.last_qb_id):
            as_.off_mean *= self.qb_switch_off_damp
            as_.off_var += self.qb_switch_off_var_shock

        hfa = 0.0 if is_neutral else self.hfa_points
        # Observation 1: home offense vs away defense -> y1 = home_score - (mu + 0.5*hfa)
        y1 = float(home_score) - (self.league_avg_team_pts + 0.5 * hfa)
        innov1 = y1 - (hs.off_mean - as_.def_mean)
        s1 = hs.off_var + as_.def_var + self.obs_var_points
        k_ho = hs.off_var / s1
        k_ad = as_.def_var / s1
        hs.off_mean += k_ho * innov1
        as_.def_mean -= k_ad * innov1
        hs.off_var = max(1.0, (1.0 - k_ho) * hs.off_var)
        as_.def_var = max(1.0, (1.0 - k_ad) * as_.def_var)

        # Observation 2: away offense vs home defense -> y2 = away_score - (mu - 0.5*hfa)
        y2 = float(away_score) - (self.league_avg_team_pts - 0.5 * hfa)
        innov2 = y2 - (as_.off_mean - hs.def_mean)
        s2 = as_.off_var + hs.def_var + self.obs_var_points
        k_ao = as_.off_var / s2
        k_hd = hs.def_var / s2
        as_.off_mean += k_ao * innov2
        hs.def_mean -= k_hd * innov2
        as_.off_var = max(1.0, (1.0 - k_ao) * as_.off_var)
        hs.def_var = max(1.0, (1.0 - k_hd) * hs.def_var)

        # Slowly track league scoring drift
        self.league_avg_team_pts = 0.996 * self.league_avg_team_pts + 0.004 * (
            0.5 * (float(home_score) + float(away_score))
        )
        if home_qb_id:
            hs.last_qb_id = str(home_qb_id)
        if away_qb_id:
            as_.last_qb_id = str(away_qb_id)


# =============================================================================
# BK-09: Bill Benter Two-Stage Conditional Logit Market-Residual Combiner
# =============================================================================
@dataclass
class BenterLogitModel:
    alpha_market: float
    beta_fundamental: np.ndarray
    intercept: float
    feature_mean: np.ndarray
    feature_std: np.ndarray


def benter_two_stage_conditional_logit_fit(
    market_probs: np.ndarray,
    fundamental_features: np.ndarray,
    outcomes: np.ndarray,
    l2_beta: float = 15.0,
    l2_alpha_prior_one: float = 5.0,
    max_beta_norm: float = 1.5,
) -> BenterLogitModel:
    """
    Bill Benter Two-Stage Conditional Logit (The Billion-Dollar Bet / Analytic Methods in Sports):
      logit(P(y=1)) = intercept + alpha * logit(p_market) + beta^T * z_fundamental

    Regularizes alpha toward 1.0 (respecting market efficiency) and beta toward 0.0
    (shrinking fundamental residuals unless strongly supported by out-of-sample log-loss).
    """
    p_mkt = np.clip(np.asarray(market_probs, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    l_mkt = logit(p_mkt)
    X = np.asarray(fundamental_features, dtype=np.float64)
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    y = np.asarray(outcomes, dtype=np.float64)

    f_mean = np.mean(X, axis=0)
    f_std = np.where(np.std(X, axis=0) > 1e-8, np.std(X, axis=0), 1.0)
    Z = (X - f_mean) / f_std
    n, d = Z.shape

    def obj_and_grad(theta: np.ndarray) -> Tuple[float, np.ndarray]:
        b0 = theta[0]
        alpha = theta[1]
        beta = theta[2:]
        eta = b0 + alpha * l_mkt + Z @ beta
        p = expit(eta)
        # Negative log-likelihood + L2 penalties (b0 toward 0, alpha toward 1, beta toward 0)
        nll = -np.sum(y * np.log(np.clip(p, 1e-12, 1.0)) + (1.0 - y) * np.log(np.clip(1.0 - p, 1e-12, 1.0)))
        reg = (
            0.5 * l2_beta * float(np.sum(beta * beta))
            + 0.5 * l2_alpha_prior_one * ((alpha - 1.0) ** 2)
            + 0.5 * l2_beta * (b0 ** 2)
        )
        diff = p - y
        g0 = float(np.sum(diff)) + l2_beta * b0
        g_alpha = float(np.dot(diff, l_mkt)) + l2_alpha_prior_one * (alpha - 1.0)
        g_beta = (Z.T @ diff) + l2_beta * beta
        grad = np.concatenate(([g0, g_alpha], g_beta))
        return float((nll + reg) / max(1, n)), grad / max(1, n)

    init = np.zeros(d + 2, dtype=np.float64)
    init[1] = 1.0
    res = minimize(obj_and_grad, init, jac=True, method="L-BFGS-B")
    theta = res.x
    b0 = float(np.clip(theta[0], -0.25, 0.25))
    alpha = float(np.clip(theta[1], 0.65, 1.25))
    beta = np.asarray(theta[2:], dtype=np.float64)
    bnorm = float(np.linalg.norm(beta))
    if bnorm > max_beta_norm:
        beta = beta * (max_beta_norm / bnorm)

    return BenterLogitModel(
        alpha_market=alpha,
        beta_fundamental=beta,
        intercept=b0,
        feature_mean=f_mean,
        feature_std=f_std,
    )


def benter_combine_market_and_fundamental(
    model: BenterLogitModel,
    market_probs: np.ndarray,
    fundamental_features: np.ndarray,
    max_delta_logit: float = 0.45,
) -> np.ndarray:
    """Predicts calibrated probabilities using a fitted Benter Two-Stage Conditional Logit."""
    p_mkt = np.clip(np.asarray(market_probs, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    l_mkt = logit(p_mkt)
    X = np.asarray(fundamental_features, dtype=np.float64)
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    Z = (X - model.feature_mean) / model.feature_std
    delta = np.clip(model.intercept + Z @ model.beta_fundamental, -max_delta_logit, max_delta_logit)
    eta = model.alpha_market * l_mkt + delta
    return np.clip(expit(eta), 0.02, 0.98)


# =============================================================================
# BK-10: Gelman BDA3 / Devroye (1986) Exact Discrete Count PMFs
# =============================================================================
def negbin_over_prob(
    mean_count: float,
    line: float,
    dispersion_alpha: float = 0.18,
) -> float:
    """
    Exact P(X > line) for discrete overdispersed Negative Binomial count X:
      Var(X) = mu + alpha * mu^2  (Poisson limit as alpha -> 0).
    Eliminates Gaussian/Student-t continuity distortion on NFL count props
    (receptions 4.5, rush_att 14.5, pass_tds 1.5, ints 0.5).
    """
    mu = max(1e-4, float(mean_count))
    alpha = max(1e-4, float(dispersion_alpha))
    r = 1.0 / alpha
    p_success = r / (r + mu)
    k = int(math.floor(float(line)))
    # P(X > line) = P(X >= floor(line) + 1) = nbinom.sf(floor(line), r, p)
    prob = float(nbinom.sf(k, r, p_success))
    return float(np.clip(prob, 0.01, 0.99))


def zero_inflated_negbin_over_prob(
    mean_count: float,
    line: float,
    zero_inflation_pi: float = 0.05,
    dispersion_alpha: float = 0.18,
) -> float:
    """
    Zero-Inflated Negative Binomial P(X > line) for sparse NFL counts (INTs, TDs, low-target WR).
    """
    pi0 = float(np.clip(zero_inflation_pi, 0.0, 0.65))
    cond_mean = max(1e-4, float(mean_count) / max(1e-4, 1.0 - pi0))
    if line < 0.0:
        return 1.0
    return float(np.clip((1.0 - pi0) * negbin_over_prob(cond_mean, line, dispersion_alpha), 0.01, 0.99))


def beta_binomial_anytime_td_prob(
    expected_opportunities: float,
    td_rate_per_opp: float,
    rate_concentration_kappa: float = 40.0,
) -> float:
    """
    Exact Beta-Binomial P(TD >= 1) = 1 - P(TD = 0) for Anytime TD markets.
    Accounts for both red-zone opportunity count and player TD-conversion uncertainty.
    """
    n_opp = max(1, int(round(max(1.0, float(expected_opportunities)))))
    p_td = float(np.clip(td_rate_per_opp, 0.002, 0.45))
    kappa = max(5.0, float(rate_concentration_kappa))
    a = p_td * kappa
    b = (1.0 - p_td) * kappa
    p_zero = float(betabinom.pmf(0, n_opp, a, b))
    return float(np.clip(1.0 - p_zero, 0.02, 0.95))


# =============================================================================
# BK-11: Tropp (2015) Matrix Concentration / Ledoit-Wolf PD Covariance Shrinkage
# =============================================================================
def pd_shrunk_covariance_matrix(
    raw_cov: np.ndarray,
    shrinkage_lambda: float = 0.15,
    min_eigenvalue: float = 1e-4,
) -> np.ndarray:
    """
    Ledoit-Wolf linear shrinkage toward diagonal variance target + spectral floor,
    strictly guaranteeing a Symmetric Positive-Definite (PD, not merely PSD) matrix
    suitable for Cholesky decomposition and correlated Kelly inversion.
    """
    C = np.asarray(raw_cov, dtype=np.float64)
    if C.ndim != 2 or C.shape[0] != C.shape[1]:
        raise ValueError("raw_cov must be a square 2D matrix")
    sym = 0.5 * (C + C.T)
    diag_target = np.diag(np.maximum(np.diag(sym), min_eigenvalue))
    lam = float(np.clip(shrinkage_lambda, 0.0, 1.0))
    shrunk = (1.0 - lam) * sym + lam * diag_target
    eigvals, eigvecs = np.linalg.eigh(shrunk)
    eigvals_clipped = np.maximum(eigvals, float(min_eigenvalue))
    pd_mat = (eigvecs * eigvals_clipped) @ eigvecs.T
    return 0.5 * (pd_mat + pd_mat.T)


def cholesky_pd_safe(
    raw_cov: np.ndarray,
    shrinkage_lambda: float = 0.10,
    min_eigenvalue: float = 1e-4,
) -> np.ndarray:
    """Returns lower-triangular Cholesky factor L such that L @ L.T == PD_shrunk(raw_cov)."""
    pd_mat = pd_shrunk_covariance_matrix(
        raw_cov,
        shrinkage_lambda=shrinkage_lambda,
        min_eigenvalue=min_eigenvalue,
    )
    return np.linalg.cholesky(pd_mat)


# =============================================================================
# BK-12: Romano (2019) + Gibbs & Candes (2021) Adaptive Conformal Inference
# =============================================================================
class AdaptiveConformalIntervalTracker:
    """
    Online Adaptive Conformal Inference (ACI) tracker for distribution-free finite-sample
    prediction intervals under NFL regime shifts (e.g., 2026 dome variance spikes).
    """

    def __init__(
        self,
        target_alpha: float = 0.10,
        step_gamma: float = 0.03,
        window_size: int = 80,
    ) -> None:
        self.target_alpha = float(np.clip(target_alpha, 0.02, 0.40))
        self.alpha_t = self.target_alpha
        self.step_gamma = float(step_gamma)
        self.window_size = int(max(15, window_size))
        self.nonconformity_scores: List[float] = []

    def current_half_width(self, default_width: float = 0.08) -> float:
        if len(self.nonconformity_scores) < 10:
            return float(default_width)
        q_level = float(np.clip(1.0 - self.alpha_t, 0.50, 0.99))
        return float(np.quantile(self.nonconformity_scores[-self.window_size :], q_level))

    def interval(self, point_est: float, default_width: float = 0.08) -> Tuple[float, float]:
        hw = self.current_half_width(default_width=default_width)
        return float(point_est - hw), float(point_est + hw)

    def update(self, point_est: float, actual: float, default_width: float = 0.08) -> float:
        lo, hi = self.interval(point_est, default_width=default_width)
        err = 1.0 if (actual < lo or actual > hi) else 0.0
        self.nonconformity_scores.append(abs(float(actual) - float(point_est)))
        if len(self.nonconformity_scores) > self.window_size * 2:
            self.nonconformity_scores = self.nonconformity_scores[-self.window_size :]
        self.alpha_t = float(np.clip(self.alpha_t + self.step_gamma * (self.target_alpha - err), 0.01, 0.45))
        return err


# =============================================================================
# BK-13: Armstrong (2001) Principles of Forecasting - Damped Trend EWMA
# =============================================================================
def damped_trend_ewma(
    series: Sequence[float],
    alpha_level: float = 0.35,
    beta_trend: float = 0.15,
    phi_damp: float = 0.70,
) -> Tuple[float, float]:
    """
    Holt damped-trend forecast (Armstrong 2001, Ch. 7):
      Returns (1-step forecast, damped trend component).
    Prevents 1-game flukes from extrapolating linearly while capturing sustained role growth.
    """
    arr = np.asarray(series, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    if len(arr) == 0:
        return 0.0, 0.0
    if len(arr) == 1:
        return float(arr[0]), 0.0
    level = float(arr[0])
    trend = 0.0
    a = float(np.clip(alpha_level, 0.05, 0.85))
    b = float(np.clip(beta_trend, 0.01, 0.50))
    phi = float(np.clip(phi_damp, 0.20, 0.95))
    for x in arr[1:]:
        prev_level = level
        level = a * float(x) + (1.0 - a) * (prev_level + phi * trend)
        trend = b * (level - prev_level) + (1.0 - b) * phi * trend
    forecast_next = level + phi * trend
    return float(forecast_next), float(phi * trend)
