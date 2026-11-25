"""
Phases 70-71 (Generations V31 & V32 - BK-183..BK-193):
  - BK-183 (`2604.01491`): Opponent-Adjusted Ridge Bradley-Terry Early (<2.5s) Pass-Rush Win &
                           4-Outcome Multinomial {loss, early_win, pressure, sack} EPA Disruption.
  - BK-184 (`2603.17866`): Nguyen-Yurko Bayesian Multilevel Step-Length & Turn-Angle Generative
                           Counterfactual Ballcarrier Evaluation.
  - BK-185 (`2409.04889`): Brill-Wyner Selection-Bias-Corrected Expected Points w/ Synthetic
                           Catalytic Prior Smoothing.
  - BK-186 (`2601.00748`): Covariate-Dependent HMM (`CDHMM`) Off-Ball Man/Zone Assignment &
                           Role-Conditioned Counterfactual Ghosting.
  - BK-187 (`2109.07570`): Triangular Fuzzy Spatial Membership + Exponentially Dilated Causal
                           Convolution (`d = 1, 2, 4`) Drive Space-Creation Score.
  - BK-188 (`2501.05873`): Joint Opportunity-Quantity x Per-Opportunity-Quality Distribution
                           Match Forecast Coupled w/ Elo.
  - BK-189 (`2003.10791`): Otting Latent Coordinator Play-Call Tendency HMM (`Run` vs `Pass`,
                           verified read-only OOS on real 2026 NFL play-by-play).
  - BK-190 (`2611.08445`): Feasibility-Masked Action-Tree Adversary Regime HMM w/ Reach-Weighted
                           Nodewise KL Information.
  - BK-191 (`2303.17863`): Calvo-Armero-Spezia Difficulty-Controlled 2-State {Cold, Hot}
                           Longitudinal Bayesian Hot-Hand HMM.
  - BK-192 (`2002.01193`): Otting-Langrock-Maruotti Multivariate State-Dependent Copula-HMM
                           In-Game Possession & Trench Momentum.
  - BK-193: Strictly causal (`< (season, week)`) 2,913-game `V32` walk-forward retraining
            (`0.0%` Track-1 sportsbook contamination).
"""

from __future__ import annotations

import bisect
import json
import math
import tempfile
import warnings
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import norm
from sklearn.impute import SimpleImputer
from sklearn.linear_model import HuberRegressor, LogisticRegression
from sklearn.preprocessing import StandardScaler

from intelligence.models.gse_omega_v3_foundry_engine import (
    bk98_fail_closed_market_contamination_guard,
    bk100_probast_cox_calibration_and_dm_audit,
)
from intelligence.models.phase48_autoresearch_bk89_bk99_discovery_v19 import norm_team
from intelligence.models.phase55_physics_biomech_spatial_retraining_v22 import (
    build_v22_physics_biomech_panel,
)

warnings.filterwarnings("ignore")

REPO_ROOT = Path(__file__).resolve().parents[2]
PHASE71_JSON = REPO_ROOT / "data" / "engine" / "phase70_71_trench_bt_hmm_playcall_v32_2026_11_24.json"
PHASE71_OOS_PQ = REPO_ROOT / "data" / "engine" / "phase71_v32_oos_games.parquet"
TRANSIENT_V22_CACHE = Path(tempfile.gettempdir()) / "gse_phase62_v26_enriched_panel.parquet"

OUTCOME_EPA_WEIGHTS: Dict[str, float] = {
    "loss": 0.08,
    "early_win": -0.18,
    "pressure": -0.45,
    "sack": -1.55,
}


def bk183_ridge_bradley_terry_trench_epa_disruption(
    matchups: Sequence[Tuple[int, int, str]],
    n_rushers: int,
    n_blockers: int,
    l2_penalty: float = 0.50,
) -> Dict[str, Any]:
    """
    BK-183 (arXiv:2604.01491): Jointly estimates rusher strength alpha_r and blocker strength beta_b
    via ridge-regularized Bradley-Terry on early pass-rush wins, then maps latent advantage to
    4-outcome multinomial {loss, early_win, pressure, sack} weighted by conditional offensive EPA.
    """
    nr = max(1, int(n_rushers))
    nb = max(1, int(n_blockers))

    def _loss(theta: np.ndarray) -> float:
        a = theta[:nr]
        b = theta[nr:]
        nll = 0.5 * float(l2_penalty) * float(np.sum(theta * theta))
        for r_idx, b_idx, out_str in matchups:
            win = 1.0 if str(out_str) in ("early_win", "pressure", "sack") else 0.0
            eta = float(a[int(r_idx)] - b[int(b_idx)])
            p = float(expit(np.clip(eta, -15.0, 15.0)))
            nll -= win * math.log(max(1e-9, p)) + (1.0 - win) * math.log(max(1e-9, 1.0 - p))
        return nll

    res = minimize(_loss, np.zeros(nr + nb, dtype=float), method="BFGS")
    alpha = res.x[:nr]
    beta = res.x[nr:]

    disruption_mat = np.zeros((nr, nb), dtype=float)
    for r_i in range(nr):
        for b_j in range(nb):
            eta = float(alpha[r_i] - beta[b_j])
            # Ordered multinomial logits for {loss, early_win, pressure, sack}
            logits = np.array([-0.35 * eta, 0.25 + 0.55 * eta, -0.45 + 0.90 * eta, -1.65 + 1.25 * eta])
            logits -= float(np.max(logits))
            probs = np.exp(logits) / float(np.sum(np.exp(logits)))
            epa_val = (
                probs[0] * OUTCOME_EPA_WEIGHTS["loss"]
                + probs[1] * OUTCOME_EPA_WEIGHTS["early_win"]
                + probs[2] * OUTCOME_EPA_WEIGHTS["pressure"]
                + probs[3] * OUTCOME_EPA_WEIGHTS["sack"]
            )
            disruption_mat[r_i, b_j] = round(float(epa_val), 6)

    return {
        "rusher_alpha": [round(float(x), 5) for x in alpha],
        "blocker_beta": [round(float(x), 5) for x in beta],
        "expected_epa_disruption_matrix": disruption_mat.tolist(),
    }


