"""
Stream 16C (Part B): Counterfactual NFL Ghosts & Bayesian Step-and-Turn Spatial Evaluators
===========================================================================================

Mathematical implementations of:
  1. Yurko, Nguyen & Pelechrinis (arXiv:2406.17220v2): Counterfactual Ghost Defender EPV
     marginalizing weighted 2D spatial ghost distributions against an EPV surface with
     paired bootstrap confidence bounds.
  2. Nguyen & Yurko (arXiv:2603.17866v3): Generative Bayesian Step-and-Turn rollout with
     Gamma step-length draws and von Mises turn-angle draws whose log-concentration
     depends positively on sampled step length (`log kappa = gamma0 + gamma1 * s + w_j`).
  3. Kim et al. (arXiv:2608.30227v2, ELASTIC): Candidate frame compatibility scoring &
     repeat-augmented Needleman-Wunsch event-tracking synchronization.
  4. Gutierrez-Perez & Agudo (arXiv:2610.36183v1): Time-to-Arrival (TTA) lower-quantile
     heading-frame transform & two-phase SUVAT teleport-glitch floor (8 m/s^2, 9 m/s).
  5. Handina & Diao (arXiv:2609.14907v1): Strategic Decision-Focused Learning (SDFL)
     Stackelberg realized utility vs prediction-accuracy landscape & Thm. 3.7 boundary bound.
  6. Ide et al. (arXiv:2610.05961v2): MPE-inspired 3D successor-feature Bellman TD/AVI
     action valuation over {shot_value, termination_epv, attacking_third}.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Dict, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from intelligence.calibration.gse_master_compendium_2026_loader import (
    get_week11_plus_compendium_matchup_context,
)
from intelligence.coaching._shared_nflverse_cache import (
    read_parquet_cached,
    resolve_live_2026_parquet,
)
from intelligence.models.wave_ad_alphaxiv_ghosts_supermimic_combine_and_izof_kernels import (
    compute_izof_yerkes_dodson_arousal_modifier,
    compute_supermimic_differentiable_survival_shac,
)


def evaluate_nfl_ghosts_counterfactual(
    obs_defender_xy: Tuple[float, float],
    ghost_samples_xy: np.ndarray,
    ghost_weights: Optional[np.ndarray],
    epv_surface_fn: Callable[[np.ndarray], np.ndarray],
    n_boot: int = 200,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Evaluate defensive positioning value added relative to hypothetical ghost defenders:
      E[delta_catch] = EPV_obs - E_ghost[EPV(ghost)]
    Because lower offensive EPV favors the defense, positive `defender_value_added = E_ghost - EPV_obs`
    signifies superior positioning by the observed defender.
    """
    obs_arr = np.asarray(obs_defender_xy, dtype=float).reshape(1, 2)
    ghosts = np.asarray(ghost_samples_xy, dtype=float)
    if ghosts.ndim != 2 or ghosts.shape[1] != 2 or len(ghosts) < 2:
        raise ValueError("ghost_samples_xy must be shape (N, 2) with N >= 2")
    if not np.all(np.isfinite(obs_arr)) or not np.all(np.isfinite(ghosts)):
        raise ValueError("Coordinates must be finite")

    if ghost_weights is None:
        w = np.full(len(ghosts), 1.0 / len(ghosts), dtype=float)
    else:
        w = np.asarray(ghost_weights, dtype=float)
        if w.shape != (len(ghosts),) or np.any(w < 0) or float(np.sum(w)) <= 0:
            raise ValueError("ghost_weights must be non-negative with positive sum matching ghosts")
        w = w / float(np.sum(w))

    obs_epv = float(np.asarray(epv_surface_fn(obs_arr), dtype=float).reshape(-1)[0])
    ghost_epvs = np.asarray(epv_surface_fn(ghosts), dtype=float).reshape(-1)
    expected_ghost_epv = float(np.dot(w, ghost_epvs))
    value_added = expected_ghost_epv - obs_epv

    rng = np.random.default_rng(seed)
    boot_vals = np.empty(max(50, n_boot), dtype=float)
    n = len(ghosts)
    for b in range(len(boot_vals)):
        idx = rng.choice(n, size=n, replace=True, p=w)
        boot_vals[b] = float(np.mean(ghost_epvs[idx])) - obs_epv

    ci_lo, ci_hi = np.percentile(boot_vals, [2.5, 97.5])
    return {
        "schema": "stream_16c_nfl_ghosts_v1",
        "obs_epv": round(obs_epv, 6),
        "expected_ghost_epv": round(expected_ghost_epv, 6),
        "delta_catch_epv": round(obs_epv - expected_ghost_epv, 6),
        "defender_value_added": round(value_added, 6),
        "ci_lo": round(float(ci_lo), 6),
        "ci_hi": round(float(ci_hi), 6),
    }


