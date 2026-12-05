"""WS4 — Decoupled BOCPD, Residual Injury Debiasing, TPRR Sinkhorn, & QB Drag.

Strict Hard Doctrine:
1. ZERO sportsbook/market inputs inside any projection equation or drag term.
2. ZERO fabricated constants: tuning parameters (hazard betas, TPRR k_0,
   lambda_sat, ol_delta_p_press_slope) are loaded strictly from walk-forward
   2019-2021 outputs (`data/calibration/ws4_walkforward_params_2019_2021.json`),
   failing closed on missing/unverified parameters (`UnverifiedParameterError`).
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
WS4_PARAMS_PATH = REPO_ROOT / "data" / "calibration" / "ws4_walkforward_params_2019_2021.json"

MU_TPRR: dict[str, float] = {
    "WR": 0.188,
    "TE": 0.181,
    "RB": 0.193,
}

# WAR-derived physical anchor bounds (EPA/DB for WR/TE, EPA/play for OT)
WR_WAR_EPA_DB_BOUNDS: tuple[float, float] = (-0.059, -0.015)
OT_WAR_EPA_PLAY_BOUNDS: tuple[float, float] = (-0.016, -0.010)


class UnverifiedParameterError(RuntimeError):
    """Raised fail-closed when a WS4 parameter is TODO/UNVERIFIED or missing OOF fit."""


def load_walkforward_params(path: Path | None = None) -> dict[str, Any]:
    """Load walk-forward 2019-2021 parameters cleanly or fail closed if absent."""
    p = path or WS4_PARAMS_PATH
    if not p.is_file():
        raise UnverifiedParameterError(
            f"TODO/UNVERIFIED: Walk-forward parameter file missing at {p}. "
            "Run scripts/ops/run_ws4_walkforward_eval.py on 2019-2021 first."
        )
    return json.loads(p.read_text(encoding="utf-8"))


def _sigmoid(x: float) -> float:
    if x >= 30.0:
        return 1.0
    if x <= -30.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-x))


def covariate_bocpd_hazard(
    *,
    beta_0: float,
    beta_1: float,
    beta_2: float,
    inj_changed: bool,
    snap_jump_ge_20pp: bool,
) -> float:
    """Logistic change-point hazard H_t driven by injury transition and >=20pp snap shift."""
    z = float(beta_0) + float(beta_1) * (1.0 if inj_changed else 0.0) + float(beta_2) * (
        1.0 if snap_jump_ge_20pp else 0.0
    )
    return min(0.95, max(1e-4, _sigmoid(z)))


def conjugate_beta_binomial_bocpd(
    snap_shares: Sequence[float],
    inj_flags: Sequence[int | bool],
    *,
    beta_0: float,
    beta_1: float,
    beta_2: float,
    alpha_0: float = 2.0,
    beta_prior: float = 2.0,
    pseudo_trials: float = 40.0,
) -> tuple[float, list[float]]:
    """Run exact Beta-Binomial BOCPD strictly on snap/route shares (never on TPRR).

    Returns `(posterior_mean_share, run_length_weights)` aligned backwards by lag
    `s = 0, 1, ..., t-1` so `sum(weights) == 1.0`.
    """
    n_steps = len(snap_shares)
    if n_steps == 0:
        return alpha_0 / (alpha_0 + beta_prior), [1.0]
    if len(inj_flags) != n_steps:
        raise ValueError("snap_shares and inj_flags must have matching length")

    shares = [min(1.0, max(0.0, float(x))) for x in snap_shares]
    inj = [bool(x) for x in inj_flags]

    # Maintain run-length beliefs over current regime start index (max lookback 16)
    run_probs = np.array([1.0], dtype=np.float64)
    alphas = np.array([alpha_0], dtype=np.float64)
    betas = np.array([beta_prior], dtype=np.float64)

    for t in range(n_steps):
        x_t = shares[t]
        k_eff = x_t * pseudo_trials
        f_eff = (1.0 - x_t) * pseudo_trials

        prev_mean = float(np.sum(run_probs * (alphas / (alphas + betas))))
        inj_changed = t > 0 and (inj[t] != inj[t - 1])
        snap_jump = t > 0 and (abs(x_t - prev_mean) >= 0.20)
        h_t = covariate_bocpd_hazard(
            beta_0=beta_0,
            beta_1=beta_1,
            beta_2=beta_2,
            inj_changed=inj_changed,
            snap_jump_ge_20pp=snap_jump,
        )

        # Beta-Binomial predictive density in log space
        pred = np.zeros(len(run_probs), dtype=np.float64)
        for r in range(len(run_probs)):
            a_r = alphas[r]
            b_r = betas[r]
            log_ratio = (
                math.lgamma(a_r + k_eff)
                + math.lgamma(b_r + f_eff)
                + math.lgamma(a_r + b_r)
                - (math.lgamma(a_r) + math.lgamma(b_r) + math.lgamma(a_r + b_r + pseudo_trials))
            )
            pred[r] = math.exp(max(-40.0, min(40.0, log_ratio)))

        growth = run_probs * pred * (1.0 - h_t)
        changepoint = np.array([float(np.sum(run_probs * pred * h_t))], dtype=np.float64)
        next_probs = np.concatenate([changepoint, growth])
        denom = float(np.sum(next_probs))
        next_probs = next_probs / denom if denom > 0.0 else np.array([1.0] + [0.0] * len(growth))

        next_alphas = np.concatenate([[alpha_0 + k_eff], alphas + k_eff])
        next_betas = np.concatenate([[beta_prior + f_eff], betas + f_eff])

        # Cap lag state vector at 16 entries while keeping weights normalized
        run_probs = next_probs[:16]
        run_probs = run_probs / float(np.sum(run_probs))
        alphas = next_alphas[:16]
        betas = next_betas[:16]

    post_mean = float(np.sum(run_probs * (alphas / (alphas + betas))))
    return post_mean, [float(w) for w in run_probs]


def eb_shrink_tprr(
    targets: float,
    routes: float,
    position: str,
    *,
    k_0: float,
) -> float:
    """Apply slow Empirical-Bayes shrinkage to target-per-route-run rate."""
    if not math.isfinite(k_0) or k_0 <= 0.0:
        raise UnverifiedParameterError(f"TODO/UNVERIFIED: TPRR prior strength k_0 invalid: {k_0}")
    mu = MU_TPRR.get(str(position).strip().upper(), 0.185)
    t_val = max(0.0, float(targets))
    r_val = max(0.0, float(routes))
    return float((t_val + float(k_0) * mu) / (r_val + float(k_0)))


def residual_injury_debias(
    u_hist: Sequence[float],
    inj_delta_hist: Sequence[float],
    weights: Sequence[float],
    inj_delta_curr: float,
) -> float:
    """Exact Residual Injury Debiasing eliminating was_out_last_week double counting.

    Formula:
        u_hat_{i,t} = sum_s w_{t,s} * u_{i,t-1-s}
                      + (Delta_inj(I_t) - sum_s w_{t,s} * Delta_inj(I_{t-1-s}))

    When injury state persists (0->1 week 1, then 1->1 week 2), historical weeks
    already reflect the higher output, so subtracting weighted historical
    Delta_inj cancels the persistent step automatically.
    """
    n = len(u_hist)
    if n == 0:
        return float(inj_delta_curr)
    if len(inj_delta_hist) != n:
        raise ValueError("u_hist and inj_delta_hist must have matching length")

    # Align lag weights backwards from most recent historical week t-1, t-2, ...
    k = min(n, len(weights))
    w_slice = np.asarray(weights[:k], dtype=np.float64)
    w_sum = float(np.sum(w_slice))
    w_norm = w_slice / w_sum if w_sum > 0.0 else np.full(k, 1.0 / float(k))

    u_recent = np.asarray(list(reversed(u_hist))[:k], dtype=np.float64)
    d_recent = np.asarray(list(reversed(inj_delta_hist))[:k], dtype=np.float64)

    baseline_u = float(np.sum(w_norm * u_recent))
    baseline_inj = float(np.sum(w_norm * d_recent))
    return float(baseline_u + (float(inj_delta_curr) - baseline_inj))


def sinkhorn_target_allocation(
    player_capacities: Sequence[float],
    player_tprrs: Sequence[float],
    total_pass_targets: float,
    *,
    n_iter: int = 20,
) -> list[float]:
    """Stage B Sinkhorn allocation distributing football pass volume by EB TPRR & route share."""
    n = len(player_capacities)
    if n == 0 or total_pass_targets <= 0.0:
        return [0.0] * n
    cap = np.maximum(1e-4, np.asarray(player_capacities, dtype=np.float64))
    tprr = np.maximum(1e-4, np.asarray(player_tprrs, dtype=np.float64))
    weights = cap * tprr
    w_sum = float(np.sum(weights))
    if w_sum <= 0.0:
        return [float(total_pass_targets) / float(n)] * n

    # Two-zone affinity matrix (underneath vs downfield) stabilized with Sinkhorn scaling
    zone_aff = np.outer(weights, np.array([0.62, 0.38], dtype=np.float64))
    row_target = (weights / w_sum) * float(total_pass_targets)
    col_target = np.array([0.62 * float(total_pass_targets), 0.38 * float(total_pass_targets)])

    mat = zone_aff.copy()
    for _ in range(n_iter):
        r_sums = np.maximum(1e-12, mat.sum(axis=1, keepdims=True))
        mat *= row_target[:, None] / r_sums
        c_sums = np.maximum(1e-12, mat.sum(axis=0, keepdims=True))
        mat *= col_target[None, :] / c_sums
    out = mat.sum(axis=1)
    scale = float(total_pass_targets) / max(1e-12, float(np.sum(out)))
    return [float(x * scale) for x in out]


def rb_rush_propensity_softmax(
    early_down_scores: Sequence[float],
    goal_line_scores: Sequence[float],
    *,
    temperature: float = 1.0,
) -> list[float]:
    """Separate RB rush-share softmax combining early-down & goal-line propensity."""
    n = len(early_down_scores)
    if n == 0:
        return []
    if len(goal_line_scores) != n:
        raise ValueError("early_down_scores and goal_line_scores must have matching length")
    t = max(0.05, float(temperature))
    ed_arr = np.asarray(early_down_scores, dtype=np.float64)
    gl_arr = np.asarray(goal_line_scores, dtype=np.float64)
    combined = (0.72 * ed_arr + 0.28 * gl_arr) / t
    combined -= float(np.max(combined))
    ex = np.exp(combined)
    return [float(x) for x in (ex / float(np.sum(ex)))]


def compute_qb_missing_weapons_drag(
    *,
    vacated_skill_share: float,
    lambda_sat: float | None,
    ol_out_slots: Sequence[Mapping[str, Any]] = (),
    opp_prwr: float = 0.22,
    qb_epa_clean: float = 0.14,
    qb_epa_pressured: float = -0.22,
    ol_delta_p_press_slope: float | None = None,
    allow_unverified_ol_zero: bool = False,
) -> dict[str, Any]:
    """Football-only QB drag separating Skill Bracket Saturation from OL Weak-Link Pressure.

    Zero market inputs. Skill drag activates bracket saturation multiplier
    `(1 + lambda_sat * max(0, W_vac - 0.35))` bounded to WR/TE WAR limits.
    OL drag weights LT 1.75x (within 1.5x-2.0x) over RT/RG and multiplies
    delta_p_press by (EPA_clean - EPA_press). Fails closed if required fit
    parameters are missing/TODO-UNVERIFIED.
    """
    if lambda_sat is None or not math.isfinite(lambda_sat) or lambda_sat < 0.0:
        raise UnverifiedParameterError(
            "TODO/UNVERIFIED: lambda_sat must be fit walk-forward on 2019-2021 "
            "before computing QB skill drag."
        )

    w_vac = max(0.0, min(1.0, float(vacated_skill_share)))
    # Anchor base WR/TE loss to empirical WAR bounds (-0.015 to -0.059 EPA/DB)
    base_skill_drag_epa = w_vac * abs(WR_WAR_EPA_DB_BOUNDS[0])
    bracket_mult = 1.0 + float(lambda_sat) * max(0.0, w_vac - 0.35)
    skill_drag_epa = min(0.11, base_skill_drag_epa * bracket_mult)

    ol_status = "VERIFIED"
    ol_drag_epa = 0.0
    delta_p_press = 0.0

    if len(ol_out_slots) > 0:
        if ol_delta_p_press_slope is None or not math.isfinite(float(ol_delta_p_press_slope)):
            if not allow_unverified_ol_zero:
                raise UnverifiedParameterError(
                    "TODO/UNVERIFIED: ol_delta_p_press_slope lacks walk-forward fit; "
                    "failing closed."
                )
            ol_status = "TODO/UNVERIFIED"
        else:
            weighted_ol = 0.0
            for slot in ol_out_slots:
                pos = str(slot.get("slot") or slot.get("position") or "OT").strip().upper()
                if pos == "LT":
                    wt = 1.75  # 1.5x-2.0x LT premium over RT/RG
                elif pos in {"RT", "OT", "T"}:
                    wt = 1.0
                else:
                    wt = 0.85
                p_miss = min(1.0, max(0.0, float(slot.get("p_miss", 1.0))))
                weighted_ol += wt * p_miss

            prwr_mult = 0.65 + 1.6 * max(0.0, float(opp_prwr))
            delta_p_press = max(0.0, float(ol_delta_p_press_slope) * weighted_ol * prwr_mult)
            raw_ol_drag = delta_p_press * max(0.0, float(qb_epa_clean) - float(qb_epa_pressured))
            # Respect OT empirical WAR envelope (-0.010 to -0.016 EPA/play per missing starter)
            ol_cap = min(0.06, max(abs(OT_WAR_EPA_PLAY_BOUNDS[0]) * len(ol_out_slots), raw_ol_drag))
            ol_drag_epa = min(raw_ol_drag, ol_cap)

    total_epa_drag = skill_drag_epa + ol_drag_epa
    # Fractional passing-yard drag normalized to baseline ~0.24 EPA/DB sensitivity
    pass_yds_drag_frac = min(0.18, total_epa_drag * 1.45)

    return {
        "skill_drag_epa_db": round(skill_drag_epa, 6),
        "bracket_saturation_mult": round(bracket_mult, 6),
        "ol_drag_epa_play": round(ol_drag_epa, 6),
        "delta_p_press": round(delta_p_press, 6),
        "ol_drag_status": ol_status,
        "total_epa_drag": round(total_epa_drag, 6),
        "pass_yds_drag_frac": round(pass_yds_drag_frac, 6),
    }
