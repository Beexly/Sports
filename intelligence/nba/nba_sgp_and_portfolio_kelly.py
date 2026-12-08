"""
intelligence/nba/nba_sgp_and_portfolio_kelly.py

NBA Wave 3 Same-Game Parlay (SGP) D-Vine Copula & Simultaneous Correlated
Portfolio CVaR-Kelly Optimizer.

Implements:
  - Both-Teams D-Vine Copula SGP (BK-566, arXiv:2602.10385):
      Models joint leg dependencies across both teams (pace, blowout/foul-out,
      teammate usage negative correlation, opponent pace positive correlation)
      via Gaussian and Student-t D-Vine pair-copulas with Quasi-Monte Carlo
      (Sobol) Rosenblatt inverse sampling.
      Strictly shadow_only=True and publish_official_picks_allowed=False.
  - Simultaneous Correlated Portfolio CVaR-Kelly (BK-164):
      Optimizes fractional Kelly stakes simultaneously across the full game +
      prop covariance matrix Sigma, enforcing zero/negative-EV exclusion,
      single-bet fractional Kelly bounds, per-game exposure caps, total
      portfolio exposure cap, and Rockafellar-Uryasev CVaR tail-risk constraint.

Pure 7-bit ASCII only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from scipy import optimize, stats


def _clip_prob(p: float, eps: float = 1e-6) -> float:
    return max(eps, min(1.0 - eps, float(p)))


def _clip_corr(rho: float, eps: float = 1e-4) -> float:
    return max(-1.0 + eps, min(1.0 - eps, float(rho)))


def _project_to_correlation_matrix(mat: np.ndarray, min_eig: float = 1e-4) -> np.ndarray:
    """Project a symmetric matrix to the nearest valid correlation matrix."""
    A = 0.5 * (np.asarray(mat, dtype=np.float64) + np.asarray(mat, dtype=np.float64).T)
    n = A.shape[0]
    if n == 0:
        return A
    if n == 1:
        return np.array([[1.0]], dtype=np.float64)
    eigvals, eigvecs = np.linalg.eigh(A)
    eigvals = np.maximum(eigvals, min_eig)
    psd = (eigvecs * eigvals) @ eigvecs.T
    d = np.sqrt(np.maximum(np.diag(psd), 1e-12))
    corr = psd / np.outer(d, d)
    corr = 0.5 * (corr + corr.T)
    np.fill_diagonal(corr, 1.0)
    return np.clip(corr, -0.9999, 0.9999)


def _project_to_psd_matrix(mat: np.ndarray, min_eig: float = 1e-8) -> np.ndarray:
    """Project a symmetric matrix to positive semidefinite."""
    A = 0.5 * (np.asarray(mat, dtype=np.float64) + np.asarray(mat, dtype=np.float64).T)
    if A.shape[0] == 0:
        return A
    eigvals, eigvecs = np.linalg.eigh(A)
    eigvals = np.maximum(eigvals, min_eig)
    psd = (eigvecs * eigvals) @ eigvecs.T
    return 0.5 * (psd + psd.T)


# ============================================================================
# 1. Both-Teams D-Vine Copula SGP (BK-566, arXiv:2602.10385)
# ============================================================================


@dataclass(frozen=True)
class SgpLeg:
    """Single leg of a Both-Teams NBA Same-Game Parlay."""

    leg_id: str
    team: str
    player_id: str
    market: str
    side: str  # "over" or "under"
    prob: float
    decimal_odds: float = 1.9090909090909092

    def __post_init__(self) -> None:
        side_norm = self.side.strip().lower()
        if side_norm not in {"over", "under"}:
            raise ValueError(f"SgpLeg.side must be 'over' or 'under', got {self.side!r}")
        if not (0.0 < float(self.prob) < 1.0):
            raise ValueError(f"SgpLeg.prob must be in (0, 1), got {self.prob}")
        if float(self.decimal_odds) <= 1.0:
            raise ValueError(f"SgpLeg.decimal_odds must be > 1.0, got {self.decimal_odds}")

    @property
    def side_sign(self) -> float:
        return 1.0 if self.side.strip().lower() == "over" else -1.0


@dataclass(frozen=True)
class BothTeamsSgpDependenceConfig:
    """
    Configuration for Both-Teams D-Vine Copula SGP (BK-566, arXiv:2602.10385).

    Strictly shadow-only: shadow_only=True and publish_official_picks_allowed=False
    are invariant safety locks and cannot be overridden.
    """

    pace_corr: float = 0.18
    blowout_foulout_corr: float = 0.12
    teammate_usage_negative_corr: float = -0.24
    opponent_pace_positive_corr: float = 0.16
    same_player_corr: float = 0.55
    copula_family: str = "student_t"  # "gaussian" or "student_t"
    student_t_df: float = 5.0
    n_draws: int = 8192
    use_qmc: bool = True
    seed: int = 20261204
    shadow_only: bool = True
    publish_official_picks_allowed: bool = False

    def __post_init__(self) -> None:
        if self.shadow_only is not True:
            raise ValueError("BK-566 Both-Teams D-Vine SGP is strictly shadow_only=True")
        if self.publish_official_picks_allowed is not False:
            raise ValueError(
                "BK-566 Both-Teams D-Vine SGP forbids official publishing "
                "(publish_official_picks_allowed must remain False)"
            )
        fam = self.copula_family.strip().lower()
        if fam not in {"gaussian", "student_t"}:
            raise ValueError(f"Unsupported copula_family={self.copula_family!r}")
        if float(self.student_t_df) <= 2.0:
            raise ValueError("student_t_df must be > 2.0")
        if int(self.n_draws) < 128:
            raise ValueError("n_draws must be >= 128")


def build_both_teams_leg_correlation_matrix(
    legs: Sequence[SgpLeg],
    config: Optional[BothTeamsSgpDependenceConfig] = None,
    custom_stat_corr_matrix: Optional[np.ndarray] = None,
) -> np.ndarray:
    """
    Construct the d x d signed correlation matrix across both teams' SGP legs.

    In underlying stat space:
      - Same player (different markets): positive correlation (same_player_corr + 0.2 * pace_corr).
      - Teammates (same team, different players): teammate_usage_negative_corr +
        0.35 * pace_corr + 0.25 * blowout_foulout_corr.
      - Opponents (different teams): opponent_pace_positive_corr +
        0.50 * pace_corr + 0.25 * blowout_foulout_corr.
    Each off-diagonal entry is then multiplied by side_sign[i] * side_sign[j]
    (+1 for over, -1 for under) and projected to the nearest valid correlation matrix.
    """
    cfg = config or BothTeamsSgpDependenceConfig()
    d = len(legs)
    if d == 0:
        raise ValueError("At least 1 leg is required")
    if d == 1:
        return np.array([[1.0]], dtype=np.float64)

    signs = np.array([leg.side_sign for leg in legs], dtype=np.float64)

    if custom_stat_corr_matrix is not None:
        R_stat = np.asarray(custom_stat_corr_matrix, dtype=np.float64)
        if R_stat.shape != (d, d):
            raise ValueError(f"Expected custom_stat_corr_matrix shape {(d, d)}, got {R_stat.shape}")
        R_signed = R_stat * np.outer(signs, signs)
        np.fill_diagonal(R_signed, 1.0)
        return _project_to_correlation_matrix(R_signed)

    R_signed = np.eye(d, dtype=np.float64)
    for i in range(d):
        for j in range(i + 1, d):
            li = legs[i]
            lj = legs[j]
            if li.player_id == lj.player_id:
                stat_rho = cfg.same_player_corr + 0.20 * cfg.pace_corr
            elif li.team == lj.team:
                stat_rho = (
                    cfg.teammate_usage_negative_corr
                    + 0.35 * cfg.pace_corr
                    + 0.25 * cfg.blowout_foulout_corr
                )
            else:
                stat_rho = (
                    cfg.opponent_pace_positive_corr
                    + 0.50 * cfg.pace_corr
                    + 0.25 * cfg.blowout_foulout_corr
                )
            signed_rho = _clip_corr(stat_rho * signs[i] * signs[j])
            R_signed[i, j] = signed_rho
            R_signed[j, i] = signed_rho

    return _project_to_correlation_matrix(R_signed)


def dvine_partial_correlations_from_matrix(corr_matrix: np.ndarray) -> List[List[float]]:
    """
    Compute exact D-Vine partial correlations for trees k = 1 .. d-1 using
    Schur complements on the correlation matrix.

    Returns a list of length d - 1 where tree_rhos[k - 1] has length d - k,
    containing rho_{i, i+k | i+1..i+k-1} for i = 0 .. d - k - 1.
    """
    R = _project_to_correlation_matrix(corr_matrix)
    d = R.shape[0]
    if d <= 1:
        return []

    trees: List[List[float]] = []
    for k in range(1, d):
        level: List[float] = []
        for i in range(d - k):
            j = i + k
            if k == 1:
                rho = float(R[i, j])
            else:
                cond_idx = list(range(i + 1, j))
                pair_idx = [i, j]
                R_pp = R[np.ix_(pair_idx, pair_idx)]
                R_ps = R[np.ix_(pair_idx, cond_idx)]
                R_ss = R[np.ix_(cond_idx, cond_idx)]
                inv_ss_sp = np.linalg.solve(R_ss, R_ps.T)
                cond_cov = R_pp - R_ps @ inv_ss_sp
                denom = math.sqrt(max(1e-12, float(cond_cov[0, 0]) * float(cond_cov[1, 1])))
                rho = float(cond_cov[0, 1]) / denom
            level.append(_clip_corr(rho))
        trees.append(level)
    return trees


def _h_gaussian(u: np.ndarray, v: np.ndarray, rho: float) -> np.ndarray:
    r = _clip_corr(rho)
    zu = stats.norm.ppf(np.clip(u, 1e-6, 1.0 - 1e-6))
    zv = stats.norm.ppf(np.clip(v, 1e-6, 1.0 - 1e-6))
    denom = math.sqrt(max(1e-8, 1.0 - r * r))
    return np.clip(stats.norm.cdf((zu - r * zv) / denom), 1e-6, 1.0 - 1e-6)


def _h_inv_gaussian(w: np.ndarray, v: np.ndarray, rho: float) -> np.ndarray:
    r = _clip_corr(rho)
    zw = stats.norm.ppf(np.clip(w, 1e-6, 1.0 - 1e-6))
    zv = stats.norm.ppf(np.clip(v, 1e-6, 1.0 - 1e-6))
    return np.clip(stats.norm.cdf(r * zv + math.sqrt(max(1e-8, 1.0 - r * r)) * zw), 1e-6, 1.0 - 1e-6)


def _h_student_t(u: np.ndarray, v: np.ndarray, rho: float, df: float) -> np.ndarray:
    r = _clip_corr(rho)
    tu = stats.t.ppf(np.clip(u, 1e-6, 1.0 - 1e-6), df=df)
    tv = stats.t.ppf(np.clip(v, 1e-6, 1.0 - 1e-6), df=df)
    scale = np.sqrt(np.maximum(1e-10, (df + tv * tv) * (1.0 - r * r) / (df + 1.0)))
    return np.clip(stats.t.cdf((tu - r * tv) / scale, df=df + 1.0), 1e-6, 1.0 - 1e-6)


def _h_inv_student_t(w: np.ndarray, v: np.ndarray, rho: float, df: float) -> np.ndarray:
    r = _clip_corr(rho)
    tw = stats.t.ppf(np.clip(w, 1e-6, 1.0 - 1e-6), df=df + 1.0)
    tv = stats.t.ppf(np.clip(v, 1e-6, 1.0 - 1e-6), df=df)
    scale = np.sqrt(np.maximum(1e-10, (df + tv * tv) * (1.0 - r * r) / (df + 1.0)))
    return np.clip(stats.t.cdf(r * tv + scale * tw, df=df), 1e-6, 1.0 - 1e-6)


def sample_dvine_copula(
    corr_matrix: np.ndarray,
    n_draws: int = 8192,
    family: str = "student_t",
    df: float = 5.0,
    use_qmc: bool = True,
    seed: int = 20261204,
) -> np.ndarray:
    """
    Sample n_draws x d correlated uniform variables U in (0, 1)^d from a
    Gaussian or Student-t D-Vine copula via Aas et al. (2009) Algorithm 2
    (Rosenblatt inverse transform).
    """
    R = _project_to_correlation_matrix(corr_matrix)
    d = R.shape[0]
    fam = family.strip().lower()
    if fam not in {"gaussian", "student_t"}:
        raise ValueError(f"Unsupported D-Vine copula family {family!r}")

    if use_qmc:
        sampler = stats.qmc.Sobol(d=d, scramble=True, seed=int(seed))
        m_pow = int(math.ceil(math.log2(max(2, int(n_draws)))))
        W = sampler.random_base2(m=m_pow)[: int(n_draws)]
    else:
        rng = np.random.default_rng(int(seed))
        W = rng.uniform(1e-6, 1.0 - 1e-6, size=(int(n_draws), d))
    W = np.clip(W, 1e-6, 1.0 - 1e-6)

    if d == 1:
        return W

    trees = dvine_partial_correlations_from_matrix(R)
    n = W.shape[0]
    U = np.empty((n, d), dtype=np.float64)
    U[:, 0] = W[:, 0]

    # prev_left[m] = F(X_{i-1-m} | X_{i-m}, ..., X_{i-1}) for m = 0..i-2
    prev_left: List[np.ndarray] = [U[:, 0].copy()]

    for i in range(1, d):
        z = W[:, i].copy()
        # Backward Rosenblatt pass through trees k = i .. 1
        for k in range(i, 0, -1):
            rho = trees[k - 1][i - k]
            v_cond = prev_left[k - 1]
            if fam == "gaussian":
                z = _h_inv_gaussian(z, v_cond, rho)
            else:
                z = _h_inv_student_t(z, v_cond, rho, df=df + (k - 1))
        U[:, i] = z

        if i < d - 1:
            new_left: List[np.ndarray] = [U[:, i].copy()]
            cur_right = U[:, i].copy()
            for k in range(1, i + 1):
                rho = trees[k - 1][i - k]
                v_left = prev_left[k - 1]
                if fam == "gaussian":
                    nl = _h_gaussian(v_left, cur_right, rho)
                    cur_right = _h_gaussian(cur_right, v_left, rho)
                else:
                    df_k = df + (k - 1)
                    nl = _h_student_t(v_left, cur_right, rho, df=df_k)
                    cur_right = _h_student_t(cur_right, v_left, rho, df=df_k)
                new_left.append(nl)
            prev_left = new_left

    return np.clip(U, 1e-6, 1.0 - 1e-6)


@dataclass(frozen=True)
class BothTeamsSgpResult:
    """Result of Both-Teams D-Vine Copula SGP evaluation (strictly shadow-only)."""

    joint_prob: float
    naive_independent_prob: float
    correlation_multiplier: float
    fair_decimal_odds: float
    empirical_leg_probs: Tuple[float, ...]
    corr_matrix: np.ndarray
    partial_correlations: List[List[float]]
    copula_family: str
    n_draws: int
    shadow_only: bool = True
    publish_official_picks_allowed: bool = False
    kernel_id: str = "BK-566"
    arxiv_ref: str = "arXiv:2602.10385"

    def __post_init__(self) -> None:
        if self.shadow_only is not True or self.publish_official_picks_allowed is not False:
            raise ValueError("BK-566 BothTeamsSgpResult must remain strictly shadow_only=True")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kernel_id": self.kernel_id,
            "arxiv_ref": self.arxiv_ref,
            "shadow_only": self.shadow_only,
            "publish_official_picks_allowed": self.publish_official_picks_allowed,
            "copula_family": self.copula_family,
            "n_draws": self.n_draws,
            "joint_prob": round(self.joint_prob, 6),
            "naive_independent_prob": round(self.naive_independent_prob, 6),
            "correlation_multiplier": round(self.correlation_multiplier, 6),
            "fair_decimal_odds": round(self.fair_decimal_odds, 4),
            "empirical_leg_probs": [round(p, 6) for p in self.empirical_leg_probs],
            "corr_matrix": np.round(self.corr_matrix, 6).tolist(),
            "partial_correlations": [
                [round(r, 6) for r in lvl] for lvl in self.partial_correlations
            ],
        }


def evaluate_both_teams_dvine_sgp(
    legs: Sequence[SgpLeg],
    config: Optional[BothTeamsSgpDependenceConfig] = None,
    custom_stat_corr_matrix: Optional[np.ndarray] = None,
) -> BothTeamsSgpResult:
    """
    BK-566 (arXiv:2602.10385): Evaluate a Both-Teams NBA Same-Game Parlay using
    Gaussian or Student-t D-Vine pair-copulas.

    Each leg i hits when U[:, i] > 1.0 - prob_i (upper tail of signed latent U).
    Strictly shadow_only=True and publish_official_picks_allowed=False.
    """
    cfg = config or BothTeamsSgpDependenceConfig()
    if cfg.shadow_only is not True or cfg.publish_official_picks_allowed is not False:
        raise ValueError("BK-566 SGP cannot be run with publishing enabled")

    R = build_both_teams_leg_correlation_matrix(
        legs=legs,
        config=cfg,
        custom_stat_corr_matrix=custom_stat_corr_matrix,
    )
    trees = dvine_partial_correlations_from_matrix(R)
    U = sample_dvine_copula(
        corr_matrix=R,
        n_draws=cfg.n_draws,
        family=cfg.copula_family,
        df=cfg.student_t_df,
        use_qmc=cfg.use_qmc,
        seed=cfg.seed,
    )

    probs = np.array([_clip_prob(leg.prob) for leg in legs], dtype=np.float64)
    thresholds = 1.0 - probs
    hits = U > thresholds[None, :]
    joint_prob = float(np.mean(np.all(hits, axis=1)))
    naive_prob = float(np.prod(probs))
    corr_mult = joint_prob / max(1e-9, naive_prob)
    fair_odds = 1.0 / max(1e-6, joint_prob)
    empirical_probs = tuple(float(np.mean(hits[:, i])) for i in range(len(legs)))

    return BothTeamsSgpResult(
        joint_prob=joint_prob,
        naive_independent_prob=naive_prob,
        correlation_multiplier=corr_mult,
        fair_decimal_odds=fair_odds,
        empirical_leg_probs=empirical_probs,
        corr_matrix=R,
        partial_correlations=trees,
        copula_family=cfg.copula_family.strip().lower(),
        n_draws=U.shape[0],
        shadow_only=True,
        publish_official_picks_allowed=False,
    )


# ============================================================================
# 2. Simultaneous Correlated Portfolio CVaR-Kelly (BK-164)
# ============================================================================


@dataclass(frozen=True)
class PortfolioBetCandidate:
    """Candidate NBA game or player-prop bet for portfolio CVaR-Kelly sizing."""

    bet_id: str
    game_id: str
    win_prob: float
    decimal_odds: float
    market_type: str = "game"

    def __post_init__(self) -> None:
        if not (0.0 < float(self.win_prob) < 1.0):
            raise ValueError(f"win_prob must be in (0, 1), got {self.win_prob}")
        if float(self.decimal_odds) <= 1.0:
            raise ValueError(f"decimal_odds must be > 1.0, got {self.decimal_odds}")

    @property
    def net_odds(self) -> float:
        return float(self.decimal_odds) - 1.0

    @property
    def expected_return(self) -> float:
        return float(self.win_prob) * float(self.decimal_odds) - 1.0

    @property
    def return_std(self) -> float:
        p = float(self.win_prob)
        return math.sqrt(max(1e-12, p * (1.0 - p))) * float(self.decimal_odds)

    @property
    def single_kelly_fraction(self) -> float:
        ev = self.expected_return
        if ev <= 0.0:
            return 0.0
        return ev / self.net_odds


@dataclass(frozen=True)
class PortfolioCvarKellyConfig:
    """Configuration for BK-164 Simultaneous Correlated Portfolio CVaR-Kelly."""

    kelly_fraction: float = 0.25
    max_single_bet_fraction: float = 0.05
    max_game_exposure: float = 0.08
    max_total_exposure: float = 0.30
    cvar_alpha: float = 0.95
    max_cvar_loss: float = 0.10
    n_scenarios: int = 2048
    seed: int = 20261204
    copula_family: str = "gaussian"
    student_t_df: float = 6.0

    def __post_init__(self) -> None:
        if not (0.0 < float(self.kelly_fraction) <= 1.0):
            raise ValueError("kelly_fraction must be in (0, 1]")
        if not (0.0 < float(self.cvar_alpha) < 1.0):
            raise ValueError("cvar_alpha must be in (0, 1)")
        if float(self.max_single_bet_fraction) < 0.0:
            raise ValueError("max_single_bet_fraction must be >= 0")
        if float(self.max_game_exposure) < 0.0:
            raise ValueError("max_game_exposure must be >= 0")
        if float(self.max_total_exposure) < 0.0:
            raise ValueError("max_total_exposure must be >= 0")
        if float(self.max_cvar_loss) <= 0.0:
            raise ValueError("max_cvar_loss must be > 0")


@dataclass(frozen=True)
class PortfolioCvarKellyResult:
    """Output of BK-164 Simultaneous Correlated Portfolio CVaR-Kelly."""

    stakes: Dict[str, float]
    stakes_vector: np.ndarray
    excluded_bet_ids: List[str]
    expected_return: float
    portfolio_variance: float
    portfolio_std: float
    expected_log_growth: float
    cvar_loss: float
    var_loss: float
    total_exposure: float
    game_exposures: Dict[str, float]
    cvar_constraint_satisfied: bool
    game_caps_satisfied: bool
    total_cap_satisfied: bool
    kernel_id: str = "BK-164"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kernel_id": self.kernel_id,
            "stakes": {k: round(v, 6) for k, v in self.stakes.items()},
            "excluded_bet_ids": list(self.excluded_bet_ids),
            "expected_return": round(self.expected_return, 6),
            "portfolio_variance": round(self.portfolio_variance, 6),
            "portfolio_std": round(self.portfolio_std, 6),
            "expected_log_growth": round(self.expected_log_growth, 6),
            "cvar_loss": round(self.cvar_loss, 6),
            "var_loss": round(self.var_loss, 6),
            "total_exposure": round(self.total_exposure, 6),
            "game_exposures": {k: round(v, 6) for k, v in self.game_exposures.items()},
            "cvar_constraint_satisfied": self.cvar_constraint_satisfied,
            "game_caps_satisfied": self.game_caps_satisfied,
            "total_cap_satisfied": self.total_cap_satisfied,
        }


def _compute_exact_var_cvar(losses: np.ndarray, alpha: float) -> Tuple[float, float]:
    """Compute exact empirical VaR_alpha and Rockafellar-Uryasev CVaR_alpha of loss."""
    if losses.size == 0:
        return 0.0, 0.0
    eta = float(np.quantile(losses, alpha))
    excess = np.maximum(0.0, losses - eta)
    cvar = eta + float(np.mean(excess)) / max(1e-9, 1.0 - alpha)
    return eta, cvar


def _generate_correlated_bernoulli_returns(
    win_probs: np.ndarray,
    decimal_odds: np.ndarray,
    corr_matrix: np.ndarray,
    n_scenarios: int,
    seed: int,
    copula_family: str = "gaussian",
    student_t_df: float = 6.0,
) -> np.ndarray:
    """Generate S x m correlated Bernoulli net-return matrix R_{s,i} in {d_i - 1, -1}."""
    m = len(win_probs)
    R_corr = _project_to_correlation_matrix(corr_matrix)
    L = np.linalg.cholesky(R_corr)

    sampler = stats.qmc.Sobol(d=m, scramble=True, seed=int(seed))
    m_pow = int(math.ceil(math.log2(max(2, int(n_scenarios)))))
    U_ind = np.clip(sampler.random_base2(m=m_pow)[: int(n_scenarios)], 1e-6, 1.0 - 1e-6)
    Z = stats.norm.ppf(U_ind) @ L.T

    fam = copula_family.strip().lower()
    if fam == "student_t":
        rng = np.random.default_rng(int(seed) + 17)
        chi = rng.chisquare(df=student_t_df, size=(Z.shape[0], 1))
        T_draws = Z / np.sqrt(chi / student_t_df)
        thr = stats.t.ppf(1.0 - np.clip(win_probs, 1e-6, 1.0 - 1e-6), df=student_t_df)
        wins = T_draws > thr[None, :]
    else:
        thr = stats.norm.ppf(1.0 - np.clip(win_probs, 1e-6, 1.0 - 1e-6))
        wins = Z > thr[None, :]

    net_odds = decimal_odds - 1.0
    returns = np.where(wins, net_odds[None, :], -1.0)
    return returns.astype(np.float64)


def optimize_correlated_cvar_kelly(
    candidates: Sequence[PortfolioBetCandidate],
    cov_or_corr_matrix: np.ndarray,
    config: Optional[PortfolioCvarKellyConfig] = None,
    *,
    is_corr_matrix: bool = False,
) -> PortfolioCvarKellyResult:
    """
    BK-164: Simultaneous Correlated Portfolio CVaR-Kelly Optimizer.

    Solves simultaneously across the full game + prop covariance matrix Sigma:
        max_{w >= 0}  mu^T w - (1 / (2 * kelly_fraction)) * w^T Sigma w
    subject to:
        - w_i = 0 for all zero/negative-EV bets (mu_i <= 0)
        - 0 <= w_i <= min(max_single_bet_fraction, kelly_fraction * single_kelly_i)
        - sum_{i in game g} w_i <= max_game_exposure  for every game_id g
        - sum_i w_i <= max_total_exposure
        - CVaR_{alpha}(-R w) <= max_cvar_loss
    """
    cfg = config or PortfolioCvarKellyConfig()
    n = len(candidates)
    if n == 0:
        raise ValueError("At least 1 bet candidate is required")

    M = np.asarray(cov_or_corr_matrix, dtype=np.float64)
    if M.shape != (n, n):
        raise ValueError(f"Expected matrix shape {(n, n)}, got {M.shape}")

    stds = np.array([c.return_std for c in candidates], dtype=np.float64)
    if is_corr_matrix:
        corr_full = _project_to_correlation_matrix(M)
        sigma_full = np.outer(stds, stds) * corr_full
    else:
        sigma_full = _project_to_psd_matrix(M)
        denom = np.outer(stds, stds)
        corr_full = _project_to_correlation_matrix(sigma_full / np.maximum(denom, 1e-12))

    evs = np.array([c.expected_return for c in candidates], dtype=np.float64)
    active_idx = [i for i in range(n) if evs[i] > 1e-9]
    excluded_ids = [candidates[i].bet_id for i in range(n) if i not in active_idx]

    if not active_idx:
        zeros = np.zeros(n, dtype=np.float64)
        return PortfolioCvarKellyResult(
            stakes={c.bet_id: 0.0 for c in candidates},
            stakes_vector=zeros,
            excluded_bet_ids=excluded_ids,
            expected_return=0.0,
            portfolio_variance=0.0,
            portfolio_std=0.0,
            expected_log_growth=0.0,
            cvar_loss=0.0,
            var_loss=0.0,
            total_exposure=0.0,
            game_exposures={c.game_id: 0.0 for c in candidates},
            cvar_constraint_satisfied=True,
            game_caps_satisfied=True,
            total_cap_satisfied=True,
        )

    m = len(active_idx)
    active_cands = [candidates[i] for i in active_idx]
    mu = evs[active_idx]
    Sigma = _project_to_psd_matrix(sigma_full[np.ix_(active_idx, active_idx)])
    corr_act = _project_to_correlation_matrix(corr_full[np.ix_(active_idx, active_idx)])

    win_probs = np.array([c.win_prob for c in active_cands], dtype=np.float64)
    dec_odds = np.array([c.decimal_odds for c in active_cands], dtype=np.float64)
    returns = _generate_correlated_bernoulli_returns(
        win_probs=win_probs,
        decimal_odds=dec_odds,
        corr_matrix=corr_act,
        n_scenarios=cfg.n_scenarios,
        seed=cfg.seed,
        copula_family=cfg.copula_family,
        student_t_df=cfg.student_t_df,
    )

    upper_bounds = [
        min(
            float(cfg.max_single_bet_fraction),
            float(cfg.kelly_fraction) * c.single_kelly_fraction,
        )
        for c in active_cands
    ]
    # Decision vector x = [w_0, ..., w_{m-1}, eta]
    bounds = [(0.0, ub) for ub in upper_bounds] + [(-1.0, 1.0)]

    risk_aversion = 1.0 / max(1e-6, float(cfg.kelly_fraction))
    tau = 2e-4
    inv_tail_n = 1.0 / (max(1e-6, 1.0 - float(cfg.cvar_alpha)) * float(returns.shape[0]))

    def _neg_kelly_obj(x: np.ndarray) -> Tuple[float, np.ndarray]:
        w = x[:m]
        sw = Sigma @ w
        val = -(float(mu @ w) - 0.5 * risk_aversion * float(w @ sw))
        grad = np.zeros(m + 1, dtype=np.float64)
        grad[:m] = -(mu - risk_aversion * sw)
        return val, grad

    def _smooth_cvar_slack(x: np.ndarray) -> float:
        w = x[:m]
        eta = x[m]
        losses = -(returns @ w)
        z = losses - eta
        # Stable softplus: max(z, 0) + tau * log(1 + exp(-|z|/tau))
        sp = np.maximum(z, 0.0) + tau * np.log1p(np.exp(-np.abs(z) / tau))
        cvar_val = float(eta + inv_tail_n * np.sum(sp))
        return float(cfg.max_cvar_loss) - cvar_val

    def _smooth_cvar_slack_jac(x: np.ndarray) -> np.ndarray:
        w = x[:m]
        eta = x[m]
        losses = -(returns @ w)
        z = np.clip((losses - eta) / tau, -40.0, 40.0)
        sig = 1.0 / (1.0 + np.exp(-z))
        jac = np.zeros(m + 1, dtype=np.float64)
        # d(cvar)/dw = -inv_tail_n * sum(sig_s * r_s); slack = limit - cvar
        jac[:m] = inv_tail_n * (sig @ returns)
        jac[m] = -(1.0 - inv_tail_n * float(np.sum(sig)))
        return jac

    constraints: List[Dict[str, Any]] = [
        {
            "type": "ineq",
            "fun": _smooth_cvar_slack,
            "jac": _smooth_cvar_slack_jac,
        },
        {
            "type": "ineq",
            "fun": lambda x: float(cfg.max_total_exposure) - float(np.sum(x[:m])),
            "jac": lambda _x: np.concatenate([-np.ones(m, dtype=np.float64), [0.0]]),
        },
    ]

    # Per-game exposure caps
    game_to_local: Dict[str, List[int]] = {}
    for idx_local, c in enumerate(active_cands):
        game_to_local.setdefault(c.game_id, []).append(idx_local)

    for idxs in game_to_local.values():
        mask = np.zeros(m + 1, dtype=np.float64)
        mask[idxs] = 1.0
        constraints.append(
            {
                "type": "ineq",
                "fun": (lambda x, msk=mask[:m]: float(cfg.max_game_exposure) - float(msk @ x[:m])),
                "jac": (lambda _x, msk=mask: -msk),
            }
        )

    # Initial feasible point: small equal-scaled fractional Kelly
    w0 = np.array([min(ub, 0.005) for ub in upper_bounds], dtype=np.float64)
    total0 = float(np.sum(w0))
    if total0 > cfg.max_total_exposure and total0 > 0.0:
        w0 *= cfg.max_total_exposure / total0
    eta0, cvar0 = _compute_exact_var_cvar(-(returns @ w0), cfg.cvar_alpha)
    if cvar0 > cfg.max_cvar_loss and cvar0 > 1e-12:
        w0 *= (cfg.max_cvar_loss / cvar0) * 0.95
        eta0, _ = _compute_exact_var_cvar(-(returns @ w0), cfg.cvar_alpha)
    x0 = np.concatenate([w0, [eta0]])

    res = optimize.minimize(
        _neg_kelly_obj,
        x0,
        method="SLSQP",
        jac=True,
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 300, "ftol": 1e-9, "disp": False},
    )

    w_opt = np.clip(res.x[:m], 0.0, np.array(upper_bounds, dtype=np.float64))

    # Exact feasibility guard (positive homogeneity of linear caps and CVaR)
    total_w = float(np.sum(w_opt))
    if total_w > cfg.max_total_exposure and total_w > 1e-12:
        w_opt *= (cfg.max_total_exposure / total_w) * (1.0 - 1e-7)

    for idxs in game_to_local.values():
        g_sum = float(np.sum(w_opt[idxs]))
        if g_sum > cfg.max_game_exposure and g_sum > 1e-12:
            w_opt[idxs] *= (cfg.max_game_exposure / g_sum) * (1.0 - 1e-7)

    var_loss, cvar_loss = _compute_exact_var_cvar(-(returns @ w_opt), cfg.cvar_alpha)
    if cvar_loss > cfg.max_cvar_loss and cvar_loss > 1e-12:
        scale = (cfg.max_cvar_loss / cvar_loss) * (1.0 - 1e-6)
        w_opt *= scale
        var_loss, cvar_loss = _compute_exact_var_cvar(-(returns @ w_opt), cfg.cvar_alpha)

    stakes_full = np.zeros(n, dtype=np.float64)
    for local_i, orig_i in enumerate(active_idx):
        stakes_full[orig_i] = float(w_opt[local_i])

    stakes_dict = {candidates[i].bet_id: float(stakes_full[i]) for i in range(n)}
    game_exposures: Dict[str, float] = {}
    for i, c in enumerate(candidates):
        game_exposures[c.game_id] = game_exposures.get(c.game_id, 0.0) + float(stakes_full[i])

    exp_ret = float(mu @ w_opt)
    port_var = float(w_opt @ (Sigma @ w_opt))
    port_std = math.sqrt(max(0.0, port_var))
    port_scen_ret = returns @ w_opt
    exp_log_growth = float(np.mean(np.log(np.maximum(1e-6, 1.0 + port_scen_ret))))
    total_exp = float(np.sum(stakes_full))

    cvar_ok = cvar_loss <= cfg.max_cvar_loss + 1e-6
    game_ok = all(v <= cfg.max_game_exposure + 1e-6 for v in game_exposures.values())
    total_ok = total_exp <= cfg.max_total_exposure + 1e-6

    return PortfolioCvarKellyResult(
        stakes=stakes_dict,
        stakes_vector=stakes_full,
        excluded_bet_ids=excluded_ids,
        expected_return=exp_ret,
        portfolio_variance=port_var,
        portfolio_std=port_std,
        expected_log_growth=exp_log_growth,
        cvar_loss=cvar_loss,
        var_loss=var_loss,
        total_exposure=total_exp,
        game_exposures=game_exposures,
        cvar_constraint_satisfied=cvar_ok,
        game_caps_satisfied=game_ok,
        total_cap_satisfied=total_ok,
    )


from intelligence.nba.nba_role_vacancy_and_boxscore_copula import (
    fit_and_sample_boxscore_gaussian_copula,
    redistribute_vacated_minutes_by_role_similarity,
)