def simulate_step_and_turn_hypotheticals(
    x0: float,
    y0: float,
    bearing_rad: float,
    step_shape: float,
    step_scale: float,
    mu_turn_rad: float,
    gamma0: float,
    gamma1: float,
    player_w: float = 0.0,
    n_hyp: int = 500,
    seed: int = 42,
    yardline_val_fn: Optional[Callable[[np.ndarray, np.ndarray], np.ndarray]] = None,
    obs_next_xy: Optional[Tuple[float, float]] = None,
) -> Dict[str, Any]:
    """
    Generate hypothetical 1-step spatial locations using Nguyen & Yurko (arXiv:2603.17866v3):
      s_h ~ Gamma(step_shape, step_scale)
      log kappa_h = gamma0 + gamma1 * s_h + player_w
      phi_h ~ vonMises(mu_turn_rad, kappa_h)
      (x_h, y_h) = (x0 + s_h * cos(phi_h + bearing), y0 + s_h * sin(phi_h + bearing))
    """
    if step_shape <= 0 or step_scale <= 0 or n_hyp < 10:
        raise ValueError("step_shape, step_scale must be > 0 and n_hyp >= 10")
    if not all(math.isfinite(float(v)) for v in (x0, y0, bearing_rad, mu_turn_rad, gamma0, gamma1, player_w)):
        raise ValueError("Scalar inputs must be finite")

    rng = np.random.default_rng(seed)
    steps = rng.gamma(shape=float(step_shape), scale=float(step_scale), size=n_hyp)
    log_kappa = np.clip(float(gamma0) + float(gamma1) * steps + float(player_w), -5.0, 10.0)
    kappas = np.exp(log_kappa)
    turns = np.array([rng.vonmises(float(mu_turn_rad), float(k)) for k in kappas], dtype=float)

    angles = float(bearing_rad) + turns
    hyp_x = float(x0) + steps * np.cos(angles)
    hyp_y = float(y0) + steps * np.sin(angles)

    kappa_corr = float(np.corrcoef(steps, kappas)[0, 1]) if np.std(steps) > 1e-9 and np.std(kappas) > 1e-9 else 0.0

    delta_bar = 0.0
    hyp_vals_mean = 0.0
    if yardline_val_fn is not None:
        hyp_vals = np.asarray(yardline_val_fn(hyp_x, hyp_y), dtype=float).reshape(-1)
        hyp_vals_mean = float(np.mean(hyp_vals))
        if obs_next_xy is not None:
            ox = np.asarray([obs_next_xy[0]], dtype=float)
            oy = np.asarray([obs_next_xy[1]], dtype=float)
            obs_val = float(np.asarray(yardline_val_fn(ox, oy), dtype=float).reshape(-1)[0])
            delta_bar = float(np.mean(obs_val - hyp_vals))

    return {
        "schema": "stream_16c_step_and_turn_v1",
        "n_hyp": int(n_hyp),
        "step_lengths": steps.tolist(),
        "turn_angles": turns.tolist(),
        "kappas": kappas.tolist(),
        "hyp_x": hyp_x.tolist(),
        "hyp_y": hyp_y.tolist(),
        "step_turn_kappa_corr": round(kappa_corr, 4),
        "hyp_yardline_mean": round(hyp_vals_mean, 4),
        "delta_bar": round(delta_bar, 6),
    }


CANON_32_TEAMS: frozenset[str] = frozenset(
    {
        "ARI",
        "ATL",
        "BAL",
        "BUF",
        "CAR",
        "CHI",
        "CIN",
        "CLE",
        "DAL",
        "DEN",
        "DET",
        "GB",
        "HOU",
        "IND",
        "JAX",
        "KC",
        "LA",
        "LAC",
        "LV",
        "MIA",
        "MIN",
        "NE",
        "NO",
        "NYG",
        "NYJ",
        "PHI",
        "PIT",
        "SEA",
        "SF",
        "TB",
        "TEN",
        "WAS",
    }
)

_TEAM_ALIASES: Dict[str, str] = {
    "JAC": "JAX",
    "LAR": "LA",
    "STL": "LA",
    "SD": "LAC",
    "OAK": "LV",
    "WSH": "WAS",
}

PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS: Dict[str, float] = {
    "loss": 0.0,
    "win_only": 0.009,
    "pressure": 0.103,
    "sack": 1.0,
}

_PBP_16C_COLS: Tuple[str, ...] = (
    "season_type",
    "week",
    "posteam",
    "defteam",
    "yards_after_catch",
    "air_yards",
    "complete_pass",
    "pass_attempt",
    "rushing_yards",
    "rush_attempt",
    "qb_dropback",
    "qb_hit",
    "sack",
    "epa",
)


def _clamp(val: float, lo: float, hi: float) -> float:
    return float(max(lo, min(hi, val)))


def normalize_nfl_team(team: Any) -> str:
    """Normalize NFL team abbreviations fail-closed against CANON_32_TEAMS."""
    raw = str(team or "").strip().upper()
    norm = _TEAM_ALIASES.get(raw, raw)
    if norm not in CANON_32_TEAMS:
        raise ValueError(f"Unknown NFL team code for Stream 16C: {team!r}")
    return norm


def nguyen_yurko_scaled_arcsine_step_transform(
    step_length: float | Sequence[float] | np.ndarray,
    max_step_length: float = 1.15,
) -> float | np.ndarray:
    """Scaled arcsine step-length transformation (Nguyen, Yurko et al., 2603.17866v3 App. A).

    Normalizes nonnegative step lengths s into [0, 1] by max_step_length and applies
    the strictly monotonic transformation u = 2 * arcsin(sqrt(z)) - pi / 2.
    """
    s_max = max(float(max_step_length), 1e-6)
    is_scalar = np.isscalar(step_length)
    arr = np.asarray(step_length, dtype=np.float64)
    z = np.clip(arr / s_max, 0.0, 1.0)
    out = 2.0 * np.arcsin(np.sqrt(z)) - (math.pi / 2.0)
    if is_scalar:
        return float(out)
    return out


def nguyen_yurko_inverse_scaled_arcsine_step(
    transformed_step: float | Sequence[float] | np.ndarray,
    max_step_length: float = 1.15,
) -> float | np.ndarray:
    """Exact analytical inverse of nguyen_yurko_scaled_arcsine_step_transform."""
    s_max = max(float(max_step_length), 1e-6)
    is_scalar = np.isscalar(transformed_step)
    arr = np.asarray(transformed_step, dtype=np.float64)
    theta = np.clip((arr + (math.pi / 2.0)) / 2.0, 0.0, math.pi / 2.0)
    out = s_max * (np.sin(theta) ** 2)
    if is_scalar:
        return float(out)
    return out


