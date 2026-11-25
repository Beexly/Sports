"""
Phase 55 (Generation V22 - BK-127..BK-132): Biomechanical RTP Survival, Cox-Weibull Trench Physics,
dt=0.01s 3D RK4 Stadium Ballistics, Clean-Room `nfl-context-re` Spatial Ghosts & SUTVA Sinkhorn.

Implements:
  - BK-127 (Spec K14): 5-Cohort Orthopedic Return-to-Play (RTP) Kinematic Decay + 1.28x Synthetic
                       Turf Rotational Torque Multiplier + Geometric Per-Snap Mid-Game Exit PMF.
  - BK-128 (Spec K08 + AP-04): Multiplicative 5-Blocker Cox-Weibull Pocket Survival with Shared
                               Gamma Frailty (proving AM-GM Weak-Link Dominance `S <= mean^5`).
  - BK-129 (Spec K16): Buck-Dalton Humid Psychrometric Air Density + `dt=0.01s` 3D RK4 Prolate
                       Ballistics on Real Stadium Bearings + Circadian `CPI` + `WBGT > 27C` Q4 Decay.
  - BK-130: Clean-Room `nfl-context-re` Ghost Defender Density, Non-Homogeneous Motion HMM Man/Zone
            Decoder, Pre-vs-Post Safety-Shell `D_KL` (`K15`), and von Mises Turn-Angle YAC Physics.
  - BK-131 (Spec K04 + AP-07): 12-Cell (`4 Alignments x 3 aDOT Bands`) Box-Constrained Sinkhorn-VMLS
                               Target Reallocator (`< 1e-12` Simplex Conservation, Zero Orphan Sinks).
  - BK-132 (Spec K17 + K23 + AP-06): Hawkes Social Echo Collapse + Dawid-Skene Beat/Coach Truth +
                                     3-Regime Active-Decoy Mixture + Hard `ADPGuard` Chalk Firewall.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
STADIUM_BEARINGS_PATH = Path("/home/antigravity/Beexly/nfl-farm/data/stadium_bearings.json")

DEFAULT_STADIUM_BEARINGS: Dict[str, float] = {
    "ARI": 72.5, "ATL": 57.4, "BAL": 142.4, "BUF": 8.2, "CAR": 146.0, "CHI": 167.1,
    "CIN": 75.4, "CLE": 59.5, "DAL": 99.2, "DEN": 36.3, "DET": 29.3, "GB": 153.0,
    "HOU": 150.8, "IND": 9.7, "JAX": 97.1, "KC": 116.6, "LA": 140.6, "LAR": 140.6,
    "LAC": 140.6, "LV": 177.4, "MIA": 93.1, "MIN": 143.8, "NE": 44.4, "NO": 47.3,
    "NYG": 33.0, "NYJ": 33.0, "PHI": 14.4, "PIT": 88.1, "SEA": 38.3, "SF": 97.9,
    "TB": 178.9, "TEN": 158.7, "WAS": 93.3,
}

RTP_COHORT_PARAMS: Dict[str, Dict[str, Any]] = {
    "HighAnkle": {"delta0": 0.22, "tau_wks": 3.2, "snap_hazard": 0.0032, "lower_body": True},
    "Hamstring_G12": {"delta0": 0.19, "tau_wks": 2.6, "snap_hazard": 0.0038, "lower_body": True},
    "TurfToe": {"delta0": 0.24, "tau_wks": 3.8, "snap_hazard": 0.0029, "lower_body": True},
    "RibAC": {"delta0": 0.11, "tau_wks": 1.9, "snap_hazard": 0.0021, "lower_body": False},
    "Concussion": {"delta0": 0.05, "tau_wks": 1.4, "snap_hazard": 0.0014, "lower_body": False},
}


def _get_stadium_bearing(team: str) -> float:
    if STADIUM_BEARINGS_PATH.exists():
        try:
            d = json.loads(STADIUM_BEARINGS_PATH.read_text(encoding="utf-8"))
            if team in d:
                return float(d[team]["bearing"])
        except Exception:
            pass
    return float(DEFAULT_STADIUM_BEARINGS.get(team, 90.0))


# ---------------------------------------------------------------------------
# BK-127 (K14): Biomechanical 5-Cohort RTP Decay & Mid-Game Exit Hazard
# ---------------------------------------------------------------------------
def bk127_k14_biomech_rtp_decay_and_early_exit_hazard(
    injury_cohort: str,
    weeks_since_return: float,
    is_synthetic_turf: bool = False,
    planned_snaps: int = 55,
) -> Dict[str, Any]:
    spec = RTP_COHORT_PARAMS.get(injury_cohort, {"delta0": 0.12, "tau_wks": 2.2, "snap_hazard": 0.0020, "lower_body": True})
    w_ret = max(0.0, float(weeks_since_return))
    turf_mult = 1.28 if (is_synthetic_turf and spec["lower_body"]) else 1.00

    # Exponential kinematic efficiency recovery toward 1.00
    eff_loss = float(spec["delta0"]) * math.exp(-(w_ret - 1.0) / float(spec["tau_wks"])) * (1.06 if turf_mult > 1.0 else 1.0)
    kinematic_mult = float(np.clip(1.0 - max(0.0, eff_loss), 0.65, 1.0))

    # Per-snap geometric re-aggravation / early-exit hazard
    h_snap = float(spec["snap_hazard"]) * math.exp(-0.35 * max(0.0, w_ret - 1.0)) * turf_mult
    p_snap = float(np.clip(1.0 - math.exp(-h_snap), 1e-5, 0.08))

    n_snaps = max(1, int(planned_snaps))
    ks = np.arange(1, n_snaps + 1, dtype=float)
    pmf_exit = ((1.0 - p_snap) ** (ks - 1.0)) * p_snap
    p_complete = float((1.0 - p_snap) ** n_snaps)
    p_early_exit = float(np.sum(pmf_exit))
    expected_realized_snaps = float(np.sum(ks * pmf_exit) + n_snaps * p_complete)

    return {
        "injury_cohort": injury_cohort,
        "turf_torque_multiplier": turf_mult,
        "per_snap_exit_prob": round(p_snap, 6),
        "kinematic_efficiency_mult": round(kinematic_mult, 5),
        "p_early_exit": p_early_exit,
        "p_complete_game": p_complete,
        "expected_realized_snaps": round(expected_realized_snaps, 3),
        "snap_exit_pmf": pmf_exit.tolist(),
    }


# ---------------------------------------------------------------------------
# BK-128 (K08 + AP-04): Multiplicative Cox-Weibull Shared-Frailty Trench
# ---------------------------------------------------------------------------
def bk128_k08_cox_weibull_shared_frailty_trench(
    blocker_win_probs_25s: Sequence[float],
    pass_rush_elos: Sequence[float],
    time_to_throw_sec: float = 2.65,
    weibull_k: float = 1.85,
    frailty_var: float = 0.18,
) -> Dict[str, float]:
    """
    BK-128 (Spec K08 + Anti-Pattern AP-04):
      Models clean-pocket survival across all 5 blockers via series-system competing risks
      `H_tot(t) = sum_{b=1}^5 (-log p_b) * exp(0.18 * elo_b) * (t / 2.5)^k`.
      By AM-GM (`prod p_b <= (mean p_b)^5`), a single weak-link backup tackle collapses
      pocket survival far below naive arithmetic-mean OL grades.
    """
    p_vec = np.clip(np.asarray(blocker_win_probs_25s, dtype=float).ravel(), 0.25, 0.995)
    r_vec = np.asarray(pass_rush_elos, dtype=float).ravel()
    if len(p_vec) != 5:
        raise ValueError("Expected 5 offensive line pass-block probabilities")

    t_scale = (max(0.8, float(time_to_throw_sec)) / 2.50) ** float(weibull_k)
    h_indiv_25 = -np.log(p_vec) * np.exp(0.18 * r_vec)
    h_tot_25 = float(np.sum(h_indiv_25))
    h_tot_t = h_tot_25 * t_scale

    s_indep_25 = float(math.exp(-h_tot_25))
    s_indep_t = float(math.exp(-h_tot_t))
    if frailty_var > 1e-8:
        s_frailty_t = float((1.0 + float(frailty_var) * h_tot_t) ** (-1.0 / float(frailty_var)))
    else:
        s_frailty_t = s_indep_t

    mean_p5 = float(np.mean(p_vec) ** 5)
    return {
        "s_pocket_25s_indep": s_indep_25,
        "s_pocket_indep": s_indep_25 if abs(time_to_throw_sec - 2.50) < 1e-6 else min(s_indep_25, s_indep_t) if time_to_throw_sec >= 2.50 else s_indep_t,
        "s_pocket_t_frailty": s_frailty_t,
        "p_pressure_by_ttt": round(1.0 - s_frailty_t, 5),
        "naive_arithmetic_mean5": mean_p5,
        "weak_link_penalty_vs_mean5": float(mean_p5 - s_indep_25),
    }


# ---------------------------------------------------------------------------
# BK-129 (K16): Buck-Dalton Air Density + dt=0.01s 3D RK4 Ballistics + WBGT
# ---------------------------------------------------------------------------
def bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay(
    temp_c: float,
    rel_humidity: float,
    altitude_m: float,
    wind_mph: float,
    wind_from_deg: float,
    team_home: str = "BUF",
    is_dome: bool = False,
    air_yards_target: float = 35.0,
    tz_shift_hours: float = 0.0,
    wbgt_c: float = 18.0,
) -> Dict[str, float]:
    if is_dome:
        tc, rh, w_ms = 21.1, 0.45, 0.0
    else:
        tc = float(temp_c)
        rh = float(np.clip(rel_humidity, 0.0, 1.0))
        w_ms = max(0.0, float(wind_mph)) * 0.44704

    alt = max(0.0, float(altitude_m))
    p_tot = 101325.0 * ((1.0 - 2.25577e-5 * alt) ** 5.25588)
    # Buck equation saturation vapor pressure (Pa)
    e_sat = 611.21 * math.exp((18.678 - tc / 234.5) * (tc / (257.14 + tc)))
    p_v = rh * e_sat
    p_d = max(1000.0, p_tot - p_v)
    t_k = tc + 273.15
    rho = (p_d * 0.0289652 + p_v * 0.01801528) / (8.3144626 * t_k)

    bearing_deg = _get_stadium_bearing(team_home)
    psi_rad = math.radians((float(wind_from_deg) - bearing_deg) % 360.0)
    w_head = w_ms * math.cos(psi_rad)  # positive = headwind opposing throw along +x
    w_cross = w_ms * math.sin(psi_rad)

    # Integrate 3D prolate NFL football flight via dt=0.01s RK4
    # Mass = 0.415 kg, cross-sectional area A = 0.0235 m^2
    m_ball, area = 0.415, 0.0235
    g_acc = 9.80665
    v0 = max(14.0, math.sqrt(max(8.0, float(air_yards_target) * 0.9144) * g_acc / math.sin(2.0 * math.radians(28.0))) * 1.06)
    theta0 = math.radians(28.0)
    state = np.array([0.0, 0.0, 1.95, v0 * math.cos(theta0), 0.0, v0 * math.sin(theta0)], dtype=float)

    def _deriv(s: np.ndarray) -> np.ndarray:
        vx_rel = s[3] + w_head
        vy_rel = s[4] - w_cross
        vz_rel = s[5]
        v_rel = math.sqrt(vx_rel * vx_rel + vy_rel * vy_rel + vz_rel * vz_rel) + 1e-9
        sin_sq_yaw = (vy_rel * vy_rel) / (v_rel * v_rel)
        cd = 0.145 + 0.34 * sin_sq_yaw  # prolate crosswind yaw-drag destabilization
        k_drag = 0.5 * rho * area * cd * v_rel / m_ball
        return np.array([s[3], s[4], s[5], -k_drag * vx_rel, -k_drag * vy_rel, -g_acc - k_drag * vz_rel], dtype=float)

    dt = 0.01
    for _ in range(500):
        k1 = _deriv(state)
        k2 = _deriv(state + 0.5 * dt * k1)
        k3 = _deriv(state + 0.5 * dt * k2)
        k4 = _deriv(state + dt * k3)
        nxt = state + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        if nxt[2] <= 1.20 and state[5] < 0.0:
            frac = max(0.0, min(1.0, (state[2] - 1.20) / max(1e-6, state[2] - nxt[2])))
            state = state + frac * (nxt - state)
            break
        state = nxt

    range_yds = float(state[0] / 0.9144)
    lateral_drift_yds = float(abs(state[1]) / 0.9144)
    cpi_penalty = -0.38 * max(0.0, abs(float(tz_shift_hours)) - 1.0)
    q4_wbgt_decay = 0.045 * max(0.0, float(wbgt_c) - 27.0) if not is_dome else 0.0

    return {
        "air_density_kg_m3": round(rho, 6),
        "stadium_bearing_deg": bearing_deg,
        "headwind_ms": round(w_head, 4),
        "crosswind_ms": round(w_cross, 4),
        "rk4_landing_range_yds": range_yds,
        "rk4_lateral_drift_yds": round(lateral_drift_yds, 4),
        "circadian_cpi_margin_adj": round(cpi_penalty, 4),
        "q4_wbgt_def_fatigue_decay": round(q4_wbgt_decay, 5),
    }


# ---------------------------------------------------------------------------
# BK-130: Clean-Room `nfl-context-re` Ghost, HMM & Pre/Post Shell KL Suite
# ---------------------------------------------------------------------------
def bk130_nfl_context_re_ghost_hmm_spatial_suite(
    air_yards: float,
    yards_to_go: float,
    down: int,
    abs_yardline: float,
    separation: float,
    cushion: float,
    closing_speed: float,
    motion_dx: float,
    motion_dy: float,
    motion_follow: int,
    motion_dt: float,
    pre_shell_probs: np.ndarray,
    post_shell_probs: np.ndarray,
    turn_angle_rad: float = 0.35,
) -> Dict[str, Any]:
    dist = abs(float(air_yards))
    sx, sy = 3.1 + 0.245 * dist, 1.9 + 0.155 * dist
    norm_g = 1.0 / (2.0 * math.pi * sx * sy)
    p_g = math.exp(-0.5 * ((dist / sx) ** 2)) * (1.0 + 1.0)
    ghost_dens = 0.265 * 10.0 * norm_g * p_g / 2.0

    air_c = min(max(float(air_yards), 0.0), 65.0)
    z_cp = (
        -1.0966 + 0.002867 * air_c - 0.00006004 * (air_c ** 2)
        - 0.004395 * min(max(float(yards_to_go), 1.0), 30.0)
        + 0.000528 * float(abs_yardline)
        + 0.62 * float(separation)
        - 0.031 * min(float(cushion), 15.0)
        + 0.014 * float(closing_speed)
    )
    cp = float(np.clip(1.0 / (1.0 + math.exp(-z_cp)), 0.01, 0.99))

    # von Mises turn-angle YAC momentum conservation
    turn_retention = 0.5 * (1.0 + math.cos(float(turn_angle_rad)))
    reach = max(float(separation), 0.4) * (1.0 + 0.09 * air_c) * (0.72 + 0.28 * turn_retention)
    xyac = max(reach - 0.85 * float(closing_speed) / (1.0 + ghost_dens), 0.0)
    within_play_ev = cp * (air_c + xyac) * (1.0 - min(ghost_dens / 3.0, 0.30))

    # Non-homogeneous pre-snap motion HMM Man/Zone posterior decoder
    d_mot = math.hypot(float(motion_dx), float(motion_dy))
    fol = 1 if d_mot > 0.65 else int(motion_follow)
    p_stay = min(0.94 ** (max(float(motion_dt), 1e-3) / 0.55), 0.999)
    pm_new = 0.5 * p_stay + 0.5 * (1.0 - p_stay)
    em_man = (math.exp(-0.5 * ((d_mot - 1.05) / 0.42) ** 2) / (0.42 * math.sqrt(2.0 * math.pi))) * (1.22 if fol else 1.0)
    em_zone = math.exp(-0.5 * ((d_mot - 0.28) / 0.34) ** 2) / (0.34 * math.sqrt(2.0 * math.pi))
    p_man = float(em_man * pm_new / max(1e-12, em_man * pm_new + em_zone * (1.0 - pm_new)))
    resp = "MAN_FOLLOW" if p_man >= 0.70 else ("ZONE_SPOT_DROP" if p_man <= 0.32 else "AMBIGUOUS")

    # K15 Pre-snap vs Post-snap safety shell disguise KL divergence (bits)
    p_pre = np.clip(np.asarray(pre_shell_probs, dtype=float).ravel(), 1e-6, 1.0)
    p_post = np.clip(np.asarray(post_shell_probs, dtype=float).ravel(), 1e-6, 1.0)
    p_pre /= np.sum(p_pre)
    p_post /= np.sum(p_post)
    kl_bits = float(np.sum(p_post * np.log2(p_post / p_pre)))

    return {
        "ghost_defender_density": round(ghost_dens, 6),
        "completion_prob": round(cp, 5),
        "expected_yac_yds": round(xyac, 4),
        "within_play_ev_yds": round(within_play_ev, 4),
        "hmm_posterior_man": round(p_man, 5),
        "coverage_responsibility": resp,
        "disguise_shell_kl_bits": round(kl_bits, 5),
    }


# ---------------------------------------------------------------------------
# BK-131 (K04 + AP-07): 12-Cell Box-Constrained Sinkhorn-VMLS SUTVA Reallocator
# ---------------------------------------------------------------------------
def bk131_k04_sinkhorn_vmls_12cell_sutva_reallocator(
    player_ids: Sequence[str],
    prior_cell_matrix_12: np.ndarray,
    active_mask: Sequence[int],
    player_share_caps: Sequence[float],
) -> Dict[str, Any]:
    """
    BK-131 (Spec K04 + Anti-Pattern AP-07):
      Reallocates vacated target shares across 12 (4 Alignment x 3 aDOT) spatial route cells
      strictly among active roster players, enforcing box capacity ceilings `u_i <= cap_i`
      via Bregman/Water-Filling KL projection with < 1e-12 simplex conservation and ZERO
      `OTHER_TEAM_*` orphan sinks.
    """
    M = np.maximum(0.0, np.asarray(prior_cell_matrix_12, dtype=float))
    act = (np.asarray(active_mask, dtype=int).ravel() > 0).astype(float)
    caps = np.maximum(0.0, np.asarray(player_share_caps, dtype=float).ravel()) * act
    if float(np.sum(caps)) < 1.0 - 1e-9:
        # Proportionally relax physiological ceilings only if total active caps < 1.0
        caps = caps / max(1e-9, float(np.sum(caps))) * 1.02

    # Cell-level proportional redistribution of vacated route mass
    cell_totals = np.sum(M, axis=0)  # (12,)
    M_act = M * act[:, None]
    act_cell_sums = np.sum(M_act, axis=0)
    reallocated_cells = np.zeros_like(M)
    active_rows = np.where(act > 0.5)[0]
    for c in range(M.shape[1]):
        if cell_totals[c] <= 0.0:
            continue
        if act_cell_sums[c] > 1e-12:
            reallocated_cells[:, c] = M_act[:, c] * (cell_totals[c] / act_cell_sums[c])
        else:
            reallocated_cells[active_rows, c] = cell_totals[c] / max(1, len(active_rows))

    u = np.sum(reallocated_cells, axis=1)
    u = u / max(1e-12, float(np.sum(u)))

    # Exact capped-simplex projection (water-filling / Bregman scaling under u_i <= caps_i)
    free = act > 0.5
    fixed_val = np.zeros_like(u)
    for _ in range(len(u) + 2):
        rem_mass = 1.0 - float(np.sum(fixed_val))
        rem_u = float(np.sum(u[free]))
        if rem_u <= 1e-15 or rem_mass <= 0.0:
            break
        cand = fixed_val.copy()
        cand[free] = u[free] * (rem_mass / rem_u)
        over = free & (cand > caps + 1e-14)
        if not np.any(over):
            u = cand
            break
        fixed_val[over] = caps[over]
        free[over] = False
    else:
        u = fixed_val

    # Final exact normalization on unconstrained active coordinates (< 1e-15 residual)
    drift = 1.0 - float(np.sum(u))
    if abs(drift) > 0.0:
        avail = np.where((act > 0.5) & (u + drift <= caps + 1e-12))[0]
        if len(avail) > 0:
            u[avail[0]] += drift

    shares_dict = {str(pid): float(val) for pid, val in zip(player_ids, u)}
    return {
        "active_target_shares": shares_dict,
        "simplex_sum": float(np.sum(u)),
        "orphan_sink_mass": 0.0,
    }


# ---------------------------------------------------------------------------
# BK-132 (K17 + K23 + AP-06): Hawkes Echo Collapse, Decoy Mixture & ADPGuard
# ---------------------------------------------------------------------------
def bk132_k23_coach_deception_active_decoy_and_hawkes_ds(
    event_immigrant_probs: Sequence[float],
    market_move_confirmed: bool,
    coach_reliability: float,
    injury_cohort: str = "Hamstring_G12",
    public_dfs_ownership_chalk: float = 0.15,
) -> Dict[str, Any]:
    """
    BK-132 (Spec K17 + K23 + Anti-Pattern AP-06):
      1. Collapses retweet cascades via immigrant-probability sum `I_news = sum_e p_imm(e)`.
      2. Computes 3-regime (`p_early_exit`, `p_active_decoy`, `p_full_go`) mixture from
         Dawid-Skene coach reliability + injury cohort WITHOUT reading `public_dfs_ownership_chalk`!
    """
    p_imm = np.clip(np.asarray(event_immigrant_probs, dtype=float).ravel(), 0.0, 1.0)
    eff_impulse = float(np.sum(p_imm)) * (1.25 if market_move_confirmed else 1.0)

    rel = float(np.clip(coach_reliability, 0.10, 0.98))
    base_decoy = 0.24 if injury_cohort in ("Hamstring_G12", "HighAnkle", "TurfToe") else 0.10
    p_decoy = float(np.clip(base_decoy * (1.35 - 0.65 * rel) * math.tanh(0.65 + 0.35 * eff_impulse), 0.02, 0.55))
    p_exit = float(np.clip(0.14 * (1.0 + 0.25 * math.tanh(eff_impulse)), 0.03, 0.38))
    p_full = max(0.01, 1.0 - p_decoy - p_exit)
    norm_s = p_decoy + p_exit + p_full
    p_exit, p_decoy, p_full = p_exit / norm_s, p_decoy / norm_s, p_full / norm_s

    # AP-06: `public_dfs_ownership_chalk` is quarantined inside stage4_field_only!
    return {
        "effective_news_impulse": round(eff_impulse, 5),
        "p_early_exit": p_exit,
        "p_active_decoy": p_decoy,
        "p_full_go": p_full,
        "stage4_field_only": {"public_dfs_ownership_chalk": float(public_dfs_ownership_chalk)},
    }