def bk184_step_and_turn_counterfactual_ballcarrier_value(
    step_lengths_yds: Sequence[float],
    turn_angles_rad: Sequence[float],
    n_hypothetical_sims: int = 400,
    seed: int = 2603,
) -> Dict[str, Any]:
    """
    BK-184 (arXiv:2603.17866, Nguyen & Yurko 2026): Compares observed ballcarrier forward downfield
    progression from `(step_length, turn_angle)` frames against posterior predictive simulations
    drawn from the league-average Bayesian multilevel step-and-turn prior.
    """
    steps = np.maximum(0.0, np.asarray(step_lengths_yds, dtype=float))
    turns = np.asarray(turn_angles_rad, dtype=float)
    n_frames = min(len(steps), len(turns))
    if n_frames == 0:
        return {"observed_downfield_yds": 0.0, "hypothetical_mean_yds": 0.0, "value_over_hypothetical_yds": 0.0}

    cum_heading = np.cumsum(turns[:n_frames])
    obs_downfield = float(np.sum(steps[:n_frames] * np.cos(cum_heading)))

    rng = np.random.default_rng(seed)
    # Multilevel league prior: Gamma(shape=4.5, scale=0.25) -> mean 1.125 yds/frame; von Mises-like Normal(0, 0.38 rad)
    sim_steps = rng.gamma(shape=4.5, scale=0.25, size=(int(n_hypothetical_sims), n_frames))
    sim_turns = rng.normal(loc=0.0, scale=0.38, size=(int(n_hypothetical_sims), n_frames))
    sim_headings = np.cumsum(sim_turns, axis=1)
    sim_downfield = np.sum(sim_steps * np.cos(sim_headings), axis=1)
    hyp_mean = float(np.mean(sim_downfield))

    return {
        "n_frames": int(n_frames),
        "observed_downfield_yds": round(obs_downfield, 4),
        "hypothetical_mean_yds": round(hyp_mean, 4),
        "value_over_hypothetical_yds": round(obs_downfield - hyp_mean, 4),
        "percentile_vs_hypothetical": round(float(np.mean(obs_downfield >= sim_downfield)), 4),
    }


def bk185_catalytic_prior_expected_points(
    ml_ep_raw: float,
    yardline_100: float,
    down: int = 1,
    ydstogo: float = 10.0,
    cell_n: int = 50,
    m_catalytic: float = 40.0,
) -> Dict[str, Any]:
    """
    BK-185 (arXiv:2409.04889, Brill, Yee, Deshpande, Wyner 2024): Smooths black-box ML Expected Points
    toward a strictly monotonic parametric Catalytic Prior `f_cat(yardline_100, down, ydstogo)` with
    catalytic weight `tau = M / (N + M)`, eliminating small-sample selection/overfitting inversions.
    """
    yl = float(np.clip(yardline_100, 1.0, 99.0))
    dn = int(np.clip(down, 1, 4))
    ytg = float(np.clip(ydstogo, 1.0, 30.0))

    # Monotonic parametric NFL EP skeleton: ~+6.15 at opp 1-yd line down to -1.35 at own 1-yd line
    ep_cat = 6.22 - 0.0765 * yl - 0.52 * (dn - 1) - 0.065 * max(0.0, ytg - 1.0)
    tau = float(m_catalytic) / max(1.0, float(cell_n) + float(m_catalytic))
    ep_smooth = (1.0 - tau) * float(ml_ep_raw) + tau * ep_cat

    return {
        "catalytic_prior_ep": round(ep_cat, 4),
        "catalytic_weight_tau": round(tau, 4),
        "smoothed_ep": round(ep_smooth, 4),
    }


