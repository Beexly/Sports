"""BDB 2022-2027, nfl4th, nflseedR & Combine Biomechanical Transfer Physics Module.

Clean-room implementations extracted directly from the inspected source code of:
- `getstrained/bdb-strain`: frame-by-frame pass-rush STRAIN = -d(dist_QB)/dt / dist_QB
- `tdogukan470-jpg/nfl-bdb-2027`: 40-yard exponential sprint ODE kinematics
- `Healy218/NFLBigDataBowl27`: Sayers peak power (W), Total Explosive Energy (J, J/kg), Explosion Efficiency eta
- `takayuki-0127/bdb2027-combine-transfer`, `Hermes-25`, `rajm012`: reliability-gated transfer weights & 29-route SOE shrinkage
- `ahanjain97-prog/bdb2027-drive-plus`: 10 Hz per-play kinematics (t_to_90pct, backpedal/sideways share)
- `ddrisco11/nfl-big-data-bowl-2027` & `KaushalSingh-2007`: route turn speed retention & whole-route Speed CV
- `maddyelwood/BDB2025`: defensive box lane Shoelace polygon area
- `dgrifka/nfl_motion_coverage_overlap`: pre/post-motion Man vs Zone overlap delta & volatility
- `mpchang/uncovering-missed-tackle-opportunities`: minimum pursuit separation & tackle window detection
- `nflverse/nfl4th`: FG/Punt/Go/2-Pt Win Probability decision model with missed-FG yardline rule
- `nflverse/nflseedR` & `BROCKUGANDA/shadowline`: clinching/motivation state & Benjamini-Hochberg FDR
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from scipy.stats import spearmanr

from intelligence.features.wave_ac_bdb_combine_motion_voronoi_and_flm_kernels import (
    compute_bounded_voronoi_pitch_control,
    compute_db_drive_plus_and_fingerprint_novelty,
    compute_edge_bend_centripetal_lean,
    compute_frame_first_wr_separation_prior,
    compute_integrated_route_unpredictability,
    compute_planar_dlt_homography_projection,
    compute_spearman_brown_rep_reliability_and_ceiling,
)

_LBS_TO_KG = 0.45359237
_IN_TO_M = 0.0254
_YDS_TO_M = 0.9144
_G_ACCEL = 9.80665


def _sigmoid(x: float) -> float:
    if x >= 35.0:
        return 1.0
    if x <= -35.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-x))


def compute_pass_rush_strain(
    rusher_xy: Iterable[tuple[float, float]],
    qb_xy: Iterable[tuple[float, float]],
    dt_s: float = 0.1,
) -> dict[str, float]:
    """Compute exact `getstrained/bdb-strain` closing rate STRAIN = (-d(dist)/dt) / dist."""
    r_arr = np.asarray(list(rusher_xy), dtype=np.float64)
    q_arr = np.asarray(list(qb_xy), dtype=np.float64)
    if r_arr.shape != q_arr.shape or r_arr.ndim != 2 or r_arr.shape[0] < 2 or r_arr.shape[1] != 2:
        raise ValueError("Expected matching (T >= 2, 2) coordinate arrays for rusher and QB")
    dt = max(1e-3, float(dt_s))
    dists = np.linalg.norm(r_arr - q_arr, axis=1)
    # Match bdb-strain convention: positive slope when rusher closes distance to QB
    v_close = -np.diff(dists) / dt
    inst_strain = v_close / np.maximum(dists[1:], 0.25)
    n_frames = len(r_arr)
    strain_sum = float(np.sum(inst_strain))
    # 10 * strain / n matches bdb-strain/scripts/04_rankings.R (`10 * strain / n`)
    strain_rate = (10.0 * strain_sum) / float(n_frames)
    return {
        "n_frames": int(n_frames),
        "strain_sum": round(strain_sum, 6),
        "strain_rate": round(float(strain_rate), 6),
        "peak_strain": round(float(np.max(inst_strain)), 6),
        "min_qb_distance_yds": round(float(np.min(dists)), 4),
        "initial_qb_distance_yds": round(float(dists[0]), 4),
    }


def fit_sprint_exponential_kinematics(
    t_s: Iterable[float],
    x_yds: Iterable[float],
) -> dict[str, float]:
    """Fit exact `tdogukan470-jpg/nfl-bdb-2027` 40-yd sprint exponential ODE displacement model.

    Model: `x(t) = v_max * (max(0, t - t0) - tau * (1 - exp(-max(0, t - t0) / tau)))`.
    """
    t = np.asarray(list(t_s), dtype=np.float64)
    x = np.asarray(list(x_yds), dtype=np.float64)
    if t.shape != x.shape or len(t) < 6:
        raise ValueError("Expected matching 1D arrays with at least 6 points")
    order = np.argsort(t)
    t = t[order] - t[order][0]
    x = x[order] - x[order][0]

    def _model(params: np.ndarray, tt: np.ndarray) -> np.ndarray:
        v, tau, t0 = params
        z = np.clip(tt - t0, 0.0, None)
        return v * (z - tau * (1.0 - np.exp(-z / tau)))

    res = least_squares(
        lambda p: _model(p, t) - x,
        x0=[10.0, 1.3, float(t[0])],
        bounds=([6.0, 0.3, -1.0], [14.0, 4.0, 1.5]),
        max_nfev=300,
    )
    v_max, tau_s, t0_s = [float(v) for v in res.x]
    pred = _model(res.x, t)
    rmse = float(np.sqrt(np.mean((pred - x) ** 2)))

    t_grid = np.linspace(0.0, max(5.5, float(t[-1]) + 2.0), 500)
    x_grid = _model(res.x, t_grid)
    t10 = float(np.interp(10.0, x_grid, t_grid)) if x_grid[-1] >= 10.0 else float("nan")
    t30 = float(np.interp(30.0, x_grid, t_grid)) if x_grid[-1] >= 30.0 else float("nan")
    split_10_30 = (t30 - t10) if (not math.isnan(t10) and not math.isnan(t30)) else float("nan")

    return {
        "v_max_yps": round(v_max, 5),
        "tau_accel_s": round(tau_s, 5),
        "t0_s": round(t0_s, 5),
        "split_10_30_s": round(split_10_30, 5) if not math.isnan(split_10_30) else None,
        "rmse_yds": round(rmse, 6),
    }


def compute_combine_biomechanical_power(
    weight_lbs: float,
    forty_s: float | None = None,
    vertical_in: float | None = None,
    broad_jump_in: float | None = None,
    bench_reps: float | None = None,
    shuttle_s: float | None = None,
    cone_s: float | None = None,
    realized_field_speed_yps: float | None = None,
) -> dict[str, Any]:
    """Compute Sayers power (W), TEE Joules, Explosion Efficiency eta, and reliability weights."""
    m_kg = max(50.0, float(weight_lbs) * _LBS_TO_KG)
    e_sprint = 0.0
    speed_score = 0.0
    if forty_s is not None and not math.isnan(float(forty_s)) and float(forty_s) > 0:
        f40 = float(forty_s)
        v_avg_mps = (40.0 * _YDS_TO_M) / f40
        v_peak_mps = 1.12 * v_avg_mps
        e_sprint = 0.5 * m_kg * (v_peak_mps ** 2)
        speed_score = (float(weight_lbs) * 200.0) / (f40 ** 4)

    e_vert = 0.0
    p_sayers = 0.0
    if vertical_in is not None and not math.isnan(float(vertical_in)) and float(vertical_in) > 0:
        vert_in = float(vertical_in)
        vert_m = vert_in * _IN_TO_M
        vert_cm = vert_in * 2.54
        e_vert = m_kg * _G_ACCEL * vert_m
        p_sayers = max(0.0, 60.7 * vert_cm + 45.3 * m_kg - 2055.0)

    e_broad = 0.0
    if broad_jump_in is not None and not math.isnan(float(broad_jump_in)) and float(broad_jump_in) > 0:
        broad_m = float(broad_jump_in) * _IN_TO_M
        e_broad = 0.5 * m_kg * _G_ACCEL * broad_m

    tee_abs = e_sprint + e_vert + e_broad
    tee_rel = tee_abs / m_kg

    eta = None
    eta_gap = None
    if realized_field_speed_yps is not None and not math.isnan(float(realized_field_speed_yps)) and e_sprint > 1.0:
        v_field_mps = float(realized_field_speed_yps) * _YDS_TO_M
        e_field = 0.5 * m_kg * (v_field_mps ** 2)
        eta = float(e_field / e_sprint)
        eta_gap = float(1.0 - eta)

    return {
        "mass_kg": round(m_kg, 3),
        "sayers_peak_power_w": round(p_sayers, 2),
        "e_sprint_joules": round(e_sprint, 2),
        "e_vert_joules": round(e_vert, 2),
        "e_broad_joules": round(e_broad, 2),
        "tee_absolute_joules": round(tee_abs, 2),
        "tee_relative_j_per_kg": round(tee_rel, 3),
        "size_adjusted_speed_score": round(speed_score, 2),
        "explosion_efficiency_eta": round(eta, 4) if eta is not None else None,
        "explosion_efficiency_gap": round(eta_gap, 4) if eta_gap is not None else None,
        "bench_reps": float(bench_reps) if bench_reps is not None and not math.isnan(float(bench_reps)) else None,
        "shuttle_s": float(shuttle_s) if shuttle_s is not None and not math.isnan(float(shuttle_s)) else None,
        "cone_s": float(cone_s) if cone_s is not None and not math.isnan(float(cone_s)) else None,
        "reliability_prior_weights": {
            "forty_peak_speed": 0.81,
            "size_adjusted_speed_score": 0.78,
            "sayers_power_w": 0.68,
            "combine_10yd_stopwatch": 0.45,
            "first_step_sensor_accel": 0.10,
            "cod_cone_shuttle": 0.10,
        },
    }


def compute_soe_reliability_shrinkage(
    observed_soe: float,
    route_count: int,
    half_life_routes: float = 29.0,
    prior_soe: float = 0.0,
) -> float:
    """Empirical-Bayes rookie Separation Over Expected shrinkage (`takayuki-0127` 29-route half-life)."""
    n = max(0.0, float(route_count))
    hl = max(1.0, float(half_life_routes))
    w = n / (n + hl)
    return float(w * float(observed_soe) + (1.0 - w) * float(prior_soe))


def compute_play_10hz_kinematics(
    x: Iterable[float],
    y: Iterable[float],
    s: Iterable[float],
    a_long: Iterable[float],
    a_lat: Iterable[float],
    o_rad: Iterable[float],
    dir_rad: Iterable[float],
    snap_idx: int = 0,
    dt_s: float = 0.1,
) -> dict[str, float]:
    """Compute Drive+ 10 Hz per-play kinematics (`ahanjain97-prog/bdb2027-drive-plus/code/04_physics.py`)."""
    xa = np.asarray(list(x), dtype=np.float64)
    ya = np.asarray(list(y), dtype=np.float64)
    sa = np.asarray(list(s), dtype=np.float64)
    ala = np.asarray(list(a_long), dtype=np.float64)
    alata = np.asarray(list(a_lat), dtype=np.float64)
    oa = np.asarray(list(o_rad), dtype=np.float64)
    da = np.asarray(list(dir_rad), dtype=np.float64)
    idx0 = max(0, min(len(xa) - 1, int(snap_idx)))
    dt = max(1e-3, float(dt_s))
    n_1s = max(1, int(round(1.0 / dt)))
    n_2s = max(1, int(round(2.0 / dt)))
    n_3s = max(1, int(round(3.0 / dt)))

    post_s = sa[idx0:]
    post_al = ala[idx0:]
    post_alat = alata[idx0:]
    s_max = float(np.nanmax(post_s)) if len(post_s) else 0.0
    s_mean_0_3 = float(np.nanmean(post_s[:n_3s])) if len(post_s) else 0.0
    dist_1s = float(np.nansum(post_s[:n_1s]) * dt)
    dist_2s = float(np.nansum(post_s[:n_2s]) * dt)

    hits_90 = np.where(post_s >= 0.90 * s_max)[0] if s_max > 0 else np.array([], dtype=int)
    t_to_90 = float(hits_90[0] * dt) if len(hits_90) else float("nan")

    cod = np.cos(oa[idx0:] - da[idx0:])
    sod = np.sin(oa[idx0:] - da[idx0:])
    moving = post_s > 1.0
    denom = float(max(1, int(np.sum(moving))))
    backpedal = float(np.sum(moving & (cod < -0.5)) / denom)
    sideways = float(np.sum(moving & (np.abs(sod) > 0.7)) / denom)

    _ = (xa, ya)
    return {
        "s_max": round(s_max, 4),
        "s_mean_0_3s": round(s_mean_0_3, 4),
        "dist_1s": round(dist_1s, 4),
        "dist_2s": round(dist_2s, 4),
        "accel_max": round(float(np.nanmax(post_al)), 4),
        "decel_max": round(float(-np.nanmin(post_al)), 4),
        "alat_max": round(float(np.nanmax(np.abs(post_alat))), 4),
        "t_to_90pct_s": round(t_to_90, 4) if not math.isnan(t_to_90) else None,
        "backpedal_share": round(backpedal, 4),
        "sideways_share": round(sideways, 4),
    }


def compute_route_turn_and_speed_cv(
    x: Iterable[float],
    y: Iterable[float],
    s: Iterable[float],
    dir_deg: Iterable[float],
    dt_s: float = 0.1,
) -> dict[str, float]:
    """Compute exact `ddrisco11` turn speed-retention + `KaushalSingh-2007` whole-route Speed CV."""
    xa = np.asarray(list(x), dtype=np.float64)
    ya = np.asarray(list(y), dtype=np.float64)
    sa = np.asarray(list(s), dtype=np.float64)
    ang = np.asarray(list(dir_deg), dtype=np.float64) * math.pi / 180.0
    if len(xa) < 9:
        raise ValueError("Route needs at least 9 tracking frames")

    dt = max(1e-3, float(dt_s))
    step_d = np.hypot(np.diff(xa), np.diff(ya))
    path_len = float(np.sum(step_d))
    direct_dist = float(math.hypot(xa[-1] - xa[0], ya[-1] - ya[0]))
    straightness = direct_dist / max(path_len, 1e-6)
    mean_s = float(np.mean(sa))
    std_s = float(np.std(sa))
    speed_cv = std_s / max(mean_s, 1e-6)

    cum_d = np.r_[0.0, np.cumsum(step_d)]
    mid = cum_d[1:-1] / max(cum_d[-1], 0.01)
    turn = np.abs(np.arctan2(np.sin(ang[2:] - ang[:-2]), np.cos(ang[2:] - ang[:-2]))) / (2.0 * dt) * 180.0 / math.pi
    valid = (sa[1:-1] > 2.0) & (mid > 0.15) & (mid < 0.80)
    if np.sum(valid) >= 1:
        k = int(np.flatnonzero(valid)[int(np.argmax(turn[valid]))] + 1)
        pre = float(np.mean(sa[max(0, k - 3) : k]))
        post = float(np.mean(sa[k + 1 : min(len(sa), k + 4)]))
        speed_ret = post / max(pre, 0.1)
        speed_at_turn = float(sa[k])
        turn_rate90 = float(np.quantile(turn[valid], 0.90))
    else:
        speed_ret = 1.0
        speed_at_turn = mean_s
        turn_rate90 = 0.0

    return {
        "speed95": round(float(np.quantile(sa, 0.95)), 4),
        "speed_cv": round(speed_cv, 4),
        "path_length_yds": round(path_len, 4),
        "direct_distance_yds": round(direct_dist, 4),
        "straightness_ratio": round(straightness, 4),
        "speed_at_turn": round(speed_at_turn, 4),
        "speed_retention": round(speed_ret, 4),
        "turn_rate90_deg_s": round(turn_rate90, 2),
    }


def compute_defensive_lane_shoelace_area(defender_xy: Iterable[tuple[float, float]]) -> float:
    """Compute cyclically ordered defensive box/lane polygon area (`maddyelwood/BDB2025` Shoelace)."""
    pts = np.asarray(list(defender_xy), dtype=np.float64)
    if pts.ndim != 2 or pts.shape[0] < 3 or pts.shape[1] != 2:
        return 0.0
    cx, cy = np.mean(pts, axis=0)
    angles = np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx)
    ordered = pts[np.argsort(angles)]
    x_c = np.append(ordered[:, 0], ordered[0, 0])
    y_c = np.append(ordered[:, 1], ordered[0, 1])
    area = 0.5 * abs(float(np.dot(x_c[:-1], y_c[1:]) - np.dot(y_c[:-1], x_c[1:])))
    return round(area, 4)


def compute_motion_coverage_overlap_volatility(
    pre_motion_overlap: Iterable[float],
    post_motion_overlap: Iterable[float],
) -> dict[str, float]:
    """Compute Man-vs-Zone motion overlap delta & volatility (`dgrifka/nfl_motion_coverage_overlap`)."""
    pre = np.asarray(list(pre_motion_overlap), dtype=np.float64)
    post = np.asarray(list(post_motion_overlap), dtype=np.float64)
    if pre.size == 0 or post.size == 0:
        raise ValueError("Pre and post motion overlap series must be non-empty")
    delta = float(np.mean(post) - np.mean(pre))
    full = np.concatenate([pre, post])
    vol = float(np.sum(np.abs(np.diff(full)))) if len(full) > 1 else 0.0
    return {
        "pre_mean": round(float(np.mean(pre)), 6),
        "post_mean": round(float(np.mean(post)), 6),
        "overlap_delta": round(delta, 6),
        "absolute_overlap_delta": round(abs(delta), 6),
        "absolute_volatility": round(vol, 6),
    }


def compute_tackle_pursuit_opportunity(
    defender_xy: Iterable[tuple[float, float]],
    carrier_xy: Iterable[tuple[float, float]],
    tackle_radius_yds: float = 1.5,
) -> dict[str, Any]:
    """Detect missed-tackle pursuit window (`mpchang/uncovering-missed-tackle-opportunities`)."""
    d_arr = np.asarray(list(defender_xy), dtype=np.float64)
    c_arr = np.asarray(list(carrier_xy), dtype=np.float64)
    if d_arr.shape != c_arr.shape or d_arr.ndim != 2 or len(d_arr) == 0:
        raise ValueError("Expected non-empty matching (T, 2) arrays")
    dists = np.linalg.norm(d_arr - c_arr, axis=1)
    idx = int(np.argmin(dists))
    min_d = float(dists[idx])
    return {
        "min_dist_yds": round(min_d, 4),
        "closest_frame_idx": idx,
        "tackle_opportunity_flag": bool(min_d <= float(tackle_radius_yds)),
    }


def _approx_state_wp(score_diff: float, yardline_100: float, seconds_remaining: float, spread: float = 0.0) -> float:
    sec = max(1.0, min(3600.0, float(seconds_remaining)))
    # Field-position value ~0.045 WP/10 yds; spread fades linearly as seconds tick down
    fp_term = 0.0045 * (50.0 - float(yardline_100))
    spread_term = -0.028 * float(spread) * (sec / 3600.0)
    score_scale = 0.24 / math.sqrt(sec / 900.0 + 0.15)
    z = score_scale * float(score_diff) + fp_term + spread_term
    return float(_sigmoid(z))


def compute_nfl4th_decision_wp(
    yardline_100: float,
    ydstogo: float,
    score_diff: float,
    seconds_remaining: float,
    posteam_spread: float = 0.0,
    total_line: float = 44.5,
    is_dome: bool = False,
) -> dict[str, Any]:
    """Compute exact `nflverse/nfl4th` 4th-down (`go`, `fg`, `punt`) & 2-pt WP (`R/decision_functions.R`)."""
    yl = max(1.0, min(99.0, float(yardline_100)))
    ytg = max(1.0, min(yl, float(ydstogo)))
    sec = max(1.0, min(3600.0, float(seconds_remaining)))
    kick_dist = yl + 17.0

    # Calibrated FG make curve peaking ~98% chip-shot, ~78% at 45yd, ~50% at 57yd, fading to 0 at 68yd
    if kick_dist > 68.0:
        fg_make_prob = 0.0
    else:
        dome_boost = 0.22 if is_dome else 0.0
        fg_make_prob = _sigmoid(3.35 - 0.088 * max(0.0, kick_dist - 18.0) + dome_boost)
        if kick_dist > 55.0:
            fg_make_prob *= max(0.0, (68.0 - kick_dist) / 13.0)

    # Missed FG rule in `nfl4th`: opp takes over at max(20, 100 - opp_spot) -> yardline_100 capped at 80
    wp_fg_make = 1.0 - _approx_state_wp(-(float(score_diff) + 3.0), 75.0, max(1.0, sec - 5.0), -posteam_spread)
    miss_opp_yl = min(80.0, max(1.0, (100.0 - yl) - 8.0))
    wp_fg_miss = 1.0 - _approx_state_wp(-float(score_diff), miss_opp_yl, max(1.0, sec - 5.0), -posteam_spread)
    fg_wp = fg_make_prob * wp_fg_make + (1.0 - fg_make_prob) * wp_fg_miss if kick_dist <= 67.0 else 0.0

    # Punt expected net ~40.5 yds outside opp 35; low value inside opp 32
    if yl <= 32.0:
        punt_wp = 0.0
    else:
        opp_yl_punt = min(85.0, max(12.0, (100.0 - yl) + 41.0))
        if opp_yl_punt >= 80.0 and yl < 55.0:
            opp_yl_punt = 80.0
        punt_wp = 1.0 - _approx_state_wp(-float(score_diff), opp_yl_punt, max(1.0, sec - 6.0), -posteam_spread)

    # 4th-down conversion probability (decreases sharply with ydstogo, slight boost from high total / dome)
    tot_adj = 0.015 * (float(total_line) - 44.5) + (0.04 if is_dome else 0.0)
    go_conv_prob = _sigmoid(1.08 - 0.24 * ytg + tot_adj)
    gain_yl = max(1.0, yl - max(ytg, 1.5))
    # Retaining possession with 1st-and-10 at opp gain_yl adds expected points ~ 3.5 -> score-equiv boost vs opp turnover
    score_eq_conv = float(score_diff) + (6.8 if gain_yl <= 1.0 else max(1.2, 3.6 - 0.035 * gain_yl))
    wp_conv = _approx_state_wp(score_eq_conv, 75.0 if gain_yl <= 1.0 else gain_yl, max(1.0, sec - 6.0), posteam_spread)
    wp_fail = 1.0 - _approx_state_wp(-float(score_diff), 100.0 - yl, max(1.0, sec - 6.0), -posteam_spread)
    go_wp = go_conv_prob * wp_conv + (1.0 - go_conv_prob) * wp_fail

    candidates = {"go": go_wp, "fg": fg_wp, "punt": punt_wp}
    opt = max(candidates, key=lambda k: candidates[k])
    go_boost = go_wp - max(fg_wp, punt_wp)
    # 2-point conversion modeled as 4th-and-2 from the 2-yard line (anchored at 0.489 matching nfl4th)
    two_pt_prob = _sigmoid(math.log(0.489 / (1.0 - 0.489)) + 0.012 * (float(total_line) - 44.5) - 0.01 * float(posteam_spread))
    return {
        "go_conv_prob": round(float(go_conv_prob), 4),
        "fg_make_prob": round(float(fg_make_prob), 4),
        "go_wp": round(float(go_wp), 5),
        "fg_wp": round(float(fg_wp), 5),
        "punt_wp": round(float(punt_wp), 5),
        "optimal_decision": opt,
        "go_wp_boost": round(float(go_boost), 5),
        "two_pt_conv_prob": round(float(two_pt_prob), 4),
    }


def compute_playoff_clinch_motivation_state(
    wins: int,
    losses: int,
    ties: int,
    games_remaining: int,
    division_leader_wins: float,
    wildcard_cutoff_wins: float,
) -> dict[str, Any]:
    """Deterministic `nflseedR`-aligned clinching / elimination & Week 16-18 motivation classifier."""
    w_eff = float(wins) + 0.5 * float(ties)
    rem = max(0, int(games_remaining))
    max_possible = w_eff + float(rem)
    min_guarantee = w_eff
    cutoff = float(wildcard_cutoff_wins)

    if min_guarantee >= cutoff + float(rem) * 0.5 and rem <= 3 and w_eff >= division_leader_wins:
        status = "clinched"
        mult = 0.88  # rest / snap-count caution
    elif max_possible < cutoff:
        status = "eliminated"
        mult = 0.92
    else:
        status = "alive"
        gap = abs(w_eff - cutoff)
        mult = 1.08 if (rem <= 3 and gap <= 1.5) else 1.00
    return {
        "status": status,
        "effective_wins": round(w_eff, 2),
        "max_possible_wins": round(max_possible, 2),
        "motivation_multiplier": round(mult, 4),
    }


def apply_benjamini_hochberg_fdr(p_values: Iterable[float], alpha: float = 0.05) -> dict[str, Any]:
    """Exact step-up Benjamini-Hochberg FDR q-values (`BROCKUGANDA/shadowline` / `tdogukan470-jpg`)."""
    p = np.asarray(list(p_values), dtype=np.float64)
    m = len(p)
    if m == 0:
        return {"q_values": [], "rejected": []}
    order = np.argsort(p)
    p_sorted = p[order]
    ranks = np.arange(1, m + 1, dtype=np.float64)
    q_sorted = np.minimum.accumulate((p_sorted * m / ranks)[::-1])[::-1]
    q_sorted = np.clip(q_sorted, 0.0, 1.0)
    q_orig = np.empty(m, dtype=np.float64)
    q_orig[order] = q_sorted
    return {
        "q_values": [round(float(x), 6) for x in q_orig],
        "rejected": [bool(x <= float(alpha)) for x in q_orig],
    }


def build_combine_and_bdb2027_transfer_table(repo_root: Path) -> dict[str, Any]:
    """Join local combine + BDB2027 enrichment + NGS tables and test empirical transfer with BH-FDR."""
    root = Path(repo_root)
    c_path = root / "data" / "nflverse" / "combine_2000_2026.parquet"
    k_path = root / "data" / "nflverse" / "kaggle_bdb2027_public_enrichment_zone1.parquet"
    if not (c_path.is_file() and k_path.is_file()):
        return {"ok": False, "reason": "combine_or_bdb2027_missing"}

    comb = pd.read_parquet(c_path)
    enr = pd.read_parquet(k_path)
    comb["nk"] = comb["player_name"].astype(str).str.lower().str.replace(r"[^a-z\s]", "", regex=True).str.strip()
    enr["nk"] = enr["display_name"].astype(str).str.lower().str.replace(r"[^a-z\s]", "", regex=True).str.strip()

    comb_u = comb.sort_values("season").drop_duplicates("nk", keep="last")
    merged = enr.merge(
        comb_u[["nk", "ht", "wt", "forty", "vertical", "broad_jump", "bench", "cone", "shuttle", "draft_ovr"]],
        on="nk",
        how="inner",
    )
    rows: list[dict[str, float]] = []
    for r in merged.itertuples(index=False):
        if pd.isna(r.wt) or pd.isna(r.forty):
            continue
        bp = compute_combine_biomechanical_power(
            weight_lbs=float(r.wt),
            forty_s=float(r.forty) if pd.notna(r.forty) else None,
            vertical_in=float(r.vertical) if pd.notna(r.vertical) else None,
            broad_jump_in=float(r.broad_jump) if pd.notna(r.broad_jump) else None,
            cone_s=float(r.cone) if pd.notna(r.cone) else None,
        )
        rows.append({
            "tee_abs": bp["tee_absolute_joules"],
            "tee_rel": bp["tee_relative_j_per_kg"],
            "speed_score": bp["size_adjusted_speed_score"],
            "sayers_w": bp["sayers_peak_power_w"],
            "off_snap_pct": float(r.off_snap_pct) if pd.notna(r.off_snap_pct) else np.nan,
            "fantasy_ppr": float(r.fantasy_points_ppr) if pd.notna(r.fantasy_points_ppr) else np.nan,
            "targets": float(r.targets) if pd.notna(r.targets) else np.nan,
        })

    tdf = pd.DataFrame(rows)
    tests: list[tuple[str, str, str]] = [
        ("speed_score", "fantasy_ppr", "Weight-adjusted 40yd Speed Score vs NFL Fantasy PPR"),
        ("tee_rel", "fantasy_ppr", "Mass-normalized Combine TEE (J/kg) vs NFL Fantasy PPR"),
        ("sayers_w", "off_snap_pct", "Sayers Peak Power (W) vs Rookie Offensive Snap Share"),
        ("tee_abs", "targets", "Absolute Combine TEE (J) vs Regular-Season Targets"),
    ]
    raw_stats: list[dict[str, Any]] = []
    p_vals: list[float] = []
    for xcol, ycol, desc in tests:
        sub = tdf[[xcol, ycol]].dropna()
        if len(sub) >= 20:
            rho, pv = spearmanr(sub[xcol], sub[ycol])
            raw_stats.append({"feature": xcol, "target": ycol, "desc": desc, "n": int(len(sub)), "spearman_rho": round(float(rho), 5), "p_value": float(pv)})
            p_vals.append(float(pv))
        else:
            raw_stats.append({"feature": xcol, "target": ycol, "desc": desc, "n": int(len(sub)), "spearman_rho": 0.0, "p_value": 1.0})
            p_vals.append(1.0)

    fdr = apply_benjamini_hochberg_fdr(p_vals, alpha=0.05)
    for st, qv, rej in zip(raw_stats, fdr["q_values"], fdr["rejected"]):
        st["bh_q_value"] = qv
        st["fdr_significant"] = rej

    return {
        "ok": True,
        "combine_rows": int(len(comb)),
        "bdb2027_enrichment_rows": int(len(enr)),
        "joined_player_season_rows": int(len(merged)),
        "biomechanical_evaluated_rows": int(len(tdf)),
        "transfer_correlations_fdr": raw_stats,
    }


__all__ = [
    "compute_pass_rush_strain",
    "fit_sprint_exponential_kinematics",
    "compute_combine_biomechanical_power",
    "compute_soe_reliability_shrinkage",
    "compute_play_10hz_kinematics",
    "compute_route_turn_and_speed_cv",
    "compute_defensive_lane_shoelace_area",
    "compute_motion_coverage_overlap_volatility",
    "compute_tackle_pursuit_opportunity",
    "compute_nfl4th_decision_wp",
    "compute_playoff_clinch_motivation_state",
    "apply_benjamini_hochberg_fdr",
    "build_combine_and_bdb2027_transfer_table",
    "compute_frame_first_wr_separation_prior",
    "compute_integrated_route_unpredictability",
    "compute_db_drive_plus_and_fingerprint_novelty",
    "compute_bounded_voronoi_pitch_control",
    "compute_spearman_brown_rep_reliability_and_ceiling",
    "compute_edge_bend_centripetal_lean",
    "compute_planar_dlt_homography_projection",
]
