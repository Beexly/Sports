"""Isolated GSI Differentiable Rigid-Body Cut-Kinematics Surrogate (SuperMimic BPTT Formulation).

RESEARCH USE ONLY (ADR-0003): Strictly isolated biomechanical transition dynamics, analytic
Jacobians (df/dx, df/du), truncated-BPTT spectral conditioning diagnostics, and joint-torque
overload alerting. Zero imports from GSE sports/odds modules (`intelligence`, `scripts`,
`apps`, `packages`). Never permits return-to-play clearance or standalone diagnosis.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np


CLINICAL_RUO_SPORTS_WEIGHT: float = 0.0
DEFAULT_HORIZON_STEPS: int = 8
DEFAULT_DT_SEC: float = 0.02
TORQUE_RESIDUAL_ALERT_NM_KG: float = 0.42
VALGUS_SHEAR_ALERT_RAD: float = 0.24


@dataclass(frozen=True)
class BiomechanicalStepContext:
    """Per-episode domain-randomization context xi matching SuperMimic Table A.3 bounds."""

    mu_friction: float = 0.85
    cal_offset_knee_rad: float = 0.0
    com_lateral_offset_m: float = 0.0
    limb_stiffness_gain: float = 14.0
    damping_gain: float = 3.2


def step_rigid_body_surrogate(
    state: Sequence[float],
    action: Sequence[float],
    ctx: BiomechanicalStepContext = BiomechanicalStepContext(),
    dt: float = DEFAULT_DT_SEC,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Advance 4D lower-extremity state [q_flex, q_valgus, qdot_flex, qdot_valgus] one step.

    Control u = [tau_flex, tau_valgus] (normalized net joint torque, Nm/kg).
    Returns `(next_state, df_dx, df_du)` with exact closed-form analytic Jacobians.
    """
    x = np.asarray(state, dtype=float)
    u = np.asarray(action, dtype=float)
    if x.shape != (4,) or u.shape != (2,):
        raise ValueError("Expected state shape (4,) and action shape (2,)")

    q_f, q_v, v_f, v_v = float(x[0]), float(x[1]), float(x[2]), float(x[3])
    tau_f, tau_v = float(u[0]), float(u[1])

    mu_eff = max(0.3, min(1.2, float(ctx.mu_friction)))
    k_stiff = float(ctx.limb_stiffness_gain)
    c_damp = float(ctx.damping_gain) * mu_eff
    cal = float(ctx.cal_offset_knee_rad)
    com_off = float(ctx.com_lateral_offset_m)

    # Weak nonlinear flexion-valgus coupling proportional to cos(q_f + cal) and CoM offset
    q_f_eff = q_f + cal
    shear_scale = 2.5 * (1.0 + 0.5 * abs(com_off))
    sin_term = math.sin(q_f_eff)
    cos_term = math.cos(q_f_eff)

    a_f = -k_stiff * q_f_eff - c_damp * v_f + 1.8 * tau_f
    a_v = (
        -1.35 * k_stiff * q_v
        - 1.15 * c_damp * v_v
        + shear_scale * sin_term * (1.0 + 0.15 * q_v * q_v)
        + 1.6 * tau_v
    )

    next_x = np.array(
        [
            q_f + dt * v_f,
            q_v + dt * v_v,
            v_f + dt * a_f,
            v_v + dt * a_v,
        ],
        dtype=float,
    )

    df_dx = np.eye(4, dtype=float)
    df_dx[0, 2] = dt
    df_dx[1, 3] = dt
    df_dx[2, 0] = -dt * k_stiff
    df_dx[2, 2] = 1.0 - dt * c_damp
    df_dx[3, 0] = dt * shear_scale * cos_term * (1.0 + 0.15 * q_v * q_v)
    df_dx[3, 1] = dt * (-1.35 * k_stiff + shear_scale * sin_term * 0.30 * q_v)
    df_dx[3, 3] = 1.0 - dt * 1.15 * c_damp

    df_du = np.array(
        [
            [0.0, 0.0],
            [0.0, 0.0],
            [dt * 1.8, 0.0],
            [0.0, dt * 1.6],
        ],
        dtype=float,
    )
    return next_x, df_dx, df_du