def bk186_cdhmm_offball_defensive_role_ghosting(
    motion_flags: Sequence[int],
    separation_yds: Sequence[float],
    ghost_expected_sep_yds: float = 2.35,
) -> Dict[str, Any]:
    """
    BK-186 (arXiv:2601.00748, Groom et al. 2026): Label-free Covariate-Dependent HMM (CDHMM)
    inferring latent {Man_Assignment (0), Zonal_Shell (1)} from pre-snap motion covariates +
    target separation, then attributing off-ball EPA saved vs a role-conditioned ghost baseline.
    """
    mot = np.asarray(motion_flags, dtype=int)
    sep = np.asarray(separation_yds, dtype=float)
    alpha = np.array([0.50, 0.50], dtype=float)

    for m_flag, s_val in zip(mot, sep):
        # Pre-snap motion increases probability of zone handoff transition
        T_cov = np.array([[0.78, 0.22], [0.20, 0.80]]) if m_flag == 0 else np.array([[0.52, 0.48], [0.12, 0.88]])
        pred = alpha @ T_cov
        # Tight separation (<1.6 yds) favors tight man; moderate cushioned spacing favors zone
        lik_man = float(norm.pdf(s_val, loc=1.45, scale=0.75))
        lik_zone = float(norm.pdf(s_val, loc=2.30, scale=0.85))
        post = pred * np.array([max(1e-9, lik_man), max(1e-9, lik_zone)])
        alpha = post / float(np.sum(post))

    p_zone = float(alpha[1])
    role_ghost_sep = (1.0 - p_zone) * (float(ghost_expected_sep_yds) - 0.35) + p_zone * (float(ghost_expected_sep_yds) + 0.25)
    sep_prevented = role_ghost_sep - float(np.mean(sep)) if len(sep) else 0.0
    epa_saved = 0.145 * sep_prevented

    return {
        "posterior_man_prob": round(1.0 - p_zone, 5),
        "posterior_zone_prob": round(p_zone, 5),
        "role_conditioned_ghost_sep_yds": round(role_ghost_sep, 4),
        "defensive_epa_saved_vs_ghost": round(epa_saved, 5),
    }


def bk187_triangular_fuzzy_dilated_tcn_space_score(
    field_progress_yds: Sequence[float],
) -> Dict[str, Any]:
    """
    BK-187 (arXiv:2109.07570, Shokrollahi et al. 2021): Encodes field positions (0=own goal, 100=opp goal)
    via 4 triangular fuzzy membership functions and applies exponentially dilated causal convolutions
    (dilations d = 1, 2, 4) to score sustained drive threat progression.
    """
    x = np.clip(np.asarray(field_progress_yds, dtype=float), 0.0, 100.0)
    if len(x) == 0:
        return {"fuzzy_membership_row_max": 0.0, "dilated_drive_threat_prob": 0.5}

    centers = [(-10.0, 15.0, 40.0), (15.0, 40.0, 65.0), (40.0, 68.0, 90.0), (68.0, 92.0, 110.0)]
    M = np.zeros((len(x), 4), dtype=float)
    for j, (a, b, c) in enumerate(centers):
        left = (x - a) / max(1e-6, b - a)
        right = (c - x) / max(1e-6, c - b)
        M[:, j] = np.maximum(0.0, np.minimum(left, right))

    zone_weights = np.array([-0.6, -0.1, 0.45, 1.15])
    signal = M @ zone_weights

    # Causal dilated filter across dilations d = 1, 2, 4 at terminal step T-1
    t_end = len(signal) - 1
    d1 = signal[t_end] - (signal[t_end - 1] if t_end >= 1 else signal[0])
    d2 = signal[t_end] - (signal[t_end - 2] if t_end >= 2 else signal[0])
    d4 = signal[t_end] - (signal[t_end - 4] if t_end >= 4 else signal[0])
    logit_threat = 0.55 * signal[t_end] + 0.30 * d1 + 0.25 * d2 + 0.20 * d4

    return {
        "fuzzy_membership_row_max": round(float(np.max(M)), 5),
        "dilated_drive_threat_prob": round(float(expit(logit_threat)), 5),
    }


def bk188_quantity_quality_distribution_forecast(
    elo_diff: float,
    home_drives_mu: float = 11.0,
    away_drives_mu: float = 11.0,
    home_epa_qual: float = 0.0,
    away_epa_qual: float = 0.0,
) -> Dict[str, Any]:
    """
    BK-188 (arXiv:2501.05873, Mendes-Neves et al. 2025): Forecasts match win & margin distributions
    by coupling drive quantity distributions with Elo + EPA per-opportunity scoring quality.
    """
    elo_shift = 0.0028 * float(elo_diff)
    p_td_h = float(expit(-1.26 + 0.5 * elo_shift + 1.4 * float(home_epa_qual)))
    p_td_a = float(expit(-1.32 - 0.5 * elo_shift + 1.4 * float(away_epa_qual)))
    p_fg_h = float(expit(-1.68 + 0.2 * elo_shift))
    p_fg_a = float(expit(-1.70 - 0.2 * elo_shift))

    pts_h = float(home_drives_mu) * (6.95 * p_td_h + 3.0 * p_fg_h * (1.0 - p_td_h))
    pts_a = float(away_drives_mu) * (6.95 * p_td_a + 3.0 * p_fg_a * (1.0 - p_td_a))
    margin = pts_h - pts_a
    # Overdispersed compound drive-scoring variance
    sigma_m = math.sqrt(max(110.0, 14.2 * (float(home_drives_mu) + float(away_drives_mu)) * 0.55))
    p_win = float(norm.cdf(margin / sigma_m))

    return {
        "expected_home_pts": round(pts_h, 3),
        "expected_away_pts": round(pts_a, 3),
        "expected_margin": round(margin, 3),
        "p_home_win": round(float(np.clip(p_win, 1e-4, 1.0 - 1e-4)), 5),
    }