def pipping_gamon_multinomial_trench_disruption(
    rusher_strength: float,
    blocker_strengths: Sequence[float] = (0.0,),
    help_indicator: float = 0.0,
    category_weights: Optional[Mapping[str, float]] = None,
    intercepts: Optional[Mapping[str, float]] = None,
) -> Dict[str, Any]:
    """Early <2.5s Bradley-Terry win prob + 4-state multinomial disruption Q (2604.01491v2).

    Implements Eqs. (1)-(5) from Pipping, Gamon, Pelechrinis & Yurko (2604.01491v2):
      - Equal-weighted blocker mean 1/|Jk| * sum(b_j)
      - Early <2.5s win logit = alpha + r_i - mean(b_j) + delta * D_k
      - Multinomial outcomes over C = {loss, win_only, pressure, sack}
      - Expected disruption Q = sum_c w_c * P(C = c) with empirical EPA weights.
    """
    blockers = [float(b) for b in blocker_strengths] if blocker_strengths else [0.0]
    mean_blocker = float(sum(blockers) / len(blockers))
    r_val = float(rusher_strength)
    help_val = _clamp(float(help_indicator), 0.0, 1.0)
    net_mismatch = r_val - mean_blocker

    early_logit = _clamp(0.05 + net_mismatch - 0.35 * help_val, -12.0, 12.0)
    early_win_prob = 1.0 / (1.0 + math.exp(-early_logit))

    default_intercepts = {
        "loss": 0.0,
        "win_only": -1.15,
        "pressure": -1.25,
        "sack": -2.45,
    }
    if intercepts is not None:
        for key in default_intercepts:
            if key in intercepts:
                default_intercepts[key] = float(intercepts[key])

    rusher_slopes = {"loss": 0.0, "win_only": 0.55, "pressure": 1.05, "sack": 1.40}
    help_slopes = {"loss": 0.0, "win_only": -0.20, "pressure": -0.35, "sack": -0.55}

    etas = {}
    for outcome in ("loss", "win_only", "pressure", "sack"):
        eta = (
            default_intercepts[outcome]
            + rusher_slopes[outcome] * net_mismatch
            + help_slopes[outcome] * help_val
        )
        etas[outcome] = _clamp(eta, -20.0, 20.0)

    max_eta = max(etas.values())
    exp_etas = {k: math.exp(v - max_eta) for k, v in etas.items()}
    denom = sum(exp_etas.values())
    probs = {k: float(v / denom) for k, v in exp_etas.items()}

    weights = dict(PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS)
    if category_weights is not None:
        for key in weights:
            if key in category_weights:
                weights[key] = float(category_weights[key])

    expected_q = sum(weights[k] * probs[k] for k in ("loss", "win_only", "pressure", "sack"))
    return {
        "schema": "stream_16c_trench_bt_v1",
        "early_win_prob": round(early_win_prob, 6),
        "mean_blocker_strength": round(mean_blocker, 6),
        "net_mismatch": round(net_mismatch, 6),
        "help_indicator": round(help_val, 4),
        "outcome_probs": {k: round(v, 6) for k, v in probs.items()},
        "disruption_weights": {k: round(v, 6) for k, v in weights.items()},
        "expected_disruption_q": round(float(expected_q), 6),
    }


def szekely_combine_decay_rookie_prior(
    combine_score_z: float,
    nfl_games_played: int,
    nfl_snaps_played: int = 0,
    half_life_games: float = 2.0,
    max_combine_games: int = 4,
) -> Dict[str, Any]:
    """Strict <4-game NFL Scouting Combine decay prior (Szekely, 2303.05774v1).

    Reflects the empirical finding that Scouting Combine drills predict NFL
    matriculation (~83% RF accuracy) while failing on long-term NFL snaps
    (R^2 = 0.17, RMSE = 1,210 snaps). Zeroes combine weight once a player logs
    >= max_combine_games NFL games.
    """
    games = max(0, int(nfl_games_played))
    snaps = max(0, int(nfl_snaps_played))
    max_g = max(1, int(max_combine_games))
    hl = max(0.5, float(half_life_games))
    z_val = _clamp(float(combine_score_z), -3.5, 3.5)

    if games >= max_g:
        weight = 0.0
        active = False
    else:
        horizon_taper = max(0.0, 1.0 - (float(games) / float(max_g)))
        exp_decay = 0.5 ** (float(games) / hl)
        snap_taper = max(0.15, 1.0 - (float(snaps) / 240.0) * 0.5) if snaps > 0 else 1.0
        weight = _clamp(exp_decay * horizon_taper * snap_taper, 0.0, 1.0)
        active = weight > 0.0

    contribution = float(z_val * weight)
    return {
        "schema": "stream_16c_combine_decay_v1",
        "nfl_games_played": games,
        "nfl_snaps_played": snaps,
        "max_combine_games": max_g,
        "combine_weight": round(weight, 6),
        "combine_contribution_z": round(contribution, 6),
        "combine_prior_active": active,
        "reference_matriculation_acc": 0.83,
        "reference_r2_career_snaps": 0.17,
    }


