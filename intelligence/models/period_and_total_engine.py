"""Layered total/margin engine, discrete drive-scoring 1Q/1H periods, and correlated team volume.

Implements THE STACK cleanly:
  Layer 1 = Market Total & Spread line as unbiased anchor.
  Layer 2 = Indoor/RZ-TD/Secondary/Pace/ML-residual overlay without shrinking high-total
            dome shootouts down toward league average.
Period simulation uses discrete scoring drives ({0, 2, 3, 6, 7, 8} atoms) summing cleanly
to Quarter 1, Halftime (1H), and Full-Game points with realistic 0-0 / 3-0 Q1 mass.
"""
from __future__ import annotations

from typing import Any, Mapping

import numpy as np

from intelligence.models.market_residual_ml_stack import predict_market_residuals


def compute_layered_game_expectation(
    game_ctx: Mapping[str, Any],
    market_layer1: Mapping[str, float] | None,
    residual_bundle: Mapping[str, Any] | None = None,
    mode: str = "layered_stack",
) -> dict[str, float]:
    """Compute game expected total & home margin anchored on Layer 1 market + Layer 2 situations."""
    m_tot = float((market_layer1 or {}).get("total", game_ctx.get("total_line", 44.5)))
    m_spread_hm = float((market_layer1 or {}).get("home_spread", game_ctx.get("home_spread", -2.5)))
    # home_spread = -8.0 means home favored by 8.0 -> home_margin = +8.0
    m_hm_margin = -m_spread_hm

    indoor = bool(game_ctx.get("indoor", False))
    off_rz = 0.5 * (float(game_ctx.get("off_rz_td_aw", 0.56)) + float(game_ctx.get("off_rz_td_hm", 0.56)))
    def_rz = 0.5 * (float(game_ctx.get("def_rz_td_aw", 0.56)) + float(game_ctx.get("def_rz_td_hm", 0.56)))
    db_outs = float(game_ctx.get("db_out_count", 0))
    pace_sec = float(game_ctx.get("pace_sec", 27.5))
    wind = float(game_ctx.get("wind_mph", 0.0 if indoor else 6.0))

    # Layer 2 situational total overlay: additive around market anchor (NEVER shrinking high totals toward 44.4)
    rz_env = (0.5 * (off_rz + def_rz) - 0.56) * 14.0
    indoor_shootout_boost = (1.65 + (0.95 if m_tot >= 50.0 else 0.0)) if indoor else max(-3.2, -0.14 * max(0.0, wind - 11.0))
    db_adj = min(2.4, db_outs * 0.55)
    pace_adj = float(np.clip((27.5 - pace_sec) * 0.55, -2.5, 2.5))
    ml_res = predict_market_residuals(residual_bundle, game_ctx)

    layer2_tot_delta = 0.45 * rz_env + 0.55 * indoor_shootout_boost + 0.45 * db_adj + 0.40 * pace_adj + 0.55 * ml_res["total_residual"]
    layer2_tot_delta = float(np.clip(layer2_tot_delta, -5.0, 5.5))

    if mode == "layered_stack":
        exp_total = float(np.clip(m_tot + layer2_tot_delta, 29.0, 74.0))
        exp_hm_margin = float(np.clip(m_hm_margin + float(np.clip(ml_res["margin_residual"], -3.5, 3.5)), -24.0, 24.0))
    else:
        exp_total = float(np.clip(m_tot + layer2_tot_delta * 0.5, 29.0, 74.0))
        exp_hm_margin = float(m_hm_margin)

    mu_hm = float(np.clip(0.5 * (exp_total + exp_hm_margin), 9.5, 44.0))
    mu_aw = float(np.clip(0.5 * (exp_total - exp_hm_margin), 9.5, 44.0))
    return {
        "total_mean": round(mu_aw + mu_hm, 3),
        "home_margin_mean": round(mu_hm - mu_aw, 3),
        "mu_aw": round(mu_aw, 3),
        "mu_hm": round(mu_hm, 3),
        "layer2_total_delta": round(layer2_tot_delta, 3),
    }


_VALID_Q1_ATOMS = np.array([0, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 24, 28], dtype=np.int32)


def _sample_discrete_quarter_points(
    mean_pts_vec: np.ndarray,
    rng: np.random.Generator,
) -> np.ndarray:
    """Sample realistic discrete NFL scoring points from drive events (0, 2, 3, 5, 6, 7, 8...)."""
    # Mean points per scoring drive ~= 5.50 (61% TD=7, 34% FG=3, 3% TDmiss=6, 1.5% TD2=8, 0.5% Safety=2)
    avg_pts_per_score = 5.50
    lam = np.clip(mean_pts_vec / avg_pts_per_score, 0.08, 2.8)
    # Gamma dispersion on drive rate keeps empirical Q1 variance realistic and P(Q1==0) around 35%-45%
    lam_w = lam * rng.gamma(7.5, 1.0 / 7.5, size=len(mean_pts_vec))
    n_td7 = rng.poisson(0.61 * lam_w)
    n_fg3 = rng.poisson(0.34 * lam_w)
    n_td6 = rng.poisson(0.03 * lam_w)
    n_td8 = rng.poisson(0.015 * lam_w)
    n_saf2 = (rng.random(len(mean_pts_vec)) < np.minimum(0.02, 0.005 * lam_w)).astype(np.int32)
    raw = (7 * n_td7 + 3 * n_fg3 + 6 * n_td6 + 8 * n_td8 + 2 * n_saf2).astype(np.int32)
    # Snap rare multi-safety / >=5-drive tails onto valid NFL quarter scoring atoms
    idx = np.argmin(np.abs(raw[:, None] - _VALID_Q1_ATOMS[None, :]), axis=1)
    return _VALID_Q1_ATOMS[idx]