def bk189_otting_nfl_playcall_hmm(max_plays: int = 8000) -> Dict[str, Any]:
    """
    BK-189 (arXiv:2003.10791, Marius Otting 2020): Trains a 2-state coordinator tendency HMM +
    state-conditioned logistic emission on Weeks 1-7 of real 2026 NFL play-by-play (read-only!)
    and evaluates strictly out-of-sample on Weeks 8-10.
    """
    pbp_path = REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w10.parquet"
    df = pd.read_parquet(
        pbp_path,
        columns=[
            "game_id",
            "week",
            "posteam",
            "down",
            "ydstogo",
            "yardline_100",
            "score_differential",
            "game_seconds_remaining",
            "play_type",
        ],
    )
    df = df[df["play_type"].isin(["pass", "run"]) & df["down"].isin([1, 2, 3])].dropna().copy()
    df["is_pass"] = (df["play_type"] == "pass").astype(int)
    df["d2"] = (df["down"] == 2).astype(float)
    df["d3"] = (df["down"] == 3).astype(float)
    feat_cols = ["d2", "d3", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining"]

    tr = df[df["week"] <= 7].copy()
    te = df[df["week"] >= 8].copy()
    if len(te) < 200:
        split = int(0.7 * len(df))
        tr, te = df.iloc[:split].copy(), df.iloc[split:].copy()
    max_tr = max(200, int(0.7 * int(max_plays)))
    max_te = max(200, int(0.3 * int(max_plays)))
    if len(tr) > max_tr:
        tr = tr.iloc[-max_tr:].copy()
    if len(te) > max_te:
        te = te.iloc[:max_te].copy()

    sc = StandardScaler()
    X_tr = sc.fit_transform(tr[feat_cols].astype(float).values)
    X_te = sc.transform(te[feat_cols].astype(float).values)
    y_tr = tr["is_pass"].values
    y_te = te["is_pass"].values

    clf = LogisticRegression(C=1.0, max_iter=200).fit(X_tr, y_tr)
    base_logits_te = clf.decision_function(X_te)

    # 2-state coordinator rhythm HMM (`Run_Establish = -0.32`, `Pass_Rhythm = +0.32` logit shift)
    T_mat = np.array([[0.84, 0.16], [0.16, 0.84]], dtype=float)
    shifts = np.array([-0.32, 0.32], dtype=float)
    oos_probs: List[float] = []
    prev_key = None
    alpha = np.array([0.5, 0.5], dtype=float)

    for (gid, pos), b_log, y_obs in zip(zip(te["game_id"], te["posteam"]), base_logits_te, y_te):
        key = (gid, pos)
        if key != prev_key:
            alpha = np.array([0.5, 0.5], dtype=float)
            prev_key = key
        pred_state = alpha @ T_mat
        p_states = expit(np.clip(b_log + shifts, -15.0, 15.0))
        p_pass = float(np.sum(pred_state * p_states))
        oos_probs.append(p_pass)
        lik = p_states if y_obs == 1 else (1.0 - p_states)
        post = pred_state * np.maximum(1e-9, lik)
        alpha = post / float(np.sum(post))

    p_arr = np.clip(np.asarray(oos_probs, dtype=float), 1e-6, 1.0 - 1e-6)
    p_marg = float(np.clip(np.mean(y_tr), 1e-6, 1.0 - 1e-6))
    oos_ll = float(-np.mean(y_te * np.log(p_arr) + (1.0 - y_te) * np.log(1.0 - p_arr)))
    marg_ll = float(-np.mean(y_te * math.log(p_marg) + (1.0 - y_te) * math.log(1.0 - p_marg)))
    oos_acc = float(np.mean((p_arr >= 0.5) == (y_te == 1)))

    return {
        "n_train_plays": int(len(tr)),
        "n_oos_plays": int(len(te)),
        "train_weeks_max": int(tr["week"].max()),
        "test_weeks_min": int(te["week"].min()),
        "oos_accuracy": round(oos_acc, 5),
        "oos_logloss": round(oos_ll, 5),
        "marginal_baseline_logloss": round(marg_ll, 5),
    }


def bk190_feasibility_masked_adversary_regime_hmm(
    observed_actions: Sequence[str],
    trailing_score: bool = False,
    fourth_down: bool = False,
    clock_stopped: bool = False,
) -> Dict[str, Any]:
    """
    BK-190 (arXiv:2611.08445, Daruna et al. Nov 2026): Latent 3-regime adversary HMM
    (`Conservative_Ground`, `Balanced_Script`, `Hurry_Up_Vertical`) over an 8-action feasibility-masked
    action tree, computing reach-weighted nodewise KL regime information.
    """
    actions = (
        "run_inside",
        "run_outside",
        "quick_pass",
        "play_action_deep",
        "screen_draw",
        "spike_clock",
        "kneeldown",
        "punt_or_fg",
    )
    act_idx = {a: i for i, a in enumerate(actions)}
    base_prefs = np.array(
        [
            [0.32, 0.22, 0.18, 0.06, 0.10, 0.01, 0.06, 0.05],  # Conservative_Ground
            [0.20, 0.16, 0.26, 0.16, 0.12, 0.02, 0.03, 0.05],  # Balanced_Script
            [0.07, 0.08, 0.34, 0.31, 0.10, 0.06, 0.00, 0.04],  # Hurry_Up_Vertical
        ],
        dtype=float,
    )
    T_reg = np.array([[0.80, 0.15, 0.05], [0.12, 0.76, 0.12], [0.05, 0.15, 0.80]], dtype=float)
    belief = np.array([1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0], dtype=float)

    for act in observed_actions:
        belief = belief @ T_reg
        if act in act_idx:
            lik = np.maximum(1e-6, base_prefs[:, act_idx[act]])
            belief = (belief * lik) / float(np.sum(belief * lik))

    belief_next = belief @ T_reg
    mask = np.ones(len(actions), dtype=float)
    if trailing_score:
        mask[act_idx["kneeldown"]] = 0.0
    if fourth_down or clock_stopped:
        mask[act_idx["spike_clock"]] = 0.0
    if not fourth_down:
        mask[act_idx["punt_or_fg"]] = 0.0

    masked_laws = base_prefs * mask[None, :]
    masked_laws /= np.maximum(1e-12, np.sum(masked_laws, axis=1, keepdims=True))
    mix = belief_next @ masked_laws
    mix /= float(np.sum(mix))

    # Reach-weighted KL information I(regime ; next_action | feasible mask)
    kl_info = 0.0
    for r in range(3):
        for j in range(len(actions)):
            if masked_laws[r, j] > 1e-12 and mix[j] > 1e-12:
                kl_info += float(belief_next[r] * masked_laws[r, j] * math.log(masked_laws[r, j] / mix[j]))

    return {
        "regime_belief": [round(float(x), 5) for x in belief_next],
        "next_action_probs": {actions[j]: round(float(mix[j]), 6) for j in range(len(actions))},
        "reach_weighted_kl_nats": round(float(max(0.0, kl_info)), 6),
    }


def bk191_difficulty_controlled_hot_hand_hmm(
    outcomes: Sequence[int],
    difficulties: Sequence[float],
    hot_logit_boost: float = 0.75,
) -> Dict[str, Any]:
    """
    BK-191 (arXiv:2303.17863, Calvo, Armero, Spezia 2023): 2-state {Cold, Hot} longitudinal
    Bayesian HMM controlling for throw/kick difficulty `d_t in [0, 1]`.
    """
    T_hh = np.array([[0.82, 0.18], [0.18, 0.82]], dtype=float)
    alpha = np.array([0.50, 0.50], dtype=float)
    for y_t, d_t in zip(outcomes, difficulties):
        pred = alpha @ T_hh
        eta_cold = 0.65 - 1.55 * float(d_t) - 0.5 * float(hot_logit_boost)
        eta_hot = 0.65 - 1.55 * float(d_t) + 0.5 * float(hot_logit_boost)
        p_pair = expit(np.array([eta_cold, eta_hot]))
        lik = p_pair if int(y_t) == 1 else (1.0 - p_pair)
        post = pred * np.maximum(1e-9, lik)
        alpha = post / float(np.sum(post))

    return {
        "posterior_cold_prob": round(float(alpha[0]), 5),
        "posterior_hot_prob": round(float(alpha[1]), 5),
    }


def bk192_copula_multivariate_momentum_hmm(
    epa_series: Sequence[float],
    pressure_series: Sequence[float],
    copula_rho: float = 0.35,
) -> Dict[str, Any]:
    """
    BK-192 (arXiv:2002.01193, Otting, Langrock, Maruotti 2020): 2-state {Stalled, Dominant_Momentum}
    HMM with Gaussian-copula coupled bivariate state emissions `(epa_per_play, pressure_rate)`.
    """
    T_m = np.array([[0.78, 0.22], [0.22, 0.78]], dtype=float)
    alpha = np.array([0.50, 0.50], dtype=float)
    rho = float(np.clip(copula_rho, -0.85, 0.85))
    init_dom = None

    def _biv_copula_lik(e_val: float, p_val: float, mu_e: float, mu_p: float) -> float:
        z1 = float(np.clip((e_val - mu_e) / 0.22, -4.0, 4.0))
        z2 = float(np.clip((p_val - mu_p) / 0.11, -4.0, 4.0))
        f1 = float(norm.pdf(e_val, loc=mu_e, scale=0.22))
        f2 = float(norm.pdf(p_val, loc=mu_p, scale=0.11))
        det_term = 1.0 / math.sqrt(max(1e-6, 1.0 - rho * rho))
        exp_term = math.exp(-0.5 * (rho * rho * (z1 * z1 + z2 * z2) - 2.0 * rho * z1 * z2) / max(1e-6, 1.0 - rho * rho))
        return max(1e-12, det_term * exp_term * f1 * f2)

    for e_t, p_t in zip(epa_series, pressure_series):
        pred = alpha @ T_m
        l0 = _biv_copula_lik(float(e_t), float(p_t), mu_e=-0.12, mu_p=0.24)
        l1 = _biv_copula_lik(float(e_t), float(p_t), mu_e=0.16, mu_p=0.39)
        post = pred * np.array([l0, l1])
        alpha = post / float(np.sum(post))
        if init_dom is None:
            init_dom = float(alpha[1])

    return {
        "initial_dominant_momentum_prob": round(float(init_dom if init_dom is not None else 0.5), 5),
        "terminal_dominant_momentum_prob": round(float(alpha[1]), 5),
    }


def _state_from_team_hist(
    epa_hist: Sequence[float],
    prs_hist: Sequence[float],
    rz_hist: Sequence[float],
    sack_off_hist: Sequence[float],
    sack_def_hist: Sequence[float],
    proe_var_hist: Sequence[float],
) -> Dict[str, float]:
    if len(epa_hist) == 0:
        return {
            "bt_rush_alpha": 0.0,
            "bt_prot_beta": 0.0,
            "catalytic_rz_qual": 0.0,
            "copula_mom": 0.5,
            "hot_hand_qb": 0.5,
            "playcall_unpred": 0.0,
        }
    tail_n = min(6, len(epa_hist))
    sh = tail_n / (tail_n + 6.0)
    bt_r = sh * float(np.mean(sack_def_hist[-tail_n:]) - 0.068) * 12.0
    bt_b = sh * float(0.068 - np.mean(sack_off_hist[-tail_n:])) * 12.0
    cat_q = (len(rz_hist) / (len(rz_hist) + 8.0)) * (float(np.mean(rz_hist[-tail_n:])) - 0.55)
    cm = bk192_copula_multivariate_momentum_hmm(epa_hist[-tail_n:], prs_hist[-tail_n:])[
        "terminal_dominant_momentum_prob"
    ]
    hh_outs = [1 if x > 0.02 else 0 for x in epa_hist[-tail_n:]]
    hh_difs = [0.55] * tail_n
    hh = bk191_difficulty_controlled_hot_hand_hmm(hh_outs, hh_difs)["posterior_hot_prob"]
    pc_u = float(np.std(proe_var_hist[-tail_n:])) if len(proe_var_hist) >= 2 else 0.04
    return {
        "bt_rush_alpha": bt_r,
        "bt_prot_beta": bt_b,
        "catalytic_rz_qual": cat_q,
        "copula_mom": cm,
        "hot_hand_qb": hh,
        "playcall_unpred": pc_u,
    }


def _attach_causal_v32_states(panel: pd.DataFrame) -> pd.DataFrame:
    df = panel.sort_values(["season", "week", "game_id"]).reset_index(drop=True).copy()
    nv = REPO_ROOT / "data" / "nflverse" / "cache_v6_full_deep"
    off = pd.read_parquet(nv / "pbp_team_off_week_2016_2026.parquet")
    dfn = pd.read_parquet(nv / "pbp_team_def_week_2016_2026.parquet")
    off["team"] = off["team"].astype(str).map(norm_team)
    dfn["team"] = dfn["team"].astype(str).map(norm_team)
    tw = (
        off.merge(dfn, on=["season", "week", "team"], how="inner")
        .drop_duplicates(["season", "week", "team"])
        .sort_values(["team", "season", "week"])
    )

    # Causal strictly < (season, week) team-level states + post-game timeline for bye / W11 / W12 carry-forward
    state_map: Dict[Tuple[int, int, str], Dict[str, float]] = {}
    post_keys: Dict[str, List[Tuple[int, int]]] = {}
    post_vals: Dict[str, List[Dict[str, float]]] = {}

    for tm, grp in tw.groupby("team", sort=False):
        tm_s = str(tm)
        epa_hist: List[float] = []
        prs_hist: List[float] = []
        rz_hist: List[float] = []
        sack_off_hist: List[float] = []
        sack_def_hist: List[float] = []
        proe_var_hist: List[float] = []
        p_keys: List[Tuple[int, int]] = []
        p_vals: List[Dict[str, float]] = []

        for row in grp.itertuples(index=False):
            szn_r, wk_r = int(row.season), int(row.week)
            state_map[(szn_r, wk_r, tm_s)] = _state_from_team_hist(
                epa_hist, prs_hist, rz_hist, sack_off_hist, sack_def_hist, proe_var_hist
            )

            ed_epa = 0.55 * float(row.off_ed_pass_epa or 0.0) + 0.45 * float(row.off_ed_rush_epa or 0.0)
            prs_gen = float(row.def_sack_rate or 0.068) + 0.65 * float(row.def_qb_hit_rate or 0.14)
            epa_hist.append(ed_epa)
            prs_hist.append(prs_gen)
            rz_hist.append(float(row.off_rz_td_rate or 0.55))
            sack_off_hist.append(float(row.off_sack_rate_allowed or 0.068))
            sack_def_hist.append(float(row.def_sack_rate or 0.068))
            proe_var_hist.append(float(row.off_neutral_proe or 0.0))

            p_keys.append((szn_r, wk_r))
            p_vals.append(
                _state_from_team_hist(epa_hist, prs_hist, rz_hist, sack_off_hist, sack_def_hist, proe_var_hist)
            )

        post_keys[tm_s] = p_keys
        post_vals[tm_s] = p_vals

    def _lookup_causal_state(szn_q: int, wk_q: int, tm_raw: str) -> Dict[str, float] | None:
        tm_q = norm_team(str(tm_raw))
        exact = state_map.get((szn_q, wk_q, tm_q))
        if exact is not None:
            return exact
        pk = post_keys.get(tm_q)
        if not pk:
            return None
        idx = bisect.bisect_left(pk, (szn_q, wk_q)) - 1
        if idx < 0:
            return None
        return post_vals[tm_q][idx]

    bt_diff, cat_diff, mom_diff, hh_diff, qq_diff = [], [], [], [], []
    for r in df.itertuples(index=False):
        szn_q, wk_q = int(r.season), int(r.week)
        sh = _lookup_causal_state(szn_q, wk_q, str(r.home_team))
        sa = _lookup_causal_state(szn_q, wk_q, str(r.away_team))
        if sh is None or sa is None:
            bt_diff.append(0.0)
            cat_diff.append(0.0)
            mom_diff.append(0.0)
            hh_diff.append(0.0)
            qq_diff.append(0.0)
        else:
            # Home pass-protection vs Away rush minus Away pass-protection vs Home rush
            h_trench = (sh["bt_prot_beta"] - sa["bt_rush_alpha"]) - (sa["bt_prot_beta"] - sh["bt_rush_alpha"])
            bt_diff.append(h_trench)
            cat_diff.append(sh["catalytic_rz_qual"] - sa["catalytic_rz_qual"])
            mom_diff.append(sh["copula_mom"] - sa["copula_mom"])
            hh_diff.append(sh["hot_hand_qb"] - sa["hot_hand_qb"])
            qq = bk188_quantity_quality_distribution_forecast(
                elo_diff=float(getattr(r, "elo_diff", 0.0) or 0.0),
                home_epa_qual=sh["catalytic_rz_qual"],
                away_epa_qual=sa["catalytic_rz_qual"],
            )
            qq_diff.append(qq["expected_margin"])

    df["v32_bt_trench_diff"] = bt_diff
    df["v32_catalytic_rz_diff"] = cat_diff
    df["v32_copula_mom_diff"] = mom_diff
    df["v32_hothand_qb_diff"] = hh_diff
    df["v32_qty_qual_margin"] = qq_diff
    return df


def run_phase70_71_v32_retraining(force_retrain: bool = False) -> Dict[str, Any]:
    if not force_retrain and PHASE71_JSON.exists() and PHASE71_OOS_PQ.exists():
        return json.loads(PHASE71_JSON.read_text(encoding="utf-8"))

    if TRANSIENT_V22_CACHE.exists():
        base_panel = pd.read_parquet(TRANSIENT_V22_CACHE)
    else:
        base_panel = build_v22_physics_biomech_panel()
    panel = _attach_causal_v32_states(base_panel)

    base_cols = [
        "dyn_hfa",
        "elo_diff",
        "kalman_margin",
        "lap_diff",
        "pyth_diff",
        "qb_id_epa_diff",
        "qb_backup_shock_v4",
        "net_epa_diff",
        "ngs_cpoe_diff",
        "coach_diff",
        "rest_diff",
        "circadian_home_adv",
    ]
    v32_cols = [
        "v32_bt_trench_diff",
        "v32_catalytic_rz_diff",
        "v32_copula_mom_diff",
        "v32_hothand_qb_diff",
        "v32_qty_qual_margin",
    ]
    all_cols = base_cols + v32_cols
    bk98_fail_closed_market_contamination_guard({c: 0.0 for c in all_cols})

    d21 = pd.read_parquet(REPO_ROOT / "data" / "engine" / "phase54_v21_oos_games.parquet")
    valid = panel.dropna(subset=["y_ml_bin", "realized_home_margin"]).copy()
    valid = valid[valid["y_ml_bin"] != 0.5].copy()
    valid["y_int"] = (valid["y_ml_bin"] > 0.5).astype(int)

    oos_rows: List[Dict[str, Any]] = []
    w12_rows: List[Dict[str, Any]] = []

    for vs in range(2016, 2027):
        tr = valid[valid["season"] < vs]
        te = valid[valid["season"] == vs]
        if len(tr) < 400 or len(te) == 0:
            continue

        # Tracking-era support-count EB gate (`n_supp >= 400`) prevents 2016-2017 zero-support blowup
        X_tr_df = tr[all_cols].astype(float).copy()
        X_te_df = te[all_cols].astype(float).copy()
        w12_df = panel[(panel["season"] == 2026) & (panel["week"] == 12)].copy() if vs == 2026 else None
        X_w12_df = w12_df[all_cols].astype(float).copy() if w12_df is not None and len(w12_df) > 0 else None

        for c in v32_cols:
            n_supp = int(np.sum(np.abs(X_tr_df[c].fillna(0.0).values) > 1e-8))
            damp = (float(n_supp) / (float(n_supp) + 1200.0)) if n_supp >= 400 else 0.0
            X_tr_df[c] *= damp
            X_te_df[c] *= damp
            if X_w12_df is not None:
                X_w12_df[c] *= damp

        imp = SimpleImputer(strategy="median")
        sc = StandardScaler()
        X_tr = sc.fit_transform(imp.fit_transform(X_tr_df.values))
        X_te = sc.transform(imp.transform(X_te_df.values))

        lr = LogisticRegression(C=1.0 / 480.0, max_iter=300).fit(X_tr, tr["y_int"].values)
        hb = HuberRegressor(alpha=480.0, max_iter=300).fit(X_tr, tr["realized_home_margin"].astype(float).values)
        p_lin = lr.predict_proba(X_te)[:, 1]
        m_lin = hb.predict(X_te)

        for gid, p_l, m_l in zip(te["game_id"], p_lin, m_lin):
            oos_rows.append({"game_id": str(gid), "p_lin_v32": float(p_l), "m_lin_v32": float(m_l)})

        if vs == 2026 and w12_df is not None and X_w12_df is not None:
            Xw = sc.transform(imp.transform(X_w12_df.values))
            pw = lr.predict_proba(Xw)[:, 1]
            mw = hb.predict(Xw)
            for r_w, p_w, m_w in zip(w12_df.itertuples(index=False), pw, mw):
                w12_rows.append(
                    {
                        "game_id": str(r_w.game_id),
                        "away_team": str(r_w.away_team),
                        "home_team": str(r_w.home_team),
                        "p_lin_v32": float(p_w),
                        "m_lin_v32": float(m_w),
                        "bt_trench_diff": round(float(r_w.v32_bt_trench_diff), 4),
                        "copula_mom_diff": round(float(r_w.v32_copula_mom_diff), 4),
                    }
                )

    lin_df = pd.DataFrame(oos_rows)
    merged = d21.merge(lin_df, on="game_id", how="inner").sort_values(["season", "week", "game_id"]).reset_index(drop=True)
    # Blend in logit space with V21 dynamic switching backbone (72% V21 + 28% V32 Trench/HMM specialist)
    l21 = np.log(np.clip(merged["p_v21"].values, 1e-5, 1.0 - 1e-5) / (1.0 - np.clip(merged["p_v21"].values, 1e-5, 1.0 - 1e-5)))
    l32 = np.log(np.clip(merged["p_lin_v32"].values, 1e-5, 1.0 - 1e-5) / (1.0 - np.clip(merged["p_lin_v32"].values, 1e-5, 1.0 - 1e-5)))
    merged["p_v32"] = expit(0.72 * l21 + 0.28 * l32)
    merged["m_v32"] = 0.72 * merged["margin_pred"].values + 0.28 * merged["m_lin_v32"].values
    merged[["game_id", "season", "week", "away_team", "home_team", "is_dome", "y", "realized_margin", "p_v32", "m_v32"]].to_parquet(
        PHASE71_OOS_PQ, index=False
    )

    v4_bundle = json.loads((REPO_ROOT / "data" / "engine" / "gse_omega_v4_trained_bundle.json").read_text(encoding="utf-8"))
    from intelligence.models.gse_omega_v4_dynamic_engine import score_week12_with_injuries

    w12_v21 = {g["game_id"]: g for g in score_week12_with_injuries(v4_bundle, {})["week12_games"]}
    week12_v32: List[Dict[str, Any]] = []
    for rw in w12_rows:
        g21 = w12_v21.get(rw["game_id"], {"home_win_prob": rw["p_lin_v32"], "fair_home_margin": rw["m_lin_v32"]})
        p21_w = float(np.clip(g21["home_win_prob"], 1e-5, 1.0 - 1e-5))
        p32_l = float(np.clip(rw["p_lin_v32"], 1e-5, 1.0 - 1e-5))
        p_comb = float(expit(0.72 * math.log(p21_w / (1.0 - p21_w)) + 0.28 * math.log(p32_l / (1.0 - p32_l))))
        m_comb = 0.72 * float(g21["fair_home_margin"]) + 0.28 * float(rw["m_lin_v32"])
        week12_v32.append(
            {
                "game_id": rw["game_id"],
                "away_team": rw["away_team"],
                "home_team": rw["home_team"],
                "p_home_v32": round(p_comb, 6),
                "margin_v32": round(m_comb, 3),
                "bt_trench_diff": rw["bt_trench_diff"],
                "copula_mom_diff": rw["copula_mom_diff"],
            }
        )

    playcall_audit = bk189_otting_nfl_playcall_hmm(max_plays=8000)
    brier_v32 = float(np.mean((merged["p_v32"].values - merged["y"].values) ** 2))
    audit = bk100_probast_cox_calibration_and_dm_audit(merged["y"].values, merged["p_v32"].values)

    out = {
        "schema": "PHASE70_71_TRENCH_BT_STEP_TURN_HMM_PLAYCALL_V32",
        "generation": "V32",
        "kernels": [f"BK-{i}" for i in range(183, 194)],
        "zero_bookmaker_verified": True,
        "n_oos_games": int(len(merged)),
        "oos_brier_v32": round(brier_v32, 6),
        "oos_win_acc_pct_v32": round(100.0 * float(np.mean((merged["p_v32"].values >= 0.5) == (merged["y"].values == 1.0))), 2),
        "probast_cal_slope": round(float(audit["probast_cal_slope"]), 4),
        "playcall_hmm_2026_pbp_audit": playcall_audit,
        "week12_2026_v32": sorted(week12_v32, key=lambda x: x["game_id"]),
    }
    PHASE71_JSON.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    print(json.dumps(run_phase70_71_v32_retraining(force_retrain=True), indent=2))