def evaluate_bptt_world_model_rollout(
    initial_state: Sequence[float],
    action_sequence: Sequence[Sequence[float]],
    reference_states: Sequence[Sequence[float]] | None = None,
    ctx: BiomechanicalStepContext = BiomechanicalStepContext(),
    dt: float = DEFAULT_DT_SEC,
    gamma: float = 0.99,
) -> dict[str, Any]:
    """Run differentiable rollout + analytic BPTT action gradients + ADR-0003 RUO gate."""
    actions = [np.asarray(a, dtype=float) for a in action_sequence]
    if not actions:
        raise ValueError("action_sequence must be non-empty")

    states: list[np.ndarray] = [np.asarray(initial_state, dtype=float)]
    jac_x: list[np.ndarray] = []
    jac_u: list[np.ndarray] = []
    step_rewards: list[float] = []
    survival_probs: list[float] = [1.0]

    for t, act in enumerate(actions):
        nxt, fx, fu = step_rigid_body_surrogate(states[-1], act, ctx=ctx, dt=dt)
        states.append(nxt)
        jac_x.append(fx)
        jac_u.append(fu)

        ref = (
            np.asarray(reference_states[t + 1], dtype=float)
            if reference_states is not None and (t + 1) < len(reference_states)
            else np.zeros(4, dtype=float)
        )
        track_err = float(np.sum((nxt - ref) ** 2))
        smooth_pen = float(np.sum((act - actions[t - 1]) ** 2)) if t > 0 else 0.0
        reward_t = math.exp(-track_err / 0.30) - 0.1 * smooth_pen
        step_rewards.append(reward_t)

        hazard = 1.0 / (1.0 + math.exp(-12.0 * (abs(float(nxt[1])) - VALGUS_SHEAR_ALERT_RAD)))
        survival_probs.append(survival_probs[-1] * (1.0 - hazard))

    # Reverse-mode BPTT through analytic Jacobians of the tracking + smoothness return
    horizon = len(actions)
    adj_x = np.zeros(4, dtype=float)
    action_grads: list[np.ndarray] = [np.zeros(2, dtype=float) for _ in range(horizon)]
    max_spectral_norm = 0.0

    for t in range(horizon - 1, -1, -1):
        max_spectral_norm = max(
            max_spectral_norm, float(np.linalg.norm(jac_x[t], ord=2))
        )
        ref = (
            np.asarray(reference_states[t + 1], dtype=float)
            if reference_states is not None and (t + 1) < len(reference_states)
            else np.zeros(4, dtype=float)
        )
        nxt = states[t + 1]
        track_err = float(np.sum((nxt - ref) ** 2))
        w_t = (gamma ** t) * survival_probs[t]
        d_r_d_nxt = w_t * math.exp(-track_err / 0.30) * (-2.0 / 0.30) * (nxt - ref)

        total_d_nxt = adj_x + d_r_d_nxt
        action_grads[t] = jac_u[t].T @ total_d_nxt
        adj_x = jac_x[t].T @ total_d_nxt

    max_abs_valgus = max(abs(float(s[1])) for s in states)
    rms_torque = math.sqrt(
        sum(float(np.sum(a * a)) for a in actions) / max(1, len(actions) * 2)
    )
    alert_triggered = bool(
        max_abs_valgus >= VALGUS_SHEAR_ALERT_RAD
        or rms_torque >= TORQUE_RESIDUAL_ALERT_NM_KG
    )

    return {
        "schema": "gsi_supermimic_bptt_kinematics_v1",
        "horizon_steps": horizon,
        "states": [s.tolist() for s in states],
        "discounted_return": float(
            sum((gamma ** t) * survival_probs[t] * r for t, r in enumerate(step_rewards))
        ),
        "terminal_survival_weight": float(survival_probs[-1]),
        "action_gradients": [g.tolist() for g in action_grads],
        "max_step_jacobian_spectral_norm": round(max_spectral_norm, 6),
        "max_abs_valgus_rad": round(max_abs_valgus, 6),
        "rms_joint_torque_nm_kg": round(rms_torque, 6),
        "alert_triggered": alert_triggered,
        "clinical_ruo_sports_weight": CLINICAL_RUO_SPORTS_WEIGHT,
        "return_to_play_clearance_permitted": False,
        "standalone_lesion_diagnosis_permitted": False,
        "mmp13_excluded": True,
        "purpose": "research_monitoring_only_no_clearance",
    }
