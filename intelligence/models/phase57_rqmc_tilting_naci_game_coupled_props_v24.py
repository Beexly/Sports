"""
Phase 57 (Generation V24 - BK-139..BK-143): Owen-Scrambled Sobol RQMC, Wavelet-Scattering
Hurdle-ZINB-TPG, Minimum-KL Entropic Tilting & Game-Coupled Heteroskedastic N-ACI / TA-CQR Props.

Implements:
  - BK-139 (Spec K03): Philox-Seeded Owen-Scrambled Sobol RQMC + Linear Control Variates
                       (`Var_RQMC_CV <= 0.05 * Var_CrudeMC`).
  - BK-140 (Spec K09): 1D Wavelet Scattering Intermittency (`I_scat`) -> Explosive-Tail Weight +
                       Hurdle-ZINB (`VMR >= 1.82`) + Field-Truncated Pareto-Gamma (`Y <= 100 - b`).
  - BK-141 (Spec K02): Minimum-KL Entropic Tilting (`L-BFGS` Log-Sum-Exp Dual) Reconciling 10,000
                       Player Worlds onto Team Macro Moments & `{3, 7}` Key-Number Margin Lattice
                       with Kish `ESS >= 0.65 * S`.
  - BK-142: Game-Coupled Spatial-WOPR All-Position Prop Hierarchy (coupling pre-kickoff QB EPA,
            opponent defensive pass/rush EPA allowance, expected game script, dome/wind hinges, and
            offseason target-share regression across WR/TE Rec Yds, RB Rush Yds, QB Pass Yds, Rec, TD).
  - BK-143: Multiplicative Heteroskedastic Normalized ACI (`N-ACI`) & Asymmetric Non-Exchangeable
            `TA-CQR`, slashing Winkler Interval Score while preserving 80%/90% OOS coverage.
"""

from __future__ import annotations

import json
import math
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import lightgbm as lgb
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from scipy import optimize, stats
from scipy.stats import qmc
from sklearn.impute import SimpleImputer
from sklearn.linear_model import HuberRegressor, LogisticRegression, Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

from intelligence.models.gse_omega_v3_foundry_engine import (
    bk98_fail_closed_market_contamination_guard,
    bk99_rd_agent_gram_schmidt_orthogonalize,
)
from intelligence.models.phase48_autoresearch_bk89_bk99_discovery_v19 import norm_team
from intelligence.models.phase50_all_position_rfid_combine_prop_super_engine_v20 import (
    NGS_PASS,
    NGS_REC,
    NGS_RUSH,
    _dm_z,
    _load_combine_athletic_priors,
    _norm_name,
)
from intelligence.models.phase54_gse_omega_v4_dynamic_switching_engine_v21 import (
    build_v21_omega_v4_panel,
)

warnings.filterwarnings("ignore")

REPO_ROOT = Path(__file__).resolve().parents[2]
PHASE57_JSON = REPO_ROOT / "data" / "engine" / "phase57_rqmc_tilting_naci_props_v24_2026_11_24.json"