def simulate_discrete_period_scores(
    mu_aw: float,
    mu_hm: float,
    q1_share_shift: float = 0.0,
    h1_share_shift: float = 0.0,
    n_worlds: int = 10000,
    rng: np.random.Generator | None = None,
) -> dict[str, np.ndarray]:
    """Simulate exact discrete NFL drive scores across Q1, Q2, H2 preserving Q1+Q2=1H & 1H+H2=Full."""
    r = rng if rng is not None else np.random.default_rng(42)
    q1_sh = float(np.clip(0.212 + float(q1_share_shift), 0.15, 0.29))
    h1_sh = float(np.clip(0.495 + float(h1_share_shift), 0.42, 0.58))
    q2_sh = max(0.14, h1_sh - q1_sh)
    h2_sh = max(0.32, 1.0 - h1_sh)

    # Correlated game environment + opposing game-script tilt across 10,000 worlds
    z_env = r.normal(0.0, 1.0, size=n_worlds)
    z_aw_perf = 0.45 * z_env + 0.893 * r.normal(0.0, 1.0, size=n_worlds)
    z_hm_perf = 0.45 * z_env + 0.893 * r.normal(0.0, 1.0, size=n_worlds)
    z_script = r.normal(0.0, 1.0, size=n_worlds)

    scale_aw = np.clip(1.0 + 0.14 * z_aw_perf + 0.09 * z_script, 0.45, 1.85)
    scale_hm = np.clip(1.0 + 0.14 * z_hm_perf - 0.09 * z_script, 0.45, 1.85)

    q1_aw = _sample_discrete_quarter_points(mu_aw * q1_sh * scale_aw, r)
    q2_aw = _sample_discrete_quarter_points(mu_aw * q2_sh * scale_aw, r)
    q3_aw = _sample_discrete_quarter_points(mu_aw * (0.50 * h2_sh) * scale_aw, r)
    q4_aw = _sample_discrete_quarter_points(mu_aw * (0.50 * h2_sh) * scale_aw, r)

    q1_hm = _sample_discrete_quarter_points(mu_hm * q1_sh * scale_hm, r)
    q2_hm = _sample_discrete_quarter_points(mu_hm * q2_sh * scale_hm, r)
    q3_hm = _sample_discrete_quarter_points(mu_hm * (0.50 * h2_sh) * scale_hm, r)
    q4_hm = _sample_discrete_quarter_points(mu_hm * (0.50 * h2_sh) * scale_hm, r)

    h1_aw = q1_aw + q2_aw
    h1_hm = q1_hm + q2_hm
    pts_aw = h1_aw + q3_aw + q4_aw
    pts_hm = h1_hm + q3_hm + q4_hm

    return {
        "q1_aw": q1_aw.astype(np.float32),
        "q1_hm": q1_hm.astype(np.float32),
        "h1_aw": h1_aw.astype(np.float32),
        "h1_hm": h1_hm.astype(np.float32),
        "pts_aw": pts_aw.astype(np.float32),
        "pts_hm": pts_hm.astype(np.float32),
    }


def simulate_correlated_team_volume(
    team_pts: np.ndarray,
    opp_pts: np.ndarray,
    base_pass_rate: float,
    is_indoor: bool,
    rng: np.random.Generator,
) -> dict[str, np.ndarray]:
    """Simulate team pass share and play count with widened run-heavy leading script floor (0.34)."""
    pts_a = np.asarray(team_pts, dtype=np.float64)
    pts_o = np.asarray(opp_pts, dtype=np.float64)
    n_worlds = len(pts_a)

    wp = 1.0 / (1.0 + np.exp(-np.clip((pts_a - pts_o) / 7.2, -6.0, 6.0)))
    # Negative margin (trailing) spikes pass rate; comfortable lead shifts run-heavy down to 0.34 floor
    wp_shift = np.where(
        wp < 0.22,
        0.055,
        np.where(wp < 0.35, 0.025, np.where(wp > 0.72, -0.095, -0.065 * (wp - 0.50))),
    )
    script_noise = rng.normal(0.0, 0.042, size=n_worlds)
    pass_share = np.clip(float(base_pass_rate) + 0.005 * (pts_o - pts_a) + wp_shift + script_noise, 0.34, 0.80)

    pace_plays = 62.5 + (1.2 if is_indoor else 0.0) + 0.16 * ((pts_a + pts_o) - 44.5)
    total_plays = np.clip(rng.normal(pace_plays, 5.8, size=n_worlds), 44.0, 86.0)
    team_pass_att = np.clip(total_plays * pass_share, 15.0, 56.0)
    team_rush_att = np.clip(total_plays * (1.0 - pass_share), 13.0, 48.0)
    return {
        "pass_share": pass_share.astype(np.float32),
        "total_plays": total_plays.astype(np.float32),
        "team_pass_att": team_pass_att.astype(np.float32),
        "team_rush_att": team_rush_att.astype(np.float32),
    }