def compute_causal_16c_spatial_profiles(
    as_of_week: Optional[int] = None,
) -> pd.DataFrame:
    """Compute strictly causal (< as_of_week) team profiles for Stream 16C from 2026 PBP."""
    pbp_path = resolve_live_2026_parquet("pbp")
    pbp_raw = read_parquet_cached(pbp_path, columns=_PBP_16C_COLS)
    if pbp_raw.empty or "week" not in pbp_raw.columns:
        return pd.DataFrame()

    df = pbp_raw.copy()
    if "season_type" in df.columns:
        df = df[df["season_type"] == "REG"]
    df["week_num"] = pd.to_numeric(df["week"], errors="coerce")
    df = df[df["week_num"].notna()]
    if as_of_week is not None:
        df = df[df["week_num"] < int(as_of_week)]
    if df.empty:
        return pd.DataFrame()

    df["pos_norm"] = df["posteam"].astype(str).str.strip().str.upper().replace(_TEAM_ALIASES)
    df["def_norm"] = df["defteam"].astype(str).str.strip().str.upper().replace(_TEAM_ALIASES)
    df = df[df["pos_norm"].isin(CANON_32_TEAMS) & df["def_norm"].isin(CANON_32_TEAMS)]
    if df.empty:
        return pd.DataFrame()

    # 1. Offensive & defensive YAC / Step-and-Turn efficiency
    cmp_mask = (pd.to_numeric(df["complete_pass"], errors="coerce").fillna(0.0) == 1.0) & df[
        "yards_after_catch"
    ].notna()
    cmp_df = df[cmp_mask].copy()
    cmp_df["yac_clipped"] = pd.to_numeric(cmp_df["yards_after_catch"], errors="coerce").clip(-5.0, 30.0)
    rush_df = df[pd.to_numeric(df["rush_attempt"], errors="coerce").fillna(0.0) == 1.0].copy()
    rush_df["step_arc"] = nguyen_yurko_scaled_arcsine_step_transform(
        pd.to_numeric(rush_df["rushing_yards"], errors="coerce").fillna(0.0).clip(0.0, 20.0) / 20.0,
        max_step_length=1.0,
    )

    off_yac_m = cmp_df.groupby("pos_norm")["yac_clipped"].agg(["count", "mean"])
    def_yac_m = cmp_df.groupby("def_norm")["yac_clipped"].agg(["count", "mean"])
    off_step_m = rush_df.groupby("pos_norm")["step_arc"].agg(["count", "mean"])
    def_step_m = rush_df.groupby("def_norm")["step_arc"].agg(["count", "mean"])

    lg_yac = float(cmp_df["yac_clipped"].mean()) if not cmp_df.empty else 5.1
    lg_step = float(rush_df["step_arc"].mean()) if not rush_df.empty else 0.0

    # 2. Trench Pipping-Gamon disruption severity per dropback
    db_df = df[pd.to_numeric(df["qb_dropback"], errors="coerce").fillna(0.0) == 1.0].copy()
    sack_v = pd.to_numeric(db_df["sack"], errors="coerce").fillna(0.0)
    hit_v = (
        (pd.to_numeric(db_df["qb_hit"], errors="coerce").fillna(0.0) == 1.0) & (sack_v == 0.0)
    ).astype(float)
    inc_win = (
        (pd.to_numeric(db_df["complete_pass"], errors="coerce").fillna(0.0) == 0.0)
        & (sack_v == 0.0)
        & (hit_v == 0.0)
    ).astype(float)
    db_df["disruption_q"] = (
        PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS["win_only"] * inc_win
        + PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS["pressure"] * hit_v
        + PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS["sack"] * sack_v
    )
    off_db_m = db_df.groupby("pos_norm")["disruption_q"].agg(["count", "mean"])
    def_db_m = db_df.groupby("def_norm")["disruption_q"].agg(["count", "mean"])
    lg_q = float(db_df["disruption_q"].mean()) if not db_df.empty else 0.085

    # 3. Sequence EPA & turnover/sack hazard for SuperMimic differentiable survival SHAC
    epa_df = df[df["epa"].notna()].copy()
    epa_df["epa_f"] = pd.to_numeric(epa_df["epa"], errors="coerce").fillna(0.0)
    epa_df["haz"] = (
        (pd.to_numeric(epa_df["sack"], errors="coerce").fillna(0.0) == 1.0)
        | (epa_df["epa_f"] <= -2.0)
    ).astype(float)
    off_epa_m = epa_df.groupby("pos_norm")[["epa_f", "haz"]].agg(["count", "mean"])
    def_epa_m = epa_df.groupby("def_norm")[["epa_f", "haz"]].agg(["count", "mean"])
    lg_epa = float(epa_df["epa_f"].mean()) if not epa_df.empty else 0.0
    lg_haz = float(epa_df["haz"].mean()) if not epa_df.empty else 0.08

    def _eb(tbl: pd.DataFrame, team: str, lg: float, k: float) -> float:
        if team not in tbl.index:
            return float(lg)
        cnt = float(tbl.loc[team, "count"])
        val = float(tbl.loc[team, "mean"])
        return float((cnt * val + k * lg) / (cnt + k))

    rows = []
    for tm in sorted(CANON_32_TEAMS):
        o_yac = _eb(off_yac_m, tm, lg_yac, 80.0)
        d_yac = _eb(def_yac_m, tm, lg_yac, 80.0)
        o_step = _eb(off_step_m, tm, lg_step, 80.0)
        d_step = _eb(def_step_m, tm, lg_step, 80.0)
        o_q = _eb(off_db_m, tm, lg_q, 90.0)
        d_q = _eb(def_db_m, tm, lg_q, 90.0)

        o_epa_cnt = (
            float(off_epa_m.loc[tm, ("epa_f", "count")]) if tm in off_epa_m.index else 0.0
        )
        o_epa_raw = (
            float(off_epa_m.loc[tm, ("epa_f", "mean")]) if tm in off_epa_m.index else lg_epa
        )
        o_haz_raw = (
            float(off_epa_m.loc[tm, ("haz", "mean")]) if tm in off_epa_m.index else lg_haz
        )
        d_epa_cnt = (
            float(def_epa_m.loc[tm, ("epa_f", "count")]) if tm in def_epa_m.index else 0.0
        )
        d_epa_raw = (
            float(def_epa_m.loc[tm, ("epa_f", "mean")]) if tm in def_epa_m.index else lg_epa
        )

        o_epa = (o_epa_cnt * o_epa_raw + 120.0 * lg_epa) / (o_epa_cnt + 120.0)
        o_haz = _clamp((o_epa_cnt * o_haz_raw + 120.0 * lg_haz) / (o_epa_cnt + 120.0), 0.02, 0.30)
        d_epa = (d_epa_cnt * d_epa_raw + 120.0 * lg_epa) / (d_epa_cnt + 120.0)

        rows.append(
            {
                "team": tm,
                "off_yac_delta": o_yac - lg_yac,
                "def_yac_supp_delta": lg_yac - d_yac,
                "off_step_delta": o_step - lg_step,
                "def_step_supp_delta": lg_step - d_step,
                "off_pass_pro_bt": (lg_q - o_q) * 18.0,
                "def_pass_rush_bt": (d_q - lg_q) * 18.0,
                "off_seq_epa_delta": o_epa - lg_epa,
                "def_seq_supp_delta": lg_epa - d_epa,
                "off_hazard_rate": o_haz,
            }
        )
    return pd.DataFrame(rows)