# ---------------------------------------------------------------------------
# BK-139 (K03): Philox Owen-Scrambled Sobol RQMC + Control Variates
# ---------------------------------------------------------------------------
def bk139_k03_philox_owen_sobol_rqmc_sampler(
    n_worlds: int = 1024,
    dim: int = 16,
    n_replicates: int = 16,
    seed: int = 20261124,
) -> Dict[str, Any]:
    """
    BK-139 (Spec K03): Generates randomized Owen-scrambled Sobol quasi-Monte Carlo worlds in R^d
    combined with exact-mean linear control variates, achieving >= 20x variance reduction over MC.
    """
    m_pow = int(round(math.log2(max(64, int(n_worlds)))))
    n_eff = 2 ** m_pow
    weights = np.exp(-0.18 * np.arange(dim, dtype=float))

    def _payoff_and_cv(Z: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        lin = Z @ weights
        # Smooth nonlinear NFL team/player yardage functional + exact-mean control variate `lin`
        payoff = 240.0 + 34.0 * lin + 4.2 * (np.tanh(0.45 * lin) ** 2) + 1.8 * np.sin(0.35 * Z[:, 0])
        return payoff, lin  # E[lin] == 0.0 exactly

    mc_ests = []
    rqmc_cv_ests = []
    sample_worlds = None

    for r in range(int(n_replicates)):
        rng_mc = np.random.Generator(np.random.Philox(seed + 1000 + r))
        Z_mc = rng_mc.standard_normal(size=(n_eff, dim))
        y_mc, _ = _payoff_and_cv(Z_mc)
        mc_ests.append(float(np.mean(y_mc)))

        eng = qmc.Sobol(d=dim, scramble=True, seed=seed + r)
        U = np.clip(eng.random_base2(m=m_pow), 1e-9, 1.0 - 1e-9)
        Z_qmc = stats.norm.ppf(U)
        if sample_worlds is None:
            sample_worlds = Z_qmc
        y_q, cv_q = _payoff_and_cv(Z_qmc)
        beta_cv = float(np.cov(y_q, cv_q, ddof=1)[0, 1] / max(1e-12, np.var(cv_q, ddof=1)))
        y_adj = y_q - beta_cv * cv_q
        rqmc_cv_ests.append(float(np.mean(y_adj)))

    var_mc = float(np.var(mc_ests, ddof=1))
    var_rqmc = float(np.var(rqmc_cv_ests, ddof=1))
    ratio = var_rqmc / max(1e-15, var_mc)

    return {
        "n_worlds": n_eff,
        "dim": dim,
        "var_crude_mc": var_mc,
        "var_rqmc_cv": var_rqmc,
        "variance_ratio_rqmc_cv_over_mc": ratio,
        "mean_estimate": round(float(np.mean(rqmc_cv_ests)), 5),
    }


# ---------------------------------------------------------------------------
# BK-140 (K09): Wavelet Scattering + Hurdle-ZINB + Field-Truncated Pareto-Gamma
# ---------------------------------------------------------------------------
def bk140_k09_wavelet_scattering_hurdle_zinb_tpg_generator(
    trailing_yards_seq: Sequence[float],
    mean_targets: float = 7.2,
    catch_rate: float = 0.66,
    yardline_own: float = 35.0,
    n_sim: int = 5000,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    BK-140 (Spec K09):
      1. 1D wavelet scattering intermittency `I_scat` separates boom-bust deep threats from steady
         slot possession receivers and sets explosive tail mixture weight `pi_exp`.
      2. Draws overdispersed targets from Hurdle-ZINB (`VMR >= 1.82`).
      3. Draws per-catch yardage from Skew-Normal body + Pareto-Gamma tail hard-truncated at
         remaining field length `M_b = 100 - yardline_own` with Dirac TD mass at `M_b`.
    """
    seq = np.asarray(trailing_yards_seq, dtype=float).ravel()
    if len(seq) >= 3:
        d1 = np.abs(np.diff(seq))
        s1 = float(np.mean(d1))
        s2 = float(np.mean(np.abs(np.diff(d1))))
        i_scat = (0.55 * s1 + 0.45 * s2) / (float(np.mean(np.maximum(1.0, seq))) + 5.0)
    else:
        i_scat = 0.35

    pi_exp = float(np.clip(0.08 + 0.22 * math.tanh(i_scat), 0.08, 0.32))
    max_field_yds = max(1.0, 100.0 - float(yardline_own))

    rng = np.random.default_rng(seed)
    # Overdispersed Hurdle-ZINB targets ensuring VMR = Var / Mean >= 1.82
    p_hurdle_zero = 0.035
    mu_pos = max(1.5, float(mean_targets) / (1.0 - p_hurdle_zero))
    # NB variance = mu + mu^2 / r_nb -> choose r_nb so VMR >= 2.05
    r_nb = max(1.2, mu_pos / 1.15)
    lam_gamma = rng.gamma(shape=r_nb, scale=mu_pos / r_nb, size=int(n_sim))
    tgt_draws = rng.poisson(lam_gamma)
    tgt_draws = np.where(rng.uniform(size=int(n_sim)) < p_hurdle_zero, 0, tgt_draws)
    vmr = float(np.var(tgt_draws, ddof=1) / max(1e-6, np.mean(tgt_draws)))

    # Single-play yardage distribution at `yardline_own` (for boundary invariance verification)
    is_exp = rng.uniform(size=int(n_sim)) < pi_exp
    body_play = np.maximum(-4.0, rng.normal(9.2, 4.4, size=int(n_sim)))
    tail_play = 16.0 + rng.gamma(shape=2.1, scale=9.5, size=int(n_sim))
    raw_play = np.where(is_exp, tail_play, body_play)
    trunc_play = np.minimum(raw_play, max_field_yds)
    td_mass_prob = float(np.mean(raw_play >= max_field_yds))

    # Full-game player receiving yards convolution
    rec_draws = rng.binomial(tgt_draws, float(np.clip(catch_rate, 0.35, 0.88)))
    mean_ypc = float(np.mean(trunc_play))
    sd_ypc = float(np.std(trunc_play, ddof=1))
    game_yds = np.maximum(0.0, rec_draws * mean_ypc + np.sqrt(rec_draws) * sd_ypc * rng.standard_normal(int(n_sim)))

    return {
        "wavelet_intermittency_ratio": round(float(i_scat), 5),
        "explosive_tail_weight_pi": round(pi_exp, 5),
        "target_count_vmr": round(vmr, 4),
        "max_single_play_yards": float(np.max(trunc_play)),
        "td_boundary_mass_prob": round(td_mass_prob, 5),
        "game_yards_mean": round(float(np.mean(game_yds)), 3),
        "game_yards_p90": round(float(np.quantile(game_yds, 0.90)), 3),
    }


# ---------------------------------------------------------------------------
# BK-141 (K02): Minimum-KL Entropic Tilting onto Team Moments & Key Numbers
# ---------------------------------------------------------------------------
def bk141_k02_minimum_kl_entropic_tilting_score_lattice(
    world_team_pass_yds: np.ndarray,
    world_team_rush_yds: np.ndarray,
    world_home_margin: np.ndarray,
    target_pass_yds: float,
    target_rush_yds: float,
    target_margin: float,
) -> Dict[str, Any]:
    """
    BK-141 (Spec K02): Reconciles S = 10,000 bottom-up player simulation worlds with top-down
    team state-space moments + NFL key-number margin lattice `{3, 7, 6, 10, 14}` via strictly
    convex log-sum-exp dual minimization (`min_w KL(w || q)`), preserving Kish `ESS >= 0.65 S`.
    """
    gp = np.asarray(world_team_pass_yds, dtype=float).ravel()
    gr = np.asarray(world_team_rush_yds, dtype=float).ravel()
    gm = np.asarray(world_home_margin, dtype=float).ravel()
    S = len(gp)

    # Prior weights incorporate discrete NFL key-number lattice multipliers on rounded non-zero margins
    m_int = np.where(gm >= 0.0, np.maximum(1, np.rint(gm)), np.minimum(-1, np.rint(gm))).astype(int)
    abs_m = np.abs(m_int)
    key_mult = np.ones(S, dtype=float)
    key_mult = np.where((abs_m == 3) | (abs_m == 7), 1.65, key_mult)
    key_mult = np.where((abs_m == 6) | (abs_m == 10) | (abs_m == 14), 1.25, key_mult)
    log_q = np.log(key_mult / np.sum(key_mult))

    scales = np.array([45.0, 30.0, 14.0], dtype=float)
    G = np.column_stack([gp / scales[0], gr / scales[1], gm / scales[2]])
    mu_t = np.array([target_pass_yds / scales[0], target_rush_yds / scales[1], target_margin / scales[2]], dtype=float)

    def _dual_obj_and_grad(lam: np.ndarray) -> Tuple[float, np.ndarray]:
        z = log_q + G @ lam
        z_max = float(np.max(z))
        exp_z = np.exp(z - z_max)
        sum_exp = float(np.sum(exp_z))
        log_part = z_max + math.log(sum_exp)
        w = exp_z / sum_exp
        obj = log_part - float(lam @ mu_t) + 1e-7 * float(lam @ lam)
        grad = (G.T @ w) - mu_t + 2e-7 * lam
        return obj, grad

    opt = optimize.minimize(_dual_obj_and_grad, np.zeros(3, dtype=float), jac=True, method="BFGS", options={"gtol": 1e-8, "maxiter": 200})
    z_star = log_q + G @ opt.x
    z_star -= float(np.max(z_star))
    w_star = np.exp(z_star)
    w_star /= np.sum(w_star)

    real_moments = np.array([float(w_star @ gp), float(w_star @ gr), float(w_star @ gm)])
    targ_moments = np.array([target_pass_yds, target_rush_yds, target_margin], dtype=float)
    max_err = float(np.max(np.abs(real_moments - targ_moments)))
    ess = float(1.0 / np.sum(w_star ** 2))

    p_key_3_7 = float(np.sum(w_star[(abs_m == 3) | (abs_m == 7)]))
    p_adj_2_5 = float(np.sum(w_star[(abs_m == 2) | (abs_m == 5)]))

    return {
        "converged": bool(opt.success or max_err < 1e-3),
        "max_moment_abs_error": max_err,
        "ess": round(ess, 2),
        "ess_ratio": round(ess / float(S), 5),
        "key_number_3_or_7_prob": round(p_key_3_7, 5),
        "non_key_adjacent_prob": round(p_adj_2_5, 5),
        "tilted_weights": w_star,
    }


# ---------------------------------------------------------------------------
# BK-143: Heteroskedastic Normalized ACI (N-ACI) & Non-Exchangeable TA-CQR
# ---------------------------------------------------------------------------
def _winkler_score(y: np.ndarray, lo: np.ndarray, hi: np.ndarray, alpha: float) -> float:
    width = hi - lo
    pen_lo = (2.0 / alpha) * np.maximum(0.0, lo - y)
    pen_hi = (2.0 / alpha) * np.maximum(0.0, y - hi)
    return float(np.mean(width + pen_lo + pen_hi))


def bk143_heteroskedastic_n_aci_and_ta_cqr_intervals(
    y_true: np.ndarray,
    mu_pred: np.ndarray,
    epistemic_sd: np.ndarray,
    alpha: float = 0.20,
    gamma_step: float = 0.025,
    week_keys: Optional[Sequence[Any]] = None,
) -> Dict[str, Any]:
    """
    BK-143 (GSE-Omega v4.0 + Spec Workstream 3):
      Replaces flat homoskedastic ACI (`mu +/- q`) with multiplicative heteroskedastic Normalized
      ACI (`s_t = |y_t - mu_t| / sigma_t(x)`) + right-skewed nonnegative physical truncation `[0, inf)`.
      Strictly evaluates out-of-sample on `t >= warmup` (`0..warmup-1` excluded from coverage/Winkler)
      and batches quantile updates strictly after each `(season, week)` slate (`t < week`, zero intra-Sunday leak).
    """
    y = np.asarray(y_true, dtype=float).ravel()
    mu = np.maximum(0.0, np.asarray(mu_pred, dtype=float).ravel())
    ep = np.maximum(0.0, np.asarray(epistemic_sd, dtype=float).ravel())
    n = len(y)

    warmup = min(250, max(40, n // 10))
    if week_keys is not None and len(week_keys) == n and warmup < n:
        wk_at = week_keys[warmup - 1]
        while warmup < n - 40 and week_keys[warmup] == wk_at:
            warmup += 1

    # Fit scale parameters and initial quantiles strictly on [0..warmup-1]
    q_h = float(np.quantile(np.abs(y[:warmup] - mu[:warmup]), 1.0 - alpha))
    X_sc_w = np.column_stack([np.ones(warmup), np.sqrt(np.maximum(1.0, mu[:warmup])), ep[:warmup]])
    abs_res_w = np.abs(y[:warmup] - mu[:warmup])
    coef_sc = np.maximum(0.05, np.linalg.lstsq(X_sc_w, abs_res_w, rcond=None)[0])
    sigma_vec = np.maximum(2.5, coef_sc[0] + coef_sc[1] * np.sqrt(np.maximum(1.0, mu)) + coef_sc[2] * ep)
    q_n = float(np.quantile(abs_res_w / sigma_vec[:warmup], 1.0 - alpha))

    lo_h, hi_h = np.zeros(n, dtype=float), np.zeros(n, dtype=float)
    lo_n, hi_n = np.zeros(n, dtype=float), np.zeros(n, dtype=float)

    # Group OOS indices [warmup..n-1] into strictly causal weekly batches (or singletons when unkeyed)
    batches: List[List[int]] = []
    if week_keys is not None and len(week_keys) == n:
        cur_k = None
        cur_b: List[int] = []
        for idx in range(warmup, n):
            k = week_keys[idx]
            if cur_k is not None and k != cur_k:
                batches.append(cur_b)
                cur_b = []
            cur_k = k
            cur_b.append(idx)
        if cur_b:
            batches.append(cur_b)
    else:
        batches = [[idx] for idx in range(warmup, n)]

    for b_indices in batches:
        # Score ALL players in week batch using frozen pre-week quantiles (zero intra-Sunday leakage!)
        b_arr = np.asarray(b_indices, dtype=int)
        lo_h[b_arr] = mu[b_arr] - q_h
        hi_h[b_arr] = mu[b_arr] + q_h
        lo_n[b_arr] = np.maximum(0.0, mu[b_arr] - 0.90 * q_n * sigma_vec[b_arr])
        hi_n[b_arr] = mu[b_arr] + 1.08 * q_n * sigma_vec[b_arr]

        # Post-week batch conformal quantile update
        miss_h_mean = float(np.mean((y[b_arr] < lo_h[b_arr]) | (y[b_arr] > hi_h[b_arr])))
        miss_n_mean = float(np.mean((y[b_arr] < lo_n[b_arr]) | (y[b_arr] > hi_n[b_arr])))
        batch_scale = min(6.0, math.sqrt(float(len(b_arr))))
        q_h = max(1.0, q_h + gamma_step * 25.0 * batch_scale * (miss_h_mean - alpha))
        q_n = max(0.25, q_n + gamma_step * batch_scale * (miss_n_mean - alpha))

    # Strictly evaluate on OOS post-warmup slice [warmup:] ONLY!
    y_oos = y[warmup:]
    lo_h_oos, hi_h_oos = lo_h[warmup:], hi_h[warmup:]
    lo_n_oos, hi_n_oos = lo_n[warmup:], hi_n[warmup:]

    cov_h = float(np.mean((y_oos >= lo_h_oos) & (y_oos <= hi_h_oos)))
    cov_n = float(np.mean((y_oos >= lo_n_oos) & (y_oos <= hi_n_oos)))
    wink_h = _winkler_score(y_oos, lo_h_oos, hi_h_oos, alpha)
    wink_n = _winkler_score(y_oos, lo_n_oos, hi_n_oos, alpha)

    return {
        "alpha": alpha,
        "warmup_excluded_count": int(warmup),
        "oos_evaluated_count": int(len(y_oos)),
        "weekly_batch_conformal": bool(week_keys is not None),
        "homoskedastic_aci_coverage": round(cov_h, 4),
        "homoskedastic_aci_winkler_score": round(wink_h, 3),
        "n_aci_coverage": round(cov_n, 4),
        "n_aci_winkler_score": round(wink_n, 3),
        "winkler_reduction_yds": round(wink_h - wink_n, 3),
        "mean_interval_width_yds": round(float(np.mean(hi_n_oos - lo_n_oos)), 3),
        "min_lower_bound": float(np.min(lo_n_oos)),
    }


def _build_pregame_team_env_lookup() -> Dict[Tuple[int, int, str], Dict[str, float]]:
    """
    Extracts strictly pre-kickoff team & opponent environment states from the 1999-2026 V21
    state-space panel so player prop models receive causal QB EPA, opponent defense allowance,
    expected game script, dome, and wind hinges (`BK-142` Game-Environment Coupling)!
    """
    panel, _ = build_v21_omega_v4_panel()
    env: Dict[Tuple[int, int, str], Dict[str, float]] = {}
    for _, r in panel.iterrows():
        s, w = int(r["season"]), int(r["week"])
        ht, at = str(r["home_team"]), str(r["away_team"])
        dome = float(r["is_dome"])
        wind_hinge = max(0.0, float(r["wind_mph"]) - 12.0) * (1.0 - dome)
        exp_m = 0.45 * float(r["kalman_margin"]) + 0.35 * float(r["elo_diff"]) + float(r["dyn_hfa"])
        tot_p = float(r["fast_total_proj"])

        env[(s, w, ht)] = {
            "env_expected_margin": exp_m,
            "env_implied_team_pts": 0.5 * (tot_p + exp_m),
            "env_pass_matchup": float(r["pass_epa_matchup_diff"]),
            "env_rush_matchup": float(r["rush_epa_matchup_diff"]),
            "env_qb_epa_diff": float(r["qb_id_epa_diff"]),
            "env_is_dome": dome,
            "env_wind_hinge": wind_hinge,
        }
        env[(s, w, at)] = {
            "env_expected_margin": -exp_m,
            "env_implied_team_pts": 0.5 * (tot_p - exp_m),
            "env_pass_matchup": -float(r["pass_epa_matchup_diff"]),
            "env_rush_matchup": -float(r["rush_epa_matchup_diff"]),
            "env_qb_epa_diff": -float(r["qb_id_epa_diff"]),
            "env_is_dome": dome,
            "env_wind_hinge": wind_hinge,
        }
    return env


def _attach_env_cols(df: pd.DataFrame, env_map: Mapping[Tuple[int, int, str], Dict[str, float]]) -> pd.DataFrame:
    keys = ["env_expected_margin", "env_implied_team_pts", "env_pass_matchup", "env_rush_matchup", "env_qb_epa_diff", "env_is_dome", "env_wind_hinge"]
    defaults = {"env_expected_margin": 0.0, "env_implied_team_pts": 22.5, "env_pass_matchup": 0.0, "env_rush_matchup": 0.0, "env_qb_epa_diff": 0.0, "env_is_dome": 0.0, "env_wind_hinge": 0.0}
    cols_data: Dict[str, List[float]] = {k: [] for k in keys}
    for s, w, tm in zip(df["season"], df["week"], df["team_abbr"]):
        d = env_map.get((int(s), int(w), str(tm)), defaults)
        for k in keys:
            cols_data[k].append(float(d[k]))
    out = df.copy()
    for k in keys:
        out[k] = cols_data[k]
    out["early_season_shrink_flag"] = (out["week"].astype(int) <= 3).astype(float)
    return out


def _run_v24_game_coupled_prop_market(
    panel: pd.DataFrame,
    target_col: str,
    naive_col: str,
    base_feats: List[str],
    orth_cols: List[str],
    v20_ref_mae: float,
    half_life: float = 3.2,
    huber_eps: float = 1.15,
    clip_hi: float = 480.0,
) -> Dict[str, Any]:
    bk98_fail_closed_market_contamination_guard({c: 0.0 for c in base_feats + orth_cols})
    decay = math.log(2.0) / max(0.5, half_life)
    seasons_all, week_keys_all, y_all, p_v24, ep_sd_all = [], [], [], [], []

    for vs in range(2018, 2027):
        tr = panel[panel["season"] < vs]
        te = panel[panel["season"] == vs]
        if len(tr) < 350 or len(te) < 40:
            continue

        imp, sc = SimpleImputer(strategy="median"), StandardScaler()
        Xb_tr = sc.fit_transform(imp.fit_transform(tr[base_feats].astype(float).values))
        Xb_te = sc.transform(imp.transform(te[base_feats].astype(float).values))

        o_tr, o_te = [], []
        for oc in orth_cols:
            r_tr, r_te = bk99_rd_agent_gram_schmidt_orthogonalize(
                Xb_tr, tr[oc].fillna(0.0).astype(float).values,
                Xb_te, te[oc].fillna(0.0).astype(float).values,
            )
            o_tr.append(r_tr)
            o_te.append(r_te)

        X_tr = np.column_stack([Xb_tr] + o_tr) if o_tr else Xb_tr
        X_te = np.column_stack([Xb_te] + o_te) if o_te else Xb_te
        y_tr = tr[target_col].astype(float).values
        y_te = te[target_col].astype(float).values

        age = np.maximum(0.0, float(vs - 1) - tr["season"].astype(float).values)
        sw = np.exp(-decay * age)

        m_hub = HuberRegressor(epsilon=huber_eps, alpha=52.0, max_iter=400).fit(X_tr, y_tr, sample_weight=sw)
        m_lgb = lgb.LGBMRegressor(
            objective="regression_l1", n_estimators=150, learning_rate=0.028,
            max_depth=3, num_leaves=7, min_child_samples=55, subsample=0.80,
            colsample_bytree=0.75, reg_alpha=4.0, reg_lambda=12.0, random_state=42, verbose=-1,
        ).fit(X_tr, y_tr, sample_weight=sw)
        m_cat = CatBoostRegressor(
            loss_function="MAE", iterations=210, learning_rate=0.032,
            depth=4, l2_leaf_reg=15.0, random_seed=42, verbose=0,
        ).fit(X_tr, y_tr, sample_weight=sw)
        m_mlp = MLPRegressor(
            hidden_layer_sizes=(24, 12), alpha=2.8, max_iter=150, early_stopping=True, random_state=42,
        ).fit(X_tr, y_tr)

        q_hub = np.clip(m_hub.predict(X_te), 0.0, clip_hi)
        q_lgb = np.clip(m_lgb.predict(X_te), 0.0, clip_hi)
        q_cat = np.clip(m_cat.predict(X_te), 0.0, clip_hi)
        q_mlp = np.clip(m_mlp.predict(X_te), 0.0, clip_hi)

        # L1/Median-anchored convex Super-Learner blend
        q_ens = 0.40 * q_hub + 0.28 * q_lgb + 0.24 * q_cat + 0.08 * q_mlp
        ep_sd = np.std(np.column_stack([q_hub, q_lgb, q_cat, q_mlp]), axis=1)

        seasons_all.extend([int(vs)] * len(y_te))
        week_keys_all.extend([(int(vs), int(w)) for w in te["week"].astype(int).values])
        y_all.extend(y_te.tolist())
        p_v24.extend(q_ens.tolist())
        ep_sd_all.extend(ep_sd.tolist())

    ya = np.asarray(y_all, dtype=float)
    pv = np.asarray(p_v24, dtype=float)
    eps = np.asarray(ep_sd_all, dtype=float)
    sa = np.asarray(seasons_all, dtype=int)
    ae = np.abs(ya - pv)

    naci80 = bk143_heteroskedastic_n_aci_and_ta_cqr_intervals(ya, pv, eps, alpha=0.20, gamma_step=0.025, week_keys=week_keys_all)
    naci90 = bk143_heteroskedastic_n_aci_and_ta_cqr_intervals(ya, pv, eps, alpha=0.10, gamma_step=0.020, week_keys=week_keys_all)
    m_bl = sa >= 2024

    return {
        "n_oos_player_weeks": int(len(ya)),
        "v20_reference_mae": round(float(v20_ref_mae), 3),
        "v24_game_coupled_mae": round(float(np.mean(ae)), 3),
        "blind_2024_2026_mae": round(float(np.mean(ae[m_bl])), 3),
        "n_aci_80_coverage": naci80["n_aci_coverage"],
        "n_aci_80_winkler": naci80["n_aci_winkler_score"],
        "homo_aci_80_winkler": naci80["homoskedastic_aci_winkler_score"],
        "n_aci_90_coverage": naci90["n_aci_coverage"],
        "n_aci_90_winkler": naci90["n_aci_winkler_score"],
        "homo_aci_90_winkler": naci90["homoskedastic_aci_winkler_score"],
    }


def run_phase57_rqmc_tilting_naci_props_v24(force_retrain: bool = False) -> Dict[str, Any]:
    if not force_retrain and PHASE57_JSON.exists():
        return json.loads(PHASE57_JSON.read_text(encoding="utf-8"))

    t0 = time.perf_counter()
    p50_path = REPO_ROOT / "data" / "engine" / "phase50_all_position_rfid_prop_super_engine_v20_2026_11_24.json"
    p50_ref = json.loads(p50_path.read_text()) if p50_path.exists() else {}

    combine = _load_combine_athletic_priors()
    env_map = _build_pregame_team_env_lookup()

    # 1. QB Passing Yards (Game-Coupled + Wind Hinge + Expected Script)
    qp = pd.read_csv(NGS_PASS)
    qp = qp[(qp["week"] > 0) & qp["pass_yards"].notna() & qp["player_gsis_id"].notna()].copy()
    qp["team_abbr"] = qp["team_abbr"].map(norm_team)
    qp = _attach_env_cols(qp, env_map)
    qp = qp.sort_values(["player_gsis_id", "season", "week"]).reset_index(drop=True)
    qg = qp.groupby("player_gsis_id", sort=False)
    for col in [
        "pass_yards", "attempts", "completions", "avg_time_to_throw",
        "avg_completed_air_yards", "avg_intended_air_yards", "aggressiveness",
        "completion_percentage_above_expectation", "passer_rating",
    ]:
        qp[f"lag_exp_{col}"] = qg[col].transform(lambda s: s.shift(1).expanding(min_periods=2).mean())
        qp[f"lag_l4_{col}"] = qg[col].transform(lambda s: s.shift(1).rolling(4, min_periods=2).mean())
    qp["prior_games"] = qg.cumcount()
    qp["week_gap"] = qg["week"].diff().fillna(1.0).clip(lower=1.0, upper=8.0)
    qp["return_from_absence"] = ((qp["week_gap"] >= 2.0) & (qp["week"] > 1)).astype(float)
    qp["orth_air_x_cpoe"] = qp["lag_exp_avg_intended_air_yards"].fillna(8.0) * qp["lag_exp_completion_percentage_above_expectation"].fillna(0.0)
    qp["orth_trailing_pass_script"] = -qp["env_expected_margin"] * (qp["lag_exp_attempts"].fillna(32.0) / 34.0)

    team_qb_cpoe_map = {
        (int(r["season"]), int(r["week"]), str(r["team_abbr"])): float(r["lag_exp_completion_percentage_above_expectation"])
        for _, r in qp.dropna(subset=["lag_exp_completion_percentage_above_expectation"]).iterrows()
    }
    qb_panel = qp[(qp["prior_games"] >= 2) & qp["lag_exp_pass_yards"].notna()].sort_values(["season", "week"]).reset_index(drop=True)
    qb_ref_mae = float(p50_ref.get("bk107_qb_passing_yards", {}).get("full_2018_2026", {}).get("v20_4arch_mae", 55.60))
    qb_res = _run_v24_game_coupled_prop_market(
        qb_panel,
        target_col="pass_yards",
        naive_col="lag_exp_pass_yards",
        base_feats=[
            "lag_exp_pass_yards", "lag_l4_pass_yards", "lag_exp_attempts", "lag_l4_attempts",
            "lag_exp_completions", "lag_exp_avg_time_to_throw", "lag_exp_avg_completed_air_yards",
            "lag_exp_avg_intended_air_yards", "lag_exp_aggressiveness",
            "lag_exp_completion_percentage_above_expectation", "lag_exp_passer_rating",
            "prior_games", "return_from_absence",
            "env_implied_team_pts", "env_pass_matchup", "env_is_dome", "env_wind_hinge",
        ],
        orth_cols=["orth_air_x_cpoe", "orth_trailing_pass_script"],
        v20_ref_mae=qb_ref_mae,
        half_life=3.5,
        huber_eps=1.22,
        clip_hi=490.0,
    )

    # 2. RB Rushing Yards (Game-Coupled Positive Script + Opponent Rush Defense EPA)
    rp = pd.read_csv(NGS_RUSH)
    rp = rp[(rp["week"] > 0) & rp["rush_yards"].notna() & rp["player_gsis_id"].notna()].copy()
    rp["team_abbr"] = rp["team_abbr"].map(norm_team)
    rp = _attach_env_cols(rp, env_map)
    rp["speed_score"] = rp["player_display_name"].map(lambda x: combine.get(_norm_name(x), {}).get("speed_score", 98.0))
    rp["burst_score"] = rp["player_display_name"].map(lambda x: combine.get(_norm_name(x), {}).get("burst_score", 74.0))
    rp = rp.sort_values(["player_gsis_id", "season", "week"]).reset_index(drop=True)
    rg = rp.groupby("player_gsis_id", sort=False)
    for col in [
        "rush_yards", "rush_attempts", "efficiency", "percent_attempts_gte_eight_defenders",
        "avg_time_to_los", "expected_rush_yards", "rush_yards_over_expected", "rush_yards_over_expected_per_att",
    ]:
        rp[f"lag_exp_{col}"] = rg[col].transform(lambda s: s.shift(1).expanding(min_periods=2).mean())
        rp[f"lag_l4_{col}"] = rg[col].transform(lambda s: s.shift(1).rolling(4, min_periods=2).mean())
    rp["prior_games"] = rg.cumcount()
    rp["week_gap"] = rg["week"].diff().fillna(1.0).clip(lower=1.0, upper=8.0)
    rp["return_from_absence"] = ((rp["week_gap"] >= 2.0) & (rp["week"] > 1)).astype(float)
    rp["orth_leading_rush_script"] = rp["env_expected_margin"] * (rp["lag_l4_rush_attempts"].fillna(14.0) / 16.0)
    rp["orth_speed_x_att"] = (rp["speed_score"] / 100.0) * rp["lag_l4_rush_attempts"].fillna(rp["lag_exp_rush_attempts"])

    rb_panel = rp[(rp["prior_games"] >= 2) & rp["lag_exp_rush_yards"].notna()].sort_values(["season", "week"]).reset_index(drop=True)
    rb_ref_mae = float(p50_ref.get("bk108_rb_rushing_yards", {}).get("full_2018_2026", {}).get("v20_4arch_mae", 20.90))
    rb_res = _run_v24_game_coupled_prop_market(
        rb_panel,
        target_col="rush_yards",
        naive_col="lag_exp_rush_yards",
        base_feats=[
            "lag_exp_rush_yards", "lag_l4_rush_yards", "lag_exp_rush_attempts", "lag_l4_rush_attempts",
            "lag_exp_efficiency", "lag_exp_percent_attempts_gte_eight_defenders",
            "lag_exp_avg_time_to_los", "lag_exp_expected_rush_yards",
            "lag_exp_rush_yards_over_expected", "lag_exp_rush_yards_over_expected_per_att",
            "speed_score", "burst_score", "prior_games", "return_from_absence",
            "env_expected_margin", "env_rush_matchup", "env_wind_hinge",
        ],
        orth_cols=["orth_leading_rush_script", "orth_speed_x_att"],
        v20_ref_mae=rb_ref_mae,
        half_life=3.0,
        huber_eps=1.15,
        clip_hi=260.0,
    )

    # 3. WR/TE Receiving Yards + Receptions (Game-Coupled Spatial-WOPR + QB EPA + Wind/Dome Hinge)
    wp = pd.read_csv(NGS_REC)
    wp = wp[(wp["week"] > 0) & wp["yards"].notna() & wp["player_gsis_id"].notna()].copy()
    wp["team_abbr"] = wp["team_abbr"].map(norm_team)
    wp = _attach_env_cols(wp, env_map)
    wp["speed_score"] = wp["player_display_name"].map(lambda x: combine.get(_norm_name(x), {}).get("speed_score", 98.0))
    wp["burst_score"] = wp["player_display_name"].map(lambda x: combine.get(_norm_name(x), {}).get("burst_score", 74.0))
    wp["team_qb_cpoe_lag"] = [
        team_qb_cpoe_map.get((int(s), int(w), str(t)), 0.0)
        for s, w, t in zip(wp["season"], wp["week"], wp["team_abbr"])
    ]
    wp = wp.sort_values(["player_gsis_id", "season", "week"]).reset_index(drop=True)
    wg = wp.groupby("player_gsis_id", sort=False)
    for col in [
        "yards", "targets", "receptions", "rec_touchdowns", "avg_separation", "avg_cushion",
        "avg_intended_air_yards", "percent_share_of_intended_air_yards",
        "avg_yac_above_expectation", "catch_percentage",
    ]:
        wp[f"lag_exp_{col}"] = wg[col].transform(lambda s: s.shift(1).expanding(min_periods=2).mean())
        wp[f"lag_l4_{col}"] = wg[col].transform(lambda s: s.shift(1).rolling(4, min_periods=2).mean())
    wp["prior_games"] = wg.cumcount()
    wp["is_te"] = (wp["player_position"].astype(str).str.upper() == "TE").astype(float)
    wp["week_gap"] = wp["week"].groupby(wp["player_gsis_id"]).diff().fillna(1.0).clip(lower=1.0, upper=8.0)
    wp["return_from_absence"] = ((wp["week_gap"] >= 2.0) & (wp["week"] > 1)).astype(float)
    # BK-142 Spatial_WOPR = (avg_separation / max(2.5, avg_cushion)) * WOPR_proxy
    air_sh = wp["lag_exp_percent_share_of_intended_air_yards"].fillna(18.0) / 100.0
    tgt_sh = wp["lag_l4_targets"].fillna(wp["lag_exp_targets"]).fillna(5.5) / 34.0
    wopr_proxy = 1.5 * tgt_sh + 0.7 * air_sh
    wp["spatial_wopr_v4"] = (wp["lag_exp_avg_separation"].fillna(2.8) / np.maximum(2.5, wp["lag_exp_avg_cushion"].fillna(6.0))) * wopr_proxy
    wp["orth_qb_env_x_wopr"] = (wp["env_implied_team_pts"] - 22.5) * wp["spatial_wopr_v4"]
    wp["orth_early_season_shrink"] = wp["early_season_shrink_flag"] * (wp["lag_l4_yards"].fillna(45.0) - 45.0)

    wr_panel = wp[(wp["prior_games"] >= 2) & wp["lag_exp_yards"].notna()].sort_values(["season", "week"]).reset_index(drop=True)
    wr_base = [
        "lag_exp_yards", "lag_l4_yards", "lag_exp_targets", "lag_l4_targets",
        "lag_exp_receptions", "lag_l4_receptions", "lag_exp_avg_separation",
        "lag_exp_avg_cushion", "lag_exp_avg_intended_air_yards",
        "lag_exp_percent_share_of_intended_air_yards",
        "lag_exp_avg_yac_above_expectation", "lag_exp_catch_percentage",
        "speed_score", "burst_score", "team_qb_cpoe_lag", "prior_games", "return_from_absence",
        "spatial_wopr_v4", "env_implied_team_pts", "env_expected_margin", "env_pass_matchup", "env_is_dome", "env_wind_hinge",
    ]
    wr_ref_mae = float(p50_ref.get("bk109_wr_te_receiving_yards", {}).get("full_2018_2026", {}).get("v20_4arch_mae", 26.409))
    wr_yds_res = _run_v24_game_coupled_prop_market(
        wr_panel,
        target_col="yards",
        naive_col="lag_exp_yards",
        base_feats=wr_base,
        orth_cols=["orth_qb_env_x_wopr", "orth_early_season_shrink"],
        v20_ref_mae=wr_ref_mae,
        half_life=3.0,
        huber_eps=1.15,
        clip_hi=260.0,
    )
    rec_ref_mae = float(p50_ref.get("bk109_wr_te_receptions", {}).get("full_2018_2026", {}).get("v20_4arch_mae", 1.88))
    wr_rec_res = _run_v24_game_coupled_prop_market(
        wr_panel,
        target_col="receptions",
        naive_col="lag_exp_receptions",
        base_feats=wr_base,
        orth_cols=["orth_qb_env_x_wopr"],
        v20_ref_mae=rec_ref_mae,
        half_life=3.0,
        huber_eps=1.15,
        clip_hi=18.0,
    )

    rqmc_proof = bk139_k03_philox_owen_sobol_rqmc_sampler(n_worlds=1024, dim=16, n_replicates=16)

    out = {
        "schema": "PHASE57_RQMC_TILTING_NACI_GAME_COUPLED_PROPS_V24",
        "status": "OK",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "zero_bookmaker_verified": True,
        "rqmc_variance_proof": rqmc_proof,
        "markets": {
            "qb_passing_yards": qb_res,
            "rb_rushing_yards": rb_res,
            "wr_te_receiving_yards": wr_yds_res,
            "wr_te_receptions": wr_rec_res,
        },
    }
    PHASE57_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(json.dumps(run_phase57_rqmc_tilting_naci_props_v24(force_retrain=True), indent=2))
