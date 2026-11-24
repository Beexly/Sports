"""
Phase 35: Cross-Repo & Google Drive Master Intelligence Synthesis Kernels (BK-43, BK-44, BK-45, BK-46).

Mined directly from EVERY sibling Beexly repository and Google Drive textbook/paper folder:
  - BK-43: Hazan (2022, Google Drive books-must-have/Hazan-2022-IntroductionToOnlineConvexOptimization.pdf)
           Exponential-Weights / Hedge Online Convex Optimization for dynamic week-by-week multi-architecture
           ensemble adaptation with provable O(sqrt(T log K)) regret bound.
  - BK-44: Anytime-Valid Ville/Shafer E-Process Martingale Calibration Gate + Motif Proper Brier Skill Reward
           (Sports-local-backup-20260924/01-eprocess-calibration-shadow-plan.md +
            Beexly/agent-bus/inbox/from-motif/gse-rl/reward.py).
  - BK-45: Clean-Room Spatial Ghost Coverage Density, HMM Pre-Snap Motion Coverage Decoder & Within-Play EV
           (Beexly/nfl-context-re/out/equations.py — pure mathematical equations, zero bypass/scraping).
  - BK-46: Empirically Validated Survivors from all 36 cycles of Beexly/nfl-farm/ledger.jsonl
           (C5 Starting CB1-Out p=0.0028, C13 Rookie Mid-Season Ramp p=0.0063, C27 Safety-Out Deep-Shell
           Checkdown Shift p=0.033) + Beexly/gse-competitive-intel/fantasyguru/nfl_scheme_defense.py
           (rb_bellcow, wr_funnel, L4-vs-season PROE_delta & pace_delta).

All functions are pure, deterministic, strictly causal, and use ZERO sportsbook probability shrinkage.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Sequence, Tuple

import numpy as np


# ============================================================================
# BK-43: Hazan (2022) Online Convex Optimization — Hedge / Exponential Weights
# ============================================================================

def bk43_hazan_hedge_online_ensemble_update(
    weights: Sequence[float],
    expert_losses: Sequence[float],
    eta: float = 0.25,
    min_weight: float = 0.05,
) -> Dict[str, Any]:
    """
    BK-43: Hazan (2022, Ch. 1.3) Multiplicative Weights / Hedge Update for dynamic
    week-by-week ensemble weighting across K diverse model architectures:
        w_{t+1, i} proportional to w_{t, i} * exp(-eta * loss_{t, i})
    Applies a smooth safety floor `min_weight` so no diverse architecture collapses to zero
    after a single noisy NFL week (preserves epistemic diversity under regime shifts).
    """
    w = np.asarray(weights, dtype=np.float64)
    losses = np.asarray(expert_losses, dtype=np.float64)
    if len(w) == 0 or len(w) != len(losses):
        raise ValueError("weights and expert_losses must be non-empty and equal length")

    w = np.maximum(w, 1e-8)
    w = w / float(np.sum(w))
    # Shift losses by min(losses) for numerical stability
    rel_losses = losses - float(np.min(losses))
    unnorm = w * np.exp(-float(eta) * rel_losses)
    w_new = unnorm / float(np.sum(unnorm))

    # Mix gently with uniform floor so every architecture retains >= min_weight
    k = len(w_new)
    floor = min(float(min_weight), 0.9 / k)
    w_safe = np.maximum(w_new, floor)
    w_safe = w_safe / float(np.sum(w_safe))

    mix_loss = float(np.dot(w, losses))
    best_expert_loss = float(np.min(losses))
    return {
        "weights_next": [round(float(x), 6) for x in w_safe],
        "round_mix_loss": round(mix_loss, 6),
        "best_expert_loss": round(best_expert_loss, 6),
        "instant_regret": round(mix_loss - best_expert_loss, 6),
    }


# ============================================================================
# BK-44: Anytime-Valid Ville/Shafer E-Process Martingale + Motif Brier Skill
# ============================================================================

def bk44_eprocess_martingale_and_brier_skill(
    model_probs: Sequence[float],
    market_probs: Sequence[float],
    outcomes: Sequence[float],
    alpha: float = 0.05,
    kelly_bet_fraction: float = 0.35,
    brier_baseline_p0: float = 0.50,
) -> Dict[str, Any]:
    """
    BK-44: Anytime-Valid Test Martingale (E-Process vs de-vigged close) + Motif Proper Brier Skill Score.

    Under the null hypothesis H0: E[Y_t | F_{t-1}] = q_t (model has ZERO true edge over close q_t),
    the wealth factor:
        M_t = 1 + lambda_t * (Y_t - q_t)
    satisfies E_{H0}[M_t | F_{t-1}] = 1 for any F_{t-1}-predictable `lambda_t` with `1 + lambda_t*(y-q_t) > 0`!
    Choosing predictable fractional-Kelly stake `lambda_t = c * (p_t - q_t) / max(0.05, q_t * (1 - q_t))`
    clipped safely to `[-0.85 / max(q_t, 1 - q_t), +0.85 / max(q_t, 1 - q_t)]`:
      - By Ville's Inequality, P_{H0}(sup_t E_t >= 1 / alpha) <= alpha AT ANY STOPPING TIME!
      - `E_t >= 20.0` (alpha=0.05) gives anytime-valid proof of true edge over closing market!
      - Also computes Motif's proper Brier Skill Score (`1 - brier_model / brier_baseline`).
    """
    p = np.clip(np.asarray(model_probs, dtype=np.float64), 0.01, 0.99)
    q = np.clip(np.asarray(market_probs, dtype=np.float64), 0.01, 0.99)
    y = np.asarray(outcomes, dtype=np.float64)
    n = len(y)
    if n == 0:
        return {"n": 0, "e_value": 1.0, "log_e_value": 0.0, "reject_null_alpha": False}

    log_e = 0.0
    max_log_e = 0.0
    for i in range(n):
        edge = float(p[i] - q[i])
        var_q = max(0.05, float(q[i] * (1.0 - q[i])))
        lam = float(kelly_bet_fraction) * edge / var_q
        # Bound lambda so 1 + lam*(y - q) >= 0.15 strictly for both y=0 and y=1
        max_lam_pos = 0.85 / max(0.05, float(q[i]))
        max_lam_neg = 0.85 / max(0.05, float(1.0 - q[i]))
        lam = float(np.clip(lam, -max_lam_neg, max_lam_pos))
        factor = max(0.15, 1.0 + lam * (float(y[i]) - float(q[i])))
        log_e += math.log(factor)
        if log_e > max_log_e:
            max_log_e = log_e

    e_val = float(math.exp(min(log_e, 50.0)))
    max_e = float(math.exp(min(max_log_e, 50.0)))
    brier_mod = float(np.mean((p - y) ** 2))
    brier_mkt = float(np.mean((q - y) ** 2))
    brier_base = float(brier_baseline_p0 * (1.0 - brier_baseline_p0))
    bss_vs_base = 1.0 - brier_mod / max(1e-6, brier_base)
    bss_vs_mkt = 1.0 - brier_mod / max(1e-6, brier_mkt)

    return {
        "n": int(n),
        "e_value": round(e_val, 4),
        "max_e_value": round(max_e, 4),
        "log_e_value": round(log_e, 4),
        "anytime_p_value_upper": round(min(1.0, 1.0 / max(1.0, max_e)), 5),
        "reject_null_alpha": bool(max_e >= (1.0 / alpha)),
        "brier_model": round(brier_mod, 6),
        "brier_market": round(brier_mkt, 6),
        "brier_delta": round(brier_mod - brier_mkt, 6),
        "motif_brier_skill_vs_base": round(bss_vs_base, 5),
        "brier_skill_vs_market": round(bss_vs_mkt, 5),
    }


# ============================================================================
# BK-45: Clean-Room Spatial Ghost Coverage Density & HMM Pre-Snap Decoder
#        (Wired from Beexly/nfl-context-re/out/equations.py)
# ============================================================================

FIELD_WIDTH = 53.3
GHOST_NORM = 0.265


def bk45_ghost_density_hmm_coverage_and_ev(
    air_yards: float,
    separation: float,
    cushion: float,
    closing_speed: float = 3.0,
    lateral_offset: float = 8.0,
    defenders_per_side: int = 5,
    motion_dx: float = 0.0,
    motion_dy: float = 0.0,
    motion_dt: float = 0.65,
    down: int = 1,
    yards_to_go: float = 10.0,
    absolute_yardline: float = 50.0,
) -> Dict[str, Any]:
    """
    BK-45: Spatial Ghost Coverage Density, Interception Hazard, HMM Pre-Snap Motion
    Man-vs-Zone Posterior & Within-Play Target EV (Beexly/nfl-context-re/out/equations.py).
    """
    air = float(np.clip(air_yards, 0.0, 65.0))
    dist = abs(air)
    sx = 3.1 + 0.245 * dist
    sy = 1.9 + 0.155 * dist
    norm_c = 1.0 / (2.0 * math.pi * sx * sy)
    y_off = float(lateral_offset)
    p_g = math.exp(-0.5 * ((dist / sx) ** 2 + (y_off / sy) ** 2))
    p_g += math.exp(-0.5 * ((dist / sx) ** 2 + (y_off / (sy * 2.2)) ** 2))
    ghost_dens = GHOST_NORM * (defenders_per_side * 2) * norm_c * p_g / 2.0

    # Spatial INT hazard
    tta = air / 24.0
    z_int = -2.35 + 1.35 * ghost_dens + 0.28 * float(closing_speed) * tta
    p_int = 1.0 / (1.0 + math.exp(-z_int))

    # Fitted completion probability surface with tracking logit shifts
    z_cp = (
        -1.0966
        + 0.002867 * air
        - 0.00006004 * air * air
        - 0.004395 * min(max(float(yards_to_go), 1.0), 30.0)
        + 0.000528 * float(absolute_yardline)
        + 0.62 * float(separation)
        - 0.031 * min(float(cushion), 15.0)
        + 0.014 * float(closing_speed)
    )
    cp = float(np.clip(1.0 / (1.0 + math.exp(-z_cp)), 0.01, 0.99))

    # Expected YAC & within-play EV
    reach = max(float(separation), 0.4) * (1.0 + 0.09 * air)
    xyac = max(reach - 0.85 * float(closing_speed) / (1.0 + ghost_dens), 0.0)
    ev_yds = cp * (air + xyac) * (1.0 - min(ghost_dens / 3.0, 0.30))

    # HMM pre-snap motion coverage posterior P(Man | motion reaction)
    d_mot = math.hypot(float(motion_dx), float(motion_dy))
    follow = 1 if d_mot > 0.65 else 0
    ps = min(0.94 ** (max(float(motion_dt), 1e-3) / 0.55), 0.999)
    pm_prior = 0.5 * ps + 0.5 * (1.0 - ps)
    e_man = (math.exp(-0.5 * ((d_mot - 1.05) / 0.42) ** 2) / (0.42 * math.sqrt(2 * math.pi))) * (1.22 if follow else 1.0)
    e_zone = math.exp(-0.5 * ((d_mot - 0.28) / 0.34) ** 2) / (0.34 * math.sqrt(2 * math.pi))
    denom = e_man * pm_prior + e_zone * (1.0 - pm_prior)
    p_man = float(e_man * pm_prior / denom) if denom > 0 else pm_prior

    cov_label = (
        "MAN_FOLLOW" if p_man >= 0.70
        else ("ZONE_PASS_OFF" if (p_man <= 0.32 and d_mot > 2.0) else ("ZONE_SPOT_DROP" if p_man <= 0.32 else "AMBIGUOUS"))
    )

    return {
        "ghost_defender_density": round(ghost_dens, 5),
        "spatial_int_hazard": round(p_int, 4),
        "expected_comp_prob": round(cp, 4),
        "expected_yac_yds": round(xyac, 2),
        "within_play_ev_yds": round(ev_yds, 2),
        "hmm_posterior_man_prob": round(p_man, 4),
        "coverage_responsibility": cov_label,
    }


# ============================================================================
# BK-46: nfl-farm Empirical Survivors (C5/C13/C27) + FantasyGuru Scheme Shifts
# ============================================================================

def bk46_nfl_farm_and_scheme_shift_modifiers(
    role_bucket: str,
    opp_starting_cb_out: bool = False,
    opp_starting_safety_out: bool = False,
    is_rookie_wr_te: bool = False,
    week: int = 10,
    rb_bellcow_share: float = 0.55,
    wr_funnel_share: float = 0.22,
    proe_delta_l4_vs_szn: float = 0.0,
    pace_delta_l4_vs_szn: float = 0.0,
) -> Dict[str, Any]:
    """
    BK-46: Encodes ONLY the empirically surviving mechanisms from Beexly/nfl-farm's 36-cycle
    ledger (strictly discarding killed folklore like generic 'DB out' or OL-out myths) plus
    clean-room scheme concentration & L4 pivot deltas from gse-competitive-intel/nfl_scheme_defense.py:
      - C5 Survivor (n=36,317, p=0.0028): Starting CB Out widens WR separation by +0.079 yd.
      - C27 Survivor (n=527, p=0.033): Starting Safety Out triggers deeper 2-high prevent shells ->
        CUTS deep explosives (-14.3% relative: 18.2%->15.6%) and boosts underneath TE/Slot volume!
      - C13 Survivor (n=132, p=0.0063): Rookie WR/TE mid-season route-share ramp (Weeks 6-14).
      - Scheme Concentration & Pivot: Bellcow RB (>=0.62), WR1-funnel (>=0.26), and L4 PROE/Pace pivots.
    """
    role = role_bucket.upper().strip()
    sep_delta_yds = 0.0
    volume_mult = 1.0
    explosive_mult = 1.0
    active_signals: List[str] = []

    # C5: Starting CB Out (boundary WR benefit only — NOT generic DB count!)
    if opp_starting_cb_out and role in ("WR1", "WR2", "WR_OUTSIDE"):
        sep_delta_yds += 0.079
        volume_mult *= 1.045
        active_signals.append("C5_STARTING_CB_OUT_SEP_BOOST")

    # C27: Starting Safety Out -> deeper shell cuts deep bombs, feeds underneath TE/Slot/RB!
    if opp_starting_safety_out:
        if role in ("WR_DEEP", "WR1"):
            explosive_mult *= 0.857  # 15.6 / 18.2 empirical ratio
            active_signals.append("C27_SAFETY_OUT_DEEP_SHELL_CAP")
        elif role in ("TE", "WR_SLOT", "RB_PASS"):
            volume_mult *= 1.065
            active_signals.append("C27_SAFETY_OUT_UNDERNEATH_CHECKDOWN_BOOST")

    # C13: Rookie WR/TE Mid-Season Route Ramp (Weeks 6-14)
    if is_rookie_wr_te and 6 <= int(week) <= 14:
        ramp_factor = 1.0 + min(0.09, 0.015 * (int(week) - 5))
        volume_mult *= ramp_factor
        active_signals.append("C13_ROOKIE_MIDSEASON_ROUTE_RAMP")

    # Scheme concentration & L4 OC play-calling pivot (nfl_scheme_defense.py)
    if role == "RB1" and rb_bellcow_share >= 0.62:
        volume_mult *= 1.04
        active_signals.append("SCHEME_BELLCOW_RB_CONCENTRATION")
    elif role == "WR1" and wr_funnel_share >= 0.26:
        volume_mult *= 1.04
        active_signals.append("SCHEME_WR1_TARGET_FUNNEL")

    if role in ("QB", "WR1", "WR2", "WR_SLOT", "TE") and proe_delta_l4_vs_szn >= 0.035:
        volume_mult *= 1.035
        active_signals.append("SCHEME_L4_PASS_PIVOT_SURGE")
    elif role in ("RB1", "RB2") and proe_delta_l4_vs_szn <= -0.035:
        volume_mult *= 1.04
        active_signals.append("SCHEME_L4_RUN_PIVOT_SURGE")

    if pace_delta_l4_vs_szn >= 3.0:
        volume_mult *= 1.025
        active_signals.append("SCHEME_L4_TEMPO_ACCELERATION")
    elif pace_delta_l4_vs_szn <= -3.0:
        volume_mult *= 0.975
        active_signals.append("SCHEME_L4_TEMPO_SLOWDOWN")

    return {
        "role_bucket": role,
        "sep_delta_yds": round(sep_delta_yds, 4),
        "volume_multiplier": round(volume_mult, 4),
        "explosive_multiplier": round(explosive_mult, 4),
        "active_signals": active_signals,
    }