def evaluate_causal_16c_spatial_ghosts_step_turn_matchup(
    away_team: str,
    home_team: str,
    context: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Strictly causal Stream 16C matchup evaluator bridging Streams 16B -> 16C -> 16D.

    Guarantees:
      1. Fail-closed team validation via normalize_nfl_team.
      2. Strict causal cut (< target_week, defaulting to Week 11 for pregame Slate eval).
      3. Strict swap antisymmetry across all 4 away/home signal pairs and net diff.
      4. Zero-weight null-hold edge preserved at 0.0 pending multi-week OOS proof.
    """
    aw = normalize_nfl_team(away_team)
    hm = normalize_nfl_team(home_team)
    ctx = dict(context) if context is not None else {}
    target_week = int(ctx.get("target_week", 11))
    wind_mph = float(ctx.get("wind_mph", 6.5))
    is_indoor = bool(ctx.get("is_indoor", False))

    profiles = compute_causal_16c_spatial_profiles(as_of_week=target_week)
    neutral = {
        "off_yac_delta": 0.0,
        "def_yac_supp_delta": 0.0,
        "off_step_delta": 0.0,
        "def_step_supp_delta": 0.0,
        "off_pass_pro_bt": 0.0,
        "def_pass_rush_bt": 0.0,
        "off_seq_epa_delta": 0.0,
        "def_seq_supp_delta": 0.0,
        "off_hazard_rate": 0.08,
    }
    if profiles.empty:
        aw_p = dict(neutral)
        hm_p = dict(neutral)
    else:
        idx = profiles.set_index("team")
        aw_p = idx.loc[aw].to_dict() if aw in idx.index else dict(neutral)
        hm_p = idx.loc[hm].to_dict() if hm in idx.index else dict(neutral)

    # Wind attenuates deep air plays slightly and shifts step-turn / YAC reliance symmetrically
    wind_factor = 1.0 if is_indoor else _clamp(1.0 - max(0.0, wind_mph - 12.0) * 0.012, 0.78, 1.0)

    # 1. Spatial NFL Ghosts + Step-and-Turn composite edge (symmetric)
    aw_spatial_raw = (
        0.012 * (aw_p["off_yac_delta"] - hm_p["def_yac_supp_delta"])
        + 0.035 * (aw_p["off_step_delta"] - hm_p["def_step_supp_delta"])
    ) * wind_factor
    hm_spatial_raw = (
        0.012 * (hm_p["off_yac_delta"] - aw_p["def_yac_supp_delta"])
        + 0.035 * (hm_p["off_step_delta"] - aw_p["def_step_supp_delta"])
    ) * wind_factor
    aw_spatial_edge = round(_clamp(aw_spatial_raw, -0.05, 0.05), 6)
    hm_spatial_edge = round(_clamp(hm_spatial_raw, -0.05, 0.05), 6)

    # 2. Pipping-Gamon Bradley-Terry & Multinomial Trench Disruption edge (symmetric)
    bt_aw_off = pipping_gamon_multinomial_trench_disruption(
        rusher_strength=hm_p["def_pass_rush_bt"],
        blocker_strengths=[aw_p["off_pass_pro_bt"]],
        help_indicator=0.15,
    )
    bt_hm_off = pipping_gamon_multinomial_trench_disruption(
        rusher_strength=aw_p["def_pass_rush_bt"],
        blocker_strengths=[hm_p["off_pass_pro_bt"]],
        help_indicator=0.15,
    )
    # Lower expected disruption allowed Q favors the offense
    baseline_q = 0.055
    aw_trench_edge = round(
        _clamp((baseline_q - bt_aw_off["expected_disruption_q"]) * 0.45, -0.04, 0.04),
        6,
    )
    hm_trench_edge = round(
        _clamp((baseline_q - bt_hm_off["expected_disruption_q"]) * 0.45, -0.04, 0.04),
        6,
    )

    # 3. SuperMimic Differentiable Survival SHAC + IZOF Yerkes-Dodson Arousal (symmetric)
    aw_shac = compute_supermimic_differentiable_survival_shac(
        step_rewards=[
            float(aw_p["off_seq_epa_delta"] - hm_p["def_seq_supp_delta"]) + 0.04,
            float(aw_p["off_seq_epa_delta"] - hm_p["def_seq_supp_delta"]) + 0.06,
            float(aw_p["off_seq_epa_delta"] - hm_p["def_seq_supp_delta"]) + 0.08,
        ],
        step_term_probs=[
            _clamp(float(aw_p["off_hazard_rate"]), 0.02, 0.30),
            _clamp(float(aw_p["off_hazard_rate"]), 0.02, 0.30),
            _clamp(float(aw_p["off_hazard_rate"]), 0.02, 0.30),
        ],
        terminal_critic_val=0.35 + float(aw_p["off_seq_epa_delta"]),
        gamma=0.97,
    )
    hm_shac = compute_supermimic_differentiable_survival_shac(
        step_rewards=[
            float(hm_p["off_seq_epa_delta"] - aw_p["def_seq_supp_delta"]) + 0.04,
            float(hm_p["off_seq_epa_delta"] - aw_p["def_seq_supp_delta"]) + 0.06,
            float(hm_p["off_seq_epa_delta"] - aw_p["def_seq_supp_delta"]) + 0.08,
        ],
        step_term_probs=[
            _clamp(float(hm_p["off_hazard_rate"]), 0.02, 0.30),
            _clamp(float(hm_p["off_hazard_rate"]), 0.02, 0.30),
            _clamp(float(hm_p["off_hazard_rate"]), 0.02, 0.30),
        ],
        terminal_critic_val=0.35 + float(hm_p["off_seq_epa_delta"]),
        gamma=0.97,
    )
    aw_izof = compute_izof_yerkes_dodson_arousal_modifier(
        arousal_level=_clamp(0.55 - float(aw_p["off_hazard_rate"] - 0.08) * 0.8, 0.2, 0.9),
    )
    hm_izof = compute_izof_yerkes_dodson_arousal_modifier(
        arousal_level=_clamp(0.55 - float(hm_p["off_hazard_rate"] - 0.08) * 0.8, 0.2, 0.9),
    )
    aw_shac_izof_edge = round(
        _clamp(
            0.04 * (float(aw_shac["expected_return_j"]) - 0.38)
            + 0.15 * float(aw_izof["epa_play_modifier"]),
            -0.035,
            0.035,
        ),
        6,
    )
    hm_shac_izof_edge = round(
        _clamp(
            0.04 * (float(hm_shac["expected_return_j"]) - 0.38)
            + 0.15 * float(hm_izof["epa_play_modifier"]),
            -0.035,
            0.035,
        ),
        6,
    )

    # 4. Null-held combine / experimental placeholders remain strictly 0.0
    aw_null_hold = 0.0
    hm_null_hold = 0.0

    aw_total = aw_spatial_edge + aw_trench_edge + aw_shac_izof_edge + aw_null_hold
    hm_total = hm_spatial_edge + hm_trench_edge + hm_shac_izof_edge + hm_null_hold
    net_diff = round(aw_total - hm_total, 6)

    compendium_ctx = get_week11_plus_compendium_matchup_context(
        aw,
        hm,
        position=str(ctx.get("position", "WR")),
        stat_family=str(ctx.get("stat_family", "rec_yards")),
        target_week=target_week,
        is_home=False,
    )
    combine_policy = szekely_combine_decay_rookie_prior(combine_score_z=1.0, nfl_games_played=4)

    return {
        "schema": "stream_16c_spatial_matchup_v1",
        "away_team": aw,
        "home_team": hm,
        "target_week": target_week,
        "stream_16c_away_spatial_step_turn_edge": aw_spatial_edge,
        "stream_16c_home_spatial_step_turn_edge": hm_spatial_edge,
        "stream_16c_away_trench_bt_edge": aw_trench_edge,
        "stream_16c_home_trench_bt_edge": hm_trench_edge,
        "stream_16c_away_shac_izof_edge": aw_shac_izof_edge,
        "stream_16c_home_shac_izof_edge": hm_shac_izof_edge,
        "stream_16c_away_null_hold_edge": aw_null_hold,
        "stream_16c_home_null_hold_edge": hm_null_hold,
        "stream_16c_net_spatial_trench_shac_diff": net_diff,
        "pipping_gamon_away_pass_rush": bt_aw_off,
        "pipping_gamon_home_pass_rush": bt_hm_off,
        "supermimic_shac_summary": {"away": aw_shac, "home": hm_shac},
        "izof_arousal_profile": {"away": aw_izof, "home": hm_izof},
        "combine_decay_policy": combine_policy,
        "compendium_week11_context": compendium_ctx,
    }


def _clipped_linear_score(x: float, x0: float, x1: float) -> float:
    """ELASTIC Eq. (2) f(x; x0, x1) clipped linear normalization in [0, 1]."""
    if x1 <= x0:
        raise ValueError("x1 must exceed x0")
    if x <= x0:
        return 0.0
    if x >= x1:
        return 1.0
    return float((x - x0) / (x1 - x0))


def synchronize_events_to_tracking_elastic(
    events: Sequence[Mapping[str, Any]],
    candidates: Sequence[Mapping[str, Any]],
    *,
    repeat_penalty_r: float = -0.1,
    min_conf_threshold: float = 0.5,
) -> Dict[str, Any]:
    """
    arXiv:2608.30227v2 (Kim et al., ELASTIC, Sec. 2.3-2.5 Eqs. 2-14):
      Computes 0.25-weighted event-candidate compatibility scores over
      {outgoing, incoming, minor} categories (with p_e in P_c hard constraint),
      solves repeat-augmented Needleman-Wunsch DP (g_c=0, g_e=0, r=-0.1),
      and rejects alignments scoring below min_conf_threshold (0.5).
    """
    m = len(events)
    n = len(candidates)
    if m == 0 or n == 0:
        raise ValueError("events and candidates must be non-empty")

    scores = np.zeros((m, n), dtype=np.float64)
    for i, ev in enumerate(events):
        cat = str(ev.get("category", "outgoing")).lower()
        actor = ev.get("actor_id")
        for j, cand in enumerate(candidates):
            p_set = cand.get("associated_players")
            if actor is not None and p_set is not None and str(actor) not in {str(x) for x in p_set}:
                scores[i, j] = 0.0
                continue
            s_ba = _clipped_linear_score(float(cand.get("ball_accel_mps2", 0.0)), 0.0, 30.0)
            s_pbd = 1.0 - _clipped_linear_score(float(cand.get("player_ball_dist_m", 3.0)), 0.0, 3.0)
            if cat == "minor":
                kd_val = float(cand.get("pre_kd_m", cand.get("kick_dist_m", 0.0)))
                s_kd = _clipped_linear_score(kd_val, 0.0, 3.0)
                s_od = 1.0 - _clipped_linear_score(float(cand.get("opp_dist_m", 3.0)), 0.0, 3.0)
                scores[i, j] = 0.25 * (s_ba + s_pbd + s_kd + s_od)
            elif cat == "incoming":
                s_kd = _clipped_linear_score(float(cand.get("pre_kd_m", 0.0)), 0.0, 3.0)
                s_pbds = _clipped_linear_score(float(cand.get("post_slope_mps", 0.0)), -7.0, 0.0)
                scores[i, j] = 0.25 * (s_ba + s_pbd + s_kd + s_pbds)
            else:
                s_kd = _clipped_linear_score(float(cand.get("post_kd_m", 0.0)), 0.0, 3.0)
                s_pbds = 1.0 - _clipped_linear_score(float(cand.get("pre_slope_mps", 0.0)), 0.0, 7.0)
                scores[i, j] = 0.25 * (s_ba + s_pbd + s_kd + s_pbds)

    dp = np.zeros((m + 1, n + 1), dtype=np.float64)
    bp: List[List[str]] = [["right-gap"] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        bp[i][0] = "down-gap"

    r_pen = float(repeat_penalty_r)
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            s_ij = float(scores[i - 1, j - 1])
            c_diag = (dp[i - 1, j - 1] + s_ij, "diag-match")
            c_right = (dp[i, j - 1], "right-gap")
            c_down = (dp[i - 1, j], "down-gap")
            best_val, best_move = c_diag
            if c_right[0] > best_val:
                best_val, best_move = c_right
            if c_down[0] > best_val:
                best_val, best_move = c_down
            if i >= 2:
                c_dmatch = dp[i - 1, j] + s_ij + r_pen
                if c_dmatch > best_val:
                    best_val, best_move = c_dmatch, "down-match"
            dp[i, j] = best_val
            bp[i][j] = best_move

    matched_cand_idx: List[Optional[int]] = [None] * m
    moves_used: List[str] = []
    ii, jj = m, n
    while ii > 0 or jj > 0:
        if ii == 0:
            jj -= 1
            continue
        if jj == 0:
            ii -= 1
            continue
        mv = bp[ii][jj]
        moves_used.append(mv)
        if mv == "diag-match":
            matched_cand_idx[ii - 1] = jj - 1
            ii -= 1
            jj -= 1
        elif mv == "down-match":
            matched_cand_idx[ii - 1] = jj - 1
            ii -= 1
        elif mv == "right-gap":
            jj -= 1
        else:
            ii -= 1

    alignments: List[Dict[str, Any]] = []
    synced_cnt = 0
    for i, ev in enumerate(events):
        c_idx = matched_cand_idx[i]
        score_val = float(scores[i, c_idx]) if c_idx is not None else 0.0
        accepted = bool(c_idx is not None and score_val >= float(min_conf_threshold))
        if accepted:
            synced_cnt += 1
        alignments.append(
            {
                "event_index": i,
                "event_id": ev.get("event_id", f"e_{i}"),
                "matched_candidate_index": c_idx if accepted else None,
                "matched_ts": float(candidates[c_idx].get("frame_ts", 0.0)) if (accepted and c_idx is not None) else None,
                "compatibility_score": round(score_val, 6),
                "synchronized": accepted,
            }
        )

    return {
        "arxiv_id": "2608.30227v2",
        "optimal_dp_score": float(dp[m, n]),
        "synchronized_count": synced_cnt,
        "unsynchronized_count": m - synced_cnt,
        "alignments": alignments,
    }


def evaluate_tta_lower_quantile_and_suvat_feasibility(
    player_pos_xy: Tuple[float, float],
    player_vel_xy: Tuple[float, float],
    player_acc_xy: Tuple[float, float],
    target_xy: Tuple[float, float],
    *,
    observed_dt_s: Optional[float] = None,
    horizon_dt_s: float = 2.0,
    suvat_max_accel_mps2: float = 8.0,
    suvat_max_speed_mps: float = 9.0,
) -> Dict[str, Any]:
    """
    arXiv:2610.36183v1 (Gutierrez-Perez & Agudo, Sec. 3.1-3.4 Eqs. 1-2 & Table 1):
      - Projects target & kinematic state into player's heading frame, yielding
        the 6 Table-1 normalized features: (d/120, cos(theta), sin(theta), v/12, a_x/10, a_y/10).
      - Evaluates the two-phase heading-frame SUVAT noise floor (a_cap=8 m/s^2, v_cap=9 m/s)
        rejecting impossible teleport glitches where observed_dt_s < dt_suvat.
    """
    px, py = float(player_pos_xy[0]), float(player_pos_xy[1])
    vx, vy = float(player_vel_xy[0]), float(player_vel_xy[1])
    ax_w, ay_w = float(player_acc_xy[0]), float(player_acc_xy[1])
    tx, ty = float(target_xy[0]), float(target_xy[1])
    a_cap = float(suvat_max_accel_mps2)
    v_cap = float(suvat_max_speed_mps)
    if a_cap <= 0.0 or v_cap <= 0.0 or float(horizon_dt_s) <= 0.0:
        raise ValueError("Kinematic caps and horizon_dt_s must be positive")
    if not all(math.isfinite(x) for x in (px, py, vx, vy, ax_w, ay_w, tx, ty)):
        raise ValueError("Kinematic inputs must be finite")

    dx = tx - px
    dy = ty - py
    dist = math.hypot(dx, dy)
    speed = math.hypot(vx, vy)

    phi = math.atan2(vy, vx) if speed > 1e-9 else (math.atan2(dy, dx) if dist > 1e-9 else 0.0)
    c_phi, s_phi = math.cos(phi), math.sin(phi)
    # Rotate displacement and acceleration by -phi into heading frame
    dx_h = c_phi * dx + s_phi * dy
    dy_h = -s_phi * dx + c_phi * dy
    ax_h = c_phi * ax_w + s_phi * ay_w
    ay_h = -s_phi * ax_w + c_phi * ay_w

    cos_th = (dx_h / dist) if dist > 1e-9 else 1.0
    sin_th = (dy_h / dist) if dist > 1e-9 else 0.0

    table1_features = {
        "d_norm": _clamp(dist / 120.0, 0.0, 1.0),
        "cos_theta": _clamp(cos_th, -1.0, 1.0),
        "sin_theta": _clamp(sin_th, -1.0, 1.0),
        "v_norm": _clamp(speed / 12.0, 0.0, 1.0),
        "ax_norm": _clamp(ax_h / 10.0, -1.0, 1.0),
        "ay_norm": _clamp(ay_h / 10.0, -1.0, 1.0),
    }

    # Admissible 1D SUVAT lower bound with effective projected forward velocity v0 <= v_cap
    v0_eff = min(v_cap, max(-v_cap, speed * cos_th))
    if dist <= 1e-9:
        dt_suvat = 0.0
    else:
        t_to_vmax = max(0.0, (v_cap - v0_eff) / a_cap)
        d_accel = max(0.0, v0_eff * t_to_vmax + 0.5 * a_cap * (t_to_vmax ** 2))
        if dist <= d_accel + 1e-12:
            disc = max(0.0, v0_eff * v0_eff + 2.0 * a_cap * dist)
            dt_suvat = max(0.0, (-v0_eff + math.sqrt(disc)) / a_cap)
        else:
            dt_suvat = t_to_vmax + (dist - d_accel) / v_cap

    is_suvat_feasible = True if observed_dt_s is None else (float(observed_dt_s) >= dt_suvat - 1e-9)
    return {
        "arxiv_id": "2610.36183v1",
        "distance_m": dist,
        "heading_speed_mps": speed,
        "table1_features": table1_features,
        "dt_suvat_floor_s": dt_suvat,
        "observed_dt_s": None if observed_dt_s is None else float(observed_dt_s),
        "is_suvat_feasible": bool(is_suvat_feasible),
        "reachable_within_horizon": bool(dt_suvat <= float(horizon_dt_s)),
    }


def evaluate_strategic_dfl_stackelberg_utility(
    pred_state: Sequence[float],
    true_state: Sequence[float],
    *,
    attacker_penalty: float = 2.0,
    defender_interdict_bonus: float = 1.0,
    theorem37_c: float = 0.5,
) -> Dict[str, Any]:
    """
    arXiv:2609.14907v1 (Handina & Diao, Sec. 2.1-2.2 Eq. 1, Prop. 3.2-3.3 & Theorem 3.7):
      Computes realized Stackelberg defender utility when leader commits to alpha_hat(s_hat)
      while follower observes true exogenous state s_r and selects b* in BR_{-i}(alpha_hat, s_r).
      Demonstrates potential non-monotonicity vs prediction L2 error and Theorem 3.7 boundary risk.
    """
    s_hat = np.asarray(pred_state, dtype=np.float64)
    s_true = np.asarray(true_state, dtype=np.float64)
    n = len(s_true)
    if n < 2 or s_hat.shape != (n,):
        raise ValueError("pred_state and true_state must be 1D sequences of equal length >= 2")
    if not (np.all(np.isfinite(s_hat)) and np.all(np.isfinite(s_true))) or np.any(s_true <= 0) or np.any(s_hat <= 0):
        raise ValueError("State risk values must be strictly positive finite numbers")

    def _equalizer_allocation(risk: np.ndarray) -> np.ndarray:
        # Equalize attacker net attraction s_b * (1 - alpha_b) - penalty * alpha_b <= target
        lo, hi = -float(attacker_penalty), float(np.max(risk))
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            req = np.clip((risk - mid) / (risk + float(attacker_penalty)), 0.0, 1.0)
            if float(np.sum(req)) > 1.0:
                lo = mid
            else:
                hi = mid
        alloc = np.clip((risk - hi) / (risk + float(attacker_penalty)), 0.0, 1.0)
        s_sum = float(np.sum(alloc))
        return alloc / s_sum if s_sum > 1e-12 else np.full(len(risk), 1.0 / len(risk))

    def _realized_utility(alpha: np.ndarray, risk_true: np.ndarray) -> Tuple[float, int]:
        att_payoff = (1.0 - alpha) * risk_true - float(attacker_penalty) * alpha
        b_star = int(np.argmax(att_payoff))
        u_def = -float(risk_true[b_star]) * (1.0 - float(alpha[b_star])) + float(defender_interdict_bonus) * float(alpha[b_star])
        return u_def, b_star

    alpha_pred = _equalizer_allocation(s_hat)
    alpha_truth = _equalizer_allocation(s_true)
    u_realized, att_resp_pred = _realized_utility(alpha_pred, s_true)
    u_truth, att_resp_truth = _realized_utility(alpha_truth, s_true)

    c_clamped = _clamp(float(theorem37_c), 1e-6, 0.5)
    delta_bound = 1.0 - (1.0 - (c_clamped * math.sqrt(2.0) / float(n))) ** (n - 1)

    return {
        "arxiv_id": "2609.14907v1",
        "l2_prediction_error": float(np.linalg.norm(s_hat - s_true)),
        "realized_stackelberg_utility": float(u_realized),
        "truth_state_stackelberg_utility": float(u_truth),
        "strategic_utility_gap": float(u_realized - u_truth),
        "non_monotonic_gain_over_truth": bool(u_realized > u_truth + 1e-12),
        "follower_best_response_cell": att_resp_pred,
        "truth_follower_best_response_cell": att_resp_truth,
        "theorem37_boundary_prob_lower_bound": float(delta_bound),
    }


def compute_mpe_successor_feature_action_value(
    ball_xy_m: Tuple[float, float],
    epv_at_ball: float,
    epv_counterattack_flipped: float,
    *,
    is_shot_action: bool,
    is_possession_end: bool,
    team_took_shot_at_step: bool,
    is_defending_player: bool = False,
    continuation_h_next: Sequence[float] = (0.0, 0.0, 0.0),
    theta_weights: Sequence[float] = (1.0, -1.0, 0.05),
    pitch_length_m: float = 105.0,
    gamma: float = 1.0,
) -> Dict[str, Any]:
    """
    arXiv:2610.05961v2 (Ide et al., Sec. 3.3 Eqs. 4-6 & Sec. 4.1-4.2 Eqs. 8-9, 13-15):
      Decomposes MPE-inspired multi-agent football action value Q = h(s,a)^T theta into
      3 tactical successor-feature dimensions: {shot_value, possession_termination_epv, attacking_third}.
    """
    bx = float(ball_xy_m[0])
    if len(continuation_h_next) != 3 or len(theta_weights) != 3:
        raise ValueError("continuation_h_next and theta_weights must have dimension d=3")
    if not all(math.isfinite(float(x)) for x in (bx, epv_at_ball, epv_counterattack_flipped, pitch_length_m, gamma)):
        raise ValueError("Numeric inputs must be finite")

    att_third_x = float(pitch_length_m) / 6.0
    s_shot = 1.0 if bool(is_shot_action) else 0.0
    c_term = 1.0 if (bool(is_possession_end) and not bool(team_took_shot_at_step) and bx < att_third_x) else 0.0
    in_third = 1.0 if bx >= att_third_x else 0.0

    # Eq. (6) immediate 3D feature vector (sign-mirrored defense if evaluated symmetrically)
    sign_role = -1.0 if bool(is_defending_player) else 1.0
    z_vec = np.array(
        [
            sign_role * float(epv_at_ball) * s_shot,
            sign_role * float(epv_counterattack_flipped) * c_term,
            sign_role * in_third,
        ],
        dtype=np.float64,
    )
    h_next = np.zeros(3, dtype=np.float64) if bool(is_possession_end) else np.asarray(continuation_h_next, dtype=np.float64)
    y_td = z_vec + float(gamma) * h_next
    theta = np.asarray(theta_weights, dtype=np.float64)
    q_by_feature = y_td * theta
    q_val = float(np.sum(q_by_feature))

    return {
        "arxiv_id": "2610.05961v2",
        "immediate_reward_features_z": [float(v) for v in z_vec],
        "successor_feature_target_y": [float(v) for v in y_td],
        "q_value": q_val,
        "q_by_feature": [float(v) for v in q_by_feature],
    }
